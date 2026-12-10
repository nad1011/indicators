#ifndef AZ03_SERVICES_OUTBOX_MQH
#define AZ03_SERVICES_OUTBOX_MQH
#include "../Ownership.mqh"
#include "Json.mqh"
bool AZServiceHash(const string text,string &digest)
{ uchar bytes[]; StringToCharArray(text,bytes,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(bytes,ArraySize(bytes)-1); return AZBinaryDigest(bytes,digest); }
bool AZServiceRead(const string name,string &text)
{
   text=""; int h=FileOpen(name,FILE_COMMON|FILE_READ|FILE_BIN|FILE_SHARE_READ|FILE_SHARE_WRITE); if(h==INVALID_HANDLE) return false;
   ulong size=FileSize(h); uchar bytes[]; bool ok=size>0 && size<=1048576;
   if(ok) { ArrayResize(bytes,(int)size); ok=FileReadArray(h,bytes,0,(int)size)==size; } FileClose(h);
   if(!ok) return false; text=CharArrayToString(bytes,0,ArraySize(bytes),CP_UTF8);
   uchar check[]; int n=StringToCharArray(text,check,0,WHOLE_ARRAY,CP_UTF8)-1; if(n!=ArraySize(bytes)) return false;
   for(int i=0;i<n;i++) if(check[i]!=bytes[i]) return false; return true;
}
bool AZServiceWrite(const string name,const string text)
{
   int h=FileOpen(name+".tmp",FILE_COMMON|FILE_WRITE|FILE_BIN); if(h==INVALID_HANDLE) return false;
   uchar bytes[]; StringToCharArray(text,bytes,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(bytes,ArraySize(bytes)-1);
   ResetLastError(); bool ok=FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes); FileFlush(h); ok=ok && GetLastError()==0; FileClose(h);
   return ok && FileMove(name+".tmp",FILE_COMMON,name,FILE_COMMON|FILE_REWRITE);
}
string AZServiceBindingJSON(const AZBinding &b)
{ return "{\"server\":"+AZJsonString(b.server)+",\"login\":"+AZJsonString(b.login)+",\"symbol\":"+AZJsonString(b.symbol)+",\"magic\":"+AZJsonString(b.magic)+"}"; }
bool AZServiceBindingJSONMatches(CAZServiceJson &j,const int i,const AZBinding &b)
{
   string server,login,symbol,magic;
   return j.Type(i)=="object" && j.Only(i,"server|login|symbol|magic") && j.String(i,"server",server) && j.String(i,"login",login) && j.String(i,"symbol",symbol) && j.String(i,"magic",magic) && server==b.server && login==b.login && symbol==b.symbol && magic==b.magic;
}
bool AZServiceDigestValid(const string s)
{ if(StringLen(s)!=64) return false; for(int i=0;i<64;i++) if(StringFind("0123456789abcdef",StringSubstr(s,i,1))<0) return false; return true; }
long AZOutboxBackoffSeconds(const int attempts,const long retry_after)
{
   // Telegram retry_after is a minimum; never cap it downward.
   if(retry_after>0) return retry_after;
   long backoff=1; for(int i=1;i<attempts && backoff<60;i++) backoff*=2; return backoff>60 ? 60 : backoff;
}
bool AZServiceDecodeEvent(const string json,const AZBinding &binding,AZEvent &event,AZError &error)
{
   CAZServiceJson j; if(!j.Parse(json) || j.Type(0)!="object" || !j.Only(0,"version|kind|id|utc|time_basis|binding|name|ticket|money|ticket_basis|position_id|reason|server_msc|order_id|deal_id|proof_basis|setup_id|source_id|attempt_id|detail_json")) return false;
   AZEvent e; if(!j.String(0,"version",e.version) || !j.String(0,"kind",e.kind) || !j.String(0,"id",e.id) || !j.String(0,"time_basis",e.time_basis) || !j.String(0,"name",e.name) || !AZServiceBindingJSONMatches(j,j.Find(0,"binding"),binding)) return false;
   int u=j.Find(0,"utc"),t=j.Find(0,"ticket"),money=j.Find(0,"money");
   if(j.Type(u)!="string" && j.Type(u)!="null") return false; e.utc=j.Text(u);
   if(j.Type(t)!="string" && j.Type(t)!="null") return false; e.ticket=j.Text(t);
   if(j.Type(money)!="number") return false; e.money=StringToDouble(j.Text(money));
   string fields[]={"ticket_basis","position_id","reason","order_id","deal_id","proof_basis","setup_id","source_id","attempt_id","detail_json"}; string values[]; ArrayResize(values,10);
   for(int i=0;i<10;i++)
   {
      values[i]="";
      if(j.Find(0,fields[i])>=0 && (!j.String(0,fields[i],values[i]) || StringLen(values[i])==0)) return false;
   }
   e.ticket_basis=values[0]; e.position_id=values[1]; e.reason=values[2]; e.order_id=values[3]; e.deal_id=values[4]; e.proof_basis=values[5]; e.setup_id=values[6]; e.source_id=values[7]; e.attempt_id=values[8]; e.detail_json=values[9];
   if(j.Find(0,"server_msc")>=0 && !j.Integer(0,"server_msc",e.server_msc)) return false;
   if(e.time_basis=="broker" && j.Type(u)!="null") return false;
   e.binding=binding; string checked; if(!AZEncodeEvent(e,checked,error)) return false; event=e; return true;
}
struct AZServiceReceipt
{
   string event_id,digest,status,message_id; long sequence,created,next,attempts,attempted_server;
   AZServiceReceipt() { sequence=0; created=0; next=0; attempts=0; attempted_server=0; status="pending"; }
};
// Native file handle serializes every read-modify-replace across instances.
class CAZServiceDeliveryGuard
{
private:
   int m_handle;
public:
   CAZServiceDeliveryGuard() { m_handle=INVALID_HANDLE; }
   ~CAZServiceDeliveryGuard() { if(m_handle!=INVALID_HANDLE) FileClose(m_handle); }
   bool Acquire(const string home,AZError &error)
   {
      m_handle=FileOpen(home+"delivery/write.lock",FILE_COMMON|FILE_READ|FILE_WRITE|FILE_BIN|FILE_SHARE_READ);
      return m_handle!=INVALID_HANDLE || AZFail(error,"service_delivery_contended","another delivery writer owns the bound queue");
   }
};
class CAZOutbox
{
private:
   string m_home,m_binding_json; AZBinding m_binding; bool m_ready; long m_baseline,m_scan;
   bool EnvelopeWrite(const string name,const string body)
   { string digest; return AZServiceHash(body,digest) && AZServiceWrite(name,"{\"schema\":1,\"sha256\":"+AZJsonString(digest)+",\"state_json\":"+AZJsonString(body)+"}"); }
   bool EnvelopeRead(const string name,string &body)
   {
      string raw,digest,actual; long schema; CAZServiceJson j;
      return AZServiceRead(name,raw) && j.Parse(raw) && j.Type(0)=="object" && j.Only(0,"schema|sha256|state_json") && j.Integer(0,"schema",schema) && schema==1 && j.String(0,"sha256",digest) && j.String(0,"state_json",body) && AZServiceHash(body,actual) && digest==actual;
   }
   string ReceiptName(const string id) { string digest; AZServiceHash(id,digest); return m_home+"delivery/"+digest+".receipt"; }
   bool Save(const AZServiceReceipt &r)
   {
      string body="{\"binding\":"+m_binding_json+",\"event_id\":"+AZJsonString(r.event_id)+",\"digest\":"+AZJsonString(r.digest)+",\"status\":"+AZJsonString(r.status)+",\"message_id\":"+AZJsonString(r.message_id)+",\"sequence\":"+IntegerToString(r.sequence)+",\"created\":"+IntegerToString(r.created)+",\"next\":"+IntegerToString(r.next)+",\"attempts\":"+IntegerToString(r.attempts)+",\"attempted_server\":"+IntegerToString(r.attempted_server)+"}";
      // Immutable transition evidence survives later expiry/cursor replacement.
      string audit=m_home+"delivery/a/"+StringFormat("%020I64d-%010I64d-",r.sequence,r.attempts)+r.status+".audit",prior;
      if(FileIsExist(audit,FILE_COMMON)) { if(!EnvelopeRead(audit,prior) || prior!=body) return false; }
      else if(!EnvelopeWrite(audit,body)) return false;
      return EnvelopeWrite(ReceiptName(r.event_id),body);
   }
   bool Load(const string id,AZServiceReceipt &r)
   {
      string body; CAZServiceJson j;
      if(!EnvelopeRead(ReceiptName(id),body) || !j.Parse(body) || !j.Only(0,"binding|event_id|digest|status|message_id|sequence|created|next|attempts|attempted_server") || !AZServiceBindingJSONMatches(j,j.Find(0,"binding"),m_binding)) return false;
      if(!j.String(0,"event_id",r.event_id) || r.event_id!=id || !j.String(0,"digest",r.digest) || !AZServiceDigestValid(r.digest) || !j.String(0,"status",r.status) || !j.String(0,"message_id",r.message_id) || !j.Integer(0,"sequence",r.sequence) || !j.Integer(0,"created",r.created) || !j.Integer(0,"next",r.next) || !j.Integer(0,"attempts",r.attempts) || !j.Integer(0,"attempted_server",r.attempted_server) || r.attempts>2147483646) return false;
      return r.status=="pending" || r.status=="sent" || r.status=="rejected" || r.status=="uncertain" || r.status=="expired" || r.status=="baseline";
   }
   bool SequenceName(const string name,long &sequence)
   { if(StringLen(name)!=25 || StringSubstr(name,20)!=".json" || !AZDigits(StringSubstr(name,0,20))) return false; string digits=StringSubstr(name,0,20); if(StringSubstr(digits,0,1)!="0") return false; if(StringCompare(StringSubstr(digits,1),"9223372036854775807")>0) return false; sequence=StringToInteger(digits); return sequence>0; }
   // A 160-bit filename keeps the Common Files absolute path below MT5 limits.
   // The complete 256-bit content hash remains inside the evidence envelope.
   void Quarantine(const string name,const string body,const string marker)
   {
      string digest; AZServiceHash(name+"\n"+body+"\n"+marker,digest); string path=m_home+"delivery/q/"+StringSubstr(digest,0,40)+".audit";
      if(!FileIsExist(path,FILE_COMMON)) EnvelopeWrite(path,"{\"binding\":"+m_binding_json+",\"source\":"+AZJsonString(name)+",\"body\":"+AZJsonString(body)+",\"marker\":"+AZJsonString(marker)+",\"status\":\"quarantined\"}");
   }
   bool Source(const string name,const long sequence,AZEvent &event,string &event_digest,AZError &error)
   {
      string body,marker,actual,digest,json,build,reference,version; long schema,seq,journal;
      bool read=AZServiceRead(m_home+"outbox/"+name,body),commit=AZServiceRead(m_home+"outbox/"+name+".commit",marker); CAZServiceJson m,j;
      bool ok=read && commit && m.Parse(marker) && m.Type(0)=="object" && m.Only(0,"schema|sequence|sha256") && m.Integer(0,"schema",schema) && schema==1 && m.Integer(0,"sequence",seq) && seq==sequence && m.String(0,"sha256",digest) && AZServiceHash(body,actual) && digest==actual;
      ok=ok && j.Parse(body) && j.Type(0)=="object" && j.Only(0,"schema|sequence|journal_sequence|ea_version|build_hash|reference_hash|sha256|event_json") && j.Integer(0,"schema",schema) && schema==1 && j.Integer(0,"sequence",seq) && seq==sequence && j.Integer(0,"journal_sequence",journal) && journal>0 && j.String(0,"ea_version",version) && version=="1.00" && j.String(0,"build_hash",build) && AZServiceDigestValid(build) && j.String(0,"reference_hash",reference) && AZServiceDigestValid(reference) && j.String(0,"sha256",event_digest) && j.String(0,"event_json",json) && AZServiceHash(json,actual) && actual==event_digest && AZServiceDecodeEvent(json,m_binding,event,error);
      if(!ok) Quarantine(name,body,marker); return ok;
   }
public:
   CAZOutbox() { m_ready=false; m_baseline=0; m_scan=0; }
   virtual bool Configure(const string root,const AZBinding &binding,const datetime now,AZError &error)
   {
      m_ready=false; if(!AZStorageDirectory(root,binding,m_home,error)) return false; m_binding=binding; m_binding_json=AZServiceBindingJSON(binding);
      FolderCreate(m_home+"delivery",FILE_COMMON); FolderCreate(m_home+"delivery/q",FILE_COMMON); FolderCreate(m_home+"delivery/a",FILE_COMMON); FolderCreate(m_home+"outbox",FILE_COMMON);
      CAZServiceDeliveryGuard guard; if(!guard.Acquire(m_home,error)) return false;
      string name=m_home+"delivery/baseline",body; CAZServiceJson j; long enabled;
      if(FileIsExist(name,FILE_COMMON))
      {
         if(!EnvelopeRead(name,body) || !j.Parse(body) || !j.Only(0,"binding|baseline|enabled") || !AZServiceBindingJSONMatches(j,j.Find(0,"binding"),binding) || !j.Integer(0,"baseline",m_baseline) || !j.Integer(0,"enabled",enabled)) return AZFail(error,"service_cursor_corrupt","durable baseline refused; never reset or replay");
      }
      else
      {
         string existing; long prior=FileFindFirst(m_home+"delivery/*.receipt",existing,FILE_COMMON);
         if(prior!=INVALID_HANDLE) { FileFindClose(prior); return AZFail(error,"service_cursor_corrupt","missing baseline with retained receipts; automatic reset refused"); }
         m_baseline=0; string file; long sequence; long search=FileFindFirst(m_home+"outbox/*.json",file,FILE_COMMON);
         if(search!=INVALID_HANDLE) { do { if(SequenceName(file,sequence)) m_baseline=MathMax(m_baseline,sequence); } while(FileFindNext(search,file)); FileFindClose(search); }
         body="{\"binding\":"+m_binding_json+",\"baseline\":"+IntegerToString(m_baseline)+",\"enabled\":"+IntegerToString(now)+"}";
         if(!EnvelopeWrite(name,body)) return AZFail(error,"service_cursor_write","baseline checkpoint failed");
      }
      m_scan=m_baseline; m_ready=true; return true;
   }
   virtual bool Next(const datetime now,AZEvent &event,AZError &error)
   {
      if(!m_ready) return AZFail(error,"service_outbox_binding","configured durable outbox required");
      CAZServiceDeliveryGuard guard; if(!guard.Acquire(m_home,error)) return false;
      // Select a bounded sorted window. Rotating scan skips deferred/poison entries,
      // so neither an old record nor a retry delay starves urgent later records.
      long sequences[]; string names[]; string file; long sequence; long search=FileFindFirst(m_home+"outbox/*.json",file,FILE_COMMON);
      if(search!=INVALID_HANDLE) { do { if(SequenceName(file,sequence) && sequence>m_scan) { int n=ArraySize(sequences); int at=n; for(int i=0;i<n;i++) if(sequence<sequences[i]) { at=i; break; } if(at<128) { ArrayResize(sequences,MathMin(n+1,128)); ArrayResize(names,MathMin(n+1,128)); for(int i=ArraySize(sequences)-1;i>at;i--) { sequences[i]=sequences[i-1]; names[i]=names[i-1]; } sequences[at]=sequence; names[at]=file; } } } while(FileFindNext(search,file)); FileFindClose(search); }
      if(ArraySize(sequences)==0) { m_scan=m_baseline; return AZFail(error,"service_outbox_empty","no pending record in this scan"); }
      for(int i=0;i<ArraySize(sequences);i++)
      {
         m_scan=sequences[i]; AZEvent candidate; string digest; if(!Source(names[i],sequences[i],candidate,digest,error)) continue;
         AZServiceReceipt r; string path=ReceiptName(candidate.id);
         if(FileIsExist(path,FILE_COMMON)) { if(!Load(candidate.id,r) || r.digest!=digest) { Quarantine(names[i],"delivery_receipt_conflict",""); continue; } }
         else { r.event_id=candidate.id; r.digest=digest; r.sequence=sequences[i]; r.created=candidate.server_msc/1000;
            // UTC cannot be compared with a broker clock without S3 evidence.
            // Undated diagnostics are fail-closed, not silently dropped:
            // Save() below writes an immutable "-rejected.audit" record for
            // this receipt, the original outbox source file is retained, and
            // the receipt stays queryable via Receipt()/Count("rejected")/
            // StatusSummary() ("failed="). It is never resent, never given
            // an invented clock, and never re-dated: Begin() accepts only
            // pending receipts, so S3 cannot repair it. The only legitimate
            // repair is a new, correctly timestamped producer event (real
            // execution requests now carry intent.created_server /
            // amendment_close; see Execution.mqh Commit()). Never guess an
            // offset and never rewrite a rejected receipt.
            if(r.created<=0) r.status="rejected";
            if(!Save(r)) return AZFail(error,"service_outbox_write","pending checkpoint failed"); }
         if((r.status=="pending" || r.status=="uncertain") && (now-r.created>900 || r.created>now+30)) { r.status="expired"; if(!Save(r)) return AZFail(error,"service_outbox_write","expiry checkpoint failed"); continue; }
         if(r.status=="pending" && r.next<=now) { event=candidate; return true; }
      }
      return AZFail(error,"service_outbox_empty","no pending record is due");
   }
   virtual bool Begin(const AZEvent &event,const datetime now,AZDelivery &delivery,AZError &error)
   {
      if(!m_ready) return AZFail(error,"service_outbox_binding","configured durable outbox required");
      CAZServiceDeliveryGuard guard; if(!guard.Acquire(m_home,error)) return false;
      AZServiceReceipt r; if(!Load(event.id,r) || r.status!="pending" || r.next>now || now-r.created>900) return AZFail(error,"service_attempt_not_due","durable pending due event required");
      // A caller cannot replace a validated source event with an invented fill.
      AZEvent original; string digest; if(!Source(StringFormat("%020I64d.json",r.sequence),r.sequence,original,digest,error)) return false;
      string a,b; if(!AZEncodeEvent(event,a,error) || !AZEncodeEvent(original,b,error) || a!=b || digest!=r.digest) return AZFail(error,"service_attempt_identity","event differs from committed source");
      r.attempts++; r.attempted_server=now; r.status="uncertain"; r.next=0; if(!Save(r)) return AZFail(error,"service_attempt_write","uncertain attempt must persist before transport");
      delivery.status="uncertain"; delivery.attempts=(int)r.attempts; delivery.telegram_message_id=""; delivery.next_retry_server=0; return true;
   }
   bool Complete(const string id,const AZDelivery &delivery,AZError &error)
   {
      CAZServiceDeliveryGuard guard; if(!m_ready || !guard.Acquire(m_home,error)) return false;
      AZServiceReceipt r; if(!Load(id,r) || r.status!="uncertain" || r.attempts!=delivery.attempts) return AZFail(error,"service_attempt_identity","active persisted attempt required");
      if(delivery.status!="sent" && delivery.status!="attempted" && delivery.status!="rejected" && delivery.status!="uncertain") return false;
      if(delivery.status=="sent" && !AZDigits(delivery.telegram_message_id)) return false;
      r.status=delivery.status=="attempted" ? "pending" : delivery.status; r.message_id=delivery.telegram_message_id; r.next=delivery.next_retry_server;
      if(!Save(r)) return AZFail(error,"service_result_write","result checkpoint failed; attempt remains uncertain"); return true;
   }
   virtual bool Ack(const string id,const string status,const datetime now,AZError &error)
   {
      AZServiceReceipt r; if(!Load(id,r) || r.status!=status || (status!="sent" && status!="rejected" && status!="uncertain")) return AZFail(error,"service_ack_unproven","ack cannot manufacture a delivery receipt"); return true;
   }
   bool Receipt(const string id,AZDelivery &delivery)
   { AZServiceReceipt r; if(!Load(id,r)) return false; delivery.status=r.status; delivery.attempts=(int)r.attempts; delivery.telegram_message_id=r.message_id; delivery.next_retry_server=r.next; return true; }
   int Count(const string status)
   {
      int count=0; string file,body; long h=FileFindFirst(m_home+"delivery/*.receipt",file,FILE_COMMON); if(h==INVALID_HANDLE) return 0;
      do { CAZServiceJson j; string found; if(EnvelopeRead(m_home+"delivery/"+file,body) && j.Parse(body) && j.String(0,"status",found) && found==status) count++; } while(FileFindNext(h,file)); FileFindClose(h); return count;
   }
   string StatusSummary() { return "pending="+IntegerToString(Count("pending"))+",sent="+IntegerToString(Count("sent"))+",failed="+IntegerToString(Count("rejected"))+",uncertain="+IntegerToString(Count("uncertain"))+",expired="+IntegerToString(Count("expired")); }
   bool BindingMatches(const AZBinding &binding) { return m_ready && AZBindingSame(binding,m_binding); }
   string Home() { return m_home; }
};
#endif

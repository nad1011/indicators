#ifndef AZ03_OBSERVE_MQH
#define AZ03_OBSERVE_MQH
#include "Telemetry.mqh"
#include "Migration.mqh"
#include "ServiceInputs.mqh"
// Python's canonical ensure_ascii=True string encoding, including UTF-16 pairs.
string AZObserveString(const string text)
{
   string value="\"";
   for(int i=0;i<StringLen(text);i++)
   {
      ushort c=StringGetCharacter(text,i);
      if(c=='"') value+="\\\""; else if(c=='\\') value+="\\\\";
      else if(c==8) value+="\\b"; else if(c==9) value+="\\t";
      else if(c==10) value+="\\n"; else if(c==12) value+="\\f"; else if(c==13) value+="\\r";
      else if(c<32 || c>126) value+=StringFormat("\\u%04x",(int)c);
      else value+=ShortToString(c);
   }
   return value+"\"";
}
bool AZObserveHash(const string text)
{ if(StringLen(text)!=64) return false; for(int i=0;i<64;i++) if(StringFind("0123456789abcdef",StringSubstr(text,i,1))<0) return false; return true; }
// Recovery reconstructs the entire canonical object after extracting its fields:
// duplicate/unknown/reordered fields or malformed encodings therefore refuse.
bool AZObserveLong(const string text,const string key,long &value)
{
   int at=StringFind(text,"\""+key+"\":"); if(at<0) return false;
   at+=StringLen(key)+3; int end=at;
   while(end<StringLen(text) && StringGetCharacter(text,end)>='0' && StringGetCharacter(text,end)<='9') end++;
   if(end==at || end-at>16) return false;
   string token=StringSubstr(text,at,end-at); value=StringToInteger(token);
   return value>=0 && IntegerToString(value)==token && value<9007199254740992;
}
bool AZObserveText(const string text,const string key,string &value)
{
   value=""; int at=StringFind(text,"\""+key+"\":\""); if(at<0) return false;
   at+=StringLen(key)+4;
   for(int i=at;i<StringLen(text);i++)
   {
      ushort c=StringGetCharacter(text,i); if(c=='"') return true;
      if(c!='\\') { if(c<32) return false; value+=ShortToString(c); continue; }
      if(++i>=StringLen(text)) return false; c=StringGetCharacter(text,i);
      if(c=='"' || c=='\\' || c=='/') value+=ShortToString(c);
      else if(c=='b') value+=ShortToString(8); else if(c=='t') value+=ShortToString(9);
      else if(c=='n') value+=ShortToString(10); else if(c=='f') value+=ShortToString(12); else if(c=='r') value+=ShortToString(13);
      else if(c=='u')
      {
         if(i+4>=StringLen(text)) return false; int code=0;
         for(int j=1;j<=4;j++) { int digit=StringFind("0123456789abcdef",StringSubstr(text,i+j,1)); if(digit<0) return false; code=code*16+digit; }
         value+=ShortToString((ushort)code); i+=4;
      }
      else return false;
   }
   return false;
}
class CAZObserveFile : public CAZTelemetryFile
{
public:
   virtual bool Append(const string name,const string line)
   {
      int h=FileOpen(name,FILE_COMMON|FILE_READ|FILE_WRITE|FILE_BIN|FILE_SHARE_READ); if(h==INVALID_HANDLE) return false;
      uchar bytes[]; StringToCharArray(line+"\n",bytes,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(bytes,ArraySize(bytes)-1);
      ResetLastError(); bool ok=FileSeek(h,0,SEEK_END) && FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes);
      FileFlush(h); ok=ok && GetLastError()==0; FileClose(h); return ok;
   }
};
class CAZObserveWriter
{
private:
   CAZMutableState *m_state; CAZOwnership *m_owner; CAZObserveFile m_native; CAZObserveFile *m_file;
   string m_directory,m_build,m_reference,m_identity,m_previous,m_kind,m_config_id,m_config_version,m_binding,m_setup_ids[];
   long m_sequence,m_last,m_started; bool m_ready,m_failed,m_suspended;
   // Operating clock (set by the Controller only): process-local runtime
   // pointer (no ownership change), retained lineages and checkpoint
   // copy. Gate refuses operating frames outright when any is absent.
   CAZClockRuntime *m_clock_runtime; AZClockLineage m_lineages[]; bool m_lineages_set;
   AZOperatingClockCheckpoint m_checkpoint; bool m_checkpoint_set;
   string Binding(const AZBinding &b)
   { return "{\"login\":"+AZObserveString(b.login)+",\"magic\":"+AZObserveString(b.magic)+",\"server\":"+AZObserveString(b.server)+",\"symbol\":"+AZObserveString(b.symbol)+"}"; }
   string Marker(const string digest) { return "{\"schema\":1,\"sha256\":"+AZObserveString(digest)+"}"; }
   string Migration(const string digest)
   { return "{\"commit_generation\":"+IntegerToString(m_state.value.migration.commit_generation)+",\"commit_sequence\":"+IntegerToString(m_state.value.migration.commit_sequence)+",\"receipt_sha256\":"+AZObserveString(digest)+"}"; }
   string Manifest(const long started)
   {
      return "{\"binding\":"+m_binding+",\"build_hash\":"+AZObserveString(m_build)+",\"config_id\":"+AZObserveString(m_config_id)+
         ",\"config_version\":"+AZObserveString(m_config_version)+",\"heartbeat_interval_seconds\":60,\"migration\":"+m_identity+
         ",\"producer_version\":\"az03-observe-producer-v1\",\"reference_hash\":"+AZObserveString(m_reference)+",\"schema\":\"az03-observe-v1\",\"started_server\":"+IntegerToString(started)+"}";
   }
   string Record(const string kind,const long epoch,const string proof,const string map,const long expires,
      const bool restarted,const long gap_from,const string reason,const string setup,const string hash="")
   {
      string body="{\"binding\":"+m_binding+",\"build_hash\":"+AZObserveString(m_build)+",\"clock_expires_server\":"+IntegerToString(expires)+
         ",\"clock_map_id\":"+AZObserveString(map)+",\"clock_proof_id\":"+AZObserveString(proof)+",\"config_id\":"+AZObserveString(m_config_id)+",\"config_version\":"+AZObserveString(m_config_version);
      if(kind=="gap") body+=",\"gap_from_server\":"+IntegerToString(gap_from)+",\"gap_to_server\":"+IntegerToString(epoch);
      body+=",\"kind\":"+AZObserveString(kind)+",\"migration\":"+m_identity+",\"prev_sha256\":"+AZObserveString(m_previous);
      if(kind=="gap") body+=",\"reason\":"+AZObserveString(reason);
      body+=",\"reference_hash\":"+AZObserveString(m_reference);
      if(kind=="start") body+=",\"restarted\":"+(restarted ? "true" : "false");
      body+=",\"schema\":\"az03-observe-v1\",\"sequence\":"+IntegerToString(m_sequence+1)+",\"server_epoch\":"+IntegerToString(epoch);
      if(kind=="accepted_setup") body+=",\"setup_id\":"+AZObserveString(setup);
      if(StringLen(hash)>0) body+=",\"sha256\":"+AZObserveString(hash);
      return body+"}";
   }
   bool Receipt(const string raw,const bool current,AZError &error)
   {
      long sequence=0,generation=0; string payload,checkpoint; uchar bytes[]; AZState expected=m_state.value;
      if(!AZMigrationJsonLong(raw,"journal_sequence",sequence,error) || !AZMigrationJsonLong(raw,"owner_generation",generation,error) ||
         !AZMigrationJsonText(raw,"journal_payload_sha256",payload,error) || !AZObserveHash(payload) ||
         sequence<expected.migration.commit_sequence || generation<expected.migration.commit_generation ||
         (current && (generation!=m_owner.Generation() || sequence>expected.journal.sequence)) ||
         !AZMigrationCheckpointBytes(expected.migration,bytes,error) || !AZBinaryDigest(bytes,checkpoint))
         return AZFail(error,"observe_migration_receipt","complete original/current committed native receipt required");
      expected.journal.sequence=sequence; expected.journal.owner_generation=generation;
      if(raw!=AZMigrationReceiptJson(expected,m_build,payload,checkpoint))
         return AZFail(error,"observe_migration_identity","migration receipt binding/build/checkpoint/original commit identity differs");
      return true;
   }
   bool Identity(AZError &error)
   {
      string raw,marker,digest;
      if(!m_file.Read(m_owner.Directory()+"migration.commit.json",raw) || !Receipt(raw,true,error) || !AZTextDigest(raw,digest) ||
         !m_file.Read(m_owner.Directory()+"migration.commit.json.commit",marker))
         return AZFail(error,"observe_migration_receipt","fresh current native migration receipt pair required");
      long sequence=0,generation=0;
      if(!AZMigrationJsonLong(raw,"journal_sequence",sequence,error) || !AZMigrationJsonLong(raw,"owner_generation",generation,error) ||
         marker!="{\"schema\":1,\"sha256\":"+AZJsonString(digest)+",\"sequence\":"+IntegerToString(sequence)+",\"owner_generation\":"+IntegerToString(generation)+"}")
         return AZFail(error,"observe_migration_marker","current native migration receipt checksum marker differs");
      string archive=m_directory+"migration.receipt.json",saved,saved_marker,saved_hash;
      if(FileIsExist(archive,FILE_COMMON) || FileIsExist(m_directory+"migration.receipt.commit.json",FILE_COMMON))
      {
         if(!m_file.Read(archive,saved) || !Receipt(saved,false,error) || !AZTextDigest(saved,saved_hash) ||
            !m_file.Read(m_directory+"migration.receipt.commit.json",saved_marker) || saved_marker!=Marker(saved_hash))
            return AZFail(error,"observe_migration_archive","immutable original receipt archive missing, changed or unbound");
      }
      else
      {
         if(FileIsExist(m_directory+"manifest.json",FILE_COMMON) || FileIsExist(m_directory+"records.jsonl",FILE_COMMON))
            return AZFail(error,"observe_migration_archive","existing Observe chain lost its original receipt archive");
         saved_hash=digest;
         if(!m_file.Replace(archive,raw) || !m_file.Replace(m_directory+"migration.receipt.commit.json",Marker(saved_hash)))
            return AZFail(error,"observe_write","original receipt archive publication failed");
      }
      string identity=Migration(saved_hash);
      if(m_ready && identity!=m_identity) return AZFail(error,"observe_migration_identity","original migration identity changed during collection");
      m_identity=identity; return true;
   }
   bool Gate(const AZServiceSnapshot &service,const AZAccountSnapshot &account,AZError &error)
   {
      if(CheckPointer(m_state)==POINTER_INVALID || CheckPointer(m_owner)==POINTER_INVALID || !m_owner.Held() ||
         m_state.value.journal.sequence<=0 || m_state.value.journal.owner_generation!=m_owner.Generation())
         return AZFail(error,"observe_owner","owned committed current-generation state required");
      AZState state=m_state.value; AZLocalConfiguration c=state.controls.configuration;
      if(!AZBindingValid(state.envelope.binding) || !AZBindingSame(account.envelope.binding,state.envelope.binding) ||
         !account.connected || !account.complete || account.server_epoch<=0)
         return AZFail(error,"observe_account","fresh connected complete bound broker snapshot required");
      if(state.controls.requested_mode!="Observe" || !c.confirmed || !AZBindingSame(c.binding,state.envelope.binding) ||
         c.build_hash!=m_build || c.reference_hash!=m_reference || StringLen(c.id)==0 || StringLen(c.version)==0)
         return AZFail(error,"observe_configuration","confirmed bound Observe configuration/build/reference required");
      if(m_ready && (Binding(c.binding)!=m_binding || c.id!=m_config_id || c.version!=m_config_version))
         return AZFail(error,"observe_configuration_changed","existing collection identity is immutable");
      if(state.migration.phase!="committed_native" || state.migration.commit_sequence<=0 || state.migration.commit_generation<=0 ||
         state.migration.commit_sequence>=9007199254740992 || state.migration.commit_generation>=9007199254740992)
         return AZFail(error,"observe_migration","actual committed_native migration required");
      if(!AZObserveHash(state.migration.artifact_hash) || state.migration.reference_sha256!=m_reference ||
         !AZObserveHash(state.migration.projection_sha256) || !AZObserveHash(state.migration.source_archive_sha256) ||
         StringLen(state.migration.source_home)==0)
         return AZFail(error,"observe_migration_provenance","complete migration source/artifact/reference provenance required");
      datetime utc=0;
      // Operating frames require the bound runtime, lineages and
      // checkpoint and validate through the runtime-taking overload plus
      // the effective view; absent runtime/lineages, refuse fail-closed
      // (never fall back to historical). Historical frames keep the old
      // path byte-for-byte.
      if(AZServiceHasOperating(service))
      {
         if(CheckPointer(m_clock_runtime)==POINTER_INVALID || !m_lineages_set || !m_checkpoint_set)
            return AZFail(error,"observe_operating_unbound","operating service requires bound runtime, lineages and checkpoint");
         AZClockMap effective;
         if(!AZOperatingView(c.clock,m_lineages,effective,error)) return false;
         if(!account.quote_ready || !AZServiceClock(service,c,m_checkpoint,m_clock_runtime,account.quote,error) || !AZMapTime(account.server_epoch,effective,utc,error) ||
            service.produced_server<=0 || service.produced_server>account.server_epoch || account.server_epoch>=service.expires_server)
            return AZFail(error,"observe_clock","current bound native operating service clock required; never infer local time");
      }
      else if(!AZServiceClock(service,c,account.server_epoch,error) || !AZMapTime(account.server_epoch,c.clock,utc,error) ||
         service.produced_server<=0 || service.produced_server>account.server_epoch || account.server_epoch>=service.expires_server)
         return AZFail(error,"observe_clock","current bound native service clock required; never infer local time");
      if(!m_ready) { m_binding=Binding(c.binding); m_config_id=c.id; m_config_version=c.version; }
      FolderCreate(m_directory,FILE_COMMON); return Identity(error);
   }
   bool Seen(const string id)
   { for(int i=0;i<ArraySize(m_setup_ids);i++) if(m_setup_ids[i]==id) return true; return false; }
   void Remember(const string id)
   { int n=ArraySize(m_setup_ids); ArrayResize(m_setup_ids,n+1); m_setup_ids[n]=id; }
   bool Append(const string kind,const long epoch,const AZServiceSnapshot &service,AZError &error,
      const bool restarted=false,const long gap_from=0,const string reason="",const string setup="")
   {
      if(m_failed || epoch<m_last || (kind=="gap" && gap_from>=epoch))
         return AZFail(error,"observe_sequence","backwards epoch, empty gap or uncertain writer; restart with preserved files");
      string body=Record(kind,epoch,service.clock_proof_id,service.clock.id,service.clock_expires_server,restarted,gap_from,reason,setup),digest;
      if(!AZTextDigest(body,digest) || !m_file.Append(m_directory+"records.jsonl",Record(kind,epoch,service.clock_proof_id,service.clock.id,service.clock_expires_server,restarted,gap_from,reason,setup,digest)))
      { m_failed=true; return AZFail(error,"observe_append","uncertain durable append; preserved prefix must be verified on restart"); }
      m_sequence++; m_previous=digest; m_last=epoch; m_kind=kind;
      if(kind=="accepted_setup") Remember(setup); return true;
   }
   bool Recover(AZError &error)
   {
      m_sequence=0; m_last=0; m_kind=""; m_previous="0000000000000000000000000000000000000000000000000000000000000000";
      string manifest,marker,raw,digest;
      if(!m_file.Read(m_directory+"manifest.json",manifest) || !m_file.Read(m_directory+"manifest.commit.json",marker) ||
         !AZTextDigest(manifest,digest) || marker!=Marker(digest) || !AZObserveLong(manifest,"started_server",m_started) ||
         m_started<=0 || manifest!=Manifest(m_started) || !m_file.Read(m_directory+"records.jsonl",raw) ||
         StringLen(raw)==0 || StringSubstr(raw,StringLen(raw)-1)!="\n")
         return AZFail(error,"observe_manifest","bound canonical manifest/committed newline-terminated chain required");
      int start=0; string session="closed"; ArrayResize(m_setup_ids,0);
      while(start<StringLen(raw))
      {
         int end=StringFind(raw,"\n",start); string line=StringSubstr(raw,start,end-start); start=end+1;
         long epoch=0,expires=0,gap=0,gap_to=0; string kind,proof,map,hash,reason="",setup="";
         bool restarted=StringFind(line,"\"restarted\":true")>=0;
         if(!AZObserveLong(line,"server_epoch",epoch) || epoch<=0 || epoch<m_last || !AZObserveLong(line,"clock_expires_server",expires) ||
            expires<=epoch || expires>epoch+600 || !AZObserveText(line,"clock_proof_id",proof) || proof=="" ||
            !AZObserveText(line,"clock_map_id",map) || map=="" || !AZObserveText(line,"kind",kind) || !AZObserveText(line,"sha256",hash) || !AZObserveHash(hash))
            return AZFail(error,"observe_chain","invalid clock/epoch/hash fields in preserved chain");
         if(kind=="start")
         {
            if(session=="open" || (m_sequence==0 && (restarted || epoch!=m_started)) || (m_sequence>0 && !restarted))
               return AZFail(error,"observe_session","invalid initial/resumed start in preserved chain");
            session="open";
         }
         else if(kind=="gap")
         {
            if(session!="open" || !AZObserveLong(line,"gap_from_server",gap) || gap!=m_last || gap>=epoch ||
               !AZObserveLong(line,"gap_to_server",gap_to) || gap_to!=epoch || !AZObserveText(line,"reason",reason) || reason=="")
               return AZFail(error,"observe_session","invalid anchored gap in preserved chain");
            session="gap_pending";
         }
         else if(kind=="stop" || kind=="heartbeat" || kind=="rollover" || kind=="accepted_setup")
         {
            if(session=="closed") return AZFail(error,"observe_session","coverage annotation outside an open session");
            if(kind=="accepted_setup" && (!AZObserveText(line,"setup_id",setup) || setup=="" || Seen(setup)))
               return AZFail(error,"observe_session","accepted setup identity missing or duplicate");
            session=kind=="stop" ? "closed" : "open";
         }
         else return AZFail(error,"observe_kind","unknown record kind in preserved chain");
         string body=Record(kind,epoch,proof,map,expires,restarted,gap,reason,setup),actual;
         if(!AZTextDigest(body,actual) || hash!=actual || line!=Record(kind,epoch,proof,map,expires,restarted,gap,reason,setup,hash))
            return AZFail(error,"observe_chain","canonical bytes, full binding, sequence or SHA chain mismatch; never repair");
         m_sequence++; m_previous=hash; m_last=epoch; m_kind=kind; if(kind=="accepted_setup") Remember(setup);
      }
      return m_sequence>0;
   }
   bool Open(const AZServiceSnapshot &service,const long epoch,AZError &error)
   {
      bool exists=FileIsExist(m_directory+"manifest.json",FILE_COMMON) || FileIsExist(m_directory+"manifest.commit.json",FILE_COMMON) || FileIsExist(m_directory+"records.jsonl",FILE_COMMON);
      if(exists)
      {
         if(!Recover(error)) { m_failed=true; return false; }
         if(epoch<m_last) return AZFail(error,"observe_sequence","restart cannot move server epoch backwards");
         if(m_kind!="stop" && m_kind!="gap" && !Append("gap",epoch,service,error,false,m_last,"restart_unclosed")) return false;
         if(!Append("start",epoch,service,error,true)) return false;
      }
      else
      {
         m_started=epoch; string manifest=Manifest(epoch),digest;
         if(!AZTextDigest(manifest,digest) || !m_file.Replace(m_directory+"manifest.json",manifest) ||
            !m_file.Replace(m_directory+"manifest.commit.json",Marker(digest)) || !Append("start",epoch,service,error))
         { m_failed=true; return AZFail(error,"observe_create","incomplete first publication preserved; collection refused"); }
      }
      m_ready=true; m_suspended=false; return true;
   }
public:
   CAZObserveWriter() { m_state=NULL; m_owner=NULL; m_file=NULL; m_sequence=0; m_last=0; m_started=0; m_ready=false; m_failed=false; m_suspended=false; m_clock_runtime=NULL; m_lineages_set=false; m_checkpoint_set=false; }
   // Operating wiring (Controller only; pointer ownership unchanged).
   void SetClockRuntime(CAZClockRuntime *runtime) { m_clock_runtime=runtime; }
   void SetOperatingCheckpoint(const AZOperatingClockCheckpoint &checkpoint) { m_checkpoint=checkpoint; m_checkpoint_set=true; }
   bool SetOperatingLineages(const AZClockLineage &lineages[],AZError &error)
   {
      if(CheckPointer(m_state)==POINTER_INVALID) return AZFail(error,"observe_unbound","operating lineages require bound state");
      AZClockMap effective; if(!AZOperatingView(m_state.value.controls.configuration.clock,lineages,effective,error)) return false;
      int n=ArraySize(lineages); ArrayResize(m_lineages,n); for(int i=0;i<n;i++) m_lineages[i]=lineages[i];
      m_lineages_set=true; return true;
   }
   bool Configure(CAZMutableState *state,CAZOwnership *owner,const string build,const string reference,AZError &error,CAZObserveFile *file=NULL)
   {
      if(m_ready || CheckPointer(state)==POINTER_INVALID || CheckPointer(owner)==POINTER_INVALID || !owner.Held() || !AZObserveHash(build) || !AZObserveHash(reference))
         return AZFail(error,"observe_configuration","owned writer and lowercase SHA256 build/reference required");
      m_state=state; m_owner=owner; m_build=build; m_reference=reference; m_directory=owner.Directory()+"observe/";
      m_file=file==NULL ? GetPointer(m_native) : file; m_sequence=0; m_last=0; m_started=0; m_kind="";
      m_previous="0000000000000000000000000000000000000000000000000000000000000000"; ArrayResize(m_setup_ids,0); m_failed=false; m_suspended=false; return true;
   }
   void Suspend() { m_suspended=true; }
   bool Pump(const AZServiceSnapshot &service,const AZAccountSnapshot &account,AZError &error)
   {
      if(m_failed) return AZFail(error,"observe_uncertain","preserved writer requires restart verification");
      if(!Gate(service,account,error)) { m_suspended=true; return false; }
      long now=account.server_epoch;
      if(!m_ready) return Open(service,now,error);
      if(m_kind=="stop") return AZFail(error,"observe_stopped","closed writer requires restart verification");
      if(now<m_last) { m_suspended=true; return AZFail(error,"observe_sequence","server epoch moved backwards"); }
      bool gap=m_suspended || now-m_last>180; long prior=m_last;
      if(gap && now>m_last)
      { if(!Append("gap",now,service,error,false,m_last,m_suspended ? "evidence_unavailable" : "heartbeat_late")) return false; }
      if(gap && now==prior) return AZFail(error,"observe_gap_wait","positive observed interval required to record evidence outage");
      bool rollover=!gap && now/86400==prior/86400+1;
      if(gap || rollover || now-m_last>=60)
      {
         if(!Append("heartbeat",now,service,error)) return false;
         if(rollover && !Append("rollover",now,service,error)) return false;
      }
      m_suspended=false; return true;
   }
   bool AcceptedSetup(const AZServiceSnapshot &service,const AZAccountSnapshot &account,const string id,AZError &error)
   {
      if(!Pump(service,account,error)) return false;
      bool committed=false;
      for(int i=0;i<ArraySize(m_state.value.pending_events);i++)
      { AZEventRecord r=m_state.value.pending_events[i]; if(r.journal_sequence<=m_state.value.journal.sequence && r.event.name=="setup_selected" && r.event.setup_id==id && r.event.server_msc==account.server_epoch*1000) committed=true; }
      if(StringLen(id)==0 || !committed) return AZFail(error,"observe_setup","fresh committed Controller setup_selected event required");
      return Seen(id) || Append("accepted_setup",account.server_epoch,service,error,false,0,"",id);
   }
   bool Stop(const AZServiceSnapshot &service,const AZAccountSnapshot &account,AZError &error)
   {
      if(!m_ready) return true;
      if(!Pump(service,account,error)) return false;
      return Append("stop",account.server_epoch,service,error);
   }
};
#endif

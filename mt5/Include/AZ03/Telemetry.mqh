#ifndef AZ03_TELEMETRY_MQH
#define AZ03_TELEMETRY_MQH
#include "Execution.mqh"
string AZTelemetryBinding(const AZBinding &b)
{ return "{\"server\":"+AZJsonString(b.server)+",\"login\":"+AZJsonString(b.login)+",\"symbol\":"+AZJsonString(b.symbol)+",\"magic\":"+AZJsonString(b.magic)+"}"; }
string AZTelemetryNumber(const double value)
{ AZError error; string text; return AZPythonFloat(value,text,error) ? text : "null"; }
string AZTelemetryName(const long sequence) { return StringFormat("%020I64d",sequence); }
bool AZTextDigest(const string text,string &digest)
{ uchar bytes[]; StringToCharArray(text,bytes,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(bytes,ArraySize(bytes)-1); return AZBinaryDigest(bytes,digest); }
class CAZTelemetryFile
{
public:
   virtual bool Write(const string name,const string text)
   {
      int h=FileOpen(name,FILE_COMMON|FILE_WRITE|FILE_BIN); if(h==INVALID_HANDLE) return false;
      uchar bytes[]; StringToCharArray(text,bytes,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(bytes,ArraySize(bytes)-1);
      ResetLastError(); bool ok=ArraySize(bytes)==0 || FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes);
      FileFlush(h); ok=ok && GetLastError()==0; FileClose(h); return ok;
   }
   virtual bool Append(const string name,const string line)
   {
      int h=FileOpen(name,FILE_COMMON|FILE_READ|FILE_WRITE|FILE_BIN|FILE_SHARE_READ); if(h==INVALID_HANDLE) return false;
      uchar bytes[]; StringToCharArray(line+"\r\n",bytes,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(bytes,ArraySize(bytes)-1);
      ResetLastError(); bool ok=FileSeek(h,0,SEEK_END) && FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes);
      FileFlush(h); ok=ok && GetLastError()==0; FileClose(h); return ok;
   }
   bool Read(const string name,string &text)
   {
      text=""; int h=FileOpen(name,FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE); if(h==INVALID_HANDLE) return false;
      ulong size=FileSize(h); bool ok=size<=67108864; uchar bytes[];
      if(ok) { ArrayResize(bytes,(int)size); ok=FileReadArray(h,bytes,0,(int)size)==size; }
      FileClose(h); if(ok) text=CharArrayToString(bytes,0,ArraySize(bytes),CP_UTF8); return ok;
   }
   bool Replace(const string name,const string text)
   { return Write(name+".tmp",text) && FileMove(name+".tmp",FILE_COMMON,name,FILE_COMMON|FILE_REWRITE); }
};
class CAZTelemetry
{
private:
   string m_directory,m_build,m_reference; CAZMutableState *m_state; CAZOwnership *m_owner;
   CAZTelemetryFile m_native; CAZTelemetryFile *m_file; long m_stream_sequence; bool m_stream_ready,m_account_ready;
   AZAccountSnapshot m_account; string m_clock_proof; long m_clock_expires,m_publication_sequence;
   bool m_activation_installed,m_activation_latched,m_activation_staged;
   long m_activation_expires; string m_activation_reason;
   // Operating view for read-only health UTC mapping only; published
   // clock id/version stay the configuration values.
   AZClockMap m_effective; bool m_use_effective;
   string Marker(const long sequence,const string digest)
   { return "{\"schema\":1,\"sequence\":"+IntegerToString(sequence)+",\"sha256\":"+AZJsonString(digest)+"}"; }
   string SnapshotMarker(const long sequence,const long generation,const long publication,const string digest)
   { return "{\"schema\":1,\"sequence\":"+IntegerToString(sequence)+",\"owner_generation\":"+IntegerToString(generation)+
      ",\"publication_sequence\":"+IntegerToString(publication)+",\"sha256\":"+AZJsonString(digest)+"}"; }
   bool Committed(const string name,const string body,const long sequence,AZError &error)
   {
      string digest,existing; if(!AZTextDigest(body,digest)) return AZFail(error,"telemetry_hash","UTF8 payload hash failed");
      if(FileIsExist(name,FILE_COMMON))
      { if(!m_file.Read(name,existing) || existing!=body) return AZFail(error,"telemetry_conflict","existing immutable publication differs"); }
      else if(!m_file.Replace(name,body)) return AZFail(error,"telemetry_write","publication replacement failed");
      string marker=Marker(sequence,digest);
      if(!m_file.Replace(name+".commit",marker)) return AZFail(error,"telemetry_commit","publication commit marker failed");
      return true;
   }
   bool Verified(const string name,const long sequence,string &body)
   {
      string marker,digest; bool read=m_file.Read(name,body),committed=m_file.Read(name+".commit",marker),hashed=AZTextDigest(body,digest);
      bool same=marker==Marker(sequence,digest);
      return read && committed && hashed && same;
   }
   string Record(const AZEventRecord &record,const string event_json)
   {
      string digest; AZTextDigest(event_json,digest);
      return "{\"schema\":1,\"sequence\":"+IntegerToString(record.sequence)+",\"journal_sequence\":"+IntegerToString(record.journal_sequence)+
         ",\"ea_version\":\"1.00\",\"build_hash\":"+AZJsonString(m_build)+",\"reference_hash\":"+AZJsonString(m_reference)+
         ",\"sha256\":"+AZJsonString(digest)+",\"event_json\":"+AZJsonString(event_json)+"}";
   }
   bool RecoverStream(AZError &error)
   {
      m_stream_sequence=0; m_stream_ready=false; string name=m_directory+"events.jsonl";
      if(!FileIsExist(name,FILE_COMMON)) { m_stream_ready=true; return true; }
      int h=FileOpen(name,FILE_COMMON|FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE,0,CP_UTF8);
      if(h==INVALID_HANDLE) return AZFail(error,"telemetry_read","event prefix unavailable");
      bool tail=false,corrupt=false;
      while(!FileIsEnding(h))
      {
         string line=FileReadString(h),expected;
         long next=m_stream_sequence+1;
         if(!Verified(m_directory+"outbox/"+AZTelemetryName(next)+".json",next,expected) || line!=expected)
         { tail=FileIsEnding(h); corrupt=!tail; break; }
         m_stream_sequence=next;
      }
      FileClose(h);
      string raw; if(m_file.Read(name,raw) && StringLen(raw)>0 && StringSubstr(raw,StringLen(raw)-2)!="\r\n") tail=true;
      if(corrupt) return AZFail(error,"telemetry_stream_corrupt","non-tail event corruption preserved; inspect local files");
      if(tail)
      {
         // Preserve the torn file. Rebuild only a proven immutable outbox prefix.
         string archived=m_directory+"events.uncertain-"+IntegerToString((long)GetMicrosecondCount())+".jsonl";
         if(!FileMove(name,FILE_COMMON,archived,FILE_COMMON)) return AZFail(error,"telemetry_rotation","cannot preserve uncertain event tail");
         if(!m_file.Write(name,"")) return AZFail(error,"telemetry_rebuild","cannot start derived event prefix");
         for(long i=1;i<=m_stream_sequence;i++)
         { string body; if(!Verified(m_directory+"outbox/"+AZTelemetryName(i)+".json",i,body) || !m_file.Append(name,body)) return AZFail(error,"telemetry_rebuild","committed prefix rebuild failed"); }
      }
      m_stream_ready=true; return true;
   }
   string Components(const AZHealth &health)
   {
      string result="[";
      for(int i=0;i<ArraySize(health.components);i++)
      {
         AZComponentState c=health.components[i]; if(i>0) result+=",";
         result+="{\"name\":"+AZJsonString(c.name)+",\"capability\":"+AZJsonString(c.capability)+",\"status\":"+AZJsonString(c.status)+
            ",\"reason\":"+AZJsonString(c.reason)+",\"recovery\":"+AZJsonString(c.recovery)+",\"first_server\":"+IntegerToString(c.first_server)+
            ",\"last_server\":"+IntegerToString(c.last_server)+",\"last_good_server\":"+IntegerToString(c.last_good_server)+"}";
      }
      return result+"]";
   }
   string Positions(const AZState &state)
   {
      string result="[";
      for(int i=0;i<ArraySize(state.positions);i++)
      {
         AZPositionState p=state.positions[i]; if(i>0) result+=",";
         result+="{\"ticket\":"+AZJsonString(p.ticket)+",\"identifier\":"+AZJsonString(p.identifier)+",\"order_id\":"+AZJsonString(p.order_id)+
            ",\"setup_id\":"+AZJsonString(p.setup_id)+",\"direction\":"+AZJsonString(p.direction)+",\"lots\":"+AZTelemetryNumber(p.lots)+
            ",\"entry\":"+AZTelemetryNumber(p.entry)+",\"original_sl\":"+AZTelemetryNumber(p.initial_stop)+",\"sl\":"+AZTelemetryNumber(p.current_stop)+
            ",\"tp\":"+AZTelemetryNumber(p.target)+",\"price_risk_usd\":"+AZTelemetryNumber(p.price_loss)+",\"original_atr\":"+AZTelemetryNumber(p.original_atr)+
            ",\"earned\":"+(p.prior_above_one ? "true" : "false")+",\"be_signal_close_server\":"+IntegerToString(p.be_signal_close)+
            ",\"managed_close_server\":"+IntegerToString(p.managed_close)+",\"be_policy_id\":"+AZJsonString(p.be_policy.id)+"}";
      }
      return result+"]";
   }
   string AccountRisk(const AZState &state)
   {
      double remaining=0,future=0,reserved=0,margins=0;
      bool known=m_account_ready && m_account.complete && m_account.entry_ready && ArraySize(m_account.orders)==0;
      for(int i=0;i<ArraySize(m_account.positions);i++)
      {
         AZBrokerPosition p=m_account.positions[i];
         if(!p.valuation_ready || !AZNonnegative(p.remaining_price_loss) || !AZNonnegative(p.future_cost_reserve) || !AZNonnegative(p.margin)) known=false;
         remaining+=p.remaining_price_loss; future+=p.future_cost_reserve; margins+=p.margin;
      }
      for(int i=0;i<ArraySize(state.intents);i++)
      { AZIntent p=state.intents[i]; if(p.action=="entry" && (p.status=="prepared" || p.status=="unknown")) reserved+=p.plan.planned_price_loss+p.plan.cost_reserve; }
      AZDailyEvidence baseline=state.controls.baseline;
      bool daily=known && baseline.verified && baseline.day==m_account.day && baseline.valid_until_server>m_account.server_epoch;
      double conservative=MathMin(m_account.balance,m_account.equity),loss=remaining+future+reserved;
      double daily_floor=MathMax(baseline.starting_balance,baseline.starting_equity)*(1-baseline.daily_fraction);
      return "{\"valuation_known\":"+(known ? "true" : "false")+",\"baseline_current\":"+(daily ? "true" : "false")+
         ",\"remaining_price_loss_usd\":"+(known ? AZTelemetryNumber(remaining) : "null")+",\"future_cost_reserve_usd\":"+(known ? AZTelemetryNumber(future) : "null")+
         ",\"unresolved_entry_reserve_usd\":"+AZTelemetryNumber(reserved)+",\"aggregate_stop_loss_usd\":"+(known ? AZTelemetryNumber(loss) : "null")+
         ",\"daily_headroom_usd\":"+(daily ? AZTelemetryNumber(conservative-loss-daily_floor-baseline.operational_buffer) : "null")+
         ",\"total_headroom_usd\":"+(daily ? AZTelemetryNumber(conservative-loss-baseline.total_floor-baseline.operational_buffer) : "null")+
         ",\"margin_headroom_usd\":"+(daily ? AZTelemetryNumber(MathMin(m_account.free_margin,conservative-MathMax(m_account.margin,margins))-loss-baseline.operational_buffer) : "null")+"}";
   }
public:
   bool SetOperatingView(const AZClockLineage &lineages[],AZError &error)
   {
      if(CheckPointer(m_state)==POINTER_INVALID) return AZFail(error,"telemetry_unbound","operating view requires bound state");
      AZClockMap effective; if(!AZOperatingView(m_state.value.controls.configuration.clock,lineages,effective,error)) return false;
      m_effective=effective; m_use_effective=true; return true;
   }
   CAZTelemetry() { m_state=NULL; m_owner=NULL; m_file=GetPointer(m_native); m_stream_sequence=0; m_stream_ready=false; m_account_ready=false; m_clock_expires=0; m_publication_sequence=0;
      m_activation_installed=false; m_activation_latched=false; m_activation_staged=false; m_activation_expires=0; m_activation_reason="observe_release_pending"; }
   bool Configure(const string root,const AZBinding &binding,CAZMutableState *state,CAZOwnership *owner,const string build,const string reference,AZError &error,CAZTelemetryFile *file=NULL)
   {
      if(!AZStorageDirectory(root,binding,m_directory,error) || CheckPointer(state)==POINTER_INVALID || CheckPointer(owner)==POINTER_INVALID ||
         !owner.Held() || owner.Directory()!=m_directory || StringLen(build)!=64 || StringLen(reference)!=64)
         return AZFail(error,"telemetry_binding","owned exact namespace and build/reference hashes required");
      m_state=state; m_owner=owner; m_build=build; m_reference=reference; m_file=file==NULL ? GetPointer(m_native) : file;
      FolderCreate(m_directory+"outbox",FILE_COMMON);
      if(!RecoverStream(error)) return false;
      // events.jsonl is a derived stream. A missing/rotated file can be rebuilt
      // only from the exact already-acknowledged immutable committed outbox.
      for(long i=m_stream_sequence+1;i<=state.value.published_sequence;i++)
      {
         string body; if(!Verified(m_directory+"outbox/"+AZTelemetryName(i)+".json",i,body) || !m_file.Append(m_directory+"events.jsonl",body))
            return AZFail(error,"telemetry_acknowledged_prefix_missing","acknowledged outbox proof unavailable; no reset permitted");
         m_stream_sequence=i;
      }
      return true;
   }
   void SetAccount(const AZAccountSnapshot &account) { m_account=account; m_account_ready=true; }
   void SetClockEvidence(const string id,const long expires) { m_clock_proof=id; m_clock_expires=expires; }
   void SetActivationEvidence(const bool installed,const bool latched,const bool staged,const long expires,const string reason)
   { m_activation_installed=installed; m_activation_latched=latched; m_activation_staged=staged; m_activation_expires=expires; m_activation_reason=reason; }
   long StreamSequence() { return m_stream_sequence; }
   bool Append(const AZEvent &event,AZError &error)
   {
      if(CheckPointer(m_state)==POINTER_INVALID || !m_owner.Held() || !m_stream_ready) return AZFail(error,"telemetry_unavailable","owned recovered publication session required");
      int found=-1; for(int i=0;i<ArraySize(m_state.value.pending_events);i++) if(m_state.value.pending_events[i].event.id==event.id) found=i;
      if(found<0) return AZFail(error,"telemetry_uncommitted","event must already belong to durable state transaction");
      AZEventRecord record=m_state.value.pending_events[found]; string json;
      if(record.journal_sequence>m_state.value.journal.sequence || !AZEncodeEvent(record.event,json,error)) return AZFail(error,"telemetry_uncommitted","uncommitted event acknowledgement forbidden");
      string body=Record(record,json),name=m_directory+"outbox/"+AZTelemetryName(record.sequence)+".json";
      if(record.sequence>m_stream_sequence+1) return AZFail(error,"telemetry_sequence","event prefix must publish in order");
      if(!Committed(name,body,record.sequence,error)) return false;
      if(record.sequence<=m_stream_sequence) return true; // append-before-ack crash, exact immutable identity verified.
      if(!m_file.Append(m_directory+"events.jsonl",body)) { m_stream_ready=false; return AZFail(error,"telemetry_append","uncertain append; recover prefix before retry"); }
      m_stream_sequence=record.sequence; return true;
   }
   bool Pump(long &through,AZError &error)
   {
      through=m_state.value.published_sequence; int count=(int)MathMin(16,ArraySize(m_state.value.pending_events));
      for(int i=0;i<count;i++) { if(!Append(m_state.value.pending_events[i].event,error)) return false; through=m_state.value.pending_events[i].sequence; }
      return true;
   }
   bool Publish(const AZState &state,const AZHealth &health,AZError &error)
   {
      if(CheckPointer(m_owner)==POINTER_INVALID || !m_owner.Held() || state.journal.sequence<=0 ||
         !AZBindingSame(state.envelope.binding,m_state.value.envelope.binding) || state.journal.sequence!=m_state.value.journal.sequence)
         return AZFail(error,"telemetry_uncommitted","only authoritative committed state may publish");
      long generation=m_owner.Generation(),publication=++m_publication_sequence,uptime=(long)GetTickCount64();
      string account="null",manual="[",intents="[",account_positions="[",orders="[";
      if(m_account_ready)
      {
         account="{\"currency\":"+AZJsonString(m_account.currency)+",\"balance\":"+AZTelemetryNumber(m_account.balance)+",\"equity\":"+AZTelemetryNumber(m_account.equity)+
            ",\"margin\":"+AZTelemetryNumber(m_account.margin)+",\"free_margin\":"+AZTelemetryNumber(m_account.free_margin)+",\"digits\":"+IntegerToString(ArraySize(m_account.economics)>0 ? m_account.economics[0].spec.digits : 0)+
            ",\"bid\":"+(m_account.quote_ready ? AZTelemetryNumber(m_account.quote.bid) : "null")+",\"ask\":"+(m_account.quote_ready ? AZTelemetryNumber(m_account.quote.ask) : "null")+
            // Task 14: AZAccountSnapshot.complete is the snapshot account
            // completeness flag the Python finalizer requires; it was
            // previously omitted here, so a real snapshot could never
            // satisfy finalize-observe. It is not history_complete.
            ",\"complete\":"+(m_account.complete ? "true" : "false")+
            ",\"quote_ready\":"+(m_account.quote_ready ? "true" : "false")+",\"connected\":"+(m_account.connected ? "true" : "false")+
            ",\"trade_allowed\":"+(m_account.trade_allowed ? "true" : "false")+",\"expert_allowed\":"+(m_account.expert_allowed ? "true" : "false")+
            ",\"quote_reason\":"+AZJsonString(m_account.quote_error.code)+",\"snapshot_digest\":"+AZJsonString(m_account.content_digest)+"}";
         for(int i=0;i<ArraySize(m_account.positions);i++)
         { AZBrokerPosition p=m_account.positions[i]; if(i>0) account_positions+=","; account_positions+="{\"ticket\":"+AZJsonString(p.ticket)+",\"identifier\":"+AZJsonString(p.identifier)+",\"symbol\":"+AZJsonString(p.symbol)+",\"magic\":"+AZJsonString(p.magic)+",\"direction\":"+AZJsonString(p.direction)+",\"lots\":"+AZTelemetryNumber(p.lots)+",\"entry\":"+AZTelemetryNumber(p.entry)+",\"sl\":"+AZTelemetryNumber(p.stop)+",\"tp\":"+AZTelemetryNumber(p.target)+",\"accrued_swap\":"+AZTelemetryNumber(p.accrued_swap)+",\"quote_ready\":"+(p.quote_ready ? "true" : "false")+",\"spec_ready\":"+(p.spec_ready ? "true" : "false")+",\"valuation_ready\":"+(p.valuation_ready ? "true" : "false")+"}"; }
         for(int i=0;i<ArraySize(m_account.orders);i++)
         { if(i>0) orders+=","; orders+="{\"ticket\":"+AZJsonString(m_account.orders[i].ticket)+",\"symbol\":"+AZJsonString(m_account.orders[i].symbol)+",\"lots\":"+AZTelemetryNumber(m_account.orders[i].lots)+"}"; }
      }
      for(int i=0;i<ArraySize(state.manual);i++)
      { AZManualRecord r=state.manual[i]; if(i>0) manual+=","; manual+="{\"consent_id\":"+AZJsonString(r.consent.id)+",\"ticket\":"+AZJsonString(r.consent.ticket)+",\"identifier\":"+AZJsonString(r.consent.identifier)+",\"status\":"+AZJsonString(r.status)+",\"reason\":"+AZJsonString(r.reason)+",\"amendment_phase\":"+AZJsonString(r.amendment_phase)+",\"expected_sl\":"+AZTelemetryNumber(r.expected_stop)+",\"pending_sl\":"+AZTelemetryNumber(r.pending_sl)+"}"; }
      for(int i=0;i<ArraySize(state.intents);i++)
      { AZIntent p=state.intents[i]; if(i>0) intents+=","; intents+="{\"id\":"+AZJsonString(p.id)+",\"setup_id\":"+AZJsonString(p.setup_id)+",\"action\":"+AZJsonString(p.action)+",\"status\":"+AZJsonString(p.status)+",\"order_id\":"+AZJsonString(p.order_id)+",\"position_id\":"+AZJsonString(p.position_id)+",\"planned_price_loss_usd\":"+AZTelemetryNumber(p.plan.planned_price_loss)+",\"cost_reserve_usd\":"+AZTelemetryNumber(p.plan.cost_reserve)+",\"created_server\":"+IntegerToString(p.created_server)+
         ",\"result_seen\":"+(p.result_seen ? "true" : "false")+",\"send_returned\":"+(p.send_returned ? "true" : "false")+",\"result_retcode\":"+IntegerToString(p.result_retcode)+
         ",\"result_comment\":"+AZJsonString(p.result_comment)+",\"result_deal_id\":"+(StringLen(p.result_deal_id)>0 ? AZJsonString(p.result_deal_id) : "null")+
         ",\"result_request_id\":"+(StringLen(p.result_request_id)>0 ? AZJsonString(p.result_request_id) : "null")+"}"; }
      string utc="null"; datetime mapped=0; AZError ignored;
      AZClockMap use_map=m_use_effective ? m_effective : state.controls.configuration.clock;
      if(StringLen(m_clock_proof)>0 && health.server_epoch<m_clock_expires && AZMapTime(health.server_epoch,use_map,mapped,ignored))
      { string stamp; if(AZUTCText((long)mapped,stamp,ignored)) utc=AZJsonString(stamp); }
      long m5=ArraySize(state.feed.m5)>0 ? state.feed.m5[ArraySize(state.feed.m5)-1].server_close : 0,h1=ArraySize(state.feed.h1)>0 ? state.feed.h1[ArraySize(state.feed.h1)-1].server_close : 0;
      string body="{\"schema\":1,\"sequence\":"+IntegerToString(state.journal.sequence)+",\"owner_generation\":"+IntegerToString(generation)+
         ",\"publication_sequence\":"+IntegerToString(publication)+",\"published_uptime_msc\":"+IntegerToString(uptime)+",\"ea_version\":\"1.00\",\"build_hash\":"+AZJsonString(m_build)+",\"reference_hash\":"+AZJsonString(m_reference)+
         ",\"binding\":"+AZTelemetryBinding(state.envelope.binding)+",\"requested_mode\":"+AZJsonString(state.controls.requested_mode)+",\"effective_mode\":"+AZJsonString(health.effective_mode)+
         ",\"config_id\":"+AZJsonString(state.controls.configuration.id)+",\"config_version\":"+AZJsonString(state.controls.configuration.version)+
         ",\"pause_entries\":"+(state.controls.pause_entries ? "true" : "false")+",\"release_ready\":"+(health.release_ready ? "true" : "false")+",\"server_epoch\":"+IntegerToString(health.server_epoch)+
         ",\"activation\":{\"slot_installed\":"+(m_activation_installed ? "true" : "false")+",\"latched\":"+(m_activation_latched ? "true" : "false")+",\"staged\":"+(m_activation_staged ? "true" : "false")+
         ",\"expires_server\":"+IntegerToString(m_activation_expires)+",\"reason\":"+AZJsonString(m_activation_reason)+"}"+
         ",\"utc\":"+utc+",\"time_basis\":"+AZJsonString(utc=="null" ? "broker" : "broker_epoch_and_explicit_mapped_utc")+",\"clock_id\":"+AZJsonString(state.controls.configuration.clock.id)+",\"clock_version\":"+AZJsonString(state.controls.configuration.clock.map_version)+
         ",\"latest_m5_server\":"+IntegerToString(m5)+",\"latest_h1_server\":"+IntegerToString(h1)+",\"callback_ms\":"+AZTelemetryNumber(health.callback_ms)+",\"startup_ms\":"+AZTelemetryNumber(health.startup_ms)+
         ",\"input_wait_seconds\":"+IntegerToString(health.input_wait_seconds)+",\"components\":"+Components(health)+",\"account\":"+account+",\"account_risk\":"+AccountRisk(state)+",\"positions\":"+Positions(state)+",\"manual\":"+manual+"]"+
         ",\"account_positions\":"+account_positions+"],\"orders\":"+orders+"],\"intents\":"+intents+"],\"event_sequence\":"+IntegerToString(state.event_sequence)+",\"published_sequence\":"+IntegerToString(state.published_sequence)+
         ",\"last_event_id\":"+(state.last_event_id.present ? AZJsonString(state.last_event_id.value) : "null")+",\"daily_baseline_id\":"+AZJsonString(state.controls.baseline.id)+
         ",\"daily_floor_usd\":"+(state.controls.baseline.verified ? AZTelemetryNumber(MathMax(state.controls.baseline.starting_balance,state.controls.baseline.starting_equity)*(1-state.controls.baseline.daily_fraction)) : "null")+
         ",\"total_floor_usd\":"+(state.controls.baseline.verified ? AZTelemetryNumber(state.controls.baseline.total_floor) : "null")+"}";
      string digest; if(!AZTextDigest(body,digest) || !m_file.Replace(m_directory+"snapshot.json",body) || !m_file.Replace(m_directory+"snapshot.commit.json",SnapshotMarker(state.journal.sequence,generation,publication,digest)))
         return AZFail(error,"telemetry_snapshot","snapshot body/commit pair incomplete; readers must reject mismatch");
      return true;
   }
};
#endif

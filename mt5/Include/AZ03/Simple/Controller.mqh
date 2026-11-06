#ifndef AZ03_SIMPLE_CONTROLLER_MQH
#define AZ03_SIMPLE_CONTROLLER_MQH
#include "Trading.mqh"
// Scheduling is injectable; it conveys no trading or UTC authority.
class CAZSimpleControllerTime
{
public:
   virtual ulong Milliseconds() { return GetTickCount64(); }
};
string AZSimpleReason(const string code)
{
   if(code=="") return "Đang chờ thiết lập M5/H1";
   if(code=="news_window") return "Đang chờ hết thời gian tin USD";
   if(StringFind(code,"owner")>=0 || code=="simple_legacy_lock_missing") return "Chưa có quyền quản lý duy nhất cho tài khoản này";
   if(code=="simple_profile_read" || code=="simple_profile_path") return "Thiếu hồ sơ cấu hình hợp lệ";
   if(StringFind(code,"profile")>=0) return "Hồ sơ cấu hình chưa hợp lệ hoặc đã hết hạn";
   if(StringFind(code,"corrupt")>=0 || StringFind(code,"generation")>=0 || StringFind(code,"commit")>=0 || StringFind(code,"simple_state")>=0)
      return "Lỗi lưu trạng thái; đã khóa mở lệnh mới";
   if(StringFind(code,"clock")>=0 || StringFind(code,"map")>=0) return "Đang chờ xác minh giờ máy chủ";
   if(StringFind(code,"calendar")>=0) return "Đang chờ lịch tin USD";
   if(StringFind(code,"daily")>=0 || StringFind(code,"baseline")>=0 || StringFind(code,"midnight")>=0)
      return "Đang chờ số dư đầu ngày hợp lệ";
   if(StringFind(code,"unknown")>=0 || StringFind(code,"unreconciled")>=0 || StringFind(code,"history")>=0 || StringFind(code,"ledger")>=0)
      return "Đang đối soát lệnh và lịch sử tài khoản";
   if(StringFind(code,"permission")>=0 || StringFind(code,"account")>=0 || StringFind(code,"binding")>=0 || StringFind(code,"native_scope")>=0)
      return "Đang chờ tài khoản và quyền giao dịch hợp lệ";
   if(StringFind(code,"margin")>=0 || StringFind(code,"floor")>=0 || StringFind(code,"risk")>=0)
      return "Giới hạn vốn hoặc rủi ro đang chặn lệnh mới";
   if(StringFind(code,"pending")>=0) return "Đang chờ xử lý lệnh chờ trên tài khoản";
   if(StringFind(code,"region")>=0) return "Vùng cấu trúc này đã được dùng";
   if(StringFind(code,"protection")>=0 || StringFind(code,"be_")>=0) return "Đang chờ dữ liệu M5 để cập nhật bảo vệ";
   if(StringFind(code,"timer")>=0) return "Bộ hẹn giờ chưa hoạt động";
   if(code=="shutdown") return "Đã dừng mở lệnh mới";
   return "Đang chờ dữ liệu M5/H1 hoặc điều kiện giao dịch hợp lệ";
}
// Compare only clock/calendar cache values; do not checkpoint or serialize the
// strategy/account on idle quotes. RefreshOne can invalidate an existing cache.
bool AZSimpleCacheChanged(const AZSimpleState &a,const AZSimpleState &b)
{
   if(a.calendar_checked_utc!=b.calendar_checked_utc || a.current_checked_server!=b.current_checked_server ||
      a.current_checked_utc!=b.current_checked_utc || a.current_expires_server!=b.current_expires_server ||
      a.current_offset_seconds!=b.current_offset_seconds || a.utc_source_a!=b.utc_source_a || a.utc_source_b!=b.utc_source_b ||
      a.clock.id!=b.clock.id || a.clock.map_version!=b.clock.map_version || ArraySize(a.clock.rows)!=ArraySize(b.clock.rows) ||
      ArraySize(a.clock.ny_rows)!=ArraySize(b.clock.ny_rows) || a.calendar.id!=b.calendar.id ||
      a.calendar.source_id!=b.calendar.source_id || a.calendar.from_utc!=b.calendar.from_utc ||
      a.calendar.until_utc!=b.calendar.until_utc || ArraySize(a.calendar.events)!=ArraySize(b.calendar.events)) return true;
   for(int i=0;i<ArraySize(a.clock.rows);i++)
      if(a.clock.rows[i].server_from!=b.clock.rows[i].server_from || a.clock.rows[i].server_until!=b.clock.rows[i].server_until ||
         a.clock.rows[i].utc_from!=b.clock.rows[i].utc_from || a.clock.rows[i].utc_until!=b.clock.rows[i].utc_until ||
         a.clock.rows[i].offset_seconds!=b.clock.rows[i].offset_seconds || a.clock.rows[i].provenance!=b.clock.rows[i].provenance ||
         a.clock.rows[i].version!=b.clock.rows[i].version) return true;
   for(int i=0;i<ArraySize(a.calendar.events);i++)
      if(a.calendar.events[i].id!=b.calendar.events[i].id || a.calendar.events[i].currency!=b.calendar.events[i].currency ||
         a.calendar.events[i].from_utc!=b.calendar.events[i].from_utc || a.calendar.events[i].until_utc!=b.calendar.events[i].until_utc) return true;
   return false;
}
class CAZSimpleController
{
private:
   AZBinding m_binding; AZSimpleProfile m_profile; AZSimpleState m_state; AZSimpleStatus m_status;
   CAZSimpleStore m_native_store; CAZSimpleBroker m_native_broker;
   CAZSimpleStore *m_store; IAZBroker *m_broker; CAZRateSource *m_rates; IAZHttp *m_http;
   CAZSimpleClockObservation *m_observer; CAZSimpleControllerTime m_native_time; CAZSimpleControllerTime *m_time;
   CAZSimpleMarket m_market; CAZSimpleClockCalendar m_clock; CAZSimpleTrading m_trading;
   // Genuine committed emissions retained only as an HTTP exclusion/status
   // guard. They never create a delayed send or replace the current Poll batch.
   AZSetup m_http_candidates[];
   bool m_injected,m_initialized,m_latched,m_entries,m_busy,m_dirty,m_feed_ready,m_reconciled,m_held;
   ulong m_next_reconcile,m_next_work; string m_failure,m_reconcile_reason,m_feed_reason,m_last_codes[5],m_action_reason;
   bool StorageError(const string code)
   { return code=="simple_commit" || code=="simple_generation" || code=="simple_corrupt" || StringFind(code,"simple_state")==0; }
   void Diagnostic(const string code,const int channel=0)
   {
      if(code==m_last_codes[channel]) return;
      m_last_codes[channel]=code; Print("AZ03 Simple [",channel,"]: ",code=="" ? "ok" : code);
   }
   void Latch(const string code)
   { m_latched=true; m_entries=false; m_failure=code=="" ? "simple_commit" : code; Diagnostic(m_failure); }
   void Failure(const AZError &e,const int channel=0)
   { if(StorageError(e.code)) Latch(e.code); else Diagnostic(e.code,channel); }
   bool Reconcile()
   {
      AZError e; m_reconciled=m_trading.Reconcile(m_state,e); m_reconcile_reason=e.code;
      m_next_reconcile=m_time.Milliseconds()+1000; m_dirty=false;
      Failure(e,1); return m_reconciled;
   }
   bool CommitMarket(AZError &e)
   {
      if(!m_market.NeedsCommit()) return true;
      if(!m_store.Save(m_state,e) || !m_market.Committed(m_state,e)) { Latch(e.code); return false; }
      return true;
   }
   void Describe()
   {
      m_status.entries_enabled=m_entries; m_status.ready=false;
      if(!m_initialized || m_latched)
      { m_status.reason=AZSimpleReason(m_failure); return; }
      AZAccountSnapshot observed; bool actual=m_trading.Observation(observed);
      m_status.position=actual ? IntegerToString(ArraySize(observed.positions))+" vị thế / "+IntegerToString(ArraySize(observed.orders))+" lệnh chờ" : "Đang đối soát vị thế";
      if(ArraySize(m_state.engine.positions)>0)
      {
         AZPositionState p=m_state.engine.positions[0]; m_status.lots=p.lots; m_status.stop=p.current_stop;
         m_status.target=p.target; m_status.planned_risk=AZ_PRICE_RISK_USD;
      }
      string reason="";
      if(!m_reconciled) reason=m_reconcile_reason=="" ? "simple_execution_unreconciled" : m_reconcile_reason;
      else if(!m_feed_ready) reason=m_feed_reason=="" ? "warmup" : m_feed_reason;
      else if(!actual) reason="simple_execution_unreconciled";
      else if(!m_clock.Ready(observed.server_epoch,reason)) {}
      else if(!m_trading.EntryReady(m_state,reason)) {}
      else m_status.ready=true;
      if(reason=="" && m_action_reason!="") reason=m_action_reason;
      m_status.reason=AZSimpleReason(reason); Diagnostic(reason);
   }
   void Protect()
   {
      AZBar bars[]; AZError e;
      bool have=m_market.ProtectionBars(m_state,bars,e);
      m_status.protection_ok=have && m_trading.Protect(bars,m_state,e);
      Failure(e,2);
   }
   void Candidates(const AZSetup &setups[])
   {
      // Match legacy Execution.EnterBatch: S04 before opening, original order
      // within each family. Durable acceptance is rechecked after every action.
      for(int family=0;family<2 && !m_latched;family++) for(int i=0;i<ArraySize(setups);i++)
      {
         if((setups[i].shared.family=="opening")!=(family==1)) continue;
         AZAccountSnapshot actual;
         if(!m_entries || !m_reconciled || !m_trading.Observation(actual) ||
            !m_market.CanExecute(setups[i],actual.server_epoch,m_state.startup_cutoff)) continue;
         string reason;
         if(!m_clock.Ready(actual.server_epoch,reason)) { m_action_reason=reason; continue; }
         // Reconcile immediately before Consider; its internal checks repeat at
         // the native send boundary. An unknown result stops the entire batch.
         if(!Reconcile()) return;
         AZError e; m_status.setup=setups[i].shared.family=="opening" ? "Mở cửa" : "S04";
         m_status.stop=setups[i].stop; m_status.target=setups[i].target; m_status.lots=0;
         m_status.planned_risk=AZ_PRICE_RISK_USD;
         m_trading.Consider(setups[i],true,m_state,e); m_action_reason=e.code; Failure(e);
         for(int j=ArraySize(m_state.engine.intents)-1;j>=0;j--) if(m_state.engine.intents[j].setup_id==setups[i].id)
         { m_status.lots=m_state.engine.intents[j].plan.lots; break; }
         if(m_latched || !Reconcile() || AZSimpleTradingUnresolved(m_state)) return;
      }
   }
   bool CandidateTerminal(const string setup_id)
   {
      for(int i=0;i<ArraySize(m_state.engine.intents);i++)
      {
         AZIntent intent=m_state.engine.intents[i];
         if(intent.action=="entry" && intent.setup_id==setup_id &&
            (intent.status=="filled" || intent.status=="rejected" || intent.status=="cancelled")) return true;
      }
      return false;
   }
   void RememberCandidates(const AZSetup &setups[])
   {
      if(ArraySize(setups)==0) return;
      // Poll emits at most one fixed-M5 source batch. A newer M5 close is
      // already beyond the older batch's 15-second window; keep only this
      // genuine batch, preserving its order and bounded strategy output size.
      ArrayResize(m_http_candidates,ArraySize(setups));
      for(int i=0;i<ArraySize(setups);i++)
         m_http_candidates[i]=setups[i];
   }
   bool CurrentCandidate()
   {
      AZAccountSnapshot actual;
      // Without an actual observation retain the conservative guard. Refresh
      // independently requires that observation and cannot perform HTTP either.
      if(!m_trading.Observation(actual)) return ArraySize(m_http_candidates)>0;
      int kept=0;
      for(int i=0;i<ArraySize(m_http_candidates);i++)
         if(!CandidateTerminal(m_http_candidates[i].id) &&
            m_market.CanExecute(m_http_candidates[i],actual.server_epoch,m_state.startup_cutoff))
            m_http_candidates[kept++]=m_http_candidates[i];
      ArrayResize(m_http_candidates,kept); return kept>0;
   }
   void Refresh(const bool no_candidate)
   {
      if(!no_candidate || AZSimpleTradingUnresolved(m_state)) return;
      AZAccountSnapshot actual; AZError e;
      if(!m_trading.NetworkObservation(m_state,actual,e)) { Failure(e,4); return; }
      m_clock.RefreshOne(true,true,true,e); Failure(e,4);
      AZSimpleState cache;
      if(!m_clock.Export(cache,e)) { Failure(e); return; }
      cache.binding=m_state.binding;
      long recovery_cutoff=0;
      if(m_feed_reason=="clock_unavailable" && !m_market.RecoverSessionClock(cache,actual.server_epoch,recovery_cutoff,e))
         Failure(e,4);
      if(!AZSimpleCacheChanged(m_state,cache)) return;
      // Copy the full lifecycle only after a material refresh, never per quote.
      AZSimpleState candidate=m_state;
      if(!m_clock.Export(candidate,e)) { Failure(e); return; }
      candidate.clock=cache.clock;
      if(!m_market.AdoptMap(candidate,e,recovery_cutoff) || !m_store.Save(candidate,e) || !m_market.Committed(candidate,e))
      { Latch(e.code); return; }
      m_state=candidate;
      if(recovery_cutoff>0)
      {
         if(!m_clock.Restore(m_state,e)) { Latch(e.code); return; }
         ArrayResize(m_http_candidates,0); m_feed_ready=false; m_feed_reason="replaying";
         Print("AZ03 Simple: session endpoints recovered under approved <=2h unchanged-offset assumption; replay entries suppressed");
      }
   }
   void Turn(const bool network)
   {
      if(!m_initialized || m_busy) return;
      ulong now=m_time.Milliseconds();
      // Tick throttling must never starve Timer-only HTTP. A Timer always runs
      // its preceding reconcile/protection phases before eligible idle refresh.
      if(!network && !m_dirty && now<m_next_work) return;
      m_next_work=now+200; m_busy=true; m_action_reason="";
      if(m_dirty || now>=m_next_reconcile) Reconcile();
      // Unknown execution on a different ticket does not skip known protection.
      Protect();
      if(!m_latched)
      {
         AZSetup setups[]; AZHealth health; AZError e;
         bool polled=m_market.Poll(m_state,setups,health,e);
         m_feed_ready=polled && health.ready; m_feed_reason=e.code=="" ? health.reason : e.code;
         Failure(e,3);
         // Never expose candidates (or refresh) before the batch is durable.
         if(CommitMarket(e))
         {
            CurrentCandidate(); RememberCandidates(setups);
            bool current=CurrentCandidate(),described=false;
            m_status.setup="Chưa có thiết lập";
            if(ArraySize(m_state.engine.positions)==0)
            { m_status.lots=0; m_status.stop=0; m_status.target=0; m_status.planned_risk=0; }
            for(int family=0;family<2;family++) for(int i=0;i<ArraySize(m_http_candidates);i++)
               if((m_http_candidates[i].shared.family=="opening")== (family==1))
               {
                  if(!described) { m_status.setup=family==1 ? "Mở cửa" : "S04"; m_status.stop=m_http_candidates[i].stop;
                     m_status.target=m_http_candidates[i].target; m_status.lots=0; m_status.planned_risk=AZ_PRICE_RISK_USD; described=true; }
               }
            if(m_feed_ready && current) Candidates(setups);
            current=CurrentCandidate();
            if(network && !m_latched) Refresh(!current);
         }
      }
      Describe(); m_busy=false;
   }
public:
   CAZSimpleController()
   {
      m_store=GetPointer(m_native_store); m_broker=GetPointer(m_native_broker); m_rates=NULL; m_http=NULL; m_observer=NULL;
      m_time=GetPointer(m_native_time); m_injected=false; m_initialized=false; m_latched=false; m_entries=false;
      m_busy=false; m_dirty=true; m_feed_ready=false; m_reconciled=false; m_held=false; m_next_work=0; m_next_reconcile=0;
   }
   // The native EA supplies only symbol/magic. Server/login come from the
   // actual attached account, before trusted profile I/O; never from a profile.
   bool Configure(const string symbol,const string magic,AZError &e)
   {
      if(m_held || m_initialized) return AZFail(e,"simple_owner","shutdown before changing binding");
      m_binding.symbol=symbol; m_binding.magic=magic; m_binding.server=AccountInfoString(ACCOUNT_SERVER);
      m_binding.login=IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)); m_injected=false;
      if(!AZBindingValid(m_binding) || AccountInfoInteger(ACCOUNT_LOGIN)<=0) return AZFail(e,"simple_account_binding","actual attached account required");
      return true;
   }
   void Dependencies(const AZBinding &binding,CAZSimpleStore *store,CAZRateSource *rates,IAZBroker *broker,
                     IAZHttp *http,CAZSimpleClockObservation *observation,CAZSimpleControllerTime *time=NULL)
   {
      if(m_held || m_initialized) return;
      m_binding=binding; m_store=store; m_rates=rates; m_broker=broker; m_http=http; m_observer=observation;
      m_time=time==NULL ? GetPointer(m_native_time) : time; m_injected=true;
   }
   bool Init(const string profile_name,AZError &e)
   {
      Shutdown(); m_entries=false; m_latched=false; m_failure=""; m_feed_ready=false; m_reconciled=false;
      m_feed_reason="warmup"; m_action_reason=""; m_next_work=0; m_next_reconcile=0; m_dirty=true;
      AZSimpleStatus empty; m_status=empty; m_status.setup="Chưa có thiết lập";
      AZSimpleState fresh; m_state=fresh;
      bool binding_ok=AZBindingValid(m_binding);
      if(m_injected)
      {
         AZAccountSnapshot actual;
         binding_ok=binding_ok && CheckPointer(m_broker)!=POINTER_INVALID && CheckPointer(m_store)!=POINTER_INVALID &&
            CheckPointer(m_rates)!=POINTER_INVALID && CheckPointer(m_http)!=POINTER_INVALID && CheckPointer(m_observer)!=POINTER_INVALID &&
            m_broker.Snapshot(actual,e) && AZBindingSame(actual.envelope.binding,m_binding);
      }
      else binding_ok=binding_ok && m_binding.server==AccountInfoString(ACCOUNT_SERVER) &&
         m_binding.login==IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) && AccountInfoInteger(ACCOUNT_LOGIN)>0;
      if(!binding_ok) { AZFail(e,"simple_account_binding","actual expected binding and explicit live I/O required"); Latch(e.code); Describe(); return false; }
      if(!m_store.Acquire(m_binding,e)) { Latch(e.code); Describe(); return false; } m_held=true;
      bool found=false;
      if(!m_store.LoadProfile(profile_name,m_profile,e) || !m_store.Load(m_state,found,e) ||
         (!m_injected && !m_native_broker.Configure(m_profile,e)) ||
         !m_market.Configure(m_profile,m_rates,e) || !m_clock.Configure(m_profile,m_http,e))
      { Latch(e.code); Describe(); return false; }
      m_clock.SetObservationSource(m_observer);
      if(found)
      {
         if(!m_market.Restore(m_state,e) || !m_clock.Restore(m_state,e)) { Latch(e.code); Describe(); return false; }
      }
      else if(!m_market.Checkpoint(m_state,e) || !m_clock.Export(m_state,e) || !m_store.Save(m_state,e) || !m_market.Committed(m_state,e))
      { Latch(e.code); Describe(); return false; }
      if(!m_trading.Configure(m_profile,m_broker,m_store,e)) { Latch(e.code); Describe(); return false; }
      m_initialized=true; Reconcile(); Describe();
      if(m_latched) return AZFail(e,m_failure,"execution unavailable; retained visible reason");
      e.code=""; e.message=""; return true;
   }
   void Timer() { Turn(true); }
   void Tick() { Turn(false); }
   void TradeTransaction() { m_dirty=true; Turn(false); }
   void ToggleEntries() { if(m_initialized && !m_latched) m_entries=!m_entries; Describe(); }
   void Status(AZSimpleStatus &status) { status=m_status; }
   // Read-only native snapshot for diagnostics and genuine disk-based fixtures.
   void Snapshot(AZSimpleState &state) { state=m_state; }
   void Unavailable(const string code) { Latch(code); Describe(); }
   void Shutdown()
   {
      m_entries=false; m_initialized=false; m_busy=false; m_feed_ready=false; m_reconciled=false;
      ArrayResize(m_http_candidates,0);
      m_status.entries_enabled=false; m_status.ready=false; m_status.protection_ok=false;
      if(m_failure=="") m_status.reason=AZSimpleReason("shutdown");
      if(m_held && CheckPointer(m_store)!=POINTER_INVALID) m_store.Release(); m_held=false;
   }
};
#endif

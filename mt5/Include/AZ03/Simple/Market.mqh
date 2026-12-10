#ifndef AZ03_SIMPLE_MARKET_MQH
#define AZ03_SIMPLE_MARKET_MQH
#include "Store.mqh"
#include "../Feed.mqh"
#include "../Strategy.mqh"
#include "SessionRecovery.mqh"
// Require a true superset: every old instant keeps its original offset. No
// interval endpoint sampling (which could miss a newly inserted interior gap).
bool AZSimpleMapExtends(const AZClockMap &old_map,const AZClockMap &next,AZError &error)
{
   if(old_map.id!=next.id || old_map.map_version!=next.map_version ||
      !AZSimpleMapValid(next,old_map.envelope.binding,error))
      return AZFail(error,"simple_map_identity","same validated map identity required");
   for(int frame=0;frame<2;frame++)
   {
      int n=frame==0 ? ArraySize(old_map.rows) : ArraySize(old_map.ny_rows);
      for(int i=0;i<n;i++)
      {
         long cursor=frame==0 ? old_map.rows[i].server_from : old_map.ny_rows[i].utc_from;
         long until=frame==0 ? old_map.rows[i].server_until : old_map.ny_rows[i].utc_until;
         int offset=frame==0 ? old_map.rows[i].offset_seconds : old_map.ny_rows[i].offset_seconds;
         while(cursor<until)
         {
            long end=cursor; int count=frame==0 ? ArraySize(next.rows) : ArraySize(next.ny_rows);
            for(int j=0;j<count;j++)
            {
               long from=frame==0 ? next.rows[j].server_from : next.ny_rows[j].utc_from;
               long to=frame==0 ? next.rows[j].server_until : next.ny_rows[j].utc_until;
               int off=frame==0 ? next.rows[j].offset_seconds : next.ny_rows[j].offset_seconds;
               if(from<=cursor && cursor<to && off==offset) { end=MathMin(until,to); break; }
            }
            if(end==cursor) return AZFail(error,"simple_map_binding","historical clock binding changed or removed");
            cursor=end;
         }
      }
   }
   return true;
}
bool AZSimpleMarketDigest(AZSimpleState &s,string &digest)
{
   CAZBinaryIO io; uchar bytes[];
   if(!AZStateCodeAZFeedCheckpoint(io,s.engine.feed) || !AZStateCodeAZStrategyCheckpoint(io,s.engine.strategy) ||
      !AZStateCodeAZH1Checkpoint(io,s.engine.h1) || !AZStateCodeAZLiquidityCheckpoint(io,s.engine.liquidity) ||
      !AZStateCodeAZIfvgCheckpoint(io,s.engine.ifvg) || !AZStateCodeAZOBCheckpoint(io,s.engine.order_block) ||
      !AZStateCodeAZClockMap(io,s.clock)) return false;
   // Pending inputs are part of the feed/consumer transaction, including rows
   // evicted from the feed's smaller retained overlap arrays.
   for(int i=0;i<ArraySize(s.pending_m5);i++) if(!AZStateCodeAZBar(io,s.pending_m5[i])) return false;
   for(int i=0;i<ArraySize(s.pending_h1);i++) if(!AZStateCodeAZBar(io,s.pending_h1[i])) return false;
   if(!io.Bytes(bytes) || !AZBinaryDigest(bytes,digest)) return false;
   digest+=":"+IntegerToString(s.m5_cursor)+":"+IntegerToString(s.h1_cursor)+":"+
      IntegerToString(s.last_strategy_close)+":"+IntegerToString(s.startup_cutoff);
   return true;
}
// Native rows carry only symbol; enrich identity metadata once, without
// changing original prices, volumes, spread points, flags or source row IDs.
class CAZSimpleBoundRates : public CAZRateSource
{
private:
   CAZRateSource *m_input; AZBinding m_binding;
public:
   void Configure(const AZBinding &binding,CAZRateSource *source) { m_binding=binding; m_input=source; }
   virtual bool Observe(const string symbol,const long five_from,const long hour_from,
                        AZBar &five[],AZBar &hour[],AZRateObservation &observation,AZError &error)
   {
      if(CheckPointer(m_input)==POINTER_INVALID || !m_input.Observe(symbol,five_from,hour_from,five,hour,observation,error)) return false;
      for(int frame=0;frame<2;frame++)
      {
         int n=frame==0 ? ArraySize(five) : ArraySize(hour);
         if(n>(frame==0 ? 256 : 128)) return AZFail(error,"feed_source_bounds","bounded native input required");
         for(int i=0;i<n;i++)
         {
            AZBinding b=frame==0 ? five[i].envelope.binding : hour[i].envelope.binding;
            if((StringLen(b.server)>0 && b.server!=m_binding.server) || (StringLen(b.login)>0 && b.login!=m_binding.login) ||
               (StringLen(b.magic)>0 && b.magic!=m_binding.magic) || (StringLen(b.symbol)>0 && b.symbol!=m_binding.symbol))
               return AZFail(error,"simple_rates_binding","native input binding conflict");
            if(frame==0) five[i].envelope.binding=m_binding; else hour[i].envelope.binding=m_binding;
         }
      }
      return true;
   }
};
// Strategy checkpoints retain their original symbol-only identity. Bind only
// the current selected execution copy, after rejecting conflicting metadata.
bool AZSimpleBindSelectedSetup(const AZSetup &selected,const AZBinding &binding,AZSetup &emitted,AZError &error)
{
   AZBinding original=selected.envelope.binding;
   if(StringLen(original.symbol)==0 || original.symbol!=binding.symbol ||
      (StringLen(original.server)>0 && original.server!=binding.server) ||
      (StringLen(original.login)>0 && original.login!=binding.login) ||
      (StringLen(original.magic)>0 && original.magic!=binding.magic))
      return AZFail(error,"simple_setup_binding","selected setup binding conflict");
   emitted=selected; emitted.envelope.binding=binding; return true;
}
class CAZSimpleMarket
{
private:
   AZSimpleProfile m_profile; AZClockMap m_map; CAZFeed m_feed; CAZStrategy m_strategy;
   CAZNativeRates m_native; CAZSimpleBoundRates m_bound; CAZRateSource *m_source;
   AZBar m_five[],m_hour[],m_protection_previous[]; int m_fc,m_hc;
   AZDecision m_decisions[]; AZStrategyStages m_stages;
   bool m_configured,m_needs_commit,m_live,m_protection_sample;
   long m_generation,m_cutoff,m_last,m_protection_from; ulong m_protection_ms;
   string m_expected;
   bool PendingValid(const AZSimpleState &s,const AZClockMap &map,AZError &error)
   {
      if(ArraySize(s.pending_m5)>255 || ArraySize(s.pending_h1)>127 || s.m5_cursor<0 || s.h1_cursor<0 ||
         s.m5_cursor>ArraySize(s.pending_m5) || s.h1_cursor>ArraySize(s.pending_h1))
         return AZFail(error,"simple_pending","pending batch/cursor bounds invalid");
      for(int frame=0;frame<2;frame++)
      {
         AZBar bars[]; if(frame==0) AZCopyBars(s.pending_m5,bars); else AZCopyBars(s.pending_h1,bars);
         for(int i=0;i<ArraySize(bars);i++)
         {
            datetime open,close;
            if(!AZFeedBarValid(bars[i],frame==0 ? 300 : 3600) || !bars[i].utc_open.present || !bars[i].utc_close.present ||
               !AZMapTime(bars[i].server_open,map,open,error) || !AZMapTime(bars[i].server_close,map,close,error) ||
               (long)open!=AZH1Epoch(bars[i].utc_open.value) || (long)close!=AZH1Epoch(bars[i].utc_close.value) ||
               (long)close-(long)open!=(frame==0 ? 300 : 3600) ||
               (i>0 && bars[i].server_open<bars[i-1].server_close))
               return AZFail(error,"simple_pending","original mapped pending inputs required");
         }
      }
      long last=s.engine.strategy.opening.last_close;
      if(s.last_strategy_close!=last || (s.m5_cursor>0 && AZH1Epoch(s.pending_m5[s.m5_cursor-1].utc_close.value)!=last) ||
         (s.m5_cursor<ArraySize(s.pending_m5) && AZH1Epoch(s.pending_m5[s.m5_cursor].utc_close.value)<=last) ||
         (s.h1_cursor>0 && AZH1Epoch(s.pending_h1[s.h1_cursor-1].utc_close.value)>last) ||
         (s.h1_cursor<ArraySize(s.pending_h1) && AZH1Epoch(s.pending_h1[s.h1_cursor].utc_close.value)<=last))
         return AZFail(error,"simple_pending","pending consumer watermark mismatch");
      return true;
   }
   bool Drain(AZSetup &setups[],AZError &error)
   {
      if(m_fc>=ArraySize(m_five)) return true;
      AZBar supplied[]; int next=m_hc;
      long cutoff=AZH1Epoch(m_five[m_fc].utc_close.value);
      while(next<ArraySize(m_hour) && AZH1Epoch(m_hour[next].utc_close.value)<=cutoff)
      { int n=ArraySize(supplied); ArrayResize(supplied,n+1); supplied[n]=m_hour[next++]; }
      AZSetup selected[];
      if(!m_strategy.Step(m_five[m_fc],supplied,m_decisions,selected,error)) return false;
      m_strategy.Stages(m_stages); m_last=cutoff; m_fc++; m_hc=next;
      // Replay still consumes every strategy lifecycle event. Only current,
      // post-attach/post-reconnect inputs can leave the execution interface.
      if(m_live) for(int i=0;i<ArraySize(selected);i++)
         if(CanExecute(selected[i],m_last_server(),m_cutoff))
         {
            AZSetup emitted;
            if(!AZSimpleBindSelectedSetup(selected[i],m_profile.binding,emitted,error)) return false;
            int n=ArraySize(setups); ArrayResize(setups,n+1); setups[n]=emitted;
         }
      m_needs_commit=true; return true;
   }
   long m_last_server() { AZState carrier; m_feed.Checkpoint(carrier); return carrier.feed.last_server_epoch; }
public:
   CAZSimpleMarket() { m_source=NULL; m_configured=false; m_needs_commit=false; m_live=false; m_fc=0; m_hc=0;
      m_generation=0; m_cutoff=0; m_last=0; m_protection_from=0; m_protection_sample=false; m_protection_ms=0; }
   bool Configure(const AZSimpleProfile &profile,CAZRateSource *source,AZError &error)
   {
      m_configured=false; m_profile=profile; m_map=profile.clock;
      m_bound.Configure(profile.binding,source==NULL ? GetPointer(m_native) : source); m_source=GetPointer(m_bound);
      if(!AZSimpleMapValid(m_map,profile.binding,error) ||
         !m_feed.Configure(profile.binding.symbol,m_map,m_source,error) || !m_strategy.Init(profile.spec,m_map,error)) return false;
      m_fc=0; m_hc=0; m_generation=0; m_cutoff=0; m_last=0; m_live=false; m_needs_commit=false;
      ArrayResize(m_five,0); ArrayResize(m_hour,0); m_protection_from=0; m_protection_sample=false; ArrayResize(m_protection_previous,0); m_configured=true; return true;
   }
   bool Restore(const AZSimpleState &state,AZError &error)
   {
      if(!m_configured || !AZBindingSame(state.binding,m_profile.binding) || state.profile_id!=m_profile.id ||
         state.profile_version!=m_profile.version || !AZSimpleMapExtends(m_profile.clock,state.clock,error) ||
         !AZSimpleMapExtends(state.engine.strategy.map,state.clock,error) || !PendingValid(state,state.clock,error))
         return AZFail(error,"simple_market_restore","bound lifecycle/map/pending checkpoint required");
      AZState carrier=state.engine; carrier.strategy.map=state.clock;
      CAZFeed feed; CAZStrategy strategy;
      if(!feed.Configure(m_profile.binding.symbol,state.clock,m_source,error) || !feed.Restore(carrier,error) ||
         !strategy.Init(m_profile.spec,state.clock,error) || !strategy.Restore(carrier,error)) return false;
      if(!m_feed.Configure(m_profile.binding.symbol,state.clock,m_source,error) || !m_feed.Restore(carrier,error) ||
         !m_strategy.Init(m_profile.spec,state.clock,error) || !m_strategy.Restore(carrier,error)) return false;
      // These events already exist in a durable snapshot. Acknowledging them
      // leaves source volumes unchanged and prevents capacity growth on restart.
      if(!m_feed.AcknowledgeVolumeRevisions(carrier.feed.next_revision_sequence-1,error)) return false;
      m_map=state.clock; AZCopyBars(state.pending_m5,m_five); AZCopyBars(state.pending_h1,m_hour);
      m_fc=state.m5_cursor; m_hc=state.h1_cursor; m_last=state.last_strategy_close;
      m_cutoff=state.startup_cutoff; m_generation=state.generation; m_protection_from=0; m_protection_sample=false; ArrayResize(m_protection_previous,0); m_live=false; m_needs_commit=false; return true;
   }
   bool Checkpoint(AZSimpleState &state,AZError &error)
   {
      if(!m_configured) return AZFail(error,"simple_market_config","market is not configured");
      state.binding=m_profile.binding; state.profile_id=m_profile.id; state.profile_version=m_profile.version;
      state.engine.envelope.binding=m_profile.binding; state.clock=m_map;
      m_feed.Checkpoint(state.engine); if(!m_strategy.Save(state.engine,error)) return false;
      AZCopyBars(m_five,state.pending_m5); AZCopyBars(m_hour,state.pending_h1);
      state.m5_cursor=m_fc; state.h1_cursor=m_hc; state.startup_cutoff=m_cutoff; state.last_strategy_close=m_last;
      if(!AZSimpleMarketDigest(state,m_expected)) return AZFail(error,"simple_market_digest","cannot seal market checkpoint");
      return true;
   }
   bool Poll(AZSimpleState &state,AZSetup &setups[],AZHealth &health,AZError &error)
   {
      ArrayResize(setups,0); ArrayResize(m_decisions,0); AZStrategyStages empty; m_stages=empty;
      health.ready=false; health.reason="warmup";
      if(!m_configured) return AZFail(error,"simple_market_config","market is not configured");
      if(m_needs_commit) return AZFail(error,"simple_commit_required","save market checkpoint before advancing");
      if(m_fc>=ArraySize(m_five))
      {
         AZBar five[],hour[]; AZState before,after; m_feed.Checkpoint(before);
         bool accepted=m_feed.Poll(five,hour,health,error); m_feed.Checkpoint(after);
         // Quote epochs are not material snapshots. Revisions and accepted
         // originals are; retain any durable integrity evidence even on error.
         if(after.feed.next_revision_sequence!=before.feed.next_revision_sequence ||
            after.feed.blocked_reason.present!=before.feed.blocked_reason.present) m_needs_commit=true;
         if(!health.ready)
         { if(health.reason=="rates_wait" || health.reason=="catchup_window" || health.reason=="no_new_quote" || health.reason=="warmup" || !accepted) m_live=false;
            if(m_needs_commit && !Checkpoint(state,error)) return false; return accepted; }
         if(!m_live) { m_cutoff=MathMax(m_cutoff,after.feed.last_server_epoch); m_live=true; }
         if(ArraySize(five)==0)
         { if(m_needs_commit) return Checkpoint(state,error); return accepted; }
         AZCopyBars(five,m_five); AZCopyBars(hour,m_hour); m_fc=0; m_hc=0;
      }
      health.ready=m_live; health.reason=m_live ? "ready" : "replaying";
      if(!Drain(setups,error)) return false;
      return Checkpoint(state,error);
   }
   bool NeedsCommit() { return m_needs_commit; }
   bool Committed(AZSimpleState &state,AZError &error)
   {
      string digest;
      if(state.generation<=m_generation || !AZSimpleMarketDigest(state,digest) || digest!=m_expected)
         return AZFail(error,"simple_market_commit","successful new atomic generation of this checkpoint required");
      if(!m_feed.AcknowledgeVolumeRevisions(state.engine.feed.next_revision_sequence-1,error)) return false;
      m_generation=state.generation; m_needs_commit=false; return true;
   }
   bool RecoverSessionClock(AZSimpleState &candidate,const long actual_server,long &cutoff,AZError &error)
   {
      cutoff=0; AZBar five[],hour[]; AZRateObservation observed;
      AZState carrier; m_feed.Checkpoint(carrier);
      long ff=ArraySize(carrier.feed.m5)>0 ? carrier.feed.m5[ArraySize(carrier.feed.m5)-1].server_open : 0;
      long hf=ArraySize(carrier.feed.h1)>0 ? carrier.feed.h1[ArraySize(carrier.feed.h1)-1].server_open : 0;
      if(!m_source.Observe(m_profile.binding.symbol,ff,hf,five,hour,observed,error)) return false;
      if(MathAbs((double)(observed.server_epoch-actual_server))>3 ||
         (ff>0 && (ArraySize(five)==0 || five[0].server_open!=ff)) ||
         (hf>0 && (ArraySize(hour)==0 || hour[0].server_open!=hf)))
         return AZFail(error,"simple_clock_session_rates","fresh genuine overlapping native input required");
      int added=0;
      if(!AZSimpleRecoverSessionEndpoints(candidate,five,hour,observed,added,error)) return false;
      if(added>0) cutoff=MathMax(actual_server,observed.server_epoch);
      return true;
   }
   bool AdoptMap(AZSimpleState &candidate,AZError &error,const long recovery_cutoff=0)
   {
      if(m_needs_commit) return AZFail(error,"simple_commit_required","commit existing batch before cache adoption");
      if(!AZSimpleMapExtends(m_map,candidate.clock,error)) return false;
      AZSimpleState proposed=candidate;
      // Validate old bindings BEFORE substituting the candidate map. Restore
      // then checks the entire real strategy lifecycle against the superset.
      if(!AZSimpleMapExtends(proposed.engine.strategy.map,proposed.clock,error)) return false;
      CAZSimpleMarket check;
      if(!check.Configure(m_profile,m_source,error) || !check.Restore(proposed,error)) return false;
      // Compatible in-session adoption must not acquire restart semantics.
      // Preserve existing continuity only; a paused/reconnecting market stays
      // ineligible, and genuine public Restore still disables replay entries.
      bool was_live=m_live;
      long prior_cutoff=m_cutoff;
      if(!Restore(proposed,error)) return false;
      m_live=recovery_cutoff>0 ? false : was_live;
      m_cutoff=MathMax(prior_cutoff,recovery_cutoff);
      m_needs_commit=true; return Checkpoint(candidate,error);
   }
   bool CanExecute(const AZSetup &setup,const long now_server,const long startup_cutoff)
   {
      long effective_cutoff=MathMax(startup_cutoff,m_cutoff);
      if(!m_live || now_server<=effective_cutoff) return false;
      datetime now,cutoff; AZError error;
      long source=AZH1Epoch(setup.inversion_time);
      return source>0 && AZMapTime(now_server,m_map,now,error) && AZMapTime(effective_cutoff,m_map,cutoff,error) &&
         source>(long)cutoff && source<=(long)now && (long)now-source<=15;
   }
   // Raw fixed-M5 input for BE remains available when UTC/news entries are
   // blocked. It grants no strategy permission and never invents UTC stamps.
   bool ProtectionBars(AZSimpleState &state,AZBar &bars[],AZError &error)
   {
      ArrayResize(bars,0); if(!m_configured) return AZFail(error,"simple_market_config","market is not configured");
      AZBar raw[],hour[],closed[]; AZRateObservation observed;
      int retained=ArraySize(state.engine.feed.m5);
      // AZBEWalk needs the current closed bar plus six genuine predecessors.
      // Re-read seven-row overlap instead of advancing to only the last bar.
      long from=retained>0 ? state.engine.feed.m5[MathMax(0,retained-7)].server_open : 0;
      from=MathMax(from,m_protection_from);
      if(m_profile.spec.point<=0) return AZFail(error,"simple_protection_point","verified symbol point required");
      long hfrom=ArraySize(state.engine.feed.h1)>0 ? state.engine.feed.h1[ArraySize(state.engine.feed.h1)-1].server_open : 0;
      if(!m_source.Observe(m_profile.binding.symbol,from,hfrom,raw,hour,observed,error) ||
         !observed.connected || !observed.synchronized || ArraySize(raw)>256 || ArraySize(hour)>128 ||
         (from>0 && AZFindBar(raw,from)<0))
      { m_protection_sample=false; return AZFail(error,"simple_protection_wait","completed native input unavailable"); }
      for(int i=0;i<ArraySize(raw);i++)
      {
         if(!AZFeedBarValid(raw[i],300) || (i>0 && raw[i].server_open<raw[i-1].server_close))
            return AZFail(error,"simple_protection_input","invalid original M5 input");
         if(i+1>=ArraySize(raw) || raw[i+1].server_open>observed.server_epoch || raw[i].server_close>observed.server_epoch) continue;
         AZBar b=raw[i]; int old=AZFindBar(state.engine.feed.m5,b.server_open);
         if(old>=0 && AZBarRevisionField(state.engine.feed.m5[old],b)!="")
            return AZFail(error,"simple_protection_revision","accepted raw M5 geometry changed");
         if(old>=0) b=state.engine.feed.m5[old];
         // CAZRateSource spread contract is native integer points. Feed keeps
         // them unchanged; BE consumes prices, so this output converts once.
         if(b.spread.present) b.spread.value*=m_profile.spec.point;
         b.utc_open.present=false; b.utc_close.present=false; b.envelope.utc.present=false;
         int sampled=AZFindBar(m_protection_previous,b.server_open);
         if(sampled>=0)
         {
            if(AZBarRevisionField(m_protection_previous[sampled],b)!="")
               return AZFail(error,"simple_protection_revision","sampled original M5 geometry changed");
            b=m_protection_previous[sampled];
         }
         int n=ArraySize(closed); ArrayResize(closed,n+1); closed[n]=b;
      }
      bool stable=m_protection_sample && ArraySize(closed)>0 && observed.monotonic_ms>=m_protection_ms+2000;
      for(int i=0;i<ArraySize(closed) && stable;i++)
      { int old=AZFindBar(m_protection_previous,closed[i].server_open);
         if(old<0 || AZBarRevisionField(m_protection_previous[old],closed[i])!="") stable=false; }
      if(!stable)
      { AZCopyBars(closed,m_protection_previous); m_protection_ms=observed.monotonic_ms; m_protection_sample=true;
         return AZFail(error,"simple_protection_wait","waiting for stable completed native M5"); }
      m_protection_from=closed[MathMax(0,ArraySize(closed)-7)].server_open;
      AZCopyBars(closed,bars); error.code=""; error.message=""; return true;
   }
#ifdef AZ03_HARNESS
   void Diagnostics(AZStrategyStages &stages,AZDecision &decisions[])
   { stages=m_stages; ArrayResize(decisions,ArraySize(m_decisions)); for(int i=0;i<ArraySize(decisions);i++) decisions[i]=m_decisions[i]; }
   bool FixtureBatch(const AZBar &five[],const AZBar &hour[],AZSimpleState &s,AZError &error)
   {
      AZCopyBars(five,m_five); AZCopyBars(hour,m_hour); m_fc=0; m_hc=0;
      // The same pending validator and Drain path as native accepted batches.
      if(!Checkpoint(s,error) || !PendingValid(s,m_map,error)) return false;
      return true;
   }
#endif
};
#endif




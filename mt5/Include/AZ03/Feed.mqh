#ifndef AZ03_FEED_MQH
#define AZ03_FEED_MQH
#include "Clock.mqh"
#include "OperatingClock.mqh"
struct AZRateObservation
{ long server_epoch; ulong monotonic_ms; bool connected,synchronized; };
class CAZRateSource
{
public:
   // Lifetime belongs to the caller. Original rows and flags are immutable inputs.
   virtual bool Observe(const string symbol,const long m5_from,const long h1_from,
                        AZBar &m5[],AZBar &h1[],AZRateObservation &observed,AZError &error)
   { return AZFail(error,"rates_wait","rate source unavailable"); }
};
class CAZNativeRates : public CAZRateSource
{
private:
   bool Read(const string symbol,const ENUM_TIMEFRAMES timeframe,const long from,
             const int limit,AZBar &bars[],AZError &error)
   {
      ArrayResize(bars,0);
      int start=0,count=limit;
      if(from>0)
      {
         // CopyRates(start_time,count) goes backwards. Anchor by exact bar index
         // instead, then walk FORWARD by a bounded positional chunk after overlap.
         int anchor=iBarShift(symbol,timeframe,(datetime)from,true);
         if(anchor<0) return AZFail(error,"catchup_window","accepted overlap is unavailable");
         count=MathMin(anchor+1,limit); start=anchor-count+1;
      }
      MqlRates rates[]; ArraySetAsSeries(rates,false);
      int copied=CopyRates(symbol,timeframe,start,count,rates);
      long synced=0;
      if(copied<=0 || !SeriesInfoInteger(symbol,timeframe,SERIES_SYNCHRONIZED,synced) || synced==0)
         return AZFail(error,"rates_wait","CopyRates/series synchronization unavailable");
      if(from>0 && (long)rates[0].time!=from)
         return AZFail(error,"catchup_window","exact overlap not returned by native series");
      ArrayResize(bars,copied);
      int seconds=PeriodSeconds(timeframe);
      for(int i=0;i<copied;i++)
      {
         if(i>0 && rates[i].time<=rates[i-1].time)
            return AZFail(error,"rates_order","native physical ordering is not ascending");
         bars[i].id="native:"+symbol+":"+IntegerToString(seconds)+":"+IntegerToString((long)rates[i].time);
         bars[i].timeframe=(timeframe==PERIOD_M5 ? "M5" : "H1");
         bars[i].envelope.time_basis="broker"; bars[i].envelope.binding.symbol=symbol;
         bars[i].server_open=(long)rates[i].time; bars[i].server_close=(long)rates[i].time+seconds;
         bars[i].open=rates[i].open; bars[i].high=rates[i].high; bars[i].low=rates[i].low;
         bars[i].close=rates[i].close; bars[i].volume=(double)rates[i].tick_volume;
         bars[i].spread.present=true; bars[i].spread.value=(double)rates[i].spread;
      }
      return true;
   }
public:
   virtual bool Observe(const string symbol,const long m5_from,const long h1_from,
                        AZBar &m5[],AZBar &h1[],AZRateObservation &observed,AZError &error)
   {
      observed.monotonic_ms=GetTickCount64(); observed.server_epoch=0;
      observed.connected=(bool)TerminalInfoInteger(TERMINAL_CONNECTED) || (bool)MQLInfoInteger(MQL_TESTER);
      observed.synchronized=false; ArrayResize(m5,0); ArrayResize(h1,0);
      MqlTick before,after;
      if(!observed.connected || !SymbolInfoTick(symbol,before) || before.time<=0)
         return AZFail(error,"rates_wait","no native quote available");
      datetime five_before=iTime(symbol,PERIOD_M5,0),hour_before=iTime(symbol,PERIOD_H1,0);
      if(!Read(symbol,PERIOD_M5,m5_from,256,m5,error) || !Read(symbol,PERIOD_H1,h1_from,128,h1,error)) return false;
      if(!SymbolInfoTick(symbol,after) || before.time_msc!=after.time_msc ||
         five_before!=iTime(symbol,PERIOD_M5,0) || hour_before!=iTime(symbol,PERIOD_H1,0))
         return AZFail(error,"rates_wait","quote/successor changed across native reads");
      observed.server_epoch=(long)after.time; observed.monotonic_ms=GetTickCount64();
      observed.synchronized=true; error.code=""; error.message=""; return true;
   }
};
bool AZSamePrice(const AZBar &a,const AZBar &b)
{
   return a.server_open==b.server_open && a.server_close==b.server_close &&
      a.open==b.open && a.high==b.high && a.low==b.low && a.close==b.close &&
      a.spread.present==b.spread.present && (!a.spread.present || a.spread.value==b.spread.value);
}
bool AZFeedBarValid(const AZBar &bar,const int seconds)
{
   return bar.id!="" && bar.timeframe==(seconds==300 ? "M5" : "H1") &&
      AZClockEpoch(bar.server_open) && AZClockEpoch(bar.server_close) &&
      bar.server_close-bar.server_open==seconds &&
      MathIsValidNumber(bar.open) && bar.open>0 && MathIsValidNumber(bar.high) && bar.high>0 &&
      MathIsValidNumber(bar.low) && bar.low>0 && MathIsValidNumber(bar.close) && bar.close>0 &&
      MathIsValidNumber(bar.volume) && bar.volume>=0 &&
      bar.high>=MathMax(bar.open,bar.close) && bar.low<=MathMin(bar.open,bar.close) && bar.low<=bar.high &&
      (!bar.spread.present || (MathIsValidNumber(bar.spread.value) && bar.spread.value>=0));
}
string AZBarRevisionField(const AZBar &original,const AZBar &observed)
{
   if(original.id!=observed.id) return "row_id";
   if(ArraySize(original.quality_flags)!=ArraySize(observed.quality_flags)) return "quality_flags";
   for(int i=0;i<ArraySize(original.quality_flags);i++)
      if(original.quality_flags[i]!=observed.quality_flags[i]) return "quality_flags";
   if(original.spread.present!=observed.spread.present ||
      (original.spread.present && original.spread.value!=observed.spread.value)) return "spread";
   if(!AZSamePrice(original,observed)) return "ohlc";
   return "";
}
int AZFindBar(const AZBar &bars[],const long epoch)
{ for(int i=0;i<ArraySize(bars);i++) if(bars[i].server_open==epoch) return i; return -1; }
void AZCopyBars(const AZBar &source[],AZBar &target[])
{ ArrayResize(target,ArraySize(source)); for(int i=0;i<ArraySize(source);i++) target[i]=source[i]; }
void AZUpdateSamples(const AZBar &current[],AZBar &previous[])
{
   AZBar next[]; AZCopyBars(current,next);
   for(int i=0;i<ArraySize(next);i++)
   { int old=AZFindBar(previous,next[i].server_open); if(old>=0) next[i]=previous[old]; }
   AZCopyBars(next,previous);
}
class CAZFeed
{
private:
   string m_symbol;
   AZClockMap m_map;
   // Operating view: the historical map stays m_map for configuration
   // comparisons and retained-bar validation; new mapping decisions
   // use the effective map while it is set.
   AZClockMap m_effective; bool m_use_effective;
   void MapForUse(AZClockMap &map) { map=m_use_effective ? m_effective : m_map; }
   CAZNativeRates m_native;
   CAZRateSource *m_source;
   AZFeedCheckpoint m_checkpoint;
   AZBar m_previous_m5[],m_previous_h1[];
   ulong m_sample_ms,m_progress_ms,m_last_ms;
   bool m_has_sample,m_has_progress,m_has_monotonic,m_configured;
   void ResetSamples()
   {
      m_has_sample=false; m_has_progress=false; m_has_monotonic=false;
      ArrayResize(m_previous_m5,0); ArrayResize(m_previous_h1,0);
   }
   bool Wait(AZHealth &health,AZError &error,const string reason)
   { health.ready=false; health.reason=reason; error.code=""; error.message=""; return true; }
   bool Reject(AZHealth &health,AZError &error,const string code,const string message)
   { health.ready=false; health.reason=code; return AZFail(error,code,message); }
   bool Revision(const AZBar &original,const AZBar &observed,const string field,AZHealth &health,AZError &error)
   {
      m_checkpoint.blocked_reason.present=true; m_checkpoint.blocked_reason.value="feed_revision:"+field;
      m_checkpoint.integrity_revision.present=true; m_checkpoint.integrity_revision.field=field;
      m_checkpoint.integrity_revision.original=original; m_checkpoint.integrity_revision.observed=observed;
      health.durable_halt=m_checkpoint.blocked_reason;
      health.ready=false; health.reason=m_checkpoint.blocked_reason.value;
      return AZFail(error,"feed_revision","closed input integrity revision: "+field);
   }
   bool Closed(const AZBar &raw[],const int seconds,const long now,AZBar &closed[],AZError &error)
   {
      ArrayResize(closed,0);
      for(int i=0;i<ArraySize(raw);i++)
      {
         AZBar bar=raw[i];
         if(!AZFeedBarValid(bar,seconds))
            return AZFail(error,"feed_invalid_bar","malformed native bar observation");
         if(i>0 && bar.server_open<raw[i-1].server_close)
            return AZFail(error,"feed_overlap","strictly ordered nonoverlapping input required");
         // The final row is never closed by elapsed wall time alone. Its native
         // successor must be observed, at/after its close, under the mapped clock.
         // Positive observed gaps remain present. A later successor can confirm
         // completion, but a supplied future row cannot act as observed evidence.
         if(i+1>=ArraySize(raw) || raw[i+1].server_open<bar.server_close ||
            raw[i+1].server_open>now || bar.server_close>now) continue;
         datetime open_utc,close_utc,next_utc; AZClockMap use_map; MapForUse(use_map);
         if(!AZMapTime(bar.server_open,use_map,open_utc,error) ||
            !AZMapTime(bar.server_close,use_map,close_utc,error) ||
            !AZMapTime(raw[i+1].server_open,use_map,next_utc,error)) return false;
         if((long)close_utc-(long)open_utc!=seconds || next_utc<close_utc)
            return AZFail(error,"clock_bar_transition","bar straddles an ambiguous clock transition");
         if(!AZUTCText((long)open_utc,bar.utc_open.value,error) ||
            !AZUTCText((long)close_utc,bar.utc_close.value,error)) return false;
         bar.utc_open.present=true; bar.utc_close.present=true;
         bar.envelope.time_basis="utc"; bar.envelope.utc=bar.utc_close;
         int n=ArraySize(closed); ArrayResize(closed,n+1); closed[n]=bar;
      }
      return true;
   }
   bool H1AvailableThrough(const AZBar &raw[],const long now,const long cutoff,bool &available,AZError &error)
   {
      available=false; int latest=-1;
      for(int i=0;i<ArraySize(raw);i++) if(raw[i].server_open<=now) latest=i;
      if(latest<0) return true;
      datetime latest_open_utc,cutoff_utc; AZClockMap use_map; MapForUse(use_map);
      if(!AZMapTime(raw[latest].server_open,use_map,latest_open_utc,error) ||
         !AZMapTime(cutoff,use_map,cutoff_utc,error)) return false;
      // Current observed interval, including an observed reopening, proves H1
      // availability. At its nominal close a new observed successor is required.
      // This is not an invented wall-hour bar or a predicted closure calendar.
      available=raw[latest].server_close>cutoff && (long)latest_open_utc+3600>(long)cutoff_utc;
      return true;
   }
   bool CompareOriginals(const AZBar &bars[],const AZBar &originals[],AZHealth &health,AZError &error)
   {
      for(int i=0;i<ArraySize(bars);i++)
      {
         int old=AZFindBar(originals,bars[i].server_open);
         if(old>=0)
         {
            string field=AZBarRevisionField(originals[old],bars[i]);
            if(field!="") return Revision(originals[old],bars[i],field,health,error);
         }
      }
      return true;
   }
   bool JournalVolume(const AZBar &original,const AZBar &observed,AZError &error)
   {
      int index=-1;
      for(int i=0;i<ArraySize(m_checkpoint.volume_fingerprints);i++)
         if(m_checkpoint.volume_fingerprints[i].bar_id==original.id) { index=i; break; }
      double last=index>=0 ? m_checkpoint.volume_fingerprints[index].observed_volume : original.volume;
      if(last==observed.volume) return true;
      int event=ArraySize(m_checkpoint.volume_revisions);
      if(event>=384) return AZFail(error,"feed_journal_capacity","durably commit and acknowledge pending volume events");
      if(m_checkpoint.next_revision_sequence==LONG_MAX)
         return AZFail(error,"numeric_overflow","volume revision sequence exhausted");
      if(index<0)
      {
         index=ArraySize(m_checkpoint.volume_fingerprints);
         if(index>=768) return AZFail(error,"feed_journal_capacity","retained revision fingerprint capacity exceeded");
         ArrayResize(m_checkpoint.volume_fingerprints,index+1);
      }
      ArrayResize(m_checkpoint.volume_revisions,event+1);
      m_checkpoint.volume_revisions[event].sequence=m_checkpoint.next_revision_sequence++;
      m_checkpoint.volume_revisions[event].bar_id=original.id;
      m_checkpoint.volume_revisions[event].original_volume=original.volume;
      m_checkpoint.volume_revisions[event].observed_volume=observed.volume;
      m_checkpoint.volume_revisions[event].server_epoch=m_checkpoint.last_server_epoch;
      m_checkpoint.volume_fingerprints[index].bar_id=original.id;
      m_checkpoint.volume_fingerprints[index].observed_volume=observed.volume;
      return true;
   }
   bool ObserveVolumes(const AZBar &current[],const AZBar &accepted[],const AZBar &previous[],AZError &error)
   {
      for(int i=0;i<ArraySize(current);i++)
      {
         int old=AZFindBar(accepted,current[i].server_open),pending=AZFindBar(previous,current[i].server_open);
         if(old>=0) { if(!JournalVolume(accepted[old],current[i],error)) return false; }
         else if(pending>=0 && !JournalVolume(previous[pending],current[i],error)) return false;
      }
      return true;
   }
   void PruneFingerprints()
   {
      int kept=0;
      for(int i=0;i<ArraySize(m_checkpoint.volume_fingerprints);i++)
      {
         string id=m_checkpoint.volume_fingerprints[i].bar_id; bool retain=false;
         for(int j=0;j<ArraySize(m_checkpoint.m5);j++) if(m_checkpoint.m5[j].id==id) retain=true;
         for(int j=0;j<ArraySize(m_checkpoint.h1);j++) if(m_checkpoint.h1[j].id==id) retain=true;
         for(int j=0;j<ArraySize(m_previous_m5);j++) if(m_previous_m5[j].id==id) retain=true;
         for(int j=0;j<ArraySize(m_previous_h1);j++) if(m_previous_h1[j].id==id) retain=true;
         if(retain) m_checkpoint.volume_fingerprints[kept++]=m_checkpoint.volume_fingerprints[i];
      }
      // Uncommitted events live in a separate queue and are NEVER pruned here.
      ArrayResize(m_checkpoint.volume_fingerprints,kept);
   }
   bool Append(const AZBar &current[],const AZBar &previous[],const long cutoff,const int retain,
               AZBar &archive[],AZBar &emitted[],AZError &error)
   {
      long last=ArraySize(archive)>0 ? archive[ArraySize(archive)-1].server_open : -1;
      for(int i=0;i<ArraySize(current);i++)
      {
         if(current[i].server_close>cutoff) continue;
         int original=AZFindBar(archive,current[i].server_open);
         if(original>=0)
         { if(!JournalVolume(archive[original],current[i],error)) return false; continue; }
         if(current[i].server_open<=last) continue;
         AZBar bar=current[i]; int earlier=AZFindBar(previous,bar.server_open);
         if(earlier>=0) bar=previous[earlier]; // retain the original sample's volume/flags/ID
         if(!JournalVolume(bar,current[i],error)) return false;
         int n=ArraySize(archive); ArrayResize(archive,n+1); archive[n]=bar;
         n=ArraySize(emitted); ArrayResize(emitted,n+1); emitted[n]=bar;
      }
      int size=ArraySize(archive),skip=MathMax(0,size-retain);
      if(skip>0)
      {
         for(int i=skip;i<size;i++) archive[i-skip]=archive[i];
         ArrayResize(archive,retain);
      }
      return true;
   }
   bool Stable(const AZBar &current[],const AZBar &previous[])
   {
      if(ArraySize(current)!=ArraySize(previous)) return false;
      for(int i=0;i<ArraySize(current);i++) if(!AZSamePrice(current[i],previous[i]) || current[i].id!=previous[i].id) return false;
      return true;
   }
   bool Overlap(const AZBar &raw[],const AZBar &accepted[])
   { return ArraySize(accepted)==0 || AZFindBar(raw,accepted[ArraySize(accepted)-1].server_open)>=0; }
public:
   CAZFeed() { m_configured=false; m_source=NULL; m_sample_ms=0; m_progress_ms=0; m_last_ms=0; ResetSamples(); }
   bool Configure(const string symbol,const AZClockMap &map,CAZRateSource *source,AZError &error)
   {
      if(symbol=="") return AZFail(error,"feed_binding","symbol required");
      m_symbol=symbol; m_map=map; m_use_effective=false; m_source=(source==NULL ? GetPointer(m_native) : source);
      AZFeedCheckpoint empty; m_checkpoint=empty;
      m_checkpoint.symbol=symbol; m_checkpoint.map_id=map.id; m_checkpoint.map_version=map.map_version;
      ResetSamples(); m_configured=true; error.code=""; error.message=""; return true;
   }
   // Effective operating view from the configured historical map plus
   // retained lineages. Configuration comparisons keep using m_map.
   bool SetOperatingView(const AZClockLineage &lineages[],AZError &error)
   {
      AZClockMap effective; if(!AZOperatingView(m_map,lineages,effective,error)) return false;
      m_effective=effective; m_use_effective=true; return true;
   }
   void Checkpoint(AZState &state) { state.feed=m_checkpoint; }
   // Caller may acknowledge only AFTER durable journal commit. Repeated committed
   // acknowledgements are idempotent; observed fingerprints remain independent.
   bool AcknowledgeVolumeRevisions(const long through_sequence,AZError &error)
   {
      if(!m_configured || through_sequence<0 || through_sequence>=m_checkpoint.next_revision_sequence)
         return AZFail(error,"feed_journal_ack","acknowledgement outside issued sequence");
      if(through_sequence<=m_checkpoint.last_acknowledged_revision)
      { error.code=""; error.message=""; return true; }
      int kept=0;
      for(int i=0;i<ArraySize(m_checkpoint.volume_revisions);i++)
      {
         if(m_checkpoint.volume_revisions[i].sequence!=m_checkpoint.last_acknowledged_revision+i+1)
            return AZFail(error,"feed_journal_ack","corrupt pending sequence ordering");
      }
      if(ArraySize(m_checkpoint.volume_revisions)!=m_checkpoint.next_revision_sequence-m_checkpoint.last_acknowledged_revision-1)
         return AZFail(error,"feed_journal_ack","missing pending sequence");
      for(int i=0;i<ArraySize(m_checkpoint.volume_revisions);i++)
         if(m_checkpoint.volume_revisions[i].sequence>through_sequence)
            m_checkpoint.volume_revisions[kept++]=m_checkpoint.volume_revisions[i];
      ArrayResize(m_checkpoint.volume_revisions,kept);
      m_checkpoint.last_acknowledged_revision=through_sequence;
      error.code=""; error.message=""; return true;
   }
   bool Restore(const AZState &state,AZError &error)
   {
      if(!m_configured || state.feed.symbol!=m_symbol || state.feed.map_id!=m_map.id ||
         state.feed.map_version!=m_map.map_version || ArraySize(state.feed.m5)>200 ||
         ArraySize(state.feed.h1)>100 || ArraySize(state.feed.volume_revisions)>384 ||
         ArraySize(state.feed.volume_fingerprints)>768 || state.feed.last_acknowledged_revision<0 ||
         state.feed.next_revision_sequence<=state.feed.last_acknowledged_revision ||
         (ArraySize(state.feed.m5)==0)!=(ArraySize(state.feed.h1)==0))
         return AZFail(error,"feed_checkpoint_binding","checkpoint symbol/map/bounds mismatch");
      if(state.feed.blocked_reason.present!=state.feed.integrity_revision.present ||
         (state.feed.integrity_revision.present &&
          (state.feed.integrity_revision.field=="" ||
           AZBarRevisionField(state.feed.integrity_revision.original,state.feed.integrity_revision.observed)!=state.feed.integrity_revision.field ||
           state.feed.blocked_reason.value!="feed_revision:"+state.feed.integrity_revision.field)))
         return AZFail(error,"feed_checkpoint_invalid","invalid integrity revision diagnostics");
      // Validate restored originals with the active evidence; never trust persisted
      // UTC or a fabricated/developing bar merely because the JSON was well formed.
      for(int frame=0;frame<2;frame++)
      {
         AZBar bars[];
         if(frame==0) AZCopyBars(state.feed.m5,bars); else AZCopyBars(state.feed.h1,bars);
         for(int i=0;i<ArraySize(bars);i++)
         {
            datetime utc; string text,open_text;
            if(!AZMapTime(bars[i].server_close,m_map,utc,error) || !AZUTCText((long)utc,text,error) ||
               !AZMapTime(bars[i].server_open,m_map,utc,error) || !AZUTCText((long)utc,open_text,error)) return false;
            if(!AZFeedBarValid(bars[i],frame==0 ? 300 : 3600) ||
               !bars[i].utc_close.present || bars[i].utc_close.value!=text ||
               !bars[i].utc_open.present || bars[i].utc_open.value!=open_text ||
               bars[i].server_close>state.feed.last_server_epoch ||
               (i>0 && bars[i].server_open<bars[i-1].server_close))
               return AZFail(error,"feed_checkpoint_invalid","invalid restored original bars");
         }
      }
      if(ArraySize(state.feed.volume_revisions)!=state.feed.next_revision_sequence-state.feed.last_acknowledged_revision-1)
         return AZFail(error,"feed_checkpoint_invalid","missing pending revision sequence");
      for(int i=0;i<ArraySize(state.feed.volume_revisions);i++)
      {
         AZVolumeRevision event=state.feed.volume_revisions[i];
         if(event.sequence!=state.feed.last_acknowledged_revision+i+1 || event.bar_id=="" ||
            !MathIsValidNumber(event.original_volume) || !MathIsValidNumber(event.observed_volume) ||
            event.original_volume<0 || event.observed_volume<0 || event.server_epoch>state.feed.last_server_epoch)
            return AZFail(error,"feed_checkpoint_invalid","corrupt pending revision evidence");
      }
      for(int i=0;i<ArraySize(state.feed.volume_fingerprints);i++)
      {
         if(state.feed.volume_fingerprints[i].bar_id=="" || !MathIsValidNumber(state.feed.volume_fingerprints[i].observed_volume) ||
            state.feed.volume_fingerprints[i].observed_volume<0)
            return AZFail(error,"feed_checkpoint_invalid","invalid observed-volume fingerprint");
         for(int j=0;j<i;j++) if(state.feed.volume_fingerprints[i].bar_id==state.feed.volume_fingerprints[j].bar_id)
            return AZFail(error,"feed_checkpoint_invalid","duplicate observed-volume fingerprint");
      }
      m_checkpoint=state.feed; ResetSamples(); error.code=""; error.message=""; return true;
   }
   bool Poll(AZBar &m5[],AZBar &h1[],AZHealth &health,AZError &error)
   {
      ArrayResize(m5,0); ArrayResize(h1,0); health.ready=false; health.reason="";
      health.durable_halt.present=false; error.code=""; error.message="";
      if(!m_configured || CheckPointer(m_source)==POINTER_INVALID)
         return Reject(health,error,"feed_binding","feed is not configured");
      if(m_checkpoint.blocked_reason.present)
      {
         health.durable_halt=m_checkpoint.blocked_reason; health.reason=m_checkpoint.blocked_reason.value;
         return AZFail(error,"feed_revision","persisted closed input integrity revision: "+m_checkpoint.integrity_revision.field);
      }
      AZBar raw_m5[],raw_h1[],five[],hour[]; AZRateObservation observed;
      long from_m5=ArraySize(m_checkpoint.m5)>0 ? m_checkpoint.m5[ArraySize(m_checkpoint.m5)-1].server_open : 0;
      long from_h1=ArraySize(m_checkpoint.h1)>0 ? m_checkpoint.h1[ArraySize(m_checkpoint.h1)-1].server_open : 0;
      if(!m_source.Observe(m_symbol,from_m5,from_h1,raw_m5,raw_h1,observed,error))
      { m_has_sample=false; return Wait(health,error,error.code=="catchup_window" ? "catchup_window" : "rates_wait"); }
      if(!observed.connected || !observed.synchronized || ArraySize(raw_m5)==0 || ArraySize(raw_h1)==0)
      { m_has_sample=false; return Wait(health,error,"rates_wait"); }
      if(ArraySize(raw_m5)>256 || ArraySize(raw_h1)>128)
         return Reject(health,error,"feed_source_bounds","source exceeded bounded batch contract");
      datetime mapped; AZClockMap use_map; MapForUse(use_map);
      if(!AZMapTime(observed.server_epoch,use_map,mapped,error)) { health.reason=error.code; return false; }
      if(observed.server_epoch<m_checkpoint.last_server_epoch)
         return Reject(health,error,"feed_clock_backward","mapped server progression moved backwards");
      if(m_checkpoint.last_server_epoch>0)
      {
         datetime prior;
         if(!AZMapTime(m_checkpoint.last_server_epoch,use_map,prior,error)) { health.reason=error.code; return false; }
         if(mapped<prior) return Reject(health,error,"feed_clock_backward","mapped UTC progression moved backwards");
      }
      if(m_has_monotonic && observed.monotonic_ms<m_last_ms)
         return Reject(health,error,"feed_monotonic_backward","observation timer moved backwards");
      if(!m_has_progress || observed.server_epoch>m_checkpoint.last_server_epoch)
      { m_progress_ms=observed.monotonic_ms; m_has_progress=true; }
      m_has_monotonic=true; m_last_ms=observed.monotonic_ms;
      m_checkpoint.last_server_epoch=observed.server_epoch;
      if(!Overlap(raw_m5,m_checkpoint.m5) || !Overlap(raw_h1,m_checkpoint.h1))
      { m_has_sample=false; return Wait(health,error,"catchup_window"); }
      if(!Closed(raw_m5,300,observed.server_epoch,five,error) || !Closed(raw_h1,3600,observed.server_epoch,hour,error))
      { health.reason=error.code; return false; }
      if(!CompareOriginals(five,m_checkpoint.m5,health,error) || !CompareOriginals(hour,m_checkpoint.h1,health,error) ||
         !CompareOriginals(five,m_previous_m5,health,error) || !CompareOriginals(hour,m_previous_h1,health,error)) return false;
      AZFeedCheckpoint before_volume=m_checkpoint;
      if(!ObserveVolumes(five,m_checkpoint.m5,m_previous_m5,error) || !ObserveVolumes(hour,m_checkpoint.h1,m_previous_h1,error))
      { m_checkpoint=before_volume; health.reason=error.code; return false; }
      bool new_m5=false,new_h1=false;
      for(int i=0;i<ArraySize(five);i++) if(five[i].server_open>from_m5 || from_m5==0) new_m5=true;
      for(int i=0;i<ArraySize(hour);i++) if(hour[i].server_open>from_h1 || from_h1==0) new_h1=true;
      if(ArraySize(m_checkpoint.m5)==0 && (ArraySize(five)<200 || ArraySize(hour)<100))
      { AZUpdateSamples(five,m_previous_m5); AZUpdateSamples(hour,m_previous_h1); m_sample_ms=observed.monotonic_ms; m_has_sample=true; PruneFingerprints(); return Wait(health,error,"warmup"); }
      bool stable=m_has_sample && Stable(five,m_previous_m5) && Stable(hour,m_previous_h1);
      // Accepted duplicates need no new stability delay; Restore explicitly clears
      // this permission until two fresh observations have matched.
      if(!stable && !(m_has_sample && !new_m5 && !new_h1))
      {
         AZUpdateSamples(five,m_previous_m5); AZUpdateSamples(hour,m_previous_h1);
         m_sample_ms=observed.monotonic_ms; m_has_sample=true;
         PruneFingerprints();
         return Wait(health,error,"stabilizing");
      }
      if(observed.monotonic_ms-m_sample_ms<2000) return Wait(health,error,"stabilizing");
      long last_five=ArraySize(five)>0 ? five[ArraySize(five)-1].server_close : 0;
      bool h1_available=false;
      if(!H1AvailableThrough(raw_h1,observed.server_epoch,last_five,h1_available,error))
      { health.reason=error.code; return false; }
      if(!h1_available) return Wait(health,error,"h1_boundary");
      if(observed.monotonic_ms-m_progress_ms>60000) return Wait(health,error,"no_new_quote");
      // Both frames stage together, and H1 never advances beyond processed M5.
      AZFeedCheckpoint before=m_checkpoint;
      if(!Append(five,m_previous_m5,last_five,200,m_checkpoint.m5,m5,error) ||
         !Append(hour,m_previous_h1,last_five,100,m_checkpoint.h1,h1,error))
      { m_checkpoint=before; ArrayResize(m5,0); ArrayResize(h1,0); health.reason=error.code; return false; }
      if(ArraySize(m_checkpoint.m5)<200 || ArraySize(m_checkpoint.h1)<100)
      { m_checkpoint=before; ArrayResize(m5,0); ArrayResize(h1,0); return Wait(health,error,"warmup"); }
      AZUpdateSamples(five,m_previous_m5); AZUpdateSamples(hour,m_previous_h1);
      PruneFingerprints();
      health.ready=true; health.reason="ready";
      health.last_bar_id.present=true; health.last_bar_id.value=m_checkpoint.m5[ArraySize(m_checkpoint.m5)-1].id;
      return true;
   }
};
#endif

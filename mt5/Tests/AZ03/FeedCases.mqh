#ifndef AZ03_FEED_CASES_MQH
#define AZ03_FEED_CASES_MQH
#include "Feed.mqh"
#include "Wire.mqh"

// Only the I/O seam is injected. Poll, clock validation, stability and checkpoint
// logic below execute the production native implementation.
class CAZFixtureRates : public CAZRateSource
{
public:
   AZBar five[],hour[];
   AZRateObservation observation;
   bool fail_read;
   long requested_m5,requested_h1;
   CAZFixtureRates() { fail_read=false; requested_m5=0; requested_h1=0; }
   virtual bool Observe(const string symbol,const long m5_from,const long h1_from,
                        AZBar &m5[],AZBar &h1[],AZRateObservation &observed,AZError &error)
   {
      requested_m5=m5_from; requested_h1=h1_from;
      observed=observation;
      ArrayResize(m5,0); ArrayResize(h1,0);
      if(fail_read) return AZFail(error,"rates_wait","injected CopyRates unavailable");
      for(int i=0;i<ArraySize(five) && ArraySize(m5)<256;i++) if(five[i].server_open>=m5_from)
      { int n=ArraySize(m5); ArrayResize(m5,n+1); m5[n]=five[i]; }
      for(int i=0;i<ArraySize(hour) && ArraySize(h1)<128;i++) if(hour[i].server_open>=h1_from)
      { int n=ArraySize(h1); ArrayResize(h1,n+1); h1[n]=hour[i]; }
      return true;
   }
};
AZClockMap AZFixtureClock()
{
   AZClockMap map; map.id="fixture-clock"; map.map_version="fixture-v1";
   map.verified=true; map.evidence_id.present=true; map.evidence_id.value="fixture-only";
   map.server_from=(long)D'2025.01.01'; map.server_until=(long)D'2028.01.01';
   ArrayResize(map.rows,1);
   map.rows[0].server_from=map.server_from; map.rows[0].server_until=map.server_until;
   map.rows[0].utc_from=map.server_from; map.rows[0].utc_until=map.server_until;
   map.rows[0].offset_seconds=0; map.rows[0].provenance="injected fixture only";
   map.rows[0].version=map.map_version;
   ArrayResize(map.ny_rows,3);
   map.ny_rows[0].utc_from=(long)D'2026.01.01';
   map.ny_rows[0].utc_until=(long)D'2026.03.08 07:00'; map.ny_rows[0].offset_seconds=-18000;
   map.ny_rows[1].utc_from=map.ny_rows[0].utc_until;
   map.ny_rows[1].utc_until=(long)D'2026.11.01 06:00'; map.ny_rows[1].offset_seconds=-14400;
   map.ny_rows[2].utc_from=map.ny_rows[1].utc_until;
   map.ny_rows[2].utc_until=(long)D'2027.01.01'; map.ny_rows[2].offset_seconds=-18000;
   for(int i=0;i<3;i++)
   { map.ny_rows[i].provenance="explicit dated NY2026 fixture"; map.ny_rows[i].version="ny2026"; }
   return map;
}
void AZFixtureBar(AZBar &bar,const long start,const int seconds)
{
   bar.id=(seconds==300 ? "M5:" : "H1:")+IntegerToString(start);
   bar.timeframe=(seconds==300 ? "M5" : "H1"); bar.server_open=start;
   bar.server_close=start+seconds; bar.open=100; bar.high=101; bar.low=99;
   bar.close=100.5; bar.volume=4; bar.spread.present=true; bar.spread.value=2;
   ArrayResize(bar.quality_flags,0);
}
void AZFixtureSource(CAZFixtureRates &source)
{
   const long now=(long)D'2026.01.06 04:00';
   source.observation.server_epoch=now; source.observation.monotonic_ms=10000;
   source.observation.connected=true; source.observation.synchronized=true;
   ArrayResize(source.five,201); ArrayResize(source.hour,101);
   for(int i=0;i<=200;i++) AZFixtureBar(source.five[i],now-(200-i)*300,300);
   for(int i=0;i<=100;i++) AZFixtureBar(source.hour[i],now-(100-i)*3600,3600);
   ArrayResize(source.five[0].quality_flags,1); source.five[0].quality_flags[0]="archive_flag";
}
bool AZFixtureReady(CAZFeed &feed,CAZFixtureRates &source,AZBar &m5[],AZBar &h1[],
                    AZHealth &health,AZError &error)
{
   bool first=feed.Poll(m5,h1,health,error);
   source.observation.monotonic_ms+=2000;
   return first && feed.Poll(m5,h1,health,error) && health.ready;
}
void AZFixtureClosure(CAZFixtureRates &source)
{
   AZFixtureSource(source);
   const long close=(long)D'2026.01.09 22:00',reopen=(long)D'2026.01.12 04:00';
   for(int i=0;i<199;i++) AZFixtureBar(source.five[i],close-(199-i)*300,300);
   AZFixtureBar(source.five[199],reopen,300); AZFixtureBar(source.five[200],reopen+300,300);
   for(int i=0;i<100;i++) AZFixtureBar(source.hour[i],close-(100-i)*3600,3600);
   AZFixtureBar(source.hour[100],reopen,3600);
   source.observation.server_epoch=reopen+300;
   ArrayResize(source.five[199].quality_flags,1); source.five[199].quality_flags[0]="original_gap_flag";
}
string AZFeedReviewFixCases()
{
   AZClockMap map=AZFixtureClock(); AZError error; AZHealth health; AZBar five[],hour[];
   CAZFixtureRates start_source; AZFixtureClosure(start_source); CAZFeed start;
   start.Configure("AZ03-FIXTURE",map,GetPointer(start_source),error);
   bool startup=AZFixtureReady(start,start_source,five,hour,health,error);
   int startup_m5=ArraySize(five),startup_h1=ArraySize(hour);
   long reopened_close=startup_m5>0 ? five[startup_m5-1].server_close : 0;
   long observed_h1_close=startup_h1>0 ? hour[startup_h1-1].server_close : 0;
   long observed_gap=startup_m5==200 ? five[199].server_open-five[198].server_close : 0;
   AZAssert(startup && startup_m5==200 && startup_h1==100 && observed_gap==194400 &&
      five[199].id==start_source.five[199].id && five[199].quality_flags[0]=="original_gap_flag",
      "observed_gap_startup_preserves_every_row");
   AZAssert(startup && reopened_close==(long)D'2026.01.12 04:05' &&
      observed_h1_close==(long)D'2026.01.09 22:00',"reopening_m5_before_first_postgap_h1_close");
   // Advance through the first actually completed postgap H1, without filling the gap.
   ArrayResize(start_source.five,213); ArrayResize(start_source.hour,102);
   for(int i=201;i<=212;i++) AZFixtureBar(start_source.five[i],(long)D'2026.01.12 04:05'+(i-200)*300,300);
   AZFixtureBar(start_source.hour[101],(long)D'2026.01.12 05:00',3600);
   start_source.observation.server_epoch=(long)D'2026.01.12 05:05';
   start_source.observation.monotonic_ms+=2000; start.Poll(five,hour,health,error);
   start_source.observation.monotonic_ms+=2000;
   bool advanced=start.Poll(five,hour,health,error) && health.ready;
   AZState gap_state; start.Checkpoint(gap_state);
   bool m5_gap=false,h1_gap=false;
   for(int i=1;i<ArraySize(gap_state.feed.m5);i++) if(gap_state.feed.m5[i].server_open>gap_state.feed.m5[i-1].server_close) m5_gap=true;
   for(int i=1;i<ArraySize(gap_state.feed.h1);i++) if(gap_state.feed.h1[i].server_open>gap_state.feed.h1[i-1].server_close) h1_gap=true;
   CAZFeed restored; restored.Configure("AZ03-FIXTURE",map,GetPointer(start_source),error);
   bool restored_gap=advanced && restored.Restore(gap_state,error) && restored.Poll(five,hour,health,error) && !health.ready;
   start_source.observation.monotonic_ms+=2000;
   restored_gap=restored_gap && restored.Poll(five,hour,health,error) && health.ready && ArraySize(five)==0 && ArraySize(hour)==0;
   AZAssert(restored_gap && m5_gap && h1_gap,"observed_gap_restore_both_frames_fresh_samples");
   CAZFixtureRates reconnect_source; AZFixtureSource(reconnect_source); CAZFeed reconnect;
   const long before=(long)D'2026.01.09 21:55';
   for(int i=0;i<=200;i++) AZFixtureBar(reconnect_source.five[i],before-(200-i)*300,300);
   for(int i=0;i<=100;i++) AZFixtureBar(reconnect_source.hour[i],(long)D'2026.01.09 21:00'-(100-i)*3600,3600);
   reconnect_source.observation.server_epoch=before;
   reconnect.Configure("AZ03-FIXTURE",map,GetPointer(reconnect_source),error);
   bool before_ready=AZFixtureReady(reconnect,reconnect_source,five,hour,health,error);
   reconnect_source.fail_read=true; reconnect.Poll(five,hour,health,error); reconnect_source.fail_read=false;
   ArrayResize(reconnect_source.five,203); ArrayResize(reconnect_source.hour,102);
   AZFixtureBar(reconnect_source.five[201],(long)D'2026.01.12 04:00',300);
   AZFixtureBar(reconnect_source.five[202],(long)D'2026.01.12 04:05',300);
   AZFixtureBar(reconnect_source.hour[101],(long)D'2026.01.12 04:00',3600);
   reconnect_source.observation.server_epoch=(long)D'2026.01.12 04:05';
   reconnect_source.observation.monotonic_ms+=2000; reconnect.Poll(five,hour,health,error);
   reconnect_source.observation.monotonic_ms+=2000;
   bool reconnected=reconnect.Poll(five,hour,health,error) && health.ready;
   int reconnect_m5=ArraySize(five),reconnect_h1=ArraySize(hour);
   AZAssert(before_ready && reconnected && reconnect_m5==2 && reconnect_h1==1 &&
      five[0].server_open==before && five[1].server_open==(long)D'2026.01.12 04:00',
      "observed_gap_reconnect_catchup_without_dropped_rows");
   CAZFixtureRates future_source; AZFixtureSource(future_source); CAZFeed future;
   future.Configure("AZ03-FIXTURE",map,GetPointer(future_source),error);
   AZFixtureReady(future,future_source,five,hour,health,error);
   ArrayResize(future_source.five,213); ArrayResize(future_source.hour,102);
   for(int i=201;i<=212;i++) AZFixtureBar(future_source.five[i],(long)D'2026.01.06 04:00'+(i-200)*300,300);
   AZFixtureBar(future_source.hour[101],(long)D'2026.01.06 06:00',3600);
   future_source.observation.server_epoch=(long)D'2026.01.06 05:00';
   future_source.observation.monotonic_ms+=2000; future.Poll(five,hour,health,error);
   future_source.observation.monotonic_ms+=2000;
   bool future_held=future.Poll(five,hour,health,error) && !health.ready &&
      health.reason=="h1_boundary" && ArraySize(five)==0 && ArraySize(hour)==0;
   AZAssert(future_held,"future_gap_successor_cannot_close_prior_h1_or_prove_coherence");
   CAZFixtureRates zero_source; AZFixtureSource(zero_source); CAZFeed zero;
   zero.Configure("AZ03-FIXTURE",map,GetPointer(zero_source),error);
   zero_source.five[20].open=0; zero_source.five[20].high=0; zero_source.five[20].low=0; zero_source.five[20].close=0;
   bool zero_rejected=!zero.Poll(five,hour,health,error) && error.code=="feed_invalid_bar";
   AZAssert(zero_rejected,"zero_ohlc_observation_rejected");
   CAZFixtureRates negative_source; AZFixtureSource(negative_source); CAZFeed negative;
   negative.Configure("AZ03-FIXTURE",map,GetPointer(negative_source),error);
   negative_source.hour[20].open=-1; negative_source.hour[20].high=-1; negative_source.hour[20].low=-1; negative_source.hour[20].close=-1;
   bool negative_rejected=!negative.Poll(five,hour,health,error) && error.code=="feed_invalid_bar";
   AZAssert(negative_rejected,"negative_ohlc_observation_rejected");
   CAZFixtureRates valid_source; AZFixtureSource(valid_source); CAZFeed valid;
   valid.Configure("AZ03-FIXTURE",map,GetPointer(valid_source),error);
   AZFixtureReady(valid,valid_source,five,hour,health,error); AZState valid_state,bad_state; valid.Checkpoint(valid_state);
   bad_state=valid_state;
   bad_state.feed.m5[20].open=0; bad_state.feed.m5[20].high=0; bad_state.feed.m5[20].low=0; bad_state.feed.m5[20].close=0;
   bool zero_restore_rejected=!valid.Restore(bad_state,error) && error.code=="feed_checkpoint_invalid";
   AZAssert(zero_restore_rejected,"zero_ohlc_restore_rejected");
   bad_state=valid_state;
   bad_state.feed.h1[20].open=-1; bad_state.feed.h1[20].high=-1; bad_state.feed.h1[20].low=-1; bad_state.feed.h1[20].close=-1;
   bool negative_restore_rejected=!valid.Restore(bad_state,error) && error.code=="feed_checkpoint_invalid";
   AZAssert(negative_restore_rejected,"negative_ohlc_restore_rejected");
   return "\"observed_gaps\":{\"startup_m5\":"+IntegerToString(startup_m5)+",\"startup_h1\":"+
      IntegerToString(startup_h1)+",\"gap_seconds\":"+IntegerToString(observed_gap)+",\"reopening_m5_close\":"+
      IntegerToString(reopened_close)+",\"last_observed_h1_close\":"+IntegerToString(observed_h1_close)+
      ",\"restored\":"+(restored_gap ? "true" : "false")+",\"reconnect_m5\":"+IntegerToString(reconnect_m5)+
      ",\"reconnect_h1\":"+IntegerToString(reconnect_h1)+",\"future_successor_held\":"+(future_held ? "true" : "false")+
      "},\"nonpositive_prices\":{\"zero_observation_rejected\":"+(zero_rejected ? "true" : "false")+
      ",\"negative_observation_rejected\":"+(negative_rejected ? "true" : "false")+
      ",\"zero_restore_rejected\":"+(zero_restore_rejected ? "true" : "false")+
      ",\"negative_restore_rejected\":"+(negative_restore_rejected ? "true" : "false")+"}";
}
string AZFeedCases()
{
   string review_cases=AZFeedReviewFixCases();
   AZError error; AZClockMap map=AZFixtureClock(); datetime utc=0;
   bool clock_ok=AZMapTime((long)D'2026.01.01',map,utc,error);
   AZAssert(clock_ok && utc==D'2026.01.01',"clock_explicit_interval");
   AZClockMap unknown=map; unknown.verified=false;
   bool unknown_ok=AZMapTime((long)D'2026.01.01',unknown,utc,error);
   AZAssert(!unknown_ok && error.code=="clock_unverified","unknown_dst_map");
   unknown=map; ArrayResize(unknown.rows,0);
   AZAssert(!AZMapTime((long)D'2026.01.01',unknown,utc,error),"missing_interval_not_envelope_fallback");
   unknown=map; unknown.rows[0].provenance="";
   AZAssert(!AZMapTime((long)D'2026.01.01',unknown,utc,error),"missing_clock_provenance");
   unknown=map; unknown.rows[0].utc_until--;
   AZAssert(!AZMapTime((long)D'2026.01.01',unknown,utc,error),"interval_endpoint_mismatch");
   unknown=map; ArrayResize(unknown.rows,2); unknown.rows[1]=unknown.rows[0];
   AZAssert(!AZMapTime((long)D'2026.01.01',unknown,utc,error),"ambiguous_clock_interval");
   AZAssert(!AZMapTime((long)D'2028.01.01',map,utc,error),"interval_exclusive_end");
   int spring_before=0,spring_after=0,autumn_before=0,autumn_after=0,offset=0;
   bool ny=AZNewYorkOffset((long)D'2026.03.08 06:59:59',map,spring_before,error) &&
      AZNewYorkOffset((long)D'2026.03.08 07:00',map,spring_after,error) &&
      AZNewYorkOffset((long)D'2026.11.01 05:59:59',map,autumn_before,error) &&
      AZNewYorkOffset((long)D'2026.11.01 06:00',map,autumn_after,error);
   AZAssert(ny && spring_before==-18000 && spring_after==-14400,"ny_spring2026");
   AZAssert(ny && autumn_before==-14400 && autumn_after==-18000,"ny_autumn2026");
   AZAssert(AZNewYorkOffset((long)D'2026.03.20 12:00',map,offset,error) && offset==-14400,
            "ny_eu_spring_divergence");
   AZAssert(AZNewYorkOffset((long)D'2026.10.28 12:00',map,offset,error) && offset==-14400,
            "ny_eu_autumn_divergence");
   AZAssert(AZMapTime((long)D'2026.12.31 23:59:59',map,utc,error) &&
            utc==D'2026.12.31 23:59:59' &&
            AZMapTime((long)D'2027.01.01',map,utc,error) && utc==D'2027.01.01',"year_change");
   AZAssert(!AZNewYorkOffset((long)D'2027.01.01',map,offset,error),"ny_unknown_year");
   // Separate explicit offset fixture; TimeGMT is intentionally irrelevant.
   unknown=map; unknown.rows[0].offset_seconds=7200;
   unknown.rows[0].utc_from-=7200; unknown.rows[0].utc_until-=7200;
   AZAssert(AZMapTime((long)D'2026.03.20 12:00',unknown,utc,error) &&
            utc==D'2026.03.20 10:00',"explicit_offset_not_ny_or_eu_inference");
   // Explicitly dated broker fixtures, not evidence of any real broker policy.
   unknown=map; ArrayResize(unknown.rows,2); unknown.rows[1]=unknown.rows[0];
   unknown.rows[0].offset_seconds=7200; unknown.rows[0].utc_from-=7200;
   unknown.rows[0].server_until=(long)D'2026.03.29 03:00';
   unknown.rows[0].utc_until=(long)D'2026.03.29 01:00';
   unknown.rows[1].server_from=(long)D'2026.03.29 04:00';
   unknown.rows[1].utc_from=(long)D'2026.03.29 01:00';
   unknown.rows[1].offset_seconds=10800; unknown.rows[1].utc_until-=10800;
   bool spring_gap=!AZMapTime((long)D'2026.03.29 03:30',unknown,utc,error);
   unknown.rows[0].offset_seconds=10800; unknown.rows[0].utc_from=map.rows[0].utc_from-10800;
   unknown.rows[0].server_until=(long)D'2026.10.25 04:00';
   unknown.rows[0].utc_until=(long)D'2026.10.25 01:00';
   unknown.rows[1].server_from=(long)D'2026.10.25 03:00';
   unknown.rows[1].utc_from=(long)D'2026.10.25 01:00';
   unknown.rows[1].offset_seconds=7200; unknown.rows[1].utc_until=map.rows[0].utc_until-7200;
   AZAssert(spring_gap && !AZMapTime((long)D'2026.10.25 03:30',unknown,utc,error) &&
      error.code=="clock_ambiguous","explicit_dst_gap_and_repeated_hour_rejected");
   CAZFixtureRates source; AZFixtureSource(source); CAZFeed feed;
   AZBar m5[],h1[]; AZHealth health;
   AZAssert(feed.Configure("AZ03-FIXTURE",map,GetPointer(source),error),"feed_configure");
   bool first=feed.Poll(m5,h1,health,error);
   AZAssert(first && !health.ready && ArraySize(m5)==0 && health.reason=="stabilizing","first_sample_wait");
   source.observation.monotonic_ms+=1999;
   AZAssert(feed.Poll(m5,h1,health,error) && !health.ready && ArraySize(m5)==0,"stable_under_two_seconds");
   source.observation.monotonic_ms++;
   bool ready=feed.Poll(m5,h1,health,error) && health.ready;
   int m5_count=ArraySize(m5),h1_count=ArraySize(h1);
   bool future_h1=false; long last_m5=0,last_h1=0;
   if(m5_count>0) last_m5=m5[m5_count-1].server_close;
   if(h1_count>0) last_h1=h1[h1_count-1].server_close;
   for(int i=0;i<h1_count;i++) if(h1[i].server_close>last_m5) future_h1=true;
   AZAssert(ready && m5_count==200 && h1_count==100,"closed_only_warmup");
   AZAssert(ready && last_h1==last_m5 && !future_h1,"h1_boundary");
   AZAssert(m5_count>0 && m5[0].server_open==source.five[0].server_open &&
            ArraySize(m5[0].quality_flags)==1 && m5[0].quality_flags[0]=="archive_flag" &&
            m5[0].utc_open.present && AZUTCValid(m5[0].utc_open.value),"original_epoch_flags_and_utc");
   source.observation.monotonic_ms+=2000;
   AZAssert(feed.Poll(m5,h1,health,error) && health.ready && ArraySize(m5)==0 && ArraySize(h1)==0,
            "duplicate_noop");
   AZAssert(source.requested_m5==source.five[199].server_open &&
            source.requested_h1==source.hour[99].server_open,"incremental_overlap");
   AZState state; feed.Checkpoint(state);
   CAZFeed restored; restored.Configure("AZ03-FIXTURE",map,GetPointer(source),error);
   bool restore_ok=restored.Restore(state,error) && restored.Poll(m5,h1,health,error) &&
            !health.ready && ArraySize(m5)==0;
   source.observation.monotonic_ms+=2000;
   AZAssert(restore_ok && restored.Poll(m5,h1,health,error) && health.ready && ArraySize(m5)==0,
            "restore_fresh_samples_no_duplicate");
   AZClockMap changed=map; changed.map_version="fixture-v2";
   CAZFeed changed_feed; changed_feed.Configure("AZ03-FIXTURE",changed,GetPointer(source),error);
   AZAssert(!changed_feed.Restore(state,error) && error.code=="feed_checkpoint_binding","restore_map_version_rejected");
   source.five[199].volume=9; source.observation.monotonic_ms+=2000;
   bool volume_ok=feed.Poll(m5,h1,health,error); feed.Checkpoint(state);
   double original=ArraySize(state.feed.m5)>0 ? state.feed.m5[199].volume : 0;
   int journals=ArraySize(state.feed.volume_revisions);
   AZAssert(volume_ok && health.ready && original==4 && journals==1,"volume_only_journal_original_retained");
   source.observation.monotonic_ms+=2000;
   feed.Poll(m5,h1,health,error); feed.Checkpoint(state);
   AZAssert(ArraySize(state.feed.volume_revisions)==1,"volume_revision_journal_idempotent");
   source.five[199].volume=10; source.observation.monotonic_ms+=2000;
   feed.Poll(m5,h1,health,error); feed.Checkpoint(state);
   AZAssert(ArraySize(state.feed.volume_revisions)==2 && state.feed.volume_revisions[0].sequence==1 &&
      state.feed.volume_revisions[1].sequence==2 && state.feed.m5[199].volume==4,"volume_revisions_pending_not_overwritten");
   bool ack=feed.AcknowledgeVolumeRevisions(1,error); feed.Checkpoint(state);
   AZAssert(ack && feed.AcknowledgeVolumeRevisions(1,error) && ArraySize(state.feed.volume_revisions)==1 && state.feed.volume_revisions[0].sequence==2,
            "volume_ack_only_durable_prefix");
   AZAssert(!feed.AcknowledgeVolumeRevisions(-1,error) && !feed.AcknowledgeVolumeRevisions(3,error),
            "volume_ack_invalid_sequence_rejected");
   ack=feed.AcknowledgeVolumeRevisions(2,error); source.five[199].volume=11;
   feed.Poll(m5,h1,health,error); feed.Checkpoint(state);
   AZAssert(ack && ArraySize(state.feed.volume_revisions)==1 && state.feed.volume_revisions[0].sequence==3 &&
      state.feed.m5[199].volume==4,"volume_after_ack_continues_sequence");
   CAZFeed journal_restore; journal_restore.Configure("AZ03-FIXTURE",map,GetPointer(source),error);
   bool journal_restored=journal_restore.Restore(state,error); AZState restored_journal;
   journal_restore.Checkpoint(restored_journal);
   AZAssert(journal_restored && restored_journal.feed.last_acknowledged_revision==2 &&
      restored_journal.feed.next_revision_sequence==4 && ArraySize(restored_journal.feed.volume_revisions)==1 &&
      restored_journal.feed.volume_fingerprints[0].observed_volume==11,"restore_volume_handoff_cursor");
   state.feed.volume_revisions[0].sequence=4;
   AZAssert(!journal_restore.Restore(state,error) && error.code=="feed_checkpoint_invalid","restore_corrupt_revision_order_rejected");
   source.five[199].close=100.6;
   bool price_blocked=!feed.Poll(m5,h1,health,error) && error.code=="feed_revision";
   AZAssert(price_blocked && !health.ready && ArraySize(m5)==0,"ohlc_revision_blocks");
   feed.Checkpoint(state); restored.Configure("AZ03-FIXTURE",map,GetPointer(source),error);
   AZAssert(restored.Restore(state,error) && !restored.Poll(m5,h1,health,error),"revision_block_restored");
   CAZFixtureRates spread_source; AZFixtureSource(spread_source); CAZFeed spread_feed;
   spread_feed.Configure("AZ03-FIXTURE",map,GetPointer(spread_source),error);
   AZFixtureReady(spread_feed,spread_source,m5,h1,health,error);
   spread_source.five[199].spread.value=3;
   bool spread_blocked=!spread_feed.Poll(m5,h1,health,error) && error.code=="feed_revision";
   AZAssert(spread_blocked,"spread_revision_blocks");
   CAZFixtureRates flag_source; AZFixtureSource(flag_source); CAZFeed flag_feed;
   flag_feed.Configure("AZ03-FIXTURE",map,GetPointer(flag_source),error);
   AZFixtureReady(flag_feed,flag_source,m5,h1,health,error);
   ArrayResize(flag_source.five[199].quality_flags,1); flag_source.five[199].quality_flags[0]="new_missing_minutes";
   bool flag_blocked=!flag_feed.Poll(m5,h1,health,error); flag_feed.Checkpoint(state);
   AZAssert(flag_blocked && error.code=="feed_revision" && state.feed.integrity_revision.present &&
      state.feed.integrity_revision.field=="quality_flags" && ArraySize(state.feed.m5[199].quality_flags)==0 &&
      ArraySize(state.feed.integrity_revision.original.quality_flags)==0 &&
      state.feed.integrity_revision.observed.quality_flags[0]=="new_missing_minutes",
      "quality_revision_blocks_retains_both_observations");
   CAZFixtureRates id_source; AZFixtureSource(id_source); CAZFeed id_feed;
   id_feed.Configure("AZ03-FIXTURE",map,GetPointer(id_source),error);
   AZFixtureReady(id_feed,id_source,m5,h1,health,error);
   string original_id=id_source.five[199].id; id_source.five[199].id="changed-row-id";
   bool id_blocked=!id_feed.Poll(m5,h1,health,error); id_feed.Checkpoint(state);
   AZAssert(id_blocked && state.feed.integrity_revision.field=="row_id" &&
      state.feed.m5[199].id==original_id && state.feed.integrity_revision.original.id==original_id &&
      state.feed.integrity_revision.observed.id=="changed-row-id","id_revision_explicit_diagnostics");
   CAZFixtureRates reconnect_source; AZFixtureSource(reconnect_source); CAZFeed reconnect;
   reconnect.Configure("AZ03-FIXTURE",map,GetPointer(reconnect_source),error);
   reconnect_source.fail_read=true;
   bool waits=true;
   for(int j=0;j<5;j++) waits=waits && reconnect.Poll(m5,h1,health,error) &&
      !health.ready && !health.durable_halt.present;
   AZAssert(waits,"repeated_copyrates_waiting");
   reconnect_source.fail_read=false;
   bool recovered=AZFixtureReady(reconnect,reconnect_source,m5,h1,health,error);
   AZAssert(recovered && !health.durable_halt.present,"empty_rates_recovered");
   bool durable=health.durable_halt.present;
   reconnect_source.observation.connected=false;
   AZAssert(reconnect.Poll(m5,h1,health,error) && !health.ready && !health.durable_halt.present,"disconnect_wait");
   reconnect_source.observation.connected=true; reconnect_source.observation.synchronized=false;
   AZAssert(reconnect.Poll(m5,h1,health,error) && !health.ready,"unsynchronized_wait");
   reconnect_source.observation.synchronized=true;
   reconnect_source.observation.server_epoch--;
   AZAssert(!reconnect.Poll(m5,h1,health,error) && error.code=="feed_clock_backward","backward_clock_rejected");
   CAZFixtureRates delay_source; AZFixtureSource(delay_source); CAZFeed delay;
   delay.Configure("AZ03-FIXTURE",map,GetPointer(delay_source),error);
   ArrayResize(delay_source.five,200); ArrayResize(delay_source.hour,100);
   AZAssert(delay.Poll(m5,h1,health,error) && !health.ready && ArraySize(m5)==0,"native_successor_delay");
   delay_source.observation.monotonic_ms+=4000;
   AZAssert(delay.Poll(m5,h1,health,error) && !health.ready && health.reason=="warmup", "no_successor_no_closed_bar");
   CAZFixtureRates gap_source; AZFixtureSource(gap_source); CAZFeed gap;
   gap.Configure("AZ03-FIXTURE",map,GetPointer(gap_source),error);
   gap_source.five[30].server_open+=60; gap_source.five[30].server_close+=60;
   AZAssert(!gap.Poll(m5,h1,health,error) && error.code=="feed_overlap" && ArraySize(m5)==0,"overlap_no_synthetic_bars");
   CAZFixtureRates weekend_source; AZFixtureSource(weekend_source); CAZFeed weekend;
   weekend.Configure("AZ03-FIXTURE",map,GetPointer(weekend_source),error);
   AZFixtureReady(weekend,weekend_source,m5,h1,health,error);
   weekend_source.observation.monotonic_ms+=172800000;
   AZAssert(weekend.Poll(m5,h1,health,error) && !health.ready && health.reason=="no_new_quote" &&
            ArraySize(m5)==0 && ArraySize(h1)==0,"weekend_no_invented_close");
   CAZFixtureRates boundary_source; AZFixtureSource(boundary_source); CAZFeed boundary;
   boundary.Configure("AZ03-FIXTURE",map,GetPointer(boundary_source),error);
   AZFixtureReady(boundary,boundary_source,m5,h1,health,error);
   // One hour progresses in M5 while the native H1 successor is delayed.
   ArrayResize(boundary_source.five,213);
   for(int b=201;b<=212;b++) AZFixtureBar(boundary_source.five[b],
      boundary_source.observation.server_epoch+(b-200)*300,300);
   boundary_source.observation.server_epoch+=3600;
   boundary_source.observation.monotonic_ms+=2000;
   boundary.Poll(m5,h1,health,error);
   boundary_source.observation.monotonic_ms+=2000;
   bool held=boundary.Poll(m5,h1,health,error) && !health.ready && ArraySize(m5)==0;
   AZAssert(held,"h1_successor_boundary_holds_m5_transaction");
   ArrayResize(boundary_source.hour,102);
   AZFixtureBar(boundary_source.hour[101],boundary_source.observation.server_epoch,3600);
   boundary.Poll(m5,h1,health,error); boundary_source.observation.monotonic_ms+=2000;
   bool boundary_ready=boundary.Poll(m5,h1,health,error) && health.ready;
   AZAssert(boundary_ready && ArraySize(m5)==12 && ArraySize(h1)==1 &&
      m5[11].server_close==h1[0].server_close,"h1_successor_recovered_coherent");
   boundary.Checkpoint(state);
   AZAssert(ArraySize(state.feed.m5)==200 && ArraySize(state.feed.h1)==100,"checkpoint_bounded_originals");
   CAZFixtureRates pending_source; AZFixtureSource(pending_source); CAZFeed pending;
   pending.Configure("AZ03-FIXTURE",map,GetPointer(pending_source),error);
   pending.Poll(m5,h1,health,error); pending_source.five[199].volume=8;
   pending_source.observation.monotonic_ms+=1000;
   pending.Poll(m5,h1,health,error); pending.Checkpoint(state);
   AZAssert(!health.ready && ArraySize(state.feed.volume_revisions)==1,"pending_volume_revision_journaled_before_stable");
   pending_source.observation.monotonic_ms+=1000;
   bool pending_ready=pending.Poll(m5,h1,health,error) && health.ready;
   pending.Checkpoint(state);
   AZAssert(pending_ready && state.feed.m5[199].volume==4 &&
      ArraySize(state.feed.volume_revisions)==1,"volume_change_does_not_reset_stability");
   CAZFixtureRates mutate_source; AZFixtureSource(mutate_source); CAZFeed mutate;
   mutate.Configure("AZ03-FIXTURE",map,GetPointer(mutate_source),error);
   mutate.Poll(m5,h1,health,error); mutate_source.five[199].close=100.6;
   mutate_source.observation.monotonic_ms+=2000;
   AZAssert(!mutate.Poll(m5,h1,health,error) && error.code=="feed_revision", "pending_price_revision_blocks");
   CAZFixtureRates catchup_source; AZFixtureSource(catchup_source); CAZFeed catchup;
   catchup.Configure("AZ03-FIXTURE",map,GetPointer(catchup_source),error);
   AZFixtureReady(catchup,catchup_source,m5,h1,health,error);
   for(int c=0;c<201;c++) { catchup_source.five[c].server_open+=90000; catchup_source.five[c].server_close+=90000; }
   catchup_source.observation.server_epoch+=90000; catchup_source.observation.monotonic_ms+=2000;
   AZAssert(catchup.Poll(m5,h1,health,error) && !health.ready &&
      health.reason=="catchup_window" && ArraySize(m5)==0 && !health.durable_halt.present,"catchup_never_jumps_to_latest");
   CAZFixtureRates outage_source; AZFixtureSource(outage_source); CAZFeed outage;
   outage.Configure("AZ03-FIXTURE",map,GetPointer(outage_source),error);
   AZFixtureReady(outage,outage_source,m5,h1,health,error);
   long outage_start=outage_source.observation.server_epoch;
   ArrayResize(outage_source.five,501); ArrayResize(outage_source.hour,126);
   for(int d=201;d<=500;d++) AZFixtureBar(outage_source.five[d],outage_start+(d-200)*300,300);
   for(int d=101;d<=125;d++) AZFixtureBar(outage_source.hour[d],outage_start+(d-100)*3600,3600);
   ArrayResize(outage_source.five[300].quality_flags,1); outage_source.five[300].quality_flags[0]="outage_flag";
   outage_source.observation.server_epoch+=90000;
   int catchup_m5=0,catchup_h1=0; bool catchup_coherent=true,flag_kept=false;
   for(int step=0;step<4;step++)
   {
      outage_source.observation.monotonic_ms+=2000;
      bool poll=outage.Poll(m5,h1,health,error);
      catchup_coherent=catchup_coherent && poll;
      if(ArraySize(m5)>0 && ArraySize(h1)>0)
         catchup_coherent=catchup_coherent && h1[ArraySize(h1)-1].server_close<=m5[ArraySize(m5)-1].server_close;
      for(int d=0;d<ArraySize(m5);d++) if(m5[d].id==outage_source.five[300].id)
         flag_kept=ArraySize(m5[d].quality_flags)==1 && m5[d].quality_flags[0]=="outage_flag";
      catchup_m5+=ArraySize(m5); catchup_h1+=ArraySize(h1);
   }
   AZAssert(catchup_coherent && catchup_m5==300 && catchup_h1==25 && flag_kept,
            "long_outage_bounded_chunks_no_drops");
   outage.Checkpoint(state);
   state.feed.m5[0].high=0;
   CAZFeed corrupt; corrupt.Configure("AZ03-FIXTURE",map,GetPointer(outage_source),error);
   AZAssert(!corrupt.Restore(state,error),"restore_corrupt_original_rejected");
   // A changed mapping can progress in server time but regress in UTC.
   AZClockMap regress_map=map; ArrayResize(regress_map.rows,2);
   long pivot=(long)D'2026.01.06 04:00:01';
   regress_map.rows[0].server_until=pivot; regress_map.rows[0].utc_until=pivot;
   regress_map.rows[1]=map.rows[0]; regress_map.rows[1].server_from=pivot;
   regress_map.rows[1].offset_seconds=7200;
   regress_map.rows[1].utc_from=pivot-7200; regress_map.rows[1].utc_until-=7200;
   CAZFixtureRates regress_source; AZFixtureSource(regress_source); CAZFeed regress;
   regress.Configure("AZ03-FIXTURE",regress_map,GetPointer(regress_source),error);
   AZFixtureReady(regress,regress_source,m5,h1,health,error);
   regress_source.observation.server_epoch+=2; regress_source.observation.monotonic_ms+=2000;
   AZAssert(!regress.Poll(m5,h1,health,error) && error.code=="feed_clock_backward","mapped_utc_progression_rejected");
   CAZNativeRates actual_source; AZRateObservation actual_observation; AZBar actual_m5[],actual_h1[];
   bool actual_read=actual_source.Observe(_Symbol,0,0,actual_m5,actual_h1,actual_observation,error);
   AZAssert(actual_read && actual_observation.synchronized && ArraySize(actual_m5)>0 &&
            ArraySize(actual_h1)>0,"actual_copyrates_synchronized");
   AZBar actual_forward_m5[],actual_forward_h1[];
   long actual_first=ArraySize(actual_m5)>1 ? actual_m5[1].server_open : 0;
   long actual_hour_first=ArraySize(actual_h1)>1 ? actual_h1[1].server_open : 0;
   bool forward=actual_source.Observe(_Symbol,actual_first,actual_hour_first,
      actual_forward_m5,actual_forward_h1,actual_observation,error);
   AZAssert(forward && ArraySize(actual_forward_m5)>0 && ArraySize(actual_forward_h1)>0 &&
      actual_forward_m5[0].server_open==actual_first && actual_forward_h1[0].server_open==actual_hour_first &&
      actual_forward_m5[ArraySize(actual_forward_m5)-1].server_open==actual_m5[ArraySize(actual_m5)-1].server_open,
      "actual_copyrates_forward_anchor_order");
   AZAssert(actual_read && actual_m5[0].envelope.time_basis=="broker" && !actual_m5[0].utc_open.present &&
      StringFind(actual_m5[0].id,"native:AZ03-FIXTURE:")==0,"actual_native_ids_unknown_clock_basis");
   CAZFeed actual; actual.Configure(_Symbol,map,GetPointer(actual_source),error);
   bool actual_poll=actual.Poll(m5,h1,health,error);
   AZAssert(actual_poll && !health.ready && health.reason=="warmup" && ArraySize(actual_h1)<100,
            "actual_copyrates_fixture_warmup_limit");
   bool equal=TimeGMT()==TimeCurrent(); unknown=map; unknown.verified=false;
   bool tester_accepted=AZMapTime((long)TimeCurrent(),unknown,utc,error);
   AZAssert(equal && !tester_accepted,"tester_gmt_is_not_mapping_evidence");
   return "\"h1_boundary\":{\"h1_observed_close\":"+IntegerToString(last_h1)+
      ",\"m5_close\":"+IntegerToString(last_m5)+"},\"unknown_dst_map\":{\"accepted\":"+
      (unknown_ok ? "true" : "false")+"},\"empty_rates_recovered\":{\"durable_halt\":"+
      (durable ? "\"unexpected\"" : "null")+"},\"closed_only\":{\"m5\":"+IntegerToString(m5_count)+
      ",\"h1\":"+IntegerToString(h1_count)+",\"future_h1\":"+(future_h1 ? "true" : "false")+
      "},\"revisions\":{\"original_volume\":"+DoubleToString(original,0)+",\"journal_count\":"+
      IntegerToString(journals)+",\"price_blocked\":"+(price_blocked ? "true" : "false")+
      ",\"spread_blocked\":"+(spread_blocked ? "true" : "false")+"},\"actual_copyrates\":{\"m5_count\":"+
      IntegerToString(ArraySize(actual_m5))+",\"h1_count\":"+IntegerToString(ArraySize(actual_h1))+
      ",\"ready\":"+(health.ready ? "true" : "false")+",\"reason\":"+AZJsonString(health.reason)+
      "},\"tester_clock\":{\"gmt_equals_server\":"+(equal ? "true" : "false")+
      ",\"unverified_accepted\":"+(tester_accepted ? "true" : "false")+"},\"clock_fixtures\":{"+
      "\"ny_spring_before\":"+IntegerToString(spring_before)+",\"ny_spring_after\":"+
      IntegerToString(spring_after)+",\"ny_autumn_before\":"+IntegerToString(autumn_before)+
      ",\"ny_autumn_after\":"+IntegerToString(autumn_after)+"},"+review_cases;
}
#endif

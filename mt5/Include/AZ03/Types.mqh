#ifndef AZ03_TYPES_MQH
#define AZ03_TYPES_MQH
struct AZError { string code; string message; };
bool AZFail(AZError &error,const string code,const string message)
{ error.code=code; error.message=message; return false; }
struct AZIdentityToken { string kind; string value; };
struct AZIdentityPart { AZIdentityToken tokens[]; };
struct AZBinding { string server; string login; string symbol; string magic; };
// Optional values have explicit presence bits; absent numeric fields are never zero evidence.
struct AZOptionalNumber
{ bool present; double value; AZOptionalNumber() { present=false; value=0; } };
struct AZOptionalText
{ bool present; string value; AZOptionalText() { present=false; value=""; } };
struct AZEnvelope
{
   string version,kind,time_basis;
   AZBinding binding;
   AZOptionalText utc;
   AZEnvelope() { version="az03-native-v1"; time_basis="broker"; }
};
struct AZEvidence
{
   string id,kind,known_at;
   AZOptionalNumber low,high,price,atr;
   AZOptionalText original_id;
   bool allowed;
   AZEvidence() { id=""; kind=""; known_at=""; allowed=false; }
};
struct AZBar
{
   AZEnvelope envelope;
   string id,timeframe;
   long server_open,server_close;
   AZOptionalText utc_open,utc_close;
   double open,high,low,close,volume;
   AZOptionalNumber spread;
   string quality_flags[];
   AZBar() { envelope.kind="bar"; server_open=0; server_close=0; open=0; high=0; low=0; close=0; volume=0; }
};
struct AZSymbolSpec
{
   AZEnvelope envelope;
   double tick_size,tick_value,point,contract_size,volume_min,volume_max,volume_step;
   int digits; string currency;
   AZSymbolSpec() { envelope.kind="symbol_spec"; tick_size=0; tick_value=0; point=0;
      contract_size=0; volume_min=0; volume_max=0; volume_step=0; digits=0; currency="USD"; }
};
struct AZClockRow
{
   long server_from,server_until,utc_from,utc_until;
   int offset_seconds; string provenance,version;
};
struct AZNYRow
{ long utc_from,utc_until; int offset_seconds; string provenance,version; };
struct AZClockMap
{
   AZEnvelope envelope; string id; long server_from,server_until; int offset_seconds;
   bool verified; AZOptionalText evidence_id;
   string map_version; AZClockRow rows[]; AZNYRow ny_rows[];
   AZClockMap() { envelope.kind="clock_map"; server_from=0; server_until=0; offset_seconds=0; verified=false; }
};
struct AZQuote
{
   AZEnvelope envelope; string id; long server_epoch; double bid,ask,spread;
   AZQuote() { envelope.kind="quote"; server_epoch=0; bid=0; ask=0; spread=0; }
};
struct AZLiquidityLevel
{
   string id,side; double price; long known_at,pivot_time,index,valid_until,range_first_open;
   int observed_bars,internal_gaps;
   AZLiquidityLevel() { id=""; side=""; price=0; known_at=0; pivot_time=0; index=0; valid_until=0;
      range_first_open=0; observed_bars=0; internal_gaps=0; }
};
struct AZSweep
{
   bool present; AZLiquidityLevel level; long known_at,index; double low,high;
   AZSweep() { present=false; known_at=0; index=0; low=0; high=0; }
};
struct AZSourceZone { string id,direction; double low,high; long known_at,index; AZSourceZone() { id=""; direction=""; low=0; high=0; known_at=0; index=0; } };
// H1 typed observations retain original structure, clocks and exact ATR lineage.
struct AZH1Zone
{
   // Empty exact ATR means unavailable (wire null); "0" is measured zero ATR.
   bool present,respected; string id,direction,middle_prior_atr_exact;
   double low,high,far_edge,near_edge; long formation_known_at,respect_known_at,middle_atr_sum;
   int middle_atr_scale,middle_atr_places;
   AZBar formation_bars[3],respect_bar;
   AZH1Zone() { present=false; respected=false; id=""; direction=""; middle_prior_atr_exact="";
      low=0; high=0; far_edge=0; near_edge=0;
      formation_known_at=0; respect_known_at=0; middle_atr_sum=0; middle_atr_scale=0; middle_atr_places=0; }
};
struct AZH1Closure
{
   bool present,recognized; long start,end,known_at;
   AZH1Closure() { present=false; recognized=false; start=0; end=0; known_at=0; }
};
struct AZClosureCount { string signature; long count; };
struct AZH1Context
{
   AZH1Zone active,pending; AZH1Closure closure;
   long observed_at,observed_hours; double ema20,ema50;
   string direction,dual_direction,slope_direction;
   AZH1Context() { observed_at=0; observed_hours=0; ema20=0; ema50=0;
      direction=""; dual_direction=""; slope_direction=""; }
};
struct AZIfvgEvidence
{
   AZSourceZone zone; AZSweep sweep; AZH1Context context;
   AZEvidence origin,ifvg_region,sweep_region;
};
// Source-stage OB and S04 evidence. Original clocks are never pivot refresh clocks.
struct AZSourceRegion
{
   string name,id; double low,high; long known_at,candle_time,first_open;
   AZSourceRegion() { name=""; id=""; low=0; high=0; known_at=0; candle_time=0; first_open=0; }
};
struct AZOBEvidence
{
   bool present; string id,direction,atr_exact; long index,formation,touch,confirmation;
   AZSourceRegion block,origin; double displacement_close,atr,body,entry_level,break_price;
   long break_known_at,range_first_open; AZSweep raw_sweep,sweep;
   AZOBEvidence() { present=false; id=""; direction=""; atr_exact=""; index=0; formation=0; touch=0; confirmation=0;
      displacement_close=0; atr=0; body=0; entry_level=0; break_price=0; break_known_at=0; range_first_open=0; }
};
struct AZS04Evidence
{
   string parent_id,original_regional_id; bool regional_present,annotated;
   AZSourceRegion components[],regional,campaign; double buffer_atr,tick_size;
   string structure_id,structure_kind,evidence_id,campaign_policy;
   long structure_known_at,broken_at,protected_at,campaign_known_at;
   double broken,protected_price;
   AZS04Evidence() { parent_id=""; original_regional_id=""; regional_present=false; annotated=false;
      buffer_atr=0; tick_size=0; structure_id=""; structure_kind=""; evidence_id=""; campaign_policy="";
      structure_known_at=0; broken_at=0; protected_at=0; campaign_known_at=0; broken=0; protected_price=0; }
};
struct AZProtectPivot
{
   string id,side; double price,center_low,center_high; long index,formed_at,known_at,center_open;
   AZProtectPivot() { id=""; side=""; price=0; center_low=0; center_high=0; index=0; formed_at=0; known_at=0; center_open=0; }
};
struct AZProtectionEvidence
{
   bool present; double low,high; long first_open,known_at; AZProtectPivot pivot;
   AZProtectionEvidence() { present=false; low=0; high=0; first_open=0; known_at=0; }
};
struct AZOpeningRange
{
   string id; long start,known_at,low_at,high_at; double low,high;
   AZOpeningRange() { id=""; start=0; known_at=0; low_at=0; high_at=0; low=0; high=0; }
};
struct AZSharedEvidence
{
   string family,parent_id,regional_mode; AZProtectionEvidence protection;
   AZSharedEvidence() { family=""; parent_id=""; regional_mode="union"; }
};
struct AZSetup
{
   // Empty priority/structure_id encode wire null until their original source stages assign them.
   AZEnvelope envelope; string id,source,family,parent_ids[],priority,direction;
   string original_times[],inversion_time,structure_id,region_ids[];
   AZOptionalText fvg_time;
   AZEvidence h1_evidence[],sweep_evidence[],region_evidence[],protection_evidence[];
   double atr,stop,target,entry; AZIfvgEvidence ifvg; AZOBEvidence ob; AZS04Evidence s04;
   AZOpeningRange opening; AZSharedEvidence shared;
   AZSetup() { envelope.kind="setup"; id=""; source=""; family=""; priority=""; direction=""; inversion_time=""; structure_id=""; atr=0; stop=0; target=0; entry=0; }
};
struct AZH1Evidence
{
   AZH1Zone active,pending,formation,previous_active,newest;
   AZH1Closure closure; AZBar touch;
};
struct AZH1Checkpoint
{
   bool configured; string symbol; double tick_size;
   int decimal_places,segment_hours,atr_observed_hours,range_places[],prior_atr_places;
   long ranges[],prior_atr_sum;
   bool prior_atr_ready; AZBar previous[];
   AZClosureCount closures[]; AZH1Context context;
   AZH1Checkpoint() { configured=false; symbol=""; tick_size=0; decimal_places=0;
      segment_hours=0; atr_observed_hours=0; prior_atr_sum=0; prior_atr_places=0; prior_atr_ready=false; }
};
struct AZDecision
{
   AZEnvelope envelope; string id,setup_id,stage,reason; bool allowed; AZEvidence evidence[]; AZH1Evidence h1;
   AZOBEvidence ob; AZSweep raw_sweep;
   string stream,parent_id,source_family,selected_id; bool gate_enabled,fresh,aligned;
   AZH1Context trend; AZOpeningRange opening; AZProtectionEvidence protection;
   AZProtectPivot pivot,consumed[];
   string direction,reasons[]; long known_at,start,end; int observed_bars,internal_gaps;
   AZDecision() { envelope.kind="decision"; id=""; setup_id=""; stage=""; reason=""; direction=""; known_at=0; start=0; end=0;
      observed_bars=0; internal_gaps=0; allowed=false; stream=""; parent_id=""; source_family=""; selected_id=""; gate_enabled=false; fresh=false; aligned=false; }
};
// Execution evidence is separate from the frozen pure-strategy checkpoints.
struct AZExecutionEconomics
{
   string symbol,id,source_id; long valid_from,valid_until;
   AZSymbolSpec spec; double volume_limit;
   double commission_per_lot,future_swap_per_lot,deviation_per_lot;
   AZExecutionEconomics() { valid_from=0; valid_until=0; volume_limit=0;
      commission_per_lot=0; future_swap_per_lot=0; deviation_per_lot=0; }
};
struct AZBrokerPosition
{
   string ticket,identifier,symbol,magic,direction,economics_id;
   long opened_server; double lots,entry,stop,target,accrued_swap;
   AZQuote quote; double remaining_price_loss,future_cost_reserve,margin;
   AZSymbolSpec spec; bool quote_ready,spec_ready,valuation_ready;
   AZError quote_error,spec_error,valuation_error;
   AZBrokerPosition() { opened_server=0; lots=0; entry=0; stop=0; target=0; accrued_swap=0;
      remaining_price_loss=0; future_cost_reserve=0; margin=0;
      quote_ready=false; spec_ready=false; valuation_ready=false; }
};
struct AZBrokerOrder { string ticket,symbol; double lots; AZBrokerOrder() { lots=0; } };
struct AZAccountSnapshot
{
   AZEnvelope envelope; string login,currency; bool hedge;
   double balance,equity,margin,free_margin;
   string id,content_digest,day; long server_epoch,observed_msc;
   bool complete,connected,trade_allowed,expert_allowed; AZQuote quote; AZExecutionEconomics economics[];
   bool entry_ready,quote_ready; AZError entry_error,quote_error;
   AZBrokerPosition positions[]; AZBrokerOrder orders[];
   AZAccountSnapshot() { envelope.kind="account_snapshot"; currency="USD"; hedge=false;
      balance=0; equity=0; margin=0; free_margin=0; server_epoch=0; observed_msc=0; complete=false;
      connected=false; trade_allowed=false; expert_allowed=false; entry_ready=false; quote_ready=false; }
};
struct AZCosts
{
   AZEnvelope envelope; double spread; AZOptionalNumber commission,slippage,financing; bool proxy;
   string economics_id; long valid_from,valid_until;
   AZCosts() { envelope.kind="costs"; spread=0; proxy=false; valid_from=0; valid_until=0; }
};
struct AZPlan
{
   AZEnvelope envelope; string id,setup_id,quote_id,direction;
   double entry,stop,target,lots,planned_price_loss; AZCosts costs;
   AZSetup setup; string snapshot_id,economics_id,proof_digest; long server_epoch;
   double cost_reserve,required_margin;
   AZPlan() { envelope.kind="plan"; entry=0; stop=0; target=0; lots=0; planned_price_loss=0;
      cost_reserve=0; required_margin=0; server_epoch=0; }
};
struct AZCashDeal
{ string id,kind,position_id,direction,order_id,symbol,magic,reason; long server_epoch,server_msc; double cash,lots,price;
   AZCashDeal() { server_epoch=0; server_msc=0; cash=0; lots=0; price=0; } };
struct AZHistoryOrder
{
   string ticket,position_id,symbol,magic,direction,comment,status;
   long created_server; double initial_lots,remaining_lots,stop,target;
   AZHistoryOrder() { created_server=0; initial_lots=0; remaining_lots=0; stop=0; target=0; }
};
struct AZBrokerHistory
{
   AZEnvelope envelope; string id,coverage_id,ledger_digest; long from_server,until_server;
   // Coverage is an explicit synchronized ledger range, anchored before its first deal.
   bool synchronized,complete,flat_at_start; double opening_balance;
   AZCashDeal deals[]; AZHistoryOrder orders[];
   AZBrokerHistory() { envelope.kind="broker_history"; from_server=0; until_server=0; synchronized=false; complete=false;
      flat_at_start=false; opening_balance=0; }
};
struct AZDailyEvidence
{
   AZEnvelope envelope; string id,day,source_id;
   double starting_equity,daily_fraction,operational_buffer,total_floor; bool verified;
   string method,history_id,ledger_digest; long boundary_server,valid_until_server;
   double starting_balance,current_ledger_balance; bool official;
   AZDailyEvidence() { envelope.kind="daily_evidence"; starting_equity=0; daily_fraction=0;
      operational_buffer=0; total_floor=0; verified=false; boundary_server=0; valid_until_server=0;
      starting_balance=0; current_ledger_balance=0; official=false; }
};
struct AZDailyLimit
{
   AZEnvelope envelope; string id,day,snapshot_id,history_id,ledger_digest,method,source_id; bool official;
   long boundary_server,valid_until_server;
   double starting_balance,starting_equity,daily_fraction,total_floor,operational_buffer,loss_floor;
   AZDailyLimit() { envelope.kind="daily_limit"; official=false; boundary_server=0; valid_until_server=0; starting_balance=0; starting_equity=0;
      daily_fraction=0; total_floor=0; operational_buffer=0; loss_floor=0; }
};
struct AZInputEvidence
{
   AZBinding binding; string id,last_bar_id,map_id,map_version;
   long completed_server,observed_msc; bool stable,synchronized;
   AZInputEvidence() { completed_server=0; observed_msc=0; stable=false; synchronized=false; }
};
struct AZCalendarEvent { string id,currency; long from_utc,until_utc; AZCalendarEvent() { from_utc=0; until_utc=0; } };
struct AZCalendarEvidence
{
   AZBinding binding; string id,source_id; long from_utc,until_utc; AZCalendarEvent events[];
   AZCalendarEvidence() { from_utc=0; until_utc=0; }
};
struct AZOwnershipEvidence
{
   AZBinding binding; string id; long generation; bool held;
   AZOwnershipEvidence() { generation=0; held=false; }
};
struct AZReconciliationEvidence
{
   AZBinding binding; string id,snapshot_digest; long owner_generation,state_sequence;
   string position_tickets[],pending_intents[];
   AZReconciliationEvidence() { owner_generation=0; state_sequence=0; }
};
struct AZReadiness
{
   AZEnvelope envelope; string id,snapshot_id,snapshot_digest,state_digest;
   AZClockMap clock; AZInputEvidence inputs; AZCalendarEvidence calendar;
   AZOwnershipEvidence ownership; AZReconciliationEvidence reconciliation; AZDailyLimit daily;
   bool observe; long evaluated_msc,live_clock_expires_server; string live_clock_id;
   // Operating view, in memory only (AZReadiness is never journal-encoded).
   // clock stays the configured historical map; consumers that must map
   // operating bars use AZReadinessClock() below, never this field by
   // accident, and configuration comparisons never use the view.
   AZClockMap operating_clock;
   bool operating_present;
   AZReadiness() { envelope.kind="readiness"; observe=true; evaluated_msc=0; live_clock_expires_server=0; operating_present=false; }
};
// Explicit configured reserve proof, frozen at original fill/adoption. No default.
struct AZBEPolicy
{
   AZBinding binding; string id,source_id,version; AZOptionalNumber reserve_per_lot;
};
struct AZManualConsent
{
   AZEnvelope envelope; string id,ticket,identifier,symbol,magic,direction;
   double lots,entry,current_stop,target,initial_stop,original_atr,original_tick_size;
   long confirmed_server,expires_server; bool confirmed; AZBEPolicy be_policy;
   AZManualConsent() { envelope.kind="manual_consent"; lots=0; entry=0; current_stop=0; target=0;
      initial_stop=0; original_atr=0; original_tick_size=0; confirmed_server=0; expires_server=0; confirmed=false; }
};
struct AZManualRecord
{
   AZManualConsent consent; string status,reason,amendment_id,amendment_phase;
   long adopted_server,managed_close,amendment_close; bool earned;
   double expected_stop,pending_sl;
   AZManualRecord() { adopted_server=0; managed_close=0; amendment_close=0; earned=false; expected_stop=0; pending_sl=0; }
};
struct AZPositionState
{
   AZEnvelope envelope; string ticket,setup_id,plan_id,direction,identifier,order_id;
   AZSetup setup;
   double entry,initial_stop,current_stop,target,lots,original_atr,filled_lots,closed_lots,price_loss;
   bool prior_above_one,be_armed; AZOptionalText last_bar_id;
   long management_start,managed_close,be_signal_close; double original_tick_size; AZBEPolicy be_policy;
   AZPositionState() { envelope.kind="position_state"; entry=0; initial_stop=0; current_stop=0;
      target=0; lots=0; original_atr=0; filled_lots=0; closed_lots=0; price_loss=0; management_start=0; managed_close=0; be_signal_close=0; original_tick_size=0; prior_above_one=false; be_armed=false; }
};
struct AZIntent
{
   AZEnvelope envelope; string id,setup_id,action,status,plan_id; AZOptionalText ticket;
   AZPlan plan; AZBEPolicy be_policy; string order_id,position_id; long created_server;
   double requested_sl,requested_tp,observed_sl,observed_tp; string snapshot_digest;
   bool result_seen,send_returned; long result_retcode; string result_comment,result_deal_id,result_request_id;
   AZIntent() { envelope.kind="intent"; created_server=0; requested_sl=0; requested_tp=0; observed_sl=0; observed_tp=0;
      result_seen=false; send_returned=false; result_retcode=0; }
};
struct AZAttempt { string id,setup_id,utc,status; };
struct AZConsumedRegion
{
   string region_id,structure_id,utc,setup_id,evidence_id;
   double low,high; long entered;
   AZConsumedRegion() { low=0; high=0; entered=0; }
};
struct AZJournalMetadata
{
   int schema; long sequence,owner_generation;
   // Task 14: whole-state journal schema is 2. A v1 payload is rejected by
   // CAZJournal (see Journal.mqh); it is never silently reset or upgraded.
   AZJournalMetadata() { schema=2; sequence=0; owner_generation=0; }
};
// Task 14 migration checkpoint. This is the LAST field of AZState and the
// exact suffix of every journal payload at or after the Panel commit, so a
// journal reader can prove commit identity without trusting any receipt JSON.
struct AZMigrationCheckpoint
{
   string version;
   string source_home,artifact_hash,reference_sha256,source_archive_sha256,projection_sha256,phase;
   long imported_sequence,import_generation,commit_sequence,commit_generation;
   bool has_last_close;
   string original_last_close_json,last_close_utc_text;
   long last_close_utc,last_close_server;
   string clock_map_id,clock_map_hash;
   AZMigrationCheckpoint() { version="az03-migration-checkpoint-v1"; phase="";
      imported_sequence=0; import_generation=0; commit_sequence=0; commit_generation=0;
      has_last_close=false; original_last_close_json=""; last_close_utc_text="";
      last_close_utc=0; last_close_server=0; clock_map_id=""; clock_map_hash=""; }
};
struct AZVolumeRevision
{ long sequence; string bar_id; double original_volume,observed_volume; long server_epoch; };
struct AZVolumeFingerprint { string bar_id; double observed_volume; };
struct AZFeedIntegrityRevision
{
   bool present; string field; AZBar original,observed;
   AZFeedIntegrityRevision() { present=false; }
};
struct AZFeedCheckpoint
{
   string map_id,map_version,symbol; long last_server_epoch;
   AZOptionalText blocked_reason; AZBar m5[],h1[]; AZVolumeRevision volume_revisions[];
   AZVolumeFingerprint volume_fingerprints[];
   AZFeedIntegrityRevision integrity_revision;
   long next_revision_sequence,last_acknowledged_revision;
   AZFeedCheckpoint() { last_server_epoch=0; next_revision_sequence=1; last_acknowledged_revision=0; }
};
struct AZLiquidityCheckpoint
{
   bool configured,day_present,day_published,ambiguous;
   string symbol,map_id,map_version; double tick_size,day_low,day_high;
   long index,segment,first_open,day_start,day_end,day_last_close;
   int day_observed,day_gaps; AZBar previous[];
   AZLiquidityLevel levels[],published[]; AZSweep ifvg_long,ifvg_short,ob_long,ob_short;
   AZLiquidityCheckpoint() { symbol=""; map_id=""; map_version=""; configured=false; day_present=false; day_published=false; ambiguous=false;
      tick_size=0; day_low=0; day_high=0; index=-1; segment=0; first_open=0; day_start=0;
      day_end=0; day_last_close=0; day_observed=0; day_gaps=0; }
};
struct AZIfvgCheckpoint
{
   bool configured; string symbol; double tick_size,ranges[]; long index,segment,context_floor;
   AZBar previous[]; AZSourceZone zones[]; AZH1Context context;
   AZIfvgCheckpoint() { symbol=""; configured=false; tick_size=0; index=-1; segment=0; context_floor=0; }
};
struct AZOBUsed { long candle_time; string direction; };
struct AZOBCheckpoint
{
   bool configured; string symbol; double tick_size; long index,segment;
   AZBar previous[]; long ranges[]; int range_places[],decimal_places;
   AZOBEvidence zones[]; AZSweep sweeps[]; AZOBUsed used[]; AZH1Context context;
   AZOBCheckpoint() { configured=false; symbol=""; tick_size=0; index=-1; segment=0; decimal_places=0; }
};
struct AZOpeningWindow
{
   int phase,count; AZOpeningRange range;
   AZOpeningWindow() { phase=0; count=0; }
};
struct AZOpeningCheckpoint
{
   long day,last_close; double ranges[]; AZOpeningWindow windows[3];
   AZOpeningCheckpoint() { day=0; last_close=0; }
};
struct AZStrategyCheckpoint
{
   bool configured; AZSymbolSpec spec; AZClockMap map; long index,segment;
   AZBar history[]; AZOpeningCheckpoint opening; AZProtectPivot pivots[]; AZSetup selected[];
   AZStrategyCheckpoint() { configured=false; index=-1; segment=0; }
};
// Native observation events are durable in the same commit as their transition.
struct AZEvent
{
   string version,kind,id,utc,time_basis,name,ticket;
   string ticket_basis,order_id,position_id,deal_id,reason; long server_msc;
   AZBinding binding; double money;
   string setup_id,source_id,attempt_id,proof_basis,detail_json;
   AZEvent() { version="az03-native-v1"; kind="event"; time_basis="utc"; money=0; server_msc=0;
      ticket_basis=""; order_id=""; position_id=""; deal_id=""; reason="";
      setup_id=""; source_id=""; attempt_id=""; proof_basis=""; detail_json=""; }
};
// Local notification receipt; remote delivery requires a proven Telegram message ID.
struct AZDelivery
{
   string status,telegram_message_id;
   int attempts;
   long next_retry_server;
   AZDelivery() { status="attempted"; attempts=0; telegram_message_id=""; next_retry_server=0; }
};
struct AZEventRecord { long sequence,journal_sequence; AZEvent event; AZEventRecord() { sequence=0; journal_sequence=0; } };
struct AZLocalConfiguration
{
   AZBinding binding; string id,version,source_id,build_hash,reference_hash;
   AZClockMap clock; AZExecutionEconomics economics[]; AZBrokerHistory anchor; AZBEPolicy be_policy;
   bool confirmed;
   AZLocalConfiguration() { confirmed=false; }
};
struct AZControlState
{
   string requested_mode; bool pause_entries; AZLocalConfiguration configuration; AZDailyEvidence baseline;
   AZControlState() { requested_mode="Observe"; pause_entries=false; }
};
struct AZComponentState
{
   string name,capability,status,reason,recovery; long first_server,last_server,last_good_server;
   AZComponentState() { first_server=0; last_server=0; last_good_server=0; }
};
// This is evidence from a later release producer, never granted by a button.
struct AZActivationCapability
{
   AZBinding binding; string id,config_id,config_version,build_hash,reference_hash,evidence_id;
   long owner_generation,expires_server; bool verified;
   AZActivationCapability() { owner_generation=0; expires_server=0; verified=false; }
};
struct AZControllerCheckpoint
{
   AZBar pending_m5[],pending_h1[]; long startup_server,last_strategy_close;
   long service_sequence; string service_digest,service_config_id,service_config_version;
   AZControllerCheckpoint() { startup_server=0; last_strategy_close=0; service_sequence=0; }
};
struct AZState
{
   AZEnvelope envelope; string id;
   AZJournalMetadata journal;
   AZPositionState positions[]; AZManualRecord manual[]; AZConsumedRegion consumed_regions[];
   AZAttempt attempts[]; AZIntent intents[]; AZOptionalText last_event_id;
   AZFeedCheckpoint feed;
   AZH1Checkpoint h1;
   AZLiquidityCheckpoint liquidity; AZIfvgCheckpoint ifvg; AZOBCheckpoint order_block;
   AZStrategyCheckpoint strategy;
   AZControlState controls; AZComponentState components[];
   long event_sequence,published_sequence; AZEventRecord pending_events[];
   AZControllerCheckpoint controller;
   // Migration checkpoint is deliberately LAST: journal payloads end with its
   // exact bytes, which the Python finalizer checks as a suffix.
   AZMigrationCheckpoint migration;
   AZState() { envelope.kind="state"; event_sequence=0; published_sequence=0; }
};
struct AZHealth
{
   AZEnvelope envelope; string id,reason; bool ready; AZOptionalText last_bar_id;
   AZOptionalText durable_halt;
   AZComponentState components[]; string effective_mode; long server_epoch;
   double callback_ms,startup_ms; long input_wait_seconds; bool release_ready;
   AZHealth() { envelope.kind="health"; ready=false; effective_mode="Observe"; server_epoch=0; callback_ms=0; startup_ms=0; input_wait_seconds=0; release_ready=false; }
};
// AZ03 operating clock (approved design 2026-10-30, option 2). Field order
// below is the design's API order verbatim; the Python mirror in
// src/az03_native/service_contracts.py encodes in the same order. These
// structs are not members of AZState, so the generated AZState codec and
// its byte inventory are unchanged; the operating checkpoint travels as
// an explicit versioned trailer after the migration field (see
// OperatingClock.mqh), never as a silent AZState extension.
struct AZClockLeasePolicy
{
   AZBinding binding;
   string id,config_id,config_version,build_hash,reference_hash,historical_digest;
   long generation;
   int offset_seconds,max_lease_seconds,renew_seconds,max_observation_gap_msc;
   bool confirmed;
};
struct AZClockLease
{
   AZBinding binding;
   string id,policy_id,historical_digest,source_id,source_version,previous_digest;
   string service_instance,consumer_instance,challenge_nonce;
   long policy_generation,sequence,observed_server,observed_utc,expires_server,expires_utc,pair_uptime_msc;
   int offset_seconds;
   string cloudflare_sample_digest,google_sample_digest,quote_sample_digest;
};
struct AZClockCoverage
{
   AZBinding binding;
   string historical_digest,previous_digest,digest;
   long policy_generation,sequence;
   AZClockRow rows[];
   long row_proof_records[];
   string proof_chain_digests[];
};
struct AZClockProofHead
{
   AZBinding binding;
   long first_sequence,last_sequence;
   string last_digest,last_batch_name,last_batch_sha256;
   long retained_record_count,retained_byte_count;
   string manifest_digest;
};
struct AZServiceSnapshot
{
   AZBinding binding; string id,clock_status,calendar_status; long sequence,produced_server,expires_server;
   AZClockMap clock; AZCalendarEvidence calendar;
   string clock_proof_id,clock_source_id,clock_source_version,config_id,config_version;
   long clock_observed_server,clock_expires_server;
   // Operating (service-v2) append, in design order, after all v1 fields.
   // Absent/empty on a v1 snapshot; v1 remains historical-only and can
   // never grant operating capability.
   string service_instance,consumer_instance,challenge_nonce;
   long produced_uptime_msc,pair_uptime_msc;
   AZClockLease lease;
   AZClockCoverage coverage;
   AZClockProofHead proof_head;
   AZServiceSnapshot() { sequence=0; produced_server=0; expires_server=0; clock_observed_server=0; clock_expires_server=0; clock_status="absent"; calendar_status="absent"; produced_uptime_msc=0; pair_uptime_msc=0; }
};
struct AZClockLineage
{
   string id,historical_digest;
   AZClockMap historical;
   AZClockLeasePolicy policy;
   AZClockCoverage coverage;
   AZClockProofHead proof_head;
   string transition_digest;
};
struct AZOperatingClockCheckpoint
{
   AZClockLeasePolicy policy;
   AZClockLease lease;
   AZClockCoverage coverage;
   AZClockProofHead proof_head;
   AZClockLineage lineages[];
   string lineage_root;
   long last_server,last_utc,accepted_service_sequence;
   AZOperatingClockCheckpoint()
   {
      // Automatic local structs must not manufacture prior authority from
      // reused stack scalars. Decoding/assignment overwrites these defaults.
      ZeroMemory(policy); ZeroMemory(lease); ZeroMemory(coverage); ZeroMemory(proof_head);
      ArrayResize(lineages,0); lineage_root="";
      last_server=0; last_utc=0; accepted_service_sequence=0;
   }
};
struct AZClockProcessMarker
{
   AZBinding binding;
   string service_instance;
   long started_uptime_msc;
};
struct AZClockChallenge
{
   AZBinding binding;
   long owner_generation;
   string consumer_instance,nonce;
   long issued_uptime_msc;
};
struct AZClockRecoveryProposal
{
   AZClockMap historical;
   AZClockLeasePolicy policy;
   AZClockLease candidate_lease;
   AZClockProofHead proof_head;
};
// Proof payload structs, in the design's exact typed field order. A proof
// record's payload is stored as lowercase hex text because BinaryIO has
// no unchecked byte primitive; the wrapper discipline already stores
// payload bytes as hex, and the digest covers that hex text.
struct AZClockQuoteProof
{
   string symbol;
   long server_msc,observed_uptime_msc,active_lease_record;
   double bid,ask;
};
struct AZClockHttpProof
{
   string source;
   int status;
   string response_headers,response_body_sha256;
   long request_start_uptime_msc,request_end_uptime_msc;
   AZClockQuoteProof before,after;
};
struct AZClockLeaseProof
{
   AZClockLease lease;
   long cloudflare_http_record,google_http_record;
};
struct AZClockStepProof
{
   long from_quote_record,to_quote_record,lease_record;
   AZClockRow row;
};
struct AZClockCoalesceProof
{
   string prior_coverage_digest;
   long step_records[];
   AZClockRow row;
};
struct AZClockTransitionProof
{
   AZBinding binding;
   string old_lineage_root,new_lineage_root,old_historical_digest,new_historical_digest;
   long old_policy_generation,new_policy_generation,old_proof_sequence;
   string old_proof_digest,new_policy_digest,candidate_lease_digest,preserved_state_digest,consumed_mapping_digest;
};
struct AZClockProofRecord
{
   AZBinding binding;
   long sequence;
   string lineage_id,kind,previous_digest,digest;
   uchar payload[];
};
#endif

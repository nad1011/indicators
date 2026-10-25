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
   AZEvidence() { allowed=false; }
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
struct AZSetup
{
   AZEnvelope envelope; string id,source,family,parent_ids[],priority,direction;
   string original_times[],inversion_time,structure_id,region_ids[];
   AZOptionalText fvg_time;
   AZEvidence h1_evidence[],sweep_evidence[],region_evidence[],protection_evidence[];
   double atr,stop,target;
   AZSetup() { envelope.kind="setup"; atr=0; stop=0; target=0; }
};
struct AZDecision
{
   AZEnvelope envelope; string id,setup_id,stage,reason; bool allowed; AZEvidence evidence[];
   AZDecision() { envelope.kind="decision"; allowed=false; }
};
struct AZAccountSnapshot
{
   AZEnvelope envelope; string login,currency; bool hedge;
   double balance,equity,margin,free_margin;
   AZAccountSnapshot() { envelope.kind="account_snapshot"; currency="USD"; hedge=false;
      balance=0; equity=0; margin=0; free_margin=0; }
};
struct AZCosts
{
   AZEnvelope envelope; double spread; AZOptionalNumber commission,slippage,financing; bool proxy;
   AZCosts() { envelope.kind="costs"; spread=0; proxy=false; }
};
struct AZPlan
{
   AZEnvelope envelope; string id,setup_id,quote_id,direction;
   double entry,stop,target,lots,planned_price_loss; AZCosts costs;
   AZPlan() { envelope.kind="plan"; entry=0; stop=0; target=0; lots=0; planned_price_loss=0; }
};
struct AZDailyEvidence
{
   AZEnvelope envelope; string id,day,source_id;
   double starting_equity,daily_fraction,operational_buffer,total_floor; bool verified;
   AZDailyEvidence() { envelope.kind="daily_evidence"; starting_equity=0; daily_fraction=0;
      operational_buffer=0; total_floor=0; verified=false; }
};
struct AZPositionState
{
   AZEnvelope envelope; string ticket,setup_id,plan_id,direction;
   double entry,initial_stop,current_stop,target,lots,original_atr;
   bool prior_above_one,be_armed; AZOptionalText last_bar_id;
   AZPositionState() { envelope.kind="position_state"; entry=0; initial_stop=0; current_stop=0;
      target=0; lots=0; original_atr=0; prior_above_one=false; be_armed=false; }
};
struct AZIntent
{
   AZEnvelope envelope; string id,setup_id,action,status,plan_id; AZOptionalText ticket;
   AZIntent() { envelope.kind="intent"; }
};
struct AZAttempt { string id,setup_id,utc,status; };
struct AZConsumedRegion { string region_id,structure_id,utc; };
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
struct AZState
{
   AZEnvelope envelope; string id;
   AZPositionState positions[]; AZConsumedRegion consumed_regions[];
   AZAttempt attempts[]; AZIntent intents[]; AZOptionalText last_event_id;
   AZFeedCheckpoint feed;
   AZState() { envelope.kind="state"; }
};
struct AZHealth
{
   AZEnvelope envelope; string id,reason; bool ready; AZOptionalText last_bar_id;
   AZOptionalText durable_halt;
   AZHealth() { envelope.kind="health"; ready=false; }
};
struct AZEvent
{
   string version,kind,id,utc,time_basis,name,ticket;
   AZBinding binding;
   double money;
   AZEvent() { version="az03-native-v1"; kind="event"; time_basis="utc"; money=0; }
};
#endif

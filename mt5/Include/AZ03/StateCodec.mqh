// Generated full AZState codec. Regenerate with state_codec_source.
// Binary decoding alone never grants ownership or trading authority.
#ifndef AZ03_STATE_CODEC_MQH
#define AZ03_STATE_CODEC_MQH
#include "Types.mqh"
#include "BinaryIO.mqh"
bool AZStateCodeAZBinding(CAZBinaryIO &io,AZBinding &v)
{
   if(!io.Text(v.server)) return false;
   if(!io.Text(v.login)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Text(v.magic)) return false;
   return io.Good();
}
bool AZStateCodeAZOptionalText(CAZBinaryIO &io,AZOptionalText &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Text(v.value)) return false;
   return io.Good();
}
bool AZStateCodeAZEnvelope(CAZBinaryIO &io,AZEnvelope &v)
{
   if(!io.Text(v.version)) return false;
   if(!io.Text(v.kind)) return false;
   if(!io.Text(v.time_basis)) return false;
   if(!AZStateCodeAZBinding(io,v.binding)) return false;
   if(!AZStateCodeAZOptionalText(io,v.utc)) return false;
   return io.Good();
}
bool AZStateCodeAZJournalMetadata(CAZBinaryIO &io,AZJournalMetadata &v)
{
   if(!io.Int(v.schema)) return false;
   if(!io.Long(v.sequence)) return false;
   if(!io.Long(v.owner_generation)) return false;
   return io.Good();
}
bool AZStateCodeAZOptionalNumber(CAZBinaryIO &io,AZOptionalNumber &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Double(v.value)) return false;
   return io.Good();
}
bool AZStateCodeAZEvidence(CAZBinaryIO &io,AZEvidence &v)
{
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.kind)) return false;
   if(!io.Text(v.known_at)) return false;
   if(!AZStateCodeAZOptionalNumber(io,v.low)) return false;
   if(!AZStateCodeAZOptionalNumber(io,v.high)) return false;
   if(!AZStateCodeAZOptionalNumber(io,v.price)) return false;
   if(!AZStateCodeAZOptionalNumber(io,v.atr)) return false;
   if(!AZStateCodeAZOptionalText(io,v.original_id)) return false;
   if(!io.Bool(v.allowed)) return false;
   return io.Good();
}
bool AZStateCodeAZSourceZone(CAZBinaryIO &io,AZSourceZone &v)
{
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!io.Long(v.index)) return false;
   return io.Good();
}
bool AZStateCodeAZLiquidityLevel(CAZBinaryIO &io,AZLiquidityLevel &v)
{
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.side)) return false;
   if(!io.Double(v.price)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!io.Long(v.pivot_time)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.valid_until)) return false;
   if(!io.Long(v.range_first_open)) return false;
   if(!io.Int(v.observed_bars)) return false;
   if(!io.Int(v.internal_gaps)) return false;
   return io.Good();
}
bool AZStateCodeAZSweep(CAZBinaryIO &io,AZSweep &v)
{
   if(!io.Bool(v.present)) return false;
   if(!AZStateCodeAZLiquidityLevel(io,v.level)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   return io.Good();
}
bool AZStateCodeAZBar(CAZBinaryIO &io,AZBar &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.timeframe)) return false;
   if(!io.Long(v.server_open)) return false;
   if(!io.Long(v.server_close)) return false;
   if(!AZStateCodeAZOptionalText(io,v.utc_open)) return false;
   if(!AZStateCodeAZOptionalText(io,v.utc_close)) return false;
   if(!io.Double(v.open)) return false;
   if(!io.Double(v.high)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.close)) return false;
   if(!io.Double(v.volume)) return false;
   if(!AZStateCodeAZOptionalNumber(io,v.spread)) return false;
   int n_quality_flags=ArraySize(v.quality_flags);
   if(!io.Length(n_quality_flags,4)) return false;
   if(io.Reading() && ArrayResize(v.quality_flags,n_quality_flags)!=n_quality_flags) return false;
   for(int i=0;i<n_quality_flags;i++) if(!io.Text(v.quality_flags[i])) return false;
   return io.Good();
}
bool AZStateCodeAZH1Zone(CAZBinaryIO &io,AZH1Zone &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Bool(v.respected)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Text(v.middle_prior_atr_exact)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   if(!io.Double(v.far_edge)) return false;
   if(!io.Double(v.near_edge)) return false;
   if(!io.Long(v.formation_known_at)) return false;
   if(!io.Long(v.respect_known_at)) return false;
   if(!io.Long(v.middle_atr_sum)) return false;
   if(!io.Int(v.middle_atr_scale)) return false;
   if(!io.Int(v.middle_atr_places)) return false;
   for(int i=0;i<3;i++) if(!AZStateCodeAZBar(io,v.formation_bars[i])) return false;
   if(!AZStateCodeAZBar(io,v.respect_bar)) return false;
   return io.Good();
}
bool AZStateCodeAZH1Closure(CAZBinaryIO &io,AZH1Closure &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Bool(v.recognized)) return false;
   if(!io.Long(v.start)) return false;
   if(!io.Long(v.end)) return false;
   if(!io.Long(v.known_at)) return false;
   return io.Good();
}
bool AZStateCodeAZH1Context(CAZBinaryIO &io,AZH1Context &v)
{
   if(!AZStateCodeAZH1Zone(io,v.active)) return false;
   if(!AZStateCodeAZH1Zone(io,v.pending)) return false;
   if(!AZStateCodeAZH1Closure(io,v.closure)) return false;
   if(!io.Long(v.observed_at)) return false;
   if(!io.Long(v.observed_hours)) return false;
   if(!io.Double(v.ema20)) return false;
   if(!io.Double(v.ema50)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Text(v.dual_direction)) return false;
   if(!io.Text(v.slope_direction)) return false;
   return io.Good();
}
bool AZStateCodeAZIfvgEvidence(CAZBinaryIO &io,AZIfvgEvidence &v)
{
   if(!AZStateCodeAZSourceZone(io,v.zone)) return false;
   if(!AZStateCodeAZSweep(io,v.sweep)) return false;
   if(!AZStateCodeAZH1Context(io,v.context)) return false;
   if(!AZStateCodeAZEvidence(io,v.origin)) return false;
   if(!AZStateCodeAZEvidence(io,v.ifvg_region)) return false;
   if(!AZStateCodeAZEvidence(io,v.sweep_region)) return false;
   return io.Good();
}
bool AZStateCodeAZSourceRegion(CAZBinaryIO &io,AZSourceRegion &v)
{
   if(!io.Text(v.name)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!io.Long(v.candle_time)) return false;
   if(!io.Long(v.first_open)) return false;
   return io.Good();
}
bool AZStateCodeAZOBEvidence(CAZBinaryIO &io,AZOBEvidence &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Text(v.atr_exact)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.formation)) return false;
   if(!io.Long(v.touch)) return false;
   if(!io.Long(v.confirmation)) return false;
   if(!AZStateCodeAZSourceRegion(io,v.block)) return false;
   if(!AZStateCodeAZSourceRegion(io,v.origin)) return false;
   if(!io.Double(v.displacement_close)) return false;
   if(!io.Double(v.atr)) return false;
   if(!io.Double(v.body)) return false;
   if(!io.Double(v.entry_level)) return false;
   if(!io.Double(v.break_price)) return false;
   if(!io.Long(v.break_known_at)) return false;
   if(!io.Long(v.range_first_open)) return false;
   if(!AZStateCodeAZSweep(io,v.raw_sweep)) return false;
   if(!AZStateCodeAZSweep(io,v.sweep)) return false;
   return io.Good();
}
bool AZStateCodeAZS04Evidence(CAZBinaryIO &io,AZS04Evidence &v)
{
   if(!io.Text(v.parent_id)) return false;
   if(!io.Text(v.original_regional_id)) return false;
   if(!io.Bool(v.regional_present)) return false;
   if(!io.Bool(v.annotated)) return false;
   int n_components=ArraySize(v.components);
   if(!io.Length(n_components,48)) return false;
   if(io.Reading() && ArrayResize(v.components,n_components)!=n_components) return false;
   for(int i=0;i<n_components;i++) if(!AZStateCodeAZSourceRegion(io,v.components[i])) return false;
   if(!AZStateCodeAZSourceRegion(io,v.regional)) return false;
   if(!AZStateCodeAZSourceRegion(io,v.campaign)) return false;
   if(!io.Double(v.buffer_atr)) return false;
   if(!io.Double(v.tick_size)) return false;
   if(!io.Text(v.structure_id)) return false;
   if(!io.Text(v.structure_kind)) return false;
   if(!io.Text(v.evidence_id)) return false;
   if(!io.Text(v.campaign_policy)) return false;
   if(!io.Long(v.structure_known_at)) return false;
   if(!io.Long(v.broken_at)) return false;
   if(!io.Long(v.protected_at)) return false;
   if(!io.Long(v.campaign_known_at)) return false;
   if(!io.Double(v.broken)) return false;
   if(!io.Double(v.protected_price)) return false;
   return io.Good();
}
bool AZStateCodeAZOpeningRange(CAZBinaryIO &io,AZOpeningRange &v)
{
   if(!io.Text(v.id)) return false;
   if(!io.Long(v.start)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!io.Long(v.low_at)) return false;
   if(!io.Long(v.high_at)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   return io.Good();
}
bool AZStateCodeAZProtectPivot(CAZBinaryIO &io,AZProtectPivot &v)
{
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.side)) return false;
   if(!io.Double(v.price)) return false;
   if(!io.Double(v.center_low)) return false;
   if(!io.Double(v.center_high)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.formed_at)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!io.Long(v.center_open)) return false;
   return io.Good();
}
bool AZStateCodeAZProtectionEvidence(CAZBinaryIO &io,AZProtectionEvidence &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   if(!io.Long(v.first_open)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!AZStateCodeAZProtectPivot(io,v.pivot)) return false;
   return io.Good();
}
bool AZStateCodeAZSharedEvidence(CAZBinaryIO &io,AZSharedEvidence &v)
{
   if(!io.Text(v.family)) return false;
   if(!io.Text(v.parent_id)) return false;
   if(!io.Text(v.regional_mode)) return false;
   if(!AZStateCodeAZProtectionEvidence(io,v.protection)) return false;
   return io.Good();
}
bool AZStateCodeAZSetup(CAZBinaryIO &io,AZSetup &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.source)) return false;
   if(!io.Text(v.family)) return false;
   int n_parent_ids=ArraySize(v.parent_ids);
   if(!io.Length(n_parent_ids,4)) return false;
   if(io.Reading() && ArrayResize(v.parent_ids,n_parent_ids)!=n_parent_ids) return false;
   for(int i=0;i<n_parent_ids;i++) if(!io.Text(v.parent_ids[i])) return false;
   if(!io.Text(v.priority)) return false;
   if(!io.Text(v.direction)) return false;
   int n_original_times=ArraySize(v.original_times);
   if(!io.Length(n_original_times,4)) return false;
   if(io.Reading() && ArrayResize(v.original_times,n_original_times)!=n_original_times) return false;
   for(int i=0;i<n_original_times;i++) if(!io.Text(v.original_times[i])) return false;
   if(!io.Text(v.inversion_time)) return false;
   if(!io.Text(v.structure_id)) return false;
   int n_region_ids=ArraySize(v.region_ids);
   if(!io.Length(n_region_ids,4)) return false;
   if(io.Reading() && ArrayResize(v.region_ids,n_region_ids)!=n_region_ids) return false;
   for(int i=0;i<n_region_ids;i++) if(!io.Text(v.region_ids[i])) return false;
   if(!AZStateCodeAZOptionalText(io,v.fvg_time)) return false;
   int n_h1_evidence=ArraySize(v.h1_evidence);
   if(!io.Length(n_h1_evidence,72)) return false;
   if(io.Reading() && ArrayResize(v.h1_evidence,n_h1_evidence)!=n_h1_evidence) return false;
   for(int i=0;i<n_h1_evidence;i++) if(!AZStateCodeAZEvidence(io,v.h1_evidence[i])) return false;
   int n_sweep_evidence=ArraySize(v.sweep_evidence);
   if(!io.Length(n_sweep_evidence,72)) return false;
   if(io.Reading() && ArrayResize(v.sweep_evidence,n_sweep_evidence)!=n_sweep_evidence) return false;
   for(int i=0;i<n_sweep_evidence;i++) if(!AZStateCodeAZEvidence(io,v.sweep_evidence[i])) return false;
   int n_region_evidence=ArraySize(v.region_evidence);
   if(!io.Length(n_region_evidence,72)) return false;
   if(io.Reading() && ArrayResize(v.region_evidence,n_region_evidence)!=n_region_evidence) return false;
   for(int i=0;i<n_region_evidence;i++) if(!AZStateCodeAZEvidence(io,v.region_evidence[i])) return false;
   int n_protection_evidence=ArraySize(v.protection_evidence);
   if(!io.Length(n_protection_evidence,72)) return false;
   if(io.Reading() && ArrayResize(v.protection_evidence,n_protection_evidence)!=n_protection_evidence) return false;
   for(int i=0;i<n_protection_evidence;i++) if(!AZStateCodeAZEvidence(io,v.protection_evidence[i])) return false;
   if(!io.Double(v.atr)) return false;
   if(!io.Double(v.stop)) return false;
   if(!io.Double(v.target)) return false;
   if(!io.Double(v.entry)) return false;
   if(!AZStateCodeAZIfvgEvidence(io,v.ifvg)) return false;
   if(!AZStateCodeAZOBEvidence(io,v.ob)) return false;
   if(!AZStateCodeAZS04Evidence(io,v.s04)) return false;
   if(!AZStateCodeAZOpeningRange(io,v.opening)) return false;
   if(!AZStateCodeAZSharedEvidence(io,v.shared)) return false;
   return io.Good();
}
bool AZStateCodeAZBEPolicy(CAZBinaryIO &io,AZBEPolicy &v)
{
   if(!AZStateCodeAZBinding(io,v.binding)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.source_id)) return false;
   if(!io.Text(v.version)) return false;
   if(!AZStateCodeAZOptionalNumber(io,v.reserve_per_lot)) return false;
   return io.Good();
}
bool AZStateCodeAZPositionState(CAZBinaryIO &io,AZPositionState &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.ticket)) return false;
   if(!io.Text(v.setup_id)) return false;
   if(!io.Text(v.plan_id)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Text(v.identifier)) return false;
   if(!io.Text(v.order_id)) return false;
   if(!AZStateCodeAZSetup(io,v.setup)) return false;
   if(!io.Double(v.entry)) return false;
   if(!io.Double(v.initial_stop)) return false;
   if(!io.Double(v.current_stop)) return false;
   if(!io.Double(v.target)) return false;
   if(!io.Double(v.lots)) return false;
   if(!io.Double(v.original_atr)) return false;
   if(!io.Double(v.filled_lots)) return false;
   if(!io.Double(v.closed_lots)) return false;
   if(!io.Double(v.price_loss)) return false;
   if(!io.Bool(v.prior_above_one)) return false;
   if(!io.Bool(v.be_armed)) return false;
   if(!AZStateCodeAZOptionalText(io,v.last_bar_id)) return false;
   if(!io.Long(v.management_start)) return false;
   if(!io.Long(v.managed_close)) return false;
   if(!io.Long(v.be_signal_close)) return false;
   if(!io.Double(v.original_tick_size)) return false;
   if(!AZStateCodeAZBEPolicy(io,v.be_policy)) return false;
   return io.Good();
}
bool AZStateCodeAZManualConsent(CAZBinaryIO &io,AZManualConsent &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.ticket)) return false;
   if(!io.Text(v.identifier)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Text(v.magic)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Double(v.lots)) return false;
   if(!io.Double(v.entry)) return false;
   if(!io.Double(v.current_stop)) return false;
   if(!io.Double(v.target)) return false;
   if(!io.Double(v.initial_stop)) return false;
   if(!io.Double(v.original_atr)) return false;
   if(!io.Double(v.original_tick_size)) return false;
   if(!io.Long(v.confirmed_server)) return false;
   if(!io.Long(v.expires_server)) return false;
   if(!io.Bool(v.confirmed)) return false;
   if(!AZStateCodeAZBEPolicy(io,v.be_policy)) return false;
   return io.Good();
}
bool AZStateCodeAZManualRecord(CAZBinaryIO &io,AZManualRecord &v)
{
   if(!AZStateCodeAZManualConsent(io,v.consent)) return false;
   if(!io.Text(v.status)) return false;
   if(!io.Text(v.reason)) return false;
   if(!io.Text(v.amendment_id)) return false;
   if(!io.Text(v.amendment_phase)) return false;
   if(!io.Long(v.adopted_server)) return false;
   if(!io.Long(v.managed_close)) return false;
   if(!io.Long(v.amendment_close)) return false;
   if(!io.Bool(v.earned)) return false;
   if(!io.Double(v.expected_stop)) return false;
   if(!io.Double(v.pending_sl)) return false;
   return io.Good();
}
bool AZStateCodeAZConsumedRegion(CAZBinaryIO &io,AZConsumedRegion &v)
{
   if(!io.Text(v.region_id)) return false;
   if(!io.Text(v.structure_id)) return false;
   if(!io.Text(v.utc)) return false;
   if(!io.Text(v.setup_id)) return false;
   if(!io.Text(v.evidence_id)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   if(!io.Long(v.entered)) return false;
   return io.Good();
}
bool AZStateCodeAZAttempt(CAZBinaryIO &io,AZAttempt &v)
{
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.setup_id)) return false;
   if(!io.Text(v.utc)) return false;
   if(!io.Text(v.status)) return false;
   return io.Good();
}
bool AZStateCodeAZCosts(CAZBinaryIO &io,AZCosts &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Double(v.spread)) return false;
   if(!AZStateCodeAZOptionalNumber(io,v.commission)) return false;
   if(!AZStateCodeAZOptionalNumber(io,v.slippage)) return false;
   if(!AZStateCodeAZOptionalNumber(io,v.financing)) return false;
   if(!io.Bool(v.proxy)) return false;
   if(!io.Text(v.economics_id)) return false;
   if(!io.Long(v.valid_from)) return false;
   if(!io.Long(v.valid_until)) return false;
   return io.Good();
}
bool AZStateCodeAZPlan(CAZBinaryIO &io,AZPlan &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.setup_id)) return false;
   if(!io.Text(v.quote_id)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Double(v.entry)) return false;
   if(!io.Double(v.stop)) return false;
   if(!io.Double(v.target)) return false;
   if(!io.Double(v.lots)) return false;
   if(!io.Double(v.planned_price_loss)) return false;
   if(!AZStateCodeAZCosts(io,v.costs)) return false;
   if(!AZStateCodeAZSetup(io,v.setup)) return false;
   if(!io.Text(v.snapshot_id)) return false;
   if(!io.Text(v.economics_id)) return false;
   if(!io.Text(v.proof_digest)) return false;
   if(!io.Long(v.server_epoch)) return false;
   if(!io.Double(v.cost_reserve)) return false;
   if(!io.Double(v.required_margin)) return false;
   return io.Good();
}
bool AZStateCodeAZIntent(CAZBinaryIO &io,AZIntent &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.setup_id)) return false;
   if(!io.Text(v.action)) return false;
   if(!io.Text(v.status)) return false;
   if(!io.Text(v.plan_id)) return false;
   if(!AZStateCodeAZOptionalText(io,v.ticket)) return false;
   if(!AZStateCodeAZPlan(io,v.plan)) return false;
   if(!AZStateCodeAZBEPolicy(io,v.be_policy)) return false;
   if(!io.Text(v.order_id)) return false;
   if(!io.Text(v.position_id)) return false;
   if(!io.Long(v.created_server)) return false;
   if(!io.Double(v.requested_sl)) return false;
   if(!io.Double(v.requested_tp)) return false;
   if(!io.Double(v.observed_sl)) return false;
   if(!io.Double(v.observed_tp)) return false;
   if(!io.Text(v.snapshot_digest)) return false;
   if(!io.Bool(v.result_seen)) return false;
   if(!io.Bool(v.send_returned)) return false;
   if(!io.Long(v.result_retcode)) return false;
   if(!io.Text(v.result_comment)) return false;
   if(!io.Text(v.result_deal_id)) return false;
   if(!io.Text(v.result_request_id)) return false;
   return io.Good();
}
bool AZStateCodeAZVolumeRevision(CAZBinaryIO &io,AZVolumeRevision &v)
{
   if(!io.Long(v.sequence)) return false;
   if(!io.Text(v.bar_id)) return false;
   if(!io.Double(v.original_volume)) return false;
   if(!io.Double(v.observed_volume)) return false;
   if(!io.Long(v.server_epoch)) return false;
   return io.Good();
}
bool AZStateCodeAZVolumeFingerprint(CAZBinaryIO &io,AZVolumeFingerprint &v)
{
   if(!io.Text(v.bar_id)) return false;
   if(!io.Double(v.observed_volume)) return false;
   return io.Good();
}
bool AZStateCodeAZFeedIntegrityRevision(CAZBinaryIO &io,AZFeedIntegrityRevision &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Text(v.field)) return false;
   if(!AZStateCodeAZBar(io,v.original)) return false;
   if(!AZStateCodeAZBar(io,v.observed)) return false;
   return io.Good();
}
bool AZStateCodeAZFeedCheckpoint(CAZBinaryIO &io,AZFeedCheckpoint &v)
{
   if(!io.Text(v.map_id)) return false;
   if(!io.Text(v.map_version)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Long(v.last_server_epoch)) return false;
   if(!AZStateCodeAZOptionalText(io,v.blocked_reason)) return false;
   int n_m5=ArraySize(v.m5);
   if(!io.Length(n_m5,132)) return false;
   if(io.Reading() && ArrayResize(v.m5,n_m5)!=n_m5) return false;
   for(int i=0;i<n_m5;i++) if(!AZStateCodeAZBar(io,v.m5[i])) return false;
   int n_h1=ArraySize(v.h1);
   if(!io.Length(n_h1,132)) return false;
   if(io.Reading() && ArrayResize(v.h1,n_h1)!=n_h1) return false;
   for(int i=0;i<n_h1;i++) if(!AZStateCodeAZBar(io,v.h1[i])) return false;
   int n_volume_revisions=ArraySize(v.volume_revisions);
   if(!io.Length(n_volume_revisions,36)) return false;
   if(io.Reading() && ArrayResize(v.volume_revisions,n_volume_revisions)!=n_volume_revisions) return false;
   for(int i=0;i<n_volume_revisions;i++) if(!AZStateCodeAZVolumeRevision(io,v.volume_revisions[i])) return false;
   int n_volume_fingerprints=ArraySize(v.volume_fingerprints);
   if(!io.Length(n_volume_fingerprints,12)) return false;
   if(io.Reading() && ArrayResize(v.volume_fingerprints,n_volume_fingerprints)!=n_volume_fingerprints) return false;
   for(int i=0;i<n_volume_fingerprints;i++) if(!AZStateCodeAZVolumeFingerprint(io,v.volume_fingerprints[i])) return false;
   if(!AZStateCodeAZFeedIntegrityRevision(io,v.integrity_revision)) return false;
   if(!io.Long(v.next_revision_sequence)) return false;
   if(!io.Long(v.last_acknowledged_revision)) return false;
   return io.Good();
}
bool AZStateCodeAZClosureCount(CAZBinaryIO &io,AZClosureCount &v)
{
   if(!io.Text(v.signature)) return false;
   if(!io.Long(v.count)) return false;
   return io.Good();
}
bool AZStateCodeAZH1Checkpoint(CAZBinaryIO &io,AZH1Checkpoint &v)
{
   if(!io.Bool(v.configured)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Double(v.tick_size)) return false;
   if(!io.Int(v.decimal_places)) return false;
   if(!io.Int(v.segment_hours)) return false;
   if(!io.Int(v.atr_observed_hours)) return false;
   int n_range_places=ArraySize(v.range_places);
   if(!io.Length(n_range_places,4)) return false;
   if(io.Reading() && ArrayResize(v.range_places,n_range_places)!=n_range_places) return false;
   for(int i=0;i<n_range_places;i++) if(!io.Int(v.range_places[i])) return false;
   if(!io.Int(v.prior_atr_places)) return false;
   int n_ranges=ArraySize(v.ranges);
   if(!io.Length(n_ranges,8)) return false;
   if(io.Reading() && ArrayResize(v.ranges,n_ranges)!=n_ranges) return false;
   for(int i=0;i<n_ranges;i++) if(!io.Long(v.ranges[i])) return false;
   if(!io.Long(v.prior_atr_sum)) return false;
   if(!io.Bool(v.prior_atr_ready)) return false;
   int n_previous=ArraySize(v.previous);
   if(!io.Length(n_previous,132)) return false;
   if(io.Reading() && ArrayResize(v.previous,n_previous)!=n_previous) return false;
   for(int i=0;i<n_previous;i++) if(!AZStateCodeAZBar(io,v.previous[i])) return false;
   int n_closures=ArraySize(v.closures);
   if(!io.Length(n_closures,12)) return false;
   if(io.Reading() && ArrayResize(v.closures,n_closures)!=n_closures) return false;
   for(int i=0;i<n_closures;i++) if(!AZStateCodeAZClosureCount(io,v.closures[i])) return false;
   if(!AZStateCodeAZH1Context(io,v.context)) return false;
   return io.Good();
}
bool AZStateCodeAZLiquidityCheckpoint(CAZBinaryIO &io,AZLiquidityCheckpoint &v)
{
   if(!io.Bool(v.configured)) return false;
   if(!io.Bool(v.day_present)) return false;
   if(!io.Bool(v.day_published)) return false;
   if(!io.Bool(v.ambiguous)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Text(v.map_id)) return false;
   if(!io.Text(v.map_version)) return false;
   if(!io.Double(v.tick_size)) return false;
   if(!io.Double(v.day_low)) return false;
   if(!io.Double(v.day_high)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.segment)) return false;
   if(!io.Long(v.first_open)) return false;
   if(!io.Long(v.day_start)) return false;
   if(!io.Long(v.day_end)) return false;
   if(!io.Long(v.day_last_close)) return false;
   if(!io.Int(v.day_observed)) return false;
   if(!io.Int(v.day_gaps)) return false;
   int n_previous=ArraySize(v.previous);
   if(!io.Length(n_previous,132)) return false;
   if(io.Reading() && ArrayResize(v.previous,n_previous)!=n_previous) return false;
   for(int i=0;i<n_previous;i++) if(!AZStateCodeAZBar(io,v.previous[i])) return false;
   int n_levels=ArraySize(v.levels);
   if(!io.Length(n_levels,64)) return false;
   if(io.Reading() && ArrayResize(v.levels,n_levels)!=n_levels) return false;
   for(int i=0;i<n_levels;i++) if(!AZStateCodeAZLiquidityLevel(io,v.levels[i])) return false;
   int n_published=ArraySize(v.published);
   if(!io.Length(n_published,64)) return false;
   if(io.Reading() && ArrayResize(v.published,n_published)!=n_published) return false;
   for(int i=0;i<n_published;i++) if(!AZStateCodeAZLiquidityLevel(io,v.published[i])) return false;
   if(!AZStateCodeAZSweep(io,v.ifvg_long)) return false;
   if(!AZStateCodeAZSweep(io,v.ifvg_short)) return false;
   if(!AZStateCodeAZSweep(io,v.ob_long)) return false;
   if(!AZStateCodeAZSweep(io,v.ob_short)) return false;
   return io.Good();
}
bool AZStateCodeAZIfvgCheckpoint(CAZBinaryIO &io,AZIfvgCheckpoint &v)
{
   if(!io.Bool(v.configured)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Double(v.tick_size)) return false;
   int n_ranges=ArraySize(v.ranges);
   if(!io.Length(n_ranges,8)) return false;
   if(io.Reading() && ArrayResize(v.ranges,n_ranges)!=n_ranges) return false;
   for(int i=0;i<n_ranges;i++) if(!io.Double(v.ranges[i])) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.segment)) return false;
   if(!io.Long(v.context_floor)) return false;
   int n_previous=ArraySize(v.previous);
   if(!io.Length(n_previous,132)) return false;
   if(io.Reading() && ArrayResize(v.previous,n_previous)!=n_previous) return false;
   for(int i=0;i<n_previous;i++) if(!AZStateCodeAZBar(io,v.previous[i])) return false;
   int n_zones=ArraySize(v.zones);
   if(!io.Length(n_zones,40)) return false;
   if(io.Reading() && ArrayResize(v.zones,n_zones)!=n_zones) return false;
   for(int i=0;i<n_zones;i++) if(!AZStateCodeAZSourceZone(io,v.zones[i])) return false;
   if(!AZStateCodeAZH1Context(io,v.context)) return false;
   return io.Good();
}
bool AZStateCodeAZOBUsed(CAZBinaryIO &io,AZOBUsed &v)
{
   if(!io.Long(v.candle_time)) return false;
   if(!io.Text(v.direction)) return false;
   return io.Good();
}
bool AZStateCodeAZOBCheckpoint(CAZBinaryIO &io,AZOBCheckpoint &v)
{
   if(!io.Bool(v.configured)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Double(v.tick_size)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.segment)) return false;
   int n_previous=ArraySize(v.previous);
   if(!io.Length(n_previous,132)) return false;
   if(io.Reading() && ArrayResize(v.previous,n_previous)!=n_previous) return false;
   for(int i=0;i<n_previous;i++) if(!AZStateCodeAZBar(io,v.previous[i])) return false;
   int n_ranges=ArraySize(v.ranges);
   if(!io.Length(n_ranges,8)) return false;
   if(io.Reading() && ArrayResize(v.ranges,n_ranges)!=n_ranges) return false;
   for(int i=0;i<n_ranges;i++) if(!io.Long(v.ranges[i])) return false;
   int n_range_places=ArraySize(v.range_places);
   if(!io.Length(n_range_places,4)) return false;
   if(io.Reading() && ArrayResize(v.range_places,n_range_places)!=n_range_places) return false;
   for(int i=0;i<n_range_places;i++) if(!io.Int(v.range_places[i])) return false;
   if(!io.Int(v.decimal_places)) return false;
   int n_zones=ArraySize(v.zones);
   if(!io.Length(n_zones,400)) return false;
   if(io.Reading() && ArrayResize(v.zones,n_zones)!=n_zones) return false;
   for(int i=0;i<n_zones;i++) if(!AZStateCodeAZOBEvidence(io,v.zones[i])) return false;
   int n_sweeps=ArraySize(v.sweeps);
   if(!io.Length(n_sweeps,100)) return false;
   if(io.Reading() && ArrayResize(v.sweeps,n_sweeps)!=n_sweeps) return false;
   for(int i=0;i<n_sweeps;i++) if(!AZStateCodeAZSweep(io,v.sweeps[i])) return false;
   int n_used=ArraySize(v.used);
   if(!io.Length(n_used,12)) return false;
   if(io.Reading() && ArrayResize(v.used,n_used)!=n_used) return false;
   for(int i=0;i<n_used;i++) if(!AZStateCodeAZOBUsed(io,v.used[i])) return false;
   if(!AZStateCodeAZH1Context(io,v.context)) return false;
   return io.Good();
}
bool AZStateCodeAZSymbolSpec(CAZBinaryIO &io,AZSymbolSpec &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Double(v.tick_size)) return false;
   if(!io.Double(v.tick_value)) return false;
   if(!io.Double(v.point)) return false;
   if(!io.Double(v.contract_size)) return false;
   if(!io.Double(v.volume_min)) return false;
   if(!io.Double(v.volume_max)) return false;
   if(!io.Double(v.volume_step)) return false;
   if(!io.Int(v.digits)) return false;
   if(!io.Text(v.currency)) return false;
   return io.Good();
}
bool AZStateCodeAZClockRow(CAZBinaryIO &io,AZClockRow &v)
{
   if(!io.Long(v.server_from)) return false;
   if(!io.Long(v.server_until)) return false;
   if(!io.Long(v.utc_from)) return false;
   if(!io.Long(v.utc_until)) return false;
   if(!io.Int(v.offset_seconds)) return false;
   if(!io.Text(v.provenance)) return false;
   if(!io.Text(v.version)) return false;
   return io.Good();
}
bool AZStateCodeAZNYRow(CAZBinaryIO &io,AZNYRow &v)
{
   if(!io.Long(v.utc_from)) return false;
   if(!io.Long(v.utc_until)) return false;
   if(!io.Int(v.offset_seconds)) return false;
   if(!io.Text(v.provenance)) return false;
   if(!io.Text(v.version)) return false;
   return io.Good();
}
bool AZStateCodeAZClockMap(CAZBinaryIO &io,AZClockMap &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Long(v.server_from)) return false;
   if(!io.Long(v.server_until)) return false;
   if(!io.Int(v.offset_seconds)) return false;
   if(!io.Bool(v.verified)) return false;
   if(!AZStateCodeAZOptionalText(io,v.evidence_id)) return false;
   if(!io.Text(v.map_version)) return false;
   int n_rows=ArraySize(v.rows);
   if(!io.Length(n_rows,44)) return false;
   if(io.Reading() && ArrayResize(v.rows,n_rows)!=n_rows) return false;
   for(int i=0;i<n_rows;i++) if(!AZStateCodeAZClockRow(io,v.rows[i])) return false;
   int n_ny_rows=ArraySize(v.ny_rows);
   if(!io.Length(n_ny_rows,28)) return false;
   if(io.Reading() && ArrayResize(v.ny_rows,n_ny_rows)!=n_ny_rows) return false;
   for(int i=0;i<n_ny_rows;i++) if(!AZStateCodeAZNYRow(io,v.ny_rows[i])) return false;
   return io.Good();
}
bool AZStateCodeAZOpeningWindow(CAZBinaryIO &io,AZOpeningWindow &v)
{
   if(!io.Int(v.phase)) return false;
   if(!io.Int(v.count)) return false;
   if(!AZStateCodeAZOpeningRange(io,v.range)) return false;
   return io.Good();
}
bool AZStateCodeAZOpeningCheckpoint(CAZBinaryIO &io,AZOpeningCheckpoint &v)
{
   if(!io.Long(v.day)) return false;
   if(!io.Long(v.last_close)) return false;
   int n_ranges=ArraySize(v.ranges);
   if(!io.Length(n_ranges,8)) return false;
   if(io.Reading() && ArrayResize(v.ranges,n_ranges)!=n_ranges) return false;
   for(int i=0;i<n_ranges;i++) if(!io.Double(v.ranges[i])) return false;
   for(int i=0;i<3;i++) if(!AZStateCodeAZOpeningWindow(io,v.windows[i])) return false;
   return io.Good();
}
bool AZStateCodeAZStrategyCheckpoint(CAZBinaryIO &io,AZStrategyCheckpoint &v)
{
   if(!io.Bool(v.configured)) return false;
   if(!AZStateCodeAZSymbolSpec(io,v.spec)) return false;
   if(!AZStateCodeAZClockMap(io,v.map)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.segment)) return false;
   int n_history=ArraySize(v.history);
   if(!io.Length(n_history,132)) return false;
   if(io.Reading() && ArrayResize(v.history,n_history)!=n_history) return false;
   for(int i=0;i<n_history;i++) if(!AZStateCodeAZBar(io,v.history[i])) return false;
   if(!AZStateCodeAZOpeningCheckpoint(io,v.opening)) return false;
   int n_pivots=ArraySize(v.pivots);
   if(!io.Length(n_pivots,64)) return false;
   if(io.Reading() && ArrayResize(v.pivots,n_pivots)!=n_pivots) return false;
   for(int i=0;i<n_pivots;i++) if(!AZStateCodeAZProtectPivot(io,v.pivots[i])) return false;
   int n_selected=ArraySize(v.selected);
   if(!io.Length(n_selected,2548)) return false;
   if(io.Reading() && ArrayResize(v.selected,n_selected)!=n_selected) return false;
   for(int i=0;i<n_selected;i++) if(!AZStateCodeAZSetup(io,v.selected[i])) return false;
   return io.Good();
}
bool AZStateCodeAZExecutionEconomics(CAZBinaryIO &io,AZExecutionEconomics &v)
{
   if(!io.Text(v.symbol)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.source_id)) return false;
   if(!io.Long(v.valid_from)) return false;
   if(!io.Long(v.valid_until)) return false;
   if(!AZStateCodeAZSymbolSpec(io,v.spec)) return false;
   if(!io.Double(v.volume_limit)) return false;
   if(!io.Double(v.commission_per_lot)) return false;
   if(!io.Double(v.future_swap_per_lot)) return false;
   if(!io.Double(v.deviation_per_lot)) return false;
   return io.Good();
}
bool AZStateCodeAZCashDeal(CAZBinaryIO &io,AZCashDeal &v)
{
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.kind)) return false;
   if(!io.Text(v.position_id)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Text(v.order_id)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Text(v.magic)) return false;
   if(!io.Text(v.reason)) return false;
   if(!io.Long(v.server_epoch)) return false;
   if(!io.Long(v.server_msc)) return false;
   if(!io.Double(v.cash)) return false;
   if(!io.Double(v.lots)) return false;
   if(!io.Double(v.price)) return false;
   return io.Good();
}
bool AZStateCodeAZHistoryOrder(CAZBinaryIO &io,AZHistoryOrder &v)
{
   if(!io.Text(v.ticket)) return false;
   if(!io.Text(v.position_id)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Text(v.magic)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Text(v.comment)) return false;
   if(!io.Text(v.status)) return false;
   if(!io.Long(v.created_server)) return false;
   if(!io.Double(v.initial_lots)) return false;
   if(!io.Double(v.remaining_lots)) return false;
   if(!io.Double(v.stop)) return false;
   if(!io.Double(v.target)) return false;
   return io.Good();
}
bool AZStateCodeAZBrokerHistory(CAZBinaryIO &io,AZBrokerHistory &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.coverage_id)) return false;
   if(!io.Text(v.ledger_digest)) return false;
   if(!io.Long(v.from_server)) return false;
   if(!io.Long(v.until_server)) return false;
   if(!io.Bool(v.synchronized)) return false;
   if(!io.Bool(v.complete)) return false;
   if(!io.Bool(v.flat_at_start)) return false;
   if(!io.Double(v.opening_balance)) return false;
   int n_deals=ArraySize(v.deals);
   if(!io.Length(n_deals,72)) return false;
   if(io.Reading() && ArrayResize(v.deals,n_deals)!=n_deals) return false;
   for(int i=0;i<n_deals;i++) if(!AZStateCodeAZCashDeal(io,v.deals[i])) return false;
   int n_orders=ArraySize(v.orders);
   if(!io.Length(n_orders,68)) return false;
   if(io.Reading() && ArrayResize(v.orders,n_orders)!=n_orders) return false;
   for(int i=0;i<n_orders;i++) if(!AZStateCodeAZHistoryOrder(io,v.orders[i])) return false;
   return io.Good();
}
bool AZStateCodeAZLocalConfiguration(CAZBinaryIO &io,AZLocalConfiguration &v)
{
   if(!AZStateCodeAZBinding(io,v.binding)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.version)) return false;
   if(!io.Text(v.source_id)) return false;
   if(!io.Text(v.build_hash)) return false;
   if(!io.Text(v.reference_hash)) return false;
   if(!AZStateCodeAZClockMap(io,v.clock)) return false;
   int n_economics=ArraySize(v.economics);
   if(!io.Length(n_economics,160)) return false;
   if(io.Reading() && ArrayResize(v.economics,n_economics)!=n_economics) return false;
   for(int i=0;i<n_economics;i++) if(!AZStateCodeAZExecutionEconomics(io,v.economics[i])) return false;
   if(!AZStateCodeAZBrokerHistory(io,v.anchor)) return false;
   if(!AZStateCodeAZBEPolicy(io,v.be_policy)) return false;
   if(!io.Bool(v.confirmed)) return false;
   return io.Good();
}
bool AZStateCodeAZDailyEvidence(CAZBinaryIO &io,AZDailyEvidence &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.day)) return false;
   if(!io.Text(v.source_id)) return false;
   if(!io.Double(v.starting_equity)) return false;
   if(!io.Double(v.daily_fraction)) return false;
   if(!io.Double(v.operational_buffer)) return false;
   if(!io.Double(v.total_floor)) return false;
   if(!io.Bool(v.verified)) return false;
   if(!io.Text(v.method)) return false;
   if(!io.Text(v.history_id)) return false;
   if(!io.Text(v.ledger_digest)) return false;
   if(!io.Long(v.boundary_server)) return false;
   if(!io.Long(v.valid_until_server)) return false;
   if(!io.Double(v.starting_balance)) return false;
   if(!io.Double(v.current_ledger_balance)) return false;
   if(!io.Bool(v.official)) return false;
   return io.Good();
}
bool AZStateCodeAZControlState(CAZBinaryIO &io,AZControlState &v)
{
   if(!io.Text(v.requested_mode)) return false;
   if(!io.Bool(v.pause_entries)) return false;
   if(!AZStateCodeAZLocalConfiguration(io,v.configuration)) return false;
   if(!AZStateCodeAZDailyEvidence(io,v.baseline)) return false;
   return io.Good();
}
bool AZStateCodeAZComponentState(CAZBinaryIO &io,AZComponentState &v)
{
   if(!io.Text(v.name)) return false;
   if(!io.Text(v.capability)) return false;
   if(!io.Text(v.status)) return false;
   if(!io.Text(v.reason)) return false;
   if(!io.Text(v.recovery)) return false;
   if(!io.Long(v.first_server)) return false;
   if(!io.Long(v.last_server)) return false;
   if(!io.Long(v.last_good_server)) return false;
   return io.Good();
}
bool AZStateCodeAZEvent(CAZBinaryIO &io,AZEvent &v)
{
   if(!io.Text(v.version)) return false;
   if(!io.Text(v.kind)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.utc)) return false;
   if(!io.Text(v.time_basis)) return false;
   if(!io.Text(v.name)) return false;
   if(!io.Text(v.ticket)) return false;
   if(!io.Text(v.ticket_basis)) return false;
   if(!io.Text(v.order_id)) return false;
   if(!io.Text(v.position_id)) return false;
   if(!io.Text(v.deal_id)) return false;
   if(!io.Text(v.reason)) return false;
   if(!io.Long(v.server_msc)) return false;
   if(!AZStateCodeAZBinding(io,v.binding)) return false;
   if(!io.Double(v.money)) return false;
   if(!io.Text(v.setup_id)) return false;
   if(!io.Text(v.source_id)) return false;
   if(!io.Text(v.attempt_id)) return false;
   if(!io.Text(v.proof_basis)) return false;
   if(!io.Text(v.detail_json)) return false;
   return io.Good();
}
bool AZStateCodeAZEventRecord(CAZBinaryIO &io,AZEventRecord &v)
{
   if(!io.Long(v.sequence)) return false;
   if(!io.Long(v.journal_sequence)) return false;
   if(!AZStateCodeAZEvent(io,v.event)) return false;
   return io.Good();
}
bool AZStateCodeAZControllerCheckpoint(CAZBinaryIO &io,AZControllerCheckpoint &v)
{
   int n_pending_m5=ArraySize(v.pending_m5);
   if(!io.Length(n_pending_m5,132)) return false;
   if(io.Reading() && ArrayResize(v.pending_m5,n_pending_m5)!=n_pending_m5) return false;
   for(int i=0;i<n_pending_m5;i++) if(!AZStateCodeAZBar(io,v.pending_m5[i])) return false;
   int n_pending_h1=ArraySize(v.pending_h1);
   if(!io.Length(n_pending_h1,132)) return false;
   if(io.Reading() && ArrayResize(v.pending_h1,n_pending_h1)!=n_pending_h1) return false;
   for(int i=0;i<n_pending_h1;i++) if(!AZStateCodeAZBar(io,v.pending_h1[i])) return false;
   if(!io.Long(v.startup_server)) return false;
   if(!io.Long(v.last_strategy_close)) return false;
   if(!io.Long(v.service_sequence)) return false;
   if(!io.Text(v.service_digest)) return false;
   if(!io.Text(v.service_config_id)) return false;
   if(!io.Text(v.service_config_version)) return false;
   return io.Good();
}
bool AZStateCodeAZMigrationCheckpoint(CAZBinaryIO &io,AZMigrationCheckpoint &v)
{
   if(!io.Text(v.version)) return false;
   if(!io.Text(v.source_home)) return false;
   if(!io.Text(v.artifact_hash)) return false;
   if(!io.Text(v.reference_sha256)) return false;
   if(!io.Text(v.source_archive_sha256)) return false;
   if(!io.Text(v.projection_sha256)) return false;
   if(!io.Text(v.phase)) return false;
   if(!io.Long(v.imported_sequence)) return false;
   if(!io.Long(v.import_generation)) return false;
   if(!io.Long(v.commit_sequence)) return false;
   if(!io.Long(v.commit_generation)) return false;
   if(!io.Bool(v.has_last_close)) return false;
   if(!io.Text(v.original_last_close_json)) return false;
   if(!io.Text(v.last_close_utc_text)) return false;
   if(!io.Long(v.last_close_utc)) return false;
   if(!io.Long(v.last_close_server)) return false;
   if(!io.Text(v.clock_map_id)) return false;
   if(!io.Text(v.clock_map_hash)) return false;
   return io.Good();
}
bool AZStateCodeAZState(CAZBinaryIO &io,AZState &v)
{
   if(!AZStateCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!AZStateCodeAZJournalMetadata(io,v.journal)) return false;
   int n_positions=ArraySize(v.positions);
   if(!io.Length(n_positions,2768)) return false;
   if(io.Reading() && ArrayResize(v.positions,n_positions)!=n_positions) return false;
   for(int i=0;i<n_positions;i++) if(!AZStateCodeAZPositionState(io,v.positions[i])) return false;
   int n_manual=ArraySize(v.manual);
   if(!io.Length(n_manual,236)) return false;
   if(io.Reading() && ArrayResize(v.manual,n_manual)!=n_manual) return false;
   for(int i=0;i<n_manual;i++) if(!AZStateCodeAZManualRecord(io,v.manual[i])) return false;
   int n_consumed_regions=ArraySize(v.consumed_regions);
   if(!io.Length(n_consumed_regions,44)) return false;
   if(io.Reading() && ArrayResize(v.consumed_regions,n_consumed_regions)!=n_consumed_regions) return false;
   for(int i=0;i<n_consumed_regions;i++) if(!AZStateCodeAZConsumedRegion(io,v.consumed_regions[i])) return false;
   int n_attempts=ArraySize(v.attempts);
   if(!io.Length(n_attempts,16)) return false;
   if(io.Reading() && ArrayResize(v.attempts,n_attempts)!=n_attempts) return false;
   for(int i=0;i<n_attempts;i++) if(!AZStateCodeAZAttempt(io,v.attempts[i])) return false;
   int n_intents=ArraySize(v.intents);
   if(!io.Length(n_intents,2964)) return false;
   if(io.Reading() && ArrayResize(v.intents,n_intents)!=n_intents) return false;
   for(int i=0;i<n_intents;i++) if(!AZStateCodeAZIntent(io,v.intents[i])) return false;
   if(!AZStateCodeAZOptionalText(io,v.last_event_id)) return false;
   if(!AZStateCodeAZFeedCheckpoint(io,v.feed)) return false;
   if(!AZStateCodeAZH1Checkpoint(io,v.h1)) return false;
   if(!AZStateCodeAZLiquidityCheckpoint(io,v.liquidity)) return false;
   if(!AZStateCodeAZIfvgCheckpoint(io,v.ifvg)) return false;
   if(!AZStateCodeAZOBCheckpoint(io,v.order_block)) return false;
   if(!AZStateCodeAZStrategyCheckpoint(io,v.strategy)) return false;
   if(!AZStateCodeAZControlState(io,v.controls)) return false;
   int n_components=ArraySize(v.components);
   if(!io.Length(n_components,44)) return false;
   if(io.Reading() && ArrayResize(v.components,n_components)!=n_components) return false;
   for(int i=0;i<n_components;i++) if(!AZStateCodeAZComponentState(io,v.components[i])) return false;
   if(!io.Long(v.event_sequence)) return false;
   if(!io.Long(v.published_sequence)) return false;
   int n_pending_events=ArraySize(v.pending_events);
   if(!io.Length(n_pending_events,116)) return false;
   if(io.Reading() && ArrayResize(v.pending_events,n_pending_events)!=n_pending_events) return false;
   for(int i=0;i<n_pending_events;i++) if(!AZStateCodeAZEventRecord(io,v.pending_events[i])) return false;
   if(!AZStateCodeAZControllerCheckpoint(io,v.controller)) return false;
   if(!AZStateCodeAZMigrationCheckpoint(io,v.migration)) return false;
   return io.Good();
}
#endif

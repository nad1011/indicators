// Generated test-only pure-strategy codec. Not production durability/migration.
// Every reviewed Save member is encoded, including absent optional payloads.
#ifndef AZ03_REPLAY_CODEC_MQH
#define AZ03_REPLAY_CODEC_MQH
#include "ReplayIO.mqh"
bool AZReplayCodeAZBinding(CAZReplayIO &io,AZBinding &v)
{
   if(!io.Text(v.server)) return false;
   if(!io.Text(v.login)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Text(v.magic)) return false;
   return io.Good();
}
bool AZReplayEqualAZBinding(const AZBinding &a,const AZBinding &b)
{
   if(a.server!=b.server) return false;
   if(a.login!=b.login) return false;
   if(a.symbol!=b.symbol) return false;
   if(a.magic!=b.magic) return false;
   return true;
}
bool AZReplayCodeAZOptionalText(CAZReplayIO &io,AZOptionalText &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Text(v.value)) return false;
   return io.Good();
}
bool AZReplayEqualAZOptionalText(const AZOptionalText &a,const AZOptionalText &b)
{
   if(a.present!=b.present) return false;
   if(a.value!=b.value) return false;
   return true;
}
bool AZReplayCodeAZEnvelope(CAZReplayIO &io,AZEnvelope &v)
{
   if(!io.Text(v.version)) return false;
   if(!io.Text(v.kind)) return false;
   if(!io.Text(v.time_basis)) return false;
   if(!AZReplayCodeAZBinding(io,v.binding)) return false;
   if(!AZReplayCodeAZOptionalText(io,v.utc)) return false;
   return io.Good();
}
bool AZReplayEqualAZEnvelope(const AZEnvelope &a,const AZEnvelope &b)
{
   if(a.version!=b.version) return false;
   if(a.kind!=b.kind) return false;
   if(a.time_basis!=b.time_basis) return false;
   if(!AZReplayEqualAZBinding(a.binding,b.binding)) return false;
   if(!AZReplayEqualAZOptionalText(a.utc,b.utc)) return false;
   return true;
}
bool AZReplayCodeAZSymbolSpec(CAZReplayIO &io,AZSymbolSpec &v)
{
   if(!AZReplayCodeAZEnvelope(io,v.envelope)) return false;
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
bool AZReplayEqualAZSymbolSpec(const AZSymbolSpec &a,const AZSymbolSpec &b)
{
   if(!AZReplayEqualAZEnvelope(a.envelope,b.envelope)) return false;
   if(a.tick_size!=b.tick_size) return false;
   if(a.tick_value!=b.tick_value) return false;
   if(a.point!=b.point) return false;
   if(a.contract_size!=b.contract_size) return false;
   if(a.volume_min!=b.volume_min) return false;
   if(a.volume_max!=b.volume_max) return false;
   if(a.volume_step!=b.volume_step) return false;
   if(a.digits!=b.digits) return false;
   if(a.currency!=b.currency) return false;
   return true;
}
bool AZReplayCodeAZClockRow(CAZReplayIO &io,AZClockRow &v)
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
bool AZReplayEqualAZClockRow(const AZClockRow &a,const AZClockRow &b)
{
   if(a.server_from!=b.server_from) return false;
   if(a.server_until!=b.server_until) return false;
   if(a.utc_from!=b.utc_from) return false;
   if(a.utc_until!=b.utc_until) return false;
   if(a.offset_seconds!=b.offset_seconds) return false;
   if(a.provenance!=b.provenance) return false;
   if(a.version!=b.version) return false;
   return true;
}
bool AZReplayCodeAZNYRow(CAZReplayIO &io,AZNYRow &v)
{
   if(!io.Long(v.utc_from)) return false;
   if(!io.Long(v.utc_until)) return false;
   if(!io.Int(v.offset_seconds)) return false;
   if(!io.Text(v.provenance)) return false;
   if(!io.Text(v.version)) return false;
   return io.Good();
}
bool AZReplayEqualAZNYRow(const AZNYRow &a,const AZNYRow &b)
{
   if(a.utc_from!=b.utc_from) return false;
   if(a.utc_until!=b.utc_until) return false;
   if(a.offset_seconds!=b.offset_seconds) return false;
   if(a.provenance!=b.provenance) return false;
   if(a.version!=b.version) return false;
   return true;
}
bool AZReplayCodeAZClockMap(CAZReplayIO &io,AZClockMap &v)
{
   if(!AZReplayCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Long(v.server_from)) return false;
   if(!io.Long(v.server_until)) return false;
   if(!io.Int(v.offset_seconds)) return false;
   if(!io.Bool(v.verified)) return false;
   if(!AZReplayCodeAZOptionalText(io,v.evidence_id)) return false;
   if(!io.Text(v.map_version)) return false;
   int n_rows=ArraySize(v.rows);
   if(!io.Length(n_rows)) return false;
   if(io.Reading() && ArrayResize(v.rows,n_rows)!=n_rows) return false;
   for(int i=0;i<n_rows;i++) if(!AZReplayCodeAZClockRow(io,v.rows[i])) return false;
   int n_ny_rows=ArraySize(v.ny_rows);
   if(!io.Length(n_ny_rows)) return false;
   if(io.Reading() && ArrayResize(v.ny_rows,n_ny_rows)!=n_ny_rows) return false;
   for(int i=0;i<n_ny_rows;i++) if(!AZReplayCodeAZNYRow(io,v.ny_rows[i])) return false;
   return io.Good();
}
bool AZReplayEqualAZClockMap(const AZClockMap &a,const AZClockMap &b)
{
   if(!AZReplayEqualAZEnvelope(a.envelope,b.envelope)) return false;
   if(a.id!=b.id) return false;
   if(a.server_from!=b.server_from) return false;
   if(a.server_until!=b.server_until) return false;
   if(a.offset_seconds!=b.offset_seconds) return false;
   if(a.verified!=b.verified) return false;
   if(!AZReplayEqualAZOptionalText(a.evidence_id,b.evidence_id)) return false;
   if(a.map_version!=b.map_version) return false;
   if(ArraySize(a.rows)!=ArraySize(b.rows)) return false;
   for(int i=0;i<ArraySize(a.rows);i++) if(!AZReplayEqualAZClockRow(a.rows[i],b.rows[i])) return false;
   if(ArraySize(a.ny_rows)!=ArraySize(b.ny_rows)) return false;
   for(int i=0;i<ArraySize(a.ny_rows);i++) if(!AZReplayEqualAZNYRow(a.ny_rows[i],b.ny_rows[i])) return false;
   return true;
}
bool AZReplayCodeAZOptionalNumber(CAZReplayIO &io,AZOptionalNumber &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Double(v.value)) return false;
   return io.Good();
}
bool AZReplayEqualAZOptionalNumber(const AZOptionalNumber &a,const AZOptionalNumber &b)
{
   if(a.present!=b.present) return false;
   if(a.value!=b.value) return false;
   return true;
}
bool AZReplayCodeAZBar(CAZReplayIO &io,AZBar &v)
{
   if(!AZReplayCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.timeframe)) return false;
   if(!io.Long(v.server_open)) return false;
   if(!io.Long(v.server_close)) return false;
   if(!AZReplayCodeAZOptionalText(io,v.utc_open)) return false;
   if(!AZReplayCodeAZOptionalText(io,v.utc_close)) return false;
   if(!io.Double(v.open)) return false;
   if(!io.Double(v.high)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.close)) return false;
   if(!io.Double(v.volume)) return false;
   if(!AZReplayCodeAZOptionalNumber(io,v.spread)) return false;
   int n_quality_flags=ArraySize(v.quality_flags);
   if(!io.Length(n_quality_flags)) return false;
   if(io.Reading() && ArrayResize(v.quality_flags,n_quality_flags)!=n_quality_flags) return false;
   for(int i=0;i<n_quality_flags;i++) if(!io.Text(v.quality_flags[i])) return false;
   return io.Good();
}
bool AZReplayEqualAZBar(const AZBar &a,const AZBar &b)
{
   if(!AZReplayEqualAZEnvelope(a.envelope,b.envelope)) return false;
   if(a.id!=b.id) return false;
   if(a.timeframe!=b.timeframe) return false;
   if(a.server_open!=b.server_open) return false;
   if(a.server_close!=b.server_close) return false;
   if(!AZReplayEqualAZOptionalText(a.utc_open,b.utc_open)) return false;
   if(!AZReplayEqualAZOptionalText(a.utc_close,b.utc_close)) return false;
   if(a.open!=b.open) return false;
   if(a.high!=b.high) return false;
   if(a.low!=b.low) return false;
   if(a.close!=b.close) return false;
   if(a.volume!=b.volume) return false;
   if(!AZReplayEqualAZOptionalNumber(a.spread,b.spread)) return false;
   if(ArraySize(a.quality_flags)!=ArraySize(b.quality_flags)) return false;
   for(int i=0;i<ArraySize(a.quality_flags);i++) if(a.quality_flags[i]!=b.quality_flags[i]) return false;
   return true;
}
bool AZReplayCodeAZOpeningRange(CAZReplayIO &io,AZOpeningRange &v)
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
bool AZReplayEqualAZOpeningRange(const AZOpeningRange &a,const AZOpeningRange &b)
{
   if(a.id!=b.id) return false;
   if(a.start!=b.start) return false;
   if(a.known_at!=b.known_at) return false;
   if(a.low_at!=b.low_at) return false;
   if(a.high_at!=b.high_at) return false;
   if(a.low!=b.low) return false;
   if(a.high!=b.high) return false;
   return true;
}
bool AZReplayCodeAZOpeningWindow(CAZReplayIO &io,AZOpeningWindow &v)
{
   if(!io.Int(v.phase)) return false;
   if(!io.Int(v.count)) return false;
   if(!AZReplayCodeAZOpeningRange(io,v.range)) return false;
   return io.Good();
}
bool AZReplayEqualAZOpeningWindow(const AZOpeningWindow &a,const AZOpeningWindow &b)
{
   if(a.phase!=b.phase) return false;
   if(a.count!=b.count) return false;
   if(!AZReplayEqualAZOpeningRange(a.range,b.range)) return false;
   return true;
}
bool AZReplayCodeAZOpeningCheckpoint(CAZReplayIO &io,AZOpeningCheckpoint &v)
{
   if(!io.Long(v.day)) return false;
   if(!io.Long(v.last_close)) return false;
   int n_ranges=ArraySize(v.ranges);
   if(!io.Length(n_ranges)) return false;
   if(io.Reading() && ArrayResize(v.ranges,n_ranges)!=n_ranges) return false;
   for(int i=0;i<n_ranges;i++) if(!io.Double(v.ranges[i])) return false;
   for(int i=0;i<3;i++) if(!AZReplayCodeAZOpeningWindow(io,v.windows[i])) return false;
   return io.Good();
}
bool AZReplayEqualAZOpeningCheckpoint(const AZOpeningCheckpoint &a,const AZOpeningCheckpoint &b)
{
   if(a.day!=b.day) return false;
   if(a.last_close!=b.last_close) return false;
   if(ArraySize(a.ranges)!=ArraySize(b.ranges)) return false;
   for(int i=0;i<ArraySize(a.ranges);i++) if(a.ranges[i]!=b.ranges[i]) return false;
   for(int i=0;i<3;i++) if(!AZReplayEqualAZOpeningWindow(a.windows[i],b.windows[i])) return false;
   return true;
}
bool AZReplayCodeAZProtectPivot(CAZReplayIO &io,AZProtectPivot &v)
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
bool AZReplayEqualAZProtectPivot(const AZProtectPivot &a,const AZProtectPivot &b)
{
   if(a.id!=b.id) return false;
   if(a.side!=b.side) return false;
   if(a.price!=b.price) return false;
   if(a.center_low!=b.center_low) return false;
   if(a.center_high!=b.center_high) return false;
   if(a.index!=b.index) return false;
   if(a.formed_at!=b.formed_at) return false;
   if(a.known_at!=b.known_at) return false;
   if(a.center_open!=b.center_open) return false;
   return true;
}
bool AZReplayCodeAZEvidence(CAZReplayIO &io,AZEvidence &v)
{
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.kind)) return false;
   if(!io.Text(v.known_at)) return false;
   if(!AZReplayCodeAZOptionalNumber(io,v.low)) return false;
   if(!AZReplayCodeAZOptionalNumber(io,v.high)) return false;
   if(!AZReplayCodeAZOptionalNumber(io,v.price)) return false;
   if(!AZReplayCodeAZOptionalNumber(io,v.atr)) return false;
   if(!AZReplayCodeAZOptionalText(io,v.original_id)) return false;
   if(!io.Bool(v.allowed)) return false;
   return io.Good();
}
bool AZReplayEqualAZEvidence(const AZEvidence &a,const AZEvidence &b)
{
   if(a.id!=b.id) return false;
   if(a.kind!=b.kind) return false;
   if(a.known_at!=b.known_at) return false;
   if(!AZReplayEqualAZOptionalNumber(a.low,b.low)) return false;
   if(!AZReplayEqualAZOptionalNumber(a.high,b.high)) return false;
   if(!AZReplayEqualAZOptionalNumber(a.price,b.price)) return false;
   if(!AZReplayEqualAZOptionalNumber(a.atr,b.atr)) return false;
   if(!AZReplayEqualAZOptionalText(a.original_id,b.original_id)) return false;
   if(a.allowed!=b.allowed) return false;
   return true;
}
bool AZReplayCodeAZSourceZone(CAZReplayIO &io,AZSourceZone &v)
{
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!io.Long(v.index)) return false;
   return io.Good();
}
bool AZReplayEqualAZSourceZone(const AZSourceZone &a,const AZSourceZone &b)
{
   if(a.id!=b.id) return false;
   if(a.direction!=b.direction) return false;
   if(a.low!=b.low) return false;
   if(a.high!=b.high) return false;
   if(a.known_at!=b.known_at) return false;
   if(a.index!=b.index) return false;
   return true;
}
bool AZReplayCodeAZLiquidityLevel(CAZReplayIO &io,AZLiquidityLevel &v)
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
bool AZReplayEqualAZLiquidityLevel(const AZLiquidityLevel &a,const AZLiquidityLevel &b)
{
   if(a.id!=b.id) return false;
   if(a.side!=b.side) return false;
   if(a.price!=b.price) return false;
   if(a.known_at!=b.known_at) return false;
   if(a.pivot_time!=b.pivot_time) return false;
   if(a.index!=b.index) return false;
   if(a.valid_until!=b.valid_until) return false;
   if(a.range_first_open!=b.range_first_open) return false;
   if(a.observed_bars!=b.observed_bars) return false;
   if(a.internal_gaps!=b.internal_gaps) return false;
   return true;
}
bool AZReplayCodeAZSweep(CAZReplayIO &io,AZSweep &v)
{
   if(!io.Bool(v.present)) return false;
   if(!AZReplayCodeAZLiquidityLevel(io,v.level)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   return io.Good();
}
bool AZReplayEqualAZSweep(const AZSweep &a,const AZSweep &b)
{
   if(a.present!=b.present) return false;
   if(!AZReplayEqualAZLiquidityLevel(a.level,b.level)) return false;
   if(a.known_at!=b.known_at) return false;
   if(a.index!=b.index) return false;
   if(a.low!=b.low) return false;
   if(a.high!=b.high) return false;
   return true;
}
bool AZReplayCodeAZH1Zone(CAZReplayIO &io,AZH1Zone &v)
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
   for(int i=0;i<3;i++) if(!AZReplayCodeAZBar(io,v.formation_bars[i])) return false;
   if(!AZReplayCodeAZBar(io,v.respect_bar)) return false;
   return io.Good();
}
bool AZReplayEqualAZH1Zone(const AZH1Zone &a,const AZH1Zone &b)
{
   if(a.present!=b.present) return false;
   if(a.respected!=b.respected) return false;
   if(a.id!=b.id) return false;
   if(a.direction!=b.direction) return false;
   if(a.middle_prior_atr_exact!=b.middle_prior_atr_exact) return false;
   if(a.low!=b.low) return false;
   if(a.high!=b.high) return false;
   if(a.far_edge!=b.far_edge) return false;
   if(a.near_edge!=b.near_edge) return false;
   if(a.formation_known_at!=b.formation_known_at) return false;
   if(a.respect_known_at!=b.respect_known_at) return false;
   if(a.middle_atr_sum!=b.middle_atr_sum) return false;
   if(a.middle_atr_scale!=b.middle_atr_scale) return false;
   if(a.middle_atr_places!=b.middle_atr_places) return false;
   for(int i=0;i<3;i++) if(!AZReplayEqualAZBar(a.formation_bars[i],b.formation_bars[i])) return false;
   if(!AZReplayEqualAZBar(a.respect_bar,b.respect_bar)) return false;
   return true;
}
bool AZReplayCodeAZH1Closure(CAZReplayIO &io,AZH1Closure &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Bool(v.recognized)) return false;
   if(!io.Long(v.start)) return false;
   if(!io.Long(v.end)) return false;
   if(!io.Long(v.known_at)) return false;
   return io.Good();
}
bool AZReplayEqualAZH1Closure(const AZH1Closure &a,const AZH1Closure &b)
{
   if(a.present!=b.present) return false;
   if(a.recognized!=b.recognized) return false;
   if(a.start!=b.start) return false;
   if(a.end!=b.end) return false;
   if(a.known_at!=b.known_at) return false;
   return true;
}
bool AZReplayCodeAZH1Context(CAZReplayIO &io,AZH1Context &v)
{
   if(!AZReplayCodeAZH1Zone(io,v.active)) return false;
   if(!AZReplayCodeAZH1Zone(io,v.pending)) return false;
   if(!AZReplayCodeAZH1Closure(io,v.closure)) return false;
   if(!io.Long(v.observed_at)) return false;
   if(!io.Long(v.observed_hours)) return false;
   if(!io.Double(v.ema20)) return false;
   if(!io.Double(v.ema50)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Text(v.dual_direction)) return false;
   if(!io.Text(v.slope_direction)) return false;
   return io.Good();
}
bool AZReplayEqualAZH1Context(const AZH1Context &a,const AZH1Context &b)
{
   if(!AZReplayEqualAZH1Zone(a.active,b.active)) return false;
   if(!AZReplayEqualAZH1Zone(a.pending,b.pending)) return false;
   if(!AZReplayEqualAZH1Closure(a.closure,b.closure)) return false;
   if(a.observed_at!=b.observed_at) return false;
   if(a.observed_hours!=b.observed_hours) return false;
   if(a.ema20!=b.ema20) return false;
   if(a.ema50!=b.ema50) return false;
   if(a.direction!=b.direction) return false;
   if(a.dual_direction!=b.dual_direction) return false;
   if(a.slope_direction!=b.slope_direction) return false;
   return true;
}
bool AZReplayCodeAZIfvgEvidence(CAZReplayIO &io,AZIfvgEvidence &v)
{
   if(!AZReplayCodeAZSourceZone(io,v.zone)) return false;
   if(!AZReplayCodeAZSweep(io,v.sweep)) return false;
   if(!AZReplayCodeAZH1Context(io,v.context)) return false;
   if(!AZReplayCodeAZEvidence(io,v.origin)) return false;
   if(!AZReplayCodeAZEvidence(io,v.ifvg_region)) return false;
   if(!AZReplayCodeAZEvidence(io,v.sweep_region)) return false;
   return io.Good();
}
bool AZReplayEqualAZIfvgEvidence(const AZIfvgEvidence &a,const AZIfvgEvidence &b)
{
   if(!AZReplayEqualAZSourceZone(a.zone,b.zone)) return false;
   if(!AZReplayEqualAZSweep(a.sweep,b.sweep)) return false;
   if(!AZReplayEqualAZH1Context(a.context,b.context)) return false;
   if(!AZReplayEqualAZEvidence(a.origin,b.origin)) return false;
   if(!AZReplayEqualAZEvidence(a.ifvg_region,b.ifvg_region)) return false;
   if(!AZReplayEqualAZEvidence(a.sweep_region,b.sweep_region)) return false;
   return true;
}
bool AZReplayCodeAZSourceRegion(CAZReplayIO &io,AZSourceRegion &v)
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
bool AZReplayEqualAZSourceRegion(const AZSourceRegion &a,const AZSourceRegion &b)
{
   if(a.name!=b.name) return false;
   if(a.id!=b.id) return false;
   if(a.low!=b.low) return false;
   if(a.high!=b.high) return false;
   if(a.known_at!=b.known_at) return false;
   if(a.candle_time!=b.candle_time) return false;
   if(a.first_open!=b.first_open) return false;
   return true;
}
bool AZReplayCodeAZOBEvidence(CAZReplayIO &io,AZOBEvidence &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.direction)) return false;
   if(!io.Text(v.atr_exact)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.formation)) return false;
   if(!io.Long(v.touch)) return false;
   if(!io.Long(v.confirmation)) return false;
   if(!AZReplayCodeAZSourceRegion(io,v.block)) return false;
   if(!AZReplayCodeAZSourceRegion(io,v.origin)) return false;
   if(!io.Double(v.displacement_close)) return false;
   if(!io.Double(v.atr)) return false;
   if(!io.Double(v.body)) return false;
   if(!io.Double(v.entry_level)) return false;
   if(!io.Double(v.break_price)) return false;
   if(!io.Long(v.break_known_at)) return false;
   if(!io.Long(v.range_first_open)) return false;
   if(!AZReplayCodeAZSweep(io,v.raw_sweep)) return false;
   if(!AZReplayCodeAZSweep(io,v.sweep)) return false;
   return io.Good();
}
bool AZReplayEqualAZOBEvidence(const AZOBEvidence &a,const AZOBEvidence &b)
{
   if(a.present!=b.present) return false;
   if(a.id!=b.id) return false;
   if(a.direction!=b.direction) return false;
   if(a.atr_exact!=b.atr_exact) return false;
   if(a.index!=b.index) return false;
   if(a.formation!=b.formation) return false;
   if(a.touch!=b.touch) return false;
   if(a.confirmation!=b.confirmation) return false;
   if(!AZReplayEqualAZSourceRegion(a.block,b.block)) return false;
   if(!AZReplayEqualAZSourceRegion(a.origin,b.origin)) return false;
   if(a.displacement_close!=b.displacement_close) return false;
   if(a.atr!=b.atr) return false;
   if(a.body!=b.body) return false;
   if(a.entry_level!=b.entry_level) return false;
   if(a.break_price!=b.break_price) return false;
   if(a.break_known_at!=b.break_known_at) return false;
   if(a.range_first_open!=b.range_first_open) return false;
   if(!AZReplayEqualAZSweep(a.raw_sweep,b.raw_sweep)) return false;
   if(!AZReplayEqualAZSweep(a.sweep,b.sweep)) return false;
   return true;
}
bool AZReplayCodeAZS04Evidence(CAZReplayIO &io,AZS04Evidence &v)
{
   if(!io.Text(v.parent_id)) return false;
   if(!io.Text(v.original_regional_id)) return false;
   if(!io.Bool(v.regional_present)) return false;
   if(!io.Bool(v.annotated)) return false;
   int n_components=ArraySize(v.components);
   if(!io.Length(n_components)) return false;
   if(io.Reading() && ArrayResize(v.components,n_components)!=n_components) return false;
   for(int i=0;i<n_components;i++) if(!AZReplayCodeAZSourceRegion(io,v.components[i])) return false;
   if(!AZReplayCodeAZSourceRegion(io,v.regional)) return false;
   if(!AZReplayCodeAZSourceRegion(io,v.campaign)) return false;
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
bool AZReplayEqualAZS04Evidence(const AZS04Evidence &a,const AZS04Evidence &b)
{
   if(a.parent_id!=b.parent_id) return false;
   if(a.original_regional_id!=b.original_regional_id) return false;
   if(a.regional_present!=b.regional_present) return false;
   if(a.annotated!=b.annotated) return false;
   if(ArraySize(a.components)!=ArraySize(b.components)) return false;
   for(int i=0;i<ArraySize(a.components);i++) if(!AZReplayEqualAZSourceRegion(a.components[i],b.components[i])) return false;
   if(!AZReplayEqualAZSourceRegion(a.regional,b.regional)) return false;
   if(!AZReplayEqualAZSourceRegion(a.campaign,b.campaign)) return false;
   if(a.buffer_atr!=b.buffer_atr) return false;
   if(a.tick_size!=b.tick_size) return false;
   if(a.structure_id!=b.structure_id) return false;
   if(a.structure_kind!=b.structure_kind) return false;
   if(a.evidence_id!=b.evidence_id) return false;
   if(a.campaign_policy!=b.campaign_policy) return false;
   if(a.structure_known_at!=b.structure_known_at) return false;
   if(a.broken_at!=b.broken_at) return false;
   if(a.protected_at!=b.protected_at) return false;
   if(a.campaign_known_at!=b.campaign_known_at) return false;
   if(a.broken!=b.broken) return false;
   if(a.protected_price!=b.protected_price) return false;
   return true;
}
bool AZReplayCodeAZProtectionEvidence(CAZReplayIO &io,AZProtectionEvidence &v)
{
   if(!io.Bool(v.present)) return false;
   if(!io.Double(v.low)) return false;
   if(!io.Double(v.high)) return false;
   if(!io.Long(v.first_open)) return false;
   if(!io.Long(v.known_at)) return false;
   if(!AZReplayCodeAZProtectPivot(io,v.pivot)) return false;
   return io.Good();
}
bool AZReplayEqualAZProtectionEvidence(const AZProtectionEvidence &a,const AZProtectionEvidence &b)
{
   if(a.present!=b.present) return false;
   if(a.low!=b.low) return false;
   if(a.high!=b.high) return false;
   if(a.first_open!=b.first_open) return false;
   if(a.known_at!=b.known_at) return false;
   if(!AZReplayEqualAZProtectPivot(a.pivot,b.pivot)) return false;
   return true;
}
bool AZReplayCodeAZSharedEvidence(CAZReplayIO &io,AZSharedEvidence &v)
{
   if(!io.Text(v.family)) return false;
   if(!io.Text(v.parent_id)) return false;
   if(!io.Text(v.regional_mode)) return false;
   if(!AZReplayCodeAZProtectionEvidence(io,v.protection)) return false;
   return io.Good();
}
bool AZReplayEqualAZSharedEvidence(const AZSharedEvidence &a,const AZSharedEvidence &b)
{
   if(a.family!=b.family) return false;
   if(a.parent_id!=b.parent_id) return false;
   if(a.regional_mode!=b.regional_mode) return false;
   if(!AZReplayEqualAZProtectionEvidence(a.protection,b.protection)) return false;
   return true;
}
bool AZReplayCodeAZSetup(CAZReplayIO &io,AZSetup &v)
{
   if(!AZReplayCodeAZEnvelope(io,v.envelope)) return false;
   if(!io.Text(v.id)) return false;
   if(!io.Text(v.source)) return false;
   if(!io.Text(v.family)) return false;
   int n_parent_ids=ArraySize(v.parent_ids);
   if(!io.Length(n_parent_ids)) return false;
   if(io.Reading() && ArrayResize(v.parent_ids,n_parent_ids)!=n_parent_ids) return false;
   for(int i=0;i<n_parent_ids;i++) if(!io.Text(v.parent_ids[i])) return false;
   if(!io.Text(v.priority)) return false;
   if(!io.Text(v.direction)) return false;
   int n_original_times=ArraySize(v.original_times);
   if(!io.Length(n_original_times)) return false;
   if(io.Reading() && ArrayResize(v.original_times,n_original_times)!=n_original_times) return false;
   for(int i=0;i<n_original_times;i++) if(!io.Text(v.original_times[i])) return false;
   if(!io.Text(v.inversion_time)) return false;
   if(!io.Text(v.structure_id)) return false;
   int n_region_ids=ArraySize(v.region_ids);
   if(!io.Length(n_region_ids)) return false;
   if(io.Reading() && ArrayResize(v.region_ids,n_region_ids)!=n_region_ids) return false;
   for(int i=0;i<n_region_ids;i++) if(!io.Text(v.region_ids[i])) return false;
   if(!AZReplayCodeAZOptionalText(io,v.fvg_time)) return false;
   int n_h1_evidence=ArraySize(v.h1_evidence);
   if(!io.Length(n_h1_evidence)) return false;
   if(io.Reading() && ArrayResize(v.h1_evidence,n_h1_evidence)!=n_h1_evidence) return false;
   for(int i=0;i<n_h1_evidence;i++) if(!AZReplayCodeAZEvidence(io,v.h1_evidence[i])) return false;
   int n_sweep_evidence=ArraySize(v.sweep_evidence);
   if(!io.Length(n_sweep_evidence)) return false;
   if(io.Reading() && ArrayResize(v.sweep_evidence,n_sweep_evidence)!=n_sweep_evidence) return false;
   for(int i=0;i<n_sweep_evidence;i++) if(!AZReplayCodeAZEvidence(io,v.sweep_evidence[i])) return false;
   int n_region_evidence=ArraySize(v.region_evidence);
   if(!io.Length(n_region_evidence)) return false;
   if(io.Reading() && ArrayResize(v.region_evidence,n_region_evidence)!=n_region_evidence) return false;
   for(int i=0;i<n_region_evidence;i++) if(!AZReplayCodeAZEvidence(io,v.region_evidence[i])) return false;
   int n_protection_evidence=ArraySize(v.protection_evidence);
   if(!io.Length(n_protection_evidence)) return false;
   if(io.Reading() && ArrayResize(v.protection_evidence,n_protection_evidence)!=n_protection_evidence) return false;
   for(int i=0;i<n_protection_evidence;i++) if(!AZReplayCodeAZEvidence(io,v.protection_evidence[i])) return false;
   if(!io.Double(v.atr)) return false;
   if(!io.Double(v.stop)) return false;
   if(!io.Double(v.target)) return false;
   if(!io.Double(v.entry)) return false;
   if(!AZReplayCodeAZIfvgEvidence(io,v.ifvg)) return false;
   if(!AZReplayCodeAZOBEvidence(io,v.ob)) return false;
   if(!AZReplayCodeAZS04Evidence(io,v.s04)) return false;
   if(!AZReplayCodeAZOpeningRange(io,v.opening)) return false;
   if(!AZReplayCodeAZSharedEvidence(io,v.shared)) return false;
   return io.Good();
}
bool AZReplayEqualAZSetup(const AZSetup &a,const AZSetup &b)
{
   if(!AZReplayEqualAZEnvelope(a.envelope,b.envelope)) return false;
   if(a.id!=b.id) return false;
   if(a.source!=b.source) return false;
   if(a.family!=b.family) return false;
   if(ArraySize(a.parent_ids)!=ArraySize(b.parent_ids)) return false;
   for(int i=0;i<ArraySize(a.parent_ids);i++) if(a.parent_ids[i]!=b.parent_ids[i]) return false;
   if(a.priority!=b.priority) return false;
   if(a.direction!=b.direction) return false;
   if(ArraySize(a.original_times)!=ArraySize(b.original_times)) return false;
   for(int i=0;i<ArraySize(a.original_times);i++) if(a.original_times[i]!=b.original_times[i]) return false;
   if(a.inversion_time!=b.inversion_time) return false;
   if(a.structure_id!=b.structure_id) return false;
   if(ArraySize(a.region_ids)!=ArraySize(b.region_ids)) return false;
   for(int i=0;i<ArraySize(a.region_ids);i++) if(a.region_ids[i]!=b.region_ids[i]) return false;
   if(!AZReplayEqualAZOptionalText(a.fvg_time,b.fvg_time)) return false;
   if(ArraySize(a.h1_evidence)!=ArraySize(b.h1_evidence)) return false;
   for(int i=0;i<ArraySize(a.h1_evidence);i++) if(!AZReplayEqualAZEvidence(a.h1_evidence[i],b.h1_evidence[i])) return false;
   if(ArraySize(a.sweep_evidence)!=ArraySize(b.sweep_evidence)) return false;
   for(int i=0;i<ArraySize(a.sweep_evidence);i++) if(!AZReplayEqualAZEvidence(a.sweep_evidence[i],b.sweep_evidence[i])) return false;
   if(ArraySize(a.region_evidence)!=ArraySize(b.region_evidence)) return false;
   for(int i=0;i<ArraySize(a.region_evidence);i++) if(!AZReplayEqualAZEvidence(a.region_evidence[i],b.region_evidence[i])) return false;
   if(ArraySize(a.protection_evidence)!=ArraySize(b.protection_evidence)) return false;
   for(int i=0;i<ArraySize(a.protection_evidence);i++) if(!AZReplayEqualAZEvidence(a.protection_evidence[i],b.protection_evidence[i])) return false;
   if(a.atr!=b.atr) return false;
   if(a.stop!=b.stop) return false;
   if(a.target!=b.target) return false;
   if(a.entry!=b.entry) return false;
   if(!AZReplayEqualAZIfvgEvidence(a.ifvg,b.ifvg)) return false;
   if(!AZReplayEqualAZOBEvidence(a.ob,b.ob)) return false;
   if(!AZReplayEqualAZS04Evidence(a.s04,b.s04)) return false;
   if(!AZReplayEqualAZOpeningRange(a.opening,b.opening)) return false;
   if(!AZReplayEqualAZSharedEvidence(a.shared,b.shared)) return false;
   return true;
}
bool AZReplayCodeAZStrategyCheckpoint(CAZReplayIO &io,AZStrategyCheckpoint &v)
{
   if(!io.Bool(v.configured)) return false;
   if(!AZReplayCodeAZSymbolSpec(io,v.spec)) return false;
   if(!AZReplayCodeAZClockMap(io,v.map)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.segment)) return false;
   int n_history=ArraySize(v.history);
   if(!io.Length(n_history)) return false;
   if(io.Reading() && ArrayResize(v.history,n_history)!=n_history) return false;
   for(int i=0;i<n_history;i++) if(!AZReplayCodeAZBar(io,v.history[i])) return false;
   if(!AZReplayCodeAZOpeningCheckpoint(io,v.opening)) return false;
   int n_pivots=ArraySize(v.pivots);
   if(!io.Length(n_pivots)) return false;
   if(io.Reading() && ArrayResize(v.pivots,n_pivots)!=n_pivots) return false;
   for(int i=0;i<n_pivots;i++) if(!AZReplayCodeAZProtectPivot(io,v.pivots[i])) return false;
   int n_selected=ArraySize(v.selected);
   if(!io.Length(n_selected)) return false;
   if(io.Reading() && ArrayResize(v.selected,n_selected)!=n_selected) return false;
   for(int i=0;i<n_selected;i++) if(!AZReplayCodeAZSetup(io,v.selected[i])) return false;
   return io.Good();
}
bool AZReplayEqualAZStrategyCheckpoint(const AZStrategyCheckpoint &a,const AZStrategyCheckpoint &b)
{
   if(a.configured!=b.configured) return false;
   if(!AZReplayEqualAZSymbolSpec(a.spec,b.spec)) return false;
   if(!AZReplayEqualAZClockMap(a.map,b.map)) return false;
   if(a.index!=b.index) return false;
   if(a.segment!=b.segment) return false;
   if(ArraySize(a.history)!=ArraySize(b.history)) return false;
   for(int i=0;i<ArraySize(a.history);i++) if(!AZReplayEqualAZBar(a.history[i],b.history[i])) return false;
   if(!AZReplayEqualAZOpeningCheckpoint(a.opening,b.opening)) return false;
   if(ArraySize(a.pivots)!=ArraySize(b.pivots)) return false;
   for(int i=0;i<ArraySize(a.pivots);i++) if(!AZReplayEqualAZProtectPivot(a.pivots[i],b.pivots[i])) return false;
   if(ArraySize(a.selected)!=ArraySize(b.selected)) return false;
   for(int i=0;i<ArraySize(a.selected);i++) if(!AZReplayEqualAZSetup(a.selected[i],b.selected[i])) return false;
   return true;
}
bool AZReplayCodeAZClosureCount(CAZReplayIO &io,AZClosureCount &v)
{
   if(!io.Text(v.signature)) return false;
   if(!io.Long(v.count)) return false;
   return io.Good();
}
bool AZReplayEqualAZClosureCount(const AZClosureCount &a,const AZClosureCount &b)
{
   if(a.signature!=b.signature) return false;
   if(a.count!=b.count) return false;
   return true;
}
bool AZReplayCodeAZH1Checkpoint(CAZReplayIO &io,AZH1Checkpoint &v)
{
   if(!io.Bool(v.configured)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Double(v.tick_size)) return false;
   if(!io.Int(v.decimal_places)) return false;
   if(!io.Int(v.segment_hours)) return false;
   if(!io.Int(v.atr_observed_hours)) return false;
   int n_range_places=ArraySize(v.range_places);
   if(!io.Length(n_range_places)) return false;
   if(io.Reading() && ArrayResize(v.range_places,n_range_places)!=n_range_places) return false;
   for(int i=0;i<n_range_places;i++) if(!io.Int(v.range_places[i])) return false;
   if(!io.Int(v.prior_atr_places)) return false;
   int n_ranges=ArraySize(v.ranges);
   if(!io.Length(n_ranges)) return false;
   if(io.Reading() && ArrayResize(v.ranges,n_ranges)!=n_ranges) return false;
   for(int i=0;i<n_ranges;i++) if(!io.Long(v.ranges[i])) return false;
   if(!io.Long(v.prior_atr_sum)) return false;
   if(!io.Bool(v.prior_atr_ready)) return false;
   int n_previous=ArraySize(v.previous);
   if(!io.Length(n_previous)) return false;
   if(io.Reading() && ArrayResize(v.previous,n_previous)!=n_previous) return false;
   for(int i=0;i<n_previous;i++) if(!AZReplayCodeAZBar(io,v.previous[i])) return false;
   int n_closures=ArraySize(v.closures);
   if(!io.Length(n_closures)) return false;
   if(io.Reading() && ArrayResize(v.closures,n_closures)!=n_closures) return false;
   for(int i=0;i<n_closures;i++) if(!AZReplayCodeAZClosureCount(io,v.closures[i])) return false;
   if(!AZReplayCodeAZH1Context(io,v.context)) return false;
   return io.Good();
}
bool AZReplayEqualAZH1Checkpoint(const AZH1Checkpoint &a,const AZH1Checkpoint &b)
{
   if(a.configured!=b.configured) return false;
   if(a.symbol!=b.symbol) return false;
   if(a.tick_size!=b.tick_size) return false;
   if(a.decimal_places!=b.decimal_places) return false;
   if(a.segment_hours!=b.segment_hours) return false;
   if(a.atr_observed_hours!=b.atr_observed_hours) return false;
   if(ArraySize(a.range_places)!=ArraySize(b.range_places)) return false;
   for(int i=0;i<ArraySize(a.range_places);i++) if(a.range_places[i]!=b.range_places[i]) return false;
   if(a.prior_atr_places!=b.prior_atr_places) return false;
   if(ArraySize(a.ranges)!=ArraySize(b.ranges)) return false;
   for(int i=0;i<ArraySize(a.ranges);i++) if(a.ranges[i]!=b.ranges[i]) return false;
   if(a.prior_atr_sum!=b.prior_atr_sum) return false;
   if(a.prior_atr_ready!=b.prior_atr_ready) return false;
   if(ArraySize(a.previous)!=ArraySize(b.previous)) return false;
   for(int i=0;i<ArraySize(a.previous);i++) if(!AZReplayEqualAZBar(a.previous[i],b.previous[i])) return false;
   if(ArraySize(a.closures)!=ArraySize(b.closures)) return false;
   for(int i=0;i<ArraySize(a.closures);i++) if(!AZReplayEqualAZClosureCount(a.closures[i],b.closures[i])) return false;
   if(!AZReplayEqualAZH1Context(a.context,b.context)) return false;
   return true;
}
bool AZReplayCodeAZLiquidityCheckpoint(CAZReplayIO &io,AZLiquidityCheckpoint &v)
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
   if(!io.Length(n_previous)) return false;
   if(io.Reading() && ArrayResize(v.previous,n_previous)!=n_previous) return false;
   for(int i=0;i<n_previous;i++) if(!AZReplayCodeAZBar(io,v.previous[i])) return false;
   int n_levels=ArraySize(v.levels);
   if(!io.Length(n_levels)) return false;
   if(io.Reading() && ArrayResize(v.levels,n_levels)!=n_levels) return false;
   for(int i=0;i<n_levels;i++) if(!AZReplayCodeAZLiquidityLevel(io,v.levels[i])) return false;
   int n_published=ArraySize(v.published);
   if(!io.Length(n_published)) return false;
   if(io.Reading() && ArrayResize(v.published,n_published)!=n_published) return false;
   for(int i=0;i<n_published;i++) if(!AZReplayCodeAZLiquidityLevel(io,v.published[i])) return false;
   if(!AZReplayCodeAZSweep(io,v.ifvg_long)) return false;
   if(!AZReplayCodeAZSweep(io,v.ifvg_short)) return false;
   if(!AZReplayCodeAZSweep(io,v.ob_long)) return false;
   if(!AZReplayCodeAZSweep(io,v.ob_short)) return false;
   return io.Good();
}
bool AZReplayEqualAZLiquidityCheckpoint(const AZLiquidityCheckpoint &a,const AZLiquidityCheckpoint &b)
{
   if(a.configured!=b.configured) return false;
   if(a.day_present!=b.day_present) return false;
   if(a.day_published!=b.day_published) return false;
   if(a.ambiguous!=b.ambiguous) return false;
   if(a.symbol!=b.symbol) return false;
   if(a.map_id!=b.map_id) return false;
   if(a.map_version!=b.map_version) return false;
   if(a.tick_size!=b.tick_size) return false;
   if(a.day_low!=b.day_low) return false;
   if(a.day_high!=b.day_high) return false;
   if(a.index!=b.index) return false;
   if(a.segment!=b.segment) return false;
   if(a.first_open!=b.first_open) return false;
   if(a.day_start!=b.day_start) return false;
   if(a.day_end!=b.day_end) return false;
   if(a.day_last_close!=b.day_last_close) return false;
   if(a.day_observed!=b.day_observed) return false;
   if(a.day_gaps!=b.day_gaps) return false;
   if(ArraySize(a.previous)!=ArraySize(b.previous)) return false;
   for(int i=0;i<ArraySize(a.previous);i++) if(!AZReplayEqualAZBar(a.previous[i],b.previous[i])) return false;
   if(ArraySize(a.levels)!=ArraySize(b.levels)) return false;
   for(int i=0;i<ArraySize(a.levels);i++) if(!AZReplayEqualAZLiquidityLevel(a.levels[i],b.levels[i])) return false;
   if(ArraySize(a.published)!=ArraySize(b.published)) return false;
   for(int i=0;i<ArraySize(a.published);i++) if(!AZReplayEqualAZLiquidityLevel(a.published[i],b.published[i])) return false;
   if(!AZReplayEqualAZSweep(a.ifvg_long,b.ifvg_long)) return false;
   if(!AZReplayEqualAZSweep(a.ifvg_short,b.ifvg_short)) return false;
   if(!AZReplayEqualAZSweep(a.ob_long,b.ob_long)) return false;
   if(!AZReplayEqualAZSweep(a.ob_short,b.ob_short)) return false;
   return true;
}
bool AZReplayCodeAZIfvgCheckpoint(CAZReplayIO &io,AZIfvgCheckpoint &v)
{
   if(!io.Bool(v.configured)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Double(v.tick_size)) return false;
   int n_ranges=ArraySize(v.ranges);
   if(!io.Length(n_ranges)) return false;
   if(io.Reading() && ArrayResize(v.ranges,n_ranges)!=n_ranges) return false;
   for(int i=0;i<n_ranges;i++) if(!io.Double(v.ranges[i])) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.segment)) return false;
   if(!io.Long(v.context_floor)) return false;
   int n_previous=ArraySize(v.previous);
   if(!io.Length(n_previous)) return false;
   if(io.Reading() && ArrayResize(v.previous,n_previous)!=n_previous) return false;
   for(int i=0;i<n_previous;i++) if(!AZReplayCodeAZBar(io,v.previous[i])) return false;
   int n_zones=ArraySize(v.zones);
   if(!io.Length(n_zones)) return false;
   if(io.Reading() && ArrayResize(v.zones,n_zones)!=n_zones) return false;
   for(int i=0;i<n_zones;i++) if(!AZReplayCodeAZSourceZone(io,v.zones[i])) return false;
   if(!AZReplayCodeAZH1Context(io,v.context)) return false;
   return io.Good();
}
bool AZReplayEqualAZIfvgCheckpoint(const AZIfvgCheckpoint &a,const AZIfvgCheckpoint &b)
{
   if(a.configured!=b.configured) return false;
   if(a.symbol!=b.symbol) return false;
   if(a.tick_size!=b.tick_size) return false;
   if(ArraySize(a.ranges)!=ArraySize(b.ranges)) return false;
   for(int i=0;i<ArraySize(a.ranges);i++) if(a.ranges[i]!=b.ranges[i]) return false;
   if(a.index!=b.index) return false;
   if(a.segment!=b.segment) return false;
   if(a.context_floor!=b.context_floor) return false;
   if(ArraySize(a.previous)!=ArraySize(b.previous)) return false;
   for(int i=0;i<ArraySize(a.previous);i++) if(!AZReplayEqualAZBar(a.previous[i],b.previous[i])) return false;
   if(ArraySize(a.zones)!=ArraySize(b.zones)) return false;
   for(int i=0;i<ArraySize(a.zones);i++) if(!AZReplayEqualAZSourceZone(a.zones[i],b.zones[i])) return false;
   if(!AZReplayEqualAZH1Context(a.context,b.context)) return false;
   return true;
}
bool AZReplayCodeAZOBUsed(CAZReplayIO &io,AZOBUsed &v)
{
   if(!io.Long(v.candle_time)) return false;
   if(!io.Text(v.direction)) return false;
   return io.Good();
}
bool AZReplayEqualAZOBUsed(const AZOBUsed &a,const AZOBUsed &b)
{
   if(a.candle_time!=b.candle_time) return false;
   if(a.direction!=b.direction) return false;
   return true;
}
bool AZReplayCodeAZOBCheckpoint(CAZReplayIO &io,AZOBCheckpoint &v)
{
   if(!io.Bool(v.configured)) return false;
   if(!io.Text(v.symbol)) return false;
   if(!io.Double(v.tick_size)) return false;
   if(!io.Long(v.index)) return false;
   if(!io.Long(v.segment)) return false;
   int n_previous=ArraySize(v.previous);
   if(!io.Length(n_previous)) return false;
   if(io.Reading() && ArrayResize(v.previous,n_previous)!=n_previous) return false;
   for(int i=0;i<n_previous;i++) if(!AZReplayCodeAZBar(io,v.previous[i])) return false;
   int n_ranges=ArraySize(v.ranges);
   if(!io.Length(n_ranges)) return false;
   if(io.Reading() && ArrayResize(v.ranges,n_ranges)!=n_ranges) return false;
   for(int i=0;i<n_ranges;i++) if(!io.Long(v.ranges[i])) return false;
   int n_range_places=ArraySize(v.range_places);
   if(!io.Length(n_range_places)) return false;
   if(io.Reading() && ArrayResize(v.range_places,n_range_places)!=n_range_places) return false;
   for(int i=0;i<n_range_places;i++) if(!io.Int(v.range_places[i])) return false;
   if(!io.Int(v.decimal_places)) return false;
   int n_zones=ArraySize(v.zones);
   if(!io.Length(n_zones)) return false;
   if(io.Reading() && ArrayResize(v.zones,n_zones)!=n_zones) return false;
   for(int i=0;i<n_zones;i++) if(!AZReplayCodeAZOBEvidence(io,v.zones[i])) return false;
   int n_sweeps=ArraySize(v.sweeps);
   if(!io.Length(n_sweeps)) return false;
   if(io.Reading() && ArrayResize(v.sweeps,n_sweeps)!=n_sweeps) return false;
   for(int i=0;i<n_sweeps;i++) if(!AZReplayCodeAZSweep(io,v.sweeps[i])) return false;
   int n_used=ArraySize(v.used);
   if(!io.Length(n_used)) return false;
   if(io.Reading() && ArrayResize(v.used,n_used)!=n_used) return false;
   for(int i=0;i<n_used;i++) if(!AZReplayCodeAZOBUsed(io,v.used[i])) return false;
   if(!AZReplayCodeAZH1Context(io,v.context)) return false;
   return io.Good();
}
bool AZReplayEqualAZOBCheckpoint(const AZOBCheckpoint &a,const AZOBCheckpoint &b)
{
   if(a.configured!=b.configured) return false;
   if(a.symbol!=b.symbol) return false;
   if(a.tick_size!=b.tick_size) return false;
   if(a.index!=b.index) return false;
   if(a.segment!=b.segment) return false;
   if(ArraySize(a.previous)!=ArraySize(b.previous)) return false;
   for(int i=0;i<ArraySize(a.previous);i++) if(!AZReplayEqualAZBar(a.previous[i],b.previous[i])) return false;
   if(ArraySize(a.ranges)!=ArraySize(b.ranges)) return false;
   for(int i=0;i<ArraySize(a.ranges);i++) if(a.ranges[i]!=b.ranges[i]) return false;
   if(ArraySize(a.range_places)!=ArraySize(b.range_places)) return false;
   for(int i=0;i<ArraySize(a.range_places);i++) if(a.range_places[i]!=b.range_places[i]) return false;
   if(a.decimal_places!=b.decimal_places) return false;
   if(ArraySize(a.zones)!=ArraySize(b.zones)) return false;
   for(int i=0;i<ArraySize(a.zones);i++) if(!AZReplayEqualAZOBEvidence(a.zones[i],b.zones[i])) return false;
   if(ArraySize(a.sweeps)!=ArraySize(b.sweeps)) return false;
   for(int i=0;i<ArraySize(a.sweeps);i++) if(!AZReplayEqualAZSweep(a.sweeps[i],b.sweeps[i])) return false;
   if(ArraySize(a.used)!=ArraySize(b.used)) return false;
   for(int i=0;i<ArraySize(a.used);i++) if(!AZReplayEqualAZOBUsed(a.used[i],b.used[i])) return false;
   if(!AZReplayEqualAZH1Context(a.context,b.context)) return false;
   return true;
}
bool AZReplayCodeState(CAZReplayIO &io,AZState &v)
{
   if(!AZReplayCodeAZStrategyCheckpoint(io,v.strategy)) return false;
   if(!AZReplayCodeAZH1Checkpoint(io,v.h1)) return false;
   if(!AZReplayCodeAZLiquidityCheckpoint(io,v.liquidity)) return false;
   if(!AZReplayCodeAZIfvgCheckpoint(io,v.ifvg)) return false;
   if(!AZReplayCodeAZOBCheckpoint(io,v.order_block)) return false;
   return io.Good();
}
bool AZReplayEqualState(const AZState &a,const AZState &b)
{
   if(!AZReplayEqualAZStrategyCheckpoint(a.strategy,b.strategy)) return false;
   if(!AZReplayEqualAZH1Checkpoint(a.h1,b.h1)) return false;
   if(!AZReplayEqualAZLiquidityCheckpoint(a.liquidity,b.liquidity)) return false;
   if(!AZReplayEqualAZIfvgCheckpoint(a.ifvg,b.ifvg)) return false;
   if(!AZReplayEqualAZOBCheckpoint(a.order_block,b.order_block)) return false;
   return true;
}
#endif

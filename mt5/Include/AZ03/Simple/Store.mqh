#ifndef AZ03_SIMPLE_STORE_MQH
#define AZ03_SIMPLE_STORE_MQH
#include "Model.mqh"
#include "../StateCodec.mqh"
#include "../Broker.mqh"
// Version 1: canonical CAZBinaryIO primitives, wrapped in a SHA256 envelope.
// Limits below are storage/resource bounds, never strategy admission limits.
#define AZ_SIMPLE_MAX_BYTES 8388608
bool AZSimpleCount(CAZBinaryIO &io,int &n,const int limit,const int width=1)
{ return io.Length(n,width) && n<=limit; }
bool AZSimpleHex(const string value)
{
   if(StringLen(value)!=64) return false;
   for(int i=0;i<64;i++) if(StringFind("0123456789abcdef",StringSubstr(value,i,1))<0) return false;
   return true;
}
bool AZSimpleLeaf(const string name)
{
   if(StringLen(name)<1 || StringLen(name)>64 || name=="." || StringFind(name,"..")>=0) return false;
   for(int i=0;i<StringLen(name);i++)
      if(StringFind("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.",StringSubstr(name,i,1))<0) return false;
   return true;
}
bool AZSimpleCalendarCode(CAZBinaryIO &io,AZCalendarEvidence &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.id) || !io.Text(v.source_id) ||
      !io.Long(v.from_utc) || !io.Long(v.until_utc)) return false;
   int n=ArraySize(v.events); if(!AZSimpleCount(io,n,4096,24)) return false;
   if(io.Reading() && ArrayResize(v.events,n)!=n) return false;
   for(int i=0;i<n;i++) if(!io.Text(v.events[i].id) || !io.Text(v.events[i].currency) ||
      !io.Long(v.events[i].from_utc) || !io.Long(v.events[i].until_utc)) return false;
   return true;
}
bool AZSimpleProfileCode(CAZBinaryIO &io,AZSimpleProfile &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.id) || !io.Text(v.version) ||
      !io.Text(v.source_id) || !io.Text(v.source_digest) || !io.Long(v.created_utc) || !io.Long(v.expires_utc) ||
      !AZStateCodeAZSymbolSpec(io,v.spec) || !AZStateCodeAZClockMap(io,v.clock)) return false;
   int n=ArraySize(v.economics); if(!AZSimpleCount(io,n,128,160)) return false;
   if(io.Reading() && ArrayResize(v.economics,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZStateCodeAZExecutionEconomics(io,v.economics[i])) return false;
   return AZStateCodeAZBEPolicy(io,v.be_policy) && AZStateCodeAZBrokerHistory(io,v.anchor) &&
      AZStateCodeAZDailyEvidence(io,v.baseline) && AZSimpleCalendarCode(io,v.calendar) && io.Long(v.calendar_checked_utc) &&
      io.Long(v.current_checked_server) && io.Long(v.current_checked_utc) && io.Long(v.current_expires_server) &&
      io.Int(v.current_offset_seconds) && io.Text(v.utc_source_a) && io.Text(v.utc_source_b);
}
bool AZSimpleBaselineValid(const AZDailyEvidence &v,const AZBinding &binding)
{
   // Missing baseline is explicit and blocks admission later. Never fill it in
   // from current equity. A supplied record must retain all original evidence.
   if(StringLen(v.id)==0) return !v.verified && !v.official;
   return AZBindingSame(v.envelope.binding,binding) && v.verified && StringLen(v.source_id)>0 && StringLen(v.history_id)>0 &&
      AZSimpleHex(v.ledger_digest) && v.day==AZServerDay(v.boundary_server) &&
      v.boundary_server>0 && v.boundary_server==AZServerMidnight(v.boundary_server) &&
      v.valid_until_server==v.boundary_server+86400 && v.daily_fraction==0.03 && v.total_floor==90000 &&
      v.operational_buffer==200 && AZPositive(v.starting_balance) && AZPositive(v.starting_equity) &&
      AZPositive(v.current_ledger_balance) &&
      ((v.method=="flat_ledger" && !v.official && MathAbs(v.starting_equity-v.starting_balance)<=0.005) ||
       (v.method=="the5ers_official" && v.official && v.source_id=="The5ers"));
}
bool AZSimpleMapValid(const AZClockMap &map,const AZBinding &binding,AZError &error)
{
   if(!AZBindingSame(map.envelope.binding,binding) || ArraySize(map.rows)<1 || ArraySize(map.rows)>4096 ||
      ArraySize(map.ny_rows)<1 || ArraySize(map.ny_rows)>4096)
      return AZFail(error,"simple_profile_map","bounded explicit historical broker and NY intervals required");
   for(int i=0;i<ArraySize(map.rows);i++)
   {
      datetime utc; if(!AZMapTime(map.rows[i].server_from,map,utc,error)) return false;
      for(int j=0;j<i;j++) if(map.rows[i].server_from<map.rows[j].server_until && map.rows[j].server_from<map.rows[i].server_until)
         return AZFail(error,"simple_profile_map","overlapping historical broker intervals");
   }
   for(int i=0;i<ArraySize(map.ny_rows);i++)
   {
      int offset; if(!AZNewYorkOffset(map.ny_rows[i].utc_from,map,offset,error)) return false;
      for(int j=0;j<i;j++) if(map.ny_rows[i].utc_from<map.ny_rows[j].utc_until && map.ny_rows[j].utc_from<map.ny_rows[i].utc_until)
         return AZFail(error,"simple_profile_map","overlapping dated NY intervals");
   }
   return true;
}
bool AZSimpleCalendarValid(const AZCalendarEvidence &calendar,const long checked_utc,const AZBinding &binding)
{
   bool bound=AZBindingSame(calendar.binding,binding);
   bool empty_binding=StringLen(calendar.binding.server)==0 && StringLen(calendar.binding.login)==0 &&
      StringLen(calendar.binding.symbol)==0 && StringLen(calendar.binding.magic)==0;
   if(StringLen(calendar.id)==0) return (bound || empty_binding) && StringLen(calendar.source_id)==0 && checked_utc==0 &&
      calendar.from_utc==0 && calendar.until_utc==0 && ArraySize(calendar.events)==0;
   if(!bound || StringLen(calendar.source_id)==0 || calendar.from_utc<=0 || calendar.until_utc<=calendar.from_utc ||
      checked_utc<0 || ArraySize(calendar.events)>4096) return false;
   for(int i=0;i<ArraySize(calendar.events);i++)
      if(StringLen(calendar.events[i].id)==0 || StringLen(calendar.events[i].currency)==0 || calendar.events[i].from_utc<calendar.from_utc ||
         calendar.events[i].until_utc>calendar.until_utc || calendar.events[i].until_utc<calendar.events[i].from_utc) return false;
   return true;
}
bool AZSimpleProfileValid(const AZSimpleProfile &v,const AZBinding &binding,AZError &error)
{
   if(!AZBindingValid(binding) || !AZBindingSame(v.binding,binding) || v.id=="" || v.version=="" ||
      v.source_id=="" || !AZSimpleHex(v.source_digest) || v.created_utc<=0 || v.expires_utc<=v.created_utc ||
      !AZBindingSame(v.spec.envelope.binding,binding) || !AZBindingSame(v.clock.envelope.binding,binding) ||
      !AZPositive(v.spec.tick_size) || !AZPositive(v.spec.tick_value) || !AZPositive(v.spec.point) ||
      !AZPositive(v.spec.contract_size) || !AZPositive(v.spec.volume_min) || v.spec.volume_max<v.spec.volume_min ||
      !AZPositive(v.spec.volume_step) || v.spec.digits<0 || v.spec.digits>8 || v.spec.currency!="USD")
      return AZFail(error,"simple_profile_binding","invalid profile identity, provenance or native symbol specification");
   if(!AZSimpleMapValid(v.clock,binding,error)) return false;
   bool own=false;
   if(ArraySize(v.economics)>128 || !AZBEPolicyValid(v.be_policy,binding))
      return AZFail(error,"simple_profile_policy","original explicit cost and BE policies required");
   for(int i=0;i<ArraySize(v.economics);i++)
   {
      AZExecutionEconomics p=v.economics[i]; AZBinding expected=binding; expected.symbol=p.symbol;
      if(!AZBindingSame(p.spec.envelope.binding,expected) || !AZEconomicsValid(p,p.valid_from))
         return AZFail(error,"simple_profile_policy","invalid bound evidenced native economics");
      if(p.symbol==binding.symbol) own=true;
      for(int j=0;j<i;j++) if(v.economics[j].symbol==p.symbol) return AZFail(error,"simple_profile_policy","duplicate economics symbol");
   }
   string digest;
   if(!own || !AZBindingSame(v.anchor.envelope.binding,binding) || !v.anchor.complete || !v.anchor.synchronized || !v.anchor.flat_at_start ||
      v.anchor.id=="" || v.anchor.coverage_id=="" || v.anchor.from_server<=0 || v.anchor.until_server<v.anchor.from_server ||
      !AZPositive(v.anchor.opening_balance) || !AZHistoryDigest(v.anchor,digest) || digest!=v.anchor.ledger_digest ||
      !AZSimpleBaselineValid(v.baseline,binding))
      return AZFail(error,"simple_profile_ledger","genuine coherent anchor and unaltered optional day evidence required");
   if(!AZSimpleCalendarValid(v.calendar,v.calendar_checked_utc,binding))
      return AZFail(error,"simple_profile_calendar","calendar must be wholly absent or a bounded sourced interval");
   if(v.current_checked_server==0 && (v.current_checked_utc!=0 || v.current_expires_server!=0 || v.current_offset_seconds!=0 ||
      StringLen(v.utc_source_a)>0 || StringLen(v.utc_source_b)>0))
      return AZFail(error,"simple_profile_current_clock","partial current clock cache is not evidence");
   if(v.current_checked_server!=0 && (v.current_checked_utc<=0 || v.current_expires_server<=v.current_checked_server ||
      v.current_offset_seconds< -86400 || v.current_offset_seconds>86400 ||
      v.current_checked_server-v.current_checked_utc!=v.current_offset_seconds || StringLen(v.utc_source_a)==0 || StringLen(v.utc_source_b)==0 || v.utc_source_a==v.utc_source_b))
      return AZFail(error,"simple_profile_current_clock","invalid sourced current clock cache");
   error.code=""; error.message=""; return true;
}
bool AZSimpleRequestCode(CAZBinaryIO &io,AZSimpleRequest &v)
{
   if(!io.Text(v.intent_id)) return false;
   long magic=(long)v.request.magic,order=(long)v.request.order,deviation=(long)v.request.deviation;
   long position=(long)v.request.position,position_by=(long)v.request.position_by,expiration=(long)v.request.expiration;
   int action=(int)v.request.action,type=(int)v.request.type,filling=(int)v.request.type_filling,time=(int)v.request.type_time;
   if(!io.Int(action) || !io.Long(magic) || !io.Long(order) || !io.Text(v.request.symbol) ||
      !io.Double(v.request.volume) || !io.Double(v.request.price) || !io.Double(v.request.stoplimit) ||
      !io.Double(v.request.sl) || !io.Double(v.request.tp) || !io.Long(deviation) || !io.Int(type) || !io.Int(filling) ||
      !io.Int(time) || !io.Long(expiration) || !io.Text(v.request.comment) || !io.Long(position) || !io.Long(position_by)) return false;
   if(io.Reading())
   {
      v.request.action=(ENUM_TRADE_REQUEST_ACTIONS)action; v.request.magic=(ulong)magic; v.request.order=(ulong)order;
      v.request.deviation=(ulong)deviation; v.request.type=(ENUM_ORDER_TYPE)type;
      v.request.type_filling=(ENUM_ORDER_TYPE_FILLING)filling; v.request.type_time=(ENUM_ORDER_TYPE_TIME)time;
      v.request.expiration=(datetime)expiration; v.request.position=(ulong)position; v.request.position_by=(ulong)position_by;
   }
   return true;
}
bool AZSimpleBarsCode(CAZBinaryIO &io,AZBar &v[],const int bound)
{
   int n=ArraySize(v); if(!AZSimpleCount(io,n,bound,128)) return false;
   if(io.Reading() && ArrayResize(v,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZStateCodeAZBar(io,v[i])) return false;
   return true;
}
bool AZSimpleStateCode(CAZBinaryIO &io,AZSimpleState &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.profile_id) || !io.Text(v.profile_version) || !io.Long(v.generation) ||
      !AZStateCodeAZEnvelope(io,v.engine.envelope) || !io.Text(v.engine.id) ||
      !AZStateCodeAZFeedCheckpoint(io,v.engine.feed) || !AZStateCodeAZH1Checkpoint(io,v.engine.h1) ||
      !AZStateCodeAZLiquidityCheckpoint(io,v.engine.liquidity) || !AZStateCodeAZIfvgCheckpoint(io,v.engine.ifvg) ||
      !AZStateCodeAZOBCheckpoint(io,v.engine.order_block) || !AZStateCodeAZStrategyCheckpoint(io,v.engine.strategy) ||
      !AZStateCodeAZDailyEvidence(io,v.engine.controls.baseline)) return false;
   int n=ArraySize(v.engine.positions); if(!AZSimpleCount(io,n,4096,2768)) return false;
   if(io.Reading() && ArrayResize(v.engine.positions,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZStateCodeAZPositionState(io,v.engine.positions[i])) return false;
   n=ArraySize(v.engine.consumed_regions); if(!AZSimpleCount(io,n,65536,44)) return false;
   if(io.Reading() && ArrayResize(v.engine.consumed_regions,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZStateCodeAZConsumedRegion(io,v.engine.consumed_regions[i])) return false;
   n=ArraySize(v.engine.attempts); if(!AZSimpleCount(io,n,65536,16)) return false;
   if(io.Reading() && ArrayResize(v.engine.attempts,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZStateCodeAZAttempt(io,v.engine.attempts[i])) return false;
   n=ArraySize(v.engine.intents); if(!AZSimpleCount(io,n,4096,2964)) return false;
   if(io.Reading() && ArrayResize(v.engine.intents,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZStateCodeAZIntent(io,v.engine.intents[i])) return false;
   if(!AZSimpleBarsCode(io,v.pending_m5,255) || !AZSimpleBarsCode(io,v.pending_h1,127) || !io.Int(v.m5_cursor) || !io.Int(v.h1_cursor) ||
      !io.Long(v.startup_cutoff) || !io.Long(v.last_strategy_close) || !io.Text(v.reconciliation_phase) || !io.Long(v.reconciled_server)) return false;
   n=ArraySize(v.requests); if(!AZSimpleCount(io,n,4096,120)) return false;
   if(io.Reading() && ArrayResize(v.requests,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZSimpleRequestCode(io,v.requests[i])) return false;
   return AZStateCodeAZClockMap(io,v.clock) && AZSimpleCalendarCode(io,v.calendar) && io.Long(v.calendar_checked_utc) &&
      io.Long(v.current_checked_server) && io.Long(v.current_checked_utc) && io.Long(v.current_expires_server) &&
      io.Int(v.current_offset_seconds) && io.Text(v.utc_source_a) && io.Text(v.utc_source_b);
}
bool AZSimpleAttemptIDsUnique(const AZAttempt &attempts[],AZError &error)
{
   // Sort only copied IDs. Bottom-up merge sort has a bounded O(n log n)
   // worst case; the original lifecycle order and serialized bytes stay intact.
   int n=ArraySize(attempts); string ids[],scratch[];
   if(n>65536 || ArrayResize(ids,n)!=n || ArrayResize(scratch,n)!=n)
      return AZFail(error,"simple_state_attempt","attempt identity validation capacity unavailable");
   for(int i=0;i<n;i++)
   {
      if(attempts[i].id=="") return AZFail(error,"simple_state_attempt","missing attempt identity");
      ids[i]=attempts[i].id;
   }
   for(int width=1;width<n;width*=2)
   {
      for(int start=0;start<n;start+=2*width)
      {
         int middle=start+width<n ? start+width : n;
         int finish=start+2*width<n ? start+2*width : n;
         int left=start,right=middle,at=start;
         while(left<middle && right<finish)
         {
            if(StringCompare(ids[left],ids[right])<=0) scratch[at++]=ids[left++];
            else scratch[at++]=ids[right++];
         }
         while(left<middle) scratch[at++]=ids[left++];
         while(right<finish) scratch[at++]=ids[right++];
      }
      for(int i=0;i<n;i++) ids[i]=scratch[i];
   }
   for(int i=1;i<n;i++) if(ids[i]==ids[i-1])
      return AZFail(error,"simple_state_attempt","duplicate attempt");
   return true;
}
bool AZSimpleStateValid(const AZSimpleState &v,const AZBinding &binding,AZError &error)
{
   if(!AZBindingValid(binding) || !AZBindingSame(v.binding,binding) || v.profile_id=="" || v.profile_version=="" ||
      v.generation<0 || !AZBindingSame(v.engine.envelope.binding,binding) || v.engine.envelope.version!="az03-native-v1" ||
      v.engine.envelope.kind!="state" || v.startup_cutoff<0 || v.last_strategy_close<0 || v.reconciled_server<0 ||
      v.reconciliation_phase=="" || !AZSimpleBaselineValid(v.engine.controls.baseline,binding) || ArraySize(v.engine.manual)>0)
      return AZFail(error,"simple_state_binding","invalid bound compact state identity or baseline");
   if(StringLen(v.clock.id)>0) { if(!AZSimpleMapValid(v.clock,binding,error)) return false; }
   else if(v.engine.strategy.configured || StringLen(v.engine.feed.map_id)>0 || ArraySize(v.clock.rows)>0 || ArraySize(v.clock.ny_rows)>0)
      return AZFail(error,"simple_state_map","only cold state may omit effective map");
   if(!AZSimpleCalendarValid(v.calendar,v.calendar_checked_utc,binding))
      return AZFail(error,"simple_state_calendar","invalid atomic calendar cache");
   if(v.current_checked_server==0 && (v.current_checked_utc!=0 || v.current_expires_server!=0 || v.current_offset_seconds!=0 ||
      StringLen(v.utc_source_a)>0 || StringLen(v.utc_source_b)>0))
      return AZFail(error,"simple_state_current_clock","partial atomic current clock cache");
   if(v.current_checked_server!=0 && (v.current_checked_utc<=0 || v.current_expires_server<=v.current_checked_server ||
      v.current_offset_seconds< -86400 || v.current_offset_seconds>86400 ||
      v.current_checked_server-v.current_checked_utc!=v.current_offset_seconds || StringLen(v.utc_source_a)==0 || StringLen(v.utc_source_b)==0 || v.utc_source_a==v.utc_source_b))
      return AZFail(error,"simple_state_current_clock","invalid sourced atomic current clock cache");
   if(ArraySize(v.pending_m5)>255 || ArraySize(v.pending_h1)>127 || v.m5_cursor<0 || v.m5_cursor>ArraySize(v.pending_m5) ||
      v.h1_cursor<0 || v.h1_cursor>ArraySize(v.pending_h1) || ArraySize(v.engine.feed.m5)>200 || ArraySize(v.engine.feed.h1)>100 ||
      ArraySize(v.engine.strategy.history)>200 || ArraySize(v.engine.strategy.selected)>2 ||
      ArraySize(v.engine.feed.volume_revisions)>384 || ArraySize(v.engine.feed.volume_fingerprints)>768)
      return AZFail(error,"simple_state_bound","invalid retained history or pending batch cursor/bound");
   for(int frame=0;frame<2;frame++)
   {
      int n=frame==0 ? ArraySize(v.pending_m5) : ArraySize(v.pending_h1);
      long previous=0;
      for(int i=0;i<n;i++)
      {
         AZBar bar; if(frame==0) bar=v.pending_m5[i]; else bar=v.pending_h1[i];
         if(!AZBindingSame(bar.envelope.binding,binding) || bar.id=="" || bar.server_open<previous ||
            bar.server_close<=bar.server_open || (i>0 && bar.server_open==previous))
            return AZFail(error,"simple_state_batch","invalid pending bar binding or ordering");
         previous=bar.server_open;
      }
   }
   if(v.engine.strategy.configured && (!AZBindingSame(v.engine.strategy.spec.envelope.binding,binding) ||
      !AZBindingSame(v.engine.strategy.map.envelope.binding,binding) || v.engine.strategy.spec.tick_size<=0 ||
      v.engine.feed.map_id!=v.engine.strategy.map.id || v.engine.feed.map_version!=v.engine.strategy.map.map_version ||
      v.clock.id!=v.engine.strategy.map.id || v.clock.map_version!=v.engine.strategy.map.map_version))
      return AZFail(error,"simple_state_map","checkpoint strategy/feed mapping or binding mismatch");
   if(v.engine.feed.next_revision_sequence<=v.engine.feed.last_acknowledged_revision || v.engine.feed.last_acknowledged_revision<0 ||
      ArraySize(v.engine.feed.volume_revisions)!=v.engine.feed.next_revision_sequence-v.engine.feed.last_acknowledged_revision-1)
      return AZFail(error,"simple_state_feed","missing pending volume revision evidence");
   for(int i=0;i<ArraySize(v.engine.feed.volume_revisions);i++) if(v.engine.feed.volume_revisions[i].sequence!=v.engine.feed.last_acknowledged_revision+i+1)
      return AZFail(error,"simple_state_feed","invalid volume revision sequence");
   for(int i=0;i<ArraySize(v.engine.intents);i++)
   {
      AZIntent intent=v.engine.intents[i];
      if(intent.id=="" || !AZBindingSame(intent.envelope.binding,binding)) return AZFail(error,"simple_state_intent","invalid intent identity");
      for(int j=0;j<i;j++) if(v.engine.intents[j].id==intent.id) return AZFail(error,"simple_state_intent","duplicate intent identity");
   }
   for(int i=0;i<ArraySize(v.requests);i++)
   {
      AZSimpleRequest request=v.requests[i]; bool matched=false;
      for(int j=0;j<ArraySize(v.engine.intents);j++) if(v.engine.intents[j].id==request.intent_id) matched=true;
      if(!matched || request.request.symbol!=binding.symbol || request.request.magic!=(ulong)StringToInteger(binding.magic) ||
         (request.request.action!=TRADE_ACTION_DEAL && request.request.action!=TRADE_ACTION_SLTP))
         return AZFail(error,"simple_state_request","native request must match an own bound intent");
      for(int j=0;j<i;j++) if(v.requests[j].intent_id==request.intent_id) return AZFail(error,"simple_state_request","duplicate native request");
   }
   for(int i=0;i<ArraySize(v.engine.positions);i++)
   {
      AZPositionState p=v.engine.positions[i];
      if(!AZDecimalID(p.ticket) || !AZBindingSame(p.envelope.binding,binding) ||
         !AZBindingSame(p.setup.envelope.binding,binding) || p.setup_id!=p.setup.id || !AZBEPolicyValid(p.be_policy,binding))
         return AZFail(error,"simple_state_position","invalid own original position identity or BE policy");
      for(int j=0;j<i;j++) if(v.engine.positions[j].ticket==p.ticket) return AZFail(error,"simple_state_position","duplicate position");
   }
   for(int i=0;i<ArraySize(v.engine.consumed_regions);i++)
   {
      AZConsumedRegion region=v.engine.consumed_regions[i];
      if(region.region_id=="" || region.setup_id=="" || region.evidence_id=="" || region.low<=0 || region.high<region.low || region.entered<=0)
         return AZFail(error,"simple_state_region","invalid consumed region");
   }
   if(!AZSimpleAttemptIDsUnique(v.engine.attempts,error)) return false;
   error.code=""; error.message=""; return true;
}
bool AZSimpleWrap(const string tag,const uchar &payload[],uchar &bytes[],AZError &error)
{
   CAZBinaryIO io; string name=tag,digest; int schema=1; uchar copy[]; ArrayCopy(copy,payload);
   if(!AZBinaryDigest(payload,digest) || !io.Text(name) || !io.Int(schema) || !io.Octets(copy,AZ_SIMPLE_MAX_BYTES) ||
      !io.Text(digest) || !io.Bytes(bytes)) return AZFail(error,"simple_encode","compact envelope encoding failed");
   return true;
}
bool AZSimpleUnwrap(const string tag,const uchar &bytes[],uchar &payload[],AZError &error)
{
   CAZBinaryIO io; io.Decode(bytes); string name,digest,actual; int schema=0;
   if(ArraySize(bytes)>AZ_SIMPLE_MAX_BYTES+256 || !io.Text(name) || name!=tag || !io.Int(schema) || schema!=1 ||
      !io.Octets(payload,AZ_SIMPLE_MAX_BYTES) || !io.Text(digest) || !io.End() || !AZBinaryDigest(payload,actual) || digest!=actual)
      return AZFail(error,"simple_corrupt","invalid compact schema, size, checksum or trailing data");
   return true;
}
bool AZSimpleProfileEncode(const AZSimpleProfile &profile,uchar &bytes[],AZError &error)
{
   if(!AZSimpleProfileValid(profile,profile.binding,error)) return false;
   AZSimpleProfile copy=profile; CAZBinaryIO io; uchar payload[];
   if(!AZSimpleProfileCode(io,copy) || !io.Bytes(payload)) return AZFail(error,"simple_profile_encode","profile encoding failed");
   return AZSimpleWrap("az03-simple-profile",payload,bytes,error);
}
bool AZSimpleProfileDecode(const uchar &bytes[],const AZBinding &binding,AZSimpleProfile &profile,AZError &error)
{
   uchar payload[]; if(!AZSimpleUnwrap("az03-simple-profile",bytes,payload,error)) return false;
   AZSimpleProfile candidate; CAZBinaryIO io; io.Decode(payload);
   if(!AZSimpleProfileCode(io,candidate) || !io.End()) return AZFail(error,"simple_corrupt","profile payload partial or trailing");
   if(!AZSimpleProfileValid(candidate,binding,error)) return false;
   profile=candidate; return true;
}
bool AZSimpleStateEncode(const AZSimpleState &state,uchar &bytes[],AZError &error)
{
   if(!AZSimpleStateValid(state,state.binding,error)) return false;
   AZSimpleState copy=state; CAZBinaryIO io; uchar payload[];
   if(!AZSimpleStateCode(io,copy) || !io.Bytes(payload)) return AZFail(error,"simple_state_encode","state encoding failed");
   return AZSimpleWrap("az03-simple-state",payload,bytes,error);
}
bool AZSimpleStateDecode(const uchar &bytes[],const AZBinding &binding,AZSimpleState &state,AZError &error)
{
   uchar payload[]; if(!AZSimpleUnwrap("az03-simple-state",bytes,payload,error)) return false;
   AZSimpleState candidate; CAZBinaryIO io; io.Decode(payload);
   if(!AZSimpleStateCode(io,candidate) || !io.End()) return AZFail(error,"simple_corrupt","state payload partial or trailing");
   if(!AZSimpleStateValid(candidate,binding,error)) return false;
   state=candidate; return true;
}
// The file seam permits real-disk interrupted replacement fixtures. No trading
// or authority override exists here. FileMove same-directory replacement is the
// native MQL atomic rename boundary, after close + flush of the temporary file.
class CAZSimpleFile
{
public:
   virtual bool Write(const string path,const uchar &bytes[])
   {
      int h=FileOpen(path,FILE_BIN|FILE_COMMON|FILE_WRITE); if(h==INVALID_HANDLE) return false;
      bool ok=FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes);
      ResetLastError(); FileFlush(h); if(GetLastError()!=0) ok=false; FileClose(h); return ok;
   }
   virtual bool Replace(const string temporary,const string destination)
   { return FileMove(temporary,FILE_COMMON,destination,FILE_COMMON|FILE_REWRITE); }
   bool Read(const string path,uchar &bytes[])
   {
      int h=FileOpen(path,FILE_BIN|FILE_COMMON|FILE_READ); if(h==INVALID_HANDLE) return false;
      ulong size=FileSize(h); bool ok=size>0 && size<=AZ_SIMPLE_MAX_BYTES+256;
      if(ok) ok=ArrayResize(bytes,(int)size)==(int)size && FileReadArray(h,bytes,0,(int)size)==size;
      FileClose(h); return ok;
   }
};
class CAZSimpleStore
{
private:
   string m_root,m_directory,m_digest; AZBinding m_binding;
   int m_lock,m_legacy; bool m_loaded,m_poisoned; long m_generation;
   CAZSimpleFile m_native; CAZSimpleFile *m_file;
   bool Held() { return m_lock!=INVALID_HANDLE && m_legacy!=INVALID_HANDLE; }
public:
   CAZSimpleStore(CAZSimpleFile *file=NULL)
   { m_root="AZ03-Native/"; m_lock=INVALID_HANDLE; m_legacy=INVALID_HANDLE; m_loaded=false; m_poisoned=false;
      m_generation=0; m_file=file==NULL ? GetPointer(m_native) : file; }
   ~CAZSimpleStore() { Release(); }
   bool SetRoot(const string root,AZError &error)
   {
      if(Held()) return AZFail(error,"simple_owner","cannot change namespace while held");
      // Full root validation is performed by AZStorageDirectory with binding.
      m_root=root; return true;
   }
   string Directory() { return m_directory; }
   bool Acquire(const AZBinding &binding,AZError &error)
   {
      if(Held()) return AZFail(error,"simple_owner","store already owns a binding");
      string legacy; if(!AZStorageDirectory(m_root,binding,legacy,error)) return false;
      // No FILE_WRITE: never create or mutate a legacy owner marker. Sharing
      // denied, matching CAZOwnership's exact existing bound file identity.
      if(!FileIsExist(legacy+"owner.bin",FILE_COMMON))
         return AZFail(error,"simple_legacy_lock_missing","retain the genuine transferred legacy ownership marker");
      m_legacy=FileOpen(legacy+"owner.bin",FILE_BIN|FILE_COMMON|FILE_READ);
      if(m_legacy==INVALID_HANDLE) return AZFail(error,"simple_owner_busy","legacy or Simple owner is active");
      m_directory=legacy+"simple/"; m_lock=FileOpen(m_directory+"owner.lock",FILE_BIN|FILE_COMMON|FILE_READ|FILE_WRITE);
      if(m_lock==INVALID_HANDLE) { FileClose(m_legacy); m_legacy=INVALID_HANDLE; return AZFail(error,"simple_owner_busy","Simple ownership lock unavailable"); }
      m_binding=binding; m_loaded=false; m_poisoned=false; m_generation=0; m_digest="";
      error.code=""; error.message=""; return true;
   }
   bool LoadProfile(const string name,AZSimpleProfile &profile,AZError &error)
   {
      if(!Held() || !AZSimpleLeaf(name)) return AZFail(error,"simple_profile_path","owned binding and safe profile filename required");
      uchar bytes[]; if(!m_file.Read(m_directory+name,bytes)) return AZFail(error,"simple_profile_read","profile missing, unreadable or oversized");
      return AZSimpleProfileDecode(bytes,m_binding,profile,error);
   }
   bool Load(AZSimpleState &state,bool &found,AZError &error)
   {
      found=false; if(!Held()) return AZFail(error,"simple_owner","load requires exclusive ownership");
      string path=m_directory+"state.bin"; found=FileIsExist(path,FILE_COMMON);
      if(!found)
      {
         // A prior committed tip disappearing within a session is corruption.
         if(m_generation>0) { m_poisoned=true; return AZFail(error,"simple_generation","committed state disappeared"); }
         AZSimpleState fresh; fresh.binding=m_binding; fresh.engine.envelope.binding=m_binding; state=fresh;
         m_loaded=true; m_digest=""; error.code=""; error.message=""; return true;
      }
      uchar bytes[]; AZSimpleState candidate; string digest;
      if(!m_file.Read(path,bytes) || !AZSimpleStateDecode(bytes,m_binding,candidate,error) ||
         !AZBinaryDigest(bytes,digest) || candidate.generation<1 || candidate.generation<m_generation)
      { m_loaded=false; m_poisoned=true; return AZFail(error,"simple_corrupt","committed state corrupt or rolled back; evidence retained"); }
      if(candidate.generation==m_generation && m_digest!="" && digest!=m_digest)
      { m_poisoned=true; return AZFail(error,"simple_generation","same generation changed contents"); }
      m_generation=candidate.generation; m_digest=digest; state=candidate; m_loaded=true;
      error.code=""; error.message=""; return true;
   }
   bool Save(AZSimpleState &state,AZError &error)
   {
      if(!Held() || !m_loaded || m_poisoned || state.generation!=m_generation || m_generation==LONG_MAX)
         return AZFail(error,"simple_generation","save requires loaded intact current generation and exclusive ownership");
      // Verify the committed tip has not changed since Load, before replacing.
      string path=m_directory+"state.bin"; uchar prior[]; string prior_digest;
      if(m_generation>0 && (!m_file.Read(path,prior) || !AZBinaryDigest(prior,prior_digest) || prior_digest!=m_digest))
      { m_poisoned=true; return AZFail(error,"simple_generation","committed tip changed outside this store"); }
      if(m_generation==0 && FileIsExist(path,FILE_COMMON))
      { m_poisoned=true; return AZFail(error,"simple_generation","unexpected committed state appeared"); }
      AZSimpleState candidate=state; candidate.generation=m_generation+1; uchar bytes[]; string digest;
      if(!AZBindingSame(candidate.binding,m_binding)) return AZFail(error,"simple_state_binding","save state belongs to another binding");
      if(!AZSimpleStateEncode(candidate,bytes,error) || !AZBinaryDigest(bytes,digest)) return false;
      string temporary=m_directory+"state.next";
      if(!m_file.Write(temporary,bytes) || !m_file.Replace(temporary,path))
      { m_loaded=false; return AZFail(error,"simple_commit","replacement failed; reload last committed state before any external side effect"); }
      m_generation=candidate.generation; m_digest=digest; state.generation=m_generation;
      error.code=""; error.message=""; return true;
   }
   void Release()
   {
      if(m_lock!=INVALID_HANDLE) FileClose(m_lock); if(m_legacy!=INVALID_HANDLE) FileClose(m_legacy);
      m_lock=INVALID_HANDLE; m_legacy=INVALID_HANDLE; m_loaded=false;
   }
};
#endif

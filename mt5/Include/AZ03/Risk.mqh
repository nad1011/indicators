#ifndef AZ03_RISK_MQH
#define AZ03_RISK_MQH
#include "Broker.mqh"
#include "Readiness.mqh"
#include "Regions.mqh"
bool AZPlanDigest(const AZPlan &plan,string &digest)
{
   AZPlan p=plan; CAZBinaryIO io;
   if(!AZEncodeBinding(io,p.envelope.binding) || !io.Text(p.id) || !io.Text(p.setup_id) || !io.Text(p.quote_id) || !io.Text(p.direction) ||
      !io.Double(p.entry) || !io.Double(p.stop) || !io.Double(p.target) || !io.Double(p.lots) || !io.Double(p.planned_price_loss) ||
      !io.Text(p.snapshot_id) || !io.Text(p.economics_id) || !io.Long(p.server_epoch) || !io.Double(p.cost_reserve) ||
      !io.Double(p.required_margin) || !AZStateCodeAZSetup(io,p.setup) || !AZEncodeBinding(io,p.costs.envelope.binding) ||
      !io.Double(p.costs.spread) || !io.Bool(p.costs.commission.present) || !io.Double(p.costs.commission.value) ||
      !io.Bool(p.costs.slippage.present) || !io.Double(p.costs.slippage.value) || !io.Bool(p.costs.financing.present) ||
      !io.Double(p.costs.financing.value) || !io.Bool(p.costs.proxy) || !io.Text(p.costs.economics_id) ||
      !io.Long(p.costs.valid_from) || !io.Long(p.costs.valid_until)) return false;
   uchar bytes[]; return io.Bytes(bytes) && AZBinaryDigest(bytes,digest);
}
bool AZSize(const AZSetup &setup,const AZQuote &quote,const AZCosts &costs,IAZBroker &broker,AZPlan &plan,AZError &error)
{
   AZPlan empty; plan=empty; AZAccountSnapshot account;
   if(!broker.Snapshot(account,error) || !AZEntrySnapshotValid(account,error)) return false;
   AZQuote current;
   if(!broker.Quote(setup.envelope.binding.symbol,current,error)) return false;
   if(current.id!=quote.id || current.bid!=quote.bid || current.ask!=quote.ask || current.server_epoch!=quote.server_epoch)
      return AZFail(error,"size_quote_changed","fresh native quote changed; reacquire coherent snapshot and plan");
   int index=AZEconomicsIndex(account,setup.envelope.binding.symbol),type=AZOrderType(setup.direction);
   if(index<0 || type<0 || !AZBindingSame(setup.envelope.binding,account.envelope.binding) ||
      !AZBindingSame(quote.envelope.binding,account.envelope.binding) || !AZQuoteValid(quote,setup.envelope.binding.symbol,account.server_epoch) ||
      quote.id!=account.quote.id || quote.bid!=account.quote.bid || quote.ask!=account.quote.ask || quote.server_epoch!=account.quote.server_epoch)
      return AZFail(error,"size_binding","coherent native quote/account and explicit direction required");
   AZExecutionEconomics e=account.economics[index];
   if(!AZEconomicsValid(e,account.server_epoch) || !AZBindingSame(costs.envelope.binding,account.envelope.binding) ||
      costs.proxy || costs.economics_id!=e.id || costs.valid_from!=e.valid_from || costs.valid_until!=e.valid_until ||
      !costs.commission.present || !costs.slippage.present || !costs.financing.present ||
      costs.commission.value!=e.commission_per_lot || costs.slippage.value!=e.deviation_per_lot || costs.financing.value!=e.future_swap_per_lot ||
      !AZNonnegative(costs.spread) || MathAbs(costs.spread-quote.spread)>1e-7)
      return AZFail(error,"size_economics","current evidenced native economics and separate cost policy required");
   bool buy=type==ORDER_TYPE_BUY; double entry=buy ? quote.ask : quote.bid;
   if(!AZPositive(setup.stop) || !AZPositive(setup.atr) || (buy ? setup.stop>=entry : setup.stop<=entry))
      return AZFail(error,"size_stop","original protective stop must remain beyond executable entry");
   double probe=0; if(!broker.CalcProfit(type,e.symbol,e.spec.volume_min,entry,setup.stop,probe,error)) return false;
   if(!MathIsValidNumber(probe) || probe>=0) return AZFail(error,"size_conversion","native stop conversion must be a strictly negative USD loss");
   double per_lot=-probe/e.spec.volume_min,upper=e.spec.volume_max;
   if(e.volume_limit>0)
   {
      double used=0; for(int i=0;i<ArraySize(account.positions);i++)
         if(account.positions[i].symbol==e.symbol && account.positions[i].direction==setup.direction) used+=account.positions[i].lots;
      upper=MathMin(upper,e.volume_limit-used);
   }
   double raw=MathMin(100.0/per_lot,upper),lots=NormalizeDouble(MathFloor((raw+1e-10)/e.spec.volume_step)*e.spec.volume_step,8);
   if(!AZPositive(lots) || lots<e.spec.volume_min-1e-9 || lots>upper+1e-9)
      return AZFail(error,"size_minimum","minimum native lot would exceed 100USD price risk or volume headroom");
   double profit=0,margin=0;
   if(!broker.CalcProfit(type,e.symbol,lots,entry,setup.stop,profit,error) || !broker.CalcMargin(type,e.symbol,lots,entry,margin,error)) return false;
   if(!MathIsValidNumber(profit) || profit>=0 || -profit>100.00000001 || !AZNonnegative(margin))
      return AZFail(error,"size_native_recheck","floored native lot exceeds price risk or has invalid native margin");
   AZPlan result; result.envelope.binding=setup.envelope.binding; result.id=setup.id+":"+quote.id+":"+account.id;
   result.setup=setup; result.setup_id=setup.id; result.quote_id=quote.id; result.direction=setup.direction;
   result.snapshot_id=account.id; result.economics_id=e.id; result.server_epoch=account.server_epoch;
   result.entry=entry; result.stop=setup.stop; result.lots=lots; result.planned_price_loss=-profit;
   result.required_margin=margin; result.costs=costs; result.cost_reserve=lots*AZFutureCosts(e);
   double target=entry+(buy ? 1 : -1)*2.25*MathAbs(entry-setup.stop);
   result.target=NormalizeDouble((buy ? MathCeil(target/e.spec.tick_size-1e-9) : MathFloor(target/e.spec.tick_size+1e-9))*e.spec.tick_size,e.spec.digits);
   if(!AZPlanDigest(result,result.proof_digest)) return AZFail(error,"size_plan_digest","cannot freeze sized native plan");
   plan=result; error.code=""; error.message=""; return true;
}
bool AZAdmission(const AZPlan &plan,const AZAccountSnapshot &snapshot,const AZState &state,const AZReadiness &readiness,string &reasons[])
{
   if(!AZReadinessComponents(snapshot,state,readiness,reasons)) return false;
   if(readiness.observe) return AZReadinessDeny(reasons,"observe_mode");
   if(StringLen(readiness.id)==0 || readiness.id!="readiness-"+snapshot.content_digest+"-"+readiness.state_digest)
      return AZReadinessDeny(reasons,"readiness_not_prepared");
   AZError entry_error; if(!AZEntrySnapshotValid(snapshot,entry_error)) return AZReadinessDeny(reasons,entry_error.code);
   AZDailyLimit daily=readiness.daily;
   if(!AZBindingSame(daily.envelope.binding,snapshot.envelope.binding) || StringLen(daily.id)==0 || StringLen(daily.history_id)==0 || StringLen(daily.ledger_digest)!=64 ||
      daily.snapshot_id!=snapshot.id || daily.day!=snapshot.day || daily.boundary_server!=AZServerMidnight(snapshot.server_epoch) ||
      daily.valid_until_server!=daily.boundary_server+86400 || snapshot.server_epoch>=daily.valid_until_server ||
      daily.daily_fraction!=0.03 || daily.total_floor!=90000 || daily.operational_buffer!=200 ||
      !AZPositive(daily.starting_equity) || !AZPositive(daily.starting_balance) ||
      MathAbs(daily.loss_floor-0.97*MathMax(daily.starting_balance,daily.starting_equity))>1e-7)
      return AZReadinessDeny(reasons,"daily_baseline_missing_or_expired");
   string plan_digest; if(!AZPlanDigest(plan,plan_digest) || StringLen(plan.proof_digest)!=64 || plan.proof_digest!=plan_digest)
      return AZReadinessDeny(reasons,"plan_mutated");
   int index=AZEconomicsIndex(snapshot,plan.envelope.binding.symbol);
   if(index<0 || !AZBindingSame(plan.envelope.binding,snapshot.envelope.binding) || !AZBindingSame(plan.setup.envelope.binding,snapshot.envelope.binding) ||
      StringLen(plan.id)==0 || plan.setup_id!=plan.setup.id || plan.snapshot_id!=snapshot.id || plan.quote_id!=snapshot.quote.id ||
      plan.server_epoch!=snapshot.server_epoch || !AZPositive(plan.lots) || !AZPositive(plan.planned_price_loss) || plan.planned_price_loss>100.00000001 ||
      !AZNonnegative(plan.cost_reserve) || !AZNonnegative(plan.required_margin) || plan.stop!=plan.setup.stop || plan.direction!=plan.setup.direction)
      return AZReadinessDeny(reasons,"plan_binding_or_risk_invalid");
   AZExecutionEconomics e=snapshot.economics[index];
   if(!AZEconomicsValid(e,snapshot.server_epoch) || plan.economics_id!=e.id || plan.costs.economics_id!=e.id ||
      MathAbs(plan.cost_reserve-plan.lots*AZFutureCosts(e))>1e-7)
      return AZReadinessDeny(reasons,"current_economics_changed");
   long source=AZH1Epoch(plan.setup.inversion_time);
   datetime mapped=0; AZError error;
   if(!AZMapTime(snapshot.server_epoch,readiness.clock,mapped,error) || source<=0 || (long)mapped<source || (long)mapped-source>15)
      return AZReadinessDeny(reasons,"entry_source_window_expired");
   string region; if(!AZRegionCheck(plan.setup,state,region)) return AZReadinessDeny(reasons,region);
   if(ArraySize(snapshot.orders)>0) return AZReadinessDeny(reasons,"pending_orders_unknown_risk");
   double remaining=0,future=0,margins=0;
   for(int i=0;i<ArraySize(snapshot.positions);i++)
   {
      AZBrokerPosition p=snapshot.positions[i]; int economics=AZEconomicsIndex(snapshot,p.symbol);
      if(economics<0 || !AZEconomicsValid(snapshot.economics[economics],snapshot.server_epoch) ||
         p.economics_id!=snapshot.economics[economics].id || !AZDecimalID(p.ticket) || !AZDecimalID(p.identifier) || !AZDecimalID(p.magic) ||
         AZOrderType(p.direction)<0 || !AZPositive(p.lots) || !AZPositive(p.stop) || !AZPositive(p.entry) ||
         !AZQuoteValid(p.quote,p.symbol,snapshot.server_epoch) || !AZNonnegative(p.remaining_price_loss) ||
         !AZNonnegative(p.future_cost_reserve) || !AZNonnegative(p.margin) ||
         (p.direction=="long" ? p.stop>=p.quote.bid : p.stop<=p.quote.ask) ||
         MathAbs(p.future_cost_reserve-p.lots*AZFutureCosts(snapshot.economics[economics]))>1e-7)
         return AZReadinessDeny(reasons,"unknown_unprotected_or_unsupported_exposure");
      for(int j=0;j<i;j++) if(snapshot.positions[j].ticket==p.ticket || snapshot.positions[j].identifier==p.identifier)
         return AZReadinessDeny(reasons,"duplicate_native_position");
      remaining+=p.remaining_price_loss; future+=p.future_cost_reserve; margins+=p.margin;
      // Accrued POSITION_SWAP is already in account equity; reserve only future costs.
   }
   double conservative=MathMin(snapshot.balance,snapshot.equity),required=remaining+future+plan.planned_price_loss+plan.cost_reserve;
   double floor=MathMax(daily.total_floor,daily.loss_floor)+daily.operational_buffer;
   if(conservative-required<floor-1e-8) return AZReadinessDeny(reasons,"aggregate_daily_or_total_floor");
   double existing_margin=MathMax(snapshot.margin,margins),projected=existing_margin+plan.required_margin;
   if(conservative-required-projected<daily.operational_buffer-1e-8 ||
      MathMin(snapshot.free_margin,conservative-existing_margin)<plan.required_margin+required+daily.operational_buffer-1e-8)
      return AZReadinessDeny(reasons,"aggregate_margin_headroom");
   return true;
}
#endif

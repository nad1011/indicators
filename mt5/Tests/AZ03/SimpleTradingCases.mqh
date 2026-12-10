#ifndef AZ03_SIMPLE_TRADING_CASES_MQH
#define AZ03_SIMPLE_TRADING_CASES_MQH
#include "RiskCases.mqh"
#include "Simple/Trading.mqh"
// Only execution I/O is substituted. Sizing, ledger, admission, management and
// durable checkpoint operations are the production implementations.
class CAZSimpleTradingFixtureBroker : public CAZFakeBroker
{
public:
   int sends,checks,check_advance; bool unknown,deny_check,durable,change_quote,no_order_send,generic_zero; string home; MqlTradeRequest sent;
   CAZSimpleTradingFixtureBroker() { sends=0; checks=0; check_advance=0; unknown=true; deny_check=false;
      durable=false; change_quote=false; no_order_send=false; generic_zero=false; ZeroMemory(sent); }
   virtual bool Check(const MqlTradeRequest &r,MqlTradeCheckResult &v,AZError &e)
   {
      checks++; ZeroMemory(v); v.retcode=deny_check ? TRADE_RETCODE_INVALID_STOPS : TRADE_RETCODE_DONE;
      if(change_quote) { account.quote.bid+=.01; account.quote.ask+=.01; account.quote.id+="changed"; }
      if(check_advance>0)
      {
         account.server_epoch+=check_advance; account.quote.server_epoch=account.server_epoch;
         account.observed_msc=(long)GetTickCount64(); history.until_server=account.server_epoch;
         for(int i=0;i<ArraySize(account.positions);i++) account.positions[i].quote=account.quote;
         AZHistoryDigest(history,history.ledger_digest);
      }
      if(change_quote || check_advance>0) AZSealSnapshot(account,e);
      return !deny_check;
   }
   virtual bool Send(const MqlTradeRequest &r,MqlTradeResult &v,AZError &e)
   {
      ZeroMemory(v);
      if(no_order_send) return AZFail(e,"simple_native_no_order_send","explicit adapter refusal before OrderSend");
      sends++; sent=r; durable=false;
      CAZSimpleFile file; uchar bytes[]; AZSimpleState disk; AZError read_error;
      if(file.Read(home+"state.bin",bytes) && AZSimpleStateDecode(bytes,account.envelope.binding,disk,read_error))
         for(int i=0;i<ArraySize(disk.requests);i++) if(disk.requests[i].request.comment==r.comment)
         {
            AZSimpleRequest left=disk.requests[i],right=left; right.request=r;
            CAZBinaryIO a,b; uchar x[],y[]; string first,second;
            if(AZSimpleRequestCode(a,left) && AZSimpleRequestCode(b,right) && a.Bytes(x) && b.Bytes(y) &&
               AZBinaryDigest(x,first) && AZBinaryDigest(y,second) && first==second)
               for(int j=0;j<ArraySize(disk.engine.intents);j++) if(disk.engine.intents[j].id==left.intent_id &&
                  disk.engine.intents[j].status=="unknown") durable=true;
         }
      v.retcode=generic_zero ? 0 : (unknown ? TRADE_RETCODE_TIMEOUT : TRADE_RETCODE_DONE_PARTIAL); return !unknown;
   }
};
// These fixtures use the fake broker's explicit USD conversion and margin,
// plus the same current cost policy as the raw snapshot they supply.
void AZSimpleTradingFixtureValue(const CAZSimpleTradingFixtureBroker &b,AZBrokerPosition &live)
{
   double liquidation=live.direction=="long" ? live.quote.bid : live.quote.ask;
   live.remaining_price_loss=(liquidation-live.stop)*live.lots*b.dollars_per_point*(live.direction=="long" ? 1 : -1);
   live.margin=live.lots*b.margin_per_lot; live.economics_id=b.account.economics[0].id;
   live.future_cost_reserve=live.lots*AZFutureCosts(b.account.economics[0]); live.valuation_ready=true;
}
class CAZSimpleTradingFaultFile : public CAZSimpleFile
{
public:
   bool fail;
   CAZSimpleTradingFaultFile() { fail=false; }
   virtual bool Replace(const string a,const string b) { return !fail && CAZSimpleFile::Replace(a,b); }
};
void AZSimpleTradingFixture(CAZSimpleTradingFixtureBroker &b,AZSimpleProfile &p,AZSimpleState &s,AZSetup &setup)
{
   AZState core; AZCosts costs; AZReadiness unused; AZDailyEvidence day;
   AZRiskFixture(b,core,setup,costs,unused,day);
   p.binding=b.account.envelope.binding; p.id="trading-fixture"; p.version="1";
   p.source_id="fixture"; p.source_digest="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
   p.created_utc=b.account.server_epoch-86400; p.expires_utc=b.account.server_epoch+86400;
   p.spec=b.account.economics[0].spec; ArrayResize(p.economics,ArraySize(b.account.economics));
   for(int i=0;i<ArraySize(p.economics);i++) p.economics[i]=b.account.economics[i];
   p.clock=unused.clock; p.anchor=b.history; p.anchor.until_server=p.anchor.from_server;
   AZHistoryDigest(p.anchor,p.anchor.ledger_digest);
   p.be_policy.binding=p.binding; p.be_policy.id="original-reserve"; p.be_policy.source_id="fixture";
   p.be_policy.version="1"; p.be_policy.reserve_per_lot.present=true; p.be_policy.reserve_per_lot.value=0;
   p.calendar=unused.calendar; p.calendar.source_id=AZ03_CALENDAR_URL;
   p.calendar_checked_utc=b.account.server_epoch-7200;
   p.current_checked_server=b.account.server_epoch; p.current_checked_utc=b.account.server_epoch-7200;
   p.current_expires_server=b.account.server_epoch+600; p.current_offset_seconds=7200;
   p.utc_source_a="cloudflare_trace"; p.utc_source_b="google_generate_204";
   AZSimpleState empty; s=empty; s.binding=p.binding; s.profile_id=p.id; s.profile_version=p.version;
   s.engine.envelope.binding=p.binding; s.clock=p.clock; s.calendar=p.calendar;
   s.calendar_checked_utc=p.calendar_checked_utc; s.current_checked_server=p.current_checked_server;
   s.current_checked_utc=p.current_checked_utc; s.current_expires_server=p.current_expires_server;
   s.current_offset_seconds=7200; s.utc_source_a=p.utc_source_a; s.utc_source_b=p.utc_source_b;
   s.startup_cutoff=b.account.server_epoch-1;
}
bool AZSimpleTradingDisk(CAZSimpleStore &store,AZSimpleState &s,AZError &e)
{
   bool found=false; AZSimpleState loaded;
   return store.SetRoot("AZ03-T/"+AZ03_RUN_NONCE+"/",e) && store.Acquire(s.binding,e) &&
      store.Load(loaded,found,e) && !found && store.Save(s,e);
}
void AZSimpleTradingReviewBinding(CAZSimpleTradingFixtureBroker &b,AZSimpleProfile &p,AZSimpleState &s,AZSetup &setup,const string magic)
{
   AZSimpleTradingFixture(b,p,s,setup); s.binding.magic=magic; p.binding=s.binding;
   p.spec.envelope.binding=s.binding; p.clock.envelope.binding=s.binding; p.anchor.envelope.binding=s.binding;
   p.economics[0].spec.envelope.binding=s.binding; p.be_policy.binding=s.binding; p.calendar.binding=s.binding;
   s.engine.envelope.binding=s.binding; s.clock=p.clock; s.calendar=p.calendar; setup.envelope.binding=s.binding;
   b.account.envelope.binding=s.binding; b.account.quote.envelope.binding=s.binding;
   b.account.economics[0].spec.envelope.binding=s.binding; b.history.envelope.binding=s.binding;
   AZError e; AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
   p.anchor=b.history; p.anchor.until_server=p.anchor.from_server; AZHistoryDigest(p.anchor,p.anchor.ledger_digest);
}
void AZSimpleTradingReviewFill(CAZSimpleTradingFixtureBroker &b,const AZSimpleProfile &p,AZSimpleState &s,const AZSetup &setup,const bool slipped,const bool partial)
{
   AZError e; AZCosts costs; AZPlan plan; AZSimpleCosts(b.account,s.binding.symbol,costs,e);
   AZSizeFromSnapshot(setup,b.account.quote,costs,b.account,b,plan,e);
   AZIntent intent; intent.id="E3review"; intent.envelope.binding=s.binding; intent.action="entry"; intent.status="unknown";
   intent.plan=plan; intent.plan_id=plan.id; intent.setup_id=setup.id; intent.created_server=b.account.server_epoch; intent.be_policy=p.be_policy;
   ArrayResize(s.engine.intents,1); s.engine.intents[0]=intent;
   AZSimpleRequest frozen; frozen.intent_id=intent.id; frozen.request.action=TRADE_ACTION_DEAL;
   frozen.request.comment=intent.id; frozen.request.symbol=s.binding.symbol; frozen.request.magic=(ulong)StringToInteger(s.binding.magic);
   frozen.request.type=ORDER_TYPE_BUY; frozen.request.type_filling=ORDER_FILLING_FOK;
   frozen.request.volume=plan.lots; frozen.request.price=plan.entry; frozen.request.sl=plan.stop; frozen.request.tp=plan.target;
   ArrayResize(s.requests,1); s.requests[0]=frozen;
   AZHistoryOrder order; order.ticket="880"; order.position_id="879"; order.symbol=s.binding.symbol; order.magic=s.binding.magic;
   order.comment=intent.id; order.direction="long"; order.created_server=intent.created_server;
   order.initial_lots=plan.lots; order.remaining_lots=partial ? plan.lots/2 : 0;
   order.stop=plan.stop; order.target=plan.target; order.status=partial ? "partial" : "filled";
   ArrayResize(b.history.orders,1); b.history.orders[0]=order;
   AZCashDeal deal; deal.id="881"; deal.order_id=order.ticket; deal.position_id=order.position_id;
   deal.symbol=s.binding.symbol; deal.magic=s.binding.magic; deal.kind="open"; deal.direction="long";
   deal.server_epoch=intent.created_server; deal.server_msc=deal.server_epoch*1000;
   deal.lots=plan.lots-order.remaining_lots; deal.price=slipped ? 1001 : 1000;
   ArrayResize(b.history.deals,1); b.history.deals[0]=deal;
   AZBrokerPosition live; live.ticket="882"; live.identifier=order.position_id; live.symbol=s.binding.symbol; live.magic=s.binding.magic;
   live.direction="long"; live.entry=deal.price; live.stop=plan.stop; live.target=plan.target; live.lots=deal.lots;
   live.opened_server=deal.server_epoch; live.spec=p.spec; live.spec_ready=true; live.quote=b.account.quote; live.quote_ready=true;
   AZSimpleTradingFixtureValue(b,live);
   ArrayResize(b.account.positions,1); b.account.positions[0]=live;
   AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
}
void AZSimpleTradingReviewBars(CAZSimpleTradingFixtureBroker &b,AZSimpleState &s,AZBar &bars[])
{
   ArrayResize(bars,7); long now=b.account.server_epoch;
   for(int i=0;i<7;i++) { AZBar bar; bar.id="review-be-"+IntegerToString(now)+"-"+IntegerToString(i); bar.timeframe="M5";
      bar.server_close=now-(6-i)*300; bar.server_open=bar.server_close-300;
      bar.open=1058; bar.high=1060; bar.low=1055; bar.close=1059; bars[i]=bar; }
   bars[6].high=1061; bars[6].open=1060; bars[6].close=1058;
   s.engine.positions[0].prior_above_one=true; s.engine.positions[0].managed_close=0;
   b.account.quote.bid=1058; b.account.quote.ask=1059;
   for(int i=0;i<ArraySize(b.account.positions);i++) b.account.positions[i].quote=b.account.quote;
   AZError e; AZSealSnapshot(b.account,e);
}
void AZSimpleTradingReviewCases()
{
   // Removing the local-abort cancellation must fail these real reload checks.
   for(int mode=0;mode<3;mode++)
   {
      CAZSimpleTradingFixtureBroker b; AZSimpleProfile p; AZSimpleState s,disk; AZSetup setup; AZError e; bool found=false;
      AZSimpleTradingReviewBinding(b,p,s,setup,IntegerToString(93120+mode)); CAZSimpleStore store; CAZSimpleTrading trading;
      bool ready=AZSimpleTradingDisk(store,s,e) && trading.Configure(p,GetPointer(b),GetPointer(store),e) && trading.Reconcile(s,e);
      b.home=store.Directory(); b.change_quote=mode==0; b.no_order_send=mode==1; b.generic_zero=mode==2;
      bool refused=!trading.Consider(setup,true,s,e);
      AZAssert(ready && refused && b.sends==(mode==2 ? 1 : 0) && ArraySize(s.engine.intents)==1 &&
         s.engine.intents[0].status==(mode==2 ? "unknown" : "cancelled") &&
         ArraySize(s.requests)==1 && ArraySize(s.engine.attempts)==1,
         mode==0 ? "simple_changed_final_snapshot_durably_cancelled" :
         (mode==1 ? "simple_explicit_native_no_order_send_durably_cancelled" : "simple_generic_false_zero_result_stays_unknown"));
      b.change_quote=false; b.no_order_send=false; store.Release(); CAZSimpleTrading restarted; string reason;
      bool reloaded=store.Acquire(s.binding,e) && store.Load(disk,found,e) && found; s=disk;
      bool configured=reloaded && restarted.Configure(p,GetPointer(b),GetPointer(store),e);
      bool reconciled=restarted.Reconcile(s,e),entry_ready=restarted.EntryReady(s,reason);
      AZAssert(configured && s.engine.intents[0].status==(mode==2 ? "unknown" : "cancelled") &&
         reconciled==(mode!=2) && entry_ready==(mode!=2) && !restarted.Consider(setup,true,s,e) && b.sends==(mode==2 ? 1 : 0),
         mode==0 ? "simple_changed_snapshot_restart_zero_resend_entry_eligible" :
         (mode==1 ? "simple_native_no_send_restart_zero_resend_entry_eligible" : "simple_generic_unknown_zero_result_restart_never_resends"));
      store.Release();
   }
   {
      CAZSimpleTradingFixtureBroker b; AZSimpleProfile p; AZSimpleState s,disk; AZSetup setup; AZError e; AZBar bars[]; bool found=false;
      AZSimpleTradingReviewBinding(b,p,s,setup,"93112"); AZSimpleTradingReviewFill(b,p,s,setup,false,false);
      CAZSimpleStore store; CAZSimpleTrading trading;
      bool ready=AZSimpleTradingDisk(store,s,e) && trading.Configure(p,GetPointer(b),GetPointer(store),e) && trading.Reconcile(s,e);
      b.home=store.Directory(); AZSimpleTradingReviewBars(b,s,bars); b.check_advance=16;
      AZAssert(ready && !trading.Protect(bars,s,e) && b.sends==0 && s.engine.intents[1].status=="cancelled" &&
         e.code=="simple_be_signal_expired","simple_expired_be_source_durably_cancelled");
      b.check_advance=0; store.Release(); CAZSimpleTrading restarted;
      bool reloaded=store.Acquire(s.binding,e) && store.Load(disk,found,e) && found; s=disk;
      AZAssert(reloaded && restarted.Configure(p,GetPointer(b),GetPointer(store),e) && restarted.Reconcile(s,e) &&
         restarted.Protect(bars,s,e) && b.sends==0,"simple_expired_be_restart_zero_resend");
      b.account.server_epoch+=284; b.account.quote.server_epoch=b.account.server_epoch; b.history.until_server=b.account.server_epoch;
      AZBar newest=bars[6]; for(int i=0;i<6;i++) bars[i]=bars[i+1];
      newest.id+="-successor"; newest.server_open+=300; newest.server_close+=300;
      newest.open=1061; newest.high=1062; bars[6]=newest;
      b.account.positions[0].quote=b.account.quote; AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
      AZAssert(!restarted.Protect(bars,s,e) && b.sends==1 && b.sent.action==TRADE_ACTION_SLTP && b.durable,
         "simple_cancelled_stale_be_allows_new_genuine_reversal");
      store.Release();
   }
   for(int mode=0;mode<2;mode++)
   {
      CAZSimpleTradingFixtureBroker b; AZSimpleProfile p; AZSimpleState s,disk; AZSetup setup; AZError e; AZBar bars[]; bool found=false;
      AZSimpleTradingReviewBinding(b,p,s,setup,IntegerToString(93123+mode)); AZSimpleTradingReviewFill(b,p,s,setup,false,mode==1);
      CAZSimpleStore store; CAZSimpleTrading trading;
      bool ready=AZSimpleTradingDisk(store,s,e) && trading.Configure(p,GetPointer(b),GetPointer(store),e);
      trading.Reconcile(s,e); ready=ready && ArraySize(s.engine.positions)==1;
      b.home=store.Directory(); AZSimpleTradingReviewBars(b,s,bars); trading.Protect(bars,s,e);
      ArrayResize(b.account.positions,0); AZSealSnapshot(b.account,e);
      AZAssert(ready && b.sends==1 && !trading.Reconcile(s,e) && s.engine.intents[1].status=="unknown",
         "simple_unknown_amendment_absence_without_close_stays_unknown");
      AZCashDeal close=b.history.deals[0]; close.id="883"; close.kind="close"; close.direction="short";
      close.order_id="884"; close.server_msc++; ArrayResize(b.history.deals,2); b.history.deals[1]=close;
      AZHistoryDigest(b.history,b.history.ledger_digest); b.history.complete=false;
      AZAssert(!trading.Reconcile(s,e) && s.engine.intents[1].status=="unknown",
         "simple_unknown_amendment_incomplete_close_history_stays_unknown");
      b.history.complete=true; AZHistoryDigest(b.history,b.history.ledger_digest);
      // Incomplete broker evidence is not upgraded to complete by caller.
      if(mode==1)
      {
         AZAssert(!trading.Reconcile(s,e) && s.engine.intents[1].status=="unknown",
            "simple_closed_partial_residual_uncertainty_keeps_amendment_unknown");
         b.history.orders[0].status="cancelled"; AZHistoryDigest(b.history,b.history.ledger_digest);
      }
      bool resolved=trading.Reconcile(s,e); string reason;
      AZAssert(resolved && ArraySize(s.engine.positions)==0 && s.engine.intents[1].status=="cancelled" &&
         trading.EntryReady(s,reason) && b.sends==1,"simple_unknown_amendment_proved_full_exit_superseded");
      store.Release(); CAZSimpleTrading restarted;
      bool reloaded=store.Acquire(s.binding,e) && store.Load(disk,found,e) && found; s=disk;
      AZAssert(reloaded && restarted.Configure(p,GetPointer(b),GetPointer(store),e) && restarted.Reconcile(s,e) &&
         restarted.EntryReady(s,reason) && !restarted.Consider(setup,true,s,e) && b.sends==1,
         "simple_closed_unknown_amendment_restart_zero_resend_entry_eligible");
      store.Release();
   }
   for(int mode=0;mode<2;mode++)
   {
      CAZSimpleTradingFixtureBroker b; AZSimpleProfile p; AZSimpleState s; AZSetup setup; AZError e; AZBar bars[];
      AZSimpleTradingReviewBinding(b,p,s,setup,IntegerToString(93114+mode)); AZSimpleTradingReviewFill(b,p,s,setup,true,mode==0);
      if(mode==1) { int at=ArraySize(s.engine.intents); ArrayResize(s.engine.intents,at+1); AZIntent unrelated;
         unrelated.envelope.binding=s.binding; unrelated.id="unrelated-unknown"; unrelated.action="entry"; unrelated.status="unknown"; s.engine.intents[at]=unrelated; }
      CAZSimpleStore store; CAZSimpleTrading trading; bool ready=AZSimpleTradingDisk(store,s,e) && trading.Configure(p,GetPointer(b),GetPointer(store),e);
      b.home=store.Directory(); b.no_order_send=true; trading.Reconcile(s,e);
      int correction=ArraySize(s.engine.intents)-1;
      AZAssert(ready && b.sends==0 && s.engine.intents[correction].status=="cancelled",
         "simple_tp_correction_proved_no_send_does_not_poison_ticket");
      b.no_order_send=false; trading.Reconcile(s,e);
      AZAssert(ready && b.sends==1 && b.sent.action==TRADE_ACTION_SLTP && b.sent.position==882 && b.sent.sl==950 &&
         b.sent.tp==1115.75 && b.durable && s.engine.intents[0].status==(mode==0 ? "unknown" : "filled"),
         mode==0 ? "simple_slipped_partial_receives_independent_tp_correction" : "simple_slipped_fill_unrelated_unknown_receives_tp_correction");
      store.Release(); AZSimpleState restored; bool found=false;
      bool reloaded=store.Acquire(s.binding,e) && store.Load(restored,found,e) && found;
      if(reloaded) s=restored;
      AZAssert(reloaded && trading.Configure(p,GetPointer(b),GetPointer(store),e),"simple_independent_unknown_tp_correction_real_restart");
      trading.Reconcile(s,e); AZAssert(b.sends==1,"simple_independent_tp_unknown_never_resends_entry_or_residual");
      b.account.positions[0].target=1115.75; AZSealSnapshot(b.account,e); trading.Reconcile(s,e);
      AZSimpleTradingReviewBars(b,s,bars); trading.Protect(bars,s,e);
      AZAssert(b.sends==2 && b.sent.action==TRADE_ACTION_SLTP && b.sent.position==882 && b.sent.sl==1001 &&
         b.sent.tp==1115.75 && ArraySize(s.engine.consumed_regions)==1 && b.durable,
         mode==0 ? "simple_slipped_partial_confirmed_tp_restores_be" : "simple_unrelated_unknown_confirmed_tp_restores_be");
      store.Release();
   }
}
void AZSimpleTradingCases()
{
   AZError e; CAZSimpleTradingFixtureBroker b; AZSimpleProfile p; AZSimpleState s; AZSetup setup;
   AZSimpleTradingFixture(b,p,s,setup); AZCosts costs; AZSimpleCosts(b.account,setup.envelope.binding.symbol,costs,e);
   AZPlan plan; AZAssert(AZSizeFromSnapshot(setup,b.account.quote,costs,b.account,b,plan,e) &&
      plan.planned_price_loss<=1000 && plan.lots==20 && plan.target==1112.5,"simple_original_1000_risk_tp225");
   setup.stop=949.99;
   AZAssert(AZSizeFromSnapshot(setup,b.account.quote,costs,b.account,b,plan,e) &&
      plan.planned_price_loss<=1000 && plan.lots==19.99,"simple_risk_floors_native_lots");
   AZSimpleTradingFixture(b,p,s,setup); AZSimpleCosts(b.account,p.binding.symbol,costs,e);
   AZSizeFromSnapshot(setup,b.account.quote,costs,b.account,b,plan,e);
   AZSimpleState source_state=s; source_state.startup_cutoff=b.account.server_epoch-60; AZSetup boundary_setup=setup;
   AZUTCText(AZH1Epoch(setup.inversion_time)-15,boundary_setup.inversion_time,e);
   AZAssert(AZSimpleEntrySourceFresh(boundary_setup,source_state,b.account.server_epoch,e),"simple_entry_source_15_seconds_inclusive");
   AZUTCText(AZH1Epoch(setup.inversion_time)+1,boundary_setup.inversion_time,e);
   AZAssert(!AZSimpleEntrySourceFresh(boundary_setup,source_state,b.account.server_epoch,e),"simple_entry_future_source_forbidden");
   AZDailyEvidence baseline; AZDailyLimit daily;
   AZAssert(AZSimpleDaily(b.history,b.account,baseline,baseline,daily,e) && baseline.method=="flat_ledger" &&
      baseline.starting_equity==100000 && daily.loss_floor==97000,"simple_genuine_flat_midnight_recomputed");
   AZBrokerHistory incomplete=b.history; incomplete.complete=false;
   AZAssert(!AZSimpleDaily(incomplete,b.account,baseline,baseline,daily,e),"simple_missing_midnight_blocks_entry");
   AZSimpleDaily(b.history,b.account,baseline,baseline,daily,e);
   b.account.equity=99040;
   AZAssert(AZSimpleAdmission(plan,b.account,s.engine,daily,e),"simple_admission_exact_floor_boundary");
   b.account.equity=99039.99;
   AZAssert(!AZSimpleAdmission(plan,b.account,s.engine,daily,e),"simple_admission_below_floor");
   b.account.equity=100000; b.account.free_margin=4040;
   AZAssert(AZSimpleAdmission(plan,b.account,s.engine,daily,e),"simple_margin_exact_free_headroom");
   b.account.free_margin=4039.99;
   AZAssert(!AZSimpleAdmission(plan,b.account,s.engine,daily,e),"simple_margin_below_free_headroom");
   AZSimpleTradingFixture(b,p,s,setup); AZSimpleDaily(b.history,b.account,baseline,baseline,daily,e);
   ArrayResize(b.account.orders,1); b.account.orders[0].ticket="555"; b.account.orders[0].symbol="FOREIGN";
   AZAssert(!AZSimpleAdmission(plan,b.account,s.engine,daily,e),"simple_foreign_pending_blocks_admission");
   AZAssert(!AZSimpleTradingUnresolved(s) && !AZSimpleAccountFlat(b.account),"simple_network_foreign_pending_not_flat");
   ArrayResize(b.account.orders,0); ArrayResize(b.account.positions,1); b.account.positions[0].symbol="FOREIGN";
   AZAssert(!AZSimpleAdmission(plan,b.account,s.engine,daily,e),"simple_foreign_unknown_risk_blocks");
   AZBrokerPosition foreign; foreign.ticket="600"; foreign.identifier="599"; foreign.magic="0";
   foreign.symbol=p.binding.symbol; foreign.direction="long"; foreign.lots=10; foreign.entry=1000; foreign.stop=950;
   foreign.quote=b.account.quote; foreign.spec=p.spec; foreign.quote_ready=true; foreign.spec_ready=true; foreign.valuation_ready=true;
   foreign.economics_id=b.account.economics[0].id; foreign.remaining_price_loss=500; foreign.future_cost_reserve=420;
   b.account.positions[0]=foreign;
   AZAssert(AZSimpleAdmission(plan,b.account,s.engine,daily,e),"simple_foreign_valued_risk_counted_inside_floor");
   foreign.remaining_price_loss=541; b.account.positions[0]=foreign;
   AZAssert(!AZSimpleAdmission(plan,b.account,s.engine,daily,e),"simple_foreign_valued_risk_exceeds_floor");
   // Genuine exposure at midnight never becomes flat proof merely because
   // current equity is available. Only exact official evidence may supply it.
   foreign.remaining_price_loss=500; foreign.opened_server=AZServerMidnight(b.account.server_epoch)-300;
   b.account.positions[0]=foreign; AZSealSnapshot(b.account,e);
   ArrayResize(b.history.deals,1); AZCashDeal opening; opening.id="601"; opening.kind="open";
   opening.position_id=foreign.identifier; opening.direction=foreign.direction; opening.lots=foreign.lots;
   opening.server_epoch=foreign.opened_server; opening.server_msc=opening.server_epoch*1000;
   b.history.deals[0]=opening; AZHistoryDigest(b.history,b.history.ledger_digest);
   AZDailyEvidence absent,official;
   AZAssert(!AZSimpleDaily(b.history,b.account,absent,baseline,daily,e) && e.code=="daily_evidence",
      "simple_midnight_exposure_cannot_use_current_equity");
   official=baseline; official.envelope.binding=p.binding; official.id="official-observed-day";
   official.verified=true; official.official=true; official.method="the5ers_official"; official.source_id="The5ers";
   official.day=b.account.day; official.boundary_server=AZServerMidnight(b.account.server_epoch);
   official.valid_until_server=official.boundary_server+86400; official.history_id=b.history.id;
   official.ledger_digest=b.history.ledger_digest; official.starting_balance=100000; official.starting_equity=100500;
   official.current_ledger_balance=100000; official.daily_fraction=.03; official.total_floor=90000; official.operational_buffer=200;
   AZAssert(AZSimpleDaily(b.history,b.account,official,baseline,daily,e) && daily.starting_equity==100500,
      "simple_midnight_exact_official_evidence_accepted");
   official.history_id="different-ledger";
   AZAssert(!AZSimpleDaily(b.history,b.account,official,baseline,daily,e),"simple_official_evidence_never_silently_rebound");

   AZSimpleTradingFixture(b,p,s,setup); AZSimpleNativeRules rules;
   rules.permissions=true; rules.session_open=true; rules.filling=SYMBOL_FILLING_FOK;
   rules.trade_mode=SYMBOL_TRADE_MODE_FULL; rules.point=.01; rules.tick=.01; rules.stop_points=10; rules.freeze_points=20;
   rules.volume_min=.01; rules.volume_max=100; rules.volume_step=.01;
   MqlTradeRequest r; ZeroMemory(r); r.action=TRADE_ACTION_DEAL; r.symbol=p.binding.symbol;
   r.magic=(ulong)StringToInteger(p.binding.magic); r.type=ORDER_TYPE_BUY; r.type_filling=ORDER_FILLING_FOK;
   r.volume=20; r.price=1000; r.sl=950; r.tp=1112.5; r.comment="S3fixture";
   AZAssert(AZSimpleRequestGuard(r,p.binding,b.account,rules,e),"simple_native_entry_guard_accepts_geometry");
   rules.permissions=false; AZAssert(!AZSimpleRequestGuard(r,p.binding,b.account,rules,e),"simple_native_permissions_guard"); rules.permissions=true;
   rules.filling=0; AZAssert(!AZSimpleRequestGuard(r,p.binding,b.account,rules,e),"simple_native_fok_required"); rules.filling=SYMBOL_FILLING_FOK;
   r.sl=998.9; r.tp=1002.48;
   AZAssert(!AZSimpleRequestGuard(r,p.binding,b.account,rules,e) && e.code=="simple_native_distance","simple_native_freeze_distance");
   r.sl=950; r.tp=1112.5;
   rules.session_open=false; AZAssert(!AZSimpleRequestGuard(r,p.binding,b.account,rules,e),"simple_native_closed_session"); rules.session_open=true;
   ArrayResize(b.account.positions,1); AZBrokerPosition live; live.ticket="700"; live.identifier="699";
   live.symbol=p.binding.symbol; live.magic=p.binding.magic; live.direction="long"; live.stop=950; live.target=1112.5;
   live.quote=b.account.quote; live.entry=1000; live.lots=20; live.spec=p.spec; live.quote_ready=true; live.spec_ready=true;
   AZSimpleTradingFixtureValue(b,live);
   b.account.positions[0]=live;
   r.action=TRADE_ACTION_SLTP; r.position=700; r.volume=0; r.price=0; r.sl=960;
   AZAssert(AZSimpleRequestGuard(r,p.binding,b.account,rules,e),"simple_native_own_sltp_improves_keeps_tp");
   b.account.positions[0].magic="0"; AZAssert(!AZSimpleRequestGuard(r,p.binding,b.account,rules,e),"simple_native_foreign_ticket_forbidden"); b.account.positions[0]=live;
   b.account.positions[0].identifier="";
   AZAssert(!AZSimpleRequestGuard(r,p.binding,b.account,rules,e),"simple_native_missing_identifier_forbidden"); b.account.positions[0]=live;
   r.tp++; AZAssert(!AZSimpleRequestGuard(r,p.binding,b.account,rules,e),"simple_native_exact_tp_preserved"); r.tp--;
   r.sl=949; AZAssert(!AZSimpleRequestGuard(r,p.binding,b.account,rules,e),"simple_native_stop_widening_forbidden");
   CAZSimpleBroker native; MqlTradeResult result; MqlTradeCheckResult check;
   AZAssert(!native.Check(r,check,e) && !native.Send(r,result,e),"simple_native_harness_never_calls_trading");

   // Real checkpoint + fake uncertain external effect. On restart no second send.
   AZSimpleTradingFixture(b,p,s,setup); s.binding.magic="93101"; p.binding=s.binding;
   p.spec.envelope.binding=s.binding; p.clock.envelope.binding=s.binding; p.anchor.envelope.binding=s.binding;
   p.economics[0].spec.envelope.binding=s.binding; p.be_policy.binding=s.binding; p.calendar.binding=s.binding;
   s.engine.envelope.binding=s.binding; s.clock=p.clock; s.calendar=p.calendar; setup.envelope.binding=s.binding;
   b.account.envelope.binding=s.binding; b.account.quote.envelope.binding=s.binding;
   b.account.economics[0].spec.envelope.binding=s.binding; b.history.envelope.binding=s.binding;
   AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest); p.anchor=b.history;
   p.anchor.until_server=p.anchor.from_server; AZHistoryDigest(p.anchor,p.anchor.ledger_digest);
   CAZSimpleTradingFaultFile file; CAZSimpleStore store(GetPointer(file)); CAZSimpleTrading trading;
   AZAssert(AZSimpleTradingDisk(store,s,e) && trading.Configure(p,GetPointer(b),GetPointer(store),e) &&
      trading.Reconcile(s,e),"simple_trading_real_disk_fixture");
   b.home=store.Directory();
   AZAccountSnapshot observed; string readiness_reason;
   AZAssert(trading.Observation(observed) && observed.id==b.account.id && trading.EntryReady(s,readiness_reason),
      "simple_read_only_observation_and_entry_reason");
   long generation=s.generation;
   AZAssert(trading.Reconcile(s,e) && s.generation==generation,"simple_idle_reconciliation_no_checkpoint_rewrite");
   AZAssert(!trading.Consider(setup,false,s,e) && b.sends==0,"simple_pause_blocks_new_entries");
   AZSetup stale=setup; AZUTCText(AZH1Epoch(setup.inversion_time)-16,stale.inversion_time,e);
   AZAssert(!trading.Consider(stale,true,s,e) && b.sends==0 && e.code=="entry_source_window_expired",
      "simple_entry_source_older_than_15_seconds_blocked");
   AZSimpleState expired=s; expired.current_checked_server=b.account.server_epoch-600;
   expired.current_checked_utc=expired.current_checked_server-7200; expired.current_expires_server=b.account.server_epoch-1;
   AZAssert(!trading.Consider(setup,true,expired,e) && b.sends==0,"simple_entry_expired_actual_clock_blocks");
   AZAssert(!trading.EntryReady(expired,readiness_reason) && b.sends==0,"simple_status_expired_clock_never_ready");
   file.fail=true;
   AZAssert(!trading.Consider(setup,true,s,e) && b.sends==0,"simple_storage_failure_zero_sends");
   file.fail=false; store.Release(); AZSimpleState disk; bool found=false;
   AZAssert(store.Acquire(s.binding,e) && store.Load(disk,found,e) && found,"simple_storage_failure_reload_last_commit"); s=disk;
   CAZSimpleTrading restart; restart.Configure(p,GetPointer(b),GetPointer(store),e);
   AZAssert(restart.Reconcile(s,e) && !restart.Consider(setup,true,s,e) && b.sends==1 &&
      ArraySize(s.engine.intents)==1 && s.engine.intents[0].status=="unknown" && ArraySize(s.requests)==1 && b.durable,
      "simple_unknown_result_exact_request_durable");
   store.Release(); store.Acquire(s.binding,e); store.Load(disk,found,e); s=disk;
   CAZSimpleTrading again; again.Configure(p,GetPointer(b),GetPointer(store),e);
   bool unknown_reconciled=again.Reconcile(s,e); string unknown_reason=e.code;
   AZAssert(!unknown_reconciled && unknown_reason=="simple_execution_unknown" &&
      !again.Consider(setup,true,s,e) && b.sends==1,"simple_unknown_restart_never_resends");
   AZIntent intent=s.engine.intents[0]; ArrayResize(b.history.orders,1); AZHistoryOrder order;
   order.ticket="800"; order.position_id="699"; order.symbol=p.binding.symbol; order.magic=p.binding.magic;
   order.direction="long"; order.comment=intent.id; order.created_server=b.account.server_epoch;
   order.initial_lots=intent.plan.lots; order.remaining_lots=intent.plan.lots/2; order.stop=intent.plan.stop;
   order.target=intent.plan.target; order.status="partial"; b.history.orders[0]=order;
   ArrayResize(b.history.deals,1); AZCashDeal d; d.id="801"; d.kind="open"; d.position_id="699";
   d.direction="long"; d.order_id="800"; d.symbol=p.binding.symbol; d.magic=p.binding.magic;
   d.server_epoch=b.account.server_epoch; d.server_msc=d.server_epoch*1000; d.lots=order.remaining_lots; d.price=1000; b.history.deals[0]=d;
   live.magic=p.binding.magic; live.lots=d.lots; live.opened_server=d.server_epoch;
   live.quote=b.account.quote; live.spec=p.spec; AZSimpleTradingFixtureValue(b,live);
   ArrayResize(b.account.positions,1); b.account.positions[0]=live;
   AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
   bool partial_reconciled=again.Reconcile(s,e);
   AZAssert(!partial_reconciled && ArraySize(s.engine.positions)==1 && ArraySize(s.engine.consumed_regions)==1 &&
      s.engine.positions[0].lots==10 && b.sends==1,"simple_partial_fill_original_region_consumed");
   if(ArraySize(s.engine.positions)!=1)
   {
      Print("AZ03 partial fixture cannot continue: positions=",ArraySize(s.engine.positions)," code=",e.code," message=",e.message);
      store.Release(); return;
   }
   again.Reconcile(s,e);
   AZAssert(ArraySize(s.engine.consumed_regions)==1 && b.sends==1,"simple_partial_region_lock_exactly_once");
   int ambiguous=ArraySize(s.engine.intents); ArrayResize(s.engine.intents,ambiguous+1);
   AZIntent unrelated; unrelated.envelope.binding=s.binding; unrelated.id="legacy-unrelated-amendment";
   unrelated.action="sltp"; unrelated.status="unknown"; unrelated.position_id="998";
   unrelated.ticket.present=true; unrelated.ticket.value="999"; s.engine.intents[ambiguous]=unrelated;
   AZAssert(store.Save(s,e),"simple_imported_unknown_amendment_without_request_retained");
   // Management remains independent of entry authority/cache/baseline.
   AZBar bars[]; ArrayResize(bars,7);
   for(int i=0;i<7;i++) { AZBar bar; bar.id="be-"+IntegerToString(i); bar.timeframe="M5";
      bar.server_close=b.account.server_epoch-1800+i*300; bar.server_open=bar.server_close-300;
      bar.open=1058; bar.high=1060; bar.low=1055; bar.close=1059; bars[i]=bar; }
   s.engine.positions[0].prior_above_one=true; s.engine.positions[0].managed_close=0;
   bars[6].high=1061; bars[6].open=1060; bars[6].close=1058;
   b.account.quote.bid=1058; b.account.quote.ask=1059; b.account.positions[0].quote=b.account.quote;
   s.current_checked_server=b.account.server_epoch-600; s.current_checked_utc=s.current_checked_server-7200;
   s.current_expires_server=b.account.server_epoch-1; AZDailyEvidence unavailable; s.engine.controls.baseline=unavailable;
   b.account.economics[0].valid_until=b.account.server_epoch-1; b.account.entry_ready=false;
   b.account.entry_error.code="fixture_economics_expired";
   AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
   int before=b.sends; AZAssert(!again.Protect(bars,s,e) && b.sends==before+1 && b.sent.action==TRADE_ACTION_SLTP &&
      b.sent.position==700 && b.sent.tp==1112.5 && b.sent.sl==1000 && b.durable,"simple_pause_expired_cache_unrelated_unknown_still_liquidity_be");
   // The unresolved amendment freezes this ticket and cannot be replayed.
   again.Protect(bars,s,e); AZAssert(b.sends==before+1,"simple_unknown_amendment_no_resend");
   AZPositionState position=s.engine.positions[0]; position.current_stop=950; position.managed_close=0;
   bars[6].high=1060; double sl=0; AZBEWalk(bars,position,live,0,b.account.server_epoch,sl,e);
   AZAssert(sl==0,"simple_profit_without_liquidity_sweep_never_be");
   // Resolve BE by exact broker state, then prove a different slippage fill's
   // actual 2.25R correction is a separate TP-only durable request.
   b.account.positions[0].stop=1000; AZSealSnapshot(b.account,e);
   again.Reconcile(s,e); AZAssert(s.engine.intents[ArraySize(s.engine.intents)-1].status=="filled",
      "simple_amendment_reconciles_exact_own_ticket");
   // A second isolated binding uses complete fill lineage at 1001 vs 1000.
   store.Release();
   AZSimpleTradingFixture(b,p,s,setup); s.binding.magic="93102"; p.binding=s.binding;
   p.spec.envelope.binding=s.binding; p.clock.envelope.binding=s.binding; p.anchor.envelope.binding=s.binding;
   p.economics[0].spec.envelope.binding=s.binding; p.be_policy.binding=s.binding; p.calendar.binding=s.binding;
   s.engine.envelope.binding=s.binding; s.clock=p.clock; s.calendar=p.calendar; setup.envelope.binding=s.binding;
   b.account.envelope.binding=s.binding; b.account.quote.envelope.binding=s.binding;
   b.account.economics[0].spec.envelope.binding=s.binding; b.history.envelope.binding=s.binding;
   AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest); p.anchor=b.history;
   p.anchor.until_server=p.anchor.from_server; AZHistoryDigest(p.anchor,p.anchor.ledger_digest);
   CAZSimpleTrading correcting; b.sends=0;
   AZAssert(AZSimpleTradingDisk(store,s,e) && correcting.Configure(p,GetPointer(b),GetPointer(store),e) &&
      correcting.Reconcile(s,e),"simple_slippage_fixture_genuine_state");
   b.home=store.Directory(); correcting.Consider(setup,true,s,e); intent=s.engine.intents[0];
   order.magic=p.binding.magic; order.initial_lots=intent.plan.lots; order.remaining_lots=0;
   order.status="filled"; order.comment=intent.id;
   // Fixture reset emptied arrays; explicitly restore actual native records.
   ArrayResize(b.history.orders,1); b.history.orders[0]=order; ArrayResize(b.history.deals,1);
   d.lots=order.initial_lots; d.price=1001; d.magic=p.binding.magic; b.history.deals[0]=d;
   live.entry=1001; live.stop=950; live.lots=d.lots; live.magic=p.binding.magic;
   live.quote=b.account.quote; live.spec=p.spec; AZSimpleTradingFixtureValue(b,live);
   ArrayResize(b.account.positions,1); b.account.positions[0]=live;
   AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest); before=b.sends;
   AZAssert(!correcting.Reconcile(s,e) && b.sends==before+1 && b.sent.action==TRADE_ACTION_SLTP &&
      b.sent.sl==950 && b.sent.tp==1115.75 && s.engine.intents[1].action=="tp_correction" && b.durable,
      "simple_slippage_fill_tp225_correction_durable");
   correcting.Reconcile(s,e);
   AZAssert(b.sends==before+1,"simple_unknown_tp_correction_never_resends");
   b.account.positions[0].target=1115.75; AZSealSnapshot(b.account,e);
   AZAssert(correcting.Reconcile(s,e) && s.engine.intents[1].status=="filled" && s.engine.positions[0].target==1115.75,
      "simple_tp_correction_exact_broker_confirmation");
   store.Release();
   AZSimpleTradingReviewCases();
}
#endif

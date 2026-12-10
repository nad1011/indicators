#ifndef AZ03_RISK_CASES_MQH
#define AZ03_RISK_CASES_MQH
#include "FakeBroker.mqh"
#include "Risk.mqh"
#include "DailyLimits.mqh"
#include "Readiness.mqh"
#include "StateCases.mqh"
AZBinding AZRiskBinding() { AZBinding b=AZStateBinding("9010"); b.symbol="NAS100"; return b; }
void AZRiskSealHistory(AZBrokerHistory &history)
{
   for(int i=0;i<ArraySize(history.deals);i++) if(history.deals[i].server_msc==0) history.deals[i].server_msc=history.deals[i].server_epoch*1000;
   AZHistoryDigest(history,history.ledger_digest);
}
void AZRiskFixture(CAZFakeBroker &broker,AZState &state,AZSetup &setup,AZCosts &costs,AZReadiness &ready,AZDailyEvidence &evidence)
{
   AZState initial_state; state=initial_state; AZSetup initial_setup; setup=initial_setup;
   AZCosts initial_costs; costs=initial_costs; AZReadiness initial_ready; ready=initial_ready;
   AZDailyEvidence initial_evidence; evidence=initial_evidence;
   AZError error; AZBinding binding=AZRiskBinding(); long now=(long)D'2026.01.06 04:00';
   AZAccountSnapshot a; a.envelope.binding=binding; a.login=binding.login; a.hedge=true;
   a.balance=100000; a.equity=100000; a.free_margin=100000; a.margin=0;
   a.server_epoch=now; a.observed_msc=((long)GetTickCount64()); a.day="2026-01-06"; a.complete=true;
   a.connected=true; a.trade_allowed=true; a.expert_allowed=true;
   a.entry_ready=true; a.quote_ready=true;
   a.quote.envelope.binding=binding; a.quote.id="quote"; a.quote.server_epoch=now;
   a.quote.bid=999; a.quote.ask=1000; a.quote.spread=1;
   ArrayResize(a.economics,1); AZExecutionEconomics e;
   e.id="economics-1"; e.source_id="current-native-cost-proof"; e.symbol="NAS100";
   e.valid_from=now-86400; e.valid_until=now+86400; e.spec.envelope.binding=binding;
   e.spec.tick_size=0.01; e.spec.tick_value=0.01; e.spec.point=0.01; e.spec.contract_size=1;
   e.spec.volume_min=0.01; e.spec.volume_max=100; e.spec.volume_step=0.01; e.spec.digits=2;
   e.volume_limit=100; e.commission_per_lot=2; e.future_swap_per_lot=30; e.deviation_per_lot=10;
   a.economics[0]=e; AZSealSnapshot(a,error); broker.account=a;
   state.envelope.binding=binding; state.id="risk-state"; state.journal.owner_generation=1; state.journal.sequence=2;
   ArrayResize(state.feed.m5,1); state.feed.m5[0].id="completed-m5";
   state.feed.m5[0].server_close=now; state.feed.map_id="clock"; state.feed.map_version="v1";
   setup=AZStateSetup("risk",950,951,now-7200); setup.envelope.binding=binding;
   setup.entry=1000; setup.stop=950; setup.atr=4; setup.target=1112.5;
   costs.envelope.binding=binding; costs.economics_id=e.id; costs.valid_from=e.valid_from; costs.valid_until=e.valid_until;
   costs.commission.present=true; costs.commission.value=2; costs.financing.present=true; costs.financing.value=30;
   costs.slippage.present=true; costs.slippage.value=10; costs.spread=1;
   AZBrokerHistory h; h.envelope.binding=binding; h.id="history-1"; h.coverage_id="native-ledger-anchor";
   h.from_server=(long)D'2026.01.05 00:00'; h.until_server=now; h.synchronized=true; h.complete=true;
   h.flat_at_start=true; h.opening_balance=100000; AZRiskSealHistory(h); broker.history=h;
   evidence.envelope.binding=binding; evidence.id="daily-proof"; evidence.source_id="native-complete-ledger";
   evidence.day=a.day; evidence.method="flat_ledger"; evidence.history_id=h.id;
   evidence.ledger_digest=h.ledger_digest;
   evidence.starting_equity=100000; evidence.starting_balance=100000; evidence.current_ledger_balance=100000;
   evidence.daily_fraction=0.03; evidence.total_floor=90000; evidence.operational_buffer=200;
   evidence.boundary_server=(long)D'2026.01.06 00:00'; evidence.valid_until_server=evidence.boundary_server+86400;
   evidence.verified=true;
   ready.envelope.binding=binding; ready.observe=false;
   ready.clock.envelope.binding=binding; ready.clock.id="clock"; ready.clock.map_version="v1";
   ready.clock.verified=true; ready.clock.evidence_id.present=true; ready.clock.evidence_id.value="independent-clock";
   ArrayResize(ready.clock.rows,1); ready.clock.rows[0].server_from=now-86400;
   ready.clock.rows[0].server_until=now+86400; ready.clock.rows[0].utc_from=now-86400-7200;
   ready.clock.rows[0].utc_until=now+86400-7200; ready.clock.rows[0].offset_seconds=7200;
   ready.clock.rows[0].provenance="independent-injected-proof"; ready.clock.rows[0].version="v1";
   ArrayResize(ready.clock.ny_rows,1); ready.clock.ny_rows[0].utc_from=now-86400;
   ready.clock.ny_rows[0].utc_until=now+86400; ready.clock.ny_rows[0].offset_seconds=-18000;
   ready.clock.ny_rows[0].provenance="dated-NY"; ready.clock.ny_rows[0].version="v1";
   ready.live_clock_id="injected-unit-clock-acquisition"; ready.live_clock_expires_server=now+86400;
   ready.inputs.binding=binding; ready.inputs.id="feed-proof"; ready.inputs.last_bar_id="completed-m5";
   ready.inputs.map_id="clock"; ready.inputs.map_version="v1"; ready.inputs.completed_server=now;
   ready.inputs.observed_msc=a.observed_msc; ready.inputs.stable=true; ready.inputs.synchronized=true;
   ready.calendar.binding=binding; ready.calendar.id="calendar-proof"; ready.calendar.source_id="injected-official-calendar";
   ready.calendar.from_utc=now-86400; ready.calendar.until_utc=now+86400;
   ready.ownership.binding=binding; ready.ownership.id="owner-proof"; ready.ownership.generation=1; ready.ownership.held=true;
   ready.reconciliation.binding=binding; ready.reconciliation.id="reconciled";
   ready.reconciliation.owner_generation=1; ready.reconciliation.state_sequence=2;
   ready.reconciliation.snapshot_digest=a.content_digest;
   AZDailyBaseline(h,a,evidence,ready.daily,error); AZPrepareReadiness(a,state,ready,error);
}
void AZRiskReseal(CAZFakeBroker &broker,AZState &state,AZReadiness &ready,AZDailyEvidence &evidence)
{
   // These are explicit already-valued IAZBroker fixtures. The producer seam
   // cases below acquire statuses independently and never call this helper.
   for(int i=0;i<ArraySize(broker.account.positions);i++)
   {
      broker.account.positions[i].quote_ready=true; broker.account.positions[i].spec_ready=true; broker.account.positions[i].valuation_ready=true;
      broker.account.positions[i].spec=broker.account.economics[0].spec;
      broker.account.positions[i].spec.envelope.binding.symbol=broker.account.positions[i].symbol;
   }
   AZError error; AZSealSnapshot(broker.account,error); ready.reconciliation.snapshot_digest=broker.account.content_digest;
   ArrayResize(ready.reconciliation.position_tickets,ArraySize(broker.account.positions));
   for(int i=0;i<ArraySize(broker.account.positions);i++) ready.reconciliation.position_tickets[i]=broker.account.positions[i].ticket;
   evidence.current_ledger_balance=broker.account.balance;
   if(ArraySize(broker.history.deals)==0 && ArraySize(broker.account.positions)>0)
   {
      ArrayResize(broker.history.deals,ArraySize(broker.account.positions));
      for(int i=0;i<ArraySize(broker.account.positions);i++)
      {
         AZCashDeal d; d.id="open-"+broker.account.positions[i].ticket; d.kind="open";
         d.position_id=broker.account.positions[i].identifier; d.direction=broker.account.positions[i].direction;
         d.lots=broker.account.positions[i].lots; d.server_epoch=broker.account.positions[i].opened_server; broker.history.deals[i]=d;
      }
   }
   AZRiskSealHistory(broker.history); evidence.ledger_digest=broker.history.ledger_digest;
   AZDailyBaseline(broker.history,broker.account,evidence,ready.daily,error); AZPrepareReadiness(broker.account,state,ready,error);
}
void AZProducerReadiness(const AZAccountSnapshot &snapshot,const AZState &state,AZReadiness &ready)
{
   AZError error; ready.reconciliation.snapshot_digest=snapshot.content_digest;
   ArrayResize(ready.reconciliation.position_tickets,ArraySize(snapshot.positions));
   for(int i=0;i<ArraySize(snapshot.positions);i++) ready.reconciliation.position_tickets[i]=snapshot.positions[i].ticket;
   AZPrepareReadiness(snapshot,state,ready,error);
}
void AZProducerSplitCases()
{
   for(int mode=0;mode<10;mode++)
   {
      CAZFakeBroker broker; AZState state; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence;
      AZRiskFixture(broker,state,setup,costs,ready,evidence); CAZProducerReads producer;
      AZBrokerPosition owned; owned.ticket="700"; owned.identifier="699"; owned.symbol="NAS100"; owned.magic=AZRiskBinding().magic;
      owned.direction="long"; owned.opened_server=broker.account.server_epoch-30; owned.lots=2; owned.entry=1000; owned.stop=950; owned.target=1112.5;
      ArrayResize(broker.account.positions,1); broker.account.positions[0]=owned;
      broker.account.quote.bid=1020; broker.account.quote.ask=1021; producer.raw=broker.account;
      ArrayResize(state.positions,1); AZPositionState original; original.envelope.binding=AZRiskBinding();
      original.ticket="700"; original.direction="long"; original.setup=setup; original.setup_id=setup.id;
      original.entry=1000; original.initial_stop=950; original.current_stop=950; original.lots=2; original.original_atr=4;
      original.prior_above_one=true; original.be_armed=true; state.positions[0]=original;
      if(mode==1) producer.raw.economics[0].valid_until=producer.raw.server_epoch;
      if(mode==2) producer.margin_failure=true;
      if(mode==3 || mode==4 || mode==5)
      {
         AZBrokerPosition manual=owned; manual.ticket="801"; manual.identifier="800"; manual.magic="0";
         if(mode==4) manual.stop=0; else manual.symbol="XAUUSD";
         ArrayResize(producer.raw.positions,2); producer.raw.positions[1]=manual;
      }
      if(mode==5) producer.foreign_quote_failure=true;
      if(mode==6) producer.digits_failure=true;
      if(mode==7) producer.quote_failure=true;
      if(mode==8) producer.inventory_failure=true;
      if(mode==9) producer.tick_value_failure=true;
      AZAccountSnapshot snapshot; AZError error; string reasons[]; string suffix=IntegerToString(mode);
      bool produced=producer.Produce(snapshot,error);
      AZAssert(mode==8 ? !produced && !snapshot.complete && error.code=="broker_positions" : produced && snapshot.complete &&
         ArraySize(snapshot.positions)==ArraySize(producer.raw.positions) && snapshot.positions[0].identifier=="699" &&
         snapshot.positions[0].lots==2 && snapshot.positions[0].stop==950 && snapshot.positions[0].target==1112.5,"shared_producer_complete_raw_inventory_"+suffix);
      AZProducerReadiness(snapshot,state,ready); AZPlan empty;
      bool denied=!AZAdmission(empty,snapshot,state,ready,reasons);
      AZAssert(mode==0 ? produced && snapshot.entry_ready : (mode==8 ? denied : denied && !snapshot.entry_ready &&
         StringLen(snapshot.entry_error.code)>0 && ArraySize(reasons)>0 && reasons[0]=="entry_snapshot_unready"),"shared_producer_explicit_entry_valuation_"+suffix);
      bool managed=AZStopImprovementReady(snapshot,state,ready,original,1000,reasons);
      AZAssert(managed==(mode!=6 && mode!=7 && mode!=8),"shared_producer_only_target_management_prerequisites_"+suffix);
      if(mode==6) AZAssert(produced && !snapshot.positions[0].spec_ready && snapshot.positions[0].spec_error.code=="broker_symbol_integer" &&
         StringFind(snapshot.positions[0].spec_error.message,"4802")>=0,"shared_integer_property_failure_keeps_native_code");
      if(mode==5) AZAssert(produced && !snapshot.positions[1].quote_ready && snapshot.positions[1].quote_error.code=="broker_quote" &&
         snapshot.positions[1].ticket=="801" && snapshot.positions[1].symbol=="XAUUSD","unrelated_failed_quote_preserves_manual_ticket");
      if(mode==1)
      {
         AZReadiness blocked=ready; blocked.ownership.held=false;
         AZAssert(!AZStopImprovementReady(snapshot,state,blocked,original,1000,reasons),"producer_split_still_requires_ownership");
         blocked=ready; blocked.observe=true;
         AZAssert(!AZStopImprovementReady(snapshot,state,blocked,original,1000,reasons),"producer_split_observe_cannot_amend");
         blocked=ready; blocked.inputs.synchronized=false;
         AZAssert(!AZStopImprovementReady(snapshot,state,blocked,original,1000,reasons),"producer_split_still_requires_source_inputs");
         blocked=ready; ArrayResize(blocked.reconciliation.pending_intents,1); blocked.reconciliation.pending_intents[0]="unresolved";
         AZAssert(!AZStopImprovementReady(snapshot,state,blocked,original,1000,reasons),"producer_split_still_requires_resolved_amendments");
      }
      MqlTradeRequest request; MqlTradeCheckResult checked; MqlTradeResult sent; ZeroMemory(request);
      if(mode==0) AZAssert(!producer.Check(request,checked,error) && !producer.Send(request,sent,error),"protected_read_seam_never_arms_real_order_adapter");
   }
}
string AZRiskCases()
{
   CAZFakeBroker broker; AZState state; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence;
   AZError error; AZPlan plan; string reasons[]; AZRiskFixture(broker,state,setup,costs,ready,evidence);
   bool fifty=AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(fifty && MathAbs(plan.lots-20)<1e-9,"fifty_point_stop_volume");
   AZAssert(fifty && MathAbs(plan.planned_price_loss-1000)<1e-9,"fifty_point_stop_price_risk");
   AZAssert(fifty && MathAbs(plan.cost_reserve-840)<1e-9,"costs_extra_not_subtracted_from_price_budget");
   AZAssert(fifty && plan.stop==950 && plan.target==1112.5,"original_stop_and_fixed_tp_225");
   string result=StringFormat("\"fifty_point_stop\":{\"volume\":%.8f,\"price_stop_risk\":%.8f,\"cost_reserve\":%.8f}",plan.lots,plan.planned_price_loss,plan.cost_reserve);
   setup.stop=891; bool wide=AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(wide && MathAbs(plan.lots-9.17)<1e-9 && MathAbs(plan.planned_price_loss-999.53)<1e-8,"109_point_stop_floored");
   result+=StringFormat(",\"109_point_stop\":{\"volume\":%.8f}",plan.lots);
   setup.stop=950; setup.direction="short"; setup.stop=1049;
   AZAssert(AZSize(setup,broker.account.quote,costs,broker,plan,error) && plan.entry==999 && plan.lots==20 &&
      broker.last_profit_type==ORDER_TYPE_SELL && broker.last_margin_type==ORDER_TYPE_SELL,"sell_explicit_native_enum_and_bid_entry");
   setup.direction="long"; setup.stop=950; AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(broker.last_profit_type==ORDER_TYPE_BUY && broker.last_margin_type==ORDER_TYPE_BUY,"buy_explicit_native_enum");
   broker.account.economics[0].spec.volume_step=0.25; AZRiskReseal(broker,state,ready,evidence); setup.stop=891;
   AZAssert(AZSize(setup,broker.account.quote,costs,broker,plan,error) && plan.lots==9,"nondecimal_volume_step_floor");
   broker.account.economics[0].spec.volume_min=10;
   AZRiskReseal(broker,state,ready,evidence);
   AZAssert(!AZSize(setup,broker.account.quote,costs,broker,plan,error),"minimum_lot_risk_overrun_refused");
   for(int i=0;i<2;i++)
   {
      AZRiskFixture(broker,state,setup,costs,ready,evidence); broker.account.equity=i==0 ? 97000 : 110000;
      AZRiskReseal(broker,state,ready,evidence);
      AZAssert(AZSize(setup,broker.account.quote,costs,broker,plan,error) && plan.lots==20 && plan.planned_price_loss==1000,
         "initial_capital_budget_independent_of_equity_"+IntegerToString(i));
   }
   AZRiskFixture(broker,state,setup,costs,ready,evidence);
   broker.fail_profit=true; AZAssert(!AZSize(setup,broker.account.quote,costs,broker,plan,error),"native_conversion_failure_closed"); broker.fail_profit=false;
   broker.fail_margin=true; AZAssert(!AZSize(setup,broker.account.quote,costs,broker,plan,error),"native_margin_failure_closed"); broker.fail_margin=false;
   broker.fail_snapshot=true; AZAssert(!AZSize(setup,broker.account.quote,costs,broker,plan,error),"snapshot_failure_closed"); broker.fail_snapshot=false;
   broker.wrong_sign=true; AZAssert(!AZSize(setup,broker.account.quote,costs,broker,plan,error),"native_conversion_wrong_sign_closed"); broker.wrong_sign=false;
   AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(AZAdmission(plan,broker.account,state,ready,reasons),"fresh_evidenced_account_admitted");
   ArrayResize(broker.account.positions,2);
   for(int i=0;i<2;i++) { AZBrokerPosition p; p.ticket=IntegerToString(100+i); p.identifier=p.ticket; p.symbol="NAS100"; p.magic="0";
      p.direction="long"; p.opened_server=broker.account.server_epoch-30; p.lots=2; p.entry=900;
      p.stop=949; p.quote=broker.account.quote; p.remaining_price_loss=100; p.future_cost_reserve=84;
      p.margin=200; p.economics_id="economics-1"; p.accrued_swap=-50; broker.account.positions[i]=p; }
   broker.account.margin=400; broker.account.free_margin=99600;
   broker.account.equity=99456; AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(AZAdmission(plan,broker.account,state,ready,reasons),"two_manual_current_stop_risks_plus_new_and_reserves_pass");
   broker.account.equity=99416; AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(AZAdmission(plan,broker.account,state,ready,reasons),"accrued_swap_already_in_equity_not_reserved_twice");
   broker.account.equity=99396; AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(!AZAdmission(plan,broker.account,state,ready,reasons),"aggregate_all_manual_risks_and_each_future_reserve_deny");
   broker.account.positions[1].stop=0; AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(!AZAdmission(plan,broker.account,state,ready,reasons),"unprotected_manual_exposure_denies");
   broker.account.positions[1].stop=949; broker.account.positions[1].symbol="XAUUSD"; AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(!AZAdmission(plan,broker.account,state,ready,reasons),"unsupported_manual_economics_denies");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); ArrayResize(broker.account.orders,1); broker.account.orders[0].ticket="555";
   AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(!AZAdmission(plan,broker.account,state,ready,reasons),"pending_order_denies_entry");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); broker.account.balance=90100; broker.account.equity=100000;
   broker.history.opening_balance=90100; evidence.starting_equity=90100; evidence.starting_balance=90100;
   AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(!AZAdmission(plan,broker.account,state,ready,reasons),"conservative_balance_total_90000_plus_200_buffer");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); broker.account.margin=99900; broker.account.free_margin=100;
   AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(!AZAdmission(plan,broker.account,state,ready,reasons),"aggregate_account_margin_headroom_denies");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZReadiness changed=ready; changed.daily.id="";
   AZAssert(!AZAdmission(plan,broker.account,state,changed,reasons),"missing_daily_blocks_entry");
   AZAssert(AZManagementReady(broker.account,state,changed,reasons),"missing_daily_does_not_block_independent_management");
   changed.observe=true; AZAssert(!AZManagementReady(broker.account,state,changed,reasons),"observe_never_amends");
   changed=ready; changed.clock.rows[0].provenance=NULL;
   AZAssert(!AZAdmission(plan,broker.account,state,changed,reasons) && !AZManagementReady(broker.account,state,changed,reasons),"invalid_clock_blocks_both_capabilities");
   changed=ready; changed.calendar.until_utc=broker.account.server_epoch-7200;
   AZAssert(!AZAdmission(plan,broker.account,state,changed,reasons),"expired_calendar_blocks_entry");
   changed=ready; changed.evaluated_msc=((long)GetTickCount64()); changed.inputs.synchronized=false;
   AZAssert(!AZAdmission(plan,broker.account,state,changed,reasons),"timestamp_only_renewal_never_authorizes");
   broker.account.economics[0].future_swap_per_lot=31; AZSealSnapshot(broker.account,error);
   AZAssert(!AZAdmission(plan,broker.account,state,ready,reasons),"changed_economics_invalidates_prior_readiness");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); broker.account.balance+=100; AZSealSnapshot(broker.account,error);
   AZDailyLimit daily;
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error) && error.code=="daily_cash_mismatch","unrecorded_cash_deposit_denies_daily");
   broker.account.balance-=200; AZSealSnapshot(broker.account,error);
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error) && error.code=="daily_cash_mismatch","unrecorded_cash_withdrawal_denies_daily");
   broker.account.balance+=100; AZSealSnapshot(broker.account,error); AZCashDeal fee; fee.id="fee"; fee.kind="fee"; fee.cash=-10; fee.server_epoch=broker.account.server_epoch-1;
   ArrayResize(broker.history.deals,1); broker.history.deals[0]=fee;
   AZRiskSealHistory(broker.history); evidence.ledger_digest=broker.history.ledger_digest;
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error),"cash_fee_mismatch_denies_daily");
   broker.account.balance=99990; evidence.current_ledger_balance=99990; AZSealSnapshot(broker.account,error);
   AZAssert(AZDailyBaseline(broker.history,broker.account,evidence,daily,error) && daily.starting_equity==100000,"complete_flat_midnight_fee_ledger_reconstructs");
   AZCashDeal open; open.id="open"; open.kind="open"; open.position_id="777"; open.direction="long";
   open.lots=1; open.server_epoch=evidence.boundary_server-1;
   broker.history.deals[0]=open; ArrayResize(broker.history.deals,2); AZCashDeal close=open;
   close.id="close"; close.kind="close"; close.direction="short"; close.server_epoch=evidence.boundary_server+1;
   broker.history.deals[1]=close; broker.account.balance=100000; evidence.current_ledger_balance=100000; AZSealSnapshot(broker.account,error);
   AZRiskSealHistory(broker.history); evidence.ledger_digest=broker.history.ledger_digest;
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error),"flat_now_not_midnight_exposure_proof");
   evidence.official=true; evidence.method="the5ers_official"; evidence.source_id="The5ers";
   AZAssert(AZDailyBaseline(broker.history,broker.account,evidence,daily,error),"official_same_account_day_midnight_exposure");
   evidence.day="2026-01-05"; AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error),"expired_official_day_denies");
   evidence.day=broker.account.day; evidence.starting_equity=99000;
   AZAssert(AZDailyBaseline(broker.history,broker.account,evidence,daily,error) && daily.loss_floor==97000,"official_higher_starting_balance_sets_daily_floor");
   evidence.starting_equity=101000;
   AZAssert(AZDailyBaseline(broker.history,broker.account,evidence,daily,error) && daily.loss_floor==97970,"official_higher_starting_equity_sets_daily_floor");
   AZRiskFixture(broker,state,setup,costs,ready,evidence);
   broker.fail_quote=true; AZAssert(!AZSize(setup,broker.account.quote,costs,broker,plan,error),"failed_fresh_native_quote_is_explicit_error"); broker.fail_quote=false;
   AZSize(setup,broker.account.quote,costs,broker,plan,error); AZPlan altered=plan; altered.planned_price_loss=1;
   AZAssert(!AZAdmission(altered,broker.account,state,ready,reasons),"mutated_price_risk_proof_denies");
   altered=plan; altered.stop+=1; AZAssert(!AZAdmission(altered,broker.account,state,ready,reasons),"stop_never_moved_to_fit_lots");
   broker.account.economics[0].volume_limit=1.25; AZRiskReseal(broker,state,ready,evidence);
   AZAssert(AZSize(setup,broker.account.quote,costs,broker,plan,error) && plan.lots==1.25,"native_symbol_volume_limit_respected");
   broker.account.economics[0].volume_limit=0; broker.account.economics[0].spec.volume_max=0.75; AZRiskReseal(broker,state,ready,evidence);
   AZAssert(AZSize(setup,broker.account.quote,costs,broker,plan,error) && plan.lots==0.75,"native_maximum_volume_respected");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); broker.account.economics[0].future_swap_per_lot=31;
   costs.financing.value=31; AZRiskReseal(broker,state,ready,evidence);
   AZAssert(AZSize(setup,broker.account.quote,costs,broker,plan,error) && plan.lots==20 && plan.cost_reserve==860,"fresh_current_cost_policy_not_permanent_42");
   AZRiskFixture(broker,state,setup,costs,ready,evidence);
   ArrayResize(broker.account.positions,32);
   for(int i=0;i<32;i++) { AZBrokerPosition p; p.ticket=IntegerToString(100+i); p.identifier=p.ticket; p.symbol="NAS100"; p.magic="0";
      p.direction="long"; p.opened_server=broker.account.server_epoch-30; p.lots=0.01; p.entry=900; p.stop=949;
      p.quote=broker.account.quote; p.remaining_price_loss=0.5; p.future_cost_reserve=0.42; p.margin=1; p.economics_id="economics-1";
      broker.account.positions[i]=p; }
   broker.account.margin=32; broker.account.free_margin=99968; AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(AZAdmission(plan,broker.account,state,ready,reasons),"32_disjoint_manual_positions_no_numeric_cap");
   broker.account.economics[0].volume_limit=1; AZRiskReseal(broker,state,ready,evidence);
   AZAssert(AZSize(setup,broker.account.quote,costs,broker,plan,error) && MathAbs(plan.lots-0.68)<1e-9,"volume_limit_aggregates_same_direction_existing_positions");
   broker.account.positions[31].margin=99900; AZRiskReseal(broker,state,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   AZAssert(!AZAdmission(plan,broker.account,state,ready,reasons),"last_ticket_margin_sum_checked_even_if_account_margin_lower");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   broker.account.equity-=1;
   AZAssert(!AZAdmission(plan,broker.account,state,ready,reasons),"immutable_snapshot_rejects_in_place_equity_change");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); AZSize(setup,broker.account.quote,costs,broker,plan,error);
   changed=ready; changed.ownership.held=false;
   AZAssert(!AZAdmission(plan,broker.account,state,changed,reasons) && !AZManagementReady(broker.account,state,changed,reasons),"ownership_loss_blocks_entry_and_management");
   changed=ready; ArrayResize(changed.reconciliation.pending_intents,1); changed.reconciliation.pending_intents[0]="unknown-amendment";
   AZAssert(!AZAdmission(plan,broker.account,state,changed,reasons) && !AZManagementReady(broker.account,state,changed,reasons),"unresolved_amendment_blocks_both_capabilities");
   changed=ready; changed.inputs.observed_msc=((long)GetTickCount64())+1000;
   AZAssert(!AZAdmission(plan,broker.account,state,changed,reasons),"future_input_timestamp_refused");
   changed=ready; ArrayResize(changed.calendar.events,1); changed.calendar.events[0].id="CPI"; changed.calendar.events[0].currency="USD";
   changed.calendar.events[0].from_utc=broker.account.server_epoch-7201; changed.calendar.events[0].until_utc=broker.account.server_epoch-7199;
   AZAssert(!AZAdmission(plan,broker.account,state,changed,reasons) && !AZManagementReady(broker.account,state,changed,reasons),"applicable_news_restriction_blocks_both");
   changed=ready; changed.daily.day="2026-01-05";
   AZAssert(!AZAdmission(plan,broker.account,state,changed,reasons) && AZManagementReady(broker.account,state,changed,reasons),"expired_daily_only_blocks_entries");
   AZRiskFixture(broker,state,setup,costs,ready,evidence);
   AZBrokerHistory anchor=broker.history,first=broker.history,second=broker.history,extension;
   anchor.until_server=evidence.boundary_server-1; anchor.id="prefix"; AZRiskSealHistory(anchor);
   AZAssert(AZHistoryExtension(anchor,first,second,extension,error) && StringLen(extension.ledger_digest)==64,"native_history_prefix_automatically_extends_without_external_current_hash");
   second.opening_balance+=1;
   AZAssert(!AZHistoryExtension(anchor,first,second,extension,error),"native_history_double_capture_disagreement_waits"); second=first;
   AZCashDeal prefix; prefix.id="old-fee"; prefix.kind="fee"; prefix.cash=-1; prefix.server_epoch=anchor.from_server+1;
   ArrayResize(anchor.deals,1); anchor.deals[0]=prefix; AZRiskSealHistory(anchor);
   AZAssert(!AZHistoryExtension(anchor,first,second,extension,error),"rotated_or_missing_verified_prefix_refused");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); broker.history.complete=false;
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error),"history_success_without_coverage_not_midnight_proof");
   broker.history.complete=true;
   ArrayResize(broker.history.deals,1); broker.history.deals[0]=prefix; prefix.kind="close"; prefix.position_id="999"; prefix.direction="short"; prefix.lots=1; prefix.cash=0;
   broker.history.deals[0]=prefix; AZRiskSealHistory(broker.history); evidence.ledger_digest=broker.history.ledger_digest;
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error) && error.code=="daily_orphan","orphan_native_position_ledger_refused");
   AZRiskFixture(broker,state,setup,costs,ready,evidence);
   ArrayResize(broker.history.deals,2); AZCashDeal opened; opened.id="deal-open"; opened.kind="open";
   opened.position_id="77"; opened.direction="long"; opened.lots=1; opened.server_epoch=evidence.boundary_server+10;
   AZCashDeal closed=opened; closed.id="deal-close"; closed.kind="close"; closed.server_epoch=opened.server_epoch+1;
   broker.history.deals[0]=opened; broker.history.deals[1]=closed;
   AZRiskSealHistory(broker.history); evidence.ledger_digest=broker.history.ledger_digest;
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error),"same_direction_close_is_invalid_native_lineage");
   closed.direction="short"; broker.history.deals[1]=closed; AZRiskSealHistory(broker.history); evidence.ledger_digest=broker.history.ledger_digest;
   AZAssert(AZDailyBaseline(broker.history,broker.account,evidence,daily,error),"closed_intraday_position_does_not_invent_midnight_exposure");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); ArrayResize(broker.history.deals,4);
   for(int i=0;i<4;i++) { AZCashDeal cash; cash.id="cash-"+IntegerToString(i); cash.server_epoch=evidence.boundary_server+10+i;
      cash.kind=i==0 ? "deposit" : (i==1 ? "withdrawal" : (i==2 ? "fee" : "swap"));
      cash.cash=i==0 ? 100 : (i==1 ? -50 : (i==2 ? -10 : -5)); broker.history.deals[i]=cash; }
   broker.account.balance=100035; AZSealSnapshot(broker.account,error); evidence.current_ledger_balance=100035;
   AZRiskSealHistory(broker.history); evidence.ledger_digest=broker.history.ledger_digest;
   AZAssert(AZDailyBaseline(broker.history,broker.account,evidence,daily,error) && daily.starting_balance==100000,"complete_deposit_withdrawal_fee_swap_cash_reconciliation");
   broker.history.deals[3].cash=-4; AZRiskSealHistory(broker.history); evidence.ledger_digest=broker.history.ledger_digest;
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error) && error.code=="daily_cash_mismatch","known_swap_ledger_mismatch_denies");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); broker.history.until_server--;
   AZRiskSealHistory(broker.history); evidence.ledger_digest=broker.history.ledger_digest;
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error),"stale_history_cutoff_cannot_bind_new_snapshot");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); evidence.envelope.binding.login="999";
   AZAssert(!AZDailyBaseline(broker.history,broker.account,evidence,daily,error),"foreign_account_daily_evidence_refused");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); broker.account.quote.server_epoch-=16; AZSealSnapshot(broker.account,error);
   AZAssert(!AZSize(setup,broker.account.quote,costs,broker,plan,error),"stale_native_quote_cannot_be_sealed_into_permission");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); broker.account.economics[0].source_id=NULL;
   AZRiskReseal(broker,state,ready,evidence);
   AZAssert(!AZSize(setup,broker.account.quote,costs,broker,plan,error),"null_current_economics_provenance_refused");
   AZRiskFixture(broker,state,setup,costs,ready,evidence); ArrayResize(broker.account.positions,1);
   AZBrokerPosition owned; owned.ticket="700"; owned.identifier="699"; owned.symbol="NAS100"; owned.magic=AZRiskBinding().magic;
   owned.direction="long"; owned.opened_server=broker.account.server_epoch-30; owned.lots=2; owned.entry=1000; owned.stop=950;
   owned.quote=broker.account.quote; owned.quote.bid=1020; owned.quote.ask=1021; owned.remaining_price_loss=140;
   owned.future_cost_reserve=84; owned.margin=200; owned.economics_id="economics-1"; broker.account.positions[0]=owned;
   ArrayResize(state.positions,1); AZPositionState original; original.envelope.binding=AZRiskBinding();
   original.ticket=owned.ticket; original.direction="long"; original.setup=setup; original.setup_id=setup.id;
   original.entry=1000; original.initial_stop=950; original.current_stop=950; original.lots=2; original.original_atr=4;
   original.prior_above_one=true; original.be_armed=true; state.positions[0]=original;
   AZRiskReseal(broker,state,ready,evidence); changed=ready; changed.daily.id="";
   AZAssert(AZStopImprovementReady(broker.account,state,changed,original,1000,reasons),"owned_original_be_can_improve_without_daily_baseline");
   original.original_atr=0;
   AZAssert(!AZStopImprovementReady(broker.account,state,changed,original,1000,reasons),"missing_original_atr_blocks_stop_improvement");
   original=state.positions[0]; changed.observe=true;
   AZAssert(!AZStopImprovementReady(broker.account,state,changed,original,1000,reasons),"observe_never_amends_owned_stop");
   CAZNativeBroker native; AZAccountSnapshot forbidden; AZExecutionEconomics policies[];
   AZAssert(!native.Configure(AZRiskBinding(),policies,broker.history,error),"fixture_cannot_enable_native_broker");
   AZAssert(!native.Snapshot(forbidden,error) && !forbidden.complete && StringLen(error.code)>0,"failed_broker_read_never_empty_good_snapshot");
   MqlTradeRequest request; MqlTradeCheckResult checked; MqlTradeResult sent; ZeroMemory(request);
   AZAssert(!native.Check(request,checked,error) && !native.Send(request,sent,error),"ordinary_fixture_has_no_real_order_capability");
   AZProducerSplitCases();
   string passed=az_failures==0 ? "true" : "false";
   return result+",\"aggregate_guards\":{\"passed\":"+passed+"},\"daily_ledger\":{\"passed\":"+passed+
      "},\"readiness_components\":{\"passed\":"+passed+"},\"adapter_boundary\":{\"passed\":"+passed+"}";
}
#endif

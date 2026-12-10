#ifndef AZ03_MANAGEMENT_CASES_MQH
#define AZ03_MANAGEMENT_CASES_MQH
#include "ManualBE.mqh"
#include "ExecutionCases.mqh"
#include "ManagementExpectedVectors.mqh"
string az_management_manual_actions="[]",az_management_bot_ids="[]",az_management_no_sweep="[]",az_management_serialized="";
class CAZManagementBroker : public CAZExecutionBroker
{
public:
   bool boundary_change,conversion_change,conversion_armed; int manual_checks,conversion_delay; string protection_tickets[];
   int ProtectionSends(const string ticket)
   { int count=0; for(int i=0;i<ArraySize(protection_tickets);i++) if(protection_tickets[i]==ticket) count++; return count; }
   virtual bool Send(const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)
   {
      if(request.action==TRADE_ACTION_SLTP) { int n=ArraySize(protection_tickets); ArrayResize(protection_tickets,n+1); protection_tickets[n]=(string)request.position; }
      return CAZExecutionBroker::Send(request,result,error);
   }
   CAZManagementBroker() { boundary_change=false; conversion_change=false; conversion_armed=false; conversion_delay=0; manual_checks=0; }
   virtual bool Check(const MqlTradeRequest &request,MqlTradeCheckResult &result,AZError &error)
   {
      bool ok=CAZExecutionBroker::Check(request,result,error);
      if(request.action==TRADE_ACTION_SLTP && conversion_delay>0) conversion_armed=true;
      return ok;
   }
   virtual bool CalcProfit(int type,string symbol,double lots,double entry,double stop,double &profit,AZError &error)
   {
      bool ok=CAZExecutionBroker::CalcProfit(type,symbol,lots,entry,stop,profit,error);
      if(conversion_armed)
      {
         conversion_armed=false; account.server_epoch+=conversion_delay; account.quote.server_epoch=account.server_epoch;
         for(int i=0;i<ArraySize(account.positions);i++) account.positions[i].quote.server_epoch=account.server_epoch;
         account.observed_msc=(long)GetTickCount64(); history.until_server=account.server_epoch; AZRiskSealHistory(history); AZSealSnapshot(account,error);
      }
      return ok;
   }
   bool ManualMatch(const AZManualRecord &record,const MqlTradeRequest &request)
   { for(int i=0;i<ArraySize(account.positions);i++) if(AZManualRequestValid(record,account.envelope.binding,account.positions[i],request)) return true; return false; }
   virtual bool CheckManual(const AZManualRecord &record,const MqlTradeRequest &request,MqlTradeCheckResult &result,AZError &error)
   {
      manual_checks++; if(!ManualMatch(record,request)) return AZFail(error,"fixture_manual_request","invalid typed manual request");
      bool checked=Check(request,result,error);
      if(conversion_change) dollars_per_point=2;
      if(boundary_change) { account.positions[0].lots+=1; AZSealSnapshot(account,error); }
      return checked;
   }
   virtual bool SendManual(const AZManualRecord &record,const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)
   {
      if(!ManualMatch(record,request)) return AZFail(error,"fixture_manual_request","invalid typed manual send");
      // Independently read actual persisted bytes at the irreversible seam.
      AZState disk; AZError read_error; bool persisted=journal.Load(disk,read_error),found=false;
      for(int i=0;i<ArraySize(disk.manual);i++) if(disk.manual[i].amendment_id==request.comment && disk.manual[i].amendment_phase=="unknown" &&
         disk.manual[i].pending_sl==request.sl && disk.manual[i].consent.target==request.tp) found=true;
      bool sent=Send(request,result,error); durable=persisted && found; return sent;
   }
};
AZBEPolicy AZManagementPolicy(const AZBinding &binding)
{ AZBEPolicy p; p.binding=binding; p.id="explicit-test-config-42"; p.source_id="injected-verified-config"; p.version="v1"; p.reserve_per_lot.present=true; p.reserve_per_lot.value=10; return p; }
void AZManagementBars(AZBar &bars[],const int count,const long close,const bool rejection)
{
   ArrayResize(bars,count);
   for(int i=0;i<count;i++)
   {
      bars[i].id="be-"+IntegerToString(i)+"-"+IntegerToString(close); bars[i].timeframe="M5";
      bars[i].server_open=close-(count-i)*300; bars[i].server_close=bars[i].server_open+300;
      bars[i].open=rejection ? 1016 : 1000; bars[i].high=rejection ? 1020 : 1002; bars[i].low=rejection ? 1012 : 998; bars[i].close=rejection ? 1017 : 1000;
      bars[i].spread.present=true; bars[i].spread.value=1;
   }
   if(rejection) { bars[count-1].open=1021; bars[count-1].high=1022; bars[count-1].low=1015; bars[count-1].close=1018; }
}
void AZManagementReady(CAZManagementBroker &broker,CAZMutableState &shared,AZReadiness &ready,const long generation)
{
   AZError error; long now=broker.account.server_epoch; broker.account.observed_msc=(long)GetTickCount64(); broker.account.quote.server_epoch=now;
   for(int i=0;i<ArraySize(broker.account.positions);i++) { broker.account.positions[i].quote=broker.account.quote; broker.account.positions[i].quote.server_epoch=now; }
   AZSealSnapshot(broker.account,error); broker.history.until_server=now; AZRiskSealHistory(broker.history);
   ready.ownership.generation=generation; ready.reconciliation.owner_generation=generation; ready.reconciliation.state_sequence=shared.value.journal.sequence;
   ready.reconciliation.snapshot_digest=broker.account.content_digest; ArrayResize(ready.reconciliation.position_tickets,ArraySize(broker.account.positions));
   for(int i=0;i<ArraySize(broker.account.positions);i++) ready.reconciliation.position_tickets[i]=broker.account.positions[i].ticket;
   int last=ArraySize(shared.value.feed.m5)-1; ready.inputs.completed_server=shared.value.feed.m5[last].server_close;
   ready.inputs.last_bar_id=shared.value.feed.m5[last].id; ready.inputs.observed_msc=broker.account.observed_msc;
   AZPrepareReadiness(broker.account,shared.value,ready,error);
}
// These cases exercise management of two separately admitted fills. Their
// synthetic daily headroom must accommodate the new1000USD price budget plus
// unchanged42USD/lot costs. The production100k account/rules are not changed.
void AZManagementMultiEntryHeadroom(CAZManagementBroker &broker,AZReadiness &ready)
{
   AZError error; broker.account.balance=200000; broker.account.equity=200000; broker.account.free_margin=200000;
   broker.history.opening_balance=200000; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
   ready.daily.starting_balance=200000; ready.daily.starting_equity=200000; ready.daily.loss_floor=194000;
   ready.daily.ledger_digest=broker.history.ledger_digest;
}
void AZManagementBotCases()
{
   CAZManagementBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence; AZError error;
   AZRiskFixture(broker,shared.value,setup,costs,ready,evidence); shared.value.journal.sequence=0; AZManagementMultiEntryHeadroom(broker,ready);
   CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(shared.value.envelope.binding,error),"be_bot_owner");
   CAZJournal journal; AZAssert(journal.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(owner),error) && journal.Create(shared.value,error),"be_bot_journal");
   broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true;
   AZManagementReady(broker,shared,ready,owner.Generation());
   CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetBEPolicy(AZManagementPolicy(shared.value.envelope.binding)); executor.SetReadiness(ready,broker.history.from_server);
   AZSetup setups[]; ArrayResize(setups,2); setups[0]=setup;
   setups[1]=AZStateSetup("be-other",900,901,AZH1Epoch(setup.inversion_time)); setups[1].envelope.binding=setup.envelope.binding;
   setups[1].entry=1000; setups[1].stop=900; setups[1].target=1225; setups[1].atr=40;
   AZDecision decisions[]; datetime now=(datetime)AZH1Epoch(setup.inversion_time); AZEvent events[];
   bool entered=executor.EnterBatch(setups,now,decisions,error);
   AZAssert(entered && ArraySize(shared.value.positions)==2,"two_be_positions_have_independent_original_fills");
   if(ArraySize(shared.value.positions)!=2) return;
   AZAssert(shared.value.positions[0].original_atr==4 && shared.value.positions[1].original_atr==40 && shared.value.positions[0].initial_stop==950 && shared.value.positions[1].initial_stop==900,"original_atr_and_risk_frozen_per_ticket");
   long close=broker.account.server_epoch+2100; AZBar bars[]; AZManagementBars(bars,7,close,true);
   for(int i=0;i<7;i++) { bars[i].open+=60; bars[i].high+=60; bars[i].low+=60; bars[i].close+=60; }
   broker.account.server_epoch=close; broker.account.quote.bid=1078; broker.account.quote.ask=1079;
   ArrayResize(shared.value.feed.m5,7); for(int i=0;i<7;i++) shared.value.feed.m5[i]=bars[i];
   // Daily entry evidence and ENTRY economics expire independently from BE.
   ready.daily.valid_until_server=1; broker.account.economics[0].valid_until=1;
   AZState next=shared.value; AZAssert(AZManagementCommit(GetPointer(journal),GetPointer(shared),next,error),"bot_feed_shared_transaction");
   AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server);
   CAZManagement manager(GetPointer(broker),GetPointer(journal),GetPointer(shared),GetPointer(executor)); manager.SetReadiness(ready);
   int before=broker.sends; bool managed=manager.Process(bars,(datetime)(close-7200),events,error);
   AZAssert(!managed && error.code=="management_waits_reconciliation" && broker.sends==before+1 && broker.last.action==TRADE_ACTION_SLTP && broker.last.position==1001 && broker.durable,"only_eligible_bot_ticket_amends_while_later_waits");
   AZAssert(shared.value.positions[0].prior_above_one && !shared.value.positions[1].prior_above_one && !shared.value.positions[1].be_armed,"one_ticket_never_arms_another");
   AZAssert(broker.last.sl==1010 && broker.last.tp==1112.5 && broker.last.volume==0,"bot_original_cost_aware_be_tp_lots_unchanged");
   if(broker.sends==before+1)
      for(int i=0;i<ArraySize(broker.account.positions);i++) if(broker.account.positions[i].ticket==(string)broker.last.position)
         az_management_bot_ids="["+AZJsonString(broker.account.positions[i].identifier)+"]";
   AZAssert(executor.Reconcile((datetime)(close-7200),events,error),"bot_be_server_reconciliation");
   AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server); manager.SetReadiness(ready);
   manager.Process(bars,(datetime)(close-7200),events,error); AZAssert(broker.sends==before+1,"same_closed_bar_never_resends_bot_be");
}
void AZManagementIndependentBotCase()
{
   CAZManagementBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence; AZError error;
   AZRiskFixture(broker,shared.value,setup,costs,ready,evidence); AZManagementMultiEntryHeadroom(broker,ready); AZBinding binding=shared.value.envelope.binding; binding.magic="9800";
   shared.value.envelope.binding=binding; shared.value.journal.sequence=0; broker.account.envelope.binding=binding; broker.account.quote.envelope.binding=binding;
   broker.account.economics[0].spec.envelope.binding=binding; broker.history.envelope.binding=binding; setup.envelope.binding=binding;
   ready.envelope.binding=binding; ready.clock.envelope.binding=binding; ready.inputs.binding=binding; ready.calendar.binding=binding; ready.ownership.binding=binding; ready.reconciliation.binding=binding; ready.daily.envelope.binding=binding;
   CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(binding,error),"independent_bot_owner");
   CAZJournal journal; AZAssert(journal.Configure(AZStateRoot(),binding,GetPointer(owner),error) && journal.Create(shared.value,error),"independent_bot_journal");
   broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true; AZManagementReady(broker,shared,ready,owner.Generation());
   CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server); executor.SetBEPolicy(AZManagementPolicy(binding));
   AZSetup setups[]; ArrayResize(setups,2); setups[0]=setup; setups[1]=AZStateSetup("independent",900,901,AZH1Epoch(setup.inversion_time)); setups[1].envelope.binding=binding;
   setups[1].entry=1000; setups[1].stop=900; setups[1].target=1225; setups[1].atr=4; AZDecision decisions[]; AZEvent events[];
   AZAssert(executor.EnterBatch(setups,(datetime)AZH1Epoch(setup.inversion_time),decisions,error) && ArraySize(shared.value.positions)==2,"independent_bot_two_owned_positions");
   if(ArraySize(shared.value.positions)!=2) return;
   long close=broker.account.server_epoch+2100; AZBar bars[]; AZManagementBars(bars,7,close,true);
   for(int i=0;i<7;i++) { bars[i].open+=160; bars[i].high+=160; bars[i].low+=160; bars[i].close+=160; }
   broker.account.server_epoch=close; broker.account.quote.bid=1178; broker.account.quote.ask=1179;
   AZState next=shared.value; next.positions[0].be_policy.reserve_per_lot.present=false;
   ArrayResize(next.feed.m5,7); for(int i=0;i<7;i++) next.feed.m5[i]=bars[i]; AZManagementCommit(GetPointer(journal),GetPointer(shared),next,error);
   AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server);
   CAZManagement manager(GetPointer(broker),GetPointer(journal),GetPointer(shared),GetPointer(executor)); manager.SetReadiness(ready);
   int before=broker.sends; bool managed=manager.Process(bars,(datetime)(close-7200),events,error);
   AZAssert(!managed && error.code=="be_reserve_policy_missing" && broker.sends==before+1 && broker.last.position==1002 && broker.last.action==TRADE_ACTION_SLTP,"missing_first_bot_policy_does_not_starve_second_ticket");
   AZAssert(!shared.value.positions[0].prior_above_one && shared.value.positions[1].prior_above_one && ArraySize(events)>=1,"per_ticket_error_retains_original_and_reports_later_success");
}
void AZManagementPolicyCaptureCases()
{
   for(int mode=0;mode<4;mode++)
   {
      CAZManagementBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence; AZError error;
      AZRiskFixture(broker,shared.value,setup,costs,ready,evidence); AZBinding binding=shared.value.envelope.binding; binding.magic=IntegerToString(9700+mode);
      shared.value.envelope.binding=binding; shared.value.journal.sequence=0; broker.account.envelope.binding=binding; broker.account.quote.envelope.binding=binding;
      broker.account.economics[0].spec.envelope.binding=binding; broker.history.envelope.binding=binding; setup.envelope.binding=binding;
      ready.envelope.binding=binding; ready.clock.envelope.binding=binding; ready.inputs.binding=binding; ready.calendar.binding=binding;
      ready.ownership.binding=binding; ready.reconciliation.binding=binding; ready.daily.envelope.binding=binding;
      CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(binding,error),"policy_owner_"+IntegerToString(mode));
      CAZJournal journal; AZAssert(journal.Configure(AZStateRoot(),binding,GetPointer(owner),error) && journal.Create(shared.value,error),"policy_journal_"+IntegerToString(mode));
      broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true; AZManagementReady(broker,shared,ready,owner.Generation());
      CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
      AZBEPolicy policy=AZManagementPolicy(binding); if(mode!=1) executor.SetBEPolicy(policy);
      AZDecision decision; AZEvent events[]; datetime now=(datetime)AZH1Epoch(setup.inversion_time);
      AZAssert(executor.Enter(setup,now,decision,error),"policy_entry_prepared_"+IntegerToString(mode));
      policy.id="later-policy"; policy.reserve_per_lot.value=42; executor.SetBEPolicy(policy);
      bool captured=false;
      if(mode>=2)
      {
         journal.Close(); AZState recovered; bool loaded=journal.Load(recovered,error); shared.value=recovered;
         CAZExecutor restarted(GetPointer(broker),GetPointer(journal),GetPointer(shared)); restarted.SetReadiness(ready,broker.history.from_server);
         if(mode==3) restarted.SetBEPolicy(policy);
         captured=loaded && restarted.Reconcile(now,events,error);
      }
      else captured=executor.Reconcile(now,events,error);
      AZAssert(captured && ArraySize(shared.value.positions)==1 && shared.value.positions[0].be_policy.reserve_per_lot.present==(mode!=1) &&
         (mode==1 || (shared.value.positions[0].be_policy.reserve_per_lot.value==10 && shared.value.positions[0].be_policy.id=="explicit-test-config-42")),
         "entry_policy_frozen_before_send_and_survives_changed_or_absent_restart_"+IntegerToString(mode));
   }
}
void AZManagementManualCases()
{
   for(int mode=0;mode<32;mode++)
   {
      CAZManagementBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence; AZError error;
      AZRiskFixture(broker,shared.value,setup,costs,ready,evidence); AZBinding binding=shared.value.envelope.binding; binding.magic=IntegerToString(9600+mode);
      shared.value.envelope.binding=binding; shared.value.journal.sequence=0; broker.account.envelope.binding=binding;
      broker.account.quote.envelope.binding=binding; broker.account.economics[0].spec.envelope.binding=binding; broker.history.envelope.binding=binding;
      ready.envelope.binding=binding; ready.clock.envelope.binding=binding; ready.inputs.binding=binding; ready.calendar.binding=binding; ready.ownership.binding=binding; ready.reconciliation.binding=binding;
      long adopted=broker.account.server_epoch; AZBar history[]; AZManagementBars(history,15,adopted,false);
      ArrayResize(shared.value.feed.m5,15); for(int i=0;i<15;i++) shared.value.feed.m5[i]=history[i];
      AZBrokerPosition live; live.ticket="3000"; live.identifier="4000"; live.symbol="NAS100"; live.magic="987654321"; live.direction="long";
      live.lots=2; live.entry=1000; live.stop=995; live.target=0; live.opened_server=adopted-3600; live.accrued_swap=-4;
      live.quote=broker.account.quote; live.spec=broker.account.economics[0].spec; live.quote_ready=true; live.spec_ready=true; live.valuation_ready=true;
      ArrayResize(broker.account.positions,(mode==0 || mode==31) ? 2 : 1); broker.account.positions[0]=live;
      if(mode==0 || mode==31)
      {
         AZBrokerPosition other=live; other.ticket="3001"; other.identifier="4001"; other.magic="0"; other.stop=994; other.target=1234; other.lots=3;
         broker.account.positions[1]=other;
      }
      CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(binding,error),"manual_owner_"+IntegerToString(mode));
      CAZExecutionFile file; file.broker=GetPointer(broker);
      CAZJournal journal; AZAssert(journal.Configure(AZStateRoot(),binding,GetPointer(owner),error,GetPointer(file)) && journal.Create(shared.value,error),"manual_journal_"+IntegerToString(mode));
      broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true;
      AZManagementReady(broker,shared,ready,owner.Generation());
      CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
      CAZManualBE manager(GetPointer(broker),GetPointer(journal),GetPointer(shared),GetPointer(executor)); manager.SetReadiness(ready);
      AZManualConsent c; c.envelope.binding=binding; c.id="consent-"+IntegerToString(mode); c.confirmed=true;
      c.ticket=live.ticket; c.identifier=live.identifier; c.symbol=live.symbol; c.magic=live.magic; c.direction=live.direction;
      c.lots=live.lots; c.entry=live.entry; c.current_stop=live.stop; c.target=live.target; c.initial_stop=990; c.original_atr=4; c.original_tick_size=0.01;
      c.confirmed_server=adopted; c.expires_server=adopted+60; c.be_policy=AZManagementPolicy(binding);
      if(mode==1) { c.confirmed_server-=61; c.expires_server-=61; }
      if(mode==2) { c.confirmed_server++; c.expires_server++; }
      if(mode==3) { c.confirmed_server-=60; c.expires_server-=60; }
      if(mode==4) c.confirmed=false;
      if(mode==5) c.initial_stop=1001;
      if(mode==6) c.lots=3;
      if(mode==7) ArrayResize(shared.value.feed.m5,14);
      if(mode==8) shared.value.feed.m5[2].server_open++;
      if(mode==9) c.original_atr=5;
      if(mode==10) c.be_policy.reserve_per_lot.present=false;
      if(mode==11) c.magic=binding.magic;
      bool accepted=manager.Adopt(c,error); bool deny=(mode==1 || mode==2 || (mode>=4 && mode<=11));
      AZAssert(accepted!=deny,"manual_adoption_rule_"+IntegerToString(mode));
      if(deny) { AZAssert(ArraySize(shared.value.manual)==0 && broker.sends==0,"rejected_consent_never_published_or_sent_"+IntegerToString(mode)); continue; }
      AZAssert(shared.value.manual[0].consent.initial_stop==990 && shared.value.manual[0].expected_stop==995 && shared.value.manual[0].consent.target==0 && ArraySize(shared.value.positions)==0 && ArraySize(shared.value.intents)==0,"manual_original_sl_independent_and_no_bot_history_"+IntegerToString(mode));
      if(mode==12)
      {
         AZAssert(manager.Release(c.id,error) && broker.sends==0 && broker.account.positions[0].stop==995,"release_keeps_server_protection");
         c.id="readopted"; AZAssert(manager.Adopt(c,error) && ArraySize(shared.value.manual)==2 && shared.value.manual[0].status=="released","explicit_readoption_retains_prior_consent"); continue;
      }
      if(mode==31)
      {
         AZManualConsent second=c; second.id="second-consent"; second.ticket="3001"; second.identifier="4001"; second.magic="0";
         second.current_stop=994; second.target=1234; second.lots=3;
         AZAssert(manager.Adopt(second,error),"second_manual_explicit_consent");
         AZState missing=shared.value; missing.manual[0].consent.be_policy.reserve_per_lot.present=false;
         AZManagementCommit(GetPointer(journal),GetPointer(shared),missing,error);
      }
      long close=adopted+2100; AZBar bars[]; AZManagementBars(bars,7,close,true);
      broker.account.server_epoch=close+(mode==19 ? 16 : 0); broker.account.quote.bid=1018; broker.account.quote.ask=1019;
      ArrayResize(shared.value.feed.m5,7); for(int i=0;i<7;i++) shared.value.feed.m5[i]=bars[i];
      AZState next=shared.value; AZManagementCommit(GetPointer(journal),GetPointer(shared),next,error);
      if(mode==13) broker.account.positions[0].stop=994;
      if(mode==14) broker.account.positions[0].target=1100;
      if(mode==15) broker.account.positions[0].lots=1;
      if(mode==16) { broker.auto_fill=false; broker.unknown=true; }
      if(mode==17) ready.observe=true;
      if(mode==18) broker.account.expert_allowed=false;
      if(mode==20)
      { ArrayResize(ready.calendar.events,1); ready.calendar.events[0].id="news"; ready.calendar.events[0].currency="USD"; ready.calendar.events[0].from_utc=close-7200; ready.calendar.events[0].until_utc=close-7200+600; }
      if(mode==21) { ready.daily.valid_until_server=1; broker.account.economics[0].valid_until=1; }
      if(mode==22) broker.fail_profit=true;
      if(mode==23) broker.reject_check=true;
      if(mode==24) { file.change=6; file.armed=true; }
      if(mode==25) broker.boundary_change=true;
      if(mode==22 || mode==26 || mode==29)
      {
         AZState retained=shared.value; retained.manual[0].earned=true;
         if(mode==26) retained.manual[0].consent.be_policy.reserve_per_lot.present=false;
         AZManagementCommit(GetPointer(journal),GetPointer(shared),retained,error);
      }
      if(mode==29) broker.wrong_sign=true;
      if(mode==30) broker.conversion_change=true;
      if(mode==27) { bars[3].server_open++; }
      if(mode==28) { for(int i=0;i<7;i++) bars[i].high=bars[i].high==1022 ? 1020 : bars[i].high; }
      AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server); manager.SetReadiness(ready);
      AZEvent events[]; bool processed=manager.Process(bars,(datetime)(broker.account.server_epoch-7200),events,error);
      bool send=(mode==0 || mode==3 || mode==16 || mode==21 || mode==31);
      AZAssert(broker.sends==(send ? 1 : 0),"manual_send_guard_"+IntegerToString(mode));
      if(mode==0)
      {
         if(broker.sends>0) az_management_manual_actions="["+AZJsonString(EnumToString(broker.last.action))+"]";
         AZAssert(broker.account.positions[1].ticket=="3001" && broker.account.positions[1].stop==994 && broker.account.positions[1].target==1234 &&
            broker.account.positions[1].lots==3 && ArraySize(shared.value.manual)==1,"unadopted_manual_ticket_remains_unmanaged");
      }
      if(mode==31)
      {
         AZAssert(!processed && error.code=="be_reserve_policy_missing" && broker.sends==1 && broker.last.position==3001 && broker.last.tp==1234 && broker.last.magic==0,
            "missing_first_manual_policy_does_not_starve_second_ticket");
         continue;
      }
      if(send)
      {
         AZAssert(processed && broker.durable && broker.last.action==TRADE_ACTION_SLTP && broker.last.magic==987654321 && broker.last.tp==0 && broker.last.sl==1012 && broker.last.volume==0 && broker.last.position==3000,"manual_sltp_only_cost_aware_exact_identity_"+IntegerToString(mode));
         AZAssert(!manager.Release(c.id,error),"unresolved_manual_release_denied_"+IntegerToString(mode));
         if(mode==16)
         {
            journal.Close(); AZState recovered;
            AZAssert(journal.Load(recovered,error) && recovered.manual[0].amendment_phase=="unknown" && recovered.manual[0].pending_sl==1012 &&
               recovered.manual[0].consent.magic=="987654321" && recovered.manual[0].consent.initial_stop==990 && recovered.manual[0].consent.original_atr==4 && recovered.manual[0].consent.lots==2,"literal_manual_unknown_disk_recovery");
            shared.value=recovered;
            CAZExecutor restarted(GetPointer(broker),GetPointer(journal),GetPointer(shared)); restarted.SetReadiness(ready,broker.history.from_server);
            AZAssert(!restarted.AmendManual(c.id,1012,error) && broker.sends==1 && !restarted.Reconcile((datetime)(close-7200),events,error),"restart_unknown_never_resends");
            broker.account.positions[0].stop=1012; AZManagementReady(broker,shared,ready,owner.Generation()); restarted.SetReadiness(ready,broker.history.from_server);
            AZAssert(restarted.Reconcile((datetime)(close-7200),events,error) && shared.value.manual[0].status=="be_set" && shared.value.manual[0].amendment_phase=="filled" && broker.sends==1,"exact_manual_server_proof_resolves_unknown");
         }
         else
         {
            AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server);
            AZAssert(executor.Reconcile((datetime)(close-7200),events,error) && shared.value.manual[0].status=="be_set" && broker.sends==1,"manual_server_be_confirmation_"+IntegerToString(mode));
         }
      }
      if(mode==24) AZAssert(!processed && !shared.value.manual[0].earned && shared.value.manual[0].managed_close==adopted,"failed_commit_never_publishes_management");
      if(mode==22 || mode==26 || mode==29) AZAssert(!processed && shared.value.manual[0].earned && shared.value.manual[0].consent.original_atr==4 && shared.value.manual[0].managed_close==adopted,"missing_cost_evidence_preserves_original_and_earned_"+IntegerToString(mode));
      if(mode==19) { AZAssert(shared.value.manual[0].earned && shared.value.manual[0].managed_close==close,"downtime_walks_earned_only"); manager.Process(bars,(datetime)(broker.account.server_epoch-7200),events,error); AZAssert(broker.sends==0,"old_rejection_not_replayed"); }
      if(mode>=13 && mode<=15) AZAssert(shared.value.manual[0].status=="blocked","edited_position_requires_release_reconfirmation_"+IntegerToString(mode));
   }
}
void AZManagementWalkCases()
{
   AZBar bars[]; long close=(long)D'2026.01.06 04:35'; AZManagementBars(bars,7,close,true);
   AZPositionState p; p.direction="short"; p.entry=1000; p.initial_stop=1010; p.current_stop=1010; p.original_atr=4; p.original_tick_size=0.01;
   p.management_start=close-2100; p.managed_close=p.management_start;
   for(int i=0;i<7;i++) { double open=bars[i].open,high=bars[i].high,low=bars[i].low,closing=bars[i].close;
      bars[i].open=2000-open; bars[i].high=2000-low; bars[i].low=2000-high; bars[i].close=2000-closing; }
   AZBrokerPosition live; live.quote.spread=1; double sl=0; AZError error;
   bars[0].spread.present=false; AZPositionState staged=p;
   AZAssert(!AZBEWalk(bars,staged,live,10,close,sl,error) && error.code=="historical_short_close_spread_unavailable" && !p.prior_above_one,"historical_sell_spread_absence_never_zero");
   bars[0].spread.present=true; staged=p;
   AZAssert(AZBEWalk(bars,staged,live,10,close,sl,error) && staged.prior_above_one && sl==990,"historical_sell_ask_earned_and_cost_level");
   staged=p; AZAssert(AZBEWalk(bars,staged,live,10,close+16,sl,error) && staged.prior_above_one && sl==0,"sell_downtime_rejection_never_sent");
   staged=p; staged.management_start=close; staged.managed_close=close;
   AZAssert(AZBEWalk(bars,staged,live,10,close,sl,error) && !staged.prior_above_one && sl==0,"pre_adoption_closes_never_earn");
   AZManagementBars(bars,7,close,true); bars[6].high=1020;
   p.direction="long"; p.entry=1000; p.initial_stop=990; p.current_stop=990; p.prior_above_one=true;
   bool earned=false,proposal=AZBEProposal(bars,p,0,1,sl,earned);
   if(proposal) az_management_no_sweep="["+DoubleToString(sl,8)+"]";
   AZAssert(!proposal,"observed_one_r_without_sweep_has_no_amendment");
   AZManagementBars(bars,7,close,true);
   p.prior_above_one=false; p.management_start=bars[5].server_open+5; p.managed_close=p.management_start;
   staged=p; AZAssert(AZBEWalk(bars,staged,live,0,close,sl,error) && staged.prior_above_one && sl==1000,"bot_containing_fill_bar_earns_before_next_rejection");
   staged=p;
   AZAssert(AZBEWalk(bars,staged,live,0,close,sl,error,true) && staged.prior_above_one && sl==0,"manual_containing_adoption_bar_never_earns_before_rejection");
   staged=p; staged.management_start=close; staged.managed_close=close;
   AZAssert(AZBEWalk(bars,staged,live,0,close,sl,error) && !staged.prior_above_one && sl==0,"manual_does_not_replay_pre_adoption_earned_closes");
   CAZNativeBroker native; AZManualRecord record; MqlTradeRequest request; MqlTradeCheckResult check; MqlTradeResult result; ZeroMemory(request);
   AZAssert(!native.CheckManual(record,request,check,error) && !native.SendManual(record,request,result,error),"ordinary_native_manual_adapter_never_armed");
}
long AZManagementObservedClose(const AZState &state,const bool manual,const string identifier)
{
   if(manual) { for(int i=0;i<ArraySize(state.manual);i++) if(state.manual[i].consent.identifier==identifier) return state.manual[i].managed_close; }
   else { for(int i=0;i<ArraySize(state.positions);i++) if(state.positions[i].identifier==identifier) return state.positions[i].managed_close; }
   return -1;
}
void AZManagementSerializedPass(const int family,const AZBar &bars[],const datetime now,CAZManagement &bot,CAZManualBE &manual)
{
   AZEvent events[]; AZError error;
   if(family==0) bot.Process(bars,now,events,error);
   if(family==1) manual.Process(bars,now,events,error);
   if(family==2) { bot.Process(bars,now,events,error); manual.Process(bars,now,events,error); }
   if(family==3) { manual.Process(bars,now,events,error); bot.Process(bars,now,events,error); }
}
void AZManagementSerializedCases()
{
   string families[4]={"bot","manual","bot_manual","manual_bot"},outcomes[4]={"resume","expire","unknown","conversion_expire"};
   for(int family=0;family<4;family++) for(int outcome=0;outcome<4;outcome++)
   {
      int mode=outcome==3 ? 20+family : family*3+outcome; string name=families[family]+"_"+outcomes[outcome];
      CAZManagementBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence; AZError error;
      AZRiskFixture(broker,shared.value,setup,costs,ready,evidence); if(family==0) AZManagementMultiEntryHeadroom(broker,ready); AZBinding binding=shared.value.envelope.binding; binding.magic=IntegerToString(9900+mode);
      shared.value.envelope.binding=binding; shared.value.journal.sequence=0; broker.account.envelope.binding=binding; broker.account.quote.envelope.binding=binding;
      broker.account.economics[0].spec.envelope.binding=binding; broker.history.envelope.binding=binding; setup.envelope.binding=binding;
      ready.envelope.binding=binding; ready.clock.envelope.binding=binding; ready.inputs.binding=binding; ready.calendar.binding=binding;
      ready.ownership.binding=binding; ready.reconciliation.binding=binding; ready.daily.envelope.binding=binding;
      long adopted=broker.account.server_epoch; AZBar history[]; AZManagementBars(history,15,adopted,false);
      ArrayResize(shared.value.feed.m5,15); for(int i=0;i<15;i++) shared.value.feed.m5[i]=history[i];
      CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(binding,error),"serialized_owner_"+name);
      CAZJournal journal; AZAssert(journal.Configure(AZStateRoot(),binding,GetPointer(owner),error) && journal.Create(shared.value,error),"serialized_journal_"+name);
      broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true; AZManagementReady(broker,shared,ready,owner.Generation());
      CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server); executor.SetBEPolicy(AZManagementPolicy(binding));
      int bots=family==0 ? 2 : (family==1 ? 0 : 1),manuals=family==1 ? 2 : (family==0 ? 0 : 1);
      if(bots>0)
      {
         AZSetup setups[]; ArrayResize(setups,bots); setups[0]=setup;
         if(bots==2) { setups[1]=AZStateSetup("serialized-second",900,901,AZH1Epoch(setup.inversion_time)); setups[1].envelope.binding=binding; setups[1].entry=1000; setups[1].stop=900; setups[1].target=1225; setups[1].atr=4; }
         AZDecision decisions[]; AZAssert(executor.EnterBatch(setups,(datetime)AZH1Epoch(setup.inversion_time),decisions,error) && ArraySize(shared.value.positions)==bots,"serialized_original_bot_entries_"+name);
      }
      for(int i=0;i<manuals;i++)
      {
         AZBrokerPosition p; p.ticket=IntegerToString(3000+i); p.identifier=IntegerToString(4000+i); p.magic=i==0 ? "987654321" : "0";
         p.symbol="NAS100"; p.direction="long"; p.lots=2; p.entry=1000; p.stop=995; p.target=i==0 ? 0 : 1234; p.opened_server=adopted-3600;
         p.quote=broker.account.quote; p.spec=broker.account.economics[0].spec; p.quote_ready=true; p.spec_ready=true; p.valuation_ready=true;
         int n=ArraySize(broker.account.positions); ArrayResize(broker.account.positions,n+1); broker.account.positions[n]=p;
      }
      AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server);
      CAZManagement bot(GetPointer(broker),GetPointer(journal),GetPointer(shared),GetPointer(executor)); bot.SetReadiness(ready);
      CAZManualBE manual(GetPointer(broker),GetPointer(journal),GetPointer(shared),GetPointer(executor)); manual.SetReadiness(ready);
      for(int i=0;i<manuals;i++)
      {
         AZManualConsent c; c.envelope.binding=binding; c.id="serialized-"+name+"-"+IntegerToString(i); c.ticket=IntegerToString(3000+i); c.identifier=IntegerToString(4000+i);
         c.magic=i==0 ? "987654321" : "0"; c.symbol="NAS100"; c.direction="long"; c.lots=2; c.entry=1000; c.current_stop=995; c.target=i==0 ? 0 : 1234;
         c.initial_stop=990; c.original_atr=4; c.original_tick_size=0.01; c.confirmed=true; c.confirmed_server=adopted; c.expires_server=adopted+60; c.be_policy=AZManagementPolicy(binding);
         AZAssert(manual.Adopt(c,error),"serialized_explicit_manual_consent_"+name+"-"+IntegerToString(i));
      }
      bool first_manual=family==1 || family==3,second_manual=family==1 || family==2;
      string first_ticket=first_manual ? "3000" : "1001",second_ticket=second_manual ? (family==1 ? "3001" : "3000") : (family==0 ? "1002" : "1001");
      string first_id=first_manual ? "4000" : "901",second_id=second_manual ? (family==1 ? "4001" : "4000") : (family==0 ? "902" : "901");
      long before=AZManagementObservedClose(shared.value,second_manual,second_id),close=adopted+2100;
      AZBar bars[]; AZManagementBars(bars,7,close,true); for(int i=0;i<7;i++) { bars[i].open+=90; bars[i].high+=90; bars[i].low+=90; bars[i].close+=90; }
      broker.account.server_epoch=close; broker.account.quote.bid=1108; broker.account.quote.ask=1109;
      if(outcome==3) { broker.account.server_epoch+=14; broker.conversion_delay=2; }
      AZState next=shared.value; ArrayResize(next.feed.m5,7); for(int i=0;i<7;i++) next.feed.m5[i]=bars[i]; AZManagementCommit(GetPointer(journal),GetPointer(shared),next,error);
      if(outcome==2) { broker.auto_fill=false; broker.unknown=true; }
      AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server); bot.SetReadiness(ready); manual.SetReadiness(ready);
      AZManagementSerializedPass(family,bars,(datetime)(broker.account.server_epoch-7200),bot,manual);
      if(outcome==3)
      {
         bool cancelled=false;
         if(first_manual) { for(int i=0;i<ArraySize(shared.value.manual);i++) if(shared.value.manual[i].consent.identifier==first_id) cancelled=shared.value.manual[i].amendment_phase=="cancelled"; }
         else { for(int i=0;i<ArraySize(shared.value.intents);i++) if(shared.value.intents[i].action=="sltp" && shared.value.intents[i].position_id==first_id) cancelled=shared.value.intents[i].status=="cancelled"; }
         AZAssert(broker.ProtectionSends(first_ticket)==0 && broker.ProtectionSends(second_ticket)==0 && cancelled && broker.account.server_epoch==close+16,
            "final_conversion_cannot_send_expired_"+name);
         AZState disk; AZAssert(journal.Load(disk,error) && ArraySize(disk.positions)==bots && ArraySize(disk.manual)==manuals,"conversion_expiry_preserves_original_state_"+name);
         continue;
      }
      bool retained=AZManagementObservedClose(shared.value,second_manual,second_id)==before;
      AZAssert(broker.ProtectionSends(first_ticket)==1 && broker.ProtectionSends(second_ticket)==0,"serialized_first_actual_send_second_waits_"+name);
      AZAssert(retained && AZManagementObservedClose(shared.value,first_manual,first_id)==close,"serialized_unsent_close_not_consumed_"+name);
      AZState disk; AZAssert(journal.Load(disk,error) && AZManagementObservedClose(disk,second_manual,second_id)==before,"serialized_unsent_close_retained_on_disk_"+name);
      broker.account.server_epoch=close+1; AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server); bot.SetReadiness(ready); manual.SetReadiness(ready);
      AZManagementSerializedPass(family,bars,(datetime)(close+1-7200),bot,manual);
      int waiting=broker.ProtectionSends(second_ticket);
      AZAssert(waiting==0 && broker.ProtectionSends(first_ticket)==1 && AZManagementObservedClose(shared.value,second_manual,second_id)==before,"serialized_unknown_still_blocks_without_consuming_"+name);
      AZEvent events[]; bool unknown_waits=true;
      if(outcome==2)
      {
         unknown_waits=!executor.Reconcile((datetime)(close+1-7200),events,error);
         AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server); bot.SetReadiness(ready); manual.SetReadiness(ready);
         AZManagementSerializedPass(family,bars,(datetime)(close+1-7200),bot,manual);
         unknown_waits=unknown_waits && broker.ProtectionSends(second_ticket)==0 && AZManagementObservedClose(shared.value,second_manual,second_id)==before;
         AZAssert(unknown_waits,"serialized_unproved_actual_send_never_unlocks_second_"+name);
         for(int i=0;i<ArraySize(broker.account.positions);i++) if(broker.account.positions[i].ticket==first_ticket) broker.account.positions[i].stop=1010;
         broker.auto_fill=true; broker.unknown=false;
      }
      long resumed=close+(outcome==1 ? 16 : (outcome==2 ? 2 : 1)); broker.account.server_epoch=resumed;
      AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server);
      AZAssert(executor.Reconcile((datetime)(resumed-7200),events,error),"serialized_explicit_first_reconciliation_"+name);
      AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server); bot.SetReadiness(ready); manual.SetReadiness(ready);
      AZManagementSerializedPass(family,bars,(datetime)(resumed-7200),bot,manual);
      AZAssert(broker.ProtectionSends(second_ticket)==(outcome==1 ? 0 : 1) && broker.ProtectionSends(first_ticket)==1,"serialized_second_resumes_or_expires_original_close_"+name);
      AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server);
      AZAssert(executor.Reconcile((datetime)(resumed-7200),events,error),"serialized_final_reconciliation_"+name);
      broker.account.server_epoch=resumed+1; AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server); bot.SetReadiness(ready); manual.SetReadiness(ready);
      AZManagementSerializedPass(family,bars,(datetime)(resumed+1-7200),bot,manual);
      AZAssert(broker.ProtectionSends(first_ticket)==1 && broker.ProtectionSends(second_ticket)==(outcome==1 ? 0 : 1),"serialized_no_request_resends_"+name);
      if(StringLen(az_management_serialized)>0) az_management_serialized+=",";
      az_management_serialized+=AZJsonString(name)+":{\"first_send_count\":"+IntegerToString(broker.ProtectionSends(first_ticket))+",\"second_send_count\":"+IntegerToString(broker.ProtectionSends(second_ticket))+
         ",\"waiting_second_send_count\":"+IntegerToString(waiting)+",\"close_retained\":"+(retained ? "true" : "false")+",\"unknown_reconcile_waits\":"+(unknown_waits ? "true" : "false")+"}";
   }
}
string AZManagementCases()
{
   int before=az_failures; AZManagementPureVectors(); AZManagementWalkCases(); AZManagementBotCases(); AZManagementIndependentBotCase(); AZManagementPolicyCaptureCases(); AZManagementManualCases(); AZManagementSerializedCases();
   return "\"one_r_without_sweep\":{\"amendments\":"+az_management_no_sweep+"},\"two_position_be\":{\"amended_position_ids\":"+az_management_bot_ids+
      "},\"manual_be\":{\"request_actions\":"+az_management_manual_actions+
      "},\"serialized_be\":{"+az_management_serialized+"},\"management_guards\":{\"passed\":"+(az_failures==before ? "true" : "false")+"}";
}
#endif

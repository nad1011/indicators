#ifndef AZ03_EXECUTION_CASES_MQH
#define AZ03_EXECUTION_CASES_MQH
#include "Execution.mqh"
#include "RiskCases.mqh"
#include "Management.mqh"
int az_execution_two_positions=0;
class CAZExecutionBroker : public CAZFakeBroker
{
public:
   int sends,checks; bool durable,unknown,reject_check,auto_fill,empty_check_failure,refresh_uptime; double slippage,fill_fraction;
   CAZMutableState *shared; CAZJournal *journal; MqlTradeRequest last;
   CAZExecutionBroker() { sends=0; checks=0; durable=false; unknown=false; reject_check=false; shared=NULL; journal=NULL; auto_fill=false; empty_check_failure=false; refresh_uptime=false; slippage=0; fill_fraction=1; ZeroMemory(last); }
   virtual bool Snapshot(AZAccountSnapshot &value,AZError &error)
   { if(refresh_uptime) { Sleep(2); account.observed_msc=(long)GetTickCount64(); AZSealSnapshot(account,error); } return CAZFakeBroker::Snapshot(value,error); }
   virtual bool Check(const MqlTradeRequest &request,MqlTradeCheckResult &result,AZError &error)
   { checks++; ZeroMemory(result); if(empty_check_failure) return false; result.retcode=reject_check ? TRADE_RETCODE_INVALID_STOPS : TRADE_RETCODE_DONE; return !reject_check; }
   bool DurableIntent(const string id)
   {
      int h=FileOpen(journal.Path(),FILE_READ|FILE_BIN|FILE_COMMON|FILE_SHARE_READ|FILE_SHARE_WRITE); if(h==INVALID_HANDLE) return false;
      AZState disk; bool valid=true;
      while(FileTell(h)<FileSize(h))
      {
         long tag=FileReadLong(h),sequence=FileReadLong(h),generation=FileReadLong(h); int n=FileReadInteger(h,INT_VALUE);
         if(tag!=0x415A30334A4E4C31 || n<=0 || !FileSeek(h,64,SEEK_CUR)) { valid=false; break; }
         uchar payload[]; ArrayResize(payload,n); if(FileReadArray(h,payload,0,n)!=(uint)n || FileReadLong(h)!=0x415A3033434F4D31 || FileReadLong(h)!=sequence) { valid=false; break; }
         CAZBinaryIO io; io.Decode(payload); if(!AZStateCodeAZState(io,disk) || !io.End()) { valid=false; break; }
      }
      FileClose(h); bool found=false;
      for(int i=0;i<ArraySize(disk.intents);i++) if(disk.intents[i].id==id && (disk.intents[i].status=="prepared" || disk.intents[i].status=="unknown")) found=true;
      return valid && found && disk.journal.sequence==journal.Sequence();
   }
   virtual bool Send(const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)
   {
      sends++; last=request; ZeroMemory(result);
      durable=DurableIntent(request.comment);
      if(auto_fill && request.action==TRADE_ACTION_SLTP)
      { for(int i=0;i<ArraySize(account.positions);i++) if(account.positions[i].ticket==(string)request.position) { account.positions[i].stop=request.sl; account.positions[i].target=request.tp; } AZSealSnapshot(account,error); result.retcode=TRADE_RETCODE_DONE; return true; }
      if(auto_fill)
      {
         string order=IntegerToString(700+sends),identifier=IntegerToString(900+sends); int n=ArraySize(history.orders); ArrayResize(history.orders,n+1);
         AZHistoryOrder o; o.ticket=order; o.position_id=identifier; o.symbol=request.symbol; o.magic=(string)request.magic; o.direction=request.type==ORDER_TYPE_BUY ? "long" : "short";
         o.comment=request.comment; o.status=fill_fraction==1 ? "filled" : "pending"; o.created_server=account.server_epoch; o.initial_lots=request.volume; o.remaining_lots=request.volume*(1-fill_fraction); o.stop=request.sl; o.target=request.tp; history.orders[n]=o;
         n=ArraySize(history.deals); ArrayResize(history.deals,n+1); AZCashDeal d; d.id=IntegerToString(800+sends); d.order_id=order; d.position_id=identifier;
         d.symbol=request.symbol; d.magic=(string)request.magic; d.reason="3"; d.kind="open"; d.direction=o.direction; d.lots=request.volume*fill_fraction; d.price=request.price+slippage; d.server_epoch=account.server_epoch; d.server_msc=d.server_epoch*1000; history.deals[n]=d;
         n=ArraySize(account.positions); ArrayResize(account.positions,n+1); AZBrokerPosition live; live.ticket=IntegerToString(1000+sends); live.identifier=identifier;
         live.symbol=request.symbol; live.magic=(string)request.magic; live.direction=o.direction; live.lots=d.lots; live.entry=d.price; live.stop=request.sl; live.target=request.tp;
         live.opened_server=account.server_epoch; live.quote=account.quote; live.spec=account.economics[0].spec; live.economics_id=account.economics[0].id;
         live.quote_ready=true; live.spec_ready=true; live.valuation_ready=true;
         live.remaining_price_loss=MathMax(0,(live.direction=="long" ? account.quote.bid-request.sl : request.sl-account.quote.ask)*live.lots*dollars_per_point);
         live.future_cost_reserve=AZFutureCosts(account.economics[0])*live.lots; live.margin=margin_per_lot*live.lots;
         account.positions[n]=live; account.margin+=live.margin; account.free_margin-=live.margin;
         AZRiskSealHistory(history); AZSealSnapshot(account,error); result.order=(ulong)StringToInteger(order); result.deal=(ulong)StringToInteger(d.id);
      }
      result.retcode=unknown ? TRADE_RETCODE_TIMEOUT : TRADE_RETCODE_DONE; if(!auto_fill) { result.order=701; result.deal=801; }
      return !unknown;
   }
};
class CAZExecutionFile : public CAZJournalFile
{
public:
   CAZExecutionBroker *broker; int change; bool armed; int write_index; int fail_write_index;
   CAZExecutionFile() { broker=NULL; change=0; armed=false; write_index=0; fail_write_index=0; }
   virtual bool Write(const uchar &bytes[])
   {
      // ROUND6 Stage 5: fail exactly one later Write, counting from when the
      // test sets fail_write_index (write_index reset by the test). This lets
      // a case let an earlier commit succeed and fail only a chosen later
      // commit, which the armed/change==6 seam cannot express: it fails the
      // first Write after arming. Existing armed/change behaviour is kept.
      if(fail_write_index>0) { write_index++; if(write_index==fail_write_index) { fail_write_index=0; return false; } }
      if(armed && change==6) { armed=false; return false; } return CAZJournalFile::Write(bytes);
   }
   virtual bool Flush()
   {
      if(armed && change==5) { armed=false; return false; }
      bool ok=CAZJournalFile::Flush(); if(!armed || change==0) return ok;
      armed=false; AZError error;
      if(change==1) broker.account.equity-=1;
      if(change==2) broker.account.margin+=1;
      if(change==4) broker.dollars_per_point=2;
      if(change==3) { ArrayResize(broker.account.orders,1); broker.account.orders[0].ticket="999"; broker.account.orders[0].symbol="NAS100"; broker.account.orders[0].lots=1; }
      AZSealSnapshot(broker.account,error); return ok;
   }
};
void AZExecutionReconciliationCases()
{
   for(int mode=0;mode<14;mode++)
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence; AZError error;
      AZRiskFixture(broker,shared.value,setup,costs,ready,evidence); AZBinding binding=shared.value.envelope.binding;
      binding.magic=IntegerToString(9300+mode); shared.value.envelope.binding=binding; shared.value.journal.sequence=0;
      broker.account.envelope.binding=binding; broker.account.quote.envelope.binding=binding; broker.account.economics[0].spec.envelope.binding=binding;
      setup.envelope.binding=binding; broker.history.envelope.binding=binding; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
      ready.envelope.binding=binding; ready.clock.envelope.binding=binding; ready.inputs.binding=binding; ready.calendar.binding=binding;
      ready.ownership.binding=binding; ready.reconciliation.binding=binding; ready.daily.envelope.binding=binding;
      CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(binding,error),"reconcile_owner_"+IntegerToString(mode));
      CAZJournal journal; AZAssert(journal.Configure(AZStateRoot(),binding,GetPointer(owner),error) && journal.Create(shared.value,error),"reconcile_journal_"+IntegerToString(mode));
      ready.ownership.generation=owner.Generation(); ready.reconciliation.owner_generation=owner.Generation(); ready.reconciliation.state_sequence=journal.Sequence();
      ready.reconciliation.snapshot_digest=broker.account.content_digest; ready.daily.snapshot_id=broker.account.id; AZPrepareReadiness(broker.account,shared.value,ready,error);
      broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true;
      if(mode==13) { setup.direction="short"; setup.stop=1049; }
      // High synthetic per-lot reserves would deny two fills on the100k
      // fixture. Give the concurrency case evidenced200k daily headroom;
      // initial-capital price risk remains the same1000USD per fill.
      if(mode==4)
      {
         broker.account.balance=200000; broker.account.equity=200000; broker.account.free_margin=200000;
         broker.history.opening_balance=200000; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
         evidence.envelope.binding=binding; evidence.starting_balance=200000; evidence.starting_equity=200000;
         evidence.current_ledger_balance=200000; evidence.ledger_digest=broker.history.ledger_digest;
         AZDailyBaseline(broker.history,broker.account,evidence,ready.daily,error);
         ready.reconciliation.snapshot_digest=broker.account.content_digest; AZPrepareReadiness(broker.account,shared.value,ready,error);
      }
      if(mode==1) broker.slippage=0.03;
      if(mode==2) broker.fill_fraction=0.5;
      if(mode==3) broker.account.balance=99450;
      if(mode==3)
      { AZCashDeal cash; cash.id="650"; cash.kind="withdrawal"; cash.cash=-550; cash.server_epoch=broker.account.server_epoch; cash.server_msc=cash.server_epoch*1000; ArrayResize(broker.history.deals,1); broker.history.deals[0]=cash; AZRiskSealHistory(broker.history); }
      if(mode==3) { broker.account.equity=99450; broker.account.free_margin=99450; AZSealSnapshot(broker.account,error); ready.daily.snapshot_id=broker.account.id; ready.reconciliation.snapshot_digest=broker.account.content_digest; AZPrepareReadiness(broker.account,shared.value,ready,error); }
      if(mode==10)
      { broker.account.balance+=1; broker.account.equity+=1; broker.account.free_margin+=1; AZSealSnapshot(broker.account,error); ready.daily.snapshot_id=broker.account.id; ready.reconciliation.snapshot_digest=broker.account.content_digest; AZPrepareReadiness(broker.account,shared.value,ready,error); }
      if(mode==11)
      {
         AZBrokerPosition manual; manual.ticket="3000"; manual.identifier="3001"; manual.magic="0"; manual.symbol="NAS100"; manual.direction="long";
         manual.entry=1000; manual.stop=950; manual.target=1112.5; manual.lots=1; manual.quote=broker.account.quote; manual.spec=broker.account.economics[0].spec; manual.economics_id=broker.account.economics[0].id;
         manual.quote_ready=true; manual.spec_ready=true; manual.valuation_ready=true; manual.remaining_price_loss=50; manual.future_cost_reserve=42; manual.margin=100;
         ArrayResize(broker.account.positions,1); broker.account.positions[0]=manual; AZSealSnapshot(broker.account,error); ready.daily.snapshot_id=broker.account.id; ready.reconciliation.snapshot_digest=broker.account.content_digest;
         ArrayResize(ready.reconciliation.position_tickets,1); ready.reconciliation.position_tickets[0]="3000"; AZPrepareReadiness(broker.account,shared.value,ready,error);
      }
      broker.refresh_uptime=mode==12;
      CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
      if(mode==5)
      {
         AZBEPolicy policy; policy.binding=binding; policy.id="execution-be-zero-reserve"; policy.source_id="explicit-fixture-config"; policy.version="v1";
         policy.reserve_per_lot.present=true; policy.reserve_per_lot.value=0; executor.SetBEPolicy(policy);
      }
      AZDecision decision; AZEvent events[]; datetime now=(datetime)AZH1Epoch(setup.inversion_time);
      if(mode==10 || mode==11)
      { bool denied=!executor.Enter(setup,now,decision,error); AZAssert(denied && broker.sends==0,mode==10 ? "entry_cash_mismatch_denied" : "entry_manual_volume_mismatch_denied"); continue; }
      AZAssert(executor.Enter(setup,now,decision,error),"reconcile_entry_"+IntegerToString(mode));
      bool reconciled=executor.Reconcile((datetime)((long)now+(mode==0 ? 60 : 0)),events,error);
      if(mode==2)
      {
         AZAssert(!reconciled && ArraySize(shared.value.positions)==1 && shared.value.positions[0].lots==10 && ArraySize(shared.value.consumed_regions)==1,"partial_fill_reserved_and_consumed");
         setup.id="second-partial"; executor.Enter(setup,now,decision,error); AZAssert(broker.sends==1,"partial_fill_blocks_next_send");
         broker.history.orders[0].status="cancelled"; AZRiskSealHistory(broker.history);
         AZAssert(executor.Reconcile(now,events,error) && shared.value.intents[0].status=="filled","partial_fill_cancel_remainder_resolves");
         continue;
      }
      AZAssert(reconciled && ArraySize(shared.value.positions)==1 && shared.value.positions[0].identifier=="901" && shared.value.positions[0].ticket=="1001" && shared.value.positions[0].order_id=="701","ticket_distinct_from_identifier_"+IntegerToString(mode));
      AZAssert(ArraySize(shared.value.consumed_regions)==1,"fill_consumes_region_"+IntegerToString(mode));
      if(mode==0) AZAssert(ArraySize(shared.value.consumed_regions)>0 && shared.value.consumed_regions[0].entered==(long)now,"region_uses_proven_fill_clock_after_delayed_reconcile");
      if(mode==0) AZAssert(ArraySize(events)==1 && events[0].name=="position_opened" && events[0].ticket=="1001","proven_fill_event_published_once");
      if(ArraySize(shared.value.positions)==0) continue;
      if(mode==13)
      {
         AZAssert(broker.account.positions[0].direction=="short" && broker.account.positions[0].remaining_price_loss==980 &&
            shared.value.positions[0].price_loss==1000 && broker.last.type==ORDER_TYPE_SELL,"sell_fill_valuation_uses_executable_ask");
      }
      if(mode==1)
      {
         AZAssert(broker.sends==2 && broker.last.action==TRADE_ACTION_SLTP && MathAbs(broker.last.tp-1112.60)<1e-8 && broker.last.sl==950,"actual_fill_outward_tp_correction");
         AZAssert(MathAbs(shared.value.positions[0].price_loss-1000.60)<1e-8 && shared.value.positions[0].initial_stop==950,"actual_fill_risk_overrun_preserved");
         AZAssert(executor.Reconcile(now,events,error) && shared.value.intents[1].status=="filled","amendment_server_proof_resolves");
         continue;
      }
      if(mode==0)
      {
         long seq=journal.Sequence(); AZAssert(executor.Reconcile(now,events,error) && journal.Sequence()==seq && ArraySize(events)==0,"duplicate_callback_idempotent");
         broker.account.positions[0].ticket="2001"; AZSealSnapshot(broker.account,error);
         AZAssert(executor.Reconcile(now,events,error) && shared.value.positions[0].ticket=="2001","identifier_survives_ticket_change");
         AZCashDeal d; d.id="811"; d.order_id="711"; d.position_id="901"; d.kind="close"; d.direction="short"; d.symbol="NAS100"; d.magic="0"; d.lots=0.5; d.price=1010;
         d.reason="4"; d.server_epoch=broker.account.server_epoch; d.server_msc=d.server_epoch*1000; ArrayResize(broker.history.deals,2); broker.history.deals[1]=d;
         broker.account.positions[0].lots=19.5; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
         AZAssert(executor.Reconcile(now,events,error) && shared.value.positions[0].lots==19.5 && shared.value.positions[0].closed_lots==0.5,"partial_exit_volume_reconciliation");
         AZAssert(ArraySize(events)==1 && events[0].name=="position_volume","partial_exit_event_published");
         AZAssert(executor.Reconcile((datetime)((long)now-1),events,error) && ArraySize(events)==0 && shared.value.positions[0].lots==19.5,"out_of_order_callback_uses_current_native_truth");
         ArrayResize(broker.account.positions,0); AZSealSnapshot(broker.account,error);
         AZAssert(!executor.Reconcile(now,events,error) && ArraySize(shared.value.positions)==1,"missing_live_ticket_not_exit_proof");
         broker.history.deals[1].lots=20; AZRiskSealHistory(broker.history);
         AZAssert(executor.Reconcile(now,events,error) && ArraySize(shared.value.positions)==0 && ArraySize(shared.value.consumed_regions)==1,"full_native_exit_retires_keeps_lock");
         AZAssert(ArraySize(events)==1 && events[0].name=="position_closed","full_exit_event_published_once");
      }
      if(mode==3)
      {
         AZSetup second=setup; second.id="second-budget"; second.s04.evidence_id="second-budget-evidence"; second.s04.campaign.low=1100; second.s04.campaign.high=1101; second.s04.campaign.id="disjoint-budget";
         executor.Enter(second,now,decision,error); AZAssert(broker.sends==1 && !decision.allowed,"serial_second_admission_refreshed_headroom");
      }
      if(mode==4)
      {
         AZSetup second=setup; second.id="second-enough"; second.s04.evidence_id="second-enough-evidence"; second.s04.campaign.low=1100; second.s04.campaign.high=1101; second.s04.campaign.id="disjoint-enough";
         AZAssert(executor.Enter(second,now,decision,error) && executor.Reconcile(now,events,error) && ArraySize(shared.value.positions)==2 && broker.sends==2,"two_disjoint_fills_no_numeric_cap");
         az_execution_two_positions=ArraySize(shared.value.positions);
      }
      if(mode==6)
      {
         ArrayResize(broker.history.orders,0); AZRiskSealHistory(broker.history);
         AZAssert(!executor.Reconcile(now,events,error) && error.code=="execution_order_missing","rotated_order_history_never_authorizes_existing_position");
      }
      if(mode==7)
      {
         broker.history.envelope.binding.login="2"; AZRiskSealHistory(broker.history);
         AZAssert(!executor.Reconcile(now,events,error) && ArraySize(shared.value.positions)==1,"wrong_history_binding_rejected");
      }
      if(mode==8)
      {
         broker.account.positions[0].stop=940; AZSealSnapshot(broker.account,error);
         AZAssert(!executor.Reconcile(now,events,error) && shared.value.positions[0].current_stop==950,"external_stop_change_requires_reconciliation");
      }
      if(mode==9)
      {
         AZBrokerPosition manual=broker.account.positions[0]; manual.ticket="3000"; manual.identifier="3001"; manual.magic="0";
         ArrayResize(broker.account.positions,2); broker.account.positions[1]=manual; AZSealSnapshot(broker.account,error);
         AZAssert(executor.Reconcile(now,events,error) && ArraySize(shared.value.positions)==1,"manual_position_never_auto_adopted");
         broker.account.positions[1].magic=binding.magic; AZSealSnapshot(broker.account,error);
         AZAssert(!executor.Reconcile(now,events,error) && ArraySize(shared.value.positions)==1,"unexplained_same_magic_position_rejected");
         ArrayResize(broker.account.positions,1); broker.history.orders[0].magic="0"; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
         AZAssert(!executor.Reconcile(now,events,error),"foreign_manual_order_cannot_claim_bot_intent");
      }
      if(mode==5)
      {
         broker.account.balance+=1; broker.account.equity+=1;
         broker.account.entry_ready=false; broker.account.entry_error.code="unsupported_manual_entry_valuation";
         broker.account.quote.bid=1020; broker.account.quote.ask=1021; broker.account.positions[0].quote=broker.account.quote;
         AZSealSnapshot(broker.account,error); shared.value.positions[0].prior_above_one=true; shared.value.positions[0].be_armed=true; shared.value.positions[0].be_signal_close=broker.account.server_epoch;
         AZBrokerHistory retained=broker.history; broker.history.orders[0].magic="0"; AZRiskSealHistory(broker.history);
         AZAssert(!executor.Amend("901",1000,1112.5,error) && broker.sends==1,"amend_requires_fresh_owned_native_history");
         broker.history=retained;
         AZAssert(executor.Amend("901",1000,1112.5,error) && broker.last.action==TRADE_ACTION_SLTP,"raw_entry_unready_allows_guarded_be");
         AZAssert(!executor.Amend("901",1001,1112.5,error) && broker.sends==2,"unknown_amendment_never_resends");
      }
   }
}
void AZExecutionReviewCases()
{
   for(int mode=0;mode<6;mode++)
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence; AZError error;
      AZRiskFixture(broker,shared.value,setup,costs,ready,evidence); AZBinding binding=shared.value.envelope.binding;
      binding.magic=IntegerToString(9500+mode); shared.value.envelope.binding=binding; shared.value.journal.sequence=0;
      broker.account.envelope.binding=binding; broker.account.quote.envelope.binding=binding; broker.account.economics[0].spec.envelope.binding=binding;
      setup.envelope.binding=binding; broker.history.envelope.binding=binding; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
      ready.envelope.binding=binding; ready.clock.envelope.binding=binding; ready.inputs.binding=binding; ready.calendar.binding=binding;
      ready.ownership.binding=binding; ready.reconciliation.binding=binding; ready.daily.envelope.binding=binding;
      CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(binding,error),"review_owner_"+IntegerToString(mode));
      CAZExecutionFile file; CAZJournal journal; file.broker=GetPointer(broker);
      AZAssert(journal.Configure(AZStateRoot(),binding,GetPointer(owner),error,GetPointer(file)) && journal.Create(shared.value,error),"review_journal_"+IntegerToString(mode));
      ready.ownership.generation=owner.Generation(); ready.reconciliation.owner_generation=owner.Generation(); ready.reconciliation.state_sequence=journal.Sequence();
      ready.reconciliation.snapshot_digest=broker.account.content_digest; ready.daily.snapshot_id=broker.account.id; AZPrepareReadiness(broker.account,shared.value,ready,error);
      broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true; broker.slippage=mode==2 ? 0.03 : 0;
      CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
      AZDecision decision; AZEvent events[]; datetime now=(datetime)AZH1Epoch(setup.inversion_time);
      AZAssert(executor.Enter(setup,now,decision,error),"review_entry_"+IntegerToString(mode));
      if(mode==2)
      {
         AZAssert(executor.Reconcile(now,events,error) && broker.sends==2 && broker.last.tp==1112.60,"review_legitimate_actual_fill_correction");
         AZAssert(executor.Reconcile(now,events,error),"review_actual_fill_correction_confirmed");
      }
      if(mode==0 || mode==5) broker.account.positions[0].stop=940;
      if(mode==1 || mode==2) broker.account.positions[0].target=1120;
      if(mode==3 || mode==4)
      {
         broker.history.deals[0].cash=-25; broker.history.deals[0].reason="3";
         AZCashDeal close; close.id="811"; close.order_id="711"; close.position_id="901"; close.kind="close"; close.direction="short";
         close.symbol="NAS100"; close.magic="0"; close.lots=20; close.price=1108.875; close.cash=2177.5; close.reason="4";
         close.server_epoch=broker.account.server_epoch+5; close.server_msc=close.server_epoch*1000+123;
         ArrayResize(broker.history.deals,2); broker.history.deals[1]=close;
         AZHistoryOrder exit_order; exit_order.ticket="711"; exit_order.position_id="901"; exit_order.symbol="NAS100"; exit_order.magic="0";
         exit_order.direction="short"; exit_order.status="filled"; exit_order.initial_lots=20; exit_order.created_server=close.server_epoch;
         ArrayResize(broker.history.orders,2); broker.history.orders[1]=exit_order;
         ArrayResize(broker.account.positions,0); broker.account.balance+=2152.5; broker.account.equity=broker.account.balance;
         broker.account.margin=0; broker.account.free_margin=broker.account.balance;
         broker.account.server_epoch+=10; broker.account.quote.server_epoch=broker.account.server_epoch; broker.history.until_server=broker.account.server_epoch;
      }
      AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
      if(mode==4 || mode==5)
      {
         long prior=journal.Sequence(); file.change=6; file.armed=true;
         AZAssert(!executor.Reconcile(now,events,error) && ArraySize(events)==0 && ArraySize(shared.value.positions)==0 && ArraySize(shared.value.consumed_regions)==0 && StringLen(shared.value.intents[0].position_id)==0 && journal.Sequence()==prior,"failed_review_commit_has_no_publication_"+IntegerToString(mode));
         journal.Close();
      }
      CAZJournal recovered; CAZJournal *active=GetPointer(journal);
      if(mode==4 || mode==5)
      {
         AZState disk; bool loaded=recovered.Configure(AZStateRoot(),binding,GetPointer(owner),error) && recovered.Load(disk,error);
         AZAssert(loaded && ArraySize(disk.attempts)==1 && StringLen(disk.intents[0].position_id)==0,"failed_review_commit_recovers_original_intent_"+IntegerToString(mode));
         if(!loaded) continue; shared.value=disk; active=GetPointer(recovered); broker.journal=active;
      }
      CAZExecutor current(GetPointer(broker),active,GetPointer(shared)); current.SetReadiness(ready,broker.history.from_server);
      bool reconciled=current.Reconcile((datetime)((long)now+60),events,error);
      if(mode==3 || mode==4)
      {
         AZAssert(reconciled && ArraySize(events)==2 && ArraySize(shared.value.positions)==0 && ArraySize(shared.value.consumed_regions)==1 && ArraySize(shared.value.attempts)==1 && shared.value.intents[0].position_id=="901","history_only_fill_and_full_exit_events_"+IntegerToString(mode));
         if(ArraySize(events)==2)
         {
            string opened,closed; AZUTCText((long)now,opened,error); AZUTCText((long)now+5,closed,error); closed=StringSubstr(closed,0,19)+".123000+00:00";
            AZAssert(events[0].name=="position_opened" && events[1].name=="position_closed" && events[0].id!=events[1].id && events[0].utc==opened && events[1].utc==closed && events[0].money==-25 && events[1].money==2152.5,"history_only_actual_cash_time_and_distinct_events_"+IntegerToString(mode));
            string wire; AZAssert(events[0].ticket=="701" && events[1].ticket=="711" && events[0].ticket_basis=="order" && events[1].ticket_basis=="order" && events[0].order_id=="701" && events[1].order_id=="711" && events[0].position_id=="901" && events[1].position_id=="901" && events[0].deal_id=="801" && events[1].deal_id=="811" && events[1].reason=="4" && events[1].server_msc==broker.history.deals[1].server_msc && AZEncodeEvent(events[1],wire,error) && StringFind(wire,"\"ticket_basis\":\"order\"")>=0,"history_only_exact_native_identity_reason_and_wire_"+IntegerToString(mode));
         }
         long prior=active.Sequence(); AZAssert(current.Reconcile((datetime)((long)now-1),events,error) && ArraySize(events)==0 && active.Sequence()==prior,"history_only_duplicate_out_of_order_is_once_only_"+IntegerToString(mode));
         string published=shared.value.last_event_id.value; active.Close(); CAZJournal disk_journal; AZState disk;
         bool loaded=disk_journal.Configure(AZStateRoot(),binding,GetPointer(owner),error) && disk_journal.Load(disk,error);
         if(loaded) shared.value=disk;
         CAZExecutor restarted(GetPointer(broker),GetPointer(disk_journal),GetPointer(shared)); restarted.SetReadiness(ready,broker.history.from_server);
         long saved=disk_journal.Sequence(); AZAssert(loaded && disk.intents[0].position_id=="901" && disk.last_event_id.value==published && restarted.Reconcile((datetime)((long)now-1),events,error) && ArraySize(events)==0 && disk_journal.Sequence()==saved,"history_only_fresh_disk_does_not_republish_"+IntegerToString(mode));
      }
      else
      {
         int sends=mode==2 ? 2 : 1;
         AZAssert(ArraySize(events)==(mode==2 ? 0 : 1) && (mode==2 || events[0].name=="position_opened"),"quarantined_fill_event_published_only_after_commit_"+IntegerToString(mode));
         AZAssert(!reconciled && ArraySize(shared.value.positions)==1 && shared.value.positions[0].current_stop==950 && ArraySize(shared.value.consumed_regions)==1 && ArraySize(shared.value.attempts)==1 && shared.value.intents[ArraySize(shared.value.intents)-1].action=="protection_conflict" && shared.value.intents[ArraySize(shared.value.intents)-1].status=="unknown" && broker.sends==sends,"unexplained_protection_preserves_fill_without_adoption_"+IntegerToString(mode));
         AZSetup second=setup; second.id="review-next"; second.s04.evidence_id="review-disjoint"; second.s04.campaign.id="review-disjoint"; second.s04.campaign.low=1200; second.s04.campaign.high=1201;
         current.Enter(second,now,decision,error); current.Amend("901",1000,1112.5,error);
         AZAssert(broker.sends==sends,"protection_conflict_blocks_affected_entry_and_management_"+IntegerToString(mode));
         active.Close(); CAZJournal restored; AZState disk;
         bool loaded=restored.Configure(AZStateRoot(),binding,GetPointer(owner),error) && restored.Load(disk,error);
         int last=ArraySize(disk.intents)-1;
         AZAssert(loaded && last>=0 && disk.intents[last].action=="protection_conflict" && disk.intents[last].status=="unknown" && disk.intents[last].requested_sl==950 && disk.intents[last].requested_tp==(mode==2 ? 1112.60 : 1112.5) && disk.intents[last].observed_sl==(mode==0 || mode==5 ? 940 : 950) && disk.intents[last].observed_tp==(mode==0 || mode==5 ? 1112.5 : 1120) && disk.intents[last].snapshot_digest==broker.account.content_digest,"protection_conflict_fresh_disk_exact_expected_observed_proof_"+IntegerToString(mode));
         if(!loaded) continue;
         shared.value=disk; broker.journal=GetPointer(restored); CAZExecutor restarted(GetPointer(broker),GetPointer(restored),GetPointer(shared)); restarted.SetReadiness(ready,broker.history.from_server);
         long before=restored.Sequence(); AZAssert(!restarted.Reconcile(now,events,error) && restored.Sequence()==before && broker.sends==sends && ArraySize(events)==0,"persistent_protection_conflict_never_retries_"+IntegerToString(mode));
         broker.account.positions[0].stop=950; broker.account.positions[0].target=mode==2 ? 1112.60 : 1112.5; AZSealSnapshot(broker.account,error);
         AZAssert(restarted.Reconcile(now,events,error) && shared.value.intents[last].status=="filled" && ArraySize(events)==0 && broker.sends==sends && ArraySize(shared.value.attempts)==1 && ArraySize(shared.value.consumed_regions)==1,"only_exact_expected_protection_restoration_clears_conflict_"+IntegerToString(mode));
      }
   }
}
// ROUND6 Stage 5 (O1 regression, TEST FIXTURE): receipt issued, then the
// TP-correction intent append fails. The reconciliation commit (Writes 1-3
// of this Reconcile call) succeeds first, so the fault fails exactly Write
// 4: the header of the TP-correction intent commit. The publication
// increment is NOT moved: the receipt advances once for the durable
// reconciled observation, and the failed correction must not be mistaken
// for applied, must not send, and must not be duplicable on retry.
// Recovery is only a fresh Load session, which completes the correction
// exactly once. NOT RUN on Linux (no MT5/MetaEditor); Windows lane owed.
void AZExecutionTPCorrectionJournalFailureCases()
{
   CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence; AZError error;
   AZRiskFixture(broker,shared.value,setup,costs,ready,evidence); AZBinding binding=shared.value.envelope.binding;
   binding.magic="9700"; shared.value.envelope.binding=binding; shared.value.journal.sequence=0;
   broker.account.envelope.binding=binding; broker.account.quote.envelope.binding=binding; broker.account.economics[0].spec.envelope.binding=binding;
   setup.envelope.binding=binding; broker.history.envelope.binding=binding; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
   ready.envelope.binding=binding; ready.clock.envelope.binding=binding; ready.inputs.binding=binding; ready.calendar.binding=binding;
   ready.ownership.binding=binding; ready.reconciliation.binding=binding; ready.daily.envelope.binding=binding;
   CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(binding,error),"tp_correction_journal_failure_owner");
   CAZExecutionFile file; file.broker=GetPointer(broker);
   CAZJournal journal; AZAssert(journal.Configure(AZStateRoot(),binding,GetPointer(owner),error,GetPointer(file)) && journal.Create(shared.value,error),"tp_correction_journal_failure_journal");
   ready.ownership.generation=owner.Generation(); ready.reconciliation.owner_generation=owner.Generation(); ready.reconciliation.state_sequence=journal.Sequence();
   ready.reconciliation.snapshot_digest=broker.account.content_digest; ready.daily.snapshot_id=broker.account.id; AZPrepareReadiness(broker.account,shared.value,ready,error);
   broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true; broker.slippage=0.03;
   CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
   AZDecision decision; AZEvent events[]; datetime now=(datetime)AZH1Epoch(setup.inversion_time);
   AZAssert(executor.Enter(setup,now,decision,error),"tp_correction_journal_failure_entry");
   AZAssert(broker.sends==1,"tp_correction_journal_failure_entry_send_only");
   long prior_journal=journal.Sequence(); long prior_receipt=executor.ReconciliationSequence();
   file.write_index=0; file.fail_write_index=4;
   bool reconciled=executor.Reconcile(now,events,error);
   AZAssert(!reconciled && error.code=="journal_write","tp_correction_journal_failure_reported");
   AZAssert(executor.ReconciliationSequence()==prior_receipt+1,"tp_correction_journal_failure_receipt_advanced_once");
   AZAccountSnapshot sample; AZError sample_error;
   AZAssert(executor.LastReconciled(sample,sample_error) && sample.content_digest==broker.account.content_digest,"tp_correction_journal_failure_receipt_identifies_sample");
   AZAssert(broker.sends==1,"tp_correction_journal_failure_no_correction_send");
   AZAssert(ArraySize(shared.value.intents)==1 && shared.value.intents[0].status=="filled","tp_correction_journal_failure_no_tp_intent_persisted");
   AZAssert(ArraySize(shared.value.positions)==1 && shared.value.positions[0].target==1112.60 && broker.account.positions[0].target==1112.5,"tp_correction_journal_failure_not_applied");
   AZAssert(journal.Sequence()==prior_journal+1 && shared.value.journal.sequence==journal.Sequence(),"tp_correction_journal_failure_only_reconciliation_durable");
   bool retry=executor.Reconcile(now,events,error);
   AZAssert(!retry && error.code=="journal_unavailable","tp_correction_journal_failure_retry_poisoned");
   AZAssert(broker.sends==1 && journal.Sequence()==prior_journal+1 && ArraySize(shared.value.intents)==1,"tp_correction_journal_failure_retry_no_send_no_duplicate");
   AZAssert(!executor.Amend("901",1000,1112.5,error) && broker.sends==1,"tp_correction_journal_failure_amendment_cannot_send_through_poison");
   journal.Close(); CAZJournal recovered; AZState disk;
   bool loaded=recovered.Configure(AZStateRoot(),binding,GetPointer(owner),error) && recovered.Load(disk,error);
   AZAssert(loaded && ArraySize(disk.intents)==1 && ArraySize(disk.positions)==1 && disk.positions[0].target==1112.60 && disk.journal.sequence==prior_journal+1,"tp_correction_journal_failure_disk_is_reconciled_only");
   if(!loaded) return;
   shared.value=disk; broker.journal=GetPointer(recovered);
   CAZExecutor restarted(GetPointer(broker),GetPointer(recovered),GetPointer(shared)); restarted.SetReadiness(ready,broker.history.from_server);
   bool corrected=restarted.Reconcile(now,events,error);
   AZAssert(corrected && broker.sends==2 && broker.last.action==TRADE_ACTION_SLTP && MathAbs(broker.last.tp-1112.60)<1e-8 && broker.last.sl==950,"tp_correction_journal_failure_recovery_sends_correction_once");
   bool resolved=restarted.Reconcile(now,events,error);
   AZAssert(resolved && ArraySize(shared.value.intents)==2 && shared.value.intents[1].action=="tp_correction" && shared.value.intents[1].status=="filled" && broker.sends==2 && broker.account.positions[0].target==1112.60 && shared.value.positions[0].target==1112.60,"tp_correction_journal_failure_recovery_resolves_exactly_once");
}
// ROUND13 Task 3 (O1 direct manager assertion, Stage 4 P2 carried from
// ROUND8): the TP-correction journal failure above leaves the durable
// state target (1112.60) ahead of the live broker target (1112.5). The
// manager must refuse that exact divergence DIRECTLY with
// be_position_changed (Management.mqh:168-169, live.target != p.target)
// before any BE walk or SLTP send, and the refusal must hold while the
// journal is poisoned (no retry send, no duplicate intent). The phase
// receipt below is refreshed from the durable receipt itself, so the
// guard -- not a phase-check failure -- is the operative refusal: a
// management_phase_unreconciled error here would fail this case.
// Disposition, stated exactly: this case proves REFUSED-write handling
// (reconciliation commit Writes 1-3 durable, correction header Write 4
// refused). It is NOT torn-write recovery evidence: no torn record is
// constructed here, and torn records are Load-rejected separately.
// NOT RUN on Linux (no MT5/MetaEditor); Windows lane owed.
void AZExecutionO1ManagerGuardCases()
{
   CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence evidence; AZError error;
   AZRiskFixture(broker,shared.value,setup,costs,ready,evidence); AZBinding binding=shared.value.envelope.binding;
   binding.magic="9701"; shared.value.envelope.binding=binding; shared.value.journal.sequence=0;
   broker.account.envelope.binding=binding; broker.account.quote.envelope.binding=binding; broker.account.economics[0].spec.envelope.binding=binding;
   setup.envelope.binding=binding; broker.history.envelope.binding=binding; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
   ready.envelope.binding=binding; ready.clock.envelope.binding=binding; ready.inputs.binding=binding; ready.calendar.binding=binding;
   ready.ownership.binding=binding; ready.reconciliation.binding=binding; ready.daily.envelope.binding=binding;
   CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(binding,error),"o1_manager_guard_owner");
   CAZExecutionFile file; file.broker=GetPointer(broker);
   CAZJournal journal; AZAssert(journal.Configure(AZStateRoot(),binding,GetPointer(owner),error,GetPointer(file)) && journal.Create(shared.value,error),"o1_manager_guard_journal");
   ready.ownership.generation=owner.Generation(); ready.reconciliation.owner_generation=owner.Generation(); ready.reconciliation.state_sequence=journal.Sequence();
   ready.reconciliation.snapshot_digest=broker.account.content_digest; ready.daily.snapshot_id=broker.account.id; AZPrepareReadiness(broker.account,shared.value,ready,error);
   broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true; broker.slippage=0.03;
   CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
   AZDecision decision; AZEvent events[]; datetime now=(datetime)AZH1Epoch(setup.inversion_time);
   AZAssert(executor.Enter(setup,now,decision,error),"o1_manager_guard_entry");
   AZAssert(broker.sends==1,"o1_manager_guard_entry_send_only");
   long prior_journal=journal.Sequence(); long prior_receipt=executor.ReconciliationSequence();
   file.write_index=0; file.fail_write_index=4;
   bool reconciled=executor.Reconcile(now,events,error);
   AZAssert(!reconciled && error.code=="journal_write","o1_manager_guard_correction_refused");
   AZAssert(executor.ReconciliationSequence()==prior_receipt+1,"o1_manager_guard_receipt_advanced_once");
   AZAssert(broker.sends==1,"o1_manager_guard_no_correction_send");
   AZAssert(ArraySize(shared.value.positions)==1 && shared.value.positions[0].target==1112.60 && broker.account.positions[0].target==1112.5,"o1_manager_guard_state_ahead_of_live");
   AZAccountSnapshot sample; AZError sample_error;
   AZAssert(executor.LastReconciled(sample,sample_error) && sample.content_digest==broker.account.content_digest,"o1_manager_guard_receipt_identifies_sample");
   ready.reconciliation.binding=binding; ready.reconciliation.id="native-"+sample.content_digest;
   ready.reconciliation.snapshot_digest=sample.content_digest;
   ready.reconciliation.state_sequence=shared.value.journal.sequence;
   ready.reconciliation.owner_generation=shared.value.journal.owner_generation;
   ArrayResize(ready.reconciliation.position_tickets,ArraySize(sample.positions));
   for(int i=0;i<ArraySize(sample.positions);i++) ready.reconciliation.position_tickets[i]=sample.positions[i].ticket;
   CAZManagement manager(GetPointer(broker),GetPointer(journal),GetPointer(shared),GetPointer(executor)); manager.SetReadiness(ready);
   AZBar bars[]; ArrayResize(bars,ArraySize(shared.value.feed.m5)); for(int i=0;i<ArraySize(bars);i++) bars[i]=shared.value.feed.m5[i];
   AZEvent managed_events[]; AZError managed_error;
   bool managed=manager.ProcessReconciled(bars,sample,managed_events,managed_error);
   AZAssert(!managed && managed_error.code=="be_position_changed","o1_manager_guard_direct_refusal");
   AZAssert(broker.sends==1,"o1_manager_guard_refusal_sends_nothing");
   AZAssert(ArraySize(managed_events)==1 && managed_events[0].name=="be_blocked_be_position_changed","o1_manager_guard_blocked_event_recorded");
   AZAssert(ArraySize(shared.value.positions)==1 && shared.value.positions[0].target==1112.60 && broker.account.positions[0].target==1112.5,"o1_manager_guard_targets_unchanged_after_refusal");
   AZAssert(journal.Sequence()==prior_journal+1 && ArraySize(shared.value.intents)==1 && shared.value.intents[0].status=="filled","o1_manager_guard_no_duplicate_intent");
}
string AZExecutionCases()
{
   int before=az_failures; int observed=0,unknown_sends=0,equity_sends=-1;
   for(int mode=0;mode<11;mode++)
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZCosts costs; AZReadiness ready; AZDailyEvidence daily; AZError error;
      AZRiskFixture(broker,shared.value,setup,costs,ready,daily);
      AZBinding binding=shared.value.envelope.binding; binding.magic=IntegerToString(9200+mode);
      shared.value.envelope.binding=binding; shared.value.journal.sequence=0;
      broker.account.envelope.binding=binding; broker.account.quote.envelope.binding=binding;
      broker.account.economics[0].spec.envelope.binding=binding; AZSealSnapshot(broker.account,error);
      broker.history.envelope.binding=binding; AZRiskSealHistory(broker.history);
      setup.envelope.binding=binding; ready.envelope.binding=binding; ready.clock.envelope.binding=binding;
      ready.inputs.binding=binding; ready.calendar.binding=binding; ready.ownership.binding=binding; ready.reconciliation.binding=binding;
      ready.daily.envelope.binding=binding; ready.daily.snapshot_id=broker.account.id;
      CAZOwnership owner; owner.Configure(AZStateRoot(),error); AZAssert(owner.Acquire(binding,error),"execution_owner_"+IntegerToString(mode));
      CAZExecutionFile file; file.broker=GetPointer(broker);
      CAZJournal journal; AZAssert(journal.Configure(AZStateRoot(),binding,GetPointer(owner),error,GetPointer(file)) && journal.Create(shared.value,error),"execution_journal_"+IntegerToString(mode));
      ready.ownership.generation=owner.Generation(); ready.reconciliation.owner_generation=owner.Generation();
      ready.reconciliation.state_sequence=shared.value.journal.sequence; ready.reconciliation.snapshot_digest=broker.account.content_digest;
      AZPrepareReadiness(broker.account,shared.value,ready,error);
      broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.unknown=mode==1; broker.reject_check=mode==5;
      file.change=mode==10 ? 5 : mode==8 ? 4 : mode>=2 && mode<=4 ? mode-1 : 0; broker.empty_check_failure=mode==9; file.armed=true;
      if(mode==6) ready.observe=true;
      CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
      AZDecision decision; datetime now=(datetime)(AZH1Epoch(setup.inversion_time)+(mode==7 ? 16 : 0));
      bool entered=executor.Enter(setup,now,decision,error); if(mode==2) equity_sends=broker.sends;
      if(mode==0 || mode==1)
      {
         AZAssert(broker.sends==1 && broker.durable,"intent_durable_before_send_"+IntegerToString(mode));
         AZAssert(broker.last.action==TRADE_ACTION_DEAL && broker.last.type_filling==ORDER_FILLING_FOK && broker.last.sl==950 && broker.last.tp==1112.5 && broker.last.volume==20,"protected_fok_"+IntegerToString(mode));
         AZAssert(ArraySize(shared.value.attempts)==1,"attempt_retained_"+IntegerToString(mode));
         observed+=broker.sends;
         if(mode==1)
         {
            journal.Close(); CAZJournal fresh; AZState disk;
            bool loaded=fresh.Configure(AZStateRoot(),binding,GetPointer(owner),error) && fresh.Load(disk,error);
            AZAssert(loaded && ArraySize(disk.intents)==1 && ArraySize(disk.attempts)==1 && disk.intents[0].plan.stop==950 && disk.intents[0].plan.lots==20 && disk.intents[0].requested_tp==1112.5 && StringLen(disk.intents[0].plan.proof_digest)==64,"unknown_acceptance_fresh_disk");
            shared.value=disk; CAZExecutor restarted(GetPointer(broker),GetPointer(fresh),GetPointer(shared)); restarted.SetReadiness(ready,broker.history.from_server);
            for(int presence=0;presence<4 && loaded;presence++)
            {
               shared.value.intents[0].order_id=presence<2 ? NULL : ""; shared.value.intents[0].position_id=presence%2==0 ? NULL : "";
               AZAssert(fresh.Commit(shared.value,error),"unknown_id_variant_durable_"+IntegerToString(presence)); fresh.Stamp(shared.value);
               AZEvent pending[]; AZAssert(!restarted.Reconcile(now,pending,error) && error.code=="execution_unknown" && ArraySize(shared.value.positions)==0,"null_empty_optional_ids_remain_unknown_"+IntegerToString(presence));
            }
            restarted.Enter(setup,now,decision,error); unknown_sends=broker.sends;
            AZAssert(unknown_sends==1,"unknown_acceptance_no_restart_resend");
         }
      }
      else
      {
         AZAssert(!entered && broker.sends==0,"changed_or_disarmed_no_send_"+IntegerToString(mode));
         if(mode==10) AZAssert(ArraySize(shared.value.attempts)==0 && journal.Sequence()==1 && shared.value.journal.sequence==1,"failed_commit_never_publishes_or_sends");
         if((mode>=2 && mode<=4) || mode==8) AZAssert(ArraySize(shared.value.attempts)==1,"unsent_abort_retains_attempt_"+IntegerToString(mode));
      }
   }
   AZExecutionReconciliationCases();
   AZExecutionReviewCases();
   AZExecutionTPCorrectionJournalFailureCases();
   AZExecutionO1ManagerGuardCases();
   return StringFormat("\"unknown_acceptance_restart\":{\"send_count\":%d},\"equity_changed_during_save\":{\"send_count\":%d},\"two_disjoint_fills\":{\"position_count\":%d},\"execution_guards\":{\"passed\":%s,\"observed_sends\":%d}",unknown_sends,equity_sends,az_execution_two_positions,az_failures==before ? "true" : "false",observed);
}
#ifdef AZ03_EXECUTION_TESTER
CAZNativeBroker az_execution_native;
AZBrokerHistory az_execution_anchor; AZExecutionEconomics az_execution_policies[];
int az_execution_snapshots=0,az_execution_histories=0,az_execution_owned=0;
int az_execution_phase=0,az_execution_ticks=0; bool az_execution_enabled=false; int az_execution_calls=0;
int az_sltp_checks=0,az_sltp_invalid=0,az_sltp_valid=0,az_sltp_unchanged=0;
long az_sltp_stops=-1,az_sltp_freeze=-1;
int az_execution_waits=0,az_execution_enters=0,az_execution_margin_denials=0,az_execution_reconcile_callbacks=0;
CAZMutableState az_execution_shared; CAZOwnership az_execution_owner; CAZJournal az_execution_journal;
CAZExecutor *az_execution_executor=NULL; AZSetup az_execution_setup; bool az_execution_wait_valid=true;
void AZNativeSLTPCheckCases()
{
   ulong ticket=PositionGetTicket(0); double saved_sl=PositionGetDouble(POSITION_SL),saved_tp=PositionGetDouble(POSITION_TP);
   MqlTick quote; SymbolInfoTick(_Symbol,quote);
   SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL,az_sltp_stops); SymbolInfoInteger(_Symbol,SYMBOL_TRADE_FREEZE_LEVEL,az_sltp_freeze);
   MqlTradeRequest request; MqlTradeCheckResult result; AZError error; ZeroMemory(request); ZeroMemory(result);
   request.action=TRADE_ACTION_SLTP; request.position=ticket; request.symbol=_Symbol; request.magic=9401; request.tp=saved_tp; request.sl=quote.bid;
   az_sltp_checks++; az_execution_calls++;
   bool denied=!az_execution_native.Check(request,result,error) && error.code=="broker_sltp_freeze_or_stops";
   if(denied) az_sltp_invalid++; AZAssert(denied,"native_sltp_at_market_denied_by_current_minimum");
   double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   request.sl=NormalizeDouble(quote.bid-tick,(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS));
   az_sltp_checks++; az_execution_calls++;
   bool checked=az_execution_native.Check(request,result,error) && (result.retcode==0 || result.retcode==TRADE_RETCODE_DONE);
   if(checked) az_sltp_valid++; AZAssert(checked,"native_sltp_exact_tick_OrderCheck_only");
   bool unchanged=PositionSelectByTicket(ticket) && PositionGetDouble(POSITION_SL)==saved_sl && PositionGetDouble(POSITION_TP)==saved_tp;
   if(unchanged) az_sltp_unchanged++; AZAssert(unchanged,"native_sltp_checks_preserve_actual_server_protection");
}
void AZExecutionTesterSummary()
{
   string root=AZStateRoot(); int h=FileOpen(root+"native_summary.json",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
   if(h==INVALID_HANDLE) { TesterStop(); return; }
   FileWriteString(h,StringFormat("{\"nonce\":\"%s\",\"binding\":\"%s\",\"execution_context\":\"tester\",\"failed\":%d,\"case_count\":%d,\"cases\":{\"actual_native_version\":%d,\"native_execution\":{\"passed\":%s,\"completed_exits\":%d,\"direct_api_calls\":%d,\"snapshot_probes\":%d,\"history_probes\":%d,\"executor_positions\":%d,\"hedge_mode\":%d,\"history_waits\":%d,\"executor_enter_count\":%d,\"executor_margin_denials\":%d,\"executor_reconcile_callbacks\":%d},\"native_sltp_guards\":{\"checks\":%d,\"invalid_denied\":%d,\"valid_checks\":%d,\"protection_unchanged\":%d,\"stops_level\":%d,\"freeze_level\":%d}}}",AZ03_RUN_NONCE,root,az_failures,az_assertions,(int)TerminalInfoInteger(TERMINAL_BUILD),az_failures==0 ? "true" : "false",az_execution_phase,az_execution_calls,az_execution_snapshots,az_execution_histories,az_execution_owned,(int)AccountInfoInteger(ACCOUNT_MARGIN_MODE),az_execution_waits,az_execution_enters,az_execution_margin_denials,az_execution_reconcile_callbacks,az_sltp_checks,az_sltp_invalid,az_sltp_valid,az_sltp_unchanged,(int)az_sltp_stops,(int)az_sltp_freeze));
   FileFlush(h); FileClose(h); Print("AZ03 NATIVE COMPLETE nonce=",AZ03_RUN_NONCE," failed=",az_failures);
   if(CheckPointer(az_execution_executor)==POINTER_DYNAMIC) { delete az_execution_executor; az_execution_executor=NULL; }
   TesterStop();
}
bool AZNativeLedgerCase(const int positions,const bool post_send=false)
{
   AZError error; AZAccountSnapshot snapshot; bool captured=az_execution_native.Snapshot(snapshot,error);
   AZAssert(captured && snapshot.complete && snapshot.hedge && ArraySize(snapshot.positions)==positions,"native_complete_raw_snapshot");
   if(!captured) { Print("AZ03 native snapshot reason=",error.code); return false; } az_execution_snapshots++;
   AZBrokerHistory history; bool loaded=az_execution_native.History((datetime)az_execution_anchor.from_server,(datetime)snapshot.server_epoch,history,error);
   AZAssert(loaded && history.complete && history.synchronized,"native_anchored_order_deal_history");
   if(!loaded) { Print("AZ03 native history reason=",error.code); return false; } az_execution_histories++;
   AZLedgerProof proof; bool coherent=AZLedgerCoherent(history,snapshot,proof,error);
   if(!coherent && post_send)
   {
      // History can lag the live fill. Two identical raw captures do not prove volume.
      AZAssert(positions==1 && error.code=="daily_position_ledger","native_live_fill_missing_history_waits_without_progress");
      if(positions==1 && error.code=="daily_position_ledger") az_execution_waits++;
      return false;
   }
   AZAssert(coherent,"native_all_account_cash_and_volume_reconciled");
   if(!coherent)
   {
      Print("AZ03 native ledger reason=",error.code);
      for(int i=0;i<ArraySize(snapshot.positions);i++) Print("AZ03 ledger position id=",snapshot.positions[i].identifier," ticket=",snapshot.positions[i].ticket," lots=",snapshot.positions[i].lots," direction=",snapshot.positions[i].direction);
      for(int i=0;i<ArraySize(history.deals) && i<20;i++) Print("AZ03 ledger deal id=",history.deals[i].id," position=",history.deals[i].position_id," kind=",history.deals[i].kind," direction=",history.deals[i].direction," lots=",history.deals[i].lots);
   }
   return coherent;
}
bool AZNativeExecutorStart()
{
   AZError error;
   AZBrokerHistory owned_anchor=az_execution_anchor; owned_anchor.envelope.binding.magic="9402"; AZHistoryDigest(owned_anchor,owned_anchor.ledger_digest);
   if(!az_execution_native.ConfigureExecutionTesterLedger(AZStateRoot(),az_execution_policies,owned_anchor,true,error)) return false;
   AZAccountSnapshot snapshot; AZBrokerHistory history;
   if(!az_execution_native.Snapshot(snapshot,error) || !az_execution_native.History((datetime)az_execution_anchor.from_server,(datetime)snapshot.server_epoch,history,error)) return false;
   az_execution_shared.value.envelope.binding=snapshot.envelope.binding; az_execution_shared.value.id="native-executor-state";
   if(!az_execution_owner.Configure(AZStateRoot(),error) || !az_execution_owner.Acquire(snapshot.envelope.binding,error)) return false;
   if(!az_execution_journal.Configure(AZStateRoot(),snapshot.envelope.binding,GetPointer(az_execution_owner),error) || !az_execution_journal.Create(az_execution_shared.value,error)) return false;
   AZExecutionEconomics native_e=snapshot.economics[0];
   Print("AZ03 native executor spec raw_min=",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),8)," raw_max=",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),8)," raw_step=",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),8)," captured_min=",DoubleToString(native_e.spec.volume_min,8)," captured_step=",DoubleToString(native_e.spec.volume_step,8)," contract=",DoubleToString(native_e.spec.contract_size,8)," tick=",DoubleToString(native_e.spec.tick_size,8));
   AZAssert(native_e.spec.volume_min==0.01 && native_e.spec.volume_step==0.01 && native_e.spec.volume_max==100 && native_e.spec.contract_size==100 && native_e.spec.tick_size==0.01,"native_custom_execution_spec_exact");
   long now=snapshot.server_epoch; AZReadiness ready; ready.envelope.binding=snapshot.envelope.binding; ready.observe=false;
   // Explicit simulation-only acquisition, matching the existing injected
   // calendar/map. No external clock certification is claimed by this fixture.
   ready.live_clock_id="synthetic-tester-clock-acquisition"; ready.live_clock_expires_server=now+600;
   ready.clock.envelope.binding=snapshot.envelope.binding; ready.clock.id="tester-explicit-utc-assumption"; ready.clock.map_version="fixture-v1"; ready.clock.verified=true;
   ready.clock.evidence_id.present=true; ready.clock.evidence_id.value="synthetic-clock-assumption-only";
   ArrayResize(ready.clock.rows,1); ready.clock.rows[0].server_from=(long)D'2025.12.31'; ready.clock.rows[0].server_until=(long)D'2026.01.03';
   ready.clock.rows[0].utc_from=(long)D'2025.12.31'; ready.clock.rows[0].utc_until=(long)D'2026.01.03'; ready.clock.rows[0].offset_seconds=0;
   ready.clock.rows[0].provenance="injected-simulation-only"; ready.clock.rows[0].version="fixture-v1";
   ArrayResize(ready.clock.ny_rows,1); ready.clock.ny_rows[0].utc_from=(long)D'2025.12.31'; ready.clock.ny_rows[0].utc_until=(long)D'2026.01.03'; ready.clock.ny_rows[0].offset_seconds=-18000;
   ready.clock.ny_rows[0].provenance="injected-winter-test-row"; ready.clock.ny_rows[0].version="fixture-v1";
   az_execution_shared.value.feed.map_id=ready.clock.id; az_execution_shared.value.feed.map_version=ready.clock.map_version;
   ArrayResize(az_execution_shared.value.feed.m5,1); az_execution_shared.value.feed.m5[0].id="injected-execution-source"; az_execution_shared.value.feed.m5[0].server_close=now;
   // Fixture inputs exercise execution only; these are not native strategy/feed certification.
   ready.inputs.binding=snapshot.envelope.binding; ready.inputs.id="fixture-inputs"; ready.inputs.last_bar_id="injected-execution-source";
   ready.inputs.map_id=ready.clock.id; ready.inputs.map_version=ready.clock.map_version; ready.inputs.completed_server=now; ready.inputs.observed_msc=(long)GetTickCount64(); ready.inputs.stable=true; ready.inputs.synchronized=true;
   ready.calendar.binding=snapshot.envelope.binding; ready.calendar.id="fixture-calendar"; ready.calendar.source_id="immutable-no-news-fixture";
   ready.calendar.from_utc=(long)D'2025.12.31'; ready.calendar.until_utc=(long)D'2026.01.03';
   ready.ownership.binding=snapshot.envelope.binding; ready.ownership.id="actual-native-owner"; ready.ownership.generation=az_execution_owner.Generation(); ready.ownership.held=true;
   ready.reconciliation.binding=snapshot.envelope.binding; ready.reconciliation.id="native-executor-reconciliation";
   ready.reconciliation.owner_generation=az_execution_owner.Generation(); ready.reconciliation.state_sequence=az_execution_shared.value.journal.sequence; ready.reconciliation.snapshot_digest=snapshot.content_digest;
   AZDailyEvidence evidence; evidence.envelope.binding=snapshot.envelope.binding; evidence.id="immutable-tester-deposit-baseline"; evidence.source_id="known-flat-100000-fixture";
   evidence.day=snapshot.day; evidence.method="flat_ledger"; evidence.history_id=history.id; evidence.ledger_digest=history.ledger_digest;
   evidence.starting_balance=100000; evidence.starting_equity=100000; evidence.current_ledger_balance=snapshot.balance; evidence.daily_fraction=0.03; evidence.total_floor=90000; evidence.operational_buffer=200;
   evidence.boundary_server=AZServerMidnight(now); evidence.valid_until_server=evidence.boundary_server+86400; evidence.verified=true;
   if(!AZDailyBaseline(history,snapshot,evidence,ready.daily,error)) { Print("AZ03 executor baseline reason=",error.code); return false; }
   az_execution_setup=AZStateSetup("native-engine",snapshot.quote.bid-2.00,snapshot.quote.bid-1.00,now); az_execution_setup.envelope.binding=snapshot.envelope.binding;
   az_execution_setup.stop=NormalizeDouble(snapshot.quote.bid-2.00,2); az_execution_setup.atr=0.50; az_execution_setup.entry=snapshot.quote.ask;
   az_execution_executor=new CAZExecutor(GetPointer(az_execution_native),GetPointer(az_execution_journal),GetPointer(az_execution_shared));
   az_execution_executor.SetReadiness(ready,az_execution_anchor.from_server);
   AZSetup tight=AZStateSetup("native-margin-denial",snapshot.quote.bid-0.02,snapshot.quote.bid-0.01,now); tight.envelope.binding=snapshot.envelope.binding;
   tight.stop=NormalizeDouble(snapshot.quote.bid-0.02,2); tight.atr=0.04; tight.entry=snapshot.quote.ask;
   AZDecision tight_decision; az_execution_enters++;
   bool tight_entered=az_execution_executor.Enter(tight,(datetime)now,tight_decision,error);
   bool margin_denied=!tight_entered && error.code=="aggregate_margin_headroom" && ArraySize(az_execution_shared.value.attempts)==0 && ArraySize(az_execution_shared.value.intents)==0 && PositionsTotal()==0 && OrdersTotal()==0;
   AZAssert(margin_denied,"native_tight_fixture_structure_denied_by_real_margin");
   if(!margin_denied) { Print("AZ03 native tight fixture denied reason=",error.code," entered=",tight_entered); return false; }
   az_execution_margin_denials++;
   AZDecision decision; az_execution_enters++; bool entered=az_execution_executor.Enter(az_execution_setup,(datetime)now,decision,error);
   AZAssert(entered,"actual_native_executor_durable_Enter"); if(!entered) Print("AZ03 executor enter reason=",error.code);
   return entered;
}
void AZNativeExecutorPoll()
{
   AZError error; AZEvent events[]; az_execution_reconcile_callbacks++;
   bool reconciled=az_execution_executor.Reconcile(TimeCurrent(),events,error);
   if(!reconciled)
   {
      Print("AZ03 executor pending reconciliation reason=",error.code);
      bool waiting=(error.code=="execution_unexplained_owned" || error.code=="execution_unknown") &&
         ArraySize(az_execution_shared.value.intents)==1 && az_execution_shared.value.intents[0].status=="unknown" &&
         ArraySize(az_execution_shared.value.attempts)==1 && ArraySize(az_execution_shared.value.positions)==0;
      az_execution_wait_valid=az_execution_wait_valid && waiting && az_execution_enters==2;
      if(!waiting || az_execution_reconcile_callbacks>=4) { AZAssert(false,"native_executor_reconciliation_bounded"); AZExecutionTesterSummary(); }
      return;
   }
   AZAssert(az_execution_wait_valid && az_execution_enters==2,"native_executor_waiting_preserves_single_entry");
   az_execution_owned=ArraySize(az_execution_shared.value.positions);
   bool filled=az_execution_owned==1 && ArraySize(az_execution_shared.value.consumed_regions)==1 && ArraySize(az_execution_shared.value.attempts)==1 && ArraySize(az_execution_shared.value.intents)==1;
   AZAssert(filled,"actual_native_executor_fill_reconciled");
   if(filled)
   {
      AZPositionState owned=az_execution_shared.value.positions[0];
      AZAssert(AZDecimalID(owned.identifier) && AZDecimalID(owned.order_id) && owned.initial_stop==az_execution_setup.stop && owned.price_loss>0 && owned.price_loss<=1000.000001,"actual_native_saved_risk_and_identity");
      bool live=PositionSelectByTicket((ulong)StringToInteger(owned.ticket));
      AZAssert(live && owned.identifier==IntegerToString(PositionGetInteger(POSITION_IDENTIFIER)) && owned.lots==PositionGetDouble(POSITION_VOLUME) && owned.current_stop==PositionGetDouble(POSITION_SL) && owned.target==PositionGetDouble(POSITION_TP),"actual_native_executor_exact_live_identifiers_and_protection");
      int orders=0; for(int i=0;i<HistoryOrdersTotal();i++) { ulong ticket=HistoryOrderGetTicket(i); if(HistoryOrderGetInteger(ticket,ORDER_MAGIC)==9402) { orders++; AZAssert((string)ticket==owned.order_id,"actual_native_executor_exact_order_identity"); } }
      AZAssert(orders==1 && az_execution_enters==2 && az_execution_shared.value.intents[0].status=="filled" && ArraySize(events)==1 && events[0].name=="position_opened","native_executor_one_intent_one_order_once_only_event");
   }
   AZAssert(AZNativeLedgerCase(1),"native_executor_end_to_end"); AZExecutionTesterSummary();
}
bool AZExecutionTesterInit()
{
   AZError error; az_execution_enabled=az_execution_native.ConfigureExecutionTester(AZStateRoot(),error);
   AZAssert(az_execution_enabled,"native_execution_tester_guard_enabled");
   if(az_execution_enabled)
   {
      string file=AZStateRoot()+"execution-capability.txt"; int h=FileOpen(file,FILE_READ|FILE_BIN|FILE_COMMON); uchar original[];
      int n=h==INVALID_HANDLE ? 0 : (int)FileSize(h); ArrayResize(original,n); if(h!=INVALID_HANDLE) { FileReadArray(h,original,0,n); FileClose(h); }
      h=FileOpen(file,FILE_WRITE|FILE_BIN|FILE_COMMON); if(h!=INVALID_HANDLE) { FileWriteInteger(h,7,CHAR_VALUE); FileFlush(h); FileClose(h); }
      CAZNativeBroker changed; AZAssert(!changed.ConfigureExecutionTester(AZStateRoot(),error) && error.code=="tester_capability_changed","immutable_runner_capability_changed_denied");
      h=FileOpen(file,FILE_WRITE|FILE_BIN|FILE_COMMON); if(h!=INVALID_HANDLE) { FileWriteArray(h,original,0,n); FileFlush(h); FileClose(h); }
      AZAssert(az_execution_native.ConfigureExecutionTester(AZStateRoot(),error),"restored_exact_runner_capability_allows_simulation");
      CAZNativeBroker denied; AZAssert(!denied.ConfigureExecutionTester("AZ03-Native/",error),"tester_production_namespace_denied");
      MqlTradeRequest naked; MqlTradeCheckResult check; ZeroMemory(naked); naked.action=TRADE_ACTION_DEAL; naked.symbol=_Symbol; naked.magic=9401; naked.volume=0.01; naked.type=ORDER_TYPE_BUY; naked.type_filling=ORDER_FILLING_FOK;
      AZAssert(!az_execution_native.Check(naked,check,error) && error.code=="broker_request_rejected","native_naked_request_denied_before_OrderCheck");
      MqlTradeRequest early; MqlTradeResult early_result; ZeroMemory(early); early.action=TRADE_ACTION_DEAL; early.symbol=_Symbol; early.magic=9401; early.type=ORDER_TYPE_BUY; early.type_filling=ORDER_FILLING_FOK; early.volume=0.01; early.price=100; early.sl=99; early.tp=102;
      AZAssert(!az_execution_native.Send(early,early_result,error) && error.code=="tester_no_request_phase","native_no_request_fixture_phase_enforced");
      double value=0; AZAssert(!az_execution_native.CalcMargin(ORDER_TYPE_BUY,"NAS100",0.01,100,value,error) && error.code=="tester_symbol_rejected","native_real_symbol_denied_before_API");
   }
   if(!az_execution_enabled) { Print("AZ03 tester enable reason=",error.code); AZExecutionTesterSummary(); }
   if(az_execution_enabled)
   {
      bool deposit=HistorySelect(0,TimeCurrent()) && HistoryDealsTotal()==1; ulong ticket=deposit ? HistoryDealGetTicket(0) : 0;
      deposit=deposit && ticket>0 && HistoryDealGetInteger(ticket,DEAL_TYPE)==DEAL_TYPE_BALANCE && HistoryDealGetDouble(ticket,DEAL_PROFIT)==100000 &&
         AccountInfoDouble(ACCOUNT_BALANCE)==100000 && PositionsTotal()==0 && OrdersTotal()==0 && TimeCurrent()==D'2025.12.31 00:00:00';
      Print("AZ03 tester anchor metadata epoch=",(long)TimeCurrent()," deals=",HistoryDealsTotal()," margin_mode=",AccountInfoInteger(ACCOUNT_MARGIN_MODE)," positions=",PositionsTotal()," orders=",OrdersTotal());
      AZAssert(deposit,"immutable_tester_initial_deposit_and_zero_request_phase");
      az_execution_anchor.envelope.binding.server=AZ03_DEMO_SERVER; az_execution_anchor.envelope.binding.login=AZ03_DEMO_LOGIN; az_execution_anchor.envelope.binding.symbol=_Symbol; az_execution_anchor.envelope.binding.magic="9401";
      az_execution_anchor.id="tester-known-flat-anchor"; az_execution_anchor.coverage_id="immutable-100000-after-deposit-before-any-request";
      az_execution_anchor.from_server=(long)D'2025.12.31 00:00:01'; az_execution_anchor.until_server=az_execution_anchor.from_server;
      az_execution_anchor.synchronized=true; az_execution_anchor.complete=true; az_execution_anchor.flat_at_start=true; az_execution_anchor.opening_balance=100000;
      deposit=deposit && HistoryDealGetInteger(ticket,DEAL_TIME)<az_execution_anchor.from_server;
      AZHistoryDigest(az_execution_anchor,az_execution_anchor.ledger_digest);
      ArrayResize(az_execution_policies,1); az_execution_policies[0].id="tester-zero-cost-policy"; az_execution_policies[0].source_id="immutable-simulated-zero-fees"; az_execution_policies[0].symbol=_Symbol;
      az_execution_policies[0].valid_from=(long)D'2025.12.31'; az_execution_policies[0].valid_until=(long)D'2026.01.03';
      bool configured=deposit && az_execution_native.ConfigureExecutionTesterLedger(AZStateRoot(),az_execution_policies,az_execution_anchor,false,error);
      AZAssert(configured,"native_tester_trusted_policy_and_anchored_ledger");
      if(!configured) { Print("AZ03 native trusted anchor reason=",error.code); az_execution_enabled=false; AZExecutionTesterSummary(); }
      else
      {
         AZAccountSnapshot initial; bool raw=az_execution_native.Snapshot(initial,error);
         AZAssert(raw && initial.hedge && initial.complete && ArraySize(initial.positions)==0 && ArraySize(initial.orders)==0 && initial.balance==100000,"actual_native_initial_flat_hedge_snapshot");
         if(raw) az_execution_snapshots++; else { Print("AZ03 initial native snapshot reason=",error.code," margin_mode=",AccountInfoInteger(ACCOUNT_MARGIN_MODE)); az_execution_enabled=false; AZExecutionTesterSummary(); }
      }
   }
   return true;
}
void AZExecutionTesterTick()
{
   if(!az_execution_enabled || TimeCurrent()<=D'2026.01.01') return; AZError error; az_execution_ticks++;
   if(az_execution_ticks>50) { AZAssert(false,"native_simulated_exits_bounded"); AZExecutionTesterSummary(); return; }
   if(CheckPointer(az_execution_executor)!=POINTER_INVALID) { AZNativeExecutorPoll(); return; }
   if(PositionsTotal()>0) return;
   if(az_execution_phase>0)
   {
      bool selected=HistorySelect(D'2026.01.01',TimeCurrent()); AZAssert(selected,"native_test_engine_history");
      bool matched=false; long reason=az_execution_phase==1 ? DEAL_REASON_SL : DEAL_REASON_TP;
      for(int i=0;i<HistoryDealsTotal();i++) { ulong deal=HistoryDealGetTicket(i); if(HistoryDealGetInteger(deal,DEAL_ENTRY)==DEAL_ENTRY_OUT && HistoryDealGetInteger(deal,DEAL_REASON)==reason) matched=true; }
      AZAssert(matched,az_execution_phase==1 ? "native_sl_exit" : "native_tp_exit");
      if(!AZNativeLedgerCase(0)) { AZExecutionTesterSummary(); return; }
      if(az_execution_phase==2)
      {
         if(!AZNativeExecutorStart()) { AZExecutionTesterSummary(); return; }
         AZNativeExecutorPoll(); return;
      }
   }
   if(!AZNativeLedgerCase(0)) { AZExecutionTesterSummary(); return; }
   AZQuote quote; bool quoted=az_execution_native.Quote(_Symbol,quote,error); AZAssert(quoted,"native_executable_quote");
   double profit=0,margin=0; bool calculated=az_execution_native.CalcProfit(ORDER_TYPE_BUY,_Symbol,0.01,quote.ask,quote.ask-0.10,profit,error);
   AZAssert(calculated && MathAbs(profit+0.10)<1e-7,"actual_native_OrderCalcProfit");
   bool margined=az_execution_native.CalcMargin(ORDER_TYPE_BUY,_Symbol,0.01,quote.ask,margin,error);
   AZAssert(margined && margin>0,"actual_native_OrderCalcMargin"); az_execution_calls+=2;
   MqlTradeRequest request; MqlTradeResult result; MqlTradeCheckResult check; ZeroMemory(request); ZeroMemory(result); ZeroMemory(check);
   request.action=TRADE_ACTION_DEAL; request.symbol=_Symbol; request.magic=9401; request.type=ORDER_TYPE_BUY; request.volume=0.01;
   request.price=quote.ask; request.type_filling=ORDER_FILLING_FOK; request.sl=NormalizeDouble(quote.bid-(az_execution_phase==0 ? 0.02 : 0.5),2);
   request.tp=NormalizeDouble(quote.ask+(az_execution_phase==0 ? 0.50 : 0.01),2); request.comment="AZ03 isolated execution";
   bool checked=az_execution_native.Check(request,check,error); AZAssert(checked && (check.retcode==0 || check.retcode==TRADE_RETCODE_DONE),"actual_native_OrderCheck");
   if(!checked || (check.retcode!=0 && check.retcode!=TRADE_RETCODE_DONE)) { Print("AZ03 native check reason=",error.code," retcode=",check.retcode," comment=",check.comment); AZExecutionTesterSummary(); return; }
   bool sent=az_execution_native.Send(request,result,error); az_execution_calls+=2;
   AZAssert(sent && result.retcode==TRADE_RETCODE_DONE && result.deal>0,"actual_native_OrderSend_simulated_fill");
   AZAssert(PositionsTotal()==1 && PositionGetTicket(0)>0 && PositionGetDouble(POSITION_SL)==request.sl && PositionGetDouble(POSITION_TP)==request.tp,"native_initial_fill_has_server_protection");
   if(sent) { AZNativeSLTPCheckCases(); AZNativeLedgerCase(1,true); }
   az_execution_phase++;
   if(!sent) AZExecutionTesterSummary();
}
#endif
#endif

#ifndef AZ03_CLOCK_MAINTENANCE_CASES_MQH
#define AZ03_CLOCK_MAINTENANCE_CASES_MQH
AZClockMap AZClockExtensionFixture(const AZClockMap &original)
{
   AZClockMap map=original; int n=ArraySize(map.rows); ArrayResize(map.rows,n+1);
   AZClockRow row=map.rows[n-1]; row.server_from=row.server_until; row.utc_from=row.utc_until;
   row.server_until+=86400; row.utc_until+=86400; row.provenance="new independent fixture acquisition";
   map.rows[n]=row; map.server_until=row.server_until; map.evidence_id.value="fixture-extension-1"; return map;
}
string AZClockStateDigest(AZState &state)
{ CAZBinaryIO io; uchar bytes[]; string digest; return AZStateCodeAZState(io,state) && io.Bytes(bytes) && AZBinaryDigest(bytes,digest) ? digest : ""; }
void AZClockAppendBoundaryCases()
{
   AZError error; AZClockMap original=AZFixtureClock(),valid=AZClockExtensionFixture(original);
   for(int mode=0;mode<6;mode++)
   {
      AZClockMap changed=valid;
      if(mode==0) { changed.rows[1].offset_seconds=3600; changed.rows[1].utc_from-=3600; changed.rows[1].utc_until-=3600; }
      if(mode==1) { changed.rows[1].offset_seconds=-3600; changed.rows[1].server_from-=3600; changed.rows[1].server_until-=3600; changed.server_until-=3600; }
      if(mode==2) changed.rows[1].provenance="";
      if(mode==3) { ArrayResize(changed.ny_rows,4); changed.ny_rows[3]=changed.ny_rows[2]; changed.ny_rows[3].utc_from=changed.ny_rows[2].utc_until-1; changed.ny_rows[3].utc_until+=86400; }
      if(mode==4) ArrayResize(changed.rows,513);
      if(mode==5) ArrayResize(changed.ny_rows,2);
      AZAssert(!AZClockAppend(original,changed,error),"clock_extension_interval_boundary_rejected_"+IntegerToString(mode));
   }
   AZClockMap gap=valid; gap.rows[1].server_from+=7200; gap.rows[1].server_until+=7200;
   gap.rows[1].offset_seconds=3600; gap.rows[1].utc_from+=3600; gap.rows[1].utc_until+=3600; gap.server_until+=7200;
   datetime mapped=0; bool accepted=AZClockAppend(original,gap,error);
   AZAssert(accepted && !AZMapTime(original.server_until,gap,mapped,error),"clock_extension_explicit_gap_stays_unmapped");
   AZAssert(accepted && AZMapTime(gap.rows[1].server_from,gap,mapped,error) && (long)mapped==gap.rows[1].utc_from,"clock_extension_new_offset_requires_explicit_forward_evidence");
}
string AZClockConsumedDigest(const AZState &state)
{
   AZState copy=state; copy.strategy.map=AZFixtureClock(); CAZBinaryIO io; uchar bytes[]; string digest;
   bool ok=AZStateCodeAZFeedCheckpoint(io,copy.feed) && AZStateCodeAZStrategyCheckpoint(io,copy.strategy) &&
      AZStateCodeAZH1Checkpoint(io,copy.h1) && AZStateCodeAZLiquidityCheckpoint(io,copy.liquidity) &&
      AZStateCodeAZIfvgCheckpoint(io,copy.ifvg) && AZStateCodeAZOBCheckpoint(io,copy.order_block) && io.Long(copy.controller.last_strategy_close);
   for(int i=0;i<ArraySize(copy.consumed_regions);i++) ok=ok && AZStateCodeAZConsumedRegion(io,copy.consumed_regions[i]);
   for(int i=0;i<ArraySize(copy.attempts);i++) ok=ok && AZStateCodeAZAttempt(io,copy.attempts[i]);
   return ok && io.Bytes(bytes) && AZBinaryDigest(bytes,digest) ? digest : "";
}
void AZClockPopulatedControllerCases()
{
   for(int mode=0;mode<4;mode++)
   {
      AZError error; CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZControllerFixture(broker,shared,setup,ready,IntegerToString(9811+mode)); broker.refresh_uptime=true; AZBinding b=shared.value.envelope.binding;
      AZState seeded; seeded.envelope.binding=b; seeded.controls.configuration=AZControllerConfiguration(broker,b); seeded.controls.configuration.confirmed=true;
      if(mode==3) seeded.controls.configuration.economics[0].valid_until=broker.account.server_epoch;
      CAZFixtureRates rates; AZFixtureSource(rates);
      for(int i=0;i<ArraySize(rates.five);i++) rates.five[i].envelope.binding=b;
      for(int i=0;i<ArraySize(rates.hour);i++) rates.hour[i].envelope.binding=b;
      CAZFeed feed; CAZStrategy strategy; AZBar five[],hours[]; AZHealth health;
      bool populated=feed.Configure(b.symbol,seeded.controls.configuration.clock,GetPointer(rates),error) &&
         AZFixtureReady(feed,rates,five,hours,health,error) && strategy.Init(broker.account.economics[0].spec,seeded.controls.configuration.clock,error);
      int used=0;
      for(int i=0;i<ArraySize(five) && populated;i++)
      {
         AZBar new_hours[]; int n=0;
         while(used<ArraySize(hours) && hours[used].server_close<=five[i].server_close)
         { ArrayResize(new_hours,n+1); new_hours[n++]=hours[used++]; }
         AZDecision decisions[]; AZSetup selected[]; populated=strategy.Step(five[i],new_hours,decisions,selected,error);
      }
      feed.Checkpoint(seeded); populated=populated && strategy.Save(seeded,error) && AZRegionConsume(setup,(datetime)(broker.account.server_epoch-300),seeded,error);
      seeded.controller.last_strategy_close=broker.account.server_epoch;
      ArrayResize(seeded.attempts,1); seeded.attempts[0].id="original-attempt"; seeded.attempts[0].setup_id=setup.id; seeded.attempts[0].status="filled";
      if(mode==1) { ArrayResize(seeded.intents,1); seeded.intents[0].id="unresolved-entry"; seeded.intents[0].envelope.binding=b; seeded.intents[0].status="unknown"; }
      if(mode==2)
      {
         AZManualRecord r; r.consent.envelope.binding=b; r.consent.id="manual-consent"; r.consent.ticket="777"; r.consent.identifier="778"; r.consent.magic="0";
         r.consent.symbol=b.symbol; r.consent.direction="long"; r.consent.lots=1; r.consent.entry=1000; r.consent.initial_stop=950; r.consent.target=1112.5;
         r.consent.original_atr=4; r.consent.original_tick_size=0.01; r.consent.confirmed=true; r.status="watching"; r.expected_stop=950;
         r.adopted_server=broker.account.server_epoch-300; r.managed_close=r.adopted_server; r.amendment_phase="unknown"; r.amendment_id="unresolved-manual";
         r.pending_sl=1010; r.amendment_close=broker.account.server_epoch; ArrayResize(seeded.manual,1); seeded.manual[0]=r;
      }
      shared.value=seeded; CAZOwnership owner; CAZJournal journal;
      AZAssert(populated && ArraySize(seeded.feed.m5)==200 && ArraySize(seeded.strategy.history)==200 && AZControllerOpen(owner,journal,shared,error),"clock_extension_populated_checkpoint_"+IntegerToString(mode));
      journal.Close(); owner.Release(error); CAZController controller;
      AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),NULL,false),"clock_extension_populated_init_"+IntegerToString(mode));
      AZState before,after; controller.State(before); string original=AZClockConsumedDigest(before),full=AZClockStateDigest(before);
      AZControlRequest request; request.binding=b; request.action="clock_extension"; request.configuration=before.controls.configuration;
      request.configuration.confirmed=false; request.configuration.clock=AZClockExtensionFixture(before.strategy.map);
      bool extended=controller.Stage(request,error) && controller.Confirm(error); controller.State(after);
      bool success=mode==0 || mode==3;
      AZAssert(success ? extended && StringLen(original)==64 && AZClockConsumedDigest(after)==original &&
         (mode!=3 || !AZEconomicsValid(after.controls.configuration.economics[0],broker.account.server_epoch)) :
         !extended && error.code=="management_waits_reconciliation" && AZClockStateDigest(after)==full,"clock_extension_populated_preservation_or_unresolved_refusal_"+IntegerToString(mode));
      if(success)
      {
         controller.Shutdown(); CAZController restart;
         bool restored=restart.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),NULL,false); restart.State(after);
         AZAssert(restored && AZClockConsumedDigest(after)==original && broker.sends==0,"clock_extension_populated_literal_restart"); restart.Shutdown();
      }
      else controller.Shutdown();
   }
}
void AZControllerClockExtensionCases()
{
   AZClockAppendBoundaryCases();
   AZClockPopulatedControllerCases();
   AZError error; CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,"9810"); broker.refresh_uptime=true; AZBinding b=unused.value.envelope.binding;
   CAZFixtureRates rates; AZFixtureSource(rates); rates.fail_read=true; CAZControllerService service; CAZController controller;
   AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false),"clock_extension_init");
   AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=AZControllerConfiguration(broker,b);
   AZAssert(controller.Stage(request,error) && controller.Confirm(error),"clock_extension_initial_configuration");
   service.absent=false; service.value.binding=b; service.value.id="extension-service"; service.value.calendar_status="ready"; service.value.calendar=ready.calendar;
   AZControllerClockProof(service.value,b,broker.account.server_epoch); service.value.sequence=7;
   service.value.produced_server=broker.account.server_epoch; service.value.expires_server=broker.account.server_epoch+600;
   AZControllerRefreshService(controller,error);
   AZState original,after; controller.State(original); request.action="clock_extension";
   request.configuration=original.controls.configuration; request.configuration.confirmed=false;
   request.configuration.clock=AZClockExtensionFixture(original.strategy.map);
   AZControlRequest valid=request;
   for(int mode=0;mode<13;mode++)
   {
      request=valid;
      if(mode==0) request.configuration.clock.rows[0].offset_seconds++;
      if(mode==1) request.configuration.clock.ny_rows[0].offset_seconds=-14400;
      if(mode==2) request.configuration.version="changed-collection-identity";
      if(mode==3) request.configuration.be_policy.reserve_per_lot.value++;
      if(mode==4) request.configuration.clock.rows[1].server_from--;
      if(mode==5) { request.configuration.clock.rows[1].utc_from--; request.configuration.clock.rows[1].server_from--; }
      if(mode==6) request.configuration.clock.map_version="changed-lineage";
      if(mode==7) request.configuration.clock.evidence_id=original.strategy.map.evidence_id;
      if(mode==8) request.configuration.clock=original.strategy.map;
      if(mode==9) request.action="configuration";
      if(mode==10) request.configuration.clock.envelope.time_basis="utc";
      if(mode==11) { ArrayResize(broker.account.orders,1); broker.account.orders[0].ticket="555"; AZSealSnapshot(broker.account,error); }
      if(mode==12)
      {
         AZBrokerPosition p; p.ticket="556"; p.identifier="557"; p.magic="0"; p.symbol=b.symbol; p.direction="long";
         p.entry=1000; p.lots=1; p.stop=950; p.target=1112.5; p.quote=broker.account.quote; p.spec=broker.account.economics[0].spec;
         p.quote_ready=true; p.spec_ready=true; p.valuation_ready=true; p.remaining_price_loss=49; p.future_cost_reserve=42; p.margin=100;
         p.economics_id=broker.account.economics[0].id; ArrayResize(broker.account.positions,1); broker.account.positions[0]=p;
         AZSealSnapshot(broker.account,error); AZAssert(AZSnapshotValid(broker.account,error),"clock_extension_exposure_fixture_is_valid_snapshot");
      }
      AZState before; controller.State(before); string digest=AZClockStateDigest(before);
      bool denied=!(controller.Stage(request,error) && controller.Confirm(error)); controller.State(after);
      AZAssert(denied && StringLen(digest)==64 && AZClockStateDigest(after)==digest,"clock_extension_reject_without_mutation_"+IntegerToString(mode));
      ArrayResize(broker.account.orders,0); ArrayResize(broker.account.positions,0); AZSealSnapshot(broker.account,error);
   }
   request.action="Live"; bool requested=controller.Stage(request,error) && controller.Confirm(error);
   AZState before_live; controller.State(before_live); string live_digest=AZClockStateDigest(before_live); request=valid;
   bool live_denied=!(controller.Stage(request,error) && controller.Confirm(error)); controller.State(after);
   AZAssert(requested && live_denied && AZClockStateDigest(after)==live_digest,"clock_extension_refuses_requested_live_even_without_activation");
   request.action="Observe"; AZAssert(controller.Stage(request,error) && controller.Confirm(error),"clock_extension_restore_requested_observe");
   request=valid; bool extended=controller.Stage(request,error) && controller.Confirm(error); controller.State(after);
   AZAssert(extended && ArraySize(after.strategy.map.rows)==2 && after.controls.configuration.id==original.controls.configuration.id &&
      after.controls.configuration.version==original.controls.configuration.version && after.controller.service_sequence==7 &&
      after.controller.service_digest==original.controller.service_digest,"clock_extension_preserves_collection_and_service_floor");
   controller.Readiness(ready,error);
   AZAssert(extended && StringLen(ready.clock.id)==0,"clock_extension_old_service_map_loses_clock_capability");
   service.value.clock=request.configuration.clock; service.value.sequence=8; AZControllerRefreshService(controller,error); controller.Readiness(ready,error); controller.State(after);
   AZAssert(extended && StringLen(ready.clock.id)>0 && after.controller.service_sequence==8,"clock_extension_requires_matching_newer_service");
   controller.Shutdown(); CAZController restart;
   bool restored=restart.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false); restart.State(after);
   AZAssert(extended && restored && ArraySize(after.strategy.map.rows)==2 && after.controller.service_sequence==8 && broker.sends==0,"clock_extension_literal_restart_without_send"); restart.Shutdown();
}
#endif

#ifndef AZ03_TESTS_CLOCK_CATCHUP_CASES_MQH
#define AZ03_TESTS_CLOCK_CATCHUP_CASES_MQH
// Real monotonic timing, synthetic market/HTTP observations, actual producer,
// proof files, controller Timer, local service reader and journal checkpoint.
class CAZCatchupSource : public IAZClockObservationSource
{
public:
   long origin; AZClockProcessMarker marker; double bid,ask;
   CAZCatchupSource() { origin=(long)GetTickCount64(); bid=999; ask=1000; }
   long ServerMsc() { return 1767672000000+((long)GetTickCount64()-origin); }
   virtual long UptimeMsc() override { return (long)GetTickCount64(); }
   virtual bool ProcessMarker(AZClockProcessMarker &out,AZError &error) override { out=marker; return true; }
   virtual bool Quote(const AZBinding &binding,AZClockQuoteProof &out,AZError &error) override
   {
      AZClockQuoteProof q; ZeroMemory(q); q.symbol=binding.symbol; q.observed_uptime_msc=(long)GetTickCount64();
      q.server_msc=1767672000000+q.observed_uptime_msc-origin; q.bid=bid; q.ask=ask; out=q; return true;
   }
};
class CAZCatchupHttp : public IAZHttp
{
public:
   long origin;
   CAZCatchupHttp() { origin=0; }
   virtual bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error) override
   {
      AZHttpReply r; ZeroMemory(r); r.start_msc=(long)GetTickCount64(); r.end_msc=r.start_msc;
      r.status=StringFind(endpoint,"cloudflare")>=0 ? 200 : 204;
      r.headers=StringFormat("Date: Tue, 06 Jan 2026 01:00:%02d GMT\r\n",(int)((r.start_msc-origin)/1000));
      r.body=""; ArrayResize(r.raw_body,0); reply=r; return true;
   }
};
struct AZCatchupResult
{
   bool setup,adopted,fresh_exact,stale_refused;
   int publications,calls; string reason;
};
void AZCatchupWait(const long until)
{ while(!IsStopped() && (long)GetTickCount64()<until) { } }
void AZCatchupAccount(CAZExecutionBroker &broker,CAZCatchupSource &source)
{
   broker.account.server_epoch=source.ServerMsc()/1000;
   broker.account.quote.server_epoch=broker.account.server_epoch;
   broker.account.quote.bid=source.bid; broker.account.quote.ask=source.ask;
   broker.history.until_server=broker.account.server_epoch;
   AZError ignored; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,ignored);
}
bool AZCatchupPublish(const string home,const AZBinding &b,CAZClockProducer &producer,const long sequence,CAZCatchupSource &source,AZServiceSnapshot &frame,AZError &error)
{
   AZServiceSnapshot out; ZeroMemory(out); out.binding=b; out.id="catchup-service"; out.sequence=sequence;
   out.config_id="native-fixture-config"; out.config_version="v1";
   out.produced_server=source.ServerMsc()/1000; out.expires_server=out.produced_server+43200;
   if(!producer.Lease(out.lease) || !producer.Coverage(out.coverage,error) || !producer.Head(out.proof_head)) return false;
   out.service_instance=out.lease.service_instance; out.consumer_instance=out.lease.consumer_instance; out.challenge_nonce=out.lease.challenge_nonce;
   out.clock_status="ready"; out.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; out.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   out.produced_uptime_msc=producer.ProducedUptime(); out.pair_uptime_msc=producer.PairUptime();
   frame=out; return AZPublishServiceSnapshotV2(home,frame,error);
}
AZCatchupResult AZCatchupRun(const bool populated)
{
   AZCatchupResult result; ZeroMemory(result); AZError error;
   CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,populated ? "9797" : "9796"); broker.refresh_uptime=true;
   AZBinding b=unused.value.envelope.binding;
   CAZFixtureRates rates; AZFixtureSource(rates); rates.fail_read=true;
   string home=""; AZStorageDirectory(AZCITimerRoot(),b,home,error); AZCIMakeDirs(home);
   CAZServiceInputs inputs; CAZController first,restarted; CAZController *controller=GetPointer(first);
   AZClockMap map; AZCIMap(map); map.envelope.binding=b; string map_digest=""; AZClockMapDigest(map,map_digest,error);
   AZClockLeasePolicy policy; AZCIPolicy(policy,map_digest); policy.binding=b;
   policy.config_id="native-fixture-config"; policy.config_version="v1";
   policy.build_hash=az_controller_build; policy.reference_hash=az_controller_reference; policy.confirmed=false;
   AZLocalConfiguration config; config.binding=b; config.id=policy.config_id; config.version=policy.config_version;
   config.source_id="explicit-fixture-evidence"; config.build_hash=az_controller_build; config.reference_hash=az_controller_reference;
   config.clock=map; ArrayResize(config.economics,1); config.economics[0]=broker.account.economics[0];
   config.anchor=broker.history; config.be_policy=AZManagementPolicy(b);
   bool ok=inputs.Configure(home,b,error) && controller.Init(AZCITimerRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(inputs),false);
   AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=config;
   ok=ok && controller.Stage(request,error) && controller.Confirm(error);
   request.action="clock_lease_policy"; request.lease_policy=policy;
   ok=ok && controller.Stage(request,error) && controller.Confirm(error); policy.confirmed=true;
   CAZCatchupSource source; source.bid=broker.account.quote.bid; source.ask=broker.account.quote.ask;
   source.marker.binding=b; source.marker.service_instance="svc-catchup"; source.marker.started_uptime_msc=source.origin;
   CAZCatchupHttp cf,go; cf.origin=source.origin; go.origin=source.origin;
   AZClockChallenge challenge; CAZFileProofStore store; CAZClockProofWriter writer;
   AZClockLineage lineages[]; AZCILineages(lineages,policy,map);
   ok=ok && AZReadClockChallenge(home,challenge,error) && AZPublishClockProcessMarker(home,source.marker,error) && store.Configure(home,error) && writer.Configure(store,home,b,error) && writer.Begin(lineages,error);
   CAZClockProducer producer; int stage=0; bool stepped=false;
   ok=ok && producer.Configure(b,policy,map,source.marker.service_instance,challenge,writer,GetPointer(source),GetPointer(cf),GetPointer(go),error) && producer.PairStep(false,stage,error) && producer.PairStep(false,stage,error) && producer.PollFromSource(stepped,error);
   AZServiceSnapshot frame; long sequence=1;
   if(populated && ok)
   {
      ok=AZCatchupPublish(home,b,producer,sequence,source,frame,error);
      bool initial=false;
      for(int i=0;i<30 && ok && !initial;i++)
      {
         AZCatchupAccount(broker,source); controller.TradeChanged(); controller.Tick(error); ok=controller.Timer(error);
         AZState state; controller.State(state); initial=state.controller.service_sequence==sequence;
      }
      if(!initial) { AZHealth h; controller.Health(h); string why=""; for(int i=0;i<ArraySize(h.components);i++) if(h.components[i].name=="service") why=h.components[i].reason; PrintFormat("AZ03 catchup setup_initial ok=%d reason=%s error=%s",ok,why,error.code); }
      ok=ok && initial; controller.Shutdown(); controller=GetPointer(restarted);
      ok=ok && controller.Init(AZCITimerRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(inputs),false) && AZReadClockChallenge(home,challenge,error);
      ok=ok && producer.Configure(b,policy,map,source.marker.service_instance,challenge,writer,GetPointer(source),GetPointer(cf),GetPointer(go),error) && producer.PairStep(true,stage,error) && producer.PairStep(true,stage,error);
      sequence++;
   }
   // Many genuine quote-only batches, with no invented time or coverage.
   for(int i=0;i<18 && ok;i++) ok=producer.PollFromSource(stepped,error);
   ok=ok && AZCatchupPublish(home,b,producer,sequence,source,frame,error);
   result.setup=ok;
   if(!ok) { result.reason=error.code; PrintFormat("AZ03 catchup setup_failed populated=%d error=%s",populated,error.code); controller.Shutdown(); return result; }
   AZState initial_state; controller.State(initial_state);
   long initial_floor=initial_state.controller.service_sequence; bool no_obsolete_commit=true;
   long started=(long)GetTickCount64(),next_publication=started+1000;
   long deadline=started+7500;
   while(!IsStopped() && (long)GetTickCount64()<deadline && !result.adopted)
   {
      long now=(long)GetTickCount64();
      if(now>=next_publication)
      {
         ok=producer.PollFromSource(stepped,error) && AZCatchupPublish(home,b,producer,++sequence,source,frame,error);
         result.publications++; next_publication+=1000;
         if(!ok) break;
      }
      AZCatchupAccount(broker,source); controller.TradeChanged(); controller.Tick(error);
      ok=controller.Timer(error); result.calls++;
      AZState state; controller.State(state);
      if(state.controller.service_sequence!=initial_floor && state.controller.service_sequence!=sequence) no_obsolete_commit=false;
      result.adopted=ok && state.controller.service_sequence==sequence;
      if(result.adopted)
      {
         string digest=""; AZServiceDigestV2(frame,digest);
         AZOperatingClockCheckpoint cp; long js=0,gen=0; string jd="";
         result.fresh_exact=no_obsolete_commit && state.controller.service_digest==digest && (long)GetTickCount64()-frame.produced_uptime_msc<=3000 &&
            AZReadCommittedOperatingCheckpoint(home,cp,js,gen,jd,error) && cp.proof_head.last_digest==frame.proof_head.last_digest && cp.proof_head.last_sequence==frame.proof_head.last_sequence && AZClockCoverageEqual(cp.coverage,frame.coverage) && broker.sends==0;
      }
      else AZCatchupWait(now+100);
   }
   result.reason=error.code;
   // A later sequence with an old observation is never a fresh capability.
   AZState before,after; controller.State(before);
   frame.sequence=sequence+1; frame.produced_uptime_msc=(long)GetTickCount64()-3001;
   AZPublishServiceSnapshotV2(home,frame,error); AZCatchupWait((long)GetTickCount64()+1001);
   AZCatchupAccount(broker,source); controller.TradeChanged(); controller.Tick(error); controller.Timer(error); controller.State(after);
   AZHealth health; controller.Health(health); string reason="";
   for(int i=0;i<ArraySize(health.components);i++) if(health.components[i].name=="service") reason=health.components[i].reason;
   result.stale_refused=after.controller.service_sequence==before.controller.service_sequence && after.controller.service_digest==before.controller.service_digest && reason=="operating_runtime_freshness";
   PrintFormat("AZ03 catchup populated=%d setup=%d adopted=%d exact=%d stale_refused=%d publications=%d calls=%d reason=%s",populated,result.setup,result.adopted,result.fresh_exact,result.stale_refused,result.publications,result.calls,result.reason);
   controller.Shutdown(); return result;
}
void AZClockCatchupCases()
{
   AZCatchupResult empty=AZCatchupRun(false);
   AZAssert(empty.setup && empty.adopted && empty.fresh_exact && empty.publications>=2,"moving_empty_checkpoint_adopts_fresh_verified_descendant");
   AZAssert(empty.setup && empty.stale_refused,"moving_empty_checkpoint_stale_frame_cannot_advance_authority");
   AZCatchupResult populated=AZCatchupRun(true);
   AZAssert(populated.setup && populated.adopted && populated.fresh_exact && populated.publications>=2,"moving_populated_checkpoint_adopts_fresh_verified_descendant");
   AZAssert(populated.setup && populated.stale_refused,"moving_populated_checkpoint_stale_frame_cannot_advance_authority");
}
#endif

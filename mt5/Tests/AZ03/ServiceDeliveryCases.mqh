#ifndef AZ03_TESTS_SERVICE_DELIVERY_CASES_MQH
#define AZ03_TESTS_SERVICE_DELIVERY_CASES_MQH
#include "Telemetry.mqh"
#include "Services/Telegram.mqh"
#include "FakeTransport.mqh"
// Real producer journal -> Record()/Committed() -> independent native consumer.
// Transport is always fake; real executor integration below uses fake broker only.
class CAZServiceProducer
{
private:
   CAZOwnership m_owner; CAZJournal m_journal; CAZMutableState m_state; CAZTelemetry m_telemetry;
public:
   AZBinding binding; string root,home;
   bool Configure(const string magic,AZError &error)
   {
      // ROUND18 Item 3 (d): services fixture migration, option (a)
      // of the ROUND16 P1P3 review. The 43-character root made the
      // owner directory 108 relative characters, whose artifact
      // destination is 259 units on a 58-unit Common path and must
      // refuse under the 258 bound, so positive Loop cases could
      // never run on that machine. The 40-character short root
      // (same 32-hex nonce, distinct "AZ03-T/" prefix, same
      // binding-hash isolation) makes the owner directory 105 and
      // the destination 256, with the bound itself unchanged. This
      // migration is safe ONLY because Loop.Configure and
      // Credentials.Load now parse the root from the home by
      // segments (AZStorageRootFromHome); under the old fixed
      // offsets they would have reconstructed the long root and
      // refused these homes. What the services cases test -
      // delivery, outbox, credentials, Loop Step/pair/proof - is
      // unchanged; only the fixture namespace shortens. The
      // long-root refusal itself is still covered by the
      // integration suite (timer_original_home_bound_consistent
      // and timer_short_root_overlimit_still_refused), and a
      // bound-consistency case is added in ServiceRuntimeCases.
      root="AZ03-T/"+AZ03_RUN_NONCE+"/"; binding.server="delivery-fixture"; binding.login="1"; binding.symbol="NAS100"; binding.magic=magic;
      m_state.value.envelope.binding=binding; string a="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",b="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
      if(!m_owner.Configure(root,error) || !m_owner.Acquire(binding,error) || !m_journal.Configure(root,binding,GetPointer(m_owner),error) || !m_journal.Create(m_state.value,error) || !m_telemetry.Configure(root,binding,GetPointer(m_state),GetPointer(m_owner),a,b,error)) return false;
      home=m_owner.Directory(); return true;
   }
   string LastName() { return StringFormat("%020I64d.json",m_state.value.event_sequence); }
   bool Publish(const AZEvent &event,AZError &error)
   {
      AZState next=m_state.value; if(!AZQueueEvent(next,event,error) || !m_journal.Commit(next,error)) return false;
      m_journal.Stamp(next); m_state.value=next; long through=0; if(!m_telemetry.Pump(through,error)) return false;
      next=m_state.value; next.published_sequence=through; ArrayResize(next.pending_events,0);
      if(!m_journal.Commit(next,error)) return false; m_journal.Stamp(next); m_state.value=next; return true;
   }
};
AZEvent AZServiceEvent(const AZBinding &binding,const string id,const string name,const long now)
{
   AZEvent event; event.binding=binding; event.id=id; event.name=name; event.utc="2026-01-06T04:00:00+00:00"; event.server_msc=now*1000;
   event.ticket="9007199254740993"; event.ticket_basis="position"; event.position_id="18446744073709551615"; event.order_id="9007199254740994"; event.deal_id="9007199254740995";
   event.reason="DEAL_REASON_EXPERT"; event.setup_id="thiết lập \"A\""; event.source_id="O02"; event.attempt_id="attempt-1"; event.proof_basis="native_deal";
   event.detail_json="{\"ghi_chú\":\"Việt Nam\\nBE\"}"; return event;
}
bool AZServiceCredentials(const string home,const AZBinding &b,CAZCredentials &credentials,AZError &error,const string token="123:SECRET",const string chat="42")
{
   string text="server="+b.server+"\nlogin="+b.login+"\nsymbol="+b.symbol+"\nmagic="+b.magic+"\nbot_username=fixture\nchat_ref="+chat+"\ntoken="+token+"\n";
   return AZServiceWrite(home+"az03-services.credentials",text) && credentials.Configure(b,error) && credentials.Load(home,error);
}
bool AZServiceDue(CAZOutbox &box,const datetime now,AZEvent &event,AZError &error)
{ for(int i=0;i<3;i++) if(box.Next(now,event,error)) return true; return false; }
class CAZAttemptTransport : public CAZFakeTransport
{
public:
   CAZOutbox *box; string event_id; bool persisted_before_http;
   CAZAttemptTransport() { box=NULL; persisted_before_http=false; }
   bool Request(const string method,const string endpoint,const uchar &body[],const int timeout,AZHttpReply &reply,AZError &error) override
   {
      AZDelivery saved; persisted_before_http=CheckPointer(box)!=POINTER_INVALID && box.Receipt(event_id,saved) && saved.status=="uncertain" && saved.attempts>0;
      return CAZFakeTransport::Request(method,endpoint,body,timeout,reply,error);
   }
};
string AZServiceUTF8Hex(const string value)
{
   uchar bytes[]; int count=StringToCharArray(value,bytes,0,WHOLE_ARRAY,CP_UTF8)-1; string result="";
   for(int i=0;i<count;i++) result+=StringFormat("%02X",bytes[i]);
   return result;
}
void AZServiceExecutorRequestCases()
{
   AZError error; CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,shared,setup,ready,"9811"); CAZOwnership owner; CAZJournal journal;
   AZAssert(AZControllerOpen(owner,journal,shared,error),"service_executor_real_journal");
   broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.unknown=true;
   AZControllerReady(broker,shared,owner,ready);
   CAZOutbox box; CAZTelemetry telemetry;
   AZAssert(box.Configure(AZStateRoot(),shared.value.envelope.binding,broker.account.server_epoch,error) &&
      telemetry.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"service_executor_consumer_before_publication");
   CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
   AZDecision decision; bool entered=executor.Enter(setup,(datetime)AZH1Epoch(setup.inversion_time),decision,error);
   string intent_id="",unknown_id=""; bool timestamped=true;
   for(int i=0;i<ArraySize(shared.value.pending_events);i++)
   {
      AZEvent e=shared.value.pending_events[i].event;
      if(e.name=="entry_intent") intent_id=e.id;
      if(e.name=="entry_result" && e.reason=="unknown") unknown_id=e.id;
      if(e.proof_basis=="request") timestamped=timestamped && e.server_msc==shared.value.intents[0].created_server*1000 && e.time_basis=="utc" && StringLen(e.utc)>0;
   }
   AZAssert(!entered && broker.sends==1 && ArraySize(shared.value.positions)==0 && StringLen(intent_id)>0 && StringLen(unknown_id)>0,"service_executor_actual_unknown_without_fill");
   AZAssert(timestamped,"service_executor_request_observed_broker_timestamp");
   long through=0; AZAssert(telemetry.Pump(through,error) && through==2,"service_executor_actual_telemetry_commit");
   AZEvent next; bool found=false;
   for(int i=0;i<4;i++) if(box.Next(broker.account.server_epoch,next,error) && next.id==unknown_id) { found=true; break; }
   if(!found || next.name!="entry_result" || next.reason!="unknown" || next.proof_basis!="request" || next.ticket!="" || next.position_id!="")
      Print("AZ03 SERVICE DIAGNOSTIC unknown found=",found," id=",next.id," expected=",unknown_id," name=",next.name," reason=",next.reason," proof=",next.proof_basis," ticket=[",next.ticket,"] position=[",next.position_id,"] error=",error.code);
   AZAssert(found && next.name=="entry_result" && next.reason=="unknown" && next.proof_basis=="request" && next.ticket=="" && next.position_id=="", "service_executor_unknown_consumable_without_fill_identity");
   CAZCredentials credentials; CAZAttemptTransport http; http.box=GetPointer(box); http.event_id=unknown_id; CAZTelegram telegram;
   AZAssert(AZServiceCredentials(owner.Directory(),shared.value.envelope.binding,credentials,error) &&
      telegram.Configure(GetPointer(http),GetPointer(credentials),GetPointer(box),shared.value.envelope.binding,error),"service_executor_private_delivery_configuration");
   http.scripted_status=500; http.scripted_error="timeout after remote acceptance"; AZDelivery delivery;
   AZAssert(!telegram.DeliverAt(next,broker.account.server_epoch,delivery,error) && delivery.status=="uncertain" && http.requests==1 && http.persisted_before_http,"service_executor_unknown_delivery_attempt_held");
   CAZServiceJson payload; string text; bool decoded=payload.Parse(CharArrayToString(http.last_body,0,ArraySize(http.last_body),CP_UTF8)) && payload.String(0,"text",text);
   string prefix="59C3AA752063E1BAA775206368C6B0612078C3A163206E68E1BAAD6E206B68E1BB9B70206CE1BB876E68";
   int newline=StringFind(text,"\n");
   AZAssert(decoded && newline>0 && AZServiceUTF8Hex(StringSubstr(text,0,newline))==prefix && StringFind(text,"entry_filled")<0 && StringFind(text,"entry_result")>=0 && StringFind(text,unknown_id)>=0,"service_executor_request_unicode_without_confirmed_fill");
   CAZOutbox recovered; AZDelivery saved;
   AZAssert(recovered.Configure(AZStateRoot(),shared.value.envelope.binding,broker.account.server_epoch+1,error) && recovered.Receipt(unknown_id,saved) && saved.status=="uncertain" && saved.attempts==1,"service_executor_uncertain_disk_restart");
   CAZTelegram restarted; restarted.Configure(GetPointer(http),GetPointer(credentials),GetPointer(recovered),shared.value.envelope.binding,error); int requests=http.requests;
   AZAssert(!restarted.DeliverAt(next,broker.account.server_epoch+1,delivery,error) && http.requests==requests,"service_executor_uncertain_restart_never_resends");
   for(int i=0;i<4;i++) recovered.Next(broker.account.server_epoch+901,next,error);
   AZAssert(recovered.Receipt(unknown_id,saved) && saved.status=="expired" && saved.attempts==1 && recovered.Receipt(intent_id,saved) && saved.status=="expired" && saved.attempts==0,"service_executor_pending_and_uncertain_expire15minutes");
}
void AZServiceManualRequestCase()
{
   AZError error; CAZManagementBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,shared,setup,ready,"9812"); long adopted=broker.account.server_epoch;
   AZBar history[]; AZManagementBars(history,15,adopted,false); ArrayResize(shared.value.feed.m5,15);
   for(int i=0;i<15;i++) shared.value.feed.m5[i]=history[i];
   AZBrokerPosition live; live.ticket="3000"; live.identifier="4000"; live.symbol="NAS100"; live.magic="987654321"; live.direction="long";
   live.lots=2; live.entry=1000; live.stop=995; live.target=0; live.opened_server=adopted-3600; live.accrued_swap=-4;
   live.quote=broker.account.quote; live.spec=broker.account.economics[0].spec; live.quote_ready=true; live.spec_ready=true; live.valuation_ready=true;
   ArrayResize(broker.account.positions,1); broker.account.positions[0]=live;
   CAZOwnership owner; CAZJournal journal;
   AZAssert(AZControllerOpen(owner,journal,shared,error),"service_manual_real_journal");
   broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.unknown=true;
   AZManagementReady(broker,shared,ready,owner.Generation());
   CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
   CAZManualBE manager(GetPointer(broker),GetPointer(journal),GetPointer(shared),GetPointer(executor)); manager.SetReadiness(ready);
   AZManualConsent consent; consent.envelope.binding=shared.value.envelope.binding; consent.id="service-manual-consent"; consent.confirmed=true;
   consent.ticket=live.ticket; consent.identifier=live.identifier; consent.symbol=live.symbol; consent.magic=live.magic; consent.direction=live.direction;
   consent.lots=live.lots; consent.entry=live.entry; consent.current_stop=live.stop; consent.target=live.target; consent.initial_stop=990;
   consent.original_atr=4; consent.original_tick_size=0.01; consent.confirmed_server=adopted; consent.expires_server=adopted+60; consent.be_policy=AZManagementPolicy(shared.value.envelope.binding);
   AZAssert(manager.Adopt(consent,error),"service_manual_real_consent_adoption");
   CAZOutbox box; CAZTelemetry telemetry;
   AZAssert(box.Configure(AZStateRoot(),shared.value.envelope.binding,adopted,error) &&
      telemetry.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"service_manual_consumer_before_request");
   long close=adopted+2100; AZBar bars[]; AZManagementBars(bars,7,close,true);
   broker.account.server_epoch=close; broker.account.quote.bid=1018; broker.account.quote.ask=1019;
   AZState next_state=shared.value; ArrayResize(next_state.feed.m5,7); for(int i=0;i<7;i++) next_state.feed.m5[i]=bars[i];
   AZManagementCommit(GetPointer(journal),GetPointer(shared),next_state,error);
   AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server); manager.SetReadiness(ready);
   AZEvent observed[]; manager.Process(bars,(datetime)(close-7200),observed,error);
   string event_id=""; bool timestamped=false;
   for(int i=0;i<ArraySize(shared.value.pending_events);i++)
   {
      AZEvent e=shared.value.pending_events[i].event;
      if(e.name=="BE_pending" && e.proof_basis=="request") { event_id=e.id; timestamped=e.server_msc==close*1000 && e.server_msc==shared.value.manual[0].amendment_close*1000 && e.time_basis=="utc" && StringLen(e.utc)>0; }
   }
   AZAssert(broker.sends==1 && ArraySize(shared.value.positions)==0 && StringLen(event_id)>0 && timestamped,"service_manual_pending_observed_broker_timestamp");
   long through=0; AZEvent next;
   bool manual_consumed=telemetry.Pump(through,error) && through==1 && AZServiceDue(box,close,next,error);
   if(!manual_consumed || next.id!=event_id || next.name!="BE_pending" || next.proof_basis!="request" || next.position_id!="" || next.ticket!=live.ticket)
      Print("AZ03 SERVICE DIAGNOSTIC manual consumed=",manual_consumed," through=",through," id=",next.id," expected=",event_id," name=",next.name," proof=",next.proof_basis," ticket=[",next.ticket,"] expected_ticket=",live.ticket," position=[",next.position_id,"] error=",error.code);
   AZAssert(manual_consumed && next.id==event_id && next.name=="BE_pending" && next.proof_basis=="request" && next.position_id=="" && next.ticket==live.ticket,"service_manual_pending_consumed_with_exact_ticket");
   CAZCredentials credentials; CAZAttemptTransport http; http.box=GetPointer(box); http.event_id=event_id; CAZTelegram telegram;
   AZServiceCredentials(owner.Directory(),shared.value.envelope.binding,credentials,error);
   telegram.Configure(GetPointer(http),GetPointer(credentials),GetPointer(box),shared.value.envelope.binding,error);
   http.scripted_body="{\"ok\":true,\"result\":{\"message_id\":201}}"; AZDelivery delivery;
   AZAssert(telegram.DeliverAt(next,close,delivery,error) && delivery.status=="sent" && http.requests==1,"service_manual_pending_notification_delivered");
   CAZServiceJson payload; string text;
   AZAssert(payload.Parse(CharArrayToString(http.last_body,0,ArraySize(http.last_body),CP_UTF8)) && payload.String(0,"text",text) &&
      StringFind(text,"BE_pending")>=0 && StringFind(text,"BE_confirmed")<0 && StringFind(text,"entry_filled")<0 && StringFind(text,live.ticket)>=0,"service_manual_request_never_claims_protection_or_fill");
}
string AZServiceDeliveryCases()
{
   const long now=1767672000; AZError error; CAZServiceProducer producer;
   AZAssert(producer.Configure("9810",error),"delivery_actual_producer_configured");
   AZEvent old=AZServiceEvent(producer.binding,"old-before-enable","entry_filled",now-60);
   AZAssert(producer.Publish(old,error),"delivery_old_event_real_commit");
   CAZOutbox box; AZAssert(box.Configure(producer.root,producer.binding,now,error),"delivery_durable_initial_baseline");
   AZEvent next; AZAssert(!AZServiceDue(box,now,next,error),"delivery_enable_does_not_replay_history");
   CAZCredentials credentials; AZAssert(AZServiceCredentials(producer.home,producer.binding,credentials,error),"delivery_private_credentials");
   CAZAttemptTransport fake; fake.box=GetPointer(box); CAZTelegram telegram;
   AZAssert(telegram.Configure(GetPointer(fake),GetPointer(credentials),GetPointer(box),producer.binding,error),"delivery_bound_configuration");
   string proven_message_id="",timeout_status="",proven_status=""; int proven_attempts=0;
   AZEvent event=AZServiceEvent(producer.binding,"evt-structured","entry_filled",now); AZDelivery delivery;
   AZAssert(producer.Publish(event,error) && AZServiceDue(box,now,next,error) && next.name==event.name && next.version==event.version && next.binding.server==event.binding.server && next.position_id=="18446744073709551615" && next.detail_json==event.detail_json && next.setup_id==event.setup_id,"delivery_real_committed_event_roundtrip");
   fake.event_id=event.id; fake.scripted_body="{\"ok\":true}";
   AZAssert(!telegram.DeliverAt(next,now,delivery,error) && delivery.status=="uncertain","telegram_result_required");
   AZAssert(fake.persisted_before_http,"delivery_uncertainty_persisted_before_transport");
   CAZOutbox restart; AZAssert(restart.Configure(producer.root,producer.binding,now+1,error) && restart.Receipt(event.id,delivery) && delivery.status=="uncertain" && !AZServiceDue(restart,now+1,next,error),"delivery_uncertain_restart_no_automatic_resend");
   AZAssert(!restart.Ack(event.id,"sent",now,error),"delivery_ack_cannot_invent_success");
   string bodies[]={"{\"ok\":true,\"result\":{\"message_id\":9007199254740993}}","{\"ok\":true,\"ok\":false,\"result\":{\"message_id\":7}}","{\"ok\":false,\"error_code\":429,\"parameters\":{\"retry_after\":120}}","{\"ok\":false,\"error_code\":400}","{\"ok\":false,\"error_code\":500}","{\"ok\":true,\"result\":{\"message_id\":\"7\"}}","{\"ok\":true,\"result\":{\"message_id\":1.0}}","{\"ok\":true,\"result\":{\"message_id\":7}} trailing","{\"ok\":false}","{\"ok\":true,\"result\":{\"message_id\":9223372036854775808}}"};
   int statuses[]={200,200,429,400,500,200,200,200,500,200};
   string expected[]={"sent","uncertain","attempted","rejected","attempted","uncertain","uncertain","uncertain","uncertain","uncertain"};
   for(int i=0;i<ArraySize(bodies);i++)
   {
      event=AZServiceEvent(producer.binding,"matrix-"+IntegerToString(i),"entry_filled",now);
      AZAssert(producer.Publish(event,error) && AZServiceDue(box,now,next,error) && next.id==event.id,"delivery_matrix_real_source_"+IntegerToString(i));
      fake.event_id=event.id; fake.scripted_status=statuses[i]; fake.scripted_body=bodies[i]; bool delivered=telegram.DeliverAt(next,now,delivery,error);
      AZAssert(delivery.status==expected[i] && delivered==(i==0),"delivery_matrix_result_"+IntegerToString(i));
      AZDelivery saved; AZAssert(box.Receipt(event.id,saved) && saved.attempts==1 && saved.status==(expected[i]=="attempted" ? "pending" : expected[i]),"delivery_matrix_disk_receipt_"+IntegerToString(i));
      if(i==0)
      {
         proven_message_id=delivery.telegram_message_id; proven_status=delivery.status; proven_attempts=delivery.attempts;
         AZAssert(delivery.telegram_message_id=="9007199254740993","telegram_exact_message_id");
         string request=CharArrayToString(fake.last_body,0,ArraySize(fake.last_body),CP_UTF8); CAZServiceJson json; string text;
         AZAssert(json.Parse(request) && json.String(0,"text",text) && StringGetCharacter(text,0)==0x0110 && StringFind(text,event.setup_id)>=0 && StringFind(text,event.position_id)>=0 && StringFind(request,"SECRET")<0,"delivery_unicode_quotes_linkage");
         int end=StringFind(text,"\n");
         AZAssert(end>0 && AZServiceUTF8Hex(StringSubstr(text,0,end))=="C490C3A32078C3A163206E68E1BAAD6E206DE1BB9F2076E1BB8B207468E1BABF", "delivery_independent_vietnamese_label_bytes");
         AZAssert(AZServiceUTF8Hex(event.setup_id)=="746869E1BABF74206CE1BAAD7020224122" && AZServiceUTF8Hex(event.detail_json)=="7B226768695F6368C3BA223A225669E1BB8774204E616D5C6E4245227D", "delivery_independent_vietnamese_fixture_bytes");
         CAZOutbox after_success; AZAssert(after_success.Configure(producer.root,producer.binding,now,error) && after_success.Receipt(event.id,saved) && saved.status=="sent" && after_success.Ack(event.id,"sent",now,error),"delivery_success_crash_before_ack_restart");
         int requests=fake.requests; AZAssert(!telegram.DeliverAt(event,now,delivery,error) && fake.requests==requests,"delivery_duplicate_callback_no_send");
      }
      if(i==2) AZAssert(delivery.next_retry_server==now+120 && saved.next_retry_server==now+120,"telegram_known_failure_retry_after");
      if(i==4) AZAssert(delivery.next_retry_server==now+1,"telegram_500_backoff");
   }
   // Crash after remote acceptance but before any response checkpoint.
   event=AZServiceEvent(producer.binding,"crash-remote-accepted","entry_filled",now);
   AZAssert(producer.Publish(event,error) && AZServiceDue(box,now,next,error) && box.Begin(next,now,delivery,error),"delivery_crash_before_transport_checkpoint");
   uchar request[]; StringToCharArray("{}",request); AZHttpReply reply; fake.event_id=event.id; fake.scripted_status=200; fake.scripted_body="{\"ok\":true,\"result\":{\"message_id\":77}}";
   fake.Request("POST","https://fixture.invalid",request,3000,reply,error);
   CAZOutbox after_remote; AZAssert(after_remote.Configure(producer.root,producer.binding,now,error) && after_remote.Receipt(event.id,delivery) && delivery.status=="uncertain","delivery_crash_after_acceptance_persisted_uncertain");
   // Expired recovered attempts must not block a later urgent operational event.
   event=AZServiceEvent(producer.binding,"expired-pending","entry_filled",now-901); producer.Publish(event,error);
   AZEvent urgent=AZServiceEvent(producer.binding,"urgent","blocked",now); urgent.proof_basis="operational"; urgent.ticket=""; urgent.ticket_basis=""; urgent.position_id=""; urgent.order_id=""; urgent.deal_id="";
   producer.Publish(urgent,error); AZAssert(AZServiceDue(box,now,next,error) && next.id==urgent.id && box.Receipt(event.id,delivery) && delivery.status=="expired","delivery_expiry_no_starvation");
   // Timeout-after-acceptance: a false transport cannot be treated as known failure.
   fake.event_id=urgent.id; fake.scripted_status=500; fake.scripted_error="timeout after remote acceptance SECRET";
   AZAssert(!telegram.DeliverAt(next,now,delivery,error) && delivery.status=="uncertain" && StringFind(error.message,"SECRET")<0,"delivery_timeout_after_acceptance_uncertain");
   timeout_status=delivery.status;
   fake.scripted_error="";
   // Rejected/request records never become entry fill notifications.
   event=AZServiceEvent(producer.binding,"rejected-intent","entry_filled",now); event.proof_basis="request"; event.ticket=""; event.ticket_basis=""; event.position_id=""; event.order_id=""; event.deal_id="";
   producer.Publish(event,error); int sends=fake.requests;
   AZAssert(AZServiceDue(box,now,next,error) && !telegram.DeliverAt(next,now,delivery,error) && delivery.status=="rejected" && sends==fake.requests,"rejected_order_no_entry_notifications");
   string names[]={"BE_confirmed","SLTP_changed","position_exit","position_exit","position_exit"}; string reasons[]={"exact_native_sltp_observed","exact_native_sltp_observed","DEAL_REASON_SL","DEAL_REASON_TP","DEAL_REASON_CLIENT"};
   for(int i=0;i<5;i++)
   {
      event=AZServiceEvent(producer.binding,"confirmed-"+IntegerToString(i),names[i],now); event.reason=reasons[i];
      if(i<2) { event.proof_basis="native_sltp_observed"; event.deal_id=""; }
      producer.Publish(event,error); fake.event_id=event.id; fake.scripted_status=200; fake.scripted_body="{\"ok\":true,\"result\":{\"message_id\":99}}";
      AZAssert(AZServiceDue(box,now,next,error) && telegram.DeliverAt(next,now,delivery,error) && delivery.status=="sent","confirmed_notification_"+IntegerToString(i));
   }
   // Credential token/chat rotation never resets delivery state or replays sent events.
   AZAssert(AZServiceCredentials(producer.home,producer.binding,credentials,error,"456:ROTATED","84") && box.Receipt(event.id,delivery) && delivery.status=="sent","delivery_rotation_preserves_cursor");
   event=AZServiceEvent(producer.binding,"rotated-new","entry_filled",now); producer.Publish(event,error); fake.event_id=event.id;
   AZAssert(AZServiceDue(box,now,next,error) && telegram.DeliverAt(next,now,delivery,error) && StringFind(fake.last_endpoint,"456:ROTATED")>0 && StringFind(CharArrayToString(fake.last_body,0,ArraySize(fake.last_body),CP_UTF8),"\"chat_id\":\"84\"")>=0,"delivery_rotation_new_transport_binding");
   // Strict parser cases include precision, duplicate nested keys and surrogates.
   CAZServiceJson parser; string decoded;
   AZAssert(parser.Parse("{\"x\":\"\\uD83D\\uDE00\"}") && parser.String(0,"x",decoded) && StringLen(decoded)==2,"json_surrogate_pair");
   string malformed[]={"{\"x\":\"\\uD800\"}","{\"x\":\"\\uDC00\"}","{\"x\":1,\"x\":2}","{\"x\":{\"ok\":1,\"ok\":2}}","{\"x\":01}","[1,]"};
   for(int i=0;i<ArraySize(malformed);i++) AZAssert(!parser.Parse(malformed[i]),"json_strict_reject_"+IntegerToString(i));
   AZAssert(AZOutboxBackoffSeconds(1,0)==1 && AZOutboxBackoffSeconds(9,0)==60 && AZOutboxBackoffSeconds(2,120)==120,"delivery_backoff_cap_and_rate_minimum");
   string summary=box.StatusSummary(); AZAssert(box.Count("sent")>=7 && StringFind(summary,"uncertain=")>=0 && StringFind(summary,"SECRET")<0,"delivery_secret_free_durable_status");
   // New RED: an independent consumer lock must prevent a second writer
   // from racing pending -> uncertain (including a newly discovered receipt).
   event=AZServiceEvent(producer.binding,"lock-race","entry_filled",now); producer.Publish(event,error);
   int held=FileOpen(producer.home+"delivery/write.lock",FILE_COMMON|FILE_READ|FILE_WRITE|FILE_BIN|FILE_SHARE_READ);
   AZAssert(held!=INVALID_HANDLE && !AZServiceDue(box,now,next,error) && error.code=="service_delivery_contended","delivery_serialized_cross_instance_claim");
   if(held!=INVALID_HANDLE) FileClose(held);
   AZAssert(AZServiceDue(box,now,next,error) && next.id==event.id,"delivery_claim_resumes_after_lock_release");
   AZBinding wrong=producer.binding; wrong.login="2"; CAZTelegram wrong_telegram;
   AZAssert(!wrong_telegram.Configure(GetPointer(fake),GetPointer(credentials),GetPointer(box),wrong,error),"delivery_wrong_binding_configuration_refused");
   // Both committed wrapper hashes are checked independently; source evidence stays.
   event=AZServiceEvent(producer.binding,"poison-truncated","entry_filled",now); producer.Publish(event,error);
   string truncated_name=producer.LastName(); AZServiceWrite(producer.home+"outbox/"+truncated_name,"{truncated");
   event=AZServiceEvent(producer.binding,"poison-inner-hash","entry_filled",now); producer.Publish(event,error);
   string hash_name=producer.LastName(),raw,marker,digest; AZServiceRead(producer.home+"outbox/"+hash_name,raw); CAZServiceJson wire; wire.Parse(raw); string inner; wire.String(0,"sha256",inner);
   StringReplace(raw,inner,"0000000000000000000000000000000000000000000000000000000000000000"); AZServiceHash(raw,digest);
   AZServiceWrite(producer.home+"outbox/"+hash_name,raw); wire.Parse(raw); long sequence=0; wire.Integer(0,"sequence",sequence);
   marker="{\"schema\":1,\"sequence\":"+IntegerToString(sequence)+",\"sha256\":"+AZJsonString(digest)+"}"; AZServiceWrite(producer.home+"outbox/"+hash_name+".commit",marker);
   event=AZServiceEvent(producer.binding,"poison-binding","entry_filled",now); producer.Publish(event,error);
   string binding_name=producer.LastName(); AZServiceRead(producer.home+"outbox/"+binding_name,raw); wire.Parse(raw); string encoded; wire.String(0,"event_json",encoded); wire.String(0,"sha256",inner);
   AZEvent foreign=event; foreign.binding.login="2"; string foreign_json; AZEncodeEvent(foreign,foreign_json,error); string foreign_digest; AZServiceHash(foreign_json,foreign_digest);
   StringReplace(raw,AZJsonString(encoded),AZJsonString(foreign_json)); StringReplace(raw,inner,foreign_digest); AZServiceHash(raw,digest); wire.Parse(raw); wire.Integer(0,"sequence",sequence);
   AZServiceWrite(producer.home+"outbox/"+binding_name,raw); marker="{\"schema\":1,\"sequence\":"+IntegerToString(sequence)+",\"sha256\":"+AZJsonString(digest)+"}"; AZServiceWrite(producer.home+"outbox/"+binding_name+".commit",marker);
   event=AZServiceEvent(producer.binding,"incomplete-then-commit","entry_filled",now); producer.Publish(event,error);
   string incomplete_name=producer.LastName(),incomplete_marker; AZServiceRead(producer.home+"outbox/"+incomplete_name+".commit",incomplete_marker); FileDelete(producer.home+"outbox/"+incomplete_name+".commit",FILE_COMMON);
   urgent.id="urgent-after-poison"; producer.Publish(urgent,error);
   AZAssert(AZServiceDue(box,now,next,error) && next.id==urgent.id,"delivery_poison_then_urgent_progress");
   int audits=0; string audit_name; long find=FileFindFirst(producer.home+"delivery/q/*.audit",audit_name,FILE_COMMON); if(find!=INVALID_HANDLE) { do { audits++; } while(FileFindNext(find,audit_name)); FileFindClose(find); }
   AZAssert(audits>=4 && FileIsExist(producer.home+"outbox/"+truncated_name,FILE_COMMON) && FileIsExist(producer.home+"outbox/"+hash_name,FILE_COMMON) && FileIsExist(producer.home+"outbox/"+binding_name,FILE_COMMON),"delivery_quarantine_evidence_retained");
   AZServiceWrite(producer.home+"outbox/"+incomplete_name+".commit",incomplete_marker);
   // Drain prior claimed pending event before the repaired publication on wrap.
   fake.scripted_status=200; fake.scripted_body="{\"ok\":true,\"result\":{\"message_id\":88}}";
   AZEvent repaired; bool found_repaired=false;
   for(int i=0;i<8;i++) if(box.Next(now,repaired,error)) { if(repaired.id=="incomplete-then-commit") { found_repaired=true; break; } fake.event_id=repaired.id; telegram.DeliverAt(repaired,now,delivery,error); }
   AZAssert(found_repaired,"delivery_commit_after_partial_not_permanently_discarded");
   fake.event_id=repaired.id; telegram.DeliverAt(repaired,now,delivery,error);
   // Broker-less request timestamps cannot borrow a guessed UTC/server offset.
   // S2 finding (a), truly-undated branch: rejection must be auditable and
   // retained, never a silent drop and never a later invented delivery.
   int undated_sends_before=fake.requests; int undated_rejected_before=box.Count("rejected"); int undated_audits_before=0;
   { string audit_name; long audit_find=FileFindFirst(producer.home+"delivery/a/*.audit",audit_name,FILE_COMMON); if(audit_find!=INVALID_HANDLE) { do { if(StringFind(audit_name,"rejected.audit")>=0) undated_audits_before++; } while(FileFindNext(audit_find,audit_name)); FileFindClose(audit_find); } }
   event=AZServiceEvent(producer.binding,"request-without-broker-time","entry_result",now); event.server_msc=0; event.proof_basis="request"; event.ticket=""; event.ticket_basis=""; event.position_id=""; event.order_id=""; event.deal_id="";
   producer.Publish(event,error); string undated_name=producer.LastName(); for(int i=0;i<8;i++) { box.Next(now,next,error); if(box.Receipt(event.id,delivery)) break; }
   AZAssert(box.Receipt(event.id,delivery) && delivery.status=="rejected" && delivery.attempts==0,"delivery_no_invented_request_clock");
   int undated_audits_after=0;
   { string audit_name; long audit_find=FileFindFirst(producer.home+"delivery/a/*.audit",audit_name,FILE_COMMON); if(audit_find!=INVALID_HANDLE) { do { if(StringFind(audit_name,"rejected.audit")>=0) undated_audits_after++; } while(FileFindNext(audit_find,audit_name)); FileFindClose(audit_find); } }
   string undated_summary=box.StatusSummary();
   AZAssert(fake.requests==undated_sends_before && box.Count("rejected")>undated_rejected_before && undated_audits_after>undated_audits_before && FileIsExist(producer.home+"outbox/"+undated_name,FILE_COMMON) && StringFind(undated_summary,"failed=")>=0 && StringFind(undated_summary,"expired=")>=0,"delivery_undated_rejection_audited_retained_not_sent");
   CAZOutbox undated_restart; AZDelivery undated_saved;
   AZAssert(undated_restart.Configure(producer.root,producer.binding,now,error) && undated_restart.Receipt(event.id,undated_saved) && undated_saved.status=="rejected" && undated_saved.attempts==0,"delivery_undated_rejection_survives_restart");
   // Actual known 500 retry increments attempts and applies 2 second backoff.
   bool found_retry=false; for(int i=0;i<8;i++) if(box.Next(now+1,next,error) && next.id=="matrix-4") { found_retry=true; break; }
   fake.event_id="matrix-4"; fake.scripted_status=500; fake.scripted_body="{\"ok\":false,\"error_code\":500}";
   AZAssert(found_retry && !telegram.DeliverAt(next,now+1,delivery,error) && delivery.status=="attempted" && delivery.attempts==2 && delivery.next_retry_server==now+3,"delivery_retry_exponential_disk_attempts");
   // Corrupt receipt is fail-closed, without starving the next fresh event.
   string receipt_hash; AZServiceHash("matrix-0",receipt_hash); AZServiceWrite(producer.home+"delivery/"+receipt_hash+".receipt","{truncated");
   urgent.id="urgent-after-receipt-corruption"; producer.Publish(urgent,error);
   bool found_urgent=false; for(int i=0;i<8;i++) if(box.Next(now,next,error) && next.id==urgent.id) { found_urgent=true; break; }
   AZAssert(found_urgent,"delivery_corrupt_receipt_no_replay_or_starvation");
   // Telegram cap does not truncate the immutable event or split a surrogate.
   event=AZServiceEvent(producer.binding,"large-event","entry_filled",now); event.detail_json=""; for(int i=0;i<5000;i++) event.detail_json+="a";
   producer.Publish(event,error); fake.event_id=event.id; fake.scripted_status=200; fake.scripted_body="{\"ok\":true,\"result\":{\"message_id\":100}}";
   AZAssert(AZServiceDue(box,now,next,error) && next.id==event.id && StringLen(next.detail_json)==5000 && telegram.DeliverAt(next,now,delivery,error),"delivery_full_local_large_event");
   CAZServiceJson payload; string rendered; payload.Parse(CharArrayToString(fake.last_body,0,ArraySize(fake.last_body),CP_UTF8)); payload.String(0,"text",rendered);
   AZAssert(StringLen(rendered)<=4096 && StringFind(rendered,event.position_id)>=0,"delivery_telegram_length_cap");
   // Expire already uncertain recovered attempts, then find a current operational state.
   urgent.id="urgent-after-downtime"; urgent.server_msc=(now+901)*1000; producer.Publish(urgent,error);
   bool after_downtime=false; for(int i=0;i<8;i++) if(box.Next(now+901,next,error) && next.id==urgent.id) { after_downtime=true; break; }
   box.Next(now+901,next,error); box.Next(now+901,next,error);
   AZAssert(after_downtime && box.Receipt("evt-structured",delivery) && delivery.status=="expired" && box.Receipt("crash-remote-accepted",delivery) && delivery.status=="expired","delivery_recovered_uncertain_expiry15minutes");
   // A malformed durable baseline must refuse configuration, never reset to zero.
   AZServiceWrite(producer.home+"delivery/baseline","{truncated"); CAZOutbox corrupt;
   AZAssert(!corrupt.Configure(producer.root,producer.binding,now,error) && error.code=="service_cursor_corrupt","delivery_changed_cursor_refused");
   // Undated rejection is terminal but retained: even after the 15-minute
   // window it is never returned, never delivered and never re-dated.
   bool undated_returned=false; for(int i=0;i<8;i++) if(box.Next(now+901,next,error) && next.id=="request-without-broker-time") undated_returned=true;
   AZAssert(!undated_returned && box.Receipt("request-without-broker-time",delivery) && delivery.status=="rejected" && delivery.attempts==0,"delivery_undated_never_returned_after_expiry_window");
   AZServiceExecutorRequestCases();
   AZServiceManualRequestCase();
   return "\"durable_delivery\":{\"native_producer\":true,\"unicode\":true,\"remote_http\":false},\"rejected_order\":{\"entry_notifications\":[]},\"timeout_after_acceptance\":{\"delivery_status\":"+AZJsonString(timeout_status)+"},\"delivery_receipt\":{\"status\":"+AZJsonString(proven_status)+",\"attempts\":"+IntegerToString(proven_attempts)+",\"telegram_message_id\":"+AZJsonString(proven_message_id)+",\"next_retry_server\":0}";
}
#endif

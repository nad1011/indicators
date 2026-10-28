#ifndef AZ03_TESTS_SERVICE_DELIVERY_CASES_MQH
#define AZ03_TESTS_SERVICE_DELIVERY_CASES_MQH
#include "Telemetry.mqh"
#include "Services/Telegram.mqh"
#include "FakeTransport.mqh"
// Real producer journal -> Record()/Committed() -> independent native consumer.
// No executor or broker is invoked by these fixtures.
class CAZServiceProducer
{
private:
   CAZOwnership m_owner; CAZJournal m_journal; CAZMutableState m_state; CAZTelemetry m_telemetry;
public:
   AZBinding binding; string root,home;
   bool Configure(const string magic,AZError &error)
   {
      root="AZ03-Test/"+AZ03_RUN_NONCE+"/"; binding.server="delivery-fixture"; binding.login="1"; binding.symbol="NAS100"; binding.magic=magic;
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
   event.reason="DEAL_REASON_EXPERT"; event.setup_id="thi?t l?p \"A\""; event.source_id="O02"; event.attempt_id="attempt-1"; event.proof_basis="native_deal";
   event.detail_json="{\"ghi_ch?\":\"Vi?t Nam\\nBE\"}"; return event;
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
         AZAssert(json.Parse(request) && json.String(0,"text",text) && StringFind(text,"?? x?c nh?n m? v? th?")>=0 && StringFind(text,event.setup_id)>=0 && StringFind(text,event.position_id)>=0 && StringFind(request,"SECRET")<0,"delivery_unicode_quotes_linkage");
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
   event=AZServiceEvent(producer.binding,"request-without-broker-time","entry_result",now); event.server_msc=0; event.proof_basis="request"; event.ticket=""; event.ticket_basis=""; event.position_id=""; event.order_id=""; event.deal_id="";
   producer.Publish(event,error); for(int i=0;i<8;i++) { box.Next(now,next,error); if(box.Receipt(event.id,delivery)) break; }
   AZAssert(box.Receipt(event.id,delivery) && delivery.status=="rejected" && delivery.attempts==0,"delivery_no_invented_request_clock");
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
   return "\"durable_delivery\":{\"native_producer\":true,\"unicode\":true,\"remote_http\":false},\"rejected_order\":{\"entry_notifications\":[]},\"timeout_after_acceptance\":{\"delivery_status\":"+AZJsonString(timeout_status)+"},\"delivery_receipt\":{\"status\":"+AZJsonString(proven_status)+",\"attempts\":"+IntegerToString(proven_attempts)+",\"telegram_message_id\":"+AZJsonString(proven_message_id)+",\"next_retry_server\":0}";
}
#endif

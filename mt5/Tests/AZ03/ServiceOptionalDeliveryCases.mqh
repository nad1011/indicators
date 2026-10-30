#ifndef AZ03_TESTS_SERVICE_OPTIONAL_DELIVERY_CASES_MQH
#define AZ03_TESTS_SERVICE_OPTIONAL_DELIVERY_CASES_MQH
#include "Services/DeliveryMode.mqh"
// Counters wrap real delivery classes; only external HTTP is replaced.
class CAZDeliveryHttpCounter : public CAZWebRequest
{
public:
   int configurations,requests; string host;
   CAZDeliveryHttpCounter() { configurations=0; requests=0; host=""; }
   bool Configure(const bool allow,const string name,AZError &error) override
   { configurations++; host=name; return allow && name=="api.telegram.org"; }
   bool Request(const string method,const string endpoint,const uchar &body[],const int timeout,AZHttpReply &reply,AZError &error) override
   { requests++; return AZFail(error,"unexpected_delivery_http","delivery HTTP forbidden in these cases"); }
};
class CAZDeliveryCredentialCounter : public CAZCredentials
{
public:
   int configurations,loads,reloads;
   CAZDeliveryCredentialCounter() { configurations=0; loads=0; reloads=0; }
   bool Configure(const AZBinding &binding,AZError &error) override
   { configurations++; return CAZCredentials::Configure(binding,error); }
   bool Load(const string home,AZError &error) override
   { loads++; return CAZCredentials::Load(home,error); }
   bool Reload(AZError &error) override
   { reloads++; return CAZCredentials::Reload(error); }
};
class CAZDeliveryOutboxCounter : public CAZOutbox
{
public:
   int configurations,claims,begins,acks;
   CAZDeliveryOutboxCounter() { configurations=0; claims=0; begins=0; acks=0; }
   bool Configure(const string root,const AZBinding &binding,const datetime now,AZError &error) override
   { configurations++; return CAZOutbox::Configure(root,binding,now,error); }
   bool Next(const datetime now,AZEvent &event,AZError &error) override
   { claims++; return CAZOutbox::Next(now,event,error); }
   bool Begin(const AZEvent &event,const datetime now,AZDelivery &delivery,AZError &error) override
   { begins++; return CAZOutbox::Begin(event,now,delivery,error); }
   bool Ack(const string id,const string status,const datetime now,AZError &error) override
   { acks++; return CAZOutbox::Ack(id,status,now,error); }
};
class CAZDeliveryTelegramCounter : public CAZTelegram
{
public:
   int configurations,deliveries;
   CAZDeliveryTelegramCounter() { configurations=0; deliveries=0; }
   bool Configure(IAZHttp *http,CAZCredentials *credentials,CAZOutbox *outbox,const AZBinding &binding,AZError &error) override
   { configurations++; return CAZTelegram::Configure(http,credentials,outbox,binding,error); }
   bool DeliverAt(const AZEvent &event,const datetime now,AZDelivery &delivery,AZError &error) override
   { deliveries++; return CAZTelegram::DeliverAt(event,now,delivery,error); }
};
string AZOptionalDeliveryCases()
{
   const long t0=1767672000;
   AZError error; CAZServiceProducer producer;
   bool producer_configured=producer.Configure("9863",error);
   AZAssert(producer_configured,"optional_producer");
   if(!producer_configured) return "\"optional_delivery\":{\"setup\":false}";
   AZAssert(AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9863\nconfig_id=cfg-v1\nconfig_version=1\n"),"optional_config");
   AZAssert(AZRuntimeWriteClockMap(producer.home,producer.binding,t0),"optional_map");
   CAZDeliveryHttpCounter http; CAZDeliveryCredentialCounter credentials;
   CAZDeliveryOutboxCounter box; CAZDeliveryTelegramCounter telegram;
   AZAssert(AZConfigureServiceDelivery(AZ_DELIVERY_DISABLED,GetPointer(http),GetPointer(credentials),GetPointer(box),GetPointer(telegram),producer.root,producer.home,producer.binding,(datetime)t0,error),"optional_disabled_startup");
   AZAssert(http.configurations==0 && credentials.configurations==0 && credentials.loads==0 && box.configurations==0 && telegram.configurations==0,"optional_zero_configure_and_credentials");
   AZAssert(AZConfigureServiceDelivery(AZ_DELIVERY_DISABLED,NULL,NULL,NULL,NULL,producer.root,producer.home,producer.binding,(datetime)t0,error),"optional_disabled_null_dependencies");
   AZEvent event=AZServiceEvent(producer.binding,"optional-pending","blocked",t0);
   event.proof_basis="operational"; event.ticket=""; event.ticket_basis=""; event.position_id=""; event.order_id=""; event.deal_id="";
   AZAssert(producer.Publish(event,error),"optional_pending_event_created");
   string before,marker,after,after_marker;
   AZAssert(AZServiceRead(producer.home+"outbox/"+producer.LastName(),before) && AZServiceRead(producer.home+"outbox/"+producer.LastName()+".commit",marker),"optional_outbox_bytes_saved");
   CAZRuntimeTransport clock_http; CAZServiceLoop loop; AZServiceSnapshot snapshot;
   bool loop_configured=loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(clock_http),GetPointer(clock_http),GetPointer(clock_http),GetPointer(credentials),GetPointer(box),GetPointer(telegram),producer.home,producer.binding,error);
   AZAssert(loop_configured,"optional_loop_unconfigured_delivery_pointers");
   if(!loop_configured) return "\"optional_delivery\":{\"setup\":false}";
   clock_http.scripted_headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n";
   AZAssert(loop.Step((datetime)t0,snapshot,error) && clock_http.requests==1 && loop.LastAction()=="clock","optional_first_clock_one_request");
   AZAssert(loop.Step((datetime)(t0+1),snapshot,error) && clock_http.requests==2 && snapshot.clock_status=="ready","optional_second_clock_one_request");
   clock_http.scripted_body=AZRuntimeCalendarJson(); clock_http.scripted_headers="";
   AZAssert(loop.Step((datetime)(t0+2),snapshot,error) && clock_http.requests==3 && snapshot.calendar_status=="ready","optional_calendar_without_token");
   AZAssert(snapshot.clock_status=="ready" && snapshot.config_id=="cfg-v1" && snapshot.sequence==3,"optional_ready_sequence");
   AZAssert(loop.Step((datetime)(t0+3),snapshot,error) && clock_http.requests==3 && loop.LastAction()=="idle","optional_pending_event_no_request");
   AZAssert(credentials.reloads==0 && credentials.loads==0 && !credentials.Loaded(),"optional_zero_credential_io");
   AZAssert(box.claims==0 && box.begins==0 && box.acks==0 && telegram.deliveries==0 && http.requests==0,"optional_zero_claim_ack_telegram_http");
   AZAssert(!FileIsExist(producer.home+"delivery/baseline",FILE_COMMON),"optional_no_delivery_baseline");
   AZAssert(AZServiceRead(producer.home+"outbox/"+producer.LastName(),after) && AZServiceRead(producer.home+"outbox/"+producer.LastName()+".commit",after_marker) && before==after && marker==after_marker,"optional_outbox_bytes_unchanged");
   string status; CAZServiceJson status_json; string mode,outbox;
   AZAssert(AZServiceRead(producer.home+"service.status.json",status) && status_json.Parse(status) && status_json.String(0,"delivery_mode",mode) && mode=="disabled" && status_json.String(0,"outbox",outbox) && outbox=="disabled","optional_status_disabled");
   AZAssert(AZServiceWrite(producer.home+"az03-services.credentials","malformed-token-and-binding\n"),"optional_invalid_credentials_on_disk");
   AZAssert(AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9863\nconfig_id=cfg-v2\nconfig_version=2\n"),"optional_reload_config");
   clock_http.scripted_body="{}"; clock_http.scripted_headers="Date: Tue, 06 Jan 2026 01:05:01 GMT\r\n";
   AZAssert(loop.Step((datetime)(t0+301),snapshot,error) && loop.ConfigId()=="cfg-v2" && clock_http.requests==4,"optional_bad_token_reload_clock_continues");
   clock_http.scripted_headers="Date: Tue, 06 Jan 2026 01:05:02 GMT\r\n";
   AZAssert(loop.Step((datetime)(t0+302),snapshot,error) && snapshot.clock_status=="ready" && snapshot.calendar_status=="ready" && clock_http.requests==5,"optional_bad_token_both_inputs_ready");
   AZAssert(credentials.reloads==0 && credentials.loads==0 && box.claims==0 && box.acks==0 && http.requests==0,"optional_reload_zero_delivery_calls");
   string valid="server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9863\nbot_username=fixture\nchat_ref=42\ntoken=123:SECRET\n";
   AZAssert(AZServiceWrite(producer.home+"az03-services.credentials",valid),"optional_valid_credentials_file_only");
   AZAssert(loop.Step((datetime)(t0+601),snapshot,error) && credentials.loads==0 && credentials.reloads==0 && http.requests==0 && box.claims==0,"optional_file_cannot_enable_delivery");
   string saved_digest,restarted_digest,checkpoint_before,checkpoint_after;
   AZAssert(AZServiceDigest(snapshot,saved_digest),"optional_saved_wire_digest");
   AZAssert(AZServiceRead(producer.home+"service-state.json",checkpoint_before),"optional_saved_checkpoint_bytes");
   long sequence=loop.Sequence();
   CAZServiceLoop restarted;
   bool restarted_configured=restarted.Configure(AZ_DELIVERY_DISABLED,GetPointer(clock_http),GetPointer(clock_http),GetPointer(clock_http),NULL,NULL,NULL,producer.home,producer.binding,error) && restarted.Sequence()==sequence;
   AZAssert(restarted_configured,"optional_restart_null_delivery_sequence");
   if(!restarted_configured) return "\"optional_delivery\":{\"setup\":false}";
   AZServiceSnapshot restored; restarted.Snapshot(restored);
   AZAssert(AZServiceDigest(restored,restarted_digest) && restarted_digest==saved_digest,"optional_restart_exact_wire_bytes");
   AZAssert(AZServiceWrite(producer.home+"service.bin","corrupt"),"optional_corrupt_publication");
   CAZServiceLoop repaired;
   bool repaired_configured=repaired.Configure(AZ_DELIVERY_DISABLED,GetPointer(clock_http),GetPointer(clock_http),GetPointer(clock_http),NULL,NULL,NULL,producer.home,producer.binding,error) && repaired.Sequence()==sequence;
   AZAssert(repaired_configured,"optional_repair_disabled");
   if(!repaired_configured) return "\"optional_delivery\":{\"setup\":false}";
   CAZServiceInputs inputs; AZServiceSnapshot recovered;
   AZAssert(inputs.Configure(producer.home,producer.binding,error) && inputs.Load(recovered,error) && AZServiceDigest(recovered,restarted_digest) && restarted_digest==saved_digest,"optional_repair_exact_wire_bytes");
   AZAssert(FileDelete(producer.home+"service.bin",FILE_COMMON),"optional_delete_publication");
   CAZServiceLoop rebuilt;
   bool rebuilt_configured=rebuilt.Configure(AZ_DELIVERY_DISABLED,GetPointer(clock_http),GetPointer(clock_http),GetPointer(clock_http),NULL,NULL,NULL,producer.home,producer.binding,error) && rebuilt.Sequence()==sequence;
   AZAssert(rebuilt_configured,"optional_rebuild_disabled");
   if(!rebuilt_configured) return "\"optional_delivery\":{\"setup\":false}";
   AZAssert(inputs.Load(recovered,error) && AZServiceDigest(recovered,restarted_digest) && restarted_digest==saved_digest,"optional_rebuild_exact_wire_bytes");
   AZAssert(AZServiceRead(producer.home+"service-state.json",checkpoint_after) && checkpoint_after==checkpoint_before,"optional_recovery_exact_checkpoint_bytes");
   int requests=clock_http.requests; rebuilt.RequestStop();
   AZAssert(rebuilt.Step((datetime)(t0+602),restored,error) && clock_http.requests==requests && rebuilt.Sequence()==sequence && rebuilt.LastAction()=="stopped","optional_stop_no_request");
   CAZServiceLoop wrong;
   AZAssert(!wrong.Configure(AZ_DELIVERY_DISABLED,GetPointer(clock_http),GetPointer(clock_http),GetPointer(clock_http),NULL,NULL,NULL,producer.home+"wrong/",producer.binding,error) && error.code=="service_loop_config","optional_disabled_home_binding_required");
   AZAssert(!wrong.Configure(AZ_DELIVERY_DISABLED,NULL,GetPointer(clock_http),GetPointer(clock_http),NULL,NULL,NULL,producer.home,producer.binding,error),"optional_disabled_clock_transport_required");
   AZAssert(!wrong.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(clock_http),GetPointer(clock_http),GetPointer(clock_http),NULL,NULL,NULL,producer.home,producer.binding,error),"optional_enabled_missing_dependencies_refused");
   AZAssert(!wrong.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(clock_http),GetPointer(clock_http),GetPointer(clock_http),GetPointer(credentials),GetPointer(box),GetPointer(telegram),producer.home,producer.binding,error),"optional_enabled_unconfigured_dependencies_refused");
   AZAssert(!AZConfigureServiceDelivery((AZDeliveryMode)2,NULL,NULL,NULL,NULL,producer.root,producer.home,producer.binding,(datetime)t0,error),"optional_unknown_mode_refused");
   AZAssert(AZServiceWrite(producer.home+"az03-services.credentials","server=wrong\nlogin=1\nsymbol=NAS100\nmagic=9863\nbot_username=fixture\nchat_ref=42\ntoken=123:SECRET\n"),"optional_wrong_binding_file");
   AZAssert(!AZConfigureServiceDelivery(AZ_DELIVERY_TELEGRAM,GetPointer(http),GetPointer(credentials),GetPointer(box),GetPointer(telegram),producer.root,producer.home,producer.binding,(datetime)(t0+602),error) && error.code=="service_credentials_binding" && box.configurations==0 && telegram.configurations==0 && http.requests==0,"optional_enabled_wrong_credentials_refused");
   AZAssert(AZServiceWrite(producer.home+"az03-services.credentials",valid),"optional_enabled_valid_file");
   AZAssert(AZConfigureServiceDelivery(AZ_DELIVERY_TELEGRAM,GetPointer(http),GetPointer(credentials),GetPointer(box),GetPointer(telegram),producer.root,producer.home,producer.binding,(datetime)(t0+602),error) && http.host=="api.telegram.org" && credentials.Loaded() && box.configurations==1 && telegram.configurations==1 && http.requests==0,"optional_enabled_explicit_configuration");
   CAZTelegram unconfigured;
   AZAssert(!wrong.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(clock_http),GetPointer(clock_http),GetPointer(clock_http),GetPointer(credentials),GetPointer(box),GetPointer(unconfigured),producer.home,producer.binding,error),"optional_enabled_session_binding_required");
   bool wrong_configured=wrong.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(clock_http),GetPointer(clock_http),GetPointer(clock_http),GetPointer(credentials),GetPointer(box),GetPointer(telegram),producer.home,producer.binding,error) && wrong.Sequence()==sequence;
   AZAssert(wrong_configured,"optional_enabled_retains_disabled_checkpoint");
   if(!wrong_configured) return "\"optional_delivery\":{\"setup\":false}";
   wrong.Snapshot(restored);
   AZAssert(AZServiceDigest(restored,restarted_digest) && restarted_digest==saved_digest,"optional_mode_switch_keeps_wire_bytes");
   requests=clock_http.requests;
   clock_http.scripted_headers="Date: Tue, 06 Jan 2026 01:10:02 GMT\r\n";
   AZAssert(restarted.Step((datetime)(t0+602),restored,error) && clock_http.requests<=requests+1 && restarted.LastAction()!="delivery" && http.requests==0 && box.claims==0 && box.acks==0,"optional_restart_step_never_sends");
   AZAssert(AZServiceRead(producer.home+"service.status.json",status) && status_json.Parse(status) && status_json.String(0,"delivery_mode",mode) && mode=="disabled","optional_restart_explicit_mode_status");
   return "\"optional_delivery\":{\"disabled\":true,\"restart\":true,\"binding\":true}";
}
#endif

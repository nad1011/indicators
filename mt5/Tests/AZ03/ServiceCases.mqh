#ifndef AZ03_TESTS_SERVICE_CASES_MQH
#define AZ03_TESTS_SERVICE_CASES_MQH
#include "Assert.mqh"
#include "FakeTransport.mqh"
#include "Services/Credentials.mqh"
#include "Services/Telegram.mqh"
#include "Services/Loop.mqh"
#include "ServiceDeliveryCases.mqh"
#include "ServiceRuntimeCases.mqh"
#include "ServiceOptionalDeliveryCases.mqh"
void AZOperatingServiceCases()
{
   AZError error; AZBinding b; b.server="fixture"; b.login="1"; b.symbol="NAS100"; b.magic="9713";
   AZServiceSnapshot base; base.binding=b; base.id="svc-base"; base.clock_status="ready"; base.clock_source_id="cloudflare_trace+google_generate_204"; base.clock_source_version="az03-clock-v1"; base.sequence=7; base.config_id="cfg-1"; base.config_version="v1";
   AZServiceSnapshot snap=base;
   snap.service_instance="svc-1"; snap.consumer_instance="ea-1"; snap.challenge_nonce="n-1"; snap.produced_uptime_msc=500000; snap.pair_uptime_msc=500000;
   snap.lease.binding=b; snap.lease.id="lease-1";
   snap.coverage.binding=b; snap.coverage.sequence=1;
   snap.proof_head.binding=b; snap.proof_head.last_sequence=4;
   CAZBinaryIO wio; uchar bytes[];
   bool encoded=AZServiceCodeV2(wio,snap) && wio.Bytes(bytes);
   CAZBinaryIO rio; rio.Decode(bytes); AZServiceSnapshot decoded;
   bool roundtrip=encoded && AZServiceCodeV2(rio,decoded) && rio.End();
   AZAssert(roundtrip && decoded.service_instance=="svc-1" && decoded.consumer_instance=="ea-1" && decoded.challenge_nonce=="n-1" && decoded.produced_uptime_msc==500000 && decoded.pair_uptime_msc==500000 && decoded.lease.id=="lease-1" && decoded.coverage.sequence==1 && decoded.proof_head.last_sequence==4,"operating_service_v2_roundtrip");
   string digest_any="",digest_v2="",digest_v1="";
   AZAssert(AZServiceDigestAny(snap,digest_any) && AZServiceDigestV2(snap,digest_v2) && digest_any==digest_v2,"operating_service_digest_dispatch_v2");
   AZAssert(AZServiceDigest(base,digest_v1) && digest_any!=digest_v1,"operating_service_digest_differs_from_v1");
   AZAssert(!AZServiceHasOperating(base) && AZServiceHasOperating(snap),"operating_service_has_operating_flag");
}
string AZServiceCases()
{
   CAZFakeTransport fake; AZHttpReply reply; AZError error;
   uchar body[]; StringToCharArray("Việt Nam: BE đã kích hoạt",body,0,WHOLE_ARRAY,CP_UTF8);
   ArrayResize(body,ArraySize(body)-1);
   AZAssert(fake.Request("POST","https://api.telegram.org/bot[REDACTED]/sendMessage",body,3000,reply,error),"utf8_request");
   string hex=fake.LastBodyHex();
   AZAssert(hex=="5669E1BB8774204E616D3A20424520C491C3A3206BC3AD636820686FE1BAA174","utf8_exact_bytes");
   CAZWebRequest network;
   AZAssert(!network.Request("GET","https://api.telegram.org",body,3000,reply,error),"default_network_refused");
   AZAssert(!network.Configure(true,"api.telegram.org",error),"harness_cannot_enable_production_transport");
   AZAssert(!network.Request("GET","https://api.telegram.org/bot123:SECRET/sendMessage",body,3000,reply,error) && error.code=="service_harness_production_blocked","explicit_optin_still_blocked_in_tester");
   AZAssert(StringFind(error.message,"SECRET")<0,"http_failure_redacted");
   AZAssert(StringFind(AZServiceRedactEndpoint("https://api.telegram.org/bot123:SECRET/sendMessage"),"SECRET")<0,"redact_endpoint");
   AZBinding binding; binding.server="fixture"; binding.login="1"; binding.symbol="NAS100"; binding.magic="9713";
   string home; AZStorageDirectory("AZ03-Test/"+AZ03_RUN_NONCE+"/",binding,home,error);
   FolderCreate(home,FILE_COMMON);
   int h=FileOpen(home+"az03-services.credentials",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
   FileWriteString(h,"server=fixture\nlogin=1\nsymbol=NAS100\nmagic=9713\nbot_username=fixture\nchat_ref=42\ntoken=123:SECRET\n"); FileClose(h);
   CAZCredentials credentials;
   AZAssert(!credentials.Load(home,error),"credentials_require_expected_binding");
   AZAssert(credentials.Configure(binding,error),"credentials_configure_binding");
   AZAssert(credentials.Load(home,error),"credential_newlines_preserved");
   AZAssert(credentials.BotUsername()=="fixture" && credentials.ChatRef()=="42","credential_public_metadata");
   h=FileOpen(home+"az03-services.credentials",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
   FileWriteString(h,"badline\n"); FileClose(h);
   AZAssert(!credentials.Reload(error),"malformed_credentials_refused");
   AZAssert(credentials.Loaded() && credentials.BotUsername()=="fixture","malformed_reload_keeps_last_good");
   AZBinding other=binding; other.server="other";
   AZAssert(!credentials.Configure(other,error) && credentials.BindingMatches(binding),"configured_binding_immutable");
   h=FileOpen(home+"az03-services.credentials",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
   FileWriteString(h,"server=other\nlogin=1\nsymbol=NAS100\nmagic=9713\nbot_username=wrong\nchat_ref=42\ntoken=123:SECRET\n"); FileClose(h);
   bool wrong=credentials.Reload(error);
   AZAssert(!wrong && error.code=="service_credentials_binding" && credentials.BotUsername()=="fixture","wrong_binding_credentials_refused");
   string valid="server=fixture\nlogin=1\nsymbol=NAS100\nmagic=9713\nbot_username=fixture\nchat_ref=42\ntoken=123:SECRET\n";
   string malformed[]={"badline\n",valid+"token=123:NEW\n",StringSubstr(valid,0,StringFind(valid,"token="))+"token=dpapi:cipher\n", "server=fixture\nlogin=1\nbot_username=fixture\nchat_ref=42\ntoken=dpapi:cipher\n"};
   // A durable cursor sentinel belongs to S2; credential reload must never touch it.
   h=FileOpen(home+"delivery.cursor",FILE_WRITE|FILE_TXT|FILE_COMMON); FileWriteString(h,"cursor=17"); FileClose(h);
   for(int i=0;i<ArraySize(malformed);i++)
   {
      h=FileOpen(home+"az03-services.credentials",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
      FileWriteString(h,malformed[i]); FileClose(h);
      AZAssert(!credentials.Reload(error) && credentials.Loaded() && credentials.BotUsername()=="fixture","malformed_reload_atomic_"+IntegerToString(i));
   }
   h=FileOpen(home+"az03-services.credentials",FILE_WRITE|FILE_BIN|FILE_COMMON);
   uchar invalid_utf8[]={255,254,0}; FileWriteArray(h,invalid_utf8); FileClose(h);
   AZAssert(!credentials.Reload(error) && credentials.Loaded(),"invalid_utf8_credentials_refused");
   h=FileOpen(home+"delivery.cursor",FILE_READ|FILE_TXT|FILE_COMMON);
   string cursor=FileReadString(h); FileClose(h);
   AZAssert(cursor=="cursor=17","malformed_credentials_preserve_delivery_cursor");
   fake.scripted_status=500; fake.scripted_error="failure https://api.telegram.org/bot123:SECRET/sendMessage?token=SECRET";
   AZAssert(!credentials.RequestTelegram(GetPointer(fake),body,reply,error) && StringFind(error.message,"SECRET")<0 && reply.body=="","private_delivery_error_redacted");
   string failure_error=error.message;
   fake.scripted_status=200; fake.scripted_body="123:SECRET";
   AZAssert(credentials.RequestTelegram(GetPointer(fake),body,reply,error) && StringFind(reply.body,"SECRET")<0 && fake.LastBodyHex()==hex,"private_delivery_utf8_and_redaction");
   string badhosts[]={"http://api.telegram.org/","https://api.telegram.org.evil/","https://evil/api.telegram.org/","https://api.telegram.org@evil/","https://api.telegram.org:443/","https://api.telegram.org\\@evil/","https://api.telegram.org/#token","https://api.telegram.org\r\nInjected: yes"};
   for(int i=0;i<ArraySize(badhosts);i++) AZAssert(!AZServiceHttpsHost(badhosts[i],"api.telegram.org"),"host_reject_"+IntegerToString(i));
   AZAssert(AZServiceHttpsHost("https://api.telegram.org/bot123:SECRET/sendMessage?x=1","api.telegram.org"),"exact_https_host_with_query");
   AZAssert(AZServiceTimeout(9000)==3000 && AZServiceTimeout(100)==100 && AZServiceTimeout(-1)==3000,"timeout_bound");
   char response[]; ArrayResize(response,1048577); ArrayInitialize(response,'x');
   AZHttpReply decoded;
   AZAssert(!AZServiceDecodeResponse(response,"",decoded,error) && decoded.body=="","oversize_rejected_without_truncation");
   ArrayResize(response,1048576);
   AZAssert(AZServiceDecodeResponse(response,"",decoded,error) && StringLen(decoded.body)==1048576,"one_mib_accepted_exactly");
   AZOperatingServiceCases();
   string delivery_cases=AZServiceDeliveryCases();
   string runtime_cases=AZServiceRuntimeCases();
   string optional_cases=AZOptionalDeliveryCases();
   return delivery_cases+","+runtime_cases+","+optional_cases+",\"utf8_transport\":{\"body_hex\":\""+hex+"\"},\"wrong_binding_credentials\":{\"loaded\":"+(wrong ? "true" : "false")+"},\"http_failure\":{\"error\":\""+failure_error+"\"},\"service_transport\":{\"passed\":"+(az_failures==0 ? "true" : "false")+"}";
}
#endif

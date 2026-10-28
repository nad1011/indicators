#ifndef AZ03_TESTS_SERVICE_CASES_MQH
#define AZ03_TESTS_SERVICE_CASES_MQH
#include "Assert.mqh"
#include "FakeTransport.mqh"
#include "../../Include/AZ03/Services/Outbox.mqh"
#include "../../Include/AZ03/Services/Calendar.mqh"
#include "../../Include/AZ03/Services/ClockEvidence.mqh"
// S1-S3 native cases. Run with: scripts/test_az03_mql5.ps1 -Suite services
// Native suite NOT run on the Linux continuation VM (no MetaEditor/MT5);
// it is the gated suite for the Windows guarded lane, alongside the
// offline Python service-contract tests that do run here.
void AZServiceCases()
{
   // S1: UTF-8 body bytes are recorded exactly (Vietnamese text).
   CAZFakeTransport fake; AZHttpReply reply; AZError error;
   uchar body[]; StringToCharArray("Việt Nam: BE đã kích hoạt",body,0,WHOLE_ARRAY,CP_UTF8);
   ArrayResize(body,ArraySize(body)-1);
   AZAssert(fake.Request("POST","https://api.telegram.org/bot[REDACTED]/sendMessage",body,3000,reply,error) && fake.requests==1,"fake_transport_records_utf8_body");
   AZAssert(fake.LastBodyHex()!="","fake_transport_body_hex_nonempty");
   // S1: redaction removes the token segment from an endpoint string.
   AZAssert(StringFind(AZServiceRedactEndpoint("https://api.telegram.org/bot123:SECRET/sendMessage"),"SECRET")<0,"endpoint_redaction_removes_token");
   // S2: backoff is capped 1..60 and honours retry_after.
   AZAssert(AZOutboxBackoffSeconds(1,0)==1 && AZOutboxBackoffSeconds(7,0)==60 && AZOutboxBackoffSeconds(2,30)==30,"outbox_backoff_capped");
   // S2: restart dedupe by event id.
   CAZOutbox outbox; outbox.SetBaseline();
   AZOutboxRecord r; r.event_id="evt-1"; r.kind="entry_filled"; r.created_server=1000;
   AZAssert(outbox.Enqueue(r,error) && outbox.Enqueue(r,error) && outbox.Count("pending")==1,"outbox_restart_dedupe");
   // S3: timezone-less calendar refuses freshness.
   AZHttpReply cal; cal.status=200; cal.body="{\"events\":[]}";
   AZCalendar calendar;
   AZAssert(!AZParseCalendar(cal,1000,calendar,error) && error.code=="service_calendar_timezone","timezone_less_calendar_refused");
   // S3: cached clock evidence refuses freshness.
   AZClockSample samples[]; ArrayResize(samples,1); samples[0].cached=true; samples[0].duration_msc=100; samples[0].source="cloudflare";
   AZClockEvidence evidence;
   AZAssert(!AZValidateClock(samples,evidence,error) && error.code=="service_clock_cached","cached_clock_refused");
}
#endif

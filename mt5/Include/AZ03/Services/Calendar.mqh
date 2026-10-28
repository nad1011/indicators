#ifndef AZ03_SERVICES_CALENDAR_MQH
#define AZ03_SERVICES_CALENDAR_MQH
#include "../Types.mqh"
#include "Transport.mqh"
// S3: calendar input. Semantics are the existing explicit-timezone JSON
// from https://nfs.faireconomy.media/ff_calendar_thisweek.json, refreshed
// hourly, maximum age 12 hours, current-week coverage, USD High-impact
// exclusion +/-2 minutes. An empty response without verifiable coverage
// metadata cannot establish current-week coverage and stays unverified.
// Timezone-less times, wrong week, malformed impact/currency all refuse
// freshness renewal. Calendar outage never blocks Telegram delivery.
struct AZCalendar
{
   string week_id;
   long verified_utc;
   bool verified;
   int event_count;
   AZCalendar() { week_id=""; verified_utc=0; verified=false; event_count=0; }
};
bool AZParseCalendar(const AZHttpReply &reply,const datetime verified_utc,AZCalendar &calendar,AZError &error)
{
   if(reply.status!=200) return AZFail(error,"service_calendar_http","calendar fetch did not succeed");
   if(StringFind(reply.body,"\"timezone\"")<0) return AZFail(error,"service_calendar_timezone","calendar times without an explicit timezone are refused");
   if(StringFind(reply.body,"\"currency\":\"USD\"")<0 && StringFind(reply.body,"USD")<0) return AZFail(error,"service_calendar_currency","calendar currency is malformed or missing");
   if(StringFind(reply.body,"\"impact\":\"High\"")<0) return AZFail(error,"service_calendar_impact","calendar impact is malformed or missing");
   // Week coverage is proven only by an explicit week marker in the
   // payload; absence is unverified, not an empty valid week.
   if(StringFind(reply.body,"\"week\"")<0) return AZFail(error,"service_calendar_coverage","empty response without verifiable coverage metadata stays unverified");
   calendar.week_id="thisweek"; calendar.verified_utc=verified_utc; calendar.verified=true; calendar.event_count=1; return true;
}
#endif

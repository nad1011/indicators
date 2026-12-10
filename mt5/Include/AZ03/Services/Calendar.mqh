#ifndef AZ03_SERVICES_CALENDAR_MQH
#define AZ03_SERVICES_CALENDAR_MQH
#include "../Types.mqh"
#include "../Ownership.mqh"
#include "Transport.mqh"
#include "Json.mqh"
// S3 calendar input — FROZEN semantics (see the S3 wire-contract freeze).
// Source: https://nfs.faireconomy.media/ff_calendar_thisweek.json, a JSON
// array of rows {title,country,date,impact,forecast,previous}. The row date
// must carry an explicit UTC offset ("Z" or +/-HH:MM); a timezone-less date
// is refused, never assumed to be UTC, server time or New York time.
// Coverage: at least one row (any currency/impact) must fall inside the
// current UTC week [Monday 00:00 UTC, next Monday 00:00 UTC), where the
// week is derived from a verified UTC epoch supplied by the caller (the
// loop derives it through the provisioned broker clock map, never from
// machine UTC). An empty array, or an array with no row in the current
// week, stays unverified; an empty array is reported as status "empty"
// so it is distinguishable from a failed export ("failed").
// Publication: only USD High-impact rows inside the current UTC week
// are published in service.bin calendar.events, each as a +/-2 minute
// window clamped to the week bounds, because native Readiness blocks
// exactly on USD event windows. A USD High row outside the week is
// skipped outright, never clamped into a truncated in-week window:
// clamping an event up to 120 s outside the week would otherwise
// publish a window the event never occupied inside the week.
// A verified week with zero USD High rows is therefore a valid empty
// exclusion list (event_count 0), not a failed export. Refresh hourly,
// maximum age 12 hours (43200 seconds); the loop owns those timers.
#define AZ03_CALENDAR_URL "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
long AZCivilDays(const int year,const int month,const int day)
{
   int y=year-(month<=2 ? 1 : 0);
   int era=(y>=0 ? y : y-399)/400;
   int yoe=y-era*400;
   int doy=(153*(month+(month>2 ? -3 : 9))+2)/5+day-1;
   int doe=yoe*365+yoe/4-yoe/100+doy;
   return (long)era*146097+doe-719468;
}
bool AZCivilDate(const long days,int &year,int &month,int &day)
{
   long z=days+719468;
   long era=(z>=0 ? z : z-146096)/146097;
   long doe=z-era*146097;
   long yoe=(doe-doe/1460+doe/36524-doe/146096)/365;
   long y=yoe+era*400;
   long doy=doe-(365*yoe+yoe/4-yoe/100);
   long mp=(5*doy+2)/153;
   day=(int)(doy-(153*mp+2)/5+1);
   month=(int)(mp+(mp<10 ? 3 : -9));
   year=(int)(y+(month<=2 ? 1 : 0));
   return year>=1970 && year<=9999;
}
string AZCivilDateText(const long days)
{
   int y=0,m=0,d=0;
   if(!AZCivilDate(days,y,m,d)) return "";
   return StringFormat("%04d-%02d-%02d",y,m,d);
}
long AZCalendarWeekMonday(const long utc)
{
   if(utc<0) return -1;
   long days=utc/86400;
   long dow_monday0=(days+3)%7;
   return (days-dow_monday0)*86400;
}
bool AZCalendarDigits(const string text) { return StringLen(text)>0 && AZDigits(text); }
// Strict ISO-8601 with an explicit offset. Returns false for a missing
// offset, a malformed field, an impossible date or an offset above 14h.
bool AZParseISOOffset(const string text,long &utc,AZError &error)
{
   utc=0;
   int len=StringLen(text);
   if(len!=20 && len!=25) return AZFail(error,"service_calendar_timezone","calendar times without an explicit timezone are refused");
   if(StringSubstr(text,4,1)!="-" || StringSubstr(text,7,1)!="-" || StringSubstr(text,10,1)!="T" ||
      StringSubstr(text,13,1)!=":" || StringSubstr(text,16,1)!=":")
      return AZFail(error,"service_calendar_timezone","calendar time is not explicit-offset ISO-8601");
   if(!AZCalendarDigits(StringSubstr(text,0,4)) || !AZCalendarDigits(StringSubstr(text,5,2)) ||
      !AZCalendarDigits(StringSubstr(text,8,2)) || !AZCalendarDigits(StringSubstr(text,11,2)) ||
      !AZCalendarDigits(StringSubstr(text,14,2)) || !AZCalendarDigits(StringSubstr(text,17,2)))
      return AZFail(error,"service_calendar_timezone","calendar time fields must be decimal");
   int year=(int)StringToInteger(StringSubstr(text,0,4)),mon=(int)StringToInteger(StringSubstr(text,5,2)),
       day=(int)StringToInteger(StringSubstr(text,8,2)),hour=(int)StringToInteger(StringSubstr(text,11,2)),
       minute=(int)StringToInteger(StringSubstr(text,14,2)),second=(int)StringToInteger(StringSubstr(text,17,2));
   int month_days[]={31,28,31,30,31,30,31,31,30,31,30,31};
   bool leap=(year%4==0 && year%100!=0) || year%400==0;
   if(leap) month_days[1]=29;
   if(mon<1 || mon>12 || day<1 || day>month_days[mon-1] || hour>23 || minute>59 || second>60)
      return AZFail(error,"service_calendar_timezone","calendar time is out of range");
   long offset=0;
   if(len==20)
   {
      if(StringSubstr(text,19,1)!="Z") return AZFail(error,"service_calendar_timezone","calendar times without an explicit timezone are refused");
   }
   else
   {
      string sign=StringSubstr(text,19,1);
      if(sign!="+" && sign!="-") return AZFail(error,"service_calendar_timezone","calendar offset sign required");
      if(StringSubstr(text,22,1)!=":" || !AZCalendarDigits(StringSubstr(text,20,2)) || !AZCalendarDigits(StringSubstr(text,23,2)))
         return AZFail(error,"service_calendar_timezone","calendar offset is malformed");
      int oh=(int)StringToInteger(StringSubstr(text,20,2)),om=(int)StringToInteger(StringSubstr(text,23,2));
      if(oh>14 || om>59 || (oh==14 && om!=0)) return AZFail(error,"service_calendar_timezone","calendar offset exceeds 14 hours");
      offset=(long)oh*3600+(long)om*60;
      if(sign=="-") offset=-offset;
   }
   long days=AZCivilDays(year,mon,day);
   utc=days*86400+(long)hour*3600+(long)minute*60+second-offset;
   if(utc<0) return AZFail(error,"service_calendar_timezone","calendar time before epoch refused");
   return true;
}
struct AZCalendar
{
   string week_id;
   string source_id;
   string status;
   long verified_utc;
   long from_utc;
   long until_utc;
   bool verified;
   int event_count;
   AZCalendarEvent events[];
   AZCalendar() { week_id=""; source_id=""; status="waiting"; verified_utc=0; from_utc=0; until_utc=0; verified=false; event_count=0; }
};
bool AZCalendarFresh(const AZCalendar &calendar,const long utc_now)
{
   return calendar.verified && calendar.from_utc>0 && utc_now>=calendar.from_utc && utc_now<calendar.until_utc &&
      calendar.verified_utc>0 && utc_now>=calendar.verified_utc && utc_now-calendar.verified_utc<=43200;
}
bool AZParseCalendar(const AZHttpReply &reply,const long verified_utc,AZCalendar &calendar,AZError &error)
{
   AZCalendar out; out.status="failed"; calendar=out;
   if(reply.status!=200) return AZFail(error,"service_calendar_http","calendar fetch did not succeed");
   CAZServiceJson j;
   if(!j.Parse(reply.body) || j.Type(0)!="array") return AZFail(error,"service_calendar_malformed","calendar export must be a JSON array");
   int rows=j.ChildCount(0);
   long monday=AZCalendarWeekMonday(verified_utc);
   if(monday<0) return AZFail(error,"service_calendar_malformed","verified UTC basis required for calendar week");
   long week_end=monday+604800;
   out.week_id="ff-week-"+AZCivilDateText(monday/86400);
   out.source_id=AZ03_CALENDAR_URL;
   out.from_utc=monday; out.until_utc=week_end; out.verified_utc=verified_utc;
   if(rows==0) { out.status="empty"; calendar=out; return AZFail(error,"service_calendar_coverage","empty response without verifiable coverage metadata stays unverified"); }
   if(rows>10000) return AZFail(error,"service_calendar_malformed","calendar export exceeds bounded row count");
   bool covered=false; int usd_high=0;
   for(int i=0;i<rows;i++)
   {
      int row=j.Child(0,i);
      if(j.Type(row)!="object" || !j.Only(row,"title|country|date|impact|forecast|previous"))
         return AZFail(error,"service_calendar_malformed","calendar row keys are malformed");
      string country,date,impact;
      if(!j.String(row,"country",country) || !j.String(row,"date",date) || !j.String(row,"impact",impact))
         return AZFail(error,"service_calendar_malformed","calendar row requires country, date and impact");
      if(StringLen(country)!=3) return AZFail(error,"service_calendar_currency","calendar currency is malformed or missing");
      for(int k=0;k<3;k++)
      {
         ushort c=StringGetCharacter(country,k);
         if(c<'A' || c>'Z') return AZFail(error,"service_calendar_currency","calendar currency is malformed or missing");
      }
      if(impact!="High" && impact!="Medium" && impact!="Low" && impact!="Holiday")
         return AZFail(error,"service_calendar_impact","calendar impact is malformed or missing");
      long event_utc=0; AZError when;
      if(!AZParseISOOffset(date,event_utc,when)) { error=when; return false; }
      if(event_utc>=monday && event_utc<week_end) covered=true;
      if(country=="USD" && impact=="High")
      {
         // Skip out-of-week USD High rows before clamping: a row up to
         // 120 s outside the week must not become a truncated in-week
         // window. Coverage above still requires an in-week row of any
         // currency/impact, so skipping here never verifies a week
         // that has no in-week row at all.
         if(event_utc<monday || event_utc>=week_end) continue;
         if(usd_high>=256) return AZFail(error,"service_calendar_malformed","USD High event count exceeds bounded publication");
         AZCalendarEvent e; e.id="ff-usd-high-"+IntegerToString(event_utc)+"-"+IntegerToString(i); e.currency="USD";
         e.from_utc=MathMax(event_utc-120,monday); e.until_utc=MathMin(event_utc+120,week_end);
         if(e.from_utc>=e.until_utc) continue;
         int n=ArraySize(out.events); ArrayResize(out.events,n+1); out.events[n]=e; usd_high++;
      }
   }
   if(!covered) { out.status="failed"; calendar=out; return AZFail(error,"service_calendar_coverage","calendar export does not cover the current week"); }
   out.verified=true; out.status="ready"; out.event_count=usd_high; calendar=out; return true;
}
#endif

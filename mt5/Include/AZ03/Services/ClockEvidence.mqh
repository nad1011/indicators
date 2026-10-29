#ifndef AZ03_SERVICES_CLOCK_EVIDENCE_MQH
#define AZ03_SERVICES_CLOCK_EVIDENCE_MQH
#include "../Types.mqh"
#include "../StateCodec.mqh"
#include "../Clock.mqh"
#include "Calendar.mqh"
#include "Transport.mqh"
// S3 clock evidence — FROZEN semantics (see the S3 wire-contract freeze).
// Two independent UTC references, Cloudflare trace and Google generate_204,
// are sampled through the transport. Each reply's Date header (RFC 1123 GMT)
// is the reference; the broker server epoch at the request is the local
// value. A sample is refused when it is cached (Age header present and not
// "0", or CF-Cache-Status HIT), when its measured duration exceeds 3
// seconds, or when the two sources' local/reference midpoints differ by
// more than 2 seconds. Against a provisioned broker clock map, the mapped
// broker time must additionally agree with each reference within 2 seconds.
// Evidence never infers a broker offset from machine UTC and never
// overwrites the provisioned map: a mismatch only refuses readiness.
// Refresh every 5 minutes (300 seconds); evidence expires 10 minutes
// (600 seconds) after observation. The snapshot live-clock contract in
// ServiceInputs.mqh additionally requires the observed-to-expiry span to
// be at most 600 seconds, which this evidence satisfies exactly.
#define AZ03_CLOCK_SOURCE_ID "cloudflare_trace+google_generate_204"
#define AZ03_CLOCK_SOURCE_VERSION "az03-clock-v1"
struct AZClockSample
{
   long local_msc;
   long reference_msc;
   long duration_msc;
   bool cached;
   string source;
   long server_epoch;
   long reference_utc;
   AZClockSample() { local_msc=0; reference_msc=0; duration_msc=0; cached=false; source=""; server_epoch=0; reference_utc=0; }
};
struct AZClockEvidence
{
   long verified_msc;
   long expires_msc;
   string source;
   bool verified;
   long observed_server;
   long expires_server;
   string proof_id;
   string source_id;
   string source_version;
   string map_id;
   string map_version;
   int offset_seconds;
   AZClockEvidence() { verified_msc=0; expires_msc=0; source=""; verified=false; observed_server=0; expires_server=0; proof_id=""; source_id=""; source_version=""; map_id=""; map_version=""; offset_seconds=0; }
};
string AZClockTrim(const string text)
{
   int start=0,end=StringLen(text);
   while(start<end && (StringGetCharacter(text,start)==32 || StringGetCharacter(text,start)==9)) start++;
   while(end>start && (StringGetCharacter(text,end-1)==32 || StringGetCharacter(text,end-1)==9 || StringGetCharacter(text,end-1)==13)) end--;
   return StringSubstr(text,start,end-start);
}
bool AZHttpHeaderValue(const string headers,const string name,string &value)
{
   // Line-anchored lookup: the name must start a header line (start of
   // the block or immediately after '\n'). A substring match inside
   // another header name (e.g. "Date:" inside "X-Date:") or inside a
   // header value is refused, never treated as the named header. Any
   // failure here refuses the evidence, so this stays fail-closed.
   value=""; string wanted=name; StringToLower(wanted);
   int line_start=0,length=StringLen(headers);
   while(line_start<length)
   {
      int line_end=StringFind(headers,"\n",line_start);
      if(line_end<0) line_end=length;
      int colon=StringFind(headers,":",line_start);
      if(colon>=line_start && colon<line_end)
      {
         // HTTP field names are ASCII case-insensitive. Preserve value
         // bytes and exact line boundaries; X-Date is still not Date.
         string field=StringSubstr(headers,line_start,colon-line_start); StringToLower(field);
         if(field==wanted)
         {
            value=AZClockTrim(StringSubstr(headers,colon+1,line_end-colon-1));
            return true;
         }
      }
      line_start=line_end+1;
   }
   return false;
}
int AZClockMonth(const string name)
{
   string months[]={"Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"};
   for(int i=0;i<12;i++) if(months[i]==name) return i+1;
   return 0;
}
// Parse "Www, DD Mon YYYY HH:MM:SS GMT" to a UTC epoch. Any other zone,
// missing field or impossible date is refused.
bool AZParseHttpDate(const string headers,long &utc,AZError &error)
{
   utc=0; string value;
   if(!AZHttpHeaderValue(headers,"Date",value))
      return AZFail(error,"service_clock_date","clock reference Date header missing");
   string parts[]; int n=StringSplit(value,' ',parts);
   if(n!=6) return AZFail(error,"service_clock_date","clock reference Date header malformed");
   if(StringLen(parts[0])!=4 || StringSubstr(parts[0],3,1)!=",") return AZFail(error,"service_clock_date","clock reference weekday malformed");
   int mon=AZClockMonth(parts[2]);
   string time_parts[]; int tn=StringSplit(parts[4],':',time_parts);
   if(mon==0 || tn!=3 || parts[5]!="GMT" || !AZCalendarDigits(parts[1]) || !AZCalendarDigits(parts[3]) ||
      !AZCalendarDigits(time_parts[0]) || !AZCalendarDigits(time_parts[1]) || !AZCalendarDigits(time_parts[2]))
      return AZFail(error,"service_clock_date","clock reference Date header malformed");
   int year=(int)StringToInteger(parts[3]),day=(int)StringToInteger(parts[1]),
       hour=(int)StringToInteger(time_parts[0]),minute=(int)StringToInteger(time_parts[1]),second=(int)StringToInteger(time_parts[2]);
   int month_days[]={31,28,31,30,31,30,31,31,30,31,30,31};
   bool leap=(year%4==0 && year%100!=0) || year%400==0;
   if(leap) month_days[1]=29;
   if(year<1970 || year>9999 || day<1 || day>month_days[mon-1] || hour>23 || minute>59 || second>60)
      return AZFail(error,"service_clock_date","clock reference Date header out of range");
   utc=AZCivilDays(year,mon,day)*86400+(long)hour*3600+(long)minute*60+second;
   return true;
}
bool AZHttpCached(const string headers)
{
   string age;
   if(AZHttpHeaderValue(headers,"Age",age)) { if(age!="0") return true; }
   string status;
   if(AZHttpHeaderValue(headers,"CF-Cache-Status",status) && status=="HIT") return true;
   return false;
}
bool AZClockSampleFromReply(const string source,const long server_epoch,const AZHttpReply &reply,AZClockSample &sample,AZError &error)
{
   AZClockSample out; sample=out;
   if(source!="cloudflare_trace" && source!="google_generate_204")
      return AZFail(error,"service_clock_source","unknown clock reference source");
   int expected_status=source=="google_generate_204" ? 204 : 200;
   if(reply.status!=expected_status) return AZFail(error,"service_clock_http","clock reference fetch did not succeed");
   long duration=reply.end_msc-reply.start_msc;
   if(duration<0) return AZFail(error,"service_clock_duration","clock reference duration is negative");
   if(duration>3000) return AZFail(error,"service_clock_slow","clock sample duration exceeds 3 seconds");
   long reference_utc=0;
   if(!AZParseHttpDate(reply.headers,reference_utc,error)) return false;
   out.source=source; out.server_epoch=server_epoch; out.reference_utc=reference_utc;
   out.local_msc=server_epoch*1000; out.reference_msc=reference_utc*1000; out.duration_msc=duration;
   out.cached=AZHttpCached(reply.headers); sample=out;
   if(out.cached) return AZFail(error,"service_clock_cached","cached clock evidence is refused");
   return true;
}
bool AZValidateClock(const AZClockSample &samples[],AZClockEvidence &evidence,AZError &error)
{
   AZClockEvidence out; evidence=out;
   int n=ArraySize(samples);
   if(n<2) return AZFail(error,"service_clock_source","two independent clock references required");
   bool cloudflare=false,google=false;
   long low_msc=0,high_msc=0; bool have=false;
   for(int i=0;i<n;i++)
   {
      if(samples[i].source!="cloudflare_trace" && samples[i].source!="google_generate_204")
         return AZFail(error,"service_clock_source","unknown clock reference source refused");
      if(samples[i].source=="cloudflare_trace") cloudflare=true;
      if(samples[i].source=="google_generate_204") google=true;
      if(samples[i].cached) return AZFail(error,"service_clock_cached","cached clock evidence is refused");
      if(samples[i].duration_msc<0 || samples[i].duration_msc>3000) return AZFail(error,"service_clock_slow","clock sample duration exceeds 3 seconds");
      if(samples[i].server_epoch<=0 || samples[i].reference_utc<=0 || samples[i].local_msc<=0 || samples[i].reference_msc<=0)
         return AZFail(error,"service_clock_empty","clock sample requires broker and reference epochs");
      long midpoint=(samples[i].local_msc+samples[i].reference_msc)/2;
      if(!have) { low_msc=midpoint; high_msc=midpoint; have=true; }
      else { low_msc=MathMin(low_msc,midpoint); high_msc=MathMax(high_msc,midpoint); }
   }
   if(!cloudflare || !google) return AZFail(error,"service_clock_source","two independent clock references required");
   if(high_msc-low_msc>2000) return AZFail(error,"service_clock_skew","local/reference midpoint difference exceeds 2 seconds");
   out.verified_msc=samples[0].reference_msc; out.expires_msc=out.verified_msc+600000;
   out.source=AZ03_CLOCK_SOURCE_ID; out.source_id=AZ03_CLOCK_SOURCE_ID; out.source_version=AZ03_CLOCK_SOURCE_VERSION;
   out.verified=true; evidence=out; return true;
}
bool AZClockMapDigest(const AZClockMap &map,string &digest)
{
   AZClockMap copy=map; CAZBinaryIO io; uchar bytes[];
   return AZStateCodeAZClockMap(io,copy) && io.Bytes(bytes) && AZBinaryDigest(bytes,digest);
}
bool AZValidateClockAgainstMap(const AZClockSample &samples[],const AZClockMap &map,AZClockEvidence &evidence,AZError &error)
{
   if(!AZValidateClock(samples,evidence,error)) return false;
   long observed=0;
   for(int i=0;i<ArraySize(samples);i++)
   {
      datetime mapped=0; AZError map_error;
      if(!AZMapTime(samples[i].server_epoch,map,mapped,map_error)) { error=map_error; return false; }
      long diff=(long)mapped-samples[i].reference_utc;
      if(diff<0) diff=-diff;
      if(diff>2) return AZFail(error,"service_clock_skew","mapped broker time disagrees with UTC reference by more than 2 seconds");
      observed=MathMax(observed,samples[i].server_epoch);
   }
   evidence.observed_server=observed; evidence.expires_server=observed+600;
   evidence.proof_id="az03-clock-"+IntegerToString(observed)+"-"+map.id;
   evidence.map_id=map.id; evidence.map_version=map.map_version; evidence.offset_seconds=map.offset_seconds;
   return true;
}
bool AZClockEvidenceExpired(const AZClockEvidence &evidence,const long now_msc) { return !evidence.verified || now_msc>evidence.expires_msc; }
bool AZClockEvidenceExpiredServer(const AZClockEvidence &evidence,const long now_server) { return !evidence.verified || evidence.expires_server<=0 || now_server>=evidence.expires_server; }
#endif

#ifndef AZ03_SERVICES_CLOCK_EVIDENCE_MQH
#define AZ03_SERVICES_CLOCK_EVIDENCE_MQH
#include "../Types.mqh"
#include "../StateCodec.mqh"
#include "../Clock.mqh"
#include "../OperatingClock.mqh"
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
// Operating lease acquisition (az03-clock-lease-v1), mirroring the Python
// validate_lease mirror. The caller supplies exactly two samples (one per
// source, each already status/cache/duration-checked by
// AZClockSampleFromReply and re-checked here), the bound broker quote
// immediately before the first request and immediately after the last
// request, and the pair's normalized observed_utc (minimum reference UTC;
// it must sit within 2 s of each reference, so a wrong normalization
// cannot smuggle a distant observation). No caller-supplied now is
// accepted: expiry is observed_utc + 600, half-open. Exactly one candidate
// offset from {7200, 10800} must fit both references and both bracketing
// quotes within 2 s, and it must equal the authorized policy offset.
// Acquisition validates structure; live use additionally requires a
// confirmed policy through AZClockLeaseValidate.
bool AZClockLeaseAcquire(const AZClockSample &samples[],const AZQuote &before_quote,const AZQuote &after_quote,const AZClockLeasePolicy &policy,const AZClockMap &historical,const AZBinding &binding,const string service_instance,const string consumer_instance,const string challenge_nonce,const long pair_uptime_msc,const long observed_utc,const long sequence,const string previous_digest,AZClockLease &lease,AZError &error)
{
   AZClockLease out; lease=out;
   if(!AZClockLeasePolicyValid(policy,error)) return false;
   if(ArraySize(samples)!=2) return AZFail(error,"operating_clock_source","two independent clock references required");
   bool cloudflare=false,google=false; long low_mid=0,high_mid=0; bool have=false;
   long min_server=0,max_server=0; bool have_server=false;
   for(int i=0;i<ArraySize(samples);i++)
   {
      if(samples[i].source!="cloudflare_trace" && samples[i].source!="google_generate_204")
         return AZFail(error,"operating_clock_source","unknown clock reference source refused");
      if(samples[i].source=="cloudflare_trace") cloudflare=true;
      if(samples[i].source=="google_generate_204") google=true;
      if(samples[i].cached) return AZFail(error,"operating_clock_cached","cached clock evidence is refused");
      if(samples[i].duration_msc<0 || samples[i].duration_msc>3000) return AZFail(error,"operating_clock_slow","clock sample duration exceeds 3 seconds");
      if(samples[i].server_epoch<=0 || samples[i].reference_utc<=0) return AZFail(error,"operating_clock_empty","clock sample requires broker and reference epochs");
      long midpoint=(samples[i].server_epoch*1000+samples[i].reference_utc*1000)/2;
      if(!have) { low_mid=midpoint; high_mid=midpoint; have=true; } else { low_mid=MathMin(low_mid,midpoint); high_mid=MathMax(high_mid,midpoint); }
      if(!have_server) { min_server=samples[i].server_epoch; max_server=samples[i].server_epoch; have_server=true; }
      else { min_server=MathMin(min_server,samples[i].server_epoch); max_server=MathMax(max_server,samples[i].server_epoch); }
   }
   if(!cloudflare || !google) return AZFail(error,"operating_clock_source","two independent clock references required");
   if(high_mid-low_mid>2000) return AZFail(error,"operating_clock_skew","local/reference midpoint difference exceeds 2 seconds");
   if(observed_utc<=0) return AZFail(error,"operating_clock_empty","normalized observed UTC required");
   for(int i=0;i<ArraySize(samples);i++)
   {
      long diff=samples[i].reference_utc-observed_utc; if(diff<0) diff=-diff;
      if(diff>2) return AZFail(error,"operating_clock_skew","observed UTC must sit within 2 seconds of each reference");
      datetime mapped=0; AZError map_error;
      if(!AZMapTime(samples[i].server_epoch,historical,mapped,map_error)) { error=map_error; return false; }
      long mdiff=(long)mapped-samples[i].reference_utc; if(mdiff<0) mdiff=-mdiff;
      if(mdiff>2) return AZFail(error,"operating_clock_skew","mapped broker time disagrees with UTC reference by more than 2 seconds");
   }
   if(before_quote.bid<=0 || before_quote.ask<before_quote.bid || after_quote.bid<=0 || after_quote.ask<after_quote.bid ||
      before_quote.server_epoch<=0 || after_quote.server_epoch<=0)
      return AZFail(error,"operating_quote","bound bracketing quotes required");
   if(before_quote.server_epoch>min_server || after_quote.server_epoch<max_server)
      return AZFail(error,"operating_quote_bracket","bracketing quotes must surround the sample pair");
   int fitting=0,fit_offset=0;
   int candidates[2]={7200,10800};
   for(int c=0;c<2;c++)
   {
      bool ok=true;
      for(int i=0;i<ArraySize(samples);i++)
      {
         long d=(samples[i].server_epoch-candidates[c])-samples[i].reference_utc; if(d<0) d=-d;
         if(d>2) ok=false;
      }
      long db=before_quote.server_epoch-(observed_utc+candidates[c]); if(db<0) db=-db;
      long da=after_quote.server_epoch-(observed_utc+candidates[c]); if(da<0) da=-da;
      if(db>2 || da>2) ok=false;
      if(ok) { fitting++; fit_offset=candidates[c]; }
   }
   if(fitting!=1 || fit_offset!=policy.offset_seconds)
      return AZFail(error,"operating_offset_ambiguous_or_unauthorized","exactly one candidate offset must fit and equal the authorized policy offset");
   string map_digest; if(!AZClockMapDigest(historical,map_digest,error) || map_digest!=policy.historical_digest)
      return AZFail(error,"operating_policy_map_digest","policy must bind the exact historical map digest");
   if(!AZBindingSame(binding,policy.binding) || StringLen(service_instance)==0 || StringLen(consumer_instance)==0 ||
      StringLen(challenge_nonce)==0 || sequence<1 || pair_uptime_msc<0)
      return AZFail(error,"operating_lease_identity","lease identity, challenge and pair uptime required");
   out.binding=binding; out.id="az03-clock-lease-"+IntegerToString(observed_utc)+"-"+policy.id;
   out.policy_id=policy.id; out.historical_digest=policy.historical_digest;
   out.source_id=AZ03_CLOCK_LEASE_SOURCE_ID; out.source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   out.previous_digest=previous_digest; out.service_instance=service_instance; out.consumer_instance=consumer_instance;
   out.challenge_nonce=challenge_nonce; out.policy_generation=policy.generation; out.sequence=sequence;
   out.observed_server=max_server; out.observed_utc=observed_utc;
   out.expires_server=max_server+600; out.expires_utc=observed_utc+600; out.pair_uptime_msc=pair_uptime_msc;
   out.offset_seconds=policy.offset_seconds;
   for(int i=0;i<ArraySize(samples);i++)
   {
      string text=samples[i].source+"|"+IntegerToString(samples[i].server_epoch)+"|"+IntegerToString(samples[i].reference_utc)+"|"+IntegerToString(samples[i].duration_msc);
      string digest; if(!AZOperatingTextDigest(text,digest)) return AZFail(error,"operating_encode","sample digest failed");
      if(samples[i].source=="cloudflare_trace") out.cloudflare_sample_digest=digest; else out.google_sample_digest=digest;
   }
   string quote_text=IntegerToString(before_quote.server_epoch)+"|"+IntegerToString(after_quote.server_epoch);
   if(!AZOperatingTextDigest(quote_text,out.quote_sample_digest)) return AZFail(error,"operating_encode","quote digest failed");
   lease=out; return true;
}
// ROUND14 Task 2: one request's per-request evidence. Unlike the legacy
// pair-wide AZClockSampleFromReply, this validates a SINGLE request
// against ITS OWN before/after broker quotes (see CAZClockProducer):
// status, duration <= 3000 ms, Date parse, and cache refusal. The
// caller supplies the enclosing quote uptimes; this function checks
// only that the request timestamps sit inside them.
struct AZClockPairRequest
{
   string source; long date_utc; long start_uptime_msc,end_uptime_msc;
   AZClockQuoteProof before,after; AZClockHttpProof http;
   AZClockPairRequest() { source=""; date_utc=0; start_uptime_msc=0; end_uptime_msc=0; }
};
bool AZClockPairRequestFromReply(const string source,const AZHttpReply &reply,const AZClockQuoteProof &before,const AZClockQuoteProof &after,AZClockPairRequest &request,AZError &error)
{
   AZClockPairRequest out; request=out;
   if(source!="cloudflare_trace" && source!="google_generate_204")
      return AZFail(error,"service_clock_source","unknown clock reference source");
   int expected_status=source=="google_generate_204" ? 204 : 200;
   if(reply.status!=expected_status) return AZFail(error,"service_clock_http","clock reference fetch did not succeed");
   long duration=reply.end_msc-reply.start_msc;
   if(duration<0) return AZFail(error,"service_clock_duration","clock reference duration is negative");
   if(duration>3000) return AZFail(error,"service_clock_slow","clock sample duration exceeds 3 seconds");
   if(before.observed_uptime_msc>reply.start_msc || reply.end_msc>after.observed_uptime_msc)
      return AZFail(error,"operating_request_enclosure","request timestamps must be enclosed by their own quote uptimes");
   long date_utc=0;
   if(!AZParseHttpDate(reply.headers,date_utc,error)) return false;
   if(AZHttpCached(reply.headers)) return AZFail(error,"service_clock_cached","cached clock evidence is refused");
   out.source=source; out.date_utc=date_utc; out.start_uptime_msc=reply.start_msc; out.end_uptime_msc=reply.end_msc;
   out.before=before; out.after=after;
   out.http.source=source; out.http.status=reply.status; out.http.response_headers=reply.headers;
   out.http.request_start_uptime_msc=reply.start_msc; out.http.request_end_uptime_msc=reply.end_msc;
   out.http.before=before; out.http.after=after;
   // Exact raw body digest (empty 204 body hashes as SHA256(empty)).
   uchar body_digest[]; if(!AZBinaryDigest(reply.raw_body,body_digest)) return AZFail(error,"operating_encode","HTTP body digest failed");
   out.http.response_body_sha256=AZDigestHex(body_digest);
   request=out; return true;
}
#endif

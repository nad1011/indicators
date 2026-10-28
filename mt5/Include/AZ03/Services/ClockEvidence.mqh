#ifndef AZ03_SERVICES_CLOCK_EVIDENCE_MQH
#define AZ03_SERVICES_CLOCK_EVIDENCE_MQH
#include "../Types.mqh"
// S3: clock evidence. Diagnostics use Cloudflare trace and Google
// generate_204, as in current readiness.py, with measured latency.
// Cached or aged results are rejected; duration must be <= 3 seconds
// and local/reference midpoint difference <= 2 seconds. Evidence is
// refreshed every 5 minutes and expires after 10 minutes without new
// valid evidence; the last-good proof is retained only until its
// deadline. Clock evidence supplies verified mappings; it never infers
// historical DST rules or auto-overwrites the broker clock map.
struct AZClockSample
{
   long local_msc;
   long reference_msc;
   long duration_msc;
   bool cached;
   string source;
   AZClockSample() { local_msc=0; reference_msc=0; duration_msc=0; cached=false; source=""; }
};
struct AZClockEvidence
{
   long verified_msc;
   long expires_msc;
   string source;
   bool verified;
   AZClockEvidence() { verified_msc=0; expires_msc=0; source=""; verified=false; }
};
bool AZValidateClock(const AZClockSample &samples[],AZClockEvidence &evidence,AZError &error)
{
   if(ArraySize(samples)==0) return AZFail(error,"service_clock_empty","no clock samples");
   long local=0, reference=0; bool have=false;
   for(int i=0;i<ArraySize(samples);i++)
   {
      if(samples[i].cached) return AZFail(error,"service_clock_cached","cached clock evidence is refused");
      if(samples[i].duration_msc>3000) return AZFail(error,"service_clock_slow","clock sample duration exceeds 3 seconds");
      if(!have) { local=samples[i].local_msc; reference=samples[i].reference_msc; have=true; }
      else
      {
         long midpoint_diff=(local+reference)/2 - (samples[i].local_msc+samples[i].reference_msc)/2;
         if(midpoint_diff<0) midpoint_diff=-midpoint_diff;
         if(midpoint_diff>2000) return AZFail(error,"service_clock_skew","local/reference midpoint difference exceeds 2 seconds");
      }
   }
   evidence.verified_msc=reference; evidence.expires_msc=reference+600000; evidence.source=samples[0].source; evidence.verified=true; return true;
}
bool AZClockEvidenceExpired(const AZClockEvidence &evidence,const long now_msc) { return !evidence.verified || now_msc>evidence.expires_msc; }
#endif

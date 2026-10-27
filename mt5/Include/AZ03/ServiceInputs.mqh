#ifndef AZ03_SERVICE_INPUTS_MQH
#define AZ03_SERVICE_INPUTS_MQH
#include "Journal.mqh"
// Only local immutable committed files. Companion network producers are separate.
bool AZReadCommittedBinary(const string name,const string format,uchar &payload[],AZError &error)
{
   int h=FileOpen(name,FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h==INVALID_HANDLE) return AZFail(error,"local_input_absent","committed local input unavailable");
   ulong size=FileSize(h); bool ok=size>0 && size<=1048576; uchar bytes[];
   if(ok) { ArrayResize(bytes,(int)size); ok=FileReadArray(h,bytes,0,(int)size)==size; }
   FileClose(h); if(!ok) return AZFail(error,"local_input_size","local input absent, incomplete or over1MiB");
   CAZBinaryIO io; io.Decode(bytes); string tag,digest,marker; int n=0;
   if(!io.Text(tag) || tag!=format || !io.Int(n) || n<=0 || n>1048576)
      return AZFail(error,"local_input_header","declared input format and bounded payload required");
   ArrayResize(payload,n);
   // BinaryIO intentionally has no unchecked byte primitive. The wrapper stores
   // payload as hex text, independently hashed after exact decoding.
   string hex; if(!io.Text(hex) || StringLen(hex)!=n*2 || !io.Text(digest) || !io.Text(marker) || marker!="COMMITTED" || !io.End())
      return AZFail(error,"local_input_partial","complete checksummed input marker required");
   for(int i=0;i<n;i++)
   {
      int a=StringFind("0123456789abcdef",StringSubstr(hex,i*2,1)),b=StringFind("0123456789abcdef",StringSubstr(hex,i*2+1,1));
      if(a<0 || b<0) return AZFail(error,"local_input_encoding","lowercase hex payload required");
      payload[i]=(uchar)(a*16+b);
   }
   string actual; if(!AZBinaryDigest(payload,actual) || digest!=actual) return AZFail(error,"local_input_checksum","local input checksum mismatch");
   return true;
}
bool AZServiceCode(CAZBinaryIO &io,AZServiceSnapshot &s)
{
   if(!AZStateCodeAZBinding(io,s.binding) || !io.Text(s.id) || !io.Long(s.sequence) || !io.Long(s.produced_server) ||
      !io.Long(s.expires_server) || !io.Text(s.clock_status) || !io.Text(s.calendar_status) || !AZStateCodeAZClockMap(io,s.clock) ||
      !AZStateCodeAZBinding(io,s.calendar.binding) || !io.Text(s.calendar.id) || !io.Text(s.calendar.source_id) ||
      !io.Long(s.calendar.from_utc) || !io.Long(s.calendar.until_utc)) return false;
   int n=ArraySize(s.calendar.events); if(!io.Length(n,24)) return false;
   if(io.Reading() && ArrayResize(s.calendar.events,n)!=n) return false;
   for(int i=0;i<n;i++) if(!io.Text(s.calendar.events[i].id) || !io.Text(s.calendar.events[i].currency) ||
      !io.Long(s.calendar.events[i].from_utc) || !io.Long(s.calendar.events[i].until_utc)) return false;
   return io.Text(s.clock_proof_id) && io.Text(s.clock_source_id) && io.Text(s.clock_source_version) &&
      io.Text(s.config_id) && io.Text(s.config_version) && io.Long(s.clock_observed_server) && io.Long(s.clock_expires_server) && io.Good();
}
bool AZServiceDigest(const AZServiceSnapshot &s,string &digest)
{ AZServiceSnapshot copy=s; CAZBinaryIO io; uchar bytes[]; return AZServiceCode(io,copy) && io.Bytes(bytes) && AZBinaryDigest(bytes,digest); }
bool AZServiceClock(const AZServiceSnapshot &s,const AZLocalConfiguration &c,const long now,AZError &error)
{
   if(!c.confirmed || !AZBindingSame(s.binding,c.binding) || s.config_id!=c.id || s.config_version!=c.version)
      return AZFail(error,"clock_live_configuration","clock acquisition must identify the confirmed binding/configuration version");
   if(s.clock_status!="ready" || StringLen(s.clock_proof_id)==0 || s.clock_source_id!="cloudflare_trace+google_generate_204" || s.clock_source_version!="az03-clock-v1")
      return AZFail(error,"clock_live_source_or_status","fresh trusted independent acquisition required");
   if(s.clock_observed_server<=0 || s.clock_observed_server>now || s.clock_expires_server<=s.clock_observed_server ||
      s.clock_expires_server-s.clock_observed_server>600 || now-s.clock_observed_server>=600 || now>=s.clock_expires_server)
      return AZFail(error,"clock_live_expired","clock TTL binds original acquisition; calendar export cannot refresh it");
   AZClockMap configured=c.clock,observed=s.clock; CAZBinaryIO one,two; uchar a[],b[]; string x,y;
   if(!AZStateCodeAZClockMap(one,configured) || !AZStateCodeAZClockMap(two,observed) || !one.Bytes(a) || !two.Bytes(b) ||
      !AZBinaryDigest(a,x) || !AZBinaryDigest(b,y) || x!=y)
      return AZFail(error,"clock_live_map_changed","exact confirmed map bytes, ID and version required; no automatic adoption");
   return true;
}
class CAZServiceInputs
{
private:
   AZBinding m_binding; string m_path;
public:
   bool Configure(const string directory,const AZBinding &binding,AZError &error)
   {
      if(!AZBindingValid(binding) || StringLen(directory)==0) return AZFail(error,"service_binding","owned storage directory required");
      m_binding=binding; m_path=directory+"service.bin"; return true;
   }
   virtual bool Load(AZServiceSnapshot &snapshot,AZError &error)
   {
      AZServiceSnapshot empty; snapshot=empty; uchar bytes[];
      if(!AZReadCommittedBinary(m_path,"az03-service-v1",bytes,error)) return false;
      CAZBinaryIO io; io.Decode(bytes); AZServiceSnapshot staged;
      if(!AZServiceCode(io,staged) || !io.End() || !AZBindingSame(staged.binding,m_binding) || StringLen(staged.id)==0 ||
         staged.sequence<=0 || staged.produced_server<=0 || staged.expires_server<=staged.produced_server)
         return AZFail(error,"service_invalid","complete bound sequence/coverage and typed evidence required");
      snapshot=staged; return true;
   }
};
#endif

#ifndef AZ03_SERVICE_INPUTS_MQH
#define AZ03_SERVICE_INPUTS_MQH
#include "Journal.mqh"
#include "OperatingClock.mqh"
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
// Service-v2 codec: the frozen v1 fields in order, then the operating
// append (design order). A v1 snapshot (empty operating fields) encodes
// identically under v1; a v2 snapshot's digest is NEVER computed over v1
// fields alone, so a v2 frame cannot masquerade as v1 evidence.
bool AZServiceCodeV2(CAZBinaryIO &io,AZServiceSnapshot &s)
{
   if(!AZServiceCode(io,s)) return false;
   return io.Text(s.service_instance) && io.Text(s.consumer_instance) && io.Text(s.challenge_nonce) &&
      io.Long(s.produced_uptime_msc) && io.Long(s.pair_uptime_msc) && AZOperatingCodeAZClockLease(io,s.lease) &&
      AZOperatingCodeAZClockCoverage(io,s.coverage) && AZOperatingCodeAZClockProofHead(io,s.proof_head) && io.Good();
}
bool AZServiceHasOperating(const AZServiceSnapshot &s)
{ return StringLen(s.service_instance)>0 || StringLen(s.lease.id)>0; }
bool AZServiceDigestV2(const AZServiceSnapshot &s,string &digest)
{ AZServiceSnapshot copy=s; CAZBinaryIO io; uchar bytes[]; return AZServiceCodeV2(io,copy) && io.Bytes(bytes) && AZBinaryDigest(bytes,digest); }
bool AZServiceDigestAny(const AZServiceSnapshot &s,string &digest)
{ return AZServiceHasOperating(s) ? AZServiceDigestV2(s,digest) : AZServiceDigest(s,digest); }
// I1 process/challenge files (bound Common Files home). The service
// writes clock-process.bin at Init with a fresh instance/start uptime;
// the EA publishes clock-challenge.bin at Init; the service echoes the
// current challenge only in frames from a pair begun after it.
bool AZReadClockProcessMarker(const string directory,AZClockProcessMarker &marker,AZError &error)
{
   uchar bytes[]; if(!AZReadCommittedBinary(directory+"clock-process.bin","az03-clock-process-v1",bytes,error)) return false;
   CAZBinaryIO io; io.Decode(bytes); AZClockProcessMarker staged;
   if(!AZOperatingCodeAZClockProcessMarker(io,staged) || !io.End()) return AZFail(error,"operating_process_marker","complete bound process marker required");
   marker=staged; return true;
}
bool AZReadClockChallenge(const string directory,AZClockChallenge &challenge,AZError &error)
{
   uchar bytes[]; if(!AZReadCommittedBinary(directory+"clock-challenge.bin","az03-clock-challenge-v1",bytes,error)) return false;
   CAZBinaryIO io; io.Decode(bytes); AZClockChallenge staged;
   if(!AZOperatingCodeAZClockChallenge(io,staged) || !io.End()) return AZFail(error,"operating_challenge","complete bound clock challenge required");
   challenge=staged; return true;
}
// ROUND14 Task 3: bounded same-directory staging. The old staging
// name (final path + ".tmp") inherits the final name's length, so a
// long artifact destination plus ".tmp" could exceed path capacity
// (the diagnosed 263-unit case). Staging now uses the fixed short
// basename "stg.tmp" in the same directory, then renames into place.
// One writer at a time owns the home, so the shared staging name is
// safe; the final name and the committed bytes are unchanged.
string AZPublishStagingPath(const string path)
{
   int slash=-1;
   for(int i=StringLen(path)-1;i>=0;i--)
   {
      string c=StringSubstr(path,i,1);
      if(c=="\\" || c=="/") { slash=i; break; }
   }
   if(slash<0) return "stg.tmp";
   return StringSubstr(path,0,slash+1)+"stg.tmp";
}
bool AZPublishCommittedFile(const string path,const string format,const uchar &payload[],AZError &error)
{
   uchar wrapped[]; if(!AZOperatingWrapCommitted(format,payload,wrapped,error)) return false;
   string staged=AZPublishStagingPath(path);
   int h=FileOpen(staged,FILE_COMMON|FILE_WRITE|FILE_BIN);
   if(h==INVALID_HANDLE) return AZFail(error,"operating_publish_write","committed publication unavailable");
   ResetLastError(); bool ok=FileWriteArray(h,wrapped,0,ArraySize(wrapped))==(uint)ArraySize(wrapped); FileFlush(h); ok=ok && GetLastError()==0; FileClose(h);
   if(!ok || !FileMove(staged,FILE_COMMON,path,FILE_COMMON|FILE_REWRITE))
      return AZFail(error,"operating_publish_write","committed publication replacement failed");
   return true;
}
bool AZPublishClockProcessMarker(const string directory,const AZClockProcessMarker &marker,AZError &error)
{
   AZClockProcessMarker copy=marker; CAZBinaryIO io; uchar payload[];
   if(!AZOperatingCodeAZClockProcessMarker(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_publish_encode","process marker encoding failed");
   return AZPublishCommittedFile(directory+"clock-process.bin","az03-clock-process-v1",payload,error);
}
bool AZPublishClockChallenge(const string directory,const AZClockChallenge &challenge,AZError &error)
{
   AZClockChallenge copy=challenge; CAZBinaryIO io; uchar payload[];
   if(!AZOperatingCodeAZClockChallenge(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_publish_encode","clock challenge encoding failed");
   return AZPublishCommittedFile(directory+"clock-challenge.bin","az03-clock-challenge-v1",payload,error);
}
bool AZPublishServiceSnapshotV2(const string home,const AZServiceSnapshot &snapshot,AZError &error)
{
   AZServiceSnapshot copy=snapshot; CAZBinaryIO io; uchar payload[];
   if(!AZServiceCodeV2(io,copy) || !io.Bytes(payload)) return AZFail(error,"service_publish_encode","service-v2 snapshot encoding failed");
   string digest; if(!AZBinaryDigest(payload,digest)) return AZFail(error,"service_publish_encode","service-v2 snapshot digest failed");
   // The full coverage view can contain 512 rows. Repeated StringFormat
   // concatenation took >3 seconds at that size, ageing a fresh observation
   // past its runtime limit before publication. Emit identical lowercase hex
   // through the existing preallocated byte buffer instead.
   string hex=""; if(!AZOperatingBytesToHex(payload,hex)) return AZFail(error,"service_publish_encode","service-v2 hex encoding failed");
   CAZBinaryIO wrap; string format="az03-service-v2"; int n=ArraySize(payload); string marker="COMMITTED";
   if(!wrap.Text(format) || !wrap.Int(n) || !wrap.Text(hex) || !wrap.Text(digest) || !wrap.Text(marker)) return AZFail(error,"service_publish_encode","service-v2 snapshot wrapper failed");
   uchar bytes[]; if(!wrap.Bytes(bytes)) return AZFail(error,"service_publish_encode","service-v2 snapshot wrapper failed");
   // Bounded same-directory staging (see AZPublishStagingPath): the
   // fixed short basename keeps long homes inside path capacity.
   int h=FileOpen(home+"stg.tmp",FILE_COMMON|FILE_WRITE|FILE_BIN);
   if(h==INVALID_HANDLE) return AZFail(error,"service_publish_write","service-v2 publication unavailable");
   ResetLastError(); bool ok=FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes); FileFlush(h); ok=ok && GetLastError()==0; FileClose(h);
   if(!ok || !FileMove(home+"stg.tmp",FILE_COMMON,home+"service.bin",FILE_COMMON|FILE_REWRITE))
      return AZFail(error,"service_publish_write","service-v2 publication replacement failed");
   return true;
}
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
   // Operating load: try the v2 wrapper first; a wrapper-format mismatch
   // falls back to the historical v1 load (v1 remains decodable for
   // historical-only operation and can never grant operating capability).
   // Any other v2 failure (checksum, partial payload, invalid fields) is
   // returned directly and never masked by the v1 fallback.
   virtual bool LoadOperating(AZServiceSnapshot &snapshot,AZError &error)
   {
      AZServiceSnapshot empty; snapshot=empty; uchar bytes[]; AZError v2_error;
      if(!AZReadCommittedBinary(m_path,"az03-service-v2",bytes,v2_error))
      {
         if(v2_error.code=="local_input_header") return Load(snapshot,error);
         error=v2_error; return false;
      }
      CAZBinaryIO io; io.Decode(bytes); AZServiceSnapshot staged;
      if(!AZServiceCodeV2(io,staged) || !io.End() || !AZBindingSame(staged.binding,m_binding) || StringLen(staged.id)==0 ||
         staged.sequence<=0 || staged.produced_server<=0 || staged.expires_server<=staged.produced_server)
         return AZFail(error,"service_invalid","complete bound sequence/coverage and typed evidence required");
      snapshot=staged; return true;
   }
};
#endif

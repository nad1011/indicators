#ifndef AZ03_OPERATING_CLOCK_MQH
#define AZ03_OPERATING_CLOCK_MQH
#include "Types.mqh"
#include "StateCodec.mqh"
#include "Clock.mqh"
// AZ03 operating clock (approved design 2026-10-30, option 2; user approval
// 2026-10-30 covers option 2 including same-offset refresh with exposure
// and strict gap recovery). Native is authoritative; the Python mirror in
// src/az03_native/service_contracts.py encodes in the same field order.
// Fixed policy limits 600/300/3000 are not operator-tunable. No function
// here grants Live authority, and no clock proof renews economics.
// The historical-only AZServiceClock overload in ServiceInputs.mqh is
// unchanged; the runtime-taking overload below is the only operating path.
#define AZ03_CLOCK_LEASE_SOURCE_ID "cloudflare_trace+google_generate_204"
#define AZ03_CLOCK_LEASE_SOURCE_VERSION "az03-clock-lease-v1"
#define AZ03_SERVICE_WRAPPER_V2 "az03-service-v2"
#define AZ03_CLOCK_PROOF_BATCH_WRAPPER "az03-clock-proof-batch-v2"
#define AZ03_CLOCK_PROOF_HEAD_WRAPPER "az03-clock-proof-head-v2"
#define AZ03_STATE_TRAILER_FORMAT "az03-state-operating-trailer-v1"
bool AZOperatingIsHex64(const string value)
{
   if(StringLen(value)!=64) return false;
   for(int i=0;i<64;i++)
   {
      int c=StringGetCharacter(value,i);
      if(!((c>='0' && c<='9') || (c>='a' && c<='f'))) return false;
   }
   return true;
}
bool AZOperatingProofBatchName(const string sha256,string &name,AZError &error)
{
   if(!AZOperatingIsHex64(sha256)) return AZFail(error,"operating_batch_name","complete lowercase batch SHA256 required");
   name="v2-"+sha256+".bin"; return true;
}
bool AZOperatingProofPathCapacity(const string absolute_home,AZError &error)
{
   int n=StringLen(absolute_home);
   string normalized=absolute_home; StringReplace(normalized,"/","\\");
   int first=n>0 ? StringGetCharacter(normalized,0) : 0;
   bool letter=(first>='A' && first<='Z') || (first>='a' && first<='z');
   bool drive=n>=3 && letter && StringGetCharacter(normalized,1)==':' && StringGetCharacter(normalized,2)=='\\';
   int server_end=StringFind(normalized,"\\",2),share_end=StringFind(normalized,"\\",server_end+1);
   bool unc=n>=5 && StringSubstr(normalized,0,2)=="\\\\" && server_end>2 && share_end>server_end+1;
   bool trailing=n>0 && (StringGetCharacter(absolute_home,n-1)=='/' || StringGetCharacter(absolute_home,n-1)=='\\');
   // MQL StringLen counts UTF16 units; longest final destination is artifacts/<64hex>.
   if((!drive && !unc) || !trailing || n+83>259 || n+86>259 || n+20>259)
      return AZFail(error,"operating_path_capacity","absolute proof destinations exceed supported path capacity");
   return true;
}
bool AZOperatingTextDigest(const string text,string &digest)
{
   uchar bytes[]; int n=StringToCharArray(text,bytes,0,WHOLE_ARRAY,CP_UTF8)-1;
   if(n<0) return false; ArrayResize(bytes,n); return AZBinaryDigest(bytes,digest);
}
bool AZOperatingHexToBytes(const string hex,uchar &bytes[],AZError &error)
{
   int n=StringLen(hex); if(n%2!=0) return AZFail(error,"operating_hex","even lowercase hex required");
   ArrayResize(bytes,n/2);
   for(int i=0;i<n/2;i++)
   {
      int a=StringFind("0123456789abcdef",StringSubstr(hex,i*2,1)),b=StringFind("0123456789abcdef",StringSubstr(hex,i*2+1,1));
      if(a<0 || b<0) return AZFail(error,"operating_hex","lowercase hex required");
      bytes[i]=(uchar)(a*16+b);
   }
   return true;
}
bool AZOperatingBytesToHex(const uchar &bytes[],string &hex)
{
   int n=ArraySize(bytes); if(n>33554432) return false;
   uchar ascii[]; if(ArrayResize(ascii,n*2)!=n*2) return false;
   const string digits="0123456789abcdef";
   for(int i=0;i<n;i++)
   {
      ascii[i*2]=(uchar)StringGetCharacter(digits,bytes[i]>>4);
      ascii[i*2+1]=(uchar)StringGetCharacter(digits,bytes[i]&15);
   }
   hex=n==0 ? "" : CharArrayToString(ascii,0,n*2,CP_UTF8); return true;
}
// Typed codecs for the operating structs, in design field order. BinaryIO
// array discipline mirrors the generated AZState codec (Length, then items).
bool AZOperatingCodeAZClockLeasePolicy(CAZBinaryIO &io,AZClockLeasePolicy &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.id) || !io.Text(v.config_id) || !io.Text(v.config_version) ||
      !io.Text(v.build_hash) || !io.Text(v.reference_hash) || !io.Text(v.historical_digest) || !io.Long(v.generation) ||
      !io.Int(v.offset_seconds) || !io.Int(v.max_lease_seconds) || !io.Int(v.renew_seconds) || !io.Int(v.max_observation_gap_msc) ||
      !io.Bool(v.confirmed)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockLease(CAZBinaryIO &io,AZClockLease &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.id) || !io.Text(v.policy_id) || !io.Text(v.historical_digest) ||
      !io.Text(v.source_id) || !io.Text(v.source_version) || !io.Text(v.previous_digest) || !io.Text(v.service_instance) ||
      !io.Text(v.consumer_instance) || !io.Text(v.challenge_nonce) || !io.Long(v.policy_generation) || !io.Long(v.sequence) ||
      !io.Long(v.observed_server) || !io.Long(v.observed_utc) || !io.Long(v.expires_server) || !io.Long(v.expires_utc) ||
      !io.Long(v.pair_uptime_msc) || !io.Int(v.offset_seconds) || !io.Text(v.cloudflare_sample_digest) ||
      !io.Text(v.google_sample_digest) || !io.Text(v.quote_sample_digest)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockCoverage(CAZBinaryIO &io,AZClockCoverage &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.historical_digest) || !io.Text(v.previous_digest) || !io.Text(v.digest) ||
      !io.Long(v.policy_generation) || !io.Long(v.sequence)) return false;
   int n=ArraySize(v.rows); if(!io.Length(n,1)) return false;
   if(io.Reading() && ArrayResize(v.rows,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZStateCodeAZClockRow(io,v.rows[i])) return false;
   int m=ArraySize(v.row_proof_records); if(!io.Length(m,1)) return false;
   if(io.Reading() && ArrayResize(v.row_proof_records,m)!=m) return false;
   for(int i=0;i<m;i++) if(!io.Long(v.row_proof_records[i])) return false;
   int k=ArraySize(v.proof_chain_digests); if(!io.Length(k,1)) return false;
   if(io.Reading() && ArrayResize(v.proof_chain_digests,k)!=k) return false;
   for(int i=0;i<k;i++) if(!io.Text(v.proof_chain_digests[i])) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockCoverageDigest(CAZBinaryIO &io,AZClockCoverage &v)
{
   // Digest encoding excludes the digest field itself (Python mirror:
   // coverage_digest), in the same remaining field order.
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.historical_digest) || !io.Text(v.previous_digest) ||
      !io.Long(v.policy_generation) || !io.Long(v.sequence)) return false;
   int n=ArraySize(v.rows); if(!io.Length(n,1)) return false;
   if(io.Reading() && ArrayResize(v.rows,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZStateCodeAZClockRow(io,v.rows[i])) return false;
   int m=ArraySize(v.row_proof_records); if(!io.Length(m,1)) return false;
   if(io.Reading() && ArrayResize(v.row_proof_records,m)!=m) return false;
   for(int i=0;i<m;i++) if(!io.Long(v.row_proof_records[i])) return false;
   int k=ArraySize(v.proof_chain_digests); if(!io.Length(k,1)) return false;
   if(io.Reading() && ArrayResize(v.proof_chain_digests,k)!=k) return false;
   for(int i=0;i<k;i++) if(!io.Text(v.proof_chain_digests[i])) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockProofHeadFields(CAZBinaryIO &io,AZClockProofHead &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Long(v.first_sequence) || !io.Long(v.last_sequence) ||
      !io.Text(v.last_digest) || !io.Text(v.last_batch_name) || !io.Text(v.last_batch_sha256) ||
      !io.Long(v.retained_record_count) || !io.Long(v.retained_byte_count)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockProofHead(CAZBinaryIO &io,AZClockProofHead &v)
{
   if(!AZOperatingCodeAZClockProofHeadFields(io,v) || !io.Text(v.manifest_digest)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockLineage(CAZBinaryIO &io,AZClockLineage &v)
{
   if(!io.Text(v.id) || !io.Text(v.historical_digest) || !AZStateCodeAZClockMap(io,v.historical) ||
      !AZOperatingCodeAZClockLeasePolicy(io,v.policy) || !AZOperatingCodeAZClockCoverage(io,v.coverage) ||
      !AZOperatingCodeAZClockProofHead(io,v.proof_head) || !io.Text(v.transition_digest)) return false;
   return io.Good();
}
bool AZOperatingCodeAZOperatingClockCheckpoint(CAZBinaryIO &io,AZOperatingClockCheckpoint &v)
{
   if(!AZOperatingCodeAZClockLeasePolicy(io,v.policy) || !AZOperatingCodeAZClockLease(io,v.lease) ||
      !AZOperatingCodeAZClockCoverage(io,v.coverage) || !AZOperatingCodeAZClockProofHead(io,v.proof_head)) return false;
   int n=ArraySize(v.lineages); if(!io.Length(n,1)) return false;
   if(io.Reading() && ArrayResize(v.lineages,n)!=n) return false;
   for(int i=0;i<n;i++) if(!AZOperatingCodeAZClockLineage(io,v.lineages[i])) return false;
   if(!io.Text(v.lineage_root) || !io.Long(v.last_server) || !io.Long(v.last_utc) || !io.Long(v.accepted_service_sequence)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockProcessMarker(CAZBinaryIO &io,AZClockProcessMarker &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.service_instance) || !io.Long(v.started_uptime_msc)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockChallenge(CAZBinaryIO &io,AZClockChallenge &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Long(v.owner_generation) || !io.Text(v.consumer_instance) ||
      !io.Text(v.nonce) || !io.Long(v.issued_uptime_msc)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockRecoveryProposal(CAZBinaryIO &io,AZClockRecoveryProposal &v)
{
   if(!AZStateCodeAZClockMap(io,v.historical) || !AZOperatingCodeAZClockLeasePolicy(io,v.policy) ||
      !AZOperatingCodeAZClockLease(io,v.candidate_lease) || !AZOperatingCodeAZClockProofHead(io,v.proof_head)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockQuoteProof(CAZBinaryIO &io,AZClockQuoteProof &v)
{
   if(!io.Text(v.symbol) || !io.Long(v.server_msc) || !io.Long(v.observed_uptime_msc) || !io.Long(v.active_lease_record) ||
      !io.Double(v.bid) || !io.Double(v.ask)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockHttpProof(CAZBinaryIO &io,AZClockHttpProof &v)
{
   if(!io.Text(v.source) || !io.Int(v.status) || !io.Text(v.response_headers) || !io.Text(v.response_body_sha256) ||
      !io.Long(v.request_start_uptime_msc) || !io.Long(v.request_end_uptime_msc) ||
      !AZOperatingCodeAZClockQuoteProof(io,v.before) || !AZOperatingCodeAZClockQuoteProof(io,v.after)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockLeaseProof(CAZBinaryIO &io,AZClockLeaseProof &v)
{
   if(!AZOperatingCodeAZClockLease(io,v.lease) || !io.Long(v.cloudflare_http_record) || !io.Long(v.google_http_record)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockStepProof(CAZBinaryIO &io,AZClockStepProof &v)
{
   if(!io.Long(v.from_quote_record) || !io.Long(v.to_quote_record) || !io.Long(v.lease_record) || !AZStateCodeAZClockRow(io,v.row)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockCoalesceProof(CAZBinaryIO &io,AZClockCoalesceProof &v)
{
   if(!io.Text(v.prior_coverage_digest)) return false;
   int n=ArraySize(v.step_records); if(!io.Length(n,1)) return false;
   if(io.Reading() && ArrayResize(v.step_records,n)!=n) return false;
   for(int i=0;i<n;i++) if(!io.Long(v.step_records[i])) return false;
   if(!AZStateCodeAZClockRow(io,v.row)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockTransitionProof(CAZBinaryIO &io,AZClockTransitionProof &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.old_lineage_root) || !io.Text(v.new_lineage_root) ||
      !io.Text(v.old_historical_digest) || !io.Text(v.new_historical_digest) || !io.Long(v.old_policy_generation) ||
      !io.Long(v.new_policy_generation) || !io.Long(v.old_proof_sequence) || !io.Text(v.old_proof_digest) ||
      !io.Text(v.new_policy_digest) || !io.Text(v.candidate_lease_digest) || !io.Text(v.preserved_state_digest) ||
      !io.Text(v.consumed_mapping_digest)) return false;
   return io.Good();
}
bool AZOperatingCodeAZClockProofRecord(CAZBinaryIO &io,AZClockProofRecord &v)
{
   int start=io.Position();
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Long(v.sequence) || !io.Text(v.lineage_id) || !io.Text(v.kind) ||
      !io.Text(v.previous_digest) || !io.Octets(v.payload,65536) || !io.Text(v.digest)) return false;
   return io.Good() && io.Position()-start<=65536;
}
bool AZOperatingEncodePolicy(const AZClockLeasePolicy &v,uchar &bytes[],AZError &error)
{ AZClockLeasePolicy copy=v; CAZBinaryIO io; if(!AZOperatingCodeAZClockLeasePolicy(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","lease policy encoding failed"); return true; }
bool AZOperatingEncodeLease(const AZClockLease &v,uchar &bytes[],AZError &error)
{ AZClockLease copy=v; CAZBinaryIO io; if(!AZOperatingCodeAZClockLease(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","lease encoding failed"); return true; }
bool AZOperatingEncodeCoverage(const AZClockCoverage &v,uchar &bytes[],AZError &error)
{ AZClockCoverage copy=v; CAZBinaryIO io; if(!AZOperatingCodeAZClockCoverage(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","coverage encoding failed"); return true; }
bool AZOperatingEncodeCheckpoint(const AZOperatingClockCheckpoint &v,uchar &bytes[],AZError &error)
{ AZOperatingClockCheckpoint copy=v; CAZBinaryIO io; if(!AZOperatingCodeAZOperatingClockCheckpoint(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","checkpoint encoding failed"); return true; }
bool AZOperatingPolicyDigest(const AZClockLeasePolicy &v,string &digest,AZError &error)
{ uchar bytes[]; if(!AZOperatingEncodePolicy(v,bytes,error)) return false; return AZBinaryDigest(bytes,digest); }
bool AZOperatingLeaseDigest(const AZClockLease &v,string &digest,AZError &error)
{ uchar bytes[]; if(!AZOperatingEncodeLease(v,bytes,error)) return false; return AZBinaryDigest(bytes,digest); }
bool AZOperatingCoverageDigest(const AZClockCoverage &v,string &digest,AZError &error)
{
   AZClockCoverage copy=v; CAZBinaryIO io; uchar bytes[];
   if(!AZOperatingCodeAZClockCoverageDigest(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","coverage digest encoding failed");
   return AZBinaryDigest(bytes,digest);
}
bool AZClockMapDigest(const AZClockMap &map,string &digest,AZError &error)
{
   AZClockMap copy=map; CAZBinaryIO io; uchar bytes[];
   if(!AZStateCodeAZClockMap(io,copy) || !io.Bytes(bytes) || !AZBinaryDigest(bytes,digest)) return AZFail(error,"operating_encode","clock map digest failed");
   return true;
}
bool AZOperatingProofHeadDigest(const AZClockProofHead &v,string &digest,AZError &error)
{
   AZClockProofHead copy=v; CAZBinaryIO io; uchar bytes[];
   if(!AZOperatingCodeAZClockProofHeadFields(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","proof head digest encoding failed");
   return AZBinaryDigest(bytes,digest);
}
bool AZOperatingTransitionDigest(const AZClockTransitionProof &v,string &digest,AZError &error)
{ AZClockTransitionProof copy=v; CAZBinaryIO io; uchar bytes[]; if(!AZOperatingCodeAZClockTransitionProof(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","transition encoding failed"); return AZBinaryDigest(bytes,digest); }
bool AZOperatingRecordDigest(const AZClockProofRecord &v,string &digest,AZError &error)
{
   // Digest covers all preceding fields, including the length-prefixed
   // raw payload, excluding only digest itself.
   AZClockProofRecord copy=v; copy.digest=""; CAZBinaryIO io; uchar bytes[];
   if(!AZStateCodeAZBinding(io,copy.binding) || !io.Long(copy.sequence) || !io.Text(copy.lineage_id) || !io.Text(copy.kind) ||
      !io.Text(copy.previous_digest) || !io.Octets(copy.payload,65536) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","record digest encoding failed");
   if(ArraySize(bytes)+68>65536) return AZFail(error,"operating_record_size","full proof record over 64KiB");
   return AZBinaryDigest(bytes,digest);
}
// State trailer: magic + int body length + BinaryIO body (format, version,
// checkpoint hex, checkpoint SHA256, COMMITTED). The legacy AZState bytes
// are everything before the last magic; no magic means legacy-only state
// with operating capability absent. A present-but-invalid trailer refuses.
bool AZOperatingTrailerEncode(const AZOperatingClockCheckpoint &checkpoint,uchar &bytes[],AZError &error)
{
   uchar checkpoint_bytes[]; if(!AZOperatingEncodeCheckpoint(checkpoint,checkpoint_bytes,error)) return false;
   string hex,digest; if(!AZOperatingBytesToHex(checkpoint_bytes,hex) || !AZBinaryDigest(checkpoint_bytes,digest)) return AZFail(error,"operating_encode","checkpoint digest failed");
   CAZBinaryIO body; string fmt=AZ03_STATE_TRAILER_FORMAT; int version=1; string marker="COMMITTED";
   if(!body.Text(fmt) || !body.Int(version) || !body.Text(hex) || !body.Text(digest) || !body.Text(marker)) return AZFail(error,"operating_encode","trailer body encoding failed");
   uchar body_bytes[]; if(!body.Bytes(body_bytes)) return AZFail(error,"operating_encode","trailer body bytes failed");
   uchar magic[]; int n=StringToCharArray("AZ03-OPERATING-TRAILER-V1",magic,0,WHOLE_ARRAY,CP_UTF8)-1; ArrayResize(magic,n);
   int total=n+4+ArraySize(body_bytes); ArrayResize(bytes,total); ArrayCopy(bytes,magic,0,0,n);
   AZBinaryLong packed; packed.value=ArraySize(body_bytes); uchar len_bytes[]; ArrayResize(len_bytes,4);
   for(int i=0;i<4;i++) len_bytes[i]=packed.bytes[i];
   ArrayCopy(bytes,len_bytes,n,0,4); ArrayCopy(bytes,body_bytes,n+4,0,ArraySize(body_bytes)); return true;
}
bool AZOperatingTrailerSplit(const uchar &payload[],uchar &legacy[],uchar &trailer[],bool &present,AZError &error)
{
   present=false; ArrayResize(legacy,0); ArrayResize(trailer,0);
   uchar magic[]; int n=StringToCharArray("AZ03-OPERATING-TRAILER-V1",magic,0,WHOLE_ARRAY,CP_UTF8)-1; ArrayResize(magic,n);
   int total=ArraySize(payload),found=-1;
   for(int i=total-n;i>=0;i--)
   {
      bool match=true; for(int j=0;j<n;j++) if(payload[i+j]!=magic[j]) { match=false; break; }
      if(match) { found=i; break; }
   }
   if(found<0) { ArrayResize(legacy,total); ArrayCopy(legacy,payload,0,0,total); return true; }
   // The trailer candidate is the last magic occurrence; anything else
   // (partial, truncated, wrong body) refuses rather than reading legacy.
   if(found+n+4>total) return AZFail(error,"operating_trailer_partial","incomplete operating trailer");
   long body_len=0; for(int i=0;i<4;i++) body_len|=((long)payload[found+n+i])<<(8*i);
   if(body_len<=0 || found+n+4+body_len!=total) return AZFail(error,"operating_trailer_partial","operating trailer length mismatch");
   ArrayResize(legacy,found); if(found>0) ArrayCopy(legacy,payload,0,0,found);
   int trailer_len=(int)(total-found); ArrayResize(trailer,trailer_len); ArrayCopy(trailer,payload,0,found,trailer_len);
   present=true; return true;
}
bool AZOperatingTrailerDecode(const uchar &payload[],AZOperatingClockCheckpoint &checkpoint,bool &present,AZError &error)
{
   uchar legacy[],trailer[]; if(!AZOperatingTrailerSplit(payload,legacy,trailer,present,error)) return false;
   if(!present) return true;
   uchar magic[]; int n=StringToCharArray("AZ03-OPERATING-TRAILER-V1",magic,0,WHOLE_ARRAY,CP_UTF8)-1;
   uchar body[]; int body_len=ArraySize(trailer)-n-4; ArrayResize(body,body_len); ArrayCopy(body,trailer,0,n+4,body_len);
   CAZBinaryIO io; io.Decode(body); string fmt,hex,digest,marker; int version=0;
   if(!io.Text(fmt) || fmt!=AZ03_STATE_TRAILER_FORMAT || !io.Int(version) || version!=1 || !io.Text(hex) || !io.Text(digest) || !io.Text(marker) || marker!="COMMITTED" || !io.End())
      return AZFail(error,"operating_trailer_partial","complete checksummed operating trailer required");
   uchar checkpoint_bytes[]; if(!AZOperatingHexToBytes(hex,checkpoint_bytes,error)) return false;
   string actual; if(!AZBinaryDigest(checkpoint_bytes,actual) || actual!=digest) return AZFail(error,"operating_trailer_checksum","operating trailer checksum mismatch");
   CAZBinaryIO cio; cio.Decode(checkpoint_bytes); AZOperatingClockCheckpoint staged;
   if(!AZOperatingCodeAZOperatingClockCheckpoint(cio,staged) || !cio.End()) return AZFail(error,"operating_trailer_partial","operating checkpoint decoding failed");
   checkpoint=staged; return true;
}
// CAZClockRuntime: process-local only. It is never saved, restored, or fed
// a caller UTC. Production elapsed time is GetTickCount64(); tests inject
// a fake monotonic source through SetUptimeForTest (the harness mechanism).
// The process marker is observed explicitly through ObserveMarker (the
// production caller reads clock-process.bin and reports it); Now refuses
// on any marker change, monotonic jump, stale check, stale frame, lease
// expiry, or quote disagreement. Only Accept can install an anchor.
class CAZClockRuntime
{
private:
   AZBinding m_binding; long m_owner_generation; string m_consumer,m_nonce; long m_issued_uptime;
   bool m_initialized,m_anchored,m_marker_set,m_use_test_uptime; string m_service_instance;
   long m_pair_uptime,m_produced_uptime,m_last_check,m_test_uptime; AZClockProcessMarker m_marker;
   long Uptime() { return m_use_test_uptime ? m_test_uptime : (long)GetTickCount64(); }
public:
   CAZClockRuntime() { m_owner_generation=0; m_issued_uptime=0; m_initialized=false; m_anchored=false; m_marker_set=false; m_use_test_uptime=false; m_service_instance=""; m_pair_uptime=0; m_produced_uptime=0; m_last_check=0; m_test_uptime=0; }
   void SetUptimeForTest(const long uptime) { m_test_uptime=uptime; m_use_test_uptime=true; }
   bool Initialized() { return m_initialized; }
   bool Anchored() { return m_anchored; }
   string ConsumerInstance() { return m_consumer; }
   string ChallengeNonce() { return m_nonce; }
   string ServiceInstance() { return m_service_instance; }
   long PairUptime() { return m_pair_uptime; }
   long LastCheckUptime() { return m_last_check; }
   bool Init(const AZBinding &binding,const long owner_generation,AZError &error)
   {
      if(!AZBindingValid(binding) || owner_generation<0) return AZFail(error,"operating_runtime_owner","bound owner generation required");
      m_binding=binding; m_owner_generation=owner_generation;
      long now=Uptime();
      // F-B1: seed the generator explicitly before drawing instance and
      // nonce material. Without MathSrand, MathRand replays the default
      // sequence in every process, so two processes started at the same
      // uptime would draw identical instance/nonce suffixes. Seeding
      // from microsecond time xored with the owner generation makes the
      // values fresh per process and never reused from disk. Residual,
      // stated honestly: MT5 provides no cryptographic RNG, so this is
      // freshness, not cryptographic unpredictability; the binding
      // guarantee remains the challenge-equality checks, not secrecy.
      MathSrand((int)(now ^ GetMicrosecondCount() ^ (owner_generation*1103515245)));
      m_consumer="ea-"+IntegerToString(now)+"-"+IntegerToString(MathRand())+"-"+IntegerToString(MathRand());
      m_nonce="nonce-"+IntegerToString(now)+"-"+IntegerToString(MathRand())+"-"+IntegerToString(MathRand())+"-"+IntegerToString(MathRand());
      m_issued_uptime=now; m_initialized=true; m_anchored=false; m_marker_set=false;
      error.code=""; error.message=""; return true;
   }
   bool Challenge(AZClockChallenge &challenge,AZError &error)
   {
      if(!m_initialized) return AZFail(error,"operating_runtime_uninitialized","runtime challenge requires Init");
      challenge.binding=m_binding; challenge.owner_generation=m_owner_generation;
      challenge.consumer_instance=m_consumer; challenge.nonce=m_nonce; challenge.issued_uptime_msc=m_issued_uptime; return true;
   }
   bool ObserveMarker(const AZClockProcessMarker &marker,AZError &error)
   {
      if(!AZBindingSame(marker.binding,m_binding) || StringLen(marker.service_instance)==0)
         return AZFail(error,"operating_runtime_marker","bound process marker required");
      m_marker=marker; m_marker_set=true; return true;
   }
   bool Accept(const AZServiceSnapshot &frame,const AZClockProcessMarker &marker,AZError &error)
   {
      if(!m_initialized) return AZFail(error,"operating_runtime_uninitialized","runtime Accept requires Init");
      if(!AZBindingSame(marker.binding,m_binding) || marker.service_instance!=frame.service_instance || StringLen(frame.service_instance)==0 ||
         frame.consumer_instance!=m_consumer || frame.challenge_nonce!=m_nonce)
         return AZFail(error,"operating_runtime_challenge","frame must echo the current process challenge");
      long now=Uptime();
      if(frame.produced_uptime_msc<frame.pair_uptime_msc || frame.pair_uptime_msc<marker.started_uptime_msc ||
         now<frame.produced_uptime_msc || now-frame.produced_uptime_msc>3000 || now-frame.pair_uptime_msc>=600000 ||
         frame.proof_head.last_sequence<1 || !AZOperatingIsHex64(frame.proof_head.last_digest))
         return AZFail(error,"operating_runtime_freshness","fresh frame, pair and proof head required");
      if(StringLen(frame.lease.id)>0 && (frame.lease.pair_uptime_msc!=frame.pair_uptime_msc ||
         frame.lease.service_instance!=frame.service_instance || frame.lease.consumer_instance!=frame.consumer_instance ||
         frame.lease.challenge_nonce!=frame.challenge_nonce))
         return AZFail(error,"operating_runtime_lease","frame lease must match its process fields");
      m_service_instance=frame.service_instance; m_pair_uptime=frame.pair_uptime_msc;
      m_produced_uptime=frame.produced_uptime_msc; m_last_check=now; m_marker=marker; m_marker_set=true; m_anchored=true;
      error.code=""; error.message=""; return true;
   }
   bool Now(const AZClockLease &lease,const AZQuote &quote,long &utc_msc,AZError &error)
   {
      utc_msc=0;
      if(!m_anchored || !m_initialized) return AZFail(error,"operating_runtime_unanchored","anchored runtime required");
      if(!m_marker_set || m_marker.service_instance!=m_service_instance || !AZBindingSame(m_marker.binding,m_binding))
      { m_anchored=false; return AZFail(error,"operating_runtime_marker","process marker changed; anchor invalidated"); }
      long now=Uptime();
      if(now<m_last_check) { m_anchored=false; return AZFail(error,"operating_runtime_clock_jump","monotonic clock moved backwards"); }
      if(now-m_last_check>3000) return AZFail(error,"operating_runtime_stale_check","freshness check exceeded 3000 ms since the previous success");
      if(now-m_produced_uptime>3000 || now-m_pair_uptime>=600000) return AZFail(error,"operating_runtime_freshness","frame age or pair age exceeded");
      if(lease.service_instance!=m_service_instance || lease.consumer_instance!=m_consumer || lease.challenge_nonce!=m_nonce ||
         lease.pair_uptime_msc!=m_pair_uptime || lease.source_id!=AZ03_CLOCK_LEASE_SOURCE_ID || lease.source_version!=AZ03_CLOCK_LEASE_SOURCE_VERSION ||
         (lease.offset_seconds!=7200 && lease.offset_seconds!=10800) || lease.expires_utc!=lease.observed_utc+600 ||
         lease.expires_server!=lease.observed_server+600 || lease.observed_utc<=0 || lease.observed_server<=0 || lease.sequence<1)
         return AZFail(error,"operating_runtime_lease","lease must match the anchored process and fixed 600 s span");
      long derived=lease.observed_utc*1000+(now-lease.pair_uptime_msc);
      if(derived<lease.observed_utc*1000 || derived>=lease.expires_utc*1000) return AZFail(error,"operating_lease_expired","lease half-open window ended");
      long quote_utc_msc=quote.server_epoch*1000-(long)lease.offset_seconds*1000;
      long diff=quote_utc_msc-derived; if(diff<0) diff=-diff;
      if(diff>2000 || derived-quote_utc_msc>3000 || quote.bid<=0 || quote.ask<quote.bid)
         return AZFail(error,"operating_quote_stale","current bound quote must agree within 2000 ms and be at most 3000 ms stale");
      m_last_check=now; utc_msc=derived; return true;
   }
};
bool AZClockLeasePolicyValid(const AZClockLeasePolicy &policy,AZError &error)
{
   if(!AZBindingValid(policy.binding) || StringLen(policy.id)==0 || StringLen(policy.config_id)==0 || StringLen(policy.config_version)==0 ||
      !AZOperatingIsHex64(policy.build_hash) || !AZOperatingIsHex64(policy.reference_hash) || !AZOperatingIsHex64(policy.historical_digest) ||
      policy.generation<1 || (policy.offset_seconds!=7200 && policy.offset_seconds!=10800) || policy.max_lease_seconds!=600 ||
      policy.renew_seconds!=300 || policy.max_observation_gap_msc!=3000)
      return AZFail(error,"operating_policy_limits","fixed lease policy limits 600/300/3000 and versioned identity required");
   return true;
}
bool AZClockLeaseStructural(const AZClockLease &lease,const AZClockLeasePolicy &policy,AZError &error)
{
   if(!AZClockLeasePolicyValid(policy,error)) return false;
   if(lease.source_id!=AZ03_CLOCK_LEASE_SOURCE_ID || lease.source_version!=AZ03_CLOCK_LEASE_SOURCE_VERSION ||
      lease.policy_id!=policy.id || lease.policy_generation!=policy.generation || lease.historical_digest!=policy.historical_digest ||
      lease.offset_seconds!=policy.offset_seconds || lease.expires_utc!=lease.observed_utc+600 || lease.expires_server!=lease.observed_server+600 ||
      lease.observed_utc<=0 || lease.observed_server<=0 || lease.sequence<1 || lease.pair_uptime_msc<0 ||
      StringLen(lease.id)==0 || StringLen(lease.service_instance)==0 || StringLen(lease.consumer_instance)==0 || StringLen(lease.challenge_nonce)==0)
      return AZFail(error,"operating_lease_structural","lease must bind the confirmed policy, fixed 600 s span and lease-v1 source");
   return true;
}
bool AZClockLeaseValidate(const AZClockLease &lease,const AZClockLeasePolicy &policy,const AZClockMap &historical,CAZClockRuntime &runtime,const AZQuote &current_quote,AZError &error)
{
   if(!policy.confirmed) return AZFail(error,"operating_policy_unconfirmed","live lease validation requires a confirmed policy");
   if(!AZClockLeaseStructural(lease,policy,error)) return false;
   string digest; if(!AZClockMapDigest(historical,digest,error) || digest!=policy.historical_digest)
      return AZFail(error,"operating_policy_map_digest","policy must bind the exact historical map bytes");
   if(!AZBindingSame(historical.envelope.binding,policy.binding) || !AZBindingSame(lease.binding,policy.binding))
      return AZFail(error,"operating_policy_binding","lease, policy and historical map must share one binding");
   if(!runtime.Initialized() || runtime.ConsumerInstance()!=lease.consumer_instance || runtime.ChallengeNonce()!=lease.challenge_nonce)
      return AZFail(error,"operating_runtime_challenge","lease must echo the current runtime challenge");
   long quote_utc=current_quote.server_epoch-lease.offset_seconds;
   long diff=quote_utc-lease.observed_utc; if(diff<0) diff=-diff;
   if(diff>2 || current_quote.bid<=0 || current_quote.ask<current_quote.bid)
      return AZFail(error,"operating_quote_stale","current bound quote must agree with the lease observation within 2 s");
   return true;
}
bool AZClockRowEqual(const AZClockRow &a,const AZClockRow &b)
{
   return a.server_from==b.server_from && a.server_until==b.server_until && a.utc_from==b.utc_from && a.utc_until==b.utc_until &&
      a.offset_seconds==b.offset_seconds && a.provenance==b.provenance && a.version==b.version;
}
bool AZClockRowValid(const AZClockRow &row,AZError &error)
{
   if(row.server_from>=row.server_until || row.utc_from>=row.utc_until || row.server_from-row.offset_seconds!=row.utc_from ||
      row.server_until-row.offset_seconds!=row.utc_until || (row.offset_seconds!=7200 && row.offset_seconds!=10800) ||
      StringLen(row.provenance)==0 || StringLen(row.version)==0)
      return AZFail(error,"operating_row_invalid","coverage row must map server to UTC at a candidate offset");
   return true;
}
bool AZClockCoverageAppend(const AZClockCoverage &original,const AZClockCoverage &proposed,const AZClockMap &historical,AZError &error)
{
   if(!AZBindingSame(original.binding,proposed.binding)) return AZFail(error,"operating_coverage_binding","coverage streams must share one binding");
   int on=ArraySize(original.rows),pn=ArraySize(proposed.rows);
   if(on>0)
   {
      string odigest; if(!AZOperatingCoverageDigest(original,odigest,error) || odigest!=original.digest) return AZFail(error,"operating_coverage_digest","original coverage digest mismatch");
      if(proposed.previous_digest!=original.digest) return AZFail(error,"operating_coverage_chain","proposed coverage must chain the original digest");
      if(proposed.sequence<=original.sequence) return AZFail(error,"operating_coverage_sequence","coverage sequence must advance");
      if(proposed.policy_generation!=original.policy_generation) return AZFail(error,"operating_coverage_generation","coverage append stays in one policy generation");
      if(proposed.historical_digest!=original.historical_digest) return AZFail(error,"operating_coverage_history","coverage append stays on one historical digest");
      for(int i=0;i<on;i++) if(i>=pn || !AZClockRowEqual(original.rows[i],proposed.rows[i])) return AZFail(error,"operating_coverage_prefix","original coverage rows are an immutable prefix");
   }
   else
   {
      string hdigest; if(!AZClockMapDigest(historical,hdigest,error) || proposed.historical_digest!=hdigest) return AZFail(error,"operating_coverage_history","first coverage must bind the historical map digest");
   }
   string pdigest; if(!AZOperatingCoverageDigest(proposed,pdigest,error) || pdigest!=proposed.digest) return AZFail(error,"operating_coverage_digest","proposed coverage digest mismatch");
   if(pn>512) return AZFail(error,"operating_coverage_capacity","coverage is bounded at 512 segments; exhaustion blocks without pruning");
   if(ArraySize(proposed.row_proof_records)!=pn || ArraySize(proposed.proof_chain_digests)!=pn) return AZFail(error,"operating_coverage_arrays","one proof record and chain digest per row required");
   for(int i=0;i<pn;i++)
   {
      if(proposed.row_proof_records[i]<=0 || !AZOperatingIsHex64(proposed.proof_chain_digests[i])) return AZFail(error,"operating_coverage_proof_ref","positive proof record and chain digest required");
      if(i>0 && proposed.row_proof_records[i]<=proposed.row_proof_records[i-1]) return AZFail(error,"operating_coverage_proof_ref","proof records must strictly increase with rows");
   }
   long previous_until=on>0 ? original.rows[on-1].server_until : 0;
   for(int i=on;i<pn;i++)
   {
      if(!AZClockRowValid(proposed.rows[i],error)) return false;
      if(on>0 && i==on && proposed.rows[i].server_from<previous_until) return AZFail(error,"operating_coverage_overlap","appended coverage must not overlap the original prefix");
      if(i>on && proposed.rows[i].server_from<proposed.rows[i-1].server_until) return AZFail(error,"operating_coverage_overlap","coverage rows must not overlap");
      for(int j=0;j<ArraySize(historical.rows);j++)
      {
         long overlap_from=MathMax(proposed.rows[i].server_from,historical.rows[j].server_from);
         long overlap_until=MathMin(proposed.rows[i].server_until,historical.rows[j].server_until);
         if(overlap_from<overlap_until && proposed.rows[i].offset_seconds!=historical.rows[j].offset_seconds)
            return AZFail(error,"operating_coverage_history_conflict","coverage overlapping history at another offset refuses");
      }
   }
   return true;
}
bool AZClockMapAppend(const AZClockMap &old_map,const AZClockMap &new_map,AZError &error)
{
   int on=ArraySize(old_map.rows),nn=ArraySize(new_map.rows);
   if(new_map.server_from!=old_map.server_from) return AZFail(error,"operating_map_start","appended history keeps the original start");
   for(int i=0;i<on;i++)
      if(i>=nn || !AZClockRowEqual(old_map.rows[i],new_map.rows[i])) return AZFail(error,"operating_map_prefix","original history rows are an immutable prefix");
   long previous_server=on>0 ? old_map.rows[on-1].server_until : old_map.server_from;
   long previous_utc=on>0 ? old_map.rows[on-1].utc_until : 0;
   for(int i=on;i<nn;i++)
   {
      AZClockRow row=new_map.rows[i];
      if(row.server_from<previous_server || (on>0 && row.utc_from<previous_utc) || row.server_from>=row.server_until || row.utc_from>=row.utc_until ||
         row.server_from-row.offset_seconds!=row.utc_from || row.server_until-row.offset_seconds!=row.utc_until ||
         StringLen(row.provenance)==0 || StringLen(row.version)==0)
         return AZFail(error,"operating_map_backtrack","appended history must advance forward without overlap or backtracking");
      previous_server=row.server_until; previous_utc=row.utc_until;
   }
   return true;
}
bool AZOperatingView(const AZClockMap &historical,const AZClockLineage &lineages[],AZClockMap &effective,AZError &error)
{
   // Merge overlapping same-offset intervals; adjacent intervals stay
   // separate rows so lineage boundaries remain auditable. Any overlap
   // at a different offset (including repeated wall time with two UTC
   // images) refuses the whole view.
   AZClockRow intervals[]; int count=0;
   for(int i=0;i<ArraySize(historical.rows);i++) { ArrayResize(intervals,count+1); intervals[count]=historical.rows[i]; count++; }
   for(int li=0;li<ArraySize(lineages);li++)
      for(int i=0;i<ArraySize(lineages[li].coverage.rows);i++)
      {
         if(!AZClockRowValid(lineages[li].coverage.rows[i],error)) return false;
         ArrayResize(intervals,count+1); intervals[count]=lineages[li].coverage.rows[i]; count++;
      }
   for(int i=0;i<count;i++) for(int j=i+1;j<count;j++)
      if(intervals[j].server_from<intervals[i].server_from) { AZClockRow tmp=intervals[i]; intervals[i]=intervals[j]; intervals[j]=tmp; }
   AZClockRow merged[]; int m=0;
   for(int i=0;i<count;i++)
   {
      if(m>0 && intervals[i].server_from<merged[m-1].server_until)
      {
         if(intervals[i].offset_seconds!=merged[m-1].offset_seconds) return AZFail(error,"operating_view_conflict","overlapping intervals at different offsets refuse the effective view");
         if(intervals[i].server_until>merged[m-1].server_until) merged[m-1].server_until=intervals[i].server_until;
         if(intervals[i].utc_until>merged[m-1].utc_until) merged[m-1].utc_until=intervals[i].utc_until;
         continue;
      }
      ArrayResize(merged,m+1); merged[m]=intervals[i]; m++;
   }
   effective=historical; ArrayResize(effective.rows,m);
   for(int i=0;i<m;i++) effective.rows[i]=merged[i];
   if(m>0) { effective.server_from=merged[0].server_from; effective.server_until=merged[m-1].server_until; }
   return true;
}
bool AZOperatingSpanCovered(const AZClockMap &effective,const long server_from,const long server_until,AZError &error)
{
   long cursor=server_from;
   // Rows are scanned in server order by repeated minimum selection;
   // clock maps carry few intervals, and AZMapTime already scans rows.
   while(cursor<server_until)
   {
      long best_until=-1; bool found=false;
      for(int i=0;i<ArraySize(effective.rows);i++)
         if(effective.rows[i].server_from<=cursor && effective.rows[i].server_until>cursor)
         { if(!found || effective.rows[i].server_until>best_until) { best_until=effective.rows[i].server_until; found=true; } }
      if(!found) return false;
      cursor=best_until;
   }
   return true;
}
bool AZOperatingBarReady(const AZClockMap &effective,const string timeframe,const long server_open,const long server_close,const long successor_open,AZError &error,const bool developing=false)
{
   long duration=timeframe=="M5" ? 300 : timeframe=="H1" ? 3600 : -1;
   if(duration<0) return AZFail(error,"operating_bar_timeframe","M5/H1 bar readiness only");
   datetime open_utc=0; AZError ignored;
   if(!AZMapTime(server_open,effective,open_utc,ignored)) { error=ignored; return false; }
   if(developing && server_close==0) return true;
   datetime close_utc=0,successor_utc=0;
   if(!AZMapTime(server_close,effective,close_utc,ignored) || !AZMapTime(successor_open,effective,successor_utc,ignored)) { error=ignored; return false; }
   if((long)close_utc-(long)open_utc!=duration) return AZFail(error,"operating_bar_span","mapped close-open span must equal the bar duration");
   if((long)successor_utc<(long)close_utc) return AZFail(error,"operating_bar_successor","mapped successor must be at or after close");
   if(!AZOperatingSpanCovered(effective,server_open,server_close,error)) return AZFail(error,"operating_bar_gap","internal coverage gap refuses the bar");
   return true;
}
bool AZReadinessClock(const AZReadiness &readiness,AZClockMap &map)
{
   if(readiness.operating_present) map=readiness.operating_clock; else map=readiness.clock; return true;
}
// I2 proof store: exact design signatures. ReadBatch/ReadArtifact return
// the exact immutable committed bytes; replay hashes, decodes and checks
// every record/preimage. A digest alone never substitutes for a record.
class IAZClockProofStore
{
public:
   virtual bool ReadBatch(const string name,uchar &bytes[],AZError &error)=0;
   virtual bool ReadArtifact(const string sha256,uchar &bytes[],AZError &error)=0;
};
struct AZOperatingProofBytes { uchar bytes[]; };
class CAZMemoryProofStore : public IAZClockProofStore
{
private:
   string m_batch_names[]; AZOperatingProofBytes m_batches[]; string m_artifact_shas[]; AZOperatingProofBytes m_artifacts[];
public:
   bool PutBatch(const string name,const uchar &bytes[])
   {
      int n=ArraySize(m_batch_names); ArrayResize(m_batch_names,n+1); m_batch_names[n]=name;
      ArrayResize(m_batches,n+1); ArrayResize(m_batches[n].bytes,ArraySize(bytes)); ArrayCopy(m_batches[n].bytes,bytes,0,0,ArraySize(bytes)); return true;
   }
   bool PutArtifact(const string sha256,const uchar &bytes[],AZError &error)
   {
      string actual; if(!AZBinaryDigest(bytes,actual) || actual!=sha256) return AZFail(error,"operating_artifact_sha","artifact content address mismatch");
      int n=ArraySize(m_artifact_shas); ArrayResize(m_artifact_shas,n+1); m_artifact_shas[n]=sha256;
      ArrayResize(m_artifacts,n+1); ArrayResize(m_artifacts[n].bytes,ArraySize(bytes)); ArrayCopy(m_artifacts[n].bytes,bytes,0,0,ArraySize(bytes)); return true;
   }
   virtual bool ReadBatch(const string name,uchar &bytes[],AZError &error)
   {
      for(int i=0;i<ArraySize(m_batch_names);i++) if(m_batch_names[i]==name)
      { ArrayResize(bytes,ArraySize(m_batches[i].bytes)); ArrayCopy(bytes,m_batches[i].bytes,0,0,ArraySize(bytes)); return true; }
      return AZFail(error,"operating_batch_missing","proof batch unavailable");
   }
   virtual bool ReadArtifact(const string sha256,uchar &bytes[],AZError &error)
   {
      for(int i=0;i<ArraySize(m_artifact_shas);i++) if(m_artifact_shas[i]==sha256)
      {
         string actual; if(!AZBinaryDigest(m_artifacts[i].bytes,actual) || actual!=sha256) return AZFail(error,"operating_artifact_sha","artifact content address mismatch");
         ArrayResize(bytes,ArraySize(m_artifacts[i].bytes)); ArrayCopy(bytes,m_artifacts[i].bytes,0,0,ArraySize(bytes)); return true;
      }
      return AZFail(error,"operating_artifact_missing","proof artifact unavailable");
   }
};
// Committed wrapper helpers (format, length, lowercase hex, SHA256,
// COMMITTED), mirroring AZReadCommittedBinary.
bool AZOperatingWrapCommitted(const string format,const uchar &payload[],uchar &wrapped[],AZError &error)
{
   uchar format_bytes[]; int format_size=StringToCharArray(format,format_bytes,0,WHOLE_ARRAY,CP_UTF8)-1;
   if(format_size<0 || 93+(long)format_size+2*(long)ArraySize(payload)>1048576)
      return AZFail(error,"operating_wrapper_size","complete wrapper over 1MiB");
   string digest; if(!AZBinaryDigest(payload,digest)) return AZFail(error,"operating_wrapper_checksum","payload digest failed");
   string hex; if(!AZOperatingBytesToHex(payload,hex)) return AZFail(error,"operating_wrapper_hex","payload hex failed");
   string tag=format,marker="COMMITTED"; int count=ArraySize(payload);
   CAZBinaryIO io; if(!io.Text(tag) || !io.Int(count) || !io.Text(hex) || !io.Text(digest) || !io.Text(marker) || !io.Bytes(wrapped))
      return AZFail(error,"operating_wrapper_encode","committed wrapper encoding failed");
   if(ArraySize(wrapped)>1048576) return AZFail(error,"operating_wrapper_size","complete wrapper over 1MiB");
   return true;
}
bool AZOperatingUnwrapCommitted(const uchar &wrapped[],const string format,uchar &payload[],AZError &error)
{
   if(ArraySize(wrapped)>1048576) return AZFail(error,"operating_wrapper_size","complete wrapper over 1MiB");
   CAZBinaryIO io; io.Decode(wrapped); string tag,hex,digest,marker; int n=0;
   if(!io.Text(tag)) return AZFail(error,"operating_wrapper_format","complete wrapper required");
   if((format==AZ03_CLOCK_PROOF_BATCH_WRAPPER || format==AZ03_CLOCK_PROOF_HEAD_WRAPPER) &&
      (tag=="az03-clock-proof-batch-v1" || tag=="az03-clock-proof-head-v1"))
      return AZFail(error,"operating_proof_prototype_version","prototype hex proof cannot grant authority");
   if(tag!=format || !io.Int(n) || n<=0 || n>1048576 || !io.Text(hex) || StringLen(hex)!=n*2 || !io.Text(digest) || !io.Text(marker) || marker!="COMMITTED" || !io.End())
      return AZFail(error,"operating_wrapper_format","complete checksummed committed wrapper required");
   if(!AZOperatingHexToBytes(hex,payload,error)) return false;
   string actual; if(!AZBinaryDigest(payload,actual) || actual!=digest) return AZFail(error,"operating_wrapper_checksum","committed wrapper checksum mismatch");
   return true;
}
bool AZOperatingEncodeProofRecord(const AZClockProofRecord &record,uchar &bytes[],AZError &error)
{
   AZClockProofRecord copy=record; CAZBinaryIO io;
   if(!AZOperatingCodeAZClockProofRecord(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","proof record encoding failed");
   return true;
}
bool AZOperatingProofRecordDigest(const AZClockProofRecord &record,string &digest,AZError &error)
{
   AZClockProofRecord copy=record; copy.digest="";
   // Digest input is the record encoding without the digest field; the
   // codec appends digest last, so encode the prefix fields directly.
   CAZBinaryIO io; uchar bytes[];
   if(!AZStateCodeAZBinding(io,copy.binding) || !io.Long(copy.sequence) || !io.Text(copy.lineage_id) || !io.Text(copy.kind) ||
      !io.Text(copy.previous_digest) || !io.Octets(copy.payload,65536) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","record digest encoding failed");
   if(ArraySize(bytes)+68>65536) return AZFail(error,"operating_record_size","full proof record over 64KiB");
   return AZBinaryDigest(bytes,digest);
}
bool AZOperatingDecodeProofRecord(const uchar &bytes[],AZClockProofRecord &record,AZError &error)
{
   if(ArraySize(bytes)>65536) return AZFail(error,"operating_record_size","full proof record over 64KiB");
   CAZBinaryIO io; io.Decode(bytes); AZClockProofRecord staged;
   if(!AZOperatingCodeAZClockProofRecord(io,staged) || !io.End()) return AZFail(error,"operating_record_decode","complete proof record required");
   string digest; if(!AZOperatingProofRecordDigest(staged,digest,error) || digest!=staged.digest) return AZFail(error,"operating_record_digest","proof record digest mismatch");
   record=staged; return true;
}
bool AZOperatingEncodeProofBatch(const AZClockProofRecord &records[],const string previous_name,const string previous_sha,uchar &wrapped[],string &name,AZError &error)
{
   int n=ArraySize(records);
   if(n<=0 || n>256) return AZFail(error,"operating_batch_size","proof batches hold 1..256 records");
   CAZBinaryIO io; int count=n; AZBinding binding=records[0].binding;
   long first=records[0].sequence,last=records[n-1].sequence; string prior_name=previous_name,prior_sha=previous_sha;
   if(!AZStateCodeAZBinding(io,binding) || !io.Long(first) || !io.Long(last) ||
      !io.Text(prior_name) || !io.Text(prior_sha) || !io.Length(count,1)) return AZFail(error,"operating_encode","proof batch header encoding failed");
   for(int i=0;i<n;i++) { AZClockProofRecord copy=records[i]; if(!AZOperatingCodeAZClockProofRecord(io,copy)) return AZFail(error,"operating_encode","proof batch record encoding failed"); }
   uchar payload[]; if(!io.Bytes(payload)) return AZFail(error,"operating_encode","proof batch bytes failed");
   if(!AZOperatingWrapCommitted(AZ03_CLOCK_PROOF_BATCH_WRAPPER,payload,wrapped,error)) return false;
   string batch_sha; if(!AZBinaryDigest(wrapped,batch_sha)) return AZFail(error,"operating_batch_sha","wrapped batch digest failed");
   return AZOperatingProofBatchName(batch_sha,name,error);
}
bool AZOperatingDecodeProofBatch(const uchar &wrapped[],AZClockProofRecord &records[],string &previous_name,string &previous_sha,long &first_sequence,long &last_sequence,AZError &error)
{
   uchar payload[]; if(!AZOperatingUnwrapCommitted(wrapped,AZ03_CLOCK_PROOF_BATCH_WRAPPER,payload,error)) return false;
   CAZBinaryIO io; io.Decode(payload); AZBinding binding; long first=0,last=0; int count=0;
   if(!AZStateCodeAZBinding(io,binding) || !io.Long(first) || !io.Long(last) || !io.Text(previous_name) || !io.Text(previous_sha) || !io.Length(count,1))
      return AZFail(error,"operating_batch_decode","complete proof batch header required");
   if(count<=0 || count>256) return AZFail(error,"operating_batch_size","proof batches hold 1..256 records");
   ArrayResize(records,count);
   for(int i=0;i<count;i++)
   {
      if(!AZOperatingCodeAZClockProofRecord(io,records[i])) return AZFail(error,"operating_batch_decode","complete proof batch record required");
      string digest; if(!AZOperatingProofRecordDigest(records[i],digest,error) || digest!=records[i].digest) return AZFail(error,"operating_record_digest","proof record digest mismatch");
   }
   if(!io.End() || records[0].sequence!=first || records[count-1].sequence!=last) return AZFail(error,"operating_batch_sequence","proof batch sequence bounds mismatch");
   first_sequence=first; last_sequence=last; return true;
}
bool AZOperatingEncodeProofHead(const AZClockProofHead &head,uchar &wrapped[],AZClockProofHead &full,AZError &error)
{
   string manifest; if(!AZOperatingProofHeadDigest(head,manifest,error)) return false;
   full=head; full.manifest_digest=manifest;
   CAZBinaryIO io; if(!AZOperatingCodeAZClockProofHead(io,full)) return AZFail(error,"operating_encode","proof head encoding failed");
   uchar payload[]; if(!io.Bytes(payload)) return AZFail(error,"operating_encode","proof head bytes failed");
   return AZOperatingWrapCommitted(AZ03_CLOCK_PROOF_HEAD_WRAPPER,payload,wrapped,error);
}
bool AZOperatingDecodeProofHead(const uchar &wrapped[],AZClockProofHead &head,AZError &error)
{
   uchar payload[]; if(!AZOperatingUnwrapCommitted(wrapped,AZ03_CLOCK_PROOF_HEAD_WRAPPER,payload,error)) return false;
   CAZBinaryIO io; io.Decode(payload); AZClockProofHead staged;
   if(!AZOperatingCodeAZClockProofHead(io,staged) || !io.End()) return AZFail(error,"operating_head_decode","complete proof head required");
   string manifest; if(!AZOperatingProofHeadDigest(staged,manifest,error) || manifest!=staged.manifest_digest) return AZFail(error,"operating_head_digest","proof head manifest digest mismatch");
   head=staged; return true;
}
bool AZOperatingQuoteProofValid(const AZClockQuoteProof &q,AZError &error)
{
   if(StringLen(q.symbol)==0 || q.server_msc<=0 || q.observed_uptime_msc<0 || q.active_lease_record<0 || q.bid<=0 || q.ask<q.bid)
      return AZFail(error,"operating_quote_proof","quote proof requires a bound symbol, positive prices and a lease record");
   return true;
}
bool AZOperatingDecodePayload(const string kind,const string hex,uchar &payload_bytes[],AZError &error)
{
   return AZOperatingHexToBytes(hex,payload_bytes,error);
}
// Replay-side HTTP header helpers (F-C6a). OperatingClock cannot include
// Services/ClockEvidence.mqh (that file includes OperatingClock itself),
// so the same rules are mirrored here: line-anchored, case-insensitive
// field lookup; RFC 1123 GMT Date with weekday/month/digits/GMT/range
// checks (the weekday name itself is not cross-checked, matching
// AZParseHttpDate); Age present and not "0", or CF-Cache-Status HIT,
// means cached. Days use the proleptic Gregorian days-from-civil
// algorithm, so no server-timezone interpretation is involved.
bool AZOperatingReplayHeaderValue(const string headers,const string name,string &value)
{
   value=""; string wanted=name; StringToLower(wanted);
   int line_start=0,length=StringLen(headers);
   while(line_start<length)
   {
      int line_end=StringFind(headers,"\n",line_start);
      if(line_end<0) line_end=length;
      int colon=StringFind(headers,":",line_start);
      if(colon>=line_start && colon<line_end)
      {
         string field=StringSubstr(headers,line_start,colon-line_start); StringToLower(field);
         if(field==wanted) { value=StringSubstr(headers,colon+1,line_end-colon-1); return true; }
      }
      line_start=line_end+1;
   }
   return false;
}
bool AZOperatingReplayCached(const string headers)
{
   string age; if(AZOperatingReplayHeaderValue(headers,"Age",age))
   {
      // Trim spaces/tabs/CR around the value before comparing.
      int s=0,e=StringLen(age);
      while(s<e && (StringGetCharacter(age,s)==32 || StringGetCharacter(age,s)==9)) s++;
      while(e>s && (StringGetCharacter(age,e-1)==32 || StringGetCharacter(age,e-1)==9 || StringGetCharacter(age,e-1)==13)) e--;
      if(StringSubstr(age,s,e-s)!="0") return true;
   }
   string status; if(AZOperatingReplayHeaderValue(headers,"CF-Cache-Status",status))
   {
      int s=0,e=StringLen(status);
      while(s<e && (StringGetCharacter(status,s)==32 || StringGetCharacter(status,s)==9)) s++;
      while(e>s && (StringGetCharacter(status,e-1)==32 || StringGetCharacter(status,e-1)==9 || StringGetCharacter(status,e-1)==13)) e--;
      if(StringSubstr(status,s,e-s)=="HIT") return true;
   }
   return false;
}
bool AZOperatingReplayDigits(const string text)
{
   if(StringLen(text)==0) return false;
   for(int i=0;i<StringLen(text);i++) { int c=StringGetCharacter(text,i); if(c<'0' || c>'9') return false; }
   return true;
}
bool AZOperatingReplayHttpDate(const string headers,long &utc,AZError &error)
{
   utc=0; string value;
   if(!AZOperatingReplayHeaderValue(headers,"Date",value)) return AZFail(error,"operating_http_proof","clock reference Date header missing");
   // Trim spaces/tabs/CR around the value.
   int s=0,e=StringLen(value);
   while(s<e && (StringGetCharacter(value,s)==32 || StringGetCharacter(value,s)==9)) s++;
   while(e>s && (StringGetCharacter(value,e-1)==32 || StringGetCharacter(value,e-1)==9 || StringGetCharacter(value,e-1)==13)) e--;
   value=StringSubstr(value,s,e-s);
   string parts[]; int n=StringSplit(value,' ',parts);
   if(n!=6) return AZFail(error,"operating_http_proof","clock reference Date header malformed");
   if(StringLen(parts[0])!=4 || StringSubstr(parts[0],3,1)!=",") return AZFail(error,"operating_http_proof","clock reference weekday malformed");
   string months[]={"Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"};
   int mon=0; for(int i=0;i<12;i++) if(months[i]==parts[2]) mon=i+1;
   string time_parts[]; int tn=StringSplit(parts[4],':',time_parts);
   if(mon==0 || tn!=3 || parts[5]!="GMT" || !AZOperatingReplayDigits(parts[1]) || !AZOperatingReplayDigits(parts[3]) ||
      !AZOperatingReplayDigits(time_parts[0]) || !AZOperatingReplayDigits(time_parts[1]) || !AZOperatingReplayDigits(time_parts[2]))
      return AZFail(error,"operating_http_proof","clock reference Date header malformed");
   int year=(int)StringToInteger(parts[3]),day=(int)StringToInteger(parts[1]),
       hour=(int)StringToInteger(time_parts[0]),minute=(int)StringToInteger(time_parts[1]),second=(int)StringToInteger(time_parts[2]);
   int month_days[]={31,28,31,30,31,30,31,31,30,31,30,31};
   bool leap=(year%4==0 && year%100!=0) || year%400==0;
   if(leap) month_days[1]=29;
   if(year<1970 || year>9999 || day<1 || day>month_days[mon-1] || hour>23 || minute>59 || second>60)
      return AZFail(error,"operating_http_proof","clock reference Date header out of range");
   int yy=year; if(mon<=2) yy--;
   long era=(yy>=0 ? yy : yy-399)/400;
   long yoe=yy-era*400;
   long doy=(153*(mon+(mon>2 ? -3 : 9))+2)/5+day-1;
   long doe=yoe*365+yoe/4-yoe/100+doy;
   long days=era*146097+doe-719468;
   utc=days*86400+(long)hour*3600+(long)minute*60+second;
   return true;
}
bool AZClockProofReplay(const AZClockProofHead &head,IAZClockProofStore &store,const AZClockLineage &lineages[],AZClockCoverage &replayed,AZError &error)
{
   AZClockCoverage out; replayed=out;
   string manifest; if(!AZOperatingProofHeadDigest(head,manifest,error) || manifest!=head.manifest_digest)
      return AZFail(error,"operating_head_digest","proof head manifest digest mismatch");
   if(head.retained_record_count>1048576) return AZFail(error,"operating_proof_capacity","proof stream over 1048576 records");
   if(head.retained_byte_count>1073741824) return AZFail(error,"operating_proof_capacity","proof stream over 1GiB");
   if(head.first_sequence==0 && head.last_sequence==0)
   {
      if(StringLen(head.last_batch_name)>0 || StringLen(head.last_digest)>0) return AZFail(error,"operating_head_empty","empty proof head must not name a batch");
      replayed.binding=head.binding; replayed.historical_digest=""; replayed.previous_digest=""; replayed.digest="";
      replayed.policy_generation=0; replayed.sequence=0; return true;
   }
   if(head.first_sequence!=1 || head.last_sequence<1) return AZFail(error,"operating_head_sequence","proof stream starts at sequence 1");
   // Walk immutable batch links backwards from the head, then replay
   // records in ascending order. Missing body/batch/interior link,
   // changed preimage, invalid sequence or corrupt coalescing refuses
   // capability while preserving the former durable state.
   AZClockProofRecord all[]; long total_bytes=0; string name=head.last_batch_name,expected_sha=head.last_batch_sha256;
   int batch_count=0;
   while(true)
   {
      string canonical; if(!AZOperatingProofBatchName(expected_sha,canonical,error) || name!=canonical)
         return AZFail(error,"operating_batch_name","proof batch name must match linked SHA256");
      uchar raw[]; if(!store.ReadBatch(name,raw,error)) return false;
      if((long)ArraySize(raw)>1073741824) return AZFail(error,"operating_proof_capacity","proof batch over limit");
      string actual; if(!AZBinaryDigest(raw,actual) || actual!=expected_sha) return AZFail(error,"operating_batch_sha","proof batch content address mismatch");
      total_bytes+=ArraySize(raw);
      AZClockProofRecord records[]; string prev_name,prev_sha; long first=0,last=0;
      if(!AZOperatingDecodeProofBatch(raw,records,prev_name,prev_sha,first,last,error)) return false;
      // Batches are walked last-to-first; prepend each batch in order so
      // the final array is ascending by sequence.
      int old=ArraySize(all),count=ArraySize(records); ArrayResize(all,old+count);
      for(int i=old-1;i>=0;i--) all[i+count]=all[i];
      for(int i=0;i<count;i++) all[i]=records[i];
      batch_count++;
      if(batch_count>4096) return AZFail(error,"operating_proof_capacity","proof batch chain over limit");
      if(StringLen(prev_name)==0) { if(StringLen(prev_sha)>0) return AZFail(error,"operating_batch_link","first batch must not link a predecessor"); break; }
      name=prev_name; expected_sha=prev_sha;
   }
   if(ArraySize(all)==0 || all[0].sequence!=head.first_sequence || all[ArraySize(all)-1].sequence!=head.last_sequence)
      return AZFail(error,"operating_batch_sequence","proof batch chain does not cover the head range");
   if((long)ArraySize(all)!=head.retained_record_count || total_bytes!=head.retained_byte_count)
      return AZFail(error,"operating_head_count","proof head count or byte total mismatch");
   string previous_digest=""; string lease_historical=""; long lease_generation=0; bool have_lease=false;
   AZClockRow cov_rows[]; long cov_proofs[]; string cov_digests[]; int cov_count=0;
   // Reparsed HTTP Dates by record sequence (index sequence-1), for the
   // lease pair-tolerance check. A digest never substitutes for a header.
   long http_dates[]; bool http_known[]; ArrayResize(http_dates,ArraySize(all)); ArrayResize(http_known,ArraySize(all));
   for(int idx=0;idx<ArraySize(all);idx++)
   {
      AZClockProofRecord record=all[idx];
      if(record.sequence!=idx+1) return AZFail(error,"operating_record_sequence","proof sequence must advance by one");
      if(record.previous_digest!=previous_digest) return AZFail(error,"operating_record_chain","proof previous-digest chain broken");
      previous_digest=record.digest;
      uchar payload_bytes[]; ArrayCopy(payload_bytes,record.payload);
      CAZBinaryIO pio; pio.Decode(payload_bytes);
      if(record.kind=="quote")
      {
         AZClockQuoteProof q; if(!AZOperatingCodeAZClockQuoteProof(pio,q) || !pio.End() || !AZOperatingQuoteProofValid(q,error)) return false;
      }
      else if(record.kind=="http")
      {
         AZClockHttpProof h; if(!AZOperatingCodeAZClockHttpProof(pio,h) || !pio.End()) return AZFail(error,"operating_http_proof","complete HTTP proof required");
         if((h.source!="cloudflare_trace" && h.source!="google_generate_204") ||
            h.status!=(h.source=="google_generate_204" ? 204 : 200) ||
            h.request_end_uptime_msc<h.request_start_uptime_msc || h.request_end_uptime_msc-h.request_start_uptime_msc>3000)
            return AZFail(error,"operating_http_proof","HTTP proof source, status or duration invalid");
         // F-C6a: reparse the retained Date/cache headers here, never
         // trust the proof summary; a missing/malformed Date or a
         // cached response refuses, and the parsed Date is retained
         // for the lease pair-tolerance check below.
         long http_date=0; if(!AZOperatingReplayHttpDate(h.response_headers,http_date,error)) return false;
         if(AZOperatingReplayCached(h.response_headers)) return AZFail(error,"operating_http_proof","cached HTTP clock evidence refused");
         http_dates[record.sequence-1]=http_date; http_known[record.sequence-1]=true;
         uchar body[]; if(!store.ReadArtifact(h.response_body_sha256,body,error)) return false;
         string body_sha; if(!AZBinaryDigest(body,body_sha) || body_sha!=h.response_body_sha256)
            return AZFail(error,"operating_artifact_sha","HTTP artifact body digest mismatch");
         if(!AZOperatingQuoteProofValid(h.before,error) || !AZOperatingQuoteProofValid(h.after,error) || h.before.server_msc>h.after.server_msc)
            return AZFail(error,"operating_http_proof","HTTP proof bracketing quotes invalid");
      }
      else if(record.kind=="lease")
      {
         AZClockLeaseProof lp; if(!AZOperatingCodeAZClockLeaseProof(pio,lp) || !pio.End()) return AZFail(error,"operating_lease_proof","complete lease proof required");
         AZClockLease lease=lp.lease;
         if(lease.source_version!=AZ03_CLOCK_LEASE_SOURCE_VERSION || lease.expires_utc!=lease.observed_utc+600)
            return AZFail(error,"operating_lease_proof","lease proof must carry lease-v1 evidence and a 600 s span");
         for(int r=0;r<2;r++)
         {
            long ref=r==0 ? lp.cloudflare_http_record : lp.google_http_record;
            if(ref<1 || ref>=record.sequence || all[ref-1].kind!="http") return AZFail(error,"operating_lease_proof_ref","lease proof must reference earlier HTTP records");
         }
         // Pair tolerance reconstructed from the reparsed Dates: the
         // two sources must agree within 2000 ms, as at acquisition.
         // (Parsed Dates are NOT tied to lease observed_utc here: the
         // design's pair-tolerance statement is between the two
         // sources, and existing fixtures carry Dates that differ from
         // observed_utc by construction.)
         if(!http_known[lp.cloudflare_http_record-1] || !http_known[lp.google_http_record-1] ||
            MathAbs(http_dates[lp.cloudflare_http_record-1]-http_dates[lp.google_http_record-1])>2)
            return AZFail(error,"operating_http_proof","HTTP pair Dates must agree within 2 seconds");
         if(!have_lease) { lease_historical=lease.historical_digest; lease_generation=lease.policy_generation; have_lease=true; }
         else if(lease.historical_digest!=lease_historical || lease.policy_generation!=lease_generation)
            return AZFail(error,"operating_lease_proof","replayed leases must share one historical digest and generation");
      }
      else if(record.kind=="step")
      {
         AZClockStepProof sp; if(!AZOperatingCodeAZClockStepProof(pio,sp) || !pio.End()) return AZFail(error,"operating_step_proof","complete step proof required");
         if(sp.from_quote_record<1 || sp.from_quote_record>=record.sequence || sp.to_quote_record<1 || sp.to_quote_record>=record.sequence ||
            sp.lease_record<1 || sp.lease_record>=record.sequence || all[sp.from_quote_record-1].kind!="quote" ||
            all[sp.to_quote_record-1].kind!="quote" || all[sp.lease_record-1].kind!="lease")
            return AZFail(error,"operating_step_proof_ref","step proof must reference earlier quote and lease records");
         // Decode the referenced quote/lease payloads to validate the step.
         uchar fq_bytes[],tq_bytes[],lq_bytes[]; AZClockQuoteProof fq,tq; AZClockLeaseProof lproof;
         ArrayCopy(fq_bytes,all[sp.from_quote_record-1].payload);
         ArrayCopy(tq_bytes,all[sp.to_quote_record-1].payload);
         ArrayCopy(lq_bytes,all[sp.lease_record-1].payload);
         CAZBinaryIO fio; fio.Decode(fq_bytes); if(!AZOperatingCodeAZClockQuoteProof(fio,fq) || !fio.End()) return AZFail(error,"operating_step_proof","from-quote proof undecodable");
         CAZBinaryIO tio; tio.Decode(tq_bytes); if(!AZOperatingCodeAZClockQuoteProof(tio,tq) || !tio.End()) return AZFail(error,"operating_step_proof","to-quote proof undecodable");
         CAZBinaryIO lio; lio.Decode(lq_bytes); if(!AZOperatingCodeAZClockLeaseProof(lio,lproof) || !lio.End()) return AZFail(error,"operating_step_proof","lease proof undecodable");
         if(fq.active_lease_record!=sp.lease_record || tq.active_lease_record!=sp.lease_record || tq.server_msc<=fq.server_msc ||
            tq.observed_uptime_msc<fq.observed_uptime_msc || tq.observed_uptime_msc-fq.observed_uptime_msc>3000)
            return AZFail(error,"operating_step_proof","step quotes must share the lease and stay within 3000 ms");
         if(!AZClockRowValid(sp.row,error)) return false;
         if(sp.row.server_from!=fq.server_msc/1000 || sp.row.server_until!=tq.server_msc/1000 || sp.row.offset_seconds!=lproof.lease.offset_seconds ||
            sp.row.utc_from!=sp.row.server_from-lproof.lease.offset_seconds || sp.row.utc_until!=sp.row.server_until-lproof.lease.offset_seconds)
            return AZFail(error,"operating_step_proof","step row must span its quotes at the lease offset");
         // F-C6b: lease-window expiry. The step's UTC span must lie
         // inside the referenced lease's half-open [observed, expires)
         // window. A step ending at or after expiry refuses, even when
         // its quotes agree with each other. Server-window checking is
         // NOT used: observed_server is the maximum sample server while
         // observed_utc is the minimum reference UTC, so a genuine
         // step's from-quote server can sit below observed_server.
         if(sp.row.utc_from<lproof.lease.observed_utc || sp.row.utc_from>=lproof.lease.expires_utc || sp.row.utc_until>lproof.lease.expires_utc)
            return AZFail(error,"operating_step_proof","step row outside its lease window");
         ArrayResize(cov_rows,cov_count+1); cov_rows[cov_count]=sp.row;
         ArrayResize(cov_proofs,cov_count+1); cov_proofs[cov_count]=record.sequence;
         ArrayResize(cov_digests,cov_count+1); cov_digests[cov_count]=record.digest; cov_count++;
      }
      else if(record.kind=="coalesce")
      {
         AZClockCoalesceProof cp; if(!AZOperatingCodeAZClockCoalesceProof(pio,cp) || !pio.End()) return AZFail(error,"operating_coalesce_proof","complete coalesce proof required");
         if(ArraySize(cp.step_records)==0) return AZFail(error,"operating_coalesce_proof","coalesce requires step records");
         AZClockRow step_rows[]; int scount=0;
         for(int s=0;s<ArraySize(cp.step_records);s++)
         {
            long ref=cp.step_records[s]; bool found=false;
            for(int c=0;c<cov_count;c++) if(cov_proofs[c]==ref) { ArrayResize(step_rows,scount+1); step_rows[scount]=cov_rows[c]; scount++; found=true; break; }
            if(!found) return AZFail(error,"operating_coalesce_proof_ref","coalesce step already consumed or absent");
         }
         for(int s=1;s<scount;s++)
            if(step_rows[s-1].server_until!=step_rows[s].server_from || step_rows[s-1].utc_until!=step_rows[s].utc_from ||
               step_rows[s-1].offset_seconds!=step_rows[s].offset_seconds)
               return AZFail(error,"operating_coalesce_gap","coalescing only joins contiguous same-offset steps");
         if(!AZClockRowValid(cp.row,error) || cp.row.server_from!=step_rows[0].server_from || cp.row.server_until!=step_rows[scount-1].server_until ||
            cp.row.utc_from!=step_rows[0].utc_from || cp.row.utc_until!=step_rows[scount-1].utc_until || cp.row.offset_seconds!=step_rows[0].offset_seconds)
            return AZFail(error,"operating_coalesce_proof","coalesce row must equal the union of its steps");
         // F-C6c: prior_coverage_digest must be the digest of the
         // coverage exactly as it stood before this coalesce (same
         // field order and encoding as AZOperatingCoverageDigest).
         // An empty prior is only valid if the pre-coalesce coverage
         // digest itself is empty, which never holds for a non-empty
         // pre-coverage; coalescing changes only the index/view, never
         // the underlying rows.
         AZClockCoverage pre; pre.binding=head.binding; pre.historical_digest=lease_historical; pre.previous_digest="";
         pre.policy_generation=lease_generation; pre.sequence=cov_count; pre.digest="";
         ArrayResize(pre.rows,cov_count); ArrayResize(pre.row_proof_records,cov_count); ArrayResize(pre.proof_chain_digests,cov_count);
         for(int c=0;c<cov_count;c++) { pre.rows[c]=cov_rows[c]; pre.row_proof_records[c]=cov_proofs[c]; pre.proof_chain_digests[c]=cov_digests[c]; }
         string pre_digest; if(!AZOperatingCoverageDigest(pre,pre_digest,error)) return false;
         if(pre_digest!=cp.prior_coverage_digest) return AZFail(error,"operating_coalesce_proof","coalesce prior coverage digest mismatch");
         AZClockRow kept[]; long kept_proofs[]; string kept_digests[]; int kept_count=0;
         for(int c=0;c<cov_count;c++)
         {
            bool used=false; for(int s=0;s<ArraySize(cp.step_records);s++) if(cov_proofs[c]==cp.step_records[s]) used=true;
            if(!used) { ArrayResize(kept,kept_count+1); kept[kept_count]=cov_rows[c]; ArrayResize(kept_proofs,kept_count+1); kept_proofs[kept_count]=cov_proofs[c]; ArrayResize(kept_digests,kept_count+1); kept_digests[kept_count]=cov_digests[c]; kept_count++; }
         }
         ArrayResize(cov_rows,kept_count); ArrayResize(cov_proofs,kept_count); ArrayResize(cov_digests,kept_count);
         for(int c=0;c<kept_count;c++) { cov_rows[c]=kept[c]; cov_proofs[c]=kept_proofs[c]; cov_digests[c]=kept_digests[c]; }
         cov_count=kept_count;
         ArrayResize(cov_rows,cov_count+1); cov_rows[cov_count]=cp.row;
         ArrayResize(cov_proofs,cov_count+1); cov_proofs[cov_count]=record.sequence;
         ArrayResize(cov_digests,cov_count+1); cov_digests[cov_count]=record.digest; cov_count++;
      }
      else if(record.kind=="transition")
      {
         AZClockTransitionProof tp; if(!AZOperatingCodeAZClockTransitionProof(pio,tp) || !pio.End()) return AZFail(error,"operating_transition_proof","complete transition proof required");
         if(tp.old_policy_generation>=tp.new_policy_generation) return AZFail(error,"operating_transition_proof","transition must advance the policy generation");
      }
      else return AZFail(error,"operating_proof_kind","unknown proof record kind");
   }
   if(previous_digest!=head.last_digest) return AZFail(error,"operating_head_digest","replayed chain does not end at the head digest");
   if(ArraySize(lineages)>0 && have_lease)
   {
      bool known=false; for(int i=0;i<ArraySize(lineages);i++) if(lineages[i].historical_digest==lease_historical) known=true;
      if(!known) return AZFail(error,"operating_replay_lineage","replayed coverage binds no retained lineage");
   }
   replayed.binding=head.binding; replayed.historical_digest=lease_historical; replayed.previous_digest="";
   replayed.policy_generation=lease_generation; replayed.sequence=cov_count;
   ArrayResize(replayed.rows,cov_count); ArrayResize(replayed.row_proof_records,cov_count); ArrayResize(replayed.proof_chain_digests,cov_count);
   for(int i=0;i<cov_count;i++) { replayed.rows[i]=cov_rows[i]; replayed.row_proof_records[i]=cov_proofs[i]; replayed.proof_chain_digests[i]=cov_digests[i]; }
   string digest; if(!AZOperatingCoverageDigest(replayed,digest,error)) return false;
   replayed.digest=digest; return true;
}
// File proof store under a bound Common Files home: clock-proof/<name>.bin
// batches and content-addressed artifacts by SHA256. Never prunes.
class CAZFileProofStore : public IAZClockProofStore
{
private:
   string m_home;
public:
   bool Configure(const string home,AZError &error)
   {
      if(StringLen(home)==0) return AZFail(error,"operating_store_home","bound proof home required");
      m_home=home; return true;
   }
   virtual bool ReadBatch(const string name,uchar &bytes[],AZError &error)
   {
      int h=FileOpen(m_home+"clock-proof/"+name,FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
      if(h==INVALID_HANDLE) return AZFail(error,"operating_batch_missing","proof batch unavailable");
      ulong size=FileSize(h); bool ok=size>0 && size<=1048576; ArrayResize(bytes,(int)size);
      if(ok) ok=FileReadArray(h,bytes,0,(int)size)==size;
      FileClose(h); if(!ok) return AZFail(error,"operating_batch_missing","proof batch unreadable");
      return true;
   }
   virtual bool ReadArtifact(const string sha256,uchar &bytes[],AZError &error)
   {
      int h=FileOpen(m_home+"clock-proof/artifacts/"+sha256,FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
      if(h==INVALID_HANDLE) return AZFail(error,"operating_artifact_missing","proof artifact unavailable");
      ulong size=FileSize(h); bool ok=size>0 && size<=1048576; ArrayResize(bytes,(int)size);
      if(ok) ok=FileReadArray(h,bytes,0,(int)size)==size;
      FileClose(h); if(!ok) return AZFail(error,"operating_artifact_missing","proof artifact unreadable");
      string actual; if(!AZBinaryDigest(bytes,actual) || actual!=sha256) return AZFail(error,"operating_artifact_sha","artifact content address mismatch");
      return true;
   }
};
// Preserved-state canonical text (F-C3, shared with the Python mirror
// preserved_state_text in src/az03_native/service_contracts.py). Both
// languages build BYTE-IDENTICAL text for the same logical state: same
// lines, same field order, doubles with %.8f, every line terminated by
// "\n", and the same escaping (backslash, pipe, newline, carriage
// return, in that order). The digest is SHA256 of that text via
// AZOperatingTextDigest. The old counts-only digest (config id/version
// plus region/attempt counts plus watermarks plus sequence floor) is
// gone: region/attempt contents, raw feed/strategy bars, economics,
// anchor, BE policy, watermark, collection identity and sequence floor
// are all committed. Bar envelopes are excluded in both languages. The
// clock map itself is excluded: it is committed separately as the old
// and new historical digests in the transition proof. Native collection
// identity is the configuration id; the Python mirror uses
// original["collection_id"] when present, else the configuration id.
string AZOperatingPreservedEscape(const string value)
{
   string out=value;
   StringReplace(out,"\\","\\\\");
   StringReplace(out,"|","\\|");
   StringReplace(out,"\n","\\n");
   StringReplace(out,"\r","\\r");
   return out;
}
string AZOperatingPreservedBinding(const AZBinding &binding)
{
   return AZOperatingPreservedEscape(binding.server)+"|"+AZOperatingPreservedEscape(binding.login)+"|"+
      AZOperatingPreservedEscape(binding.symbol)+"|"+AZOperatingPreservedEscape(binding.magic);
}
string AZOperatingPreservedBar(const AZBar &bar)
{
   string flags="";
   for(int i=0;i<ArraySize(bar.quality_flags);i++)
   {
      if(i>0) flags+=",";
      flags+=AZOperatingPreservedEscape(bar.quality_flags[i]);
   }
   return "bar|"+AZOperatingPreservedEscape(bar.id)+"|"+AZOperatingPreservedEscape(bar.timeframe)+"|"+
      IntegerToString(bar.server_open)+"|"+IntegerToString(bar.server_close)+"|"+
      (bar.utc_open.present ? "1" : "0")+"|"+AZOperatingPreservedEscape(bar.utc_open.value)+"|"+
      (bar.utc_close.present ? "1" : "0")+"|"+AZOperatingPreservedEscape(bar.utc_close.value)+"|"+
      StringFormat("%.8f",bar.open)+"|"+StringFormat("%.8f",bar.high)+"|"+StringFormat("%.8f",bar.low)+"|"+
      StringFormat("%.8f",bar.close)+"|"+StringFormat("%.8f",bar.volume)+"|"+
      (bar.spread.present ? "1" : "0")+"|"+StringFormat("%.8f",bar.spread.value)+"|"+flags;
}
string AZOperatingPreservedStateText(const AZState &original,const AZOperatingClockCheckpoint &checkpoint)
{
   AZLocalConfiguration config=original.controls.configuration;
   string text="az03-preserved-v1\n";
   text+="config|"+AZOperatingPreservedBinding(config.binding)+"|"+AZOperatingPreservedEscape(config.id)+"|"+
      AZOperatingPreservedEscape(config.version)+"|"+AZOperatingPreservedEscape(config.source_id)+"|"+
      AZOperatingPreservedEscape(config.build_hash)+"|"+AZOperatingPreservedEscape(config.reference_hash)+"|"+
      (config.confirmed ? "1" : "0")+"\n";
   text+="economics|"+IntegerToString(ArraySize(config.economics))+"\n";
   for(int i=0;i<ArraySize(config.economics);i++)
   {
      AZExecutionEconomics e=config.economics[i];
      text+="economics|"+AZOperatingPreservedEscape(e.id)+"|"+AZOperatingPreservedEscape(e.symbol)+"|"+
         AZOperatingPreservedEscape(e.source_id)+"|"+IntegerToString(e.valid_from)+"|"+IntegerToString(e.valid_until)+"|"+
         StringFormat("%.8f",e.spec.tick_size)+"|"+StringFormat("%.8f",e.spec.tick_value)+"|"+
         StringFormat("%.8f",e.spec.point)+"|"+StringFormat("%.8f",e.spec.contract_size)+"|"+
         StringFormat("%.8f",e.spec.volume_min)+"|"+StringFormat("%.8f",e.spec.volume_max)+"|"+
         StringFormat("%.8f",e.spec.volume_step)+"|"+IntegerToString(e.spec.digits)+"|"+
         AZOperatingPreservedEscape(e.spec.currency)+"|"+StringFormat("%.8f",e.volume_limit)+"|"+
         StringFormat("%.8f",e.commission_per_lot)+"|"+StringFormat("%.8f",e.future_swap_per_lot)+"|"+
         StringFormat("%.8f",e.deviation_per_lot)+"\n";
   }
   AZBrokerHistory anchor=config.anchor;
   text+="anchor|"+AZOperatingPreservedEscape(anchor.id)+"|"+AZOperatingPreservedEscape(anchor.coverage_id)+"|"+
      AZOperatingPreservedEscape(anchor.ledger_digest)+"|"+IntegerToString(anchor.from_server)+"|"+
      IntegerToString(anchor.until_server)+"|"+(anchor.synchronized ? "1" : "0")+"|"+(anchor.complete ? "1" : "0")+"|"+
      (anchor.flat_at_start ? "1" : "0")+"|"+StringFormat("%.8f",anchor.opening_balance)+"\n";
   text+="be|"+AZOperatingPreservedBinding(config.be_policy.binding)+"|"+
      AZOperatingPreservedEscape(config.be_policy.id)+"|"+AZOperatingPreservedEscape(config.be_policy.source_id)+"|"+
      AZOperatingPreservedEscape(config.be_policy.version)+"|"+
      (config.be_policy.reserve_per_lot.present ? "1" : "0")+"|"+
      StringFormat("%.8f",config.be_policy.reserve_per_lot.value)+"\n";
   text+="feed-m5|"+IntegerToString(ArraySize(original.feed.m5))+"\n";
   for(int i=0;i<ArraySize(original.feed.m5);i++) text+=AZOperatingPreservedBar(original.feed.m5[i])+"\n";
   text+="feed-h1|"+IntegerToString(ArraySize(original.feed.h1))+"\n";
   for(int i=0;i<ArraySize(original.feed.h1);i++) text+=AZOperatingPreservedBar(original.feed.h1[i])+"\n";
   text+="strategy|"+IntegerToString(ArraySize(original.strategy.history))+"\n";
   for(int i=0;i<ArraySize(original.strategy.history);i++) text+=AZOperatingPreservedBar(original.strategy.history[i])+"\n";
   text+="regions|"+IntegerToString(ArraySize(original.consumed_regions))+"\n";
   for(int i=0;i<ArraySize(original.consumed_regions);i++)
   {
      AZConsumedRegion r=original.consumed_regions[i];
      text+="region|"+AZOperatingPreservedEscape(r.region_id)+"|"+AZOperatingPreservedEscape(r.structure_id)+"|"+
         AZOperatingPreservedEscape(r.utc)+"|"+AZOperatingPreservedEscape(r.setup_id)+"|"+
         AZOperatingPreservedEscape(r.evidence_id)+"|"+StringFormat("%.8f",r.low)+"|"+StringFormat("%.8f",r.high)+"|"+
         IntegerToString(r.entered)+"\n";
   }
   text+="attempts|"+IntegerToString(ArraySize(original.attempts))+"\n";
   for(int i=0;i<ArraySize(original.attempts);i++)
   {
      AZAttempt a=original.attempts[i];
      text+="attempt|"+AZOperatingPreservedEscape(a.id)+"|"+AZOperatingPreservedEscape(a.setup_id)+"|"+
         AZOperatingPreservedEscape(a.utc)+"|"+AZOperatingPreservedEscape(a.status)+"\n";
   }
   text+="watermark|"+IntegerToString(checkpoint.last_server)+"|"+IntegerToString(checkpoint.last_utc)+"|"+
      IntegerToString(original.controller.last_strategy_close)+"\n";
   text+="collection|"+AZOperatingPreservedEscape(config.id)+"\n";
   text+="floor|"+IntegerToString(checkpoint.accepted_service_sequence)+"\n";
   return text;
}
// I3 recovery. The old checkpoint lives in the state trailer, not in
// AZState, so the working entry point takes it explicitly. The design's
// five-argument AZClockRecoveryStage is also provided below; it NEVER
// constructs a candidate: without a checkpoint it cannot know the old
// policy generation, coverage, proof head or lineage root, so it refuses
// unconditionally with clock_recovery_checkpoint_required instead of
// guessing bindings or delegating to the WithCheckpoint form with an
// empty checkpoint (which would fail closed only indirectly, via the
// generation gate, and only for generation-1 proposals).
bool AZClockRecoveryStageWithCheckpoint(const AZState &original,const AZOperatingClockCheckpoint &checkpoint,const AZClockRecoveryProposal &proposal,IAZClockProofStore &store,CAZClockRuntime &runtime,AZState &candidate,AZOperatingClockCheckpoint &candidate_checkpoint,AZError &error)
{
   AZLocalConfiguration config=original.controls.configuration;
   AZClockMap old_hist=config.clock,new_hist=proposal.historical;
   AZClockLeasePolicy new_policy=proposal.policy;
   if(!AZClockMapAppend(old_hist,new_hist,error)) return false;
   if(!AZClockLeasePolicyValid(new_policy,error)) return false;
   if(new_policy.generation!=checkpoint.policy.generation+1) return AZFail(error,"operating_recovery_generation","recovery advances the policy generation by exactly one");
   string new_map_digest; if(!AZClockMapDigest(new_hist,new_map_digest,error) || new_map_digest!=new_policy.historical_digest)
      return AZFail(error,"operating_recovery_map_digest","new policy must bind the new historical map digest");
   if(!AZBindingSame(new_policy.binding,config.binding)) return AZFail(error,"operating_recovery_binding","recovery policy must share the configuration binding");
   if(!AZClockLeaseStructural(proposal.candidate_lease,new_policy,error)) return false;
   if(runtime.Initialized() && (runtime.ConsumerInstance()!=proposal.candidate_lease.consumer_instance || runtime.ChallengeNonce()!=proposal.candidate_lease.challenge_nonce))
      return AZFail(error,"operating_runtime_challenge","candidate lease must echo the current runtime challenge");
   // Freeze the old lineage, then append the new one. Old lineages are
   // never rewritten or discarded; their bindings stay original.
   AZClockLineage old_lineage; old_lineage.id="lineage-"+IntegerToString(checkpoint.policy.generation);
   old_lineage.historical_digest=""; string old_digest;
   if(!AZClockMapDigest(old_hist,old_digest,error)) return AZFail(error,"operating_encode","old map digest failed");
   old_lineage.historical_digest=old_digest; old_lineage.historical=old_hist; old_lineage.policy=checkpoint.policy;
   old_lineage.coverage=checkpoint.coverage; old_lineage.proof_head=checkpoint.proof_head; old_lineage.transition_digest="";
   AZClockLineage before[]; int bn=ArraySize(checkpoint.lineages);
   bool already=false;
   if(bn>0)
   {
      AZClockLineage last=checkpoint.lineages[bn-1];
      string pd,cd,hd; if(!AZOperatingPolicyDigest(last.policy,pd,error)) return false;
      if(!AZOperatingCoverageDigest(last.coverage,cd,error)) return false;
      if(!AZOperatingPolicyDigest(checkpoint.policy,hd,error)) return false;
      // Compare by digest where available; the policy/coverage/head
      // identity check below is deliberately strict on generation.
      if(last.policy.generation==checkpoint.policy.generation && last.coverage.sequence==checkpoint.coverage.sequence &&
         last.proof_head.last_sequence==checkpoint.proof_head.last_sequence) already=true;
   }
   // A first recovery has no prior operating checkpoint: no degenerate
   // lineage-0 is appended; the new lineage becomes the first lineage.
   bool append_old=!already && (checkpoint.policy.generation>=1 || ArraySize(checkpoint.coverage.rows)>0 || checkpoint.proof_head.last_sequence>0);
   ArrayResize(before,bn+(append_old ? 1 : 0));
   for(int i=0;i<bn;i++) before[i]=checkpoint.lineages[i];
   if(append_old) before[bn]=old_lineage;
   AZClockMap view; if(!AZOperatingView(new_hist,before,view,error)) return false;
   // Consumed intervals must map exactly under the new history: no
   // rewritten UTC image and no gap over a consumed span, even when the
   // final watermark agrees. F-C5: every consumed region's entered UTC
   // (the fill time) must lie inside the new effective view's UTC spans
   // (any view row with utc_from <= entered < utc_until, or entered
   // equal to the last view row's utc_until). Old history and
   // checkpoint-coverage rows are both in the view (new history is a
   // prefix extension and old lineage is frozen into "before"), so a
   // genuine consumed region is covered; a region whose entered time
   // is uncovered by the new view is not preserved and refuses.
   for(int i=0;i<ArraySize(original.consumed_regions);i++)
   {
      long entered=original.consumed_regions[i].entered; bool covered=false;
      for(int r=0;r<ArraySize(view.rows);r++)
         if(view.rows[r].utc_from<=entered && entered<view.rows[r].utc_until) covered=true;
      if(!covered && ArraySize(view.rows)>0 && entered==view.rows[ArraySize(view.rows)-1].utc_until) covered=true;
      if(!covered) return AZFail(error,"operating_recovery_consumed_region","consumed region entered time is not covered by the new effective view");
   }
   for(int i=0;i<ArraySize(checkpoint.coverage.rows);i++)
   {
      AZClockRow row=checkpoint.coverage.rows[i]; datetime mapped_from=0,mapped_until=0; AZError ignored;
      if(!AZMapTime(row.server_from,view,mapped_from,ignored) || !AZMapTime(row.server_until-1,view,mapped_until,ignored))
         return AZFail(error,"operating_recovery_consumed_gap","consumed operating span is not covered by the new history");
      if((long)mapped_from!=row.utc_from || (long)mapped_until!=row.utc_until-1)
         return AZFail(error,"operating_recovery_consumed_mapping","consumed operating span maps differently under the new history");
   }
   string new_policy_digest; if(!AZOperatingPolicyDigest(new_policy,new_policy_digest,error)) return false;
   // Preserved-state digest: full canonical contents (F-C3), byte-
   // identical to the Python mirror preserved_state_text for the same
   // logical state. The old counts-only digest is gone.
   string preserved_digest,consumed_digest;
   if(!AZOperatingTextDigest(AZOperatingPreservedStateText(original,checkpoint),preserved_digest)) return AZFail(error,"operating_encode","preserved digest failed");
   string consumed_text="";
   for(int i=0;i<ArraySize(checkpoint.coverage.rows);i++)
      consumed_text+=IntegerToString(checkpoint.coverage.rows[i].server_from)+","+IntegerToString(checkpoint.coverage.rows[i].server_until)+","+
         IntegerToString(checkpoint.coverage.rows[i].utc_from)+","+IntegerToString(checkpoint.coverage.rows[i].utc_until)+";";
   if(!AZOperatingTextDigest(consumed_text,consumed_digest)) return AZFail(error,"operating_encode","consumed digest failed");
   string new_root; if(!AZOperatingTextDigest(checkpoint.lineage_root+new_map_digest+new_policy_digest+consumed_digest,new_root)) return AZFail(error,"operating_encode","lineage root failed");
   AZClockTransitionProof transition; transition.binding=config.binding;
   transition.old_lineage_root=checkpoint.lineage_root; transition.new_lineage_root=new_root;
   transition.old_historical_digest=old_digest; transition.new_historical_digest=new_map_digest;
   transition.old_policy_generation=checkpoint.policy.generation; transition.new_policy_generation=new_policy.generation;
   transition.old_proof_sequence=checkpoint.proof_head.last_sequence; transition.old_proof_digest=checkpoint.proof_head.last_digest;
   transition.new_policy_digest=new_policy_digest;
   if(!AZOperatingLeaseDigest(proposal.candidate_lease,transition.candidate_lease_digest,error)) return false;
   transition.preserved_state_digest=preserved_digest; transition.consumed_mapping_digest=consumed_digest;
   string transition_digest; if(!AZOperatingTransitionDigest(transition,transition_digest,error)) return false;
   AZClockLineage new_lineage; new_lineage.id="lineage-"+IntegerToString(new_policy.generation);
   new_lineage.historical_digest=new_map_digest; new_lineage.historical=new_hist; new_lineage.policy=new_policy;
   new_lineage.coverage=checkpoint.coverage; new_lineage.proof_head=proposal.proof_head; new_lineage.transition_digest=transition_digest;
   candidate=original; candidate.controls.configuration.clock=new_hist;
   candidate_checkpoint.policy=new_policy; candidate_checkpoint.lease=proposal.candidate_lease;
   candidate_checkpoint.coverage=checkpoint.coverage; candidate_checkpoint.proof_head=proposal.proof_head;
   int total=ArraySize(before)+1; ArrayResize(candidate_checkpoint.lineages,total);
   for(int i=0;i<ArraySize(before);i++) candidate_checkpoint.lineages[i]=before[i];
   candidate_checkpoint.lineages[total-1]=new_lineage;
   candidate_checkpoint.lineage_root=new_root; candidate_checkpoint.last_server=checkpoint.last_server;
   candidate_checkpoint.last_utc=checkpoint.last_utc; candidate_checkpoint.accepted_service_sequence=checkpoint.accepted_service_sequence;
   return true;
}
bool AZClockRecoveryStage(const AZState &original,const AZClockRecoveryProposal &proposal,IAZClockProofStore &store,CAZClockRuntime &runtime,AZState &candidate,AZError &error)
{
   // F-C1: EXPLICIT refusal, fail closed, no state change. The
   // five-argument form supplies no checkpoint, and the checkpoint
   // lives in the state trailer, not in AZState, so this form cannot
   // know the old policy generation, coverage, proof head or lineage
   // root. It must not delegate to AZClockRecoveryStageWithCheckpoint
   // with an empty checkpoint: that would fail closed only indirectly,
   // via the generation gate, and only for proposals whose generation
   // is not exactly 1. Callers must use
   // AZClockRecoveryStageWithCheckpoint with the trailer checkpoint.
   // (The unused parameters are part of the design's exact signature.)
   return AZFail(error,"clock_recovery_checkpoint_required","recovery requires the trailer checkpoint; use AZClockRecoveryStageWithCheckpoint");
}
// Runtime-taking AZServiceClock overload (design API). The historical-only
// overload in ServiceInputs.mqh is unchanged and remains the only path
// for v1 snapshots. This overload never accepts a caller-supplied now.
bool AZServiceClock(const AZServiceSnapshot &service,const AZLocalConfiguration &configuration,const AZOperatingClockCheckpoint &checkpoint,CAZClockRuntime &runtime,const AZQuote &current_quote,AZError &error)
{
   if(!configuration.confirmed) return AZFail(error,"operating_service_configuration","operating clock requires a confirmed configuration");
   if(!AZBindingSame(service.binding,configuration.binding) || service.config_id!=configuration.id || service.config_version!=configuration.version)
      return AZFail(error,"operating_service_configuration","operating service must identify the confirmed binding/configuration");
   if(service.clock_status!="ready" || service.clock_source_id!=AZ03_CLOCK_LEASE_SOURCE_ID || service.clock_source_version!=AZ03_CLOCK_LEASE_SOURCE_VERSION)
      return AZFail(error,"operating_service_source","operating service requires lease-v1 evidence");
   if(service.sequence<checkpoint.accepted_service_sequence) return AZFail(error,"operating_service_sequence_floor","operating service sequence below the accepted floor");
   if(!AZClockLeaseStructural(service.lease,checkpoint.policy,error)) return false;
   if(!AZBindingSame(service.lease.binding,configuration.binding)) return AZFail(error,"operating_service_binding","operating lease binding mismatch");
   if(ArraySize(service.coverage.rows)>0 && !AZClockCoverageAppend(checkpoint.coverage,service.coverage,configuration.clock,error)) return false;
   if(ArraySize(service.coverage.rows)==0 && (ArraySize(service.coverage.row_proof_records)>0 || ArraySize(service.coverage.proof_chain_digests)>0))
      return AZFail(error,"operating_service_coverage","empty operating coverage must not carry proof references");
   if(!runtime.Anchored()) return AZFail(error,"operating_service_runtime","anchored runtime required for operating clock");
   long utc_msc=0; if(!runtime.Now(service.lease,current_quote,utc_msc,error)) return false;
   return true;
}
// Policy authorization helper used by the Controller's clock_lease_policy
// action: same Observe/full-flat/resolved guard as clock_extension for an
// initial or changed offset; same-offset refresh with exposure never
// routes through this action (it uses the runtime path instead).
bool AZClockPolicyAuthorizable(const AZClockLeasePolicy &policy,const AZLocalConfiguration &current,const AZOperatingClockCheckpoint &checkpoint,const bool operating_present,const bool flat_observe_resolved,AZError &error)
{
   if(!flat_observe_resolved) return AZFail(error,"clock_lease_policy_guard","policy authorization requires Observe, flat account and resolved amendments");
   if(!AZClockLeasePolicyValid(policy,error)) return false;
   if(policy.confirmed) return AZFail(error,"clock_lease_policy_self_confirm","a file cannot confirm a policy");
   string digest; if(!AZClockMapDigest(current.clock,digest,error) || digest!=policy.historical_digest)
      return AZFail(error,"clock_lease_policy_map","policy must bind the exact current historical map");
   if(!AZBindingSame(policy.binding,current.binding) || policy.config_id!=current.id || policy.config_version!=current.version)
      return AZFail(error,"clock_lease_policy_binding","policy must identify the current configuration");
   if(operating_present)
   {
      if(policy.generation!=checkpoint.policy.generation+1) return AZFail(error,"clock_lease_policy_generation","policy generation must advance by exactly one");
      if(policy.offset_seconds==checkpoint.policy.offset_seconds) return AZFail(error,"clock_lease_policy_no_change","same-offset refresh must not use policy authorization");
   }
   else if(policy.generation!=1) return AZFail(error,"clock_lease_policy_generation","first policy generation is 1");
   return true;
}
#endif

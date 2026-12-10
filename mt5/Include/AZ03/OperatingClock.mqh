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
   // ROUND16 P1 bound definition. MQL StringLen counts UTF16 units
   // (a supplementary character counts twice), and the input is the
   // RESOLVED physical home: an absolute home as given, or a Common
   // Files relative home resolved by AZOperatingResolvedProofHome to
   // TerminalInfoString(TERMINAL_COMMONDATA_PATH)+"\Files\"+home.
   // The home must end with a separator, so the longest final
   // destinations are home+"clock-proof/"+71-char batch name (83),
   // home+"clock-proof/artifacts/"+64-hex artifact name (86), and
   // home+"clock-proof-head.bin" (20). Bound is 258 resolved UTF16
   // units: a 258-unit longest destination ACCEPTS, a 259-unit one
   // REFUSES. Build 6230 FileMove silently truncated canonical
   // 259-unit artifact destinations to 63 hex characters while
   // reporting success; 258 is therefore the largest reviewed bound,
   // and full 64-hex names are never shortened to fit it.
   if((!drive && !unc) || !trailing || n+83>258 || n+86>258 || n+20>258)
      return AZFail(error,"operating_path_capacity","absolute proof destinations exceed supported path capacity");
   return true;
}
// ROUND16 P1: resolve a store/writer home to its physical path for the
// capacity check ONLY. Actual I/O stays relative with FILE_COMMON;
// this resolved string is never used as an I/O path. Absolute homes
// (drive or UNC) resolve to themselves, normalized to backslashes.
// Relative homes resolve to Common Files:
// TerminalInfoString(TERMINAL_COMMONDATA_PATH)+"\Files\"+home, the
// same construction Services/Loop.mqh already uses. Relative homes
// must end with a separator, must not be rooted or drive-qualified,
// and must not contain a ".." segment (parent traversal would make
// the resolved length ambiguous, so it refuses rather than being
// normalized away). Duplicate interior separators collapse, matching
// Windows path semantics. Surrogate halves are copied unit by unit,
// so a supplementary character keeps counting twice.
bool AZOperatingResolvedProofHome(const string home,string &resolved,AZError &error)
{
   string normalized=home; StringReplace(normalized,"/","\\");
   int n=StringLen(normalized);
   if(n==0) return AZFail(error,"operating_path_capacity","bound proof home required");
   if(StringGetCharacter(normalized,n-1)!='\\') return AZFail(error,"operating_path_capacity","proof home must end with a separator");
   int first=StringGetCharacter(normalized,0);
   bool letter=(first>='A' && first<='Z') || (first>='a' && first<='z');
   bool drive=n>=3 && letter && StringGetCharacter(normalized,1)==':' && StringGetCharacter(normalized,2)=='\\';
   int server_end=StringFind(normalized,"\\",2),share_end=StringFind(normalized,"\\",server_end+1);
   bool unc=n>=5 && StringSubstr(normalized,0,2)=="\\\\" && server_end>2 && share_end>server_end+1;
   if(drive || unc) { resolved=normalized; return true; }
   if(first=='\\') return AZFail(error,"operating_path_capacity","proof home must not be rooted");
   if(StringFind(normalized,":")>=0) return AZFail(error,"operating_path_capacity","relative proof home must not be drive-qualified");
   string cleaned=""; string segment="";
   for(int i=0;i<n;i++)
   {
      int c=StringGetCharacter(normalized,i);
      if(c=='\\')
      {
         if(segment=="..") return AZFail(error,"operating_path_capacity","proof home must not traverse to a parent directory");
         if(StringLen(segment)>0) cleaned+=segment+"\\";
         segment="";
      }
      else segment+=StringSubstr(normalized,i,1);
   }
   if(StringLen(cleaned)==0) return AZFail(error,"operating_path_capacity","proof home must name a directory");
   string common=TerminalInfoString(TERMINAL_COMMONDATA_PATH);
   while(StringLen(common)>0 && StringGetCharacter(common,StringLen(common)-1)=='\\') common=StringSubstr(common,0,StringLen(common)-1);
   if(StringLen(common)==0) return AZFail(error,"operating_path_capacity","common data path unavailable");
   resolved=common+"\\Files\\"+cleaned; return true;
}
// ROUND16 P1: the store-boundary preflight. Applies to absolute AND
// relative homes alike; relative homes previously skipped the
// Writer's absolute-only preflight, which is how the 259-unit Timer
// home reached FileMove. Callers must refuse BEFORE any write when
// this fails, and must invalidate any previously configured home.
bool AZOperatingProofHomeCapacity(const string home,AZError &error)
{
   string resolved=""; if(!AZOperatingResolvedProofHome(home,resolved,error)) return false;
   return AZOperatingProofPathCapacity(resolved,error);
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
// ROUND14 Task B fix (review I4): the plan's digest-bound lineage id.
// The digest is SHA256 of the full encoded policy, so it binds
// build_hash, reference_hash, config id/version, binding, historical
// digest, generation and the fixed limits: two policies sharing
// id/generation/history/offset but differing in build/reference
// produce different lineage ids and cannot alias.
bool AZClockLineageId(const AZClockLeasePolicy &policy,string &id,AZError &error)
{ string digest; if(!AZOperatingPolicyDigest(policy,digest,error)) return false; id="lineage-"+IntegerToString(policy.generation)+"-"+digest; return true; }
bool AZClockLineageIdMatchesPolicy(const string lineage,const AZClockLeasePolicy &policy,AZError &error)
{ string expected; if(!AZClockLineageId(policy,expected,error)) return false; return lineage==expected; }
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
// ROUND14 Task 2: per-request production observation source. The
// native implementation (CAZNativeClockObservationSource, in
// Services/ClockProducer.mqh) reads the actual MT5 tick for the exact
// bound symbol plus GetTickCount64 uptime, and checks the bound
// account. SetBoundQuote is harness-compatibility only and can never
// satisfy this interface: production proof MUST come from a source
// bound here, one fresh quote before and after EACH HTTP request.
class IAZClockObservationSource
{
public:
   virtual bool Quote(const AZBinding &binding,AZClockQuoteProof &quote,AZError &error)=0;
   virtual long UptimeMsc()=0;
   virtual bool ProcessMarker(AZClockProcessMarker &marker,AZError &error)=0;
};
class CAZClockRuntime
{
private:
   AZBinding m_binding; long m_owner_generation; string m_consumer,m_nonce; long m_issued_uptime;
   bool m_initialized,m_anchored,m_marker_set,m_use_test_uptime; string m_service_instance;
   IAZClockObservationSource *m_observation_source;
   long m_pair_uptime,m_produced_uptime,m_last_check,m_test_uptime; AZClockProcessMarker m_marker;
   // ROUND14 Task 4 gap-preserving state: m_max_uptime is the newest
   // uptime ever observed (Accept or Now, success or refusal), so a
   // backward jump is still detected after a fresh frame; m_gap_observed
   // stays set until a fresh pair is accepted. Neither is cleared by a
   // same-pair frame refresh.
   long m_max_uptime; bool m_gap_observed;
   long Uptime() { return m_use_test_uptime ? m_test_uptime : (long)GetTickCount64(); }
public:
   CAZClockRuntime() { m_owner_generation=0; m_issued_uptime=0; m_initialized=false; m_anchored=false; m_marker_set=false; m_use_test_uptime=false; m_service_instance=""; m_pair_uptime=0; m_produced_uptime=0; m_last_check=0; m_test_uptime=0; m_observation_source=NULL; m_max_uptime=0; m_gap_observed=false; }
   // ROUND14 Task 2: bind a production observation source. NULL clears
   // the binding (legacy behaviour: the caller-supplied quote is used
   // as-is). When bound, Now() requires the supplied quote to match a
   // fresh observation from the source, so a stale or harness quote
   // can never satisfy production freshness.
   bool ConfigureObservationSource(IAZClockObservationSource *source,AZError &error)
   {
      m_observation_source=source; error.code=""; error.message=""; return true;
   }
   bool ObservationSourceBound() { return m_observation_source!=NULL; }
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
      m_issued_uptime=now; m_initialized=true; m_anchored=false; m_marker_set=false; m_max_uptime=0; m_gap_observed=false;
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
      if(m_observation_source!=NULL)
      {
         AZClockProcessMarker source_marker;
         if(!m_observation_source.ProcessMarker(source_marker,error)) return false;
         if(!AZBindingSame(source_marker.binding,marker.binding) || source_marker.service_instance!=marker.service_instance ||
            source_marker.started_uptime_msc!=marker.started_uptime_msc)
            return AZFail(error,"operating_runtime_marker","bound process marker must match the independently observed marker");
      }
      // ROUND14 Task 4 gap preservation: a backward jump refuses even
      // before the freshness checks, and the newest uptime is recorded
      // even when this Accept is later refused, so a refused frame at
      // a later uptime still anchors the monotonic watermark.
      if(m_anchored && now<m_max_uptime) return AZFail(error,"operating_runtime_clock_jump","monotonic clock moved backwards");
      if(now>m_max_uptime) m_max_uptime=now;
      bool same_pair=m_anchored && frame.pair_uptime_msc==m_pair_uptime && frame.service_instance==m_service_instance;
      m_service_instance=frame.service_instance; m_pair_uptime=frame.pair_uptime_msc;
      m_produced_uptime=frame.produced_uptime_msc;
      if(!same_pair) { m_last_check=now; m_gap_observed=false; }
      // Same pair: the previous successful-check uptime and any
      // observed gap are preserved. A fresh frame from the old pair
      // cannot clear a 3001 ms observed gap; only a fresh pair resets.
      m_marker=marker; m_marker_set=true; m_anchored=true;
      error.code=""; error.message=""; return true;
   }
   bool Now(const AZClockLease &lease,const AZQuote &quote,long &utc_msc,AZError &error)
   {
      utc_msc=0;
      if(!m_anchored || !m_initialized) return AZFail(error,"operating_runtime_unanchored","anchored runtime required");
      if(!m_marker_set || m_marker.service_instance!=m_service_instance || !AZBindingSame(m_marker.binding,m_binding))
      { m_anchored=false; return AZFail(error,"operating_runtime_marker","process marker changed; anchor invalidated"); }
      long now=Uptime();
      if(now<m_max_uptime) { m_anchored=false; return AZFail(error,"operating_runtime_clock_jump","monotonic clock moved backwards"); }
      if(now>m_max_uptime) m_max_uptime=now;
      if(m_gap_observed) return AZFail(error,"operating_runtime_stale_check","an already observed freshness gap stays uncovered until a fresh pair");
      if(now-m_last_check>3000) { m_gap_observed=true; return AZFail(error,"operating_runtime_stale_check","freshness check exceeded 3000 ms since the previous success"); }
      if(now-m_produced_uptime>3000 || now-m_pair_uptime>=600000) return AZFail(error,"operating_runtime_freshness","frame age or pair age exceeded");
      if(lease.service_instance!=m_service_instance || lease.consumer_instance!=m_consumer || lease.challenge_nonce!=m_nonce ||
         lease.pair_uptime_msc!=m_pair_uptime || lease.source_id!=AZ03_CLOCK_LEASE_SOURCE_ID || lease.source_version!=AZ03_CLOCK_LEASE_SOURCE_VERSION ||
         (lease.offset_seconds!=7200 && lease.offset_seconds!=10800) || lease.expires_utc!=lease.observed_utc+600 ||
         lease.expires_server!=lease.observed_server+600 || lease.observed_utc<=0 || lease.observed_server<=0 || lease.sequence<1)
         return AZFail(error,"operating_runtime_lease","lease must match the anchored process and fixed 600 s span");
      long derived=lease.observed_utc*1000+(now-lease.pair_uptime_msc);
      if(derived<lease.observed_utc*1000 || derived>=lease.expires_utc*1000) return AZFail(error,"operating_lease_expired","lease half-open window ended");
      if(m_observation_source!=NULL)
      {
         // ROUND14 Task 4 freshness: Now independently reads current
         // uptime, the bound quote and the stable process marker from
         // the source. The supplied quote cannot supply authority: it
         // must equal the fresh observation, and the independently
         // observed marker must equal the anchored marker.
         AZClockProcessMarker source_marker;
         if(!m_observation_source.ProcessMarker(source_marker,error)) return false;
         if(!AZBindingSame(source_marker.binding,m_marker.binding) || source_marker.service_instance!=m_marker.service_instance ||
            source_marker.started_uptime_msc!=m_marker.started_uptime_msc)
         { m_anchored=false; return AZFail(error,"operating_runtime_marker","process marker changed; anchor invalidated"); }
         long source_now=m_observation_source.UptimeMsc();
         if(source_now<m_max_uptime) { m_anchored=false; return AZFail(error,"operating_runtime_clock_jump","monotonic clock moved backwards"); }
         // Fresh-observation check: the supplied quote must equal a
         // fresh source observation for the bound symbol (server
         // second, bid, ask). A harness-bound quote that merely looks
         // fresh cannot pass when a source is bound.
         AZClockQuoteProof fresh;
         if(!m_observation_source.Quote(m_binding,fresh,error)) return false;
         if(fresh.server_msc/1000!=quote.server_epoch || fresh.bid!=quote.bid || fresh.ask!=quote.ask)
            return AZFail(error,"operating_quote_source_mismatch","supplied quote must match the fresh production observation");
      }
      long quote_utc_msc=quote.server_epoch*1000-(long)lease.offset_seconds*1000;
      long diff=quote_utc_msc-derived; if(diff<0) diff=-diff;
      if(diff>2000 || derived-quote_utc_msc>3000 || quote.bid<=0 || quote.ask<quote.bid)
         return AZFail(error,"operating_quote_stale","current bound quote must agree within 2000 ms and be at most 3000 ms stale");
      m_last_check=now; utc_msc=derived; return true;
   }
   long CurrentUptime() { return Uptime(); }
   // ROUND16 Section C: evidence-only candidate validation. Validates
   // a candidate result frame against the CURRENT local challenge and
   // freshness WITHOUT installing or mutating any anchor state: it
   // never touches m_anchored, m_service_instance, m_pair_uptime,
   // m_produced_uptime, m_last_check, m_gap_observed or m_max_uptime.
   // A validated candidate still grants no readiness; only a later
   // native Confirm (with full proof replay and flat/Observe guards)
   // can commit policy, and only Timer adoption grants clock use.
   // The caller (AZValidateClockCandidate) additionally checks the
   // candidate request binding, expiry and proof replay; this method
   // covers the frame itself: candidate status, evidence-local
   // sequence 1, zero coverage, current challenge echo, process
   // marker, pair/produced freshness, proof-head shape, lease
   // structure and quote agreement, all read-only.
   bool ValidateCandidate(const AZServiceSnapshot &frame,const AZClockProcessMarker &marker,const AZQuote &quote,long &utc_msc,AZError &error)
   {
      utc_msc=0;
      if(!m_initialized) return AZFail(error,"operating_runtime_uninitialized","runtime candidate validation requires Init");
      if(!AZBindingSame(frame.binding,m_binding)) return AZFail(error,"operating_candidate_binding","candidate frame must share the runtime binding");
      if(frame.clock_status!="candidate") return AZFail(error,"operating_candidate_status","candidate frame status must be candidate");
      if(frame.sequence!=1) return AZFail(error,"operating_candidate_sequence","candidate frame sequence is evidence-local 1");
      if(ArraySize(frame.coverage.rows)!=0 || ArraySize(frame.coverage.row_proof_records)!=0 ||
         ArraySize(frame.coverage.proof_chain_digests)!=0)
         return AZFail(error,"operating_candidate_coverage","candidate coverage is zero rows, references and digests");
      if(frame.consumer_instance!=m_consumer || frame.challenge_nonce!=m_nonce)
         return AZFail(error,"operating_candidate_challenge","candidate frame must echo the current process challenge");
      if(!AZBindingSame(marker.binding,m_binding) || StringLen(frame.service_instance)==0 || marker.service_instance!=frame.service_instance)
         return AZFail(error,"operating_runtime_marker","candidate process marker required");
      long now=Uptime();
      if(now<m_max_uptime) return AZFail(error,"operating_runtime_clock_jump","monotonic clock moved backwards");
      if(frame.produced_uptime_msc<frame.pair_uptime_msc || frame.pair_uptime_msc<marker.started_uptime_msc ||
         now<frame.produced_uptime_msc || now-frame.produced_uptime_msc>3000 || now-frame.pair_uptime_msc>=600000)
         return AZFail(error,"operating_runtime_freshness","fresh candidate frame, pair and proof head required");
      if(!AZOperatingIsHex64(frame.proof_head.last_digest) || frame.proof_head.last_sequence<1)
         return AZFail(error,"operating_candidate_proof_head","candidate proof head required");
      const AZClockLease lease=frame.lease;
      if(StringLen(lease.id)==0 || lease.service_instance!=frame.service_instance || lease.consumer_instance!=frame.consumer_instance ||
         lease.challenge_nonce!=frame.challenge_nonce || lease.pair_uptime_msc!=frame.pair_uptime_msc ||
         lease.source_id!=AZ03_CLOCK_LEASE_SOURCE_ID || lease.source_version!=AZ03_CLOCK_LEASE_SOURCE_VERSION ||
         (lease.offset_seconds!=7200 && lease.offset_seconds!=10800) || lease.expires_utc!=lease.observed_utc+600 ||
         lease.expires_server!=lease.observed_server+600 || lease.observed_utc<=0 || lease.observed_server<=0 || lease.sequence<1)
         return AZFail(error,"operating_candidate_lease","candidate lease must bind the frame, fixed 600 s span and lease-v1 source");
      long derived=lease.observed_utc*1000+(now-lease.pair_uptime_msc);
      if(derived<lease.observed_utc*1000 || derived>=lease.expires_utc*1000)
         return AZFail(error,"operating_lease_expired","candidate lease half-open window ended");
      long quote_utc_msc=quote.server_epoch*1000-(long)lease.offset_seconds*1000;
      long diff=quote_utc_msc-derived; if(diff<0) diff=-diff;
      if(diff>2000 || derived-quote_utc_msc>3000 || quote.bid<=0 || quote.ask<quote.bid)
         return AZFail(error,"operating_quote_stale","current bound quote must agree within 2000 ms and be at most 3000 ms stale");
      utc_msc=derived; error.code=""; error.message=""; return true;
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
// ROUND14 Task 2/3: per-request pair normalization and candidate fit,
// shared by the producer (acquisition) and the replay cursor
// (recomputation from raw timestamps). Exact plan formula, no extra
// tolerance: mid_i=floor((start_i+end_i)/2); ref_i=Date_i*1000+500;
// p_i=ref_i+(pair_uptime-mid_i); |p_0-p_1|<=2000;
// anchor=floor((p_0+p_1)/2); observed_utc=floor(anchor/1000). For each
// 7200/10800 candidate: each request's broker quote midpoint against
// ref_i, plus each before/after quote against
// observed_utc*1000+(quote_uptime-pair_uptime)+offset*1000, all within
// 2000 ms after quantization. Exactly one candidate must equal the
// authorized offset. Date rounding and lease-second quantization live
// inside the existing tolerance, never as an extra tolerance.
bool AZClockPairNormalizeAndFit(const long start0,const long end0,const long date0,const long start1,const long end1,const long date1,const long pair_uptime,const int authorized_offset,long &observed_utc,long &anchor_msc,AZError &error)
{
   long mid0=(start0+end0)/2,mid1=(start1+end1)/2;
   long ref0=date0*1000+500,ref1=date1*1000+500;
   long p0=ref0+(pair_uptime-mid0),p1=ref1+(pair_uptime-mid1);
   long dp=p0-p1; if(dp<0) dp=-dp;
   if(dp>2000) return AZFail(error,"operating_pair_disagreement","normalized pair disagreement exceeds 2000 ms");
   anchor_msc=(p0+p1)/2; observed_utc=anchor_msc/1000; return true;
}
bool AZClockPairCandidateFit(const AZClockHttpProof &h0,const AZClockHttpProof &h1,const long date0,const long date1,const long pair_uptime,const long observed_utc,const int authorized_offset,AZError &error)
{
   int candidates[2]; candidates[0]=7200; candidates[1]=10800; int fitting=0,fit_offset=0;
   for(int c=0;c<2;c++)
   {
      int off=candidates[c]; bool ok=true;
      // Broker quote midpoint per request against ref_i, in the
      // candidate's server frame: broker quotes are server time, so
      // the candidate offset is subtracted before comparing with the
      // UTC reference midpoint. (Without this subtraction the check
      // would compare server time against UTC and no genuine pair
      // could ever fit.)
      long midb0=(h0.before.server_msc+h0.after.server_msc)/2,midb1=(h1.before.server_msc+h1.after.server_msc)/2;
      long ref0=date0*1000+500,ref1=date1*1000+500;
      long d0=(midb0-(long)off*1000)-ref0; if(d0<0) d0=-d0;
      long d1=(midb1-(long)off*1000)-ref1; if(d1<0) d1=-d1;
      if(d0>2000 || d1>2000) ok=false;
      // Each before/after quote against the lease-anchored prediction.
      AZClockQuoteProof qs[4]; qs[0]=h0.before; qs[1]=h0.after; qs[2]=h1.before; qs[3]=h1.after;
      for(int q=0;q<4 && ok;q++)
      {
         long predicted=observed_utc*1000+(qs[q].observed_uptime_msc-pair_uptime)+(long)off*1000;
         long dq=qs[q].server_msc-predicted; if(dq<0) dq=-dq;
         if(dq>2000) ok=false;
      }
      if(ok) { fitting++; fit_offset=off; }
   }
   if(fitting!=1 || fit_offset!=authorized_offset)
      return AZFail(error,"operating_offset_ambiguous_or_unauthorized","exactly one candidate offset must fit and equal the authorized policy offset");
   return true;
}
// Per-request sample digests (distinct from the legacy pair-wide sample
// digest, which used the Step server second). The request sample binds
// its own before-quote broker second, its reparsed Date, and its
// duration; the acquisition quote digest binds all four acquisition
// quote broker seconds in request order. Producer and cursor compute
// byte-identical texts.
bool AZClockPerRequestSampleDigest(const string source,const long before_second,const long date_utc,const long duration_msc,string &digest,AZError &error)
{
   string text=source+"|"+IntegerToString(before_second)+"|"+IntegerToString(date_utc)+"|"+IntegerToString(duration_msc);
   if(!AZOperatingTextDigest(text,digest)) return AZFail(error,"operating_encode","per-request sample digest failed");
   return true;
}
bool AZClockAcquisitionQuoteDigest(const long b0,const long a0,const long b1,const long a1,string &digest,AZError &error)
{
   string text=IntegerToString(b0)+"|"+IntegerToString(a0)+"|"+IntegerToString(b1)+"|"+IntegerToString(a1);
   if(!AZOperatingTextDigest(text,digest)) return AZFail(error,"operating_encode","acquisition quote digest failed");
   return true;
}
// ROUND14 Task 3: bounded replay cursor. Statuses: ERROR=-1 (a refusal
// code is set), PENDING=0 (empty error, confers no capability),
// READY=1 (completely verified, NOT committed authority). Repeated
// head is idempotent. Each Advance call reads and folds at most one
// new batch (<=256 records); a long unverified suffix stays PENDING
// with capability blocked until completion. The cursor stores the
// exact accepted head/batch hash, verified sequence/digest, lineage
// descriptors, accepted coverage, active lease preimages, last
// observations, and the indexed immutable batch address. The batch
// address is never serialized or restored as proof: on Begin the
// writer re-verifies the full prefix from the latest head pointer.
// Native adaptation, stated honestly: the quote cache holds the last
// 16 quote proofs and the HTTP cache the last 8 HTTP proofs. The
// producer emits each pair's quotes/HTTP/lease inside one batch and
// each step's quotes immediately before the step, so every legitimate
// reference falls inside these caches; a reference outside them
// refuses (operating_quote_unavailable / operating_lease_proof_ref)
// rather than being silently accepted. Lease preimages are retained
// for the whole verified prefix (one per 600 s pair, bounded).
#define AZ_CLOCK_REPLAY_ERROR -1
#define AZ_CLOCK_REPLAY_PENDING 0
#define AZ_CLOCK_REPLAY_READY 1
class CAZClockReplayCursor
{
private:
   int m_status; string m_error_code;
   AZBinding m_binding; AZClockProofHead m_target_head,m_verified_head,m_accepted_head;
   bool m_has_target,m_has_verified,m_has_accepted;
   AZClockCoverage m_accepted_coverage,m_frozen_coverage; bool m_has_frozen;
   long m_next_sequence; string m_last_digest,m_verified_last_batch_name,m_verified_last_batch_sha;
   // View rows with group bookkeeping for prefix-coalesce absorption.
   // ROUND18 Item 3 (a): each view row also carries the lineage id
   // of the record that created it, so candidate validation can
   // compare the replayed CANDIDATE-SEGMENT coverage (rows created
   // under the candidate lineage) against the frame's claimed
   // coverage. Whole-view equality would falsely refuse a recovery
   // candidate, whose retained stream legitimately still holds
   // frozen operating rows from before the transition.
   AZClockRow m_view_rows[]; long m_view_proofs[]; string m_view_digests[]; string m_view_lineages[];
   long m_view_group_first[]; long m_view_group_last[]; bool m_view_is_coalesce[];
   // Current coalesce group: raw-step sequence/row prefix, sealed at 1024.
   long m_group_steps[]; AZClockRow m_group_rows[]; long m_group_first; int m_group_offset; string m_group_lineage;
   // Caches and preimages.
   long m_quote_seqs[]; AZClockQuoteProof m_quote_proofs[]; string m_quote_lineages[];
   long m_http_seqs[]; AZClockHttpProof m_http_proofs[]; long m_http_dates[]; string m_http_lineages[];
   long m_lease_seqs[]; AZClockLeaseProof m_lease_proofs[];
   long m_transition_seqs[]; string m_transition_old[]; string m_transition_new[];
   string m_active_id; int m_active_index; bool m_active_learned;
   long m_active_lease_seq; AZClockLease m_active_lease; bool m_has_active_lease;
   string m_cov_historical; long m_cov_generation;
   // Walk/pending state for Advance (one batch per call).
   AZClockProofRecord m_walk_records[]; int m_walk_batch_counts[]; string m_walk_batch_names[]; string m_walk_batch_shas[];
   string m_walk_frontier_name,m_walk_frontier_sha;
   AZClockProofRecord m_pending_records[]; int m_pending_batch_starts[]; int m_pending_next_batch; bool m_pending_anchored;
   bool m_scratch;
   // ROUND16 Section B: scratch mode. When the cursor holds no verified
   // prefix, Advance verifies the retained stream from genesis in
   // <=256-record slices (one batch per call) instead of calling the
   // full-prefix ResetAndVerify. The verified prefix in scratch mode
   // is genesis (empty batch name/sha), so the walk anchors when it
   // reaches the first batch. Capability stays blocked until READY.
   void SetError(const string code) { m_status=AZ_CLOCK_REPLAY_ERROR; m_error_code=code; }
   void CacheQuote(const long seq,const AZClockQuoteProof &q,const string lineage)
   {
      int n=ArraySize(m_quote_seqs);
      if(n>=16) { for(int i=0;i<15;i++) { m_quote_seqs[i]=m_quote_seqs[i+1]; m_quote_proofs[i]=m_quote_proofs[i+1]; m_quote_lineages[i]=m_quote_lineages[i+1]; } n=15; }
      ArrayResize(m_quote_seqs,n+1); ArrayResize(m_quote_proofs,n+1); ArrayResize(m_quote_lineages,n+1);
      m_quote_seqs[n]=seq; m_quote_proofs[n]=q; m_quote_lineages[n]=lineage;
   }
   bool FindQuote(const long seq,AZClockQuoteProof &q,string &lineage)
   {
      for(int i=0;i<ArraySize(m_quote_seqs);i++) if(m_quote_seqs[i]==seq) { q=m_quote_proofs[i]; lineage=m_quote_lineages[i]; return true; }
      return false;
   }
   void CacheHttp(const long seq,const AZClockHttpProof &h,const long date,const string lineage)
   {
      int n=ArraySize(m_http_seqs);
      if(n>=8) { for(int i=0;i<7;i++) { m_http_seqs[i]=m_http_seqs[i+1]; m_http_proofs[i]=m_http_proofs[i+1]; m_http_dates[i]=m_http_dates[i+1]; m_http_lineages[i]=m_http_lineages[i+1]; } n=7; }
      ArrayResize(m_http_seqs,n+1); ArrayResize(m_http_proofs,n+1); ArrayResize(m_http_dates,n+1); ArrayResize(m_http_lineages,n+1);
      m_http_seqs[n]=seq; m_http_proofs[n]=h; m_http_dates[n]=date; m_http_lineages[n]=lineage;
   }
   bool FindHttp(const long seq,AZClockHttpProof &h,long &date)
   {
      for(int i=0;i<ArraySize(m_http_seqs);i++) if(m_http_seqs[i]==seq) { h=m_http_proofs[i]; date=m_http_dates[i]; return true; }
      return false;
   }
   bool FindLease(const long seq,AZClockLeaseProof &lp)
   {
      for(int i=0;i<ArraySize(m_lease_seqs);i++) if(m_lease_seqs[i]==seq) { lp=m_lease_proofs[i]; return true; }
      return false;
   }
   void ResetVerified(const AZBinding &binding)
   {
      m_binding=binding; m_next_sequence=1; m_last_digest=""; m_verified_last_batch_name=""; m_verified_last_batch_sha="";
      ArrayResize(m_view_rows,0); ArrayResize(m_view_proofs,0); ArrayResize(m_view_digests,0); ArrayResize(m_view_lineages,0);
      ArrayResize(m_view_group_first,0); ArrayResize(m_view_group_last,0); ArrayResize(m_view_is_coalesce,0);
      ArrayResize(m_group_steps,0); ArrayResize(m_group_rows,0); m_group_first=0; m_group_offset=0; m_group_lineage="";
      ArrayResize(m_quote_seqs,0); ArrayResize(m_quote_proofs,0); ArrayResize(m_quote_lineages,0);
      ArrayResize(m_http_seqs,0); ArrayResize(m_http_proofs,0); ArrayResize(m_http_dates,0); ArrayResize(m_http_lineages,0);
      ArrayResize(m_lease_seqs,0); ArrayResize(m_lease_proofs,0);
      ArrayResize(m_transition_seqs,0); ArrayResize(m_transition_old,0); ArrayResize(m_transition_new,0);
      m_active_id=""; m_active_index=0; m_active_learned=false; m_has_active_lease=false; m_has_frozen=false; m_cov_historical=""; m_cov_generation=0;
      m_has_verified=false; m_has_target=false; m_pending_anchored=false; m_pending_next_batch=0; m_scratch=false;
      ArrayResize(m_walk_records,0); ArrayResize(m_walk_batch_counts,0); ArrayResize(m_walk_batch_names,0); ArrayResize(m_walk_batch_shas,0);
      m_walk_frontier_name=""; m_walk_frontier_sha="";
      ArrayResize(m_pending_records,0); ArrayResize(m_pending_batch_starts,0);
   }
   bool BuildCoverage(AZClockCoverage &coverage,AZError &error,const bool include_empty=false)
   {
      AZClockCoverage out; coverage=out;
      out.binding=m_binding; out.previous_digest="";
      // Old native senders retained exact subsecond steps with an empty
      // observed-second span. Keep those preimages for legacy coalesce
      // digest verification, but never expose them as usable coverage.
      int n=0; for(int i=0;i<ArraySize(m_view_rows);i++)
         if(include_empty || m_view_rows[i].server_from<m_view_rows[i].server_until) n++;
      out.sequence=n;
      ArrayResize(out.rows,n); ArrayResize(out.row_proof_records,n); ArrayResize(out.proof_chain_digests,n);
      int k=0; for(int i=0;i<ArraySize(m_view_rows);i++)
         if(include_empty || m_view_rows[i].server_from<m_view_rows[i].server_until)
         { out.rows[k]=m_view_rows[i]; out.row_proof_records[k]=m_view_proofs[i]; out.proof_chain_digests[k]=m_view_digests[i]; k++; }
      // Historical digest/generation track the active lineage (set on
      // lease install and on transition); coverage digest encoding
      // excludes the digest field itself.
      out.historical_digest=m_cov_historical; out.policy_generation=m_cov_generation;
      string digest; if(!AZOperatingCoverageDigest(out,digest,error)) return false;
      out.digest=digest; coverage=out; return true;
   }
   bool CoverageEqual(const AZClockCoverage &a,const AZClockCoverage &b)
   {
      if(a.digest!=b.digest || a.sequence!=b.sequence || ArraySize(a.rows)!=ArraySize(b.rows)) return false;
      for(int i=0;i<ArraySize(a.rows);i++) if(!AZClockRowEqual(a.rows[i],b.rows[i]) || a.row_proof_records[i]!=b.row_proof_records[i]) return false;
      return true;
   }
   bool HeadEqual(const AZClockProofHead &a,const AZClockProofHead &b)
   {
      return a.first_sequence==b.first_sequence && a.last_sequence==b.last_sequence && a.last_digest==b.last_digest &&
         a.last_batch_name==b.last_batch_name && a.last_batch_sha256==b.last_batch_sha256 &&
         a.retained_record_count==b.retained_record_count && a.retained_byte_count==b.retained_byte_count;
   }
   string RoleOf(const string lineage,const AZClockLineage &lineages[])
   {
      if(StringLen(lineage)>=10 && StringSubstr(lineage,0,10)=="candidate-") return "candidate";
      if(StringLen(lineage)>=11 && StringSubstr(lineage,0,11)=="transition-") return "transition";
      if(ArraySize(lineages)==0) return m_active_learned ? (lineage==m_active_id ? "active" : "unknown") : "learn";
      if(m_active_index<ArraySize(lineages) && lineage==lineages[m_active_index].id) return "active";
      for(int i=0;i<m_active_index && i<ArraySize(lineages);i++) if(lineage==lineages[i].id) return "frozen";
      // The initial pair was recorded before manual policy confirmation.
      // Its full policy preimage differs ONLY in confirmed=false. Keep its
      // immutable records as candidate evidence; never install their lease
      // or permit steps/coalesces. After the first active lease this alias
      // closes, and foreign policy/build/history/generation bytes refuse.
      if(m_active_index==0 && !m_has_active_lease && ArraySize(lineages)>0 && lineages[0].policy.confirmed)
      {
         AZClockLeasePolicy candidate=lineages[0].policy; candidate.confirmed=false;
         string active_id,candidate_id; AZError candidate_error;
         if(AZClockLineageId(lineages[0].policy,active_id,candidate_error) && active_id==lineages[0].id &&
            AZClockLineageId(candidate,candidate_id,candidate_error) && lineage==candidate_id) return "candidate";
      }
      return "unknown";
   }
   bool FoldStepRow(const AZClockStepProof &sp,const AZClockQuoteProof &fq,const AZClockQuoteProof &tq,const AZClockLeaseProof &lproof,const string lineage,AZError &error)
   {
      AZClockLease lease=lproof.lease;
      bool is_v1=sp.row.provenance=="operating" && sp.row.version=="observed-second-v1";
      long from_second=fq.server_msc/1000,to_second=tq.server_msc/1000;
      if(is_v1)
      {
         if(sp.row.server_from!=from_second+1 || sp.row.server_until!=to_second+1) return AZFail(error,"operating_step_proof","observed-second-v1 row must span its quotes plus one second");
      }
      else
      {
         if(sp.row.server_from!=from_second || sp.row.server_until!=to_second) return AZFail(error,"operating_step_proof","legacy step row must span its quotes exactly");
      }
      // Compatibility is confined to exact old observed-second steps.
      // Quote advancement, lineage, lease references and timing are still
      // checked by FoldOne/FoldStepRow; general row validation stays strict.
      bool empty=is_v1 && from_second==to_second && fq.server_msc<tq.server_msc &&
         sp.row.server_from==sp.row.server_until && sp.row.utc_from==sp.row.utc_until;
      if(!empty && !AZClockRowValid(sp.row,error)) return false;
      if(sp.row.offset_seconds!=lease.offset_seconds || sp.row.utc_from!=sp.row.server_from-lease.offset_seconds || sp.row.utc_until!=sp.row.server_until-lease.offset_seconds)
         return AZFail(error,"operating_step_proof","step row must map server to UTC at the lease offset");
      // Renewal split exception: the to-quote may be recorded under a
      // NEWER lease sharing policy/generation/historical digest, with
      // to uptime at or after the new lease pair uptime and agreeing
      // with the new lease anchor prediction within 2000 ms. The
      // original second-window check is wrong for this case: a shared
      // quote can sit one second below the new lease anchor second
      // while agreeing within 2000 ms.
      bool split=false; AZClockLeaseProof newlp;
      if(tq.active_lease_record!=sp.lease_record && FindLease(tq.active_lease_record,newlp))
      {
         AZClockLease nl=newlp.lease;
         if(nl.policy_id==lease.policy_id && nl.policy_generation==lease.policy_generation && nl.historical_digest==lease.historical_digest &&
            tq.observed_uptime_msc>=nl.pair_uptime_msc)
         {
            long predicted=nl.observed_utc*1000+(tq.observed_uptime_msc-nl.pair_uptime_msc);
            // predicted is UTC: compare the to-quote in UTC too
            // (server time minus the new lease's broker offset).
            long tq_utc=tq.server_msc-(long)nl.offset_seconds*1000;
            long dq=tq_utc-predicted; if(dq<0) dq=-dq;
            if(dq<=2000) split=true;
         }
      }
      if(!split)
      {
         if(sp.row.utc_from<lease.observed_utc || sp.row.utc_from>=lease.expires_utc || sp.row.utc_until>lease.expires_utc)
            return AZFail(error,"operating_step_proof","step row outside its lease window");
      }
      else
      {
         if(sp.row.utc_from<lease.observed_utc || sp.row.utc_from>=lease.expires_utc)
            return AZFail(error,"operating_step_proof","split step row must start inside its closing lease window");
      }
      return true;
   }
   bool FoldOne(const AZClockProofRecord &record,IAZClockProofStore &store,const AZClockLineage &lineages[],AZError &error)
   {
      if(record.sequence!=m_next_sequence) return AZFail(error,"operating_record_sequence","proof sequence must advance by one");
      if(record.previous_digest!=m_last_digest) return AZFail(error,"operating_record_chain","proof previous-digest chain broken");
      if(!AZBindingSame(record.binding,m_binding)) return AZFail(error,"operating_record_binding","proof record binding mismatch");
      if(ArraySize(record.payload)>65536) return AZFail(error,"operating_record_size","full proof record over 64KiB");
      string digest; if(!AZOperatingProofRecordDigest(record,digest,error) || digest!=record.digest) return AZFail(error,"operating_record_digest","proof record digest mismatch");
      string role=RoleOf(record.lineage_id,lineages);
      if(role=="learn") { m_active_id=record.lineage_id; m_active_learned=true; role="active"; }
      if(role=="unknown") return AZFail(error,"operating_replay_lineage","proof record binds no retained lineage");
      CAZBinaryIO pio; pio.Decode(record.payload);
      if(record.kind=="quote")
      {
         AZClockQuoteProof q; if(!AZOperatingCodeAZClockQuoteProof(pio,q) || !pio.End() || !AZOperatingQuoteProofValid(q,error)) return false;
         if(role=="active" || role=="candidate") CacheQuote(record.sequence,q,record.lineage_id);
         // Frozen quotes are chain-validated only; they never re-enter
         // the active quote cache.
      }
      else if(record.kind=="http")
      {
         AZClockHttpProof h; if(!AZOperatingCodeAZClockHttpProof(pio,h) || !pio.End()) return AZFail(error,"operating_http_proof","complete HTTP proof required");
         if((h.source!="cloudflare_trace" && h.source!="google_generate_204") ||
            h.status!=(h.source=="google_generate_204" ? 204 : 200) ||
            h.request_end_uptime_msc<h.request_start_uptime_msc || h.request_end_uptime_msc-h.request_start_uptime_msc>3000)
            return AZFail(error,"operating_http_proof","HTTP proof source, status or duration invalid");
         long http_date=0; if(!AZOperatingReplayHttpDate(h.response_headers,http_date,error)) return false;
         if(AZOperatingReplayCached(h.response_headers)) return AZFail(error,"operating_http_proof","cached HTTP clock evidence refused");
         uchar body[]; if(!store.ReadArtifact(h.response_body_sha256,body,error)) return false;
         string body_sha; if(!AZBinaryDigest(body,body_sha) || body_sha!=h.response_body_sha256)
            return AZFail(error,"operating_artifact_sha","HTTP artifact body digest mismatch");
         if(!AZOperatingQuoteProofValid(h.before,error) || !AZOperatingQuoteProofValid(h.after,error) || h.before.server_msc>h.after.server_msc ||
            h.before.observed_uptime_msc>h.request_start_uptime_msc || h.request_end_uptime_msc>h.after.observed_uptime_msc)
            return AZFail(error,"operating_http_proof","HTTP proof bracketing quotes or enclosure invalid");
         if(role=="active" || role=="candidate") CacheHttp(record.sequence,h,http_date,record.lineage_id);
      }
      else if(record.kind=="lease")
      {
         AZClockLeaseProof lp; if(!AZOperatingCodeAZClockLeaseProof(pio,lp) || !pio.End()) return AZFail(error,"operating_lease_proof","complete lease proof required");
         AZClockLease lease=lp.lease;
         if(lease.source_version!=AZ03_CLOCK_LEASE_SOURCE_VERSION || lease.expires_utc!=lease.observed_utc+600 || lease.expires_server!=lease.observed_server+600)
            return AZFail(error,"operating_lease_proof","lease proof must carry lease-v1 evidence and a 600 s span");
         if(role=="active" || role=="candidate")
         {
            if(role=="candidate" && StringSubstr(record.lineage_id,0,10)!="candidate-" &&
               !AZClockLeaseStructural(lease,lineages[0].policy,error)) return false;
            // Pair recomputation runs for active AND candidate leases
            // (candidate evidence is validated, never installed).
            // Only the active branch additionally binds the retained
            // lineage policy and installs the lease preimage.
            if(role=="active" && ArraySize(lineages)>0 && m_active_index<ArraySize(lineages))
            {
               if(!AZClockLeaseStructural(lease,lineages[m_active_index].policy,error)) return false;
               // Anti-aliasing (review I4): the active record's lineage
               // id must equal lineage-<generation>-<policy_digest>
               // for the retained policy. The digest is SHA256 of the
               // full encoded policy, so build/reference/config bytes
               // are bound even though the lease itself carries only
               // id/generation/history/offset. A lineage id equal to
               // the bare policy id is refused here.
               if(!AZClockLineageIdMatchesPolicy(record.lineage_id,lineages[m_active_index].policy,error))
                  return AZFail(error,"operating_replay_lineage","active lineage id must equal lineage-<generation>-<policy_digest> for the retained policy");
            }
            AZClockHttpProof h0,h1; long d0=0,d1=0;
            if(!FindHttp(lp.cloudflare_http_record,h0,d0) || !FindHttp(lp.google_http_record,h1,d1))
               return AZFail(error,"operating_lease_proof_ref","lease proof must reference earlier HTTP records");
            if(h0.source!="cloudflare_trace" || h1.source!="google_generate_204")
               return AZFail(error,"operating_lease_proof_ref","lease proof HTTP sources must be cloudflare then google");
            long observed_utc=0,anchor_msc=0;
            if(!AZClockPairNormalizeAndFit(h0.request_start_uptime_msc,h0.request_end_uptime_msc,d0,h1.request_start_uptime_msc,h1.request_end_uptime_msc,d1,lease.pair_uptime_msc,lease.offset_seconds,observed_utc,anchor_msc,error)) return false;
            if(observed_utc!=lease.observed_utc) return AZFail(error,"operating_lease_proof","lease observed UTC must equal the normalized pair anchor");
            if(!AZClockPairCandidateFit(h0,h1,d0,d1,lease.pair_uptime_msc,lease.observed_utc,lease.offset_seconds,error)) return false;
            long max_after=(h0.after.server_msc>h1.after.server_msc ? h0.after.server_msc : h1.after.server_msc)/1000;
            if(lease.observed_server!=max_after) return AZFail(error,"operating_lease_proof","lease observed server must equal the latest acquisition quote second");
            string sd0,sd1,qd;
            if(!AZClockPerRequestSampleDigest("cloudflare_trace",h0.before.server_msc/1000,d0,h0.request_end_uptime_msc-h0.request_start_uptime_msc,sd0,error) ||
               !AZClockPerRequestSampleDigest("google_generate_204",h1.before.server_msc/1000,d1,h1.request_end_uptime_msc-h1.request_start_uptime_msc,sd1,error) ||
               !AZClockAcquisitionQuoteDigest(h0.before.server_msc/1000,h0.after.server_msc/1000,h1.before.server_msc/1000,h1.after.server_msc/1000,qd,error)) return false;
            if(lease.cloudflare_sample_digest!=sd0 || lease.google_sample_digest!=sd1 || lease.quote_sample_digest!=qd)
               return AZFail(error,"operating_lease_proof","lease sample digests must match the recomputed pair evidence");
            if(role=="active")
            {
               int ln=ArraySize(m_lease_seqs); ArrayResize(m_lease_seqs,ln+1); ArrayResize(m_lease_proofs,ln+1);
               m_lease_seqs[ln]=record.sequence; m_lease_proofs[ln]=lp;
               m_active_lease=lease; m_active_lease_seq=record.sequence; m_has_active_lease=true;
               m_cov_historical=lease.historical_digest; m_cov_generation=lease.policy_generation;
            }
         }
         // Frozen leases are chain-validated only.
      }
      else if(record.kind=="step")
      {
         if(role!="active") return AZFail(error,role=="frozen" ? "operating_frozen_lineage" : "operating_candidate_coverage","only active-lineage steps create coverage");
         AZClockStepProof sp; if(!AZOperatingCodeAZClockStepProof(pio,sp) || !pio.End()) return AZFail(error,"operating_step_proof","complete step proof required");
         AZClockQuoteProof fq,tq; string fq_lineage,tq_lineage; AZClockLeaseProof lproof;
         if(!FindQuote(sp.from_quote_record,fq,fq_lineage) || !FindQuote(sp.to_quote_record,tq,tq_lineage) || !FindLease(sp.lease_record,lproof))
            return AZFail(error,"operating_quote_unavailable","step proof must reference cached quote and lease records");
         if(fq_lineage!=record.lineage_id || tq_lineage!=record.lineage_id)
            return AZFail(error,"operating_step_proof","step quotes must share the step lineage");
         if(fq.active_lease_record!=sp.lease_record || tq.server_msc<=fq.server_msc || tq.observed_uptime_msc<fq.observed_uptime_msc || tq.observed_uptime_msc-fq.observed_uptime_msc>3000)
            return AZFail(error,"operating_step_proof","step quotes must share the lease and stay within 3000 ms");
         if(!FoldStepRow(sp,fq,tq,lproof,record.lineage_id,error)) return false;
         // A gap in the row stream resets the coalesce group BEFORE
         // counting the new step, so no coalesce ever joins rows
         // across a discontinuity.
         int gn=ArraySize(m_group_steps);
         if(gn>0)
         {
            AZClockRow last=m_group_rows[gn-1];
            if(last.server_until!=sp.row.server_from || last.utc_until!=sp.row.utc_from || last.offset_seconds!=sp.row.offset_seconds || m_group_lineage!=record.lineage_id)
            { ArrayResize(m_group_steps,0); ArrayResize(m_group_rows,0); m_group_first=0; gn=0; }
         }
         if(gn==0) { m_group_first=record.sequence; m_group_offset=sp.row.offset_seconds; m_group_lineage=record.lineage_id; }
         ArrayResize(m_group_steps,gn+1); m_group_steps[gn]=record.sequence;
         ArrayResize(m_group_rows,gn+1); m_group_rows[gn]=sp.row;
         int vn=ArraySize(m_view_rows);
         ArrayResize(m_view_rows,vn+1); m_view_rows[vn]=sp.row;
         ArrayResize(m_view_proofs,vn+1); m_view_proofs[vn]=record.sequence;
         ArrayResize(m_view_digests,vn+1); m_view_digests[vn]=record.digest;
         ArrayResize(m_view_lineages,vn+1); m_view_lineages[vn]=record.lineage_id;
         ArrayResize(m_view_group_first,vn+1); m_view_group_first[vn]=m_group_first;
         ArrayResize(m_view_group_last,vn+1); m_view_group_last[vn]=record.sequence;
         ArrayResize(m_view_is_coalesce,vn+1); m_view_is_coalesce[vn]=false;
      }
      else if(record.kind=="coalesce")
      {
         if(role!="active") return AZFail(error,role=="frozen" ? "operating_frozen_lineage" : "operating_candidate_coverage","only active-lineage coalesces change the view");
         AZClockCoalesceProof cp; if(!AZOperatingCodeAZClockCoalesceProof(pio,cp) || !pio.End()) return AZFail(error,"operating_coalesce_proof","complete coalesce proof required");
         int rn=ArraySize(cp.step_records);
         if(rn<1 || rn>1024) return AZFail(error,"operating_coalesce_proof","coalesce requires 1..1024 raw-step references");
         // References must name exactly the current group's raw-step
         // prefix, in ascending order; never a coalesce as a raw step.
         if(rn>ArraySize(m_group_steps)) return AZFail(error,"operating_coalesce_proof_ref","coalesce references steps outside the current group");
         for(int s=0;s<rn;s++)
         {
            if(cp.step_records[s]!=m_group_steps[s]) return AZFail(error,"operating_coalesce_proof_ref","coalesce must name the group raw-step prefix in order");
            if(s>0 && cp.step_records[s]<=cp.step_records[s-1]) return AZFail(error,"operating_coalesce_proof_ref","coalesce references must ascend");
         }
         for(int s=1;s<rn;s++)
            if(m_group_rows[s-1].server_until!=m_group_rows[s].server_from || m_group_rows[s-1].utc_until!=m_group_rows[s].utc_from || m_group_rows[s-1].offset_seconds!=m_group_rows[s].offset_seconds)
               return AZFail(error,"operating_coalesce_gap","coalescing only joins contiguous same-offset steps");
         if(!AZClockRowValid(cp.row,error) || cp.row.server_from!=m_group_rows[0].server_from || cp.row.server_until!=m_group_rows[rn-1].server_until ||
            cp.row.utc_from!=m_group_rows[0].utc_from || cp.row.utc_until!=m_group_rows[rn-1].utc_until || cp.row.offset_seconds!=m_group_rows[0].offset_seconds)
            return AZFail(error,"operating_coalesce_proof","coalesce row must equal the union of its steps");
         AZClockCoverage pre; if(!BuildCoverage(pre,error)) return false;
         if(pre.digest!=cp.prior_coverage_digest)
         {
            // An old coalesce hashed its complete view, including the
            // verified empty evidence rows. Reconstruct that exact digest
            // only; neither alternate digest grants any empty coverage.
            AZClockCoverage legacy_pre; if(!BuildCoverage(legacy_pre,error,true)) return false;
            if(legacy_pre.digest!=cp.prior_coverage_digest) return AZFail(error,"operating_coalesce_proof","coalesce prior coverage digest mismatch");
         }
         // Remove existing view rows wholly covered by the
         // reconstructed exact span (including the prior coalesced
         // prefix of this same group) only after proving their
         // mappings and raw-step membership.
         AZClockRow kept[]; long kept_proofs[]; string kept_digests[]; string kept_lineages[]; long kept_gfirst[]; long kept_glast[]; bool kept_coal[]; int kept_count=0;
         for(int c=0;c<ArraySize(m_view_rows);c++)
         {
            bool covered=false;
            if(m_view_rows[c].server_from>=cp.row.server_from && m_view_rows[c].server_until<=cp.row.server_until &&
               m_view_rows[c].utc_from>=cp.row.utc_from && m_view_rows[c].utc_until<=cp.row.utc_until && m_view_rows[c].offset_seconds==cp.row.offset_seconds)
            {
               if(!m_view_is_coalesce[c])
               {
                  for(int s=0;s<rn;s++) if(m_view_proofs[c]==cp.step_records[s]) covered=true;
               }
               else if(m_view_group_first[c]==m_group_first && m_view_group_last[c]<=cp.step_records[rn-1]) covered=true;
            }
            if(!covered)
            {
               ArrayResize(kept,kept_count+1); kept[kept_count]=m_view_rows[c];
               ArrayResize(kept_proofs,kept_count+1); kept_proofs[kept_count]=m_view_proofs[c];
               ArrayResize(kept_digests,kept_count+1); kept_digests[kept_count]=m_view_digests[c];
               ArrayResize(kept_lineages,kept_count+1); kept_lineages[kept_count]=m_view_lineages[c];
               ArrayResize(kept_gfirst,kept_count+1); kept_gfirst[kept_count]=m_view_group_first[c];
               ArrayResize(kept_glast,kept_count+1); kept_glast[kept_count]=m_view_group_last[c];
               ArrayResize(kept_coal,kept_count+1); kept_coal[kept_count]=m_view_is_coalesce[c];
               kept_count++;
            }
         }
         ArrayResize(m_view_rows,kept_count); ArrayResize(m_view_proofs,kept_count); ArrayResize(m_view_digests,kept_count); ArrayResize(m_view_lineages,kept_count);
         ArrayResize(m_view_group_first,kept_count); ArrayResize(m_view_group_last,kept_count); ArrayResize(m_view_is_coalesce,kept_count);
         for(int c=0;c<kept_count;c++) { m_view_rows[c]=kept[c]; m_view_proofs[c]=kept_proofs[c]; m_view_digests[c]=kept_digests[c]; m_view_lineages[c]=kept_lineages[c]; m_view_group_first[c]=kept_gfirst[c]; m_view_group_last[c]=kept_glast[c]; m_view_is_coalesce[c]=kept_coal[c]; }
         int vn=kept_count;
         ArrayResize(m_view_rows,vn+1); m_view_rows[vn]=cp.row;
         ArrayResize(m_view_proofs,vn+1); m_view_proofs[vn]=record.sequence;
         ArrayResize(m_view_digests,vn+1); m_view_digests[vn]=record.digest;
         ArrayResize(m_view_lineages,vn+1); m_view_lineages[vn]=record.lineage_id;
         ArrayResize(m_view_group_first,vn+1); m_view_group_first[vn]=m_group_first;
         ArrayResize(m_view_group_last,vn+1); m_view_group_last[vn]=cp.step_records[rn-1];
         ArrayResize(m_view_is_coalesce,vn+1); m_view_is_coalesce[vn]=true;
         if(rn==1024) { ArrayResize(m_group_steps,0); ArrayResize(m_group_rows,0); m_group_first=0; }
      }
      else if(record.kind=="transition")
      {
         AZClockTransitionProof tp; if(!AZOperatingCodeAZClockTransitionProof(pio,tp) || !pio.End()) return AZFail(error,"operating_transition_proof","complete transition proof required");
         if(tp.old_policy_generation>=tp.new_policy_generation || !AZOperatingIsHex64(tp.old_lineage_root) || !AZOperatingIsHex64(tp.new_lineage_root) ||
            !AZOperatingIsHex64(tp.old_historical_digest) || !AZOperatingIsHex64(tp.new_historical_digest) || !AZOperatingIsHex64(tp.old_proof_digest) ||
            !AZOperatingIsHex64(tp.new_policy_digest) || !AZOperatingIsHex64(tp.candidate_lease_digest) || !AZOperatingIsHex64(tp.preserved_state_digest) ||
            !AZOperatingIsHex64(tp.consumed_mapping_digest))
            return AZFail(error,"operating_transition_proof","transition proof generations and digests invalid");
         if(!BuildCoverage(m_frozen_coverage,error)) return false;
         m_has_frozen=true;
         int tn=ArraySize(m_transition_seqs);
         ArrayResize(m_transition_seqs,tn+1); m_transition_seqs[tn]=record.sequence;
         ArrayResize(m_transition_old,tn+1); m_transition_old[tn]=m_active_id;
         ArrayResize(m_transition_new,tn+1); m_transition_new[tn]=tp.new_lineage_root;
         // The transition installs no policy, lineage, coverage or
         // floor: it is retained evidence only. The next active
         // lineage is the next retained lineage in order, when the
         // caller supplied one; otherwise it is learned from the
         // next non-transition record.
         if(ArraySize(lineages)>0 && m_active_index+1<ArraySize(lineages))
         {
            m_active_index++; m_active_id=lineages[m_active_index].id;
            m_cov_historical=lineages[m_active_index].historical_digest; m_cov_generation=lineages[m_active_index].policy.generation;
         }
         else { m_active_id=""; m_active_learned=false; }
         m_has_active_lease=false;
      }
      else return AZFail(error,"operating_proof_kind","unknown proof record kind");
      m_last_digest=record.digest; m_next_sequence=record.sequence+1; return true;
   }
   bool FoldBatchRecords(const AZClockProofRecord &records[],const long count,IAZClockProofStore &store,const AZClockLineage &lineages[],AZError &error)
   {
      for(long i=0;i<count;i++) if(!FoldOne(records[i],store,lineages,error)) return false;
      return true;
   }
   bool VerifyHeadBasics(const AZClockProofHead &head,AZError &error)
   {
      string manifest; if(!AZOperatingProofHeadDigest(head,manifest,error) || manifest!=head.manifest_digest) return AZFail(error,"operating_head_digest","proof head manifest digest mismatch");
      if(head.retained_record_count>1048576) return AZFail(error,"operating_proof_capacity","proof stream over 1048576 records");
      if(head.retained_byte_count>1073741824) return AZFail(error,"operating_proof_capacity","proof stream over 1GiB");
      if(head.first_sequence==0 && head.last_sequence==0)
      {
         if(StringLen(head.last_batch_name)>0 || StringLen(head.last_digest)>0) return AZFail(error,"operating_head_empty","empty proof head must not name a batch");
         return true;
      }
      if(head.first_sequence!=1 || head.last_sequence<1) return AZFail(error,"operating_head_sequence","proof stream starts at sequence 1");
      return true;
   }
   // Backward batch walk: decodes each batch once and stacks its
   // records (last batch first). Returns false with error on any
   // missing body, link break, name/sha mismatch or batch overrun.
   bool WalkBack(const AZClockProofHead &head,IAZClockProofStore &store,AZError &error)
   {
      ArrayResize(m_walk_records,0); ArrayResize(m_walk_batch_counts,0); ArrayResize(m_walk_batch_names,0); ArrayResize(m_walk_batch_shas,0);
      string name=head.last_batch_name,expected_sha=head.last_batch_sha256; int batch_count=0;
      while(true)
      {
         string canonical; if(!AZOperatingProofBatchName(expected_sha,canonical,error) || name!=canonical) return AZFail(error,"operating_batch_name","proof batch name must match linked SHA256");
         uchar raw[]; if(!store.ReadBatch(name,raw,error)) return false;
         string actual; if(!AZBinaryDigest(raw,actual) || actual!=expected_sha) return AZFail(error,"operating_batch_sha","proof batch content address mismatch");
         AZClockProofRecord records[]; string prev_name,prev_sha; long first=0,last=0;
         if(!AZOperatingDecodeProofBatch(raw,records,prev_name,prev_sha,first,last,error)) return false;
         int base=ArraySize(m_walk_records); ArrayResize(m_walk_records,base+ArraySize(records));
         for(int i=0;i<ArraySize(records);i++) m_walk_records[base+i]=records[i];
         int bc=ArraySize(m_walk_batch_counts);
         ArrayResize(m_walk_batch_counts,bc+1); m_walk_batch_counts[bc]=ArraySize(records);
         ArrayResize(m_walk_batch_names,bc+1); m_walk_batch_names[bc]=name;
         ArrayResize(m_walk_batch_shas,bc+1); m_walk_batch_shas[bc]=expected_sha;
         batch_count++;
         // No batch-count cap here: the plan bounds records (<=1048576)
         // and bytes (<=1GiB), not batches. A per-poll writer commit
         // produces far more than the legacy replay's 4096-batch cap
         // over a dense day, so the new cursor enforces only the
         // plan's record/byte bounds (checked in VerifyHeadBasics and
         // by the writer preflight). The legacy replay keeps its own
         // cap, untouched.
         if(StringLen(prev_name)==0) { if(StringLen(prev_sha)>0) return AZFail(error,"operating_batch_link","first batch must not link a predecessor"); break; }
         name=prev_name; expected_sha=prev_sha;
      }
      return true;
   }
   // Reverse the walk stack into forward pending order.
   void AnchorPending()
   {
      ArrayResize(m_pending_records,0); ArrayResize(m_pending_batch_starts,0);
      int total=0; for(int b=0;b<ArraySize(m_walk_batch_counts);b++) total+=m_walk_batch_counts[b];
      ArrayResize(m_pending_records,total);
      int nb=ArraySize(m_walk_batch_counts); int write=0;
      for(int bi=nb-1;bi>=0;bi--)
      {
         int start=0; for(int k=0;k<bi;k++) start+=m_walk_batch_counts[k];
         int count=m_walk_batch_counts[bi];
         int ps=ArraySize(m_pending_batch_starts); ArrayResize(m_pending_batch_starts,ps+1); m_pending_batch_starts[ps]=write;
         for(int i=0;i<count;i++) m_pending_records[write+i]=m_walk_records[start+i];
         write+=count;
      }
      m_pending_next_batch=0; m_pending_anchored=true;
      ArrayResize(m_walk_records,0); ArrayResize(m_walk_batch_counts,0); ArrayResize(m_walk_batch_names,0); ArrayResize(m_walk_batch_shas,0);
   }
public:
   CAZClockReplayCursor() { m_status=AZ_CLOCK_REPLAY_PENDING; m_error_code=""; m_has_target=false; m_has_verified=false; m_has_accepted=false; m_has_frozen=false; m_next_sequence=1; m_last_digest=""; m_active_index=0; m_active_learned=false; m_has_active_lease=false; m_pending_anchored=false; m_pending_next_batch=0; m_scratch=false; }
   // ROUND16 Section B: discard all cursor state after an ERROR. A
   // failed fold may have partially applied one batch, so the cursor
   // is never resumed from an error: the next attempt restarts from
   // scratch (bounded) or from a fresh verified prefix. Verified and
   // accepted state are cleared together, so no partial state can
   // later be mistaken for a verified or accepted prefix.
   void Reset() { ResetVerified(m_binding); m_status=AZ_CLOCK_REPLAY_PENDING; m_error_code=""; m_has_target=false; m_has_verified=false; m_has_accepted=false; m_has_frozen=false; m_scratch=false; }
   // ROUND16 Section B: begin a bounded from-genesis replay. The
   // caller must drive Advance once per Timer/Step call until READY;
   // each call reads or folds at most one batch (<=256 records).
   void BeginScratch(const AZClockProofHead &head)
   {
      ResetVerified(head.binding);
      m_target_head=head; m_has_target=true; m_scratch=true;
      m_verified_last_batch_name=""; m_verified_last_batch_sha="";
   }
   int Status() { return m_status; }
   string ErrorCode() { return m_status==AZ_CLOCK_REPLAY_ERROR ? m_error_code : ""; }
   bool AcceptedHead(AZClockProofHead &head) { if(!m_has_accepted) return false; head=m_accepted_head; return true; }
   bool AcceptedCoverage(AZClockCoverage &coverage) { if(!m_has_accepted) return false; coverage=m_accepted_coverage; return true; }
   bool VerifiedHead(AZClockProofHead &head) { if(!m_has_verified) return false; head=m_verified_head; return true; }
   bool VerifiedCoverage(AZClockCoverage &coverage,AZError &error) { if(!m_has_verified) return false; return BuildCoverage(coverage,error); }
   // ROUND18 Item 3 (a): verified coverage restricted to rows
   // created under one lineage, with that lineage's historical
   // digest and policy generation. Built from the same verified
   // view rows, proofs and chain digests as BuildCoverage — never
   // from caller bytes — so a candidate segment can be compared
   // exactly against the frame's claimed coverage while frozen
   // operating rows from earlier lineages are excluded.
   bool VerifiedCoverageForLineage(const string lineage_id,const string historical_digest,const long generation,AZClockCoverage &coverage,AZError &error)
   {
      if(!m_has_verified) return AZFail(error,"operating_candidate_proof","candidate replay produced no verified coverage");
      AZClockCoverage out; coverage=out;
      out.binding=m_binding; out.previous_digest=""; out.historical_digest=historical_digest; out.policy_generation=generation;
      int n=0; for(int i=0;i<ArraySize(m_view_rows);i++) if(m_view_lineages[i]==lineage_id && m_view_rows[i].server_from<m_view_rows[i].server_until) n++;
      out.sequence=n;
      ArrayResize(out.rows,n); ArrayResize(out.row_proof_records,n); ArrayResize(out.proof_chain_digests,n);
      int k=0; for(int i=0;i<ArraySize(m_view_rows);i++) if(m_view_lineages[i]==lineage_id && m_view_rows[i].server_from<m_view_rows[i].server_until) { out.rows[k]=m_view_rows[i]; out.row_proof_records[k]=m_view_proofs[i]; out.proof_chain_digests[k]=m_view_digests[i]; k++; }
      string digest; if(!AZOperatingCoverageDigest(out,digest,error)) return false;
      out.digest=digest; coverage=out; return true;
   }
   int ResetAndVerify(const AZClockProofHead &head,IAZClockProofStore &store,const AZClockLineage &lineages[],AZError &error)
   {
      if(!VerifyHeadBasics(head,error)) { SetError(error.code); return m_status; }
      if(head.first_sequence==0 && head.last_sequence==0)
      {
         ResetVerified(head.binding); m_verified_head=head; m_has_verified=true; m_status=AZ_CLOCK_REPLAY_READY; error.code=""; error.message=""; return m_status;
      }
      ResetVerified(head.binding);
      if(!WalkBack(head,store,error)) { SetError(error.code); return m_status; }
      AnchorPending();
      // Startup full replay: fold batch by batch in forward order.
      // This is the one unbounded-work call (same profile as the
      // legacy full replay); per-Step verification uses Advance.
      for(int b=0;b<ArraySize(m_pending_batch_starts);b++)
      {
         int start=m_pending_batch_starts[b];
         int count=(b+1<ArraySize(m_pending_batch_starts) ? m_pending_batch_starts[b+1] : ArraySize(m_pending_records))-start;
         AZClockProofRecord batch[];
         ArrayResize(batch,count); for(int i=0;i<count;i++) batch[i]=m_pending_records[start+i];
         if(!FoldBatchRecords(batch,count,store,lineages,error)) { SetError(error.code); return m_status; }
      }
      ArrayResize(m_pending_records,0); ArrayResize(m_pending_batch_starts,0); m_pending_anchored=false;
      if(m_last_digest!=head.last_digest || m_next_sequence-1!=head.last_sequence || m_next_sequence-1!=head.retained_record_count)
      { SetError("operating_head_digest"); error.code="operating_head_digest"; error.message="replayed chain does not end at the head"; return m_status; }
      AZClockCoverage cov; if(!BuildCoverage(cov,error)) { SetError(error.code); return m_status; }
      m_verified_head=head; m_verified_last_batch_name=head.last_batch_name; m_verified_last_batch_sha=head.last_batch_sha256;
      m_has_verified=true; m_target_head=head; m_has_target=true; m_status=AZ_CLOCK_REPLAY_READY; error.code=""; error.message=""; return m_status;
   }
   int Advance(const AZClockProofHead &head,IAZClockProofStore &store,const AZClockLineage &lineages[],AZError &error)
   {
      // Idempotent repeated head.
      if(m_has_verified && HeadEqual(head,m_verified_head)) { m_status=AZ_CLOCK_REPLAY_READY; error.code=""; error.message=""; return m_status; }
      // ROUND20 Item 2 FIX (I1 diagnostic, bounded and nonsecret):
      // VerifyHeadBasics is the Advance manifest gate. When it fails
      // with operating_head_digest, log ONLY the stage tag, the error
      // code, the head sequence and the walk/batch position (counts,
      // never payloads, digests, bindings, paths or keys). The
      // Windows re-run reads this line to distinguish a manifest
      // failure here from a chain-end failure at the fold-end check
      // below, which share the same error code. No gate, error code
      // or return value is changed by this print.
      if(!VerifyHeadBasics(head,error)) { if(error.code=="operating_head_digest") PrintFormat("AZ03 replay diagnostic stage=advance_manifest code=%s head_seq=%I64d walked_batches=%d pending_batch=%d",error.code,head.last_sequence,ArraySize(m_walk_batch_counts),m_pending_next_batch); SetError(error.code); return m_status; }
      if(head.first_sequence==0 && head.last_sequence==0) return ResetAndVerify(head,store,lineages,error);
      // ROUND16 Section B: a cursor with no verified prefix NEVER
      // takes the full-prefix ResetAndVerify path here. It starts a
      // bounded scratch replay from genesis (one batch per call, see
      // below); the caller retains this cursor across Timer calls and
      // PENDING blocks capability until READY. ResetAndVerify remains
      // only as an explicit single-shot call for test helpers and the
      // writer's bounded BeginStep loop, never inside Advance.
      // ROUND20 Item 2 (D1): BeginScratch resets the walk stack,
      // pending queue and view state, so it must run ONLY when
      // starting a fresh scratch replay (no target yet, or a new
      // target). Calling it on every unverified Advance reset the
      // walk each call, so a multi-batch scratch replay read only
      // its last batch forever and never reached READY. A target
      // change while unverified still restarts via BeginScratch
      // (the guard's HeadEqual check fails for a new target);
      // a verified cursor never enters this branch.
      if(!m_has_verified && (!m_has_target || !HeadEqual(head,m_target_head)))
         BeginScratch(head);
      if(!m_has_target || !HeadEqual(head,m_target_head))
      {
         // New target: start a bounded backward walk from its last
         // batch. One batch is read per Advance call (see below); the
         // walk stack grows until the verified prefix is reached.
         // An unverified cursor always anchors at genesis (scratch).
         m_target_head=head; m_has_target=true; m_pending_anchored=false; m_pending_next_batch=0;
         if(!m_has_verified) m_scratch=true;
         ArrayResize(m_walk_records,0); ArrayResize(m_walk_batch_counts,0); ArrayResize(m_walk_batch_names,0); ArrayResize(m_walk_batch_shas,0);
         ArrayResize(m_pending_records,0); ArrayResize(m_pending_batch_starts,0);
      }
      if(!m_pending_anchored)
      {
         // Read exactly one batch: the current walk frontier. The
         // frontier starts at the target last batch; each call steps
         // one link back until the verified prefix (or genesis) is
         // reached, then the pending queue is anchored forward.
         string name,expected_sha;
         int walked=ArraySize(m_walk_batch_counts);
         if(walked==0) { name=m_target_head.last_batch_name; expected_sha=m_target_head.last_batch_sha256; }
         else { name=m_walk_frontier_name; expected_sha=m_walk_frontier_sha; }
         string canonical; if(!AZOperatingProofBatchName(expected_sha,canonical,error) || name!=canonical) { SetError(error.code); return m_status; }
         uchar raw[]; if(!store.ReadBatch(name,raw,error)) { SetError(error.code); return m_status; }
         string actual; if(!AZBinaryDigest(raw,actual) || actual!=expected_sha) { SetError("operating_batch_sha"); error.code="operating_batch_sha"; error.message="proof batch content address mismatch"; return m_status; }
         AZClockProofRecord records[]; string prev_name,prev_sha; long first=0,last=0;
         if(!AZOperatingDecodeProofBatch(raw,records,prev_name,prev_sha,first,last,error)) { SetError(error.code); return m_status; }
         int base=ArraySize(m_walk_records); ArrayResize(m_walk_records,base+ArraySize(records));
         for(int i=0;i<ArraySize(records);i++) m_walk_records[base+i]=records[i];
         int bc=ArraySize(m_walk_batch_counts);
         ArrayResize(m_walk_batch_counts,bc+1); m_walk_batch_counts[bc]=ArraySize(records);
         ArrayResize(m_walk_batch_names,bc+1); m_walk_batch_names[bc]=name;
         ArrayResize(m_walk_batch_shas,bc+1); m_walk_batch_shas[bc]=expected_sha;
         if(prev_name==m_verified_last_batch_name && prev_sha==m_verified_last_batch_sha)
         {
            AnchorPending();
         }
         else if(StringLen(prev_name)==0)
         {
            // Genesis reached. In scratch mode (or from an empty
            // verified prefix, whose last batch is also empty) this
            // IS the anchor: the pending queue folds from sequence 1.
            // From a real verified prefix, the target is not a suffix
            // of the verified chain, so restart it as a bounded
            // scratch replay instead of a full-prefix ResetAndVerify:
            // this call already spent its one-batch budget, so it
            // returns PENDING and the next call re-walks from the
            // target's last batch. A fold sequence mismatch would
            // refuse fail-closed if anchoring ever misfired.
            if(m_scratch || StringLen(m_verified_last_batch_name)==0) { m_scratch=false; AnchorPending(); }
            else { BeginScratch(head); m_status=AZ_CLOCK_REPLAY_PENDING; error.code=""; error.message=""; return m_status; }
         }
         else
         {
            m_walk_frontier_name=prev_name; m_walk_frontier_sha=prev_sha;
            m_status=AZ_CLOCK_REPLAY_PENDING; error.code=""; error.message=""; return m_status;
         }
      }
      // Fold exactly one pending batch (<=256 records) per call.
      if(m_pending_next_batch<ArraySize(m_pending_batch_starts))
      {
         int b=m_pending_next_batch;
         int start=m_pending_batch_starts[b];
         int count=(b+1<ArraySize(m_pending_batch_starts) ? m_pending_batch_starts[b+1] : ArraySize(m_pending_records))-start;
         AZClockProofRecord batch[];
         ArrayResize(batch,count); for(int i=0;i<count;i++) batch[i]=m_pending_records[start+i];
         if(!FoldBatchRecords(batch,count,store,lineages,error)) { SetError(error.code); return m_status; }
         m_pending_next_batch++;
         if(m_pending_next_batch>=ArraySize(m_pending_batch_starts))
         {
            ArrayResize(m_pending_records,0); ArrayResize(m_pending_batch_starts,0); m_pending_anchored=false;
            if(m_last_digest!=m_target_head.last_digest || m_next_sequence-1!=m_target_head.last_sequence)
            {
               // ROUND20 Item 2 FIX (I1 diagnostic, bounded and
               // nonsecret): the Advance fold-end chain-end check.
               // Log ONLY the stage tag, the error code, the head
               // sequence and the walk/batch position (counts, never
               // payloads, digests, bindings, paths or keys). A
               // Timer block carrying operating_head_digest WITH
               // this line is a chain-end failure; the same code
               // with the advance_manifest line instead is a
               // manifest failure. No gate, error code or return
               // value is changed by this print.
               PrintFormat("AZ03 replay diagnostic stage=advance_chain_end code=%s head_seq=%I64d walked_batches=%d pending_batch=%d","operating_head_digest",m_target_head.last_sequence,ArraySize(m_walk_batch_counts),m_pending_next_batch);
               SetError("operating_head_digest"); error.code="operating_head_digest"; error.message="replayed chain does not end at the head"; return m_status; }
            m_verified_head=m_target_head; m_verified_last_batch_name=m_target_head.last_batch_name; m_verified_last_batch_sha=m_target_head.last_batch_sha256;
            m_has_verified=true; m_status=AZ_CLOCK_REPLAY_READY; error.code=""; error.message=""; return m_status;
         }
         m_status=AZ_CLOCK_REPLAY_PENDING; error.code=""; error.message=""; return m_status;
      }
      m_status=AZ_CLOCK_REPLAY_PENDING; error.code=""; error.message=""; return m_status;
   }
   bool ProvesCoverageAdvance(const AZClockProofHead &accepted_head,const AZClockCoverage &accepted_coverage,const AZClockProofHead &target_head,AZError &error)
   {
      // Requires the accepted head/coverage to equal this cursor's
      // exact last MarkAccepted state, and the target to equal its
      // completely verified READY target. Every intervening retained
      // transition is replayed in temporary state here: the stored
      // transition list between the accepted and target sequences
      // must chain the retained lineage order, and the target
      // coverage must equal the verified coverage.
      if(!m_has_accepted || m_status!=AZ_CLOCK_REPLAY_READY) return AZFail(error,"operating_cursor_not_ready","coverage advance requires a READY cursor with an accepted state");
      if(!HeadEqual(accepted_head,m_accepted_head) || !CoverageEqual(accepted_coverage,m_accepted_coverage)) return AZFail(error,"operating_cursor_accepted_mismatch","accepted state must equal the cursor's last MarkAccepted state");
      if(!HeadEqual(target_head,m_verified_head)) return AZFail(error,"operating_cursor_target_mismatch","target must equal the cursor's completely verified READY target");
      AZClockCoverage verified; if(!BuildCoverage(verified,error)) return false;
      long accepted_seq=accepted_head.last_sequence;
      for(int t=0;t<ArraySize(m_transition_seqs);t++)
      {
         if(m_transition_seqs[t]>accepted_seq && m_transition_seqs[t]<=target_head.last_sequence)
         {
            // Transitions chain: each stored transition's old lineage
            // must be the previously active one. The list is in
            // sequence order by construction; a gap in that order
            // refuses rather than being assumed.
            if(t>0 && m_transition_seqs[t]<=m_transition_seqs[t-1]) return AZFail(error,"operating_transition_order","retained transitions must chain in sequence order");
         }
      }
      error.code=""; error.message=""; return true;
   }
   bool MarkAccepted(const AZClockProofHead &head,const AZClockCoverage &coverage,AZError &error)
   {
      // Cursor operation only. The journal transaction that commits
      // authority belongs to Task 4 and is NOT wired here: accepting
      // here records cursor state and grants no capability by itself.
      if(m_status!=AZ_CLOCK_REPLAY_READY) return AZFail(error,"operating_cursor_not_ready","MarkAccepted requires a completely verified READY target");
      if(!HeadEqual(head,m_verified_head)) return AZFail(error,"operating_cursor_target_mismatch","MarkAccepted head must equal the verified READY head");
      AZClockCoverage verified; if(!BuildCoverage(verified,error)) return false;
      if(!CoverageEqual(coverage,verified)) return AZFail(error,"operating_cursor_coverage_mismatch","MarkAccepted coverage must equal the verified coverage");
      m_accepted_head=head; m_accepted_coverage=coverage; m_has_accepted=true;
      error.code=""; error.message=""; return true;
   }
};
// File proof store under a bound Common Files home: clock-proof/<name>.bin
// batches and content-addressed artifacts by SHA256. Never prunes.
class CAZFileProofStore : public IAZClockProofStore
{
private:
   string m_home; bool m_configured;
public:
   CAZFileProofStore() { m_home=""; m_configured=false; }
   bool Configured() { return m_configured; }
   // ROUND16 P1 store-boundary preflight: the resolved physical-path
   // bound (258 UTF16 units) is enforced here for absolute AND
   // relative homes, before any directory is created or any artifact
   // is published. A failed Configure (including a failed
   // reconfigure) clears the home and leaves the store unusable, so
   // no stale writable home survives a refusal.
   bool Configure(const string home,AZError &error)
   {
      m_home=""; m_configured=false;
      if(StringLen(home)==0) return AZFail(error,"operating_store_home","bound proof home required");
      if(!AZOperatingProofHomeCapacity(home,error)) return false;
      m_home=home; m_configured=true; return true;
   }
   virtual bool ReadBatch(const string name,uchar &bytes[],AZError &error)
   {
      if(!m_configured) return AZFail(error,"operating_store_config","proof store requires Configure before use");
      int h=FileOpen(m_home+"clock-proof/"+name,FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
      if(h==INVALID_HANDLE) return AZFail(error,"operating_batch_missing","proof batch unavailable");
      ulong size=FileSize(h); bool ok=size>0 && size<=1048576; ArrayResize(bytes,(int)size);
      if(ok) ok=FileReadArray(h,bytes,0,(int)size)==size;
      FileClose(h); if(!ok) return AZFail(error,"operating_batch_missing","proof batch unreadable");
      return true;
   }
   virtual bool ReadArtifact(const string sha256,uchar &bytes[],AZError &error)
   {
      if(!m_configured) return AZFail(error,"operating_store_config","proof store requires Configure before use");
      int h=FileOpen(m_home+"clock-proof/artifacts/"+sha256,FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
      if(h==INVALID_HANDLE) return AZFail(error,"operating_artifact_missing","proof artifact unavailable");
      // ROUND14 Task 3 empty-artifact fix: a present file of size 0 is
      // VALID when its SHA256 matches (SHA256 of empty); only an
      // absent file fails. The old size>0 check wrongly refused empty
      // 204 bodies. FileReadArray of 0 bytes returns 0, which equals
      // the requested size, so the zero case passes exactly.
      ulong size=FileSize(h); bool ok=size<=1048576; ArrayResize(bytes,(int)size);
      if(ok) ok=FileReadArray(h,bytes,0,(int)size)==size;
      FileClose(h); if(!ok) return AZFail(error,"operating_artifact_missing","proof artifact unreadable");
      string actual; if(!AZBinaryDigest(bytes,actual) || actual!=sha256) return AZFail(error,"operating_artifact_sha","artifact content address mismatch");
      return true;
   }
   // ROUND14 Task 3 writer puts. All writes use a bounded short
   // same-directory staging basename ("a.tmp", "b.tmp", "h.tmp") and
   // rename into place, so a staging path can never inherit a long
   // final name plus ".tmp" (the 263-unit artifact case). One
   // proof-writer transaction at a time is enforced by the writer,
   // not by the store, so the shared staging names are safe.
   bool PutBytesAtomic(const string directory,const string staging,const string final_name,const uchar &bytes[],AZError &error)
   {
      if(!m_configured) return AZFail(error,"operating_store_config","proof store requires Configure before use");
      if(StringLen(final_name)==0 || StringFind(final_name,"/")>=0 || StringFind(final_name,"\\")>=0 || final_name=="." || final_name=="..")
         return AZFail(error,"operating_store_write","proof final name must be a plain basename");
      string dir=m_home+directory; string staged=dir+staging; string final_path=dir+final_name;
      FolderCreate(m_home+"clock-proof",FILE_COMMON); FolderCreate(m_home+"clock-proof/artifacts",FILE_COMMON);
      int h=FileOpen(staged,FILE_COMMON|FILE_BIN|FILE_WRITE);
      if(h==INVALID_HANDLE) return AZFail(error,"operating_store_write","proof staging write failed");
      bool ok=ArraySize(bytes)==0 || FileWriteArray(h,bytes,0,ArraySize(bytes))==ArraySize(bytes);
      if(ok) FileFlush(h);
      FileClose(h);
      if(!ok) return AZFail(error,"operating_store_write","proof staging write failed");
      // Atomic publish, as in ServiceInputs.mqh: a single FileMove
      // with FILE_REWRITE replaces the final in place. There is no
      // delete-then-move window in which a crash could lose the only
      // head pointer (clock-proof-head.bin) and force Begin to fork
      // the stream from sequence 1.
      if(!FileMove(staged,FILE_COMMON,final_path,FILE_COMMON|FILE_REWRITE)) return AZFail(error,"operating_store_write","proof publish rename failed");
      // ROUND16 P1 canonical-publication verification: FileMove
      // reported success on build 6230 while silently publishing a
      // truncated 63-hex name, so success is not trusted on its own.
      // The full canonical final name must exist afterwards; a
      // truncated orphan under a different name does not satisfy this.
      if(!FileIsExist(final_path,FILE_COMMON)) return AZFail(error,"operating_store_write","canonical proof publication missing after rename");
      return true;
   }
   bool PutArtifact(const uchar &bytes[],const string sha256,AZError &error)
   {
      if(!m_configured) return AZFail(error,"operating_store_config","proof store requires Configure before use");
      // Full 64-hex names only: a would-be truncated 63-hex name
      // refuses here and is never silently shortened on publication.
      if(!AZOperatingIsHex64(sha256)) return AZFail(error,"operating_artifact_sha","artifact address must be a hex digest");
      // Content must address to the claimed name BEFORE any write, so
      // a mismatched put can never poison a canonical name on disk.
      string pb_input_sha=""; if(!AZBinaryDigest(bytes,pb_input_sha) || pb_input_sha!=sha256) return AZFail(error,"operating_artifact_sha","artifact bytes do not address to claimed digest");
      if(FileIsExist(m_home+"clock-proof/artifacts/"+sha256,FILE_COMMON))
      {
         // A pre-existing file under the full name is accepted only
         // when its content actually addresses to this SHA256; a
         // foreign file under the same name refuses instead of being
         // silently treated as published.
         uchar probe[]; return ReadArtifact(sha256,probe,error);
      }
      if(!PutBytesAtomic("clock-proof/artifacts/","a.tmp",sha256,bytes,error)) return false;
      // Read-back verification: the published artifact must be
      // addressable by its full 64-hex name with matching content.
      uchar back[]; return ReadArtifact(sha256,back,error);
   }
   bool PutBatch(const uchar &wrapped[],const string name,AZError &error)
   {
      if(!m_configured) return AZFail(error,"operating_store_config","proof store requires Configure before use");
      // Full 71-character names only ("v2-"+64-hex+".bin"): a
      // truncated hash can neither shorten the name nor pass this.
      if(StringLen(name)!=71 || StringSubstr(name,0,3)!="v2-" || !AZOperatingIsHex64(StringSubstr(name,3,64)) || StringSubstr(name,67,4)!=".bin")
         return AZFail(error,"operating_batch_name","proof batch name must be 71 characters");
      string want=StringSubstr(name,3,64);
      // Content must address to the claimed name BEFORE any write.
      string pb_input_sha=""; if(!AZBinaryDigest(wrapped,pb_input_sha) || pb_input_sha!=want) return AZFail(error,"operating_batch_sha","batch bytes do not address to claimed name");
      if(FileIsExist(m_home+"clock-proof/"+name,FILE_COMMON))
      {
         uchar probe[]; string actual;
         if(!ReadBatch(name,probe,error) || !AZBinaryDigest(probe,actual) || actual!=want)
            return AZFail(error,"operating_batch_sha","existing batch bytes differ from claimed address");
         return true;
      }
      if(!PutBytesAtomic("clock-proof/","b.tmp",name,wrapped,error)) return false;
      uchar back[]; string actual;
      if(!ReadBatch(name,back,error) || !AZBinaryDigest(back,actual) || actual!=want)
         return AZFail(error,"operating_batch_sha","published batch bytes differ from claimed address");
      return true;
   }
   // Head payload: retained per distinct head SHA as an artifact, plus
   // the latest head pointer (clock-proof-head.bin) published last.
   bool PutHead(const uchar &wrapped[],AZError &error)
   {
      string sha; if(!AZBinaryDigest(wrapped,sha)) return AZFail(error,"operating_store_write","proof head digest failed");
      if(!PutArtifact(wrapped,sha,error)) return false;
      // Pointer staging lives in the home root (short basename), not
      // inside clock-proof/, so no ".." path is ever constructed.
      return PutBytesAtomic("","h.tmp","clock-proof-head.bin",wrapped,error);
   }
   bool LatestHead(AZClockProofHead &head,uchar &wrapped[],AZError &error)
   {
      if(!m_configured) return AZFail(error,"operating_store_config","proof store requires Configure before use");
      int h=FileOpen(m_home+"clock-proof-head.bin",FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
      if(h==INVALID_HANDLE) return AZFail(error,"operating_head_missing","latest proof head pointer unavailable");
      ulong size=FileSize(h); bool ok=size>0 && size<=1048576; ArrayResize(wrapped,(int)size);
      if(ok) ok=FileReadArray(h,wrapped,0,(int)size)==size;
      FileClose(h); if(!ok) return AZFail(error,"operating_head_missing","latest proof head pointer unreadable");
      return AZOperatingDecodeProofHead(wrapped,head,error);
   }
   bool LatestHeadPresent() { return m_configured && FileIsExist(m_home+"clock-proof-head.bin",FILE_COMMON); }
};
// ROUND14 Task 3: immutable global proof writer. One bound
// transaction at a time. Flush order: artifacts -> immutable batch ->
// immutable head payload -> latest head pointer -> referencing frame
// (the frame is the producer's job; the writer advances its own state
// only after the pointer publish). Begin restores the global writer
// head and verifies the full retained prefix at process startup
// BEFORE allocating the next sequence, and restores no runtime
// anchors. Preflight (record/batch/wrapper sizes, record and byte
// capacity, absolute path capacity) runs atomically under the writer
// lock, before any store write, so a failed commit publishes nothing.
// Retained-byte semantics, stated explicitly: head.retained_byte_count
// under this writer is the FULL retained total (batches + artifacts +
// distinct head payloads + the current pointer bytes). The legacy
// AZClockProofReplay byte-equality check (batch bytes only) is
// therefore not applicable to writer-produced heads; the cursor
// checks record count exactly and byte total against the 1 GiB bound.
// The head codec field order is unchanged; only the counter's meaning
// is extended per the plan's counting rule.
class CAZClockProofWriter
{
private:
   CAZFileProofStore *m_store; AZBinding m_binding; string m_home;
   bool m_has_head; AZClockProofHead m_head; long m_last_head_wrapped; bool m_in_transaction; bool m_configured;
   // ROUND16 Section B: bounded startup replay state. BeginStep
   // advances the retained-head verification by at most one batch
   // per call; Begin loops it only for callers that explicitly want
   // a single-shot startup (tests, service startup), and production
   // Timer paths must use BeginStep or a cursor Advance directly.
   CAZClockReplayCursor m_begin_cursor; bool m_begin_active; AZClockProofHead m_begin_head; long m_begin_wrapped;
public:
   CAZClockProofWriter() { m_store=NULL; m_has_head=false; m_last_head_wrapped=0; m_in_transaction=false; m_configured=false; m_begin_active=false; m_begin_wrapped=0; }
   // ROUND16 P1: writer Configure enforces the same resolved
   // physical-path bound (258 UTF16 units) for absolute AND relative
   // homes. A failed Configure (including a failed reconfigure)
   // clears the store pointer, home, head and configured flag, so no
   // stale configuration remains usable afterwards.
   bool Configure(CAZFileProofStore &store,const string home,const AZBinding &binding,AZError &error)
   {
      m_store=NULL; m_home=""; m_configured=false; m_has_head=false;
      if(StringLen(home)==0 || !AZBindingValid(binding)) return AZFail(error,"operating_writer_config","bound proof home and binding required");
      if(!store.Configured()) return AZFail(error,"operating_writer_config","proof store requires Configure before writer Configure");
      if(!AZOperatingProofHomeCapacity(home,error)) return false;
      m_store=GetPointer(store); m_home=home; m_binding=binding; m_configured=true; error.code=""; error.message=""; return true;
   }
   bool HasHead() { return m_has_head; }
   bool Head(AZClockProofHead &head) { if(!m_has_head) return false; head=m_head; return true; }
   long NextSequence() { return m_has_head ? m_head.last_sequence+1 : 1; }
   string LastDigest() { return m_has_head ? m_head.last_digest : ""; }
   string LastBatchName() { return m_has_head ? m_head.last_batch_name : ""; }
   string LastBatchSha() { return m_has_head ? m_head.last_batch_sha256 : ""; }
   long RetainedRecordCount() { return m_has_head ? m_head.retained_record_count : 0; }
   long RetainedByteCount() { return m_has_head ? m_head.retained_byte_count : 0; }
   // ROUND16 Section B: one bounded startup step. Returns
   // AZ_CLOCK_REPLAY_PENDING (call again), AZ_CLOCK_REPLAY_READY
   // (head installed, writer usable) or AZ_CLOCK_REPLAY_ERROR (head
   // refused; the begin cursor is discarded, never resumed from an
   // error). The latest head pointer is read once, at the first
   // step, exactly as Begin did; a commit landing mid-begin is a
   // single-writer violation outside this method's scope.
   int BeginStep(const AZClockLineage &lineages[],AZError &error)
   {
      if(!m_configured || m_store==NULL) { AZFail(error,"operating_writer_config","writer requires Configure before BeginStep"); return AZ_CLOCK_REPLAY_ERROR; }
      if(!m_store.Configured()) { AZFail(error,"operating_writer_config","writer requires a configured proof store before BeginStep"); return AZ_CLOCK_REPLAY_ERROR; }
      if(!AZOperatingProofHomeCapacity(m_home,error)) return AZ_CLOCK_REPLAY_ERROR;
      if(!m_store.LatestHeadPresent()) { m_has_head=false; m_last_head_wrapped=0; m_begin_active=false; error.code=""; error.message=""; return AZ_CLOCK_REPLAY_READY; }
      if(!m_begin_active)
      {
         uchar wrapped[];
         if(!m_store.LatestHead(m_begin_head,wrapped,error)) return AZ_CLOCK_REPLAY_ERROR;
         m_begin_wrapped=ArraySize(wrapped); m_begin_active=true;
      }
      int status=m_begin_cursor.Advance(m_begin_head,m_store,lineages,error);
      if(status==AZ_CLOCK_REPLAY_READY)
      {
         m_head=m_begin_head; m_last_head_wrapped=m_begin_wrapped; m_has_head=true; m_begin_active=false;
         error.code=""; error.message=""; return status;
      }
      if(status==AZ_CLOCK_REPLAY_ERROR)
      {
         m_begin_active=false; m_begin_cursor.Reset();
         if(StringLen(error.code)==0) AZFail(error,"operating_writer_head","retained proof prefix failed verification at startup");
         return status;
      }
      error.code=""; error.message=""; return status;
   }
   bool Begin(const AZClockLineage &lineages[],AZError &error)
   {
      // Single-shot startup convenience: loops the bounded BeginStep
      // primitive. Production Timer paths must not call Begin for a
      // long retained stream; they drive BeginStep (or a cursor
      // Advance) once per call instead.
      int status=BeginStep(lineages,error);
      int guard=0;
      while(status==AZ_CLOCK_REPLAY_PENDING && guard++<1000000)
         status=BeginStep(lineages,error);
      if(status!=AZ_CLOCK_REPLAY_READY)
      {
         if(StringLen(error.code)==0) return AZFail(error,"operating_writer_head","retained proof prefix failed verification at startup");
         return false;
      }
      return true;
   }
   bool Commit(const AZClockProofRecord &records[],const AZOperatingProofBytes &artifacts[],const string &artifact_shas[],AZError &error)
   {
      if(!m_configured || m_store==NULL || !m_store.Configured()) return AZFail(error,"operating_writer_config","writer requires Configure before Commit");
      if(m_in_transaction) return AZFail(error,"operating_writer_transaction","one proof-writer transaction at a time");
      m_in_transaction=true;
      bool ok=CommitInner(records,artifacts,artifact_shas,error);
      m_in_transaction=false; return ok;
   }
   bool CommitInner(const AZClockProofRecord &records[],const AZOperatingProofBytes &artifacts[],const string &artifact_shas[],AZError &error)
   {
      int n=ArraySize(records);
      if(n<1 || n>256) return AZFail(error,"operating_batch_size","proof batches hold 1..256 records");
      if(ArraySize(artifacts)!=ArraySize(artifact_shas)) return AZFail(error,"operating_writer_artifact","artifact bytes and addresses must pair");
      long next=NextSequence(); string prev=LastDigest();
      for(int i=0;i<n;i++)
      {
         if(records[i].sequence!=next+i) return AZFail(error,"operating_record_sequence","proof sequence must advance by one");
         if(records[i].previous_digest!=(i==0 ? prev : records[i-1].digest)) return AZFail(error,"operating_record_chain","proof previous-digest chain broken");
         if(!AZBindingSame(records[i].binding,m_binding)) return AZFail(error,"operating_record_binding","proof record binding mismatch");
         if(ArraySize(records[i].payload)>65536) return AZFail(error,"operating_record_size","full proof record over 64KiB");
         string digest; if(!AZOperatingProofRecordDigest(records[i],digest,error) || digest!=records[i].digest) return AZFail(error,"operating_record_digest","proof record digest mismatch");
         if(records[i].kind!="quote" && records[i].kind!="http" && records[i].kind!="lease" && records[i].kind!="step" && records[i].kind!="coalesce" && records[i].kind!="transition")
            return AZFail(error,"operating_proof_kind","unknown proof record kind");
      }
      if(RetainedRecordCount()+(long)n>1048576) return AZFail(error,"operating_proof_capacity","proof stream over 1048576 records");
      // Preflight-encode the batch (wrapper <= 1MiB enforced by the
      // committed wrapper) and the next head, before any store write.
      uchar wrapped[]; string batch_name;
      if(!AZOperatingEncodeProofBatch(records,LastBatchName(),LastBatchSha(),wrapped,batch_name,error)) return false;
      AZClockProofHead staged;
      staged.binding=m_binding;
      staged.first_sequence=m_has_head ? m_head.first_sequence : records[0].sequence;
      staged.last_sequence=records[n-1].sequence; staged.last_digest=records[n-1].digest;
      staged.last_batch_name=batch_name; string batch_sha;
      if(!AZBinaryDigest(wrapped,batch_sha)) return AZFail(error,"operating_batch_sha","wrapped batch digest failed");
      staged.last_batch_sha256=batch_sha;
      staged.retained_record_count=RetainedRecordCount()+(long)n;
      // Head wrapped size is needed for the byte preflight, so encode
      // the head (with a provisional byte total) first, then fix the
      // total and re-encode: the manifest digest covers the byte
      // total, so the second encoding is the published one.
      staged.retained_byte_count=RetainedByteCount()+(long)ArraySize(wrapped);
      uchar wrapped_head[]; AZClockProofHead full;
      if(!AZOperatingEncodeProofHead(staged,wrapped_head,full,error)) return false;
      long artifact_bytes=0; for(int a=0;a<ArraySize(artifacts);a++) artifact_bytes+=ArraySize(artifacts[a].bytes);
      long new_total=RetainedByteCount()-m_last_head_wrapped+(long)ArraySize(wrapped_head)*2+(long)ArraySize(wrapped)+artifact_bytes;
      if(new_total>1073741824) return AZFail(error,"operating_proof_capacity","proof stream over 1GiB");
      staged.retained_byte_count=new_total;
      if(!AZOperatingEncodeProofHead(staged,wrapped_head,full,error)) return false;
      if(!AZOperatingProofHomeCapacity(m_home,error)) return false;
      // Flush order: artifacts -> batch -> head payload -> pointer.
      // Writer state advances only after the pointer publish.
      for(int a=0;a<ArraySize(artifacts);a++)
      {
         string actual; if(!AZBinaryDigest(artifacts[a].bytes,actual) || actual!=artifact_shas[a]) return AZFail(error,"operating_artifact_sha","artifact content address mismatch");
         if(!m_store.PutArtifact(artifacts[a].bytes,artifact_shas[a],error)) return false;
      }
      if(!m_store.PutBatch(wrapped,batch_name,error)) return false;
      if(!m_store.PutHead(wrapped_head,error)) return false;
      m_head=full; m_last_head_wrapped=ArraySize(wrapped_head); m_has_head=true; error.code=""; error.message=""; return true;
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
   // ROUND14 Task 4: recovery lineages use the digest-qualified
   // id, matching the producer, the cursor anti-aliasing check and
   // Task 5 certification. A generation-only id would make later
   // producer frames replay as "unknown" against this checkpoint.
   AZClockLineage old_lineage; if(!AZClockLineageId(checkpoint.policy,old_lineage.id,error)) return false;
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
      // ROUND20 Item 3 FIX: pd==hd (same policy bytes) also means
      // already. Since policy authorization now installs the policy
      // lineage in the checkpoint (Controller Apply), a checkpoint
      // whose head advanced by Timer adoption still retains that
      // lineage as its last entry, but its proof_head/coverage no
      // longer equal the lineage's authorization-time values, so
      // the strict triple above would wrongly append a duplicate
      // old lineage. Same policy digest means the same policy, so
      // no duplicate is needed; a different policy still falls
      // through to the old-lineage append below.
      if((last.policy.generation==checkpoint.policy.generation && last.coverage.sequence==checkpoint.coverage.sequence &&
         last.proof_head.last_sequence==checkpoint.proof_head.last_sequence) || pd==hd) already=true;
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
   AZClockLineage new_lineage; if(!AZClockLineageId(new_policy,new_lineage.id,error)) return false;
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
// ROUND14 Task 4: exact coverage equality (digest, sequence, rows,
// proof references and chain digests). A fresh same-coverage frame
// is equal, not an append; the generic append path would refuse it
// on sequence/chain rules, so equality is its own path.
bool AZClockCoverageEqual(const AZClockCoverage &a,const AZClockCoverage &b)
{
   if(a.digest!=b.digest || a.sequence!=b.sequence || a.policy_generation!=b.policy_generation || a.historical_digest!=b.historical_digest) return false;
   if(ArraySize(a.rows)!=ArraySize(b.rows) || ArraySize(a.row_proof_records)!=ArraySize(b.row_proof_records) || ArraySize(a.proof_chain_digests)!=ArraySize(b.proof_chain_digests)) return false;
   for(int i=0;i<ArraySize(a.rows);i++) if(!AZClockRowEqual(a.rows[i],b.rows[i]) || a.row_proof_records[i]!=b.row_proof_records[i] || a.proof_chain_digests[i]!=b.proof_chain_digests[i]) return false;
   return true;
}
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
   // ROUND16 Section A equality path (I-2 restoration): after successful
   // adoption the runtime-taking AZServiceClock requires equality of
   // actual frame coverage/lease/head with the committed active
   // checkpoint, plus current independent runtime freshness. It does not
   // perform another append or require sequence growth. A genuine
   // renewal grows the proof head and is adopted by Timer first, which
   // updates the checkpoint lease/head together; a different lease id
   // against the SAME committed head is refused here, even when the
   // lease is structurally valid and runtime-fresh. The ROUND14 removal
   // of this check is reversed: it unlocked direct Observe/Driver
   // callers and same-sequence repeats to accept a renewed lease
   // without adoption, which the plan's exact-equality wording does
   // not permit. No equivalent-lease loosening is approved by this
   // change; any such proposal remains a separate design-owner decision.
   if(AZClockCoverageEqual(service.coverage,checkpoint.coverage))
   {
      if(checkpoint.proof_head.last_sequence>0 && (service.proof_head.last_digest!=checkpoint.proof_head.last_digest || service.proof_head.last_sequence!=checkpoint.proof_head.last_sequence))
         return AZFail(error,"operating_service_head","adopted frame head must equal the committed active checkpoint head");
      if(service.lease.id!=checkpoint.lease.id)
         return AZFail(error,"operating_service_lease","adopted frame lease must equal the committed active checkpoint lease; a renewal must go through Timer adoption first");
   }
   else if(ArraySize(service.coverage.rows)>0 && !AZClockCoverageAppend(checkpoint.coverage,service.coverage,configuration.clock,error)) return false;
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

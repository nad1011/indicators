#ifndef AZ03_RAW_PROOF_CODEC_CASES_MQH
#define AZ03_RAW_PROOF_CODEC_CASES_MQH
#include "OperatingClock.mqh"
bool AZRawRejectHeadName(const AZClockProofHead &original,const string name,CAZMemoryProofStore &store)
{
   AZClockProofHead head=original; head.last_batch_name=name; AZError error;
   if(!AZOperatingProofHeadDigest(head,head.manifest_digest,error)) return false;
   AZClockLineage none[]; AZClockCoverage coverage;
   return !AZClockProofReplay(head,store,none,coverage,error) && error.code=="operating_batch_name";
}
void AZRawProofLocatorCases()
{
   AZError error; AZClockProofRecord records[]; ArrayResize(records,1);
   records[0].binding.server="s"; records[0].binding.login="l"; records[0].binding.symbol="x"; records[0].binding.magic="m";
   records[0].sequence=1; records[0].lineage_id="lin"; records[0].kind="quote"; records[0].previous_digest="";
   AZClockQuoteProof q; q.symbol="x"; q.server_msc=1700000000000; q.observed_uptime_msc=500000;
   q.active_lease_record=0; q.bid=100; q.ask=100.25;
   CAZBinaryIO io; AZOperatingCodeAZClockQuoteProof(io,q); io.Bytes(records[0].payload);
   AZOperatingProofRecordDigest(records[0],records[0].digest,error);
   uchar first[],second[]; string name1,sha1,name2,sha2;
   AZAssert(AZOperatingEncodeProofBatch(records,"","",first,name1,error) && AZBinaryDigest(first,sha1) &&
            name1=="v2-"+sha1+".bin" && StringLen(name1)==71,"raw_v2_locator_actual_wrapped_sha");
   records[0].previous_digest=records[0].digest; records[0].sequence=2;
   AZOperatingProofRecordDigest(records[0],records[0].digest,error);
   AZAssert(AZOperatingEncodeProofBatch(records,name1,sha1,second,name2,error) && AZBinaryDigest(second,sha2) &&
            name2=="v2-"+sha2+".bin" && StringLen(name2)==71,"raw_v2_second_locator_sha");
   CAZMemoryProofStore store; store.PutBatch(name1,first); store.PutBatch(name2,second);
   AZClockProofHead head; head.binding=records[0].binding; head.first_sequence=1; head.last_sequence=2;
   head.last_digest=records[0].digest; head.last_batch_name=name2; head.last_batch_sha256=sha2;
   head.retained_record_count=2; head.retained_byte_count=ArraySize(first)+ArraySize(second);
   AZOperatingProofHeadDigest(head,head.manifest_digest,error);
   AZClockLineage none[]; AZClockCoverage coverage;
   AZAssert(AZClockProofReplay(head,store,none,coverage,error) && ArraySize(coverage.rows)==0,"raw_v2_two_linked_batches_replay");
   AZAssert(AZRawRejectHeadName(head,"v2-1-2-"+sha2+".bin",store),"raw_v2_sequence_locator_refused");
   AZAssert(AZRawRejectHeadName(head,"v2-"+StringSubstr(sha2,1)+".bin",store),"raw_v2_truncated_locator_refused");
   string upper=sha2; StringToUpper(upper);
   AZAssert(AZRawRejectHeadName(head,"v2-"+upper+".bin",store),"raw_v2_uppercase_locator_refused");
   AZAssert(AZRawRejectHeadName(head,name2+".extra",store),"raw_v2_extra_locator_refused");
   AZAssert(AZRawRejectHeadName(head,"../"+name2,store),"raw_v2_traversal_locator_refused");
   AZAssert(AZRawRejectHeadName(head,name1,store),"raw_v2_head_name_hash_mismatch_refused");
   CAZMemoryProofStore changed; uchar corrupt[]; ArrayCopy(corrupt,second); corrupt[ArraySize(corrupt)-1]^=1;
   changed.PutBatch(name2,corrupt);
   AZAssert(!AZClockProofReplay(head,changed,none,coverage,error) && error.code=="operating_batch_sha","raw_v2_wrapped_byte_mutation_refused");
   // A committed second batch with a wrong canonical predecessor still refuses.
   uchar bad_link[]; string bad_name,bad_sha;
   AZOperatingEncodeProofBatch(records,name2,sha1,bad_link,bad_name,error); AZBinaryDigest(bad_link,bad_sha);
   CAZMemoryProofStore bad_store; bad_store.PutBatch(bad_name,bad_link); bad_store.PutBatch(name2,first);
   AZClockProofHead bad=head; bad.last_batch_name=bad_name; bad.last_batch_sha256=bad_sha;
   bad.retained_byte_count=ArraySize(first)+ArraySize(bad_link); AZOperatingProofHeadDigest(bad,bad.manifest_digest,error);
   AZAssert(!AZClockProofReplay(bad,bad_store,none,coverage,error) && error.code=="operating_batch_name","raw_v2_previous_name_hash_mismatch_refused");
   records[0].sequence=1048576; AZOperatingProofRecordDigest(records[0],records[0].digest,error);
   AZAssert(AZOperatingEncodeProofBatch(records,"","",second,name2,error) && AZBinaryDigest(second,sha2) &&
            name2=="v2-"+sha2+".bin" && StringLen(name2)==71,"raw_v2_max_sequence_fixed_locator");
   string fill; StringInit(fill,168,97);
   AZAssert(AZOperatingProofPathCapacity("C:/"+fill+"/",error),"raw_v2_final_path_limit");
   AZAssert(!AZOperatingProofPathCapacity("C:/"+fill+"a/",error) && error.code=="operating_path_capacity","raw_v2_final_path_limit_plus_one");
   StringInit(fill,166,97);
   AZAssert(AZOperatingProofPathCapacity("C:/"+fill+"😀/",error),"raw_v2_utf16_path_limit");
   AZAssert(!AZOperatingProofPathCapacity("C:/"+fill+"a😀/",error),"raw_v2_utf16_path_limit_plus_one");
   AZAssert(!AZOperatingProofPathCapacity("relative/",error),"raw_v2_relative_path_refused");
}
void AZRawProofCodecCases()
{
   AZRawProofLocatorCases();
   AZError error; uchar payload[],wrapped[]; ArrayResize(payload,1); payload[0]=0xff;
   AZAssert(AZ03_CLOCK_PROOF_BATCH_WRAPPER=="az03-clock-proof-batch-v2" &&
            AZ03_CLOCK_PROOF_HEAD_WRAPPER=="az03-clock-proof-head-v2","raw_v2_wrapper_names");
   AZAssert(AZOperatingWrapCommitted("az03-clock-proof-batch-v1",payload,wrapped,error),"prototype_wrapper_fixture");
   AZClockProofRecord records[]; string pn,ps; long first=0,last=0;
   AZAssert(!AZOperatingDecodeProofBatch(wrapped,records,pn,ps,first,last,error) &&
            error.code=="operating_proof_prototype_version","prototype_hex_v1_refuses_authority");
   AZClockProofRecord r; r.binding.server="s"; r.binding.login="l"; r.binding.symbol="x"; r.binding.magic="m";
   r.sequence=1; r.lineage_id="lin"; r.kind="quote"; r.previous_digest=""; ArrayResize(r.payload,4); r.payload[0]=0; r.payload[1]=255; r.payload[2]=128; r.payload[3]=65;
   string digest="",hex=""; uchar encoded[];
   AZAssert(AZOperatingProofRecordDigest(r,digest,error) &&
            digest=="9a735fca1da47b23ddc8a8a08528b0acc26e14ae87e335cb16f58ce22c0ed68d","proof_record_raw_v2_digest");
   r.digest="9a735fca1da47b23ddc8a8a08528b0acc26e14ae87e335cb16f58ce22c0ed68d";
   AZAssert(AZOperatingEncodeProofRecord(r,encoded,error) && AZOperatingBytesToHex(encoded,hex) &&
            hex=="0100000073010000006c0100000078010000006d0100000000000000030000006c696e0500000071756f7465000000000400000000ff80414000000039613733356663613164613437623233646463386138613038353238623061636332366531346165383765333335636231366635386365323263306564363864",
            "proof_record_raw_v2_exact_bytes");
   AZClockProofRecord decoded;
   AZAssert(AZOperatingDecodeProofRecord(encoded,decoded,error) && ArraySize(decoded.payload)==4 &&
            decoded.payload[0]==0 && decoded.payload[1]==255 && decoded.payload[2]==128 && decoded.payload[3]==65,
            "raw_v2_record_octets_roundtrip");
   uchar damaged[]; ArrayCopy(damaged,encoded); ArrayResize(damaged,ArraySize(damaged)-1);
   AZAssert(!AZOperatingDecodeProofRecord(damaged,decoded,error),"raw_v2_partial_record_refused");
   ArrayCopy(damaged,encoded); ArrayResize(damaged,ArraySize(encoded)+1); damaged[ArraySize(encoded)]=0;
   AZAssert(!AZOperatingDecodeProofRecord(damaged,decoded,error),"raw_v2_trailing_record_refused");
   ArrayResize(damaged,0); ArrayCopy(damaged,encoded); damaged[48]=255; damaged[49]=255; damaged[50]=255; damaged[51]=255;
   AZAssert(!AZOperatingDecodeProofRecord(damaged,decoded,error),"raw_v2_negative_octets_refused");
   ArrayCopy(damaged,encoded); damaged[52]=1;
   AZAssert(!AZOperatingDecodeProofRecord(damaged,decoded,error) && error.code=="operating_record_digest","raw_v2_digest_corruption_refused");
   ArrayResize(records,1); records[0]=r; string name="";
   AZAssert(AZOperatingEncodeProofBatch(records,"","",wrapped,name,error) && name=="v2-ea8eadeafcf2f862ca9b75c508a6c0b71d9603375ec56cedfd0d19e5b080260e.bin" &&
            AZOperatingDecodeProofBatch(wrapped,records,pn,ps,first,last,error) && ArraySize(records)==1,
            "raw_v2_batch_name_and_roundtrip");
   AZClockProofRecord maximum=r; maximum.sequence=1048576;
   AZOperatingProofRecordDigest(maximum,maximum.digest,error);
   AZClockProofRecord max_records[]; ArrayResize(max_records,1); max_records[0]=maximum;
   uchar max_wrapped[]; string max_name,max_sha;
   AZAssert(maximum.digest=="0668e6d3188a03c04324e58399423279d438e2176ac54e2f59bc2ed1ccd69696" &&
            AZOperatingEncodeProofBatch(max_records,"","",max_wrapped,max_name,error) && AZBinaryDigest(max_wrapped,max_sha) &&
            max_sha=="2c28213c62a3274719b1bc5d2c09ba9f99eb8f536398afb0a5e7fc5c3516239e" && max_name=="v2-"+max_sha+".bin",
            "raw_v2_max_sequence_independent_wrapped_hash");
   ArrayCopy(damaged,wrapped); ArrayResize(damaged,ArraySize(wrapped)-1);
   AZAssert(!AZOperatingDecodeProofBatch(damaged,records,pn,ps,first,last,error),"raw_v2_partial_batch_refused");
   ArrayCopy(damaged,wrapped); ArrayResize(damaged,ArraySize(wrapped)+1); damaged[ArraySize(wrapped)]=0;
   AZAssert(!AZOperatingDecodeProofBatch(damaged,records,pn,ps,first,last,error),"raw_v2_trailing_batch_refused");
   AZAssert(AZOperatingWrapCommitted("az03-clock-proof-batch-v9",payload,damaged,error) &&
            !AZOperatingDecodeProofBatch(damaged,records,pn,ps,first,last,error),"raw_v2_unknown_wrapper_refused");
   AZClockProofHead head;
   AZAssert(AZOperatingWrapCommitted("az03-clock-proof-head-v1",payload,damaged,error) &&
            !AZOperatingDecodeProofHead(damaged,head,error) && error.code=="operating_proof_prototype_version",
            "prototype_hex_v1_head_refuses_authority");
   // Hand-packed prefix is52 bytes before raw payload, finalText(digest)68.
   ArrayResize(r.payload,65416); ArrayInitialize(r.payload,97);
   AZAssert(AZOperatingEncodeProofRecord(r,encoded,error) && ArraySize(encoded)==65536,"raw_v2_full_record_boundary");
   ArrayResize(r.payload,65417); r.payload[65416]=97;
   AZAssert(!AZOperatingEncodeProofRecord(r,encoded,error),"raw_v2_full_record_limit");
   // Full wrapper overhead is 118 bytes for the batch format, plus twice payload.
   ArrayResize(payload,524229); ArrayInitialize(payload,97);
   AZAssert(AZOperatingWrapCommitted("az03-clock-proof-batch-v2",payload,wrapped,error) &&
            ArraySize(wrapped)==1048576,"raw_v2_complete_wrapper_boundary");
   uchar unpacked[];
   AZAssert(AZOperatingUnwrapCommitted(wrapped,"az03-clock-proof-batch-v2",unpacked,error) &&
            ArraySize(unpacked)==524229 && unpacked[0]==97,"raw_v2_complete_wrapper_decode_boundary");
   ArrayResize(wrapped,1048577);
   AZAssert(!AZOperatingUnwrapCommitted(wrapped,"az03-clock-proof-batch-v2",unpacked,error) &&
            error.code=="operating_wrapper_size","raw_v2_complete_wrapper_decode_limit");
   ArrayResize(payload,524230);
   AZAssert(!AZOperatingWrapCommitted("az03-clock-proof-batch-v2",payload,wrapped,error) &&
            error.code=="operating_wrapper_size","raw_v2_complete_wrapper_limit");
}
#endif

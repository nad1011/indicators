#ifndef AZ03_CLOCK_MAINTENANCE_MQH
#define AZ03_CLOCK_MAINTENANCE_MQH
#include "Clock.mqh"
#include "StateCodec.mqh"
// Explicit maintenance, never automatic offset adoption. Prefix bytes are
// immutable so consumed UTC timestamps and collection identities stay valid.
bool AZClockAppend(const AZClockMap &original,const AZClockMap &proposed,AZError &error)
{
   int old_rows=ArraySize(original.rows),rows=ArraySize(proposed.rows),old_ny=ArraySize(original.ny_rows),ny=ArraySize(proposed.ny_rows);
   if(old_rows<1 || old_ny<1 || rows<=old_rows || rows>512 || ny<old_ny || ny>512 ||
      !proposed.verified || !proposed.evidence_id.present || StringLen(proposed.evidence_id.value)==0 ||
      proposed.evidence_id.value==original.evidence_id.value || proposed.server_until<=original.server_until)
      return AZFail(error,"clock_extension_bounds","new bounded forward intervals and new independent evidence required");
   AZClockMap prefix=proposed,prior=original; prefix.server_until=original.server_until; prefix.evidence_id=original.evidence_id;
   ArrayResize(prefix.rows,old_rows); ArrayResize(prefix.ny_rows,old_ny);
   CAZBinaryIO one,two; uchar a[],b[]; string x,y;
   if(!AZStateCodeAZClockMap(one,prior) || !AZStateCodeAZClockMap(two,prefix) || !one.Bytes(a) || !two.Bytes(b) ||
      !AZBinaryDigest(a,x) || !AZBinaryDigest(b,y) || x!=y)
      return AZFail(error,"clock_extension_prefix","original envelope, lineage and every historical row must remain byte-identical");
   if(proposed.server_until!=proposed.rows[rows-1].server_until)
      return AZFail(error,"clock_extension_bounds","coverage end must identify final explicit interval");
   for(int i=0;i<rows;i++)
   {
      AZClockRow row=proposed.rows[i]; datetime mapped;
      if(i>0 && (row.server_from<proposed.rows[i-1].server_until || row.utc_from<proposed.rows[i-1].utc_until))
         return AZFail(error,"clock_extension_overlap","broker and UTC intervals must advance without overlap or backtracking");
      if(!AZMapTime(row.server_from,proposed,mapped,error) || !AZMapTime(row.server_until-1,proposed,mapped,error)) return false;
   }
   for(int i=0;i<ny;i++)
   {
      AZNYRow row=proposed.ny_rows[i]; int offset;
      if(i>0 && row.utc_from<proposed.ny_rows[i-1].utc_until)
         return AZFail(error,"clock_extension_overlap","NY intervals must advance without overlap or backtracking");
      if(!AZNewYorkOffset(row.utc_from,proposed,offset,error) || !AZNewYorkOffset(row.utc_until-1,proposed,offset,error)) return false;
   }
   error.code=""; error.message=""; return true;
}
bool AZConfigurationClockAppend(const AZLocalConfiguration &original,const AZLocalConfiguration &proposed,AZError &error)
{
   AZLocalConfiguration one=original,two=proposed; one.confirmed=false; two.confirmed=false; two.clock=one.clock;
   CAZBinaryIO left,right; uchar a[],b[]; string x,y;
   if(!AZStateCodeAZLocalConfiguration(left,one) || !AZStateCodeAZLocalConfiguration(right,two) || !left.Bytes(a) || !right.Bytes(b) ||
      !AZBinaryDigest(a,x) || !AZBinaryDigest(b,y) || x!=y)
      return AZFail(error,"clock_extension_configuration","only clock intervals may change; configuration and collection identity remain fixed");
   return AZClockAppend(original.clock,proposed.clock,error);
}
// Explicit build adoption is not a clock/economics refresh. Normalize ONLY
// the build and confirmation bits, then compare every remaining native byte.
bool AZConfigurationBuildOnly(const AZLocalConfiguration &original,const AZLocalConfiguration &proposed)
{
   if(!original.confirmed || !AZOperatingIsHex64(proposed.build_hash) || original.build_hash==proposed.build_hash ||
      original.reference_hash!=proposed.reference_hash) return false;
   AZLocalConfiguration one=original,two=proposed;
   one.confirmed=false; two.confirmed=false; two.build_hash=one.build_hash;
   CAZBinaryIO left,right; uchar a[],b[]; string x,y;
   return AZStateCodeAZLocalConfiguration(left,one) && AZStateCodeAZLocalConfiguration(right,two) &&
      left.Bytes(a) && right.Bytes(b) && AZBinaryDigest(a,x) && AZBinaryDigest(b,y) && x==y;
}
#endif

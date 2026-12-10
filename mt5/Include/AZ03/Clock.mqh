#ifndef AZ03_CLOCK_MQH
#define AZ03_CLOCK_MQH
#include "Types.mqh"
#include "Identity.mqh"
// All intervals are half-open. These are supplied evidence, never broker rules
// inferred from TimeGMT, local time, prices or the New York calendar.
bool AZClockEpoch(const long value) { return value>=0 && value<=32535215999; }
bool AZUTCValid(const string value)
{
   string iso=value,text; AZError error;
   if(StringSubstr(iso,StringLen(iso)-1)=="Z") iso=StringSubstr(iso,0,StringLen(iso)-1)+"+00:00";
   return StringSubstr(iso,StringLen(iso)-6)=="+00:00" && AZPythonDatetime(iso,false,text,error);
}
bool AZUTCText(const long value,string &text,AZError &error)
{
   text="";
   if(!AZClockEpoch(value)) return AZFail(error,"clock_range","unsupported UTC epoch");
   MqlDateTime t;
   if(!TimeToStruct((datetime)value,t)) return AZFail(error,"clock_range","UTC conversion failed");
   text=StringFormat("%04d-%02d-%02dT%02d:%02d:%02dZ",t.year,t.mon,t.day,t.hour,t.min,t.sec);
   if(!AZUTCValid(text)) { text=""; return AZFail(error,"clock_range","invalid UTC lexeme"); }
   return true;
}
bool AZMapTime(long server_epoch,const AZClockMap &map,datetime &utc,AZError &error)
{
   utc=0; error.code=""; error.message="";
   if(!map.verified || !map.evidence_id.present || map.evidence_id.value=="" || map.id=="" || map.map_version=="")
      return AZFail(error,"clock_unverified","versioned independent clock evidence required");
   if(!AZClockEpoch(server_epoch) || ArraySize(map.rows)==0)
      return AZFail(error,"clock_unavailable","explicit clock interval unavailable");
   int found=-1;
   for(int i=0;i<ArraySize(map.rows);i++)
   {
      AZClockRow row=map.rows[i];
      if(!AZClockEpoch(row.server_from) || !AZClockEpoch(row.server_until) ||
         !AZClockEpoch(row.utc_from) || !AZClockEpoch(row.utc_until) ||
         row.server_from>=row.server_until || row.utc_from>=row.utc_until ||
         row.offset_seconds< -86400 || row.offset_seconds>86400 ||
         row.provenance=="" || row.version=="" ||
         row.server_from-row.offset_seconds!=row.utc_from ||
         row.server_until-row.offset_seconds!=row.utc_until)
         return AZFail(error,"clock_invalid","invalid evidenced clock interval");
      if(server_epoch>=row.server_from && server_epoch<row.server_until)
      {
         if(found>=0) return AZFail(error,"clock_ambiguous","multiple effective server intervals");
         found=i;
      }
   }
   if(found<0) return AZFail(error,"clock_unavailable","server epoch outside evidenced intervals");
   long result=server_epoch-map.rows[found].offset_seconds;
   if(result<map.rows[found].utc_from || result>=map.rows[found].utc_until || !AZClockEpoch(result))
      return AZFail(error,"clock_invalid","UTC result outside evidenced interval");
   utc=(datetime)result; return true;
}
bool AZNewYorkOffset(long utc,const AZClockMap &map,int &offset,AZError &error)
{
   offset=0; error.code=""; error.message="";
   if(!map.verified || !map.evidence_id.present || map.evidence_id.value=="")
      return AZFail(error,"clock_unverified","dated NY evidence required");
   int found=-1;
   for(int i=0;i<ArraySize(map.ny_rows);i++)
   {
      AZNYRow row=map.ny_rows[i];
      if(!AZClockEpoch(row.utc_from) || !AZClockEpoch(row.utc_until) || row.utc_from>=row.utc_until ||
         row.provenance=="" || row.version=="" || (row.offset_seconds!=-18000 && row.offset_seconds!=-14400))
         return AZFail(error,"clock_invalid","invalid dated NY interval");
      if(utc>=row.utc_from && utc<row.utc_until)
      { if(found>=0) return AZFail(error,"clock_ambiguous","overlapping NY intervals"); found=i; }
   }
   if(found<0) return AZFail(error,"clock_unavailable","NY instant outside dated evidence");
   offset=map.ny_rows[found].offset_seconds; return true;
}
#endif

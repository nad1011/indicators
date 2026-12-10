#ifndef AZ03_SIMPLE_SESSION_RECOVERY_MQH
#define AZ03_SIMPLE_SESSION_RECOVERY_MQH
#include "Store.mqh"
#include "../Feed.mqh"
// Operator-approved operational assumption, 2026-11-06: unchanged offset
// between two sourced live observations no more than two hours apart.
// It grants ONLY singleton coverage for supplied native bar endpoints.
// Neither recovered points nor ordinary historical rows are live brackets.
bool AZSimpleLiveClockRow(const AZClockRow &row)
{
   return row.server_until-row.server_from>=600 &&
      ((row.version=="simple-current-v1" && row.provenance=="cloudflare_trace+google_generate_204 current bracket") ||
       (StringFind(row.version,"simple-current-bootstrap-")==0 &&
        StringFind(row.provenance,"Actual Cloudflare+Google UTC brackets for all three same-account native symbols; bounded current600s only, no historical backfill; SHA256 ")==0));
}
bool AZSimpleSessionPoint(const long instant,const AZClockMap &map,const int offset,AZClockRow &point,AZError &e)
{
   int left=-1,right=-1;
   for(int i=0;i<ArraySize(map.rows);i++)
   {
      if(!AZSimpleLiveClockRow(map.rows[i])) continue;
      if(map.rows[i].server_until<=instant && (left<0 || map.rows[i].server_until>map.rows[left].server_until)) left=i;
      if(map.rows[i].server_from>instant && (right<0 || map.rows[i].server_from<map.rows[right].server_from)) right=i;
   }
   if(left<0 || right<0 || !AZSimpleLiveClockRow(map.rows[left]) || !AZSimpleLiveClockRow(map.rows[right]) ||
      map.rows[left].offset_seconds!=offset || map.rows[right].offset_seconds!=offset)
      return AZFail(e,"simple_clock_session_unproven","missing matching live observations on both sides");
   long before=map.rows[left].server_until-600,after=map.rows[right].server_from;
   if(after<=before || after-before>7200)
      return AZFail(e,"simple_clock_session_bound","live observation gap exceeds the approved two hours");
   for(int i=0;i<ArraySize(map.rows);i++)
      if(before<map.rows[i].server_until && map.rows[i].server_from<after && map.rows[i].offset_seconds!=offset)
         return AZFail(e,"simple_clock_session_conflict","intervening evidence contradicts unchanged offset");
   long lo=before-offset,hi=after-offset; MqlDateTime first,last;
   if(!TimeToStruct((datetime)lo,first) || !TimeToStruct((datetime)hi,last) ||
      first.day_of_week==0 || first.day_of_week==6 || last.day_of_week==0 || last.day_of_week==6)
      return AZFail(e,"simple_clock_session_weekend","weekend recovery is outside the approved assumption");
   int ny; if(!AZNewYorkOffset(lo,map,ny,e)) return false;
   // Require continuous dated NY coverage with no transition inside the gap.
   long cursor=lo;
   while(cursor<=hi)
   {
      long end=cursor;
      for(int i=0;i<ArraySize(map.ny_rows);i++)
         if(map.ny_rows[i].utc_from<=cursor && cursor<map.ny_rows[i].utc_until && map.ny_rows[i].offset_seconds==ny)
         { end=map.ny_rows[i].utc_until; break; }
      if(end==cursor) return AZFail(e,"simple_clock_session_transition","NY coverage missing or changing within gap");
      cursor=end;
   }
   point.server_from=instant; point.server_until=instant+1;
   point.utc_from=instant-offset; point.utc_until=instant+1-offset; point.offset_seconds=offset;
   point.version="simple-session-endpoint-v1";
   point.provenance="Operator-approved unchanged-offset assumption <=7200s; native endpoint only; live bracket "+
      IntegerToString(before)+"/"+IntegerToString(after)+"; no observed session-gap or future coverage";
   return true;
}
bool AZSimpleRecoverSessionEndpoints(AZSimpleState &cache,const AZBar &five[],const AZBar &hour[],
                                   const AZRateObservation &observed,int &added,AZError &e)
{
   added=0; e.code=""; e.message="";
   if(!observed.connected || !observed.synchronized || observed.server_epoch<=0 ||
      ArraySize(five)==0 || ArraySize(hour)==0 || ArraySize(five)>256 || ArraySize(hour)>128)
      return AZFail(e,"simple_clock_session_rates","bounded synchronized native bars required");
   if(cache.utc_source_a!="cloudflare_trace" || cache.utc_source_b!="google_generate_204" ||
      cache.current_checked_server<=0 || cache.current_checked_server>observed.server_epoch ||
      observed.server_epoch>=cache.current_expires_server ||
      cache.current_expires_server-cache.current_checked_server>600 ||
      cache.current_checked_server-cache.current_offset_seconds!=cache.current_checked_utc ||
      !AZSimpleMapValid(cache.clock,cache.binding,e))
      return AZFail(e,"simple_clock_session_current","fresh independently sourced current cache required");
   datetime mapped;
   if(!AZMapTime(observed.server_epoch,cache.clock,mapped,e) || (long)mapped!=observed.server_epoch-cache.current_offset_seconds)
      return AZFail(e,"simple_clock_session_current","actual current quote must retain its sourced mapping");
   AZClockMap proposed=cache.clock;
   for(int frame=0;frame<2;frame++)
   {
      AZBar rows[]; if(frame==0) AZCopyBars(five,rows); else AZCopyBars(hour,rows);
      int seconds=frame==0 ? 300 : 3600;
      for(int i=0;i<ArraySize(rows);i++)
      {
         if(!AZFeedBarValid(rows[i],seconds) || !AZBindingSame(rows[i].envelope.binding,cache.binding) ||
            (i>0 && rows[i].server_open<rows[i-1].server_close))
            return AZFail(e,"simple_clock_session_input","original ordered bound native bars required");
         if(rows[i].server_open>observed.server_epoch) continue;
         bool closed=i+1<ArraySize(rows) && rows[i+1].server_open<=observed.server_epoch && rows[i].server_close<=observed.server_epoch;
         for(int endpoint=0;endpoint<(closed ? 2 : 1);endpoint++)
         {
            long instant=endpoint==0 ? rows[i].server_open : rows[i].server_close;
            if(AZMapTime(instant,proposed,mapped,e)) continue;
            if(e.code!="clock_unavailable") return false;
            AZClockRow point;
            // Always use the original brackets: inferred points cannot bootstrap
            // additional inference or manufacture a larger interval.
            if(!AZSimpleSessionPoint(instant,cache.clock,cache.current_offset_seconds,point,e)) return false;
            int n=ArraySize(proposed.rows);
            if(n>=4096) return AZFail(e,"simple_clock_capacity","clock interval capacity reached");
            ArrayResize(proposed.rows,n+1); proposed.rows[n]=point;
         }
      }
   }
   if(!AZSimpleMapValid(proposed,cache.binding,e)) return false;
   added=ArraySize(proposed.rows)-ArraySize(cache.clock.rows);
   cache.clock=proposed; e.code=""; e.message=""; return true;
}
#endif

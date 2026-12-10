#ifndef AZ03_OBSERVEDCALENDAR_MQH
#define AZ03_OBSERVEDCALENDAR_MQH
#include "Types.mqh"
// Observation only: a signature is known after the third actual matching gap.
// No future closure schedule or exchange calendar is inferred.
class CAZObservedCalendar
{
public:
   string Signature(const long start,const long end)
   {
      MqlDateTime a,b; TimeToStruct((datetime)start,a); TimeToStruct((datetime)end,b);
      long duration=end-start;
      string day=duration>=86400 ? IntegerToString((a.day_of_week+6)%7) : "daily";
      return day+StringFormat(":%02d:%02d:%02d:%02d:",a.hour,a.min,b.hour,b.min)+
         IntegerToString(duration);
   }
   bool Known(const AZClosureCount &counts[],const long start,const long end)
   {
      if(start==end) return true;
      if(end<start) return false;
      string signature=Signature(start,end);
      for(int i=0;i<ArraySize(counts);i++) if(counts[i].signature==signature)
         return counts[i].count>=3;
      return false;
   }
   bool Observe(AZClosureCount &counts[],const long start,const long end,
                bool &recognized,AZError &error)
   {
      recognized=false;
      if(end<=start) { recognized=end==start; return true; }
      string signature=Signature(start,end); int found=-1;
      for(int i=0;i<ArraySize(counts);i++) if(counts[i].signature==signature) { found=i; break; }
      if(found<0) { found=ArraySize(counts); ArrayResize(counts,found+1);
         counts[found].signature=signature; counts[found].count=0; }
      if(counts[found].count==LONG_MAX) return AZFail(error,"h1_calendar_range","closure count overflow");
      counts[found].count++; recognized=counts[found].count>=3;
      return true;
   }
};
#endif

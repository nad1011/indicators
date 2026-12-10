#ifndef AZ03_SIMPLE_CLOCK_CALENDAR_MQH
#define AZ03_SIMPLE_CLOCK_CALENDAR_MQH
#include "Market.mqh"
#include "../Services/ClockEvidence.mqh"
// EA-only adapter. Legacy CAZWebRequest correctly stays SERVICE-only.
class CAZSimpleEAHttp : public IAZHttp
{
public:
   virtual bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error)
   {
      AZHttpReply empty; reply=empty;
#ifdef AZ03_HARNESS
      return AZFail(error,"simple_http_disarmed","native network unavailable in harness");
#else
      if(MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_PROGRAM_TYPE)!=PROGRAM_EXPERT)
         return AZFail(error,"simple_http_disarmed","native network requires EA outside Tester");
      if(method!="GET" || ArraySize(body)!=0 ||
         (endpoint!="https://www.cloudflare.com/cdn-cgi/trace" && endpoint!="https://www.google.com/generate_204" && endpoint!=AZ03_CALENDAR_URL))
         return AZFail(error,"simple_http_endpoint","exact bounded clock/calendar GET required");
      char data[],result[]; string headers; reply.start_msc=(long)GetTickCount64();
      int status=WebRequest("GET",endpoint,"Cache-Control: no-cache\r\n",AZServiceTimeout(timeout_ms),data,result,headers);
      reply.end_msc=(long)GetTickCount64();
      if(status<0) return AZFail(error,"simple_http_failed","clock/calendar request unavailable");
      if(!AZServiceDecodeResponse(result,headers,reply,error)) return false;
      reply.status=status; return true;
#endif
   }
};
// Observe must supply an actual current symbol quote timestamp (milliseconds)
// and monotonic elapsed milliseconds; never machine UTC or TimeCurrent as UTC.
// The injected object must outlive this coordinator. NULL restores native I/O.
class CAZSimpleClockObservation
{
public:
   virtual bool Observe(const string symbol,long &quote_msc,ulong &monotonic_ms)
   {
      MqlTick tick; monotonic_ms=GetTickCount64(); quote_msc=0;
      if(!TerminalInfoInteger(TERMINAL_CONNECTED) || !SymbolInfoTick(symbol,tick) || tick.time_msc<=0) return false;
      quote_msc=tick.time_msc; return true;
   }
};
class CAZSimpleClockCalendar
{
private:
   AZSimpleProfile m_profile; AZSimpleState m_cache; CAZSimpleEAHttp m_native;
   IAZHttp *m_http; CAZSimpleClockObservation m_observer; CAZSimpleClockObservation *m_observations;
   AZClockSample m_first; bool m_have_first,m_configured,m_clock_failed,m_calendar_failed;
   ulong m_next,m_pair_ms; string m_failure;
   bool ClockReady(const long server,long &utc,string &reason)
   {
      utc=0; reason="clock_unavailable";
      if(m_clock_failed) { reason=m_failure; return false; }
      if(m_cache.current_checked_server<=0 || m_cache.current_checked_utc<=0 ||
         m_cache.current_expires_server<=m_cache.current_checked_server ||
         m_cache.current_expires_server-m_cache.current_checked_server>600 ||
         server<m_cache.current_checked_server || server>=m_cache.current_expires_server ||
         m_cache.utc_source_a!="cloudflare_trace" || m_cache.utc_source_b!="google_generate_204") return false;
      datetime mapped; AZError error;
      if(!AZMapTime(server,m_cache.clock,mapped,error) || (long)mapped!=server-m_cache.current_offset_seconds ||
         m_cache.current_checked_server-m_cache.current_offset_seconds!=m_cache.current_checked_utc)
      { reason="clock_mapping_unavailable"; return false; }
      int offset; if(!AZNewYorkOffset((long)mapped,m_cache.clock,offset,error))
      { reason="clock_ny_unavailable"; return false; }
      utc=(long)mapped; reason=""; return true;
   }
   bool ExtendCurrent(const long from,const long until,const int offset,AZClockMap &map,AZError &error)
   {
      // Observation proves only this bounded current interval. An existing
      // adjacent same-offset interval can be extended; a historical gap stays.
      if(from<=0 || until<=from || until-from>600 || offset< -86400 || offset>86400)
         return AZFail(error,"simple_clock_interval","bounded current clock interval required");
      int join=-1;
      for(int i=0;i<ArraySize(map.rows);i++)
      {
         AZClockRow r=map.rows[i];
         if(from<r.server_until && r.server_from<until && r.offset_seconds!=offset)
            return AZFail(error,"simple_clock_conflict","observed offset conflicts with evidenced mapping");
         if(r.offset_seconds==offset && from<=r.server_until && r.server_from<=until) join=i;
      }
      if(join>=0)
      {
         // Do not merge a second existing interval or manufacture overlaps.
         long low=MathMin(from,map.rows[join].server_from),high=MathMax(until,map.rows[join].server_until);
         for(int i=0;i<ArraySize(map.rows);i++) if(i!=join && low<map.rows[i].server_until && map.rows[i].server_from<high)
            return AZFail(error,"simple_clock_conflict","current extension intersects another interval");
         map.rows[join].server_from=low; map.rows[join].server_until=high;
         map.rows[join].utc_from=low-offset; map.rows[join].utc_until=high-offset;
         // Retain original row provenance when historical coverage was present;
         // current cache fields separately retain both live source names/checks.
      }
      else
      {
         int n=ArraySize(map.rows); if(n>=4096) return AZFail(error,"simple_clock_capacity","clock interval capacity reached");
         ArrayResize(map.rows,n+1); map.rows[n].server_from=from; map.rows[n].server_until=until;
         map.rows[n].utc_from=from-offset; map.rows[n].utc_until=until-offset; map.rows[n].offset_seconds=offset;
         map.rows[n].provenance="cloudflare_trace+google_generate_204 current bracket"; map.rows[n].version="simple-current-v1";
      }
      return AZSimpleMapValid(map,m_profile.binding,error);
   }
   bool Failure(const string code,AZError &error,const bool clock)
   {
      if(clock)
      {
         m_clock_failed=true; m_have_first=false;
         // Retain the failed cache's evidence, but export an expired validity
         // interval so restart cannot revive evidence rejected this session.
         if(m_cache.current_checked_server>0) m_cache.current_expires_server=m_cache.current_checked_server+1;
      }
      else { m_calendar_failed=true; m_cache.calendar_checked_utc=0; }
      m_failure=code; return AZFail(error,code,"clock/calendar source unavailable or conflicting; entries paused");
   }
public:
   CAZSimpleClockCalendar() { m_http=NULL; m_observations=GetPointer(m_observer); m_have_first=false; m_configured=false;
      m_clock_failed=false; m_calendar_failed=false; m_next=0; m_pair_ms=0; }
   void SetObservationSource(CAZSimpleClockObservation *source)
   { m_observations=source==NULL ? GetPointer(m_observer) : source; }
   bool Configure(const AZSimpleProfile &profile,IAZHttp *transport,AZError &error)
   {
      m_configured=false; if(!AZSimpleMapValid(profile.clock,profile.binding,error)) return false;
      m_profile=profile; m_http=transport==NULL ? GetPointer(m_native) : transport;
      m_cache.binding=profile.binding; m_cache.profile_id=profile.id; m_cache.profile_version=profile.version;
      m_cache.clock=profile.clock; m_cache.calendar=profile.calendar; m_cache.calendar_checked_utc=profile.calendar_checked_utc;
      m_cache.current_checked_server=profile.current_checked_server; m_cache.current_checked_utc=profile.current_checked_utc;
      m_cache.current_expires_server=profile.current_expires_server; m_cache.current_offset_seconds=profile.current_offset_seconds;
      m_cache.utc_source_a=profile.utc_source_a; m_cache.utc_source_b=profile.utc_source_b;
      m_have_first=false; m_clock_failed=false; m_calendar_failed=false; m_next=0; m_configured=true; return true;
   }
   bool Restore(const AZSimpleState &state,AZError &error)
   {
      if(!m_configured || !AZBindingSame(state.binding,m_profile.binding) || state.profile_id!=m_profile.id ||
         state.profile_version!=m_profile.version || !AZSimpleMapExtends(m_profile.clock,state.clock,error) ||
         !AZSimpleCalendarValid(state.calendar,state.calendar_checked_utc,m_profile.binding))
         return AZFail(error,"simple_cache_restore","bound explicit cache checkpoint required");
      m_cache=state; m_have_first=false; m_clock_failed=false; m_calendar_failed=false; m_next=0; return true;
   }
   bool Ready(const long now_server,string &reason)
   {
      if(!m_configured) { reason="clock_unconfigured"; return false; }
      long utc;
      if(!ClockReady(now_server,utc,reason)) return false;
      if(m_calendar_failed) { reason="calendar_source_unavailable"; return false; }
      if(m_cache.calendar.id=="" || m_cache.calendar.source_id!=AZ03_CALENDAR_URL ||
         m_cache.calendar_checked_utc<=0 || utc<m_cache.calendar_checked_utc || utc-m_cache.calendar_checked_utc>43200 ||
         utc<m_cache.calendar.from_utc || utc>=m_cache.calendar.until_utc)
      { reason="calendar_unavailable"; return false; }
      for(int i=0;i<ArraySize(m_cache.calendar.events);i++)
         if(m_cache.calendar.events[i].currency=="USD" && utc>=m_cache.calendar.events[i].from_utc && utc<m_cache.calendar.events[i].until_utc)
         { reason="news_window"; return false; }
      reason=""; return true;
   }
   bool RefreshOne(const bool account_flat,const bool no_intent,const bool no_candidate,AZError &error)
   {
      error.code=""; error.message="";
      if(!m_configured) return AZFail(error,"simple_cache_config","clock/calendar not configured");
      if(!account_flat || !no_intent || !no_candidate) return true;
      long before=0; ulong mono=0;
      if(!m_observations.Observe(m_profile.binding.symbol,before,mono))
         return AZFail(error,"simple_clock_quote","actual broker quote unavailable");
      if(mono<m_next) return true;
      long utc=0; string reason; bool current=ClockReady(before/1000,utc,reason);
      bool need_clock=!current || before/1000-m_cache.current_checked_server>=300;
      bool need_calendar=m_calendar_failed || m_cache.calendar.id=="" || utc<m_cache.calendar_checked_utc ||
         utc-m_cache.calendar_checked_utc>=3600 || utc<m_cache.calendar.from_utc || utc>=m_cache.calendar.until_utc;
      if(!need_clock && !need_calendar) return true;
      bool clock=need_clock;
      if(m_have_first && (mono<m_pair_ms || mono-m_pair_ms>10000)) m_have_first=false;
      string source=m_have_first ? "google_generate_204" : "cloudflare_trace";
      string endpoint=clock ? (m_have_first ? "https://www.google.com/generate_204" : "https://www.cloudflare.com/cdn-cgi/trace") : AZ03_CALENDAR_URL;
      m_next=mono+30000; // Failed requests always back off, including parser failures.
      AZHttpReply reply; uchar body[];
      if(!m_http.Request("GET",endpoint,body,3000,reply,error)) return Failure(clock ? "clock_source_unavailable" : "calendar_source_unavailable",error,clock);
      long after=0; ulong ended=0;
      if(!m_observations.Observe(m_profile.binding.symbol,after,ended) || ended<mono || ended-mono>3000 ||
         after<before || after-before>3000 || reply.end_msc<reply.start_msc || reply.end_msc-reply.start_msc>3000)
         return Failure("clock_quote_bracket",error,clock);
      if(clock)
      {
         AZClockSample sample;
         if(!AZClockSampleFromReply(source,(before+after)/2000,reply,sample,error)) return Failure(error.code,error,true);
         // UTC Date has whole seconds. Require the actual quote to bracket it
         // under a whole-minute offset with <=2 seconds residual, not local UTC.
         long difference=(before+after)/2000-sample.reference_utc;
         int offset=(int)(MathRound((double)difference/60.0)*60);
         if(MathAbs((double)(difference-offset))>2 || offset< -86400 || offset>86400)
            return Failure("clock_offset_ambiguous",error,true);
         if(!m_have_first)
         { m_first=sample; m_pair_ms=mono; m_have_first=true; m_next=mono+1000; return true; }
         long first_difference=m_first.server_epoch-m_first.reference_utc;
         int first_offset=(int)(MathRound((double)first_difference/60.0)*60);
         if(offset!=first_offset || MathAbs((double)(difference-first_difference))>2 ||
            sample.server_epoch<=m_first.server_epoch ||
            MathAbs((double)((sample.server_epoch-m_first.server_epoch)*1000)-(double)(mono-m_pair_ms))>2000)
            return Failure("clock_offset_conflict",error,true);
         long server=after/1000;
         AZClockMap map=m_cache.clock;
         if(!ExtendCurrent(server,server+600,offset,map,error)) return Failure(error.code,error,true);
         m_cache.clock=map; m_cache.current_checked_server=server; m_cache.current_checked_utc=server-offset;
         m_cache.current_expires_server=server+600; m_cache.current_offset_seconds=offset;
         m_cache.utc_source_a=m_first.source; m_cache.utc_source_b=sample.source;
         m_have_first=false; m_clock_failed=false; m_next=mono+1000; return true;
      }
      AZCalendar parsed;
      if(!AZParseCalendar(reply,utc,parsed,error)) return Failure(error.code,error,false);
      AZCalendarEvidence calendar; calendar.binding=m_profile.binding; calendar.id=parsed.week_id; calendar.source_id=parsed.source_id;
      calendar.from_utc=parsed.from_utc; calendar.until_utc=parsed.until_utc;
      ArrayResize(calendar.events,ArraySize(parsed.events)); for(int i=0;i<ArraySize(parsed.events);i++) calendar.events[i]=parsed.events[i];
      m_cache.calendar=calendar; m_cache.calendar_checked_utc=utc; m_calendar_failed=false; m_next=mono+1000; return true;
   }
   bool Export(AZSimpleState &candidate,AZError &error)
   {
      if(!m_configured) return AZFail(error,"simple_cache_config","clock/calendar not configured");
      candidate.clock=m_cache.clock; candidate.calendar=m_cache.calendar; candidate.calendar_checked_utc=m_cache.calendar_checked_utc;
      candidate.current_checked_server=m_cache.current_checked_server; candidate.current_checked_utc=m_cache.current_checked_utc;
      candidate.current_expires_server=m_cache.current_expires_server; candidate.current_offset_seconds=m_cache.current_offset_seconds;
      candidate.utc_source_a=m_cache.utc_source_a; candidate.utc_source_b=m_cache.utc_source_b; return true;
   }
};
#endif

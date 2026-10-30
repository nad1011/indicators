#ifndef AZ03_BROKERSESSIONS_MQH
#define AZ03_BROKERSESSIONS_MQH
// Task 15 (broker_trading_days): native bounded broker/symbol session evidence
// producer. A calendar-day heartbeat does NOT prove a trading day, so this
// writer records what the broker itself reports, and the Python adapter in
// src/az03_native/broker_sessions.py recomputes every check from the files.
//
// Broker data recorded (nothing else; no new broker API is invented):
//   * SymbolInfoSessionTrade / SymbolInfoSessionQuote for the bound symbol
//     and the broker-local weekday of the day being recorded. Each window
//     keeps the raw datetimes exactly as returned plus canonical absolute
//     server epochs (time-of-day applied to the day's broker-local
//     midnight, plus 86400 s on the end for an overnight session).
//   * SymbolInfoTick server times accumulated for the day: first tick,
//     last tick, and tick count. A full holiday closure has no ticks;
//     a weekend normally has neither sessions nor ticks.
//   * TimeTradeServer() at finalization (captured_server) with the same
//     S3 clock proof/map/expiry fields Observe records carry (expiry
//     within 600 s after capture). Machine UTC is never used.
//   * Binding, build hash, config id/version, reference hash, and
//     migration commit identity, identical to the Observe bundle.
//
// Format (byte contract with broker_sessions.py; canonical JSON with
// sorted keys, AZObserveString escaping, SHA-256 chained records):
//   broker_sessions/manifest.json, manifest.commit.json, records.jsonl
//   (one record per completed server day, sequence from 1, prev_sha256
//   chain, "0"*64 genesis). Manifest field set: schema,
//   producer_version, binding, build_hash, config_id, config_version,
//   reference_hash, migration. Record field set: schema, sequence,
//   day_start_server, weekday, date, binding, build_hash, config_id,
//   config_version, reference_hash, migration, captured_server,
//   trade_sessions, quote_sessions, tick_first_server, tick_last_server,
//   tick_count, clock_proof_id, clock_map_id, clock_expires_server,
//   prev_sha256, sha256. Session objects: index, raw_from, raw_to,
//   start_server, end_server. Array position IS the session index.
//
// Bounds enforced here (the adapter enforces them again on read):
// at most 31 day records, at most 8 sessions per kind per day, sessions
// at most 86400 s, day starts strictly increasing, a day record only
// after its sessions end (and at least 82800 s past its start, the
// shortest broker-local day under a DST shift), clock expiry within
// 600 s after capture. The count bound also bounds file size: the
// largest possible record is under 2.6 KiB, so 31 records stay far
// below the adapter's 256 KiB cap. No trading API and no WebRequest
// are used anywhere in this file; session queries and tick reads are
// read-only broker observations.
//
// Driving sequence (EA/service side): Configure once with the bound
// identity; per server day, AZBrokerServerDay(TimeTradeServer()) for
// the day, BeginDay, AZBrokerSessionCollect for that weekday, NoteTick
// on every observed tick of the day, then AppendDay once the day's
// sessions have ended. The production driver in BrokerSessionsDriver.mqh
// owns this sequence under the EA's ownership/config/migration/clock
// gates and uses AZBrokerSessionCollectDiag (per-index diagnostics, same
// bounds) plus DiscardUncommittedDay for a stale uncommitted day.
// After a restart, Recover first: it restores
// chain position from the preserved files but NOT the in-progress
// day's tick accumulation, so a day interrupted mid-accumulation is
// re-accumulated from the restart and may fail the tick-span check
// rather than silently inheriting pre-restart ticks. That is fail
// closed by design.
//
// Weekday/date are broker-local LABELS from TimeToStruct, not evidence:
// the adapter never lets them decide a trading day (a weekend is
// detected by absent sessions, not by the label). Authenticity of the
// bundle itself rests on the native lane running against the real
// bound broker account, as with Observe.
//
// Native regression lane: scripts/test_az03_mql5.ps1 -Suite broker_sessions
// with a private demo binding. BrokerSessionsCases.mqh exercises actual custom
// symbol session API results and retains literal native collection bytes.
// Synthetic Tester output never substitutes for real broker Observe evidence.
#include "Observe.mqh"
struct AZBrokerSession { long raw_from; long raw_to; long start_server; long end_server; };
bool AZBrokerSessionCanonical(const long day_start,const long raw_from,const long raw_to,long &start,long &end,AZError &error)
{
   start=0; end=0;
   if(day_start<=0 || day_start%86400!=0 || day_start>=9007199254740992 || raw_from<0 || raw_to<0 || raw_from>=9007199254740992 || raw_to>=9007199254740992)
      return AZFail(error,"broker_session_raw","session raw epoch out of range");
   long from_sod=raw_from-(raw_from/86400)*86400;
   long to_sod=raw_to-(raw_to/86400)*86400;
   start=day_start+from_sod; end=day_start+to_sod;
   if(end<=start) end+=86400;
   if(end-start<=0 || end-start>86400) return AZFail(error,"broker_session_duration","session duration out of range");
   return true;
}
bool AZBrokerServerDay(const long epoch,long &day_start,int &weekday,string &date,AZError &error)
{
   day_start=0; weekday=-1; date="";
   MqlDateTime t; if(epoch<=0 || !TimeToStruct((datetime)epoch,t)) return AZFail(error,"broker_server_day","server epoch has no broker-local date");
   weekday=t.day_of_week; if(weekday<0 || weekday>6) return AZFail(error,"broker_server_day","broker-local weekday out of range");
   date=StringFormat("%04d-%02d-%02d",t.year,t.mon,t.day);
   t.hour=0; t.min=0; t.sec=0; day_start=(long)StructToTime(t);
   if(day_start<=0) return AZFail(error,"broker_server_day","broker-local midnight invalid");
   return true;
}
bool AZBrokerSessionQuery(const string symbol,const int weekday,const bool trade,const long day_start,AZBrokerSession &out[],AZError &error)
{
   ArrayResize(out,0);
   if(!SymbolInfoInteger(symbol,SYMBOL_EXIST)) return AZFail(error,"broker_session_symbol","bound symbol unavailable");
   for(int i=0;i<=8;i++)
   {
      datetime from=0,to=0; ResetLastError();
      bool ok=trade ? SymbolInfoSessionTrade(symbol,(ENUM_DAY_OF_WEEK)weekday,i,from,to)
                    : SymbolInfoSessionQuote(symbol,(ENUM_DAY_OF_WEEK)weekday,i,from,to);
      if(!ok) break;
      if(i==8) { ArrayResize(out,0); return AZFail(error,"broker_session_bound","more than 8 broker sessions; never truncate"); }
      long start=0,end=0;
      if(!AZBrokerSessionCanonical(day_start,(long)from,(long)to,start,end,error)) return false;
      if(i>0 && start<out[i-1].end_server) return AZFail(error,"broker_session_overlap","broker sessions overlap");
      ArrayResize(out,i+1); out[i].raw_from=(long)from; out[i].raw_to=(long)to; out[i].start_server=start; out[i].end_server=end;
   }
   return true;
}
bool AZBrokerSessionCollect(const string symbol,const int weekday,const long day_start,AZBrokerSession &trade[],AZBrokerSession &quote[],AZError &error)
{
   if(weekday<0 || weekday>6 || day_start<=0) return AZFail(error,"broker_session_input","weekday/day start out of range");
   return AZBrokerSessionQuery(symbol,weekday,true,day_start,trade,error) &&
          AZBrokerSessionQuery(symbol,weekday,false,day_start,quote,error);
}
// ROUND6 driver diagnostic (ROUND5 minor deferred, done without weakening
// any check): the same bounded query as AZBrokerSessionCollect, but every
// probed index is recorded separately in `diagnostics` before any failure
// returns, so a 9th-session refusal names the offending index instead of
// collapsing into a bare bound error. An absent index is a normal
// termination, not an error: only a present index 8 is a refusal, and
// only a present index 8 (or a canonical/overlap failure) makes this
// return false. The plain AZBrokerSessionCollect behaviour is unchanged.
bool AZBrokerSessionQueryDiag(const string symbol,const int weekday,const bool trade_flag,const long day_start,
   AZBrokerSession &out[],string &diagnostics,AZError &error)
{
   ArrayResize(out,0);
   for(int i=0;i<=8;i++)
   {
      datetime from=0,to=0; ResetLastError();
      bool ok=trade_flag ? SymbolInfoSessionTrade(symbol,(ENUM_DAY_OF_WEEK)weekday,i,from,to)
                         : SymbolInfoSessionQuote(symbol,(ENUM_DAY_OF_WEEK)weekday,i,from,to);
      string label=(trade_flag ? "trade" : "quote")+" index="+IntegerToString(i);
      if(!ok) { diagnostics+=label+" absent; "; break; }
      if(i==8) { diagnostics+=label+" present; "; return AZFail(error,"broker_session_bound","more than 8 broker sessions; never truncate"); }
      long start=0,end=0;
      if(!AZBrokerSessionCanonical(day_start,(long)from,(long)to,start,end,error)) { diagnostics+=label+" canonical refused; "; return false; }
      if(i>0 && start<out[i-1].end_server) { diagnostics+=label+" overlap refused; "; return AZFail(error,"broker_session_overlap","broker sessions overlap"); }
      int n=ArraySize(out); ArrayResize(out,n+1); out[n].raw_from=(long)from; out[n].raw_to=(long)to; out[n].start_server=start; out[n].end_server=end;
      diagnostics+=label+" ok; ";
   }
   return true;
}
bool AZBrokerSessionCollectDiag(const string symbol,const int weekday,const long day_start,
   AZBrokerSession &trade[],AZBrokerSession &quote[],string &diagnostics,AZError &error)
{
   diagnostics=""; ArrayResize(trade,0); ArrayResize(quote,0);
   if(weekday<0 || weekday>6 || day_start<=0) return AZFail(error,"broker_session_input","weekday/day start out of range");
   if(!SymbolInfoInteger(symbol,SYMBOL_EXIST)) { diagnostics="symbol unavailable; "; return AZFail(error,"broker_session_symbol","bound symbol unavailable"); }
   return AZBrokerSessionQueryDiag(symbol,weekday,true,day_start,trade,diagnostics,error) &&
          AZBrokerSessionQueryDiag(symbol,weekday,false,day_start,quote,diagnostics,error);
}
bool AZBrokerSessionsParse(const string line,const string key,AZBrokerSession &out[],AZError &error)
{
   ArrayResize(out,0);
   int at=StringFind(line,"\""+key+"\":["); if(at<0) return AZFail(error,"broker_session_parse","session array missing");
   int pos=at+StringLen(key)+4; // After '[': '"' at at, key at at+1..at+len, '"' at at+len+1, ':' at at+len+2, '[' at at+len+3; +3 pointed AT '[', making the empty-array ']' check below dead code.
   if(pos<StringLen(line) && StringGetCharacter(line,pos)==']') return true;
   while(true)
   {
      int open=StringFind(line,"{",pos); if(open<0) return AZFail(error,"broker_session_parse","session object missing");
      int close=StringFind(line,"}",open); if(close<0) return AZFail(error,"broker_session_parse","session object unterminated");
      string obj=StringSubstr(line,open,close-open+1); AZBrokerSession s; long v=0;
      if(!AZObserveLong(obj,"end_server",v)) return AZFail(error,"broker_session_parse","session end missing");
      s.end_server=v;
      if(!AZObserveLong(obj,"index",v)) return AZFail(error,"broker_session_parse","session index missing");
      if(v!=ArraySize(out)) return AZFail(error,"broker_session_parse","session indexes not contiguous from 0");
      if(!AZObserveLong(obj,"raw_from",v)) return AZFail(error,"broker_session_parse","session raw_from missing");
      s.raw_from=v;
      if(!AZObserveLong(obj,"raw_to",v)) return AZFail(error,"broker_session_parse","session raw_to missing");
      s.raw_to=v;
      if(!AZObserveLong(obj,"start_server",v)) return AZFail(error,"broker_session_parse","session start missing");
      s.start_server=v;
      if(ArraySize(out)>=8) return AZFail(error,"broker_session_parse","more than 8 sessions");
      int n=ArraySize(out); ArrayResize(out,n+1); out[n]=s;
      pos=close+1; if(pos>=StringLen(line)) return AZFail(error,"broker_session_parse","session array unterminated");
      ushort c=StringGetCharacter(line,pos); if(c==']') return true; if(c!=',') return AZFail(error,"broker_session_parse","session array separator invalid");
      pos++;
   }
}
bool AZBrokerSessionsTick(const string line,const string key,long &value)
{
   if(StringFind(line,"\""+key+"\":null")>=0) { value=-1; return true; }
   return AZObserveLong(line,key,value);
}
class CAZBrokerSessionsWriter
{
private:
   CAZObserveFile m_native; CAZObserveFile *m_file;
   string m_directory,m_binding,m_build,m_reference,m_config_id,m_config_version,m_migration,m_previous;
   long m_sequence,m_last_day,m_count,m_day_start,m_tick_first,m_tick_last,m_tick_count;
   bool m_ready,m_failed,m_day_started,m_configured;
   string Marker(const string digest) { return "{\"schema\":1,\"sha256\":"+AZObserveString(digest)+"}"; }
   string Manifest()
   {
      return "{\"binding\":"+m_binding+",\"build_hash\":"+AZObserveString(m_build)+
         ",\"config_id\":"+AZObserveString(m_config_id)+",\"config_version\":"+AZObserveString(m_config_version)+
         ",\"migration\":"+m_migration+",\"producer_version\":\"az03-broker-sessions-producer-v1\""+
         ",\"reference_hash\":"+AZObserveString(m_reference)+",\"schema\":\"az03-broker-sessions-v1\"}";
   }
   string SessionsJson(const AZBrokerSession &sessions[])
   {
      string out="[";
      for(int i=0;i<ArraySize(sessions);i++)
      {
         if(i>0) out+=",";
         out+="{\"end_server\":"+IntegerToString(sessions[i].end_server)+
            ",\"index\":"+IntegerToString(i)+
            ",\"raw_from\":"+IntegerToString(sessions[i].raw_from)+
            ",\"raw_to\":"+IntegerToString(sessions[i].raw_to)+
            ",\"start_server\":"+IntegerToString(sessions[i].start_server)+"}";
      }
      return out+"]";
   }
   string Record(const long day_start,const int weekday,const string date,
      const AZBrokerSession &trade[],const AZBrokerSession &quote[],
      const long tick_first,const long tick_last,const long tick_count,
      const long captured,const string proof,const string map,const long expires,
      const string hash="")
   {
      string body="{\"binding\":"+m_binding+",\"build_hash\":"+AZObserveString(m_build)+
         ",\"captured_server\":"+IntegerToString(captured)+
         ",\"clock_expires_server\":"+IntegerToString(expires)+
         ",\"clock_map_id\":"+AZObserveString(map)+",\"clock_proof_id\":"+AZObserveString(proof)+
         ",\"config_id\":"+AZObserveString(m_config_id)+",\"config_version\":"+AZObserveString(m_config_version)+
         ",\"date\":"+AZObserveString(date)+",\"day_start_server\":"+IntegerToString(day_start)+
         ",\"migration\":"+m_migration+",\"prev_sha256\":"+AZObserveString(m_previous)+
         ",\"quote_sessions\":"+SessionsJson(quote)+",\"reference_hash\":"+AZObserveString(m_reference)+
         ",\"schema\":\"az03-broker-sessions-v1\",\"sequence\":"+IntegerToString(m_sequence+1);
      if(StringLen(hash)>0) body+=",\"sha256\":"+AZObserveString(hash);
      body+=",\"tick_count\":"+IntegerToString(tick_count);
      body+=",\"tick_first_server\":"+(tick_count==0 ? "null" : IntegerToString(tick_first));
      body+=",\"tick_last_server\":"+(tick_count==0 ? "null" : IntegerToString(tick_last));
      body+=",\"trade_sessions\":"+SessionsJson(trade)+",\"weekday\":"+IntegerToString(weekday)+"}";
      return body;
   }
   bool SessionsValid(const long day_start,const AZBrokerSession &sessions[],AZError &error)
   {
      for(int i=0;i<ArraySize(sessions);i++)
      {
         long start=0,end=0;
         if(!AZBrokerSessionCanonical(day_start,sessions[i].raw_from,sessions[i].raw_to,start,end,error)) return false;
         if(start!=sessions[i].start_server || end!=sessions[i].end_server)
            return AZFail(error,"broker_session_canonical","session canonical epochs differ from raw broker values");
         if(i>0 && start<sessions[i-1].end_server) return AZFail(error,"broker_session_overlap","sessions overlap");
      }
      return true;
   }
public:
   CAZBrokerSessionsWriter() { m_file=NULL; m_sequence=0; m_last_day=0; m_count=0; m_day_start=0; m_tick_first=-1; m_tick_last=-1; m_tick_count=0; m_ready=false; m_failed=false; m_day_started=false; m_configured=false; }
   bool Configure(const string directory,const string binding,const string build,const string reference,
      const string config_id,const string config_version,const string migration,AZError &error,CAZObserveFile *file=NULL)
   {
      if(m_configured || StringLen(directory)==0 || StringLen(binding)==0 || !AZObserveHash(build) || !AZObserveHash(reference) ||
         StringLen(config_id)==0 || StringLen(config_version)==0 || StringLen(migration)==0)
         return AZFail(error,"broker_session_configuration","bound writer identity and directory required");
      m_directory=directory; m_binding=binding; m_build=build; m_reference=reference;
      m_config_id=config_id; m_config_version=config_version; m_migration=migration;
      m_file=file==NULL ? GetPointer(m_native) : file;
      m_previous="0000000000000000000000000000000000000000000000000000000000000000";
      m_sequence=0; m_last_day=0; m_count=0; m_day_started=false; m_tick_first=-1; m_tick_last=-1; m_tick_count=0;
      m_failed=false; m_configured=true; FolderCreate(m_directory,FILE_COMMON); return true;
   }
   long Sequence() { return m_sequence; }
   long DayCount() { return m_count; }
   bool BeginDay(const long day_start,AZError &error)
   {
      if(!m_configured) return AZFail(error,"broker_session_configuration","Configure required");
      if(m_failed) return AZFail(error,"broker_session_uncertain","failed writer requires restart verification");
      if(m_day_started) return AZFail(error,"broker_session_day","day already started; append it before starting another");
      if(day_start<=0 || day_start%86400!=0 || day_start>=9007199254740992 || day_start<=m_last_day) return AZFail(error,"broker_session_day","day start must strictly increase");
      m_day_started=true; m_day_start=day_start; m_tick_first=-1; m_tick_last=-1; m_tick_count=0; return true;
   }
   // Discard an uncommitted in-progress day without writing anything and
   // without touching the committed chain. This is the in-process analogue
   // of Recover discarding pre-restart tick accumulation: the driver uses
   // it only when the active day is stale (the current server day is at
   // least two days later), so a missed day is left unrecorded as a gap
   // instead of being backfilled. It never repairs, rewrites, or invents
   // a record for the discarded day.
   bool DiscardUncommittedDay(AZError &error)
   {
      if(!m_configured) return AZFail(error,"broker_session_configuration","Configure required");
      if(m_failed) return AZFail(error,"broker_session_uncertain","failed writer requires restart verification");
      if(!m_day_started) return AZFail(error,"broker_session_day","no uncommitted day to discard");
      m_day_started=false; m_day_start=0; m_tick_first=-1; m_tick_last=-1; m_tick_count=0; return true;
   }
   bool NoteTick(const long epoch,AZError &error)
   {
      if(!m_configured) return AZFail(error,"broker_session_configuration","Configure required");
      if(m_failed) return AZFail(error,"broker_session_uncertain","failed writer requires restart verification");
      if(!m_day_started) return AZFail(error,"broker_session_day","BeginDay required before tick accumulation");
      if(epoch<m_day_start || epoch>=m_day_start+86400) return AZFail(error,"broker_session_tick","tick outside the started server day");
      if(m_tick_count>0 && epoch<m_tick_last) return AZFail(error,"broker_session_tick","backward tick cannot extend evidence");
      if(m_tick_count==LONG_MAX) return AZFail(error,"broker_session_tick","tick count overflow");
      if(m_tick_count==0) m_tick_first=epoch; m_tick_last=epoch; m_tick_count++; return true;
   }
   bool AppendDay(const long day_start,const int weekday,const string date,
      const AZBrokerSession &trade[],const AZBrokerSession &quote[],
      const long captured,const string proof,const string map,const long expires,AZError &error)
   {
      if(!m_configured) return AZFail(error,"broker_session_configuration","Configure required");
      if(m_failed) return AZFail(error,"broker_session_uncertain","failed writer requires restart verification");
      if(day_start<=0 || day_start%86400!=0 || day_start>=9007199254740992 || day_start<=m_last_day || weekday<0 || weekday>6 || StringLen(date)!=10)
         return AZFail(error,"broker_session_day","day identity out of range or not increasing");
      if(ArraySize(trade)>8 || ArraySize(quote)>8)
         return AZFail(error,"broker_session_bound","more than 8 sessions per kind");
      if(m_count>=31) return AZFail(error,"broker_session_bound","more than 31 day records");
      if(!m_day_started || m_day_start!=day_start)
         return AZFail(error,"broker_session_day","BeginDay for this day required before append");
      if(!SessionsValid(day_start,trade,error) || !SessionsValid(day_start,quote,error)) return false;
      if(captured<day_start+82800) return AZFail(error,"broker_session_finalize","day record finalized before the day ended");
      for(int i=0;i<ArraySize(trade);i++) if(captured<trade[i].end_server) return AZFail(error,"broker_session_finalize","day record finalized before a session ended");
      for(int i=0;i<ArraySize(quote);i++) if(captured<quote[i].end_server) return AZFail(error,"broker_session_finalize","day record finalized before a session ended");
      if(StringLen(proof)==0 || StringLen(map)==0 || expires<=captured || expires>captured+600)
         return AZFail(error,"broker_session_clock","clock proof expired or outside the 600s window");
      if(m_tick_count==0) { if(m_tick_first!=-1 || m_tick_last!=-1) return AZFail(error,"broker_session_tick","tick state inconsistent"); }
      else if(m_tick_first<m_day_start || m_tick_last<m_tick_first || m_tick_last>=m_day_start+86400)
         return AZFail(error,"broker_session_tick","tick span outside the server day");
      if(!m_ready)
      {
         if(FileIsExist(m_directory+"manifest.json",FILE_COMMON) || FileIsExist(m_directory+"manifest.commit.json",FILE_COMMON) || FileIsExist(m_directory+"records.jsonl",FILE_COMMON))
            return AZFail(error,"broker_session_recover","existing collection requires Recover first");
         string manifest=Manifest(),digest;
         if(!AZTextDigest(manifest,digest) || !m_file.Replace(m_directory+"manifest.json",manifest) ||
            !m_file.Replace(m_directory+"manifest.commit.json",Marker(digest)))
         { m_failed=true; return AZFail(error,"broker_session_write","incomplete first publication preserved; collection refused"); }
         m_ready=true;
      }
      string body=Record(day_start,weekday,date,trade,quote,m_tick_first,m_tick_last,m_tick_count,captured,proof,map,expires),digest;
      if(!AZTextDigest(body,digest) || !m_file.Append(m_directory+"records.jsonl",Record(day_start,weekday,date,trade,quote,m_tick_first,m_tick_last,m_tick_count,captured,proof,map,expires,digest)))
      { m_failed=true; return AZFail(error,"broker_session_append","uncertain durable append; preserved prefix must be verified on restart"); }
      m_sequence++; m_previous=digest; m_last_day=day_start; m_count++; m_day_started=false; return true;
   }
   bool Recover(AZError &error)
   {
      if(!m_configured) return AZFail(error,"broker_session_configuration","Configure required");
      if(m_failed) return AZFail(error,"broker_session_uncertain","failed writer requires restart verification");
      string manifest,marker,raw,digest;
      if(!m_file.Read(m_directory+"manifest.json",manifest) || !m_file.Read(m_directory+"manifest.commit.json",marker) ||
         !AZTextDigest(manifest,digest) || marker!=Marker(digest) || manifest!=Manifest())
         return AZFail(error,"broker_session_manifest","bound canonical manifest/committed marker required");
      if(!m_file.Read(m_directory+"records.jsonl",raw) || StringLen(raw)==0 || StringSubstr(raw,StringLen(raw)-1)!="\n")
         return AZFail(error,"broker_session_chain","newline-terminated session chain required");
      long count=0,last_day=0; string previous="0000000000000000000000000000000000000000000000000000000000000000";
      int start=0;
      while(start<StringLen(raw))
      {
         int end=StringFind(raw,"\n",start); string line=StringSubstr(raw,start,end-start); start=end+1;
         long sequence=0,day_start=0,captured=0,expires=0,weekday=0,tick_first=0,tick_last=0,tick_count=0;
         string proof,map,hash,prev,date;
         AZBrokerSession trade[],quote[];
         if(!AZObserveLong(line,"sequence",sequence) || sequence!=count+1 ||
            !AZObserveLong(line,"day_start_server",day_start) || day_start<=last_day || day_start%86400!=0 ||
            !AZObserveLong(line,"captured_server",captured) || captured<day_start+82800 ||
            !AZObserveLong(line,"clock_expires_server",expires) || expires<=captured || expires>captured+600 ||
            !AZObserveText(line,"clock_proof_id",proof) || proof=="" || !AZObserveText(line,"clock_map_id",map) || map=="" ||
            !AZObserveText(line,"sha256",hash) || !AZObserveHash(hash) ||
            !AZObserveText(line,"prev_sha256",prev) || prev!=previous ||
            !AZObserveLong(line,"weekday",weekday) || weekday<0 || weekday>6 ||
            !AZObserveText(line,"date",date) || StringLen(date)!=10 ||
            !AZBrokerSessionsParse(line,"trade_sessions",trade,error) ||
            !AZBrokerSessionsParse(line,"quote_sessions",quote,error) ||
            !AZBrokerSessionsTick(line,"tick_first_server",tick_first) ||
            !AZBrokerSessionsTick(line,"tick_last_server",tick_last) ||
            !AZObserveLong(line,"tick_count",tick_count))
            return AZFail(error,"broker_session_chain","invalid fields in preserved chain");
         if(count>=31) return AZFail(error,"broker_session_bound","more than 31 day records");
         if(tick_count==0) { if(tick_first!=-1 || tick_last!=-1) return AZFail(error,"broker_session_chain","tick state inconsistent"); }
         else if(tick_first<day_start || tick_last<tick_first || tick_last>=day_start+86400)
            return AZFail(error,"broker_session_chain","tick span outside the server day");
         if(!SessionsValid(day_start,trade,error) || !SessionsValid(day_start,quote,error)) return false;
         for(int i=0;i<ArraySize(trade);i++) if(captured<trade[i].end_server) return AZFail(error,"broker_session_chain","record finalized before a session ended");
         for(int i=0;i<ArraySize(quote);i++) if(captured<quote[i].end_server) return AZFail(error,"broker_session_chain","record finalized before a session ended");
         m_previous=previous; m_sequence=count;
         string body=Record(day_start,(int)weekday,date,trade,quote,tick_first,tick_last,tick_count,captured,proof,map,expires),actual;
         if(!AZTextDigest(body,actual) || hash!=actual ||
            line!=Record(day_start,(int)weekday,date,trade,quote,tick_first,tick_last,tick_count,captured,proof,map,expires,hash))
            return AZFail(error,"broker_session_chain","canonical bytes, binding, sequence or SHA chain mismatch; never repair");
         count++; previous=hash; last_day=day_start;
      }
      if(count==0) return AZFail(error,"broker_session_chain","empty session chain");
      m_sequence=count; m_previous=previous; m_last_day=last_day; m_count=count; m_ready=true; m_day_started=false; return true;
   }
};
#endif

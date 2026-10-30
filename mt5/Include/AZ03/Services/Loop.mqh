#ifndef AZ03_SERVICES_LOOP_MQH
#define AZ03_SERVICES_LOOP_MQH
#include "../Types.mqh"
#include "../ServiceInputs.mqh"
#include "Outbox.mqh"
#include "Telegram.mqh"
#include "DeliveryMode.mqh"
#include "Calendar.mqh"
#include "ClockEvidence.mqh"
// S3 service loop — FROZEN wire contracts (see the S3 wire-contract freeze).
// One Step() performs at most one bounded HTTP request: a clock sample, a
// calendar fetch, or one delivery attempt. Requests are never retried
// inside a step, never unbounded, and the loop always returns between
// calls so a terminal stop is honoured promptly. Fairness: while a clock
// pair is being collected it completes first (at most two requests); any
// other due actions rotate in the fixed cycle delivery -> clock ->
// calendar, so a failing calendar (retry after 60 seconds) can never
// starve delivery, and a failing clock (retry after 60 seconds) can never
// starve the calendar. Outbox probing follows the S2 rotating scan; an
// event is only claimed inside Telegram delivery, never by probing.
// Durability: service-state.json (an Outbox-style schema/sha envelope)
// stores the published sequence/digest, the verified calendar (including
// its USD High windows), clock summary, config and next-attempt hints.
// service.bin itself is rebuilt from that checkpoint when it is missing
// or differs, so a crash between publication and checkpointing never
// silently restarts the sequence. Schedule hints are best-effort: after
// a restart every action whose hint has passed is simply due at once.
// The loop never writes credentials, never logs a secret, and never
// calls a trading API; the service program only publishes status and
// telemetry (service.bin + service-status.json).
// Provisioning files in the bound home (all fail-closed, last-good kept):
//   az03-services.config  key=value: server,login,symbol,magic,
//                         config_id,config_version (no secrets). Config
//                         ids/versions reject DEL (127) and stray spaces;
//                         every field rejects control characters.
// When delivery is enabled, credentials are reloaded in Step's config block
// (every 300 s, retry
// +60 s on any config/credential failure): file I/O only, no HTTP, so
// the one-request-per-Step rule is unaffected, and a failed reload
// keeps the last-good credentials (Credentials.mqh parses into locals
// and assigns only on success). Credential rotation therefore takes
// effect at the next config-block reload, not only at service restart.
// Checkpoint rebuild: either rebuild path attaches the loadable
// clockmap.bin whenever it loads and lets the full-snapshot digest
// check arbitrate. This matters because BuildSnapshot attaches the map
// whenever it is loaded, regardless of validation, while the checkpoint
// records only the validated-evidence map digest (empty until the
// first successful validation): a publication made after the first
// clock/calendar Step but before the first validation must still be
// rebuildable from a loadable map, and a substituted map cannot
// reproduce the published digest, so the genuinely unreproducible
// case still fails closed with service_state_recovery.
//   clockmap.bin          AZReadCommittedBinary wrapper, format
//                         "az03-clockmap-v1", payload = AZClockMap codec
//                         bytes. Clock readiness requires this map; the
//                         loop validates measurements against it and never
//                         rewrites it or derives an offset from machine UTC.
//   az03-services.credentials  existing S1/S2 credential file (secrets).
// Published files:
//   service.bin           AZReadCommittedBinary wrapper, format
//                         "az03-service-v1", payload = AZServiceCode bytes
//                         (field order in ServiceInputs.mqh, frozen).
//   service.status.json   M1 monitor JSON, schema 1, positive sequence,
//                         exact binding; .json.commit carries schema 1,
//                         sequence and SHA256 of the exact body bytes.
struct AZServiceLoopStatus
{
   string outbox_status;
   string calendar_status;
   string clock_status;
   bool calendar_verified;
   bool clock_verified;
   bool stopping;
   long sequence;
   string last_error;
   string action;
   string config_id;
   string config_version;
   AZServiceLoopStatus() { outbox_status=""; calendar_status="waiting"; clock_status="waiting"; calendar_verified=false; clock_verified=false; stopping=false; sequence=0; last_error=""; action="idle"; config_id=""; config_version=""; }
};
struct AZServiceConfig
{
   AZBinding binding;
   string config_id;
   string config_version;
   bool loaded;
   AZServiceConfig() { config_id=""; config_version=""; loaded=false; }
};
bool AZPublishServiceSnapshot(const string home,const AZServiceSnapshot &snapshot,AZError &error)
{
   AZServiceSnapshot copy=snapshot; CAZBinaryIO io; uchar payload[];
   if(!AZServiceCode(io,copy) || !io.Bytes(payload)) return AZFail(error,"service_publish_encode","service snapshot encoding failed");
   string digest; if(!AZBinaryDigest(payload,digest)) return AZFail(error,"service_publish_encode","service snapshot digest failed");
   string hex=""; for(int i=0;i<ArraySize(payload);i++) hex+=StringFormat("%02x",payload[i]);
   CAZBinaryIO wrap; string format="az03-service-v1"; int n=ArraySize(payload); string marker="COMMITTED";
   if(!wrap.Text(format) || !wrap.Int(n) || !wrap.Text(hex) || !wrap.Text(digest) || !wrap.Text(marker)) return AZFail(error,"service_publish_encode","service snapshot wrapper failed");
   uchar bytes[]; if(!wrap.Bytes(bytes)) return AZFail(error,"service_publish_encode","service snapshot wrapper failed");
   int h=FileOpen(home+"service.bin.tmp",FILE_COMMON|FILE_WRITE|FILE_BIN);
   if(h==INVALID_HANDLE) return AZFail(error,"service_publish_write","service publication unavailable");
   ResetLastError(); bool ok=FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes); FileFlush(h); ok=ok && GetLastError()==0; FileClose(h);
   if(!ok || !FileMove(home+"service.bin.tmp",FILE_COMMON,home+"service.bin",FILE_COMMON|FILE_REWRITE))
      return AZFail(error,"service_publish_write","service publication replacement failed");
   return true;
}
bool AZLoopEnvelopeRead(const string name,string &body)
{
   string raw,digest,actual; long schema; CAZServiceJson j;
   if(!AZServiceRead(name,raw) || !j.Parse(raw) || j.Type(0)!="object" || !j.Only(0,"schema|sha256|state_json") ||
      !j.Integer(0,"schema",schema) || schema!=1 || !j.String(0,"sha256",digest) || !j.String(0,"state_json",body) ||
      !AZServiceHash(body,actual) || digest!=actual) return false;
   return true;
}
class CAZServiceLoop
{
private:
   IAZHttp *m_cloudflare;
   IAZHttp *m_google;
   IAZHttp *m_calendar_http;
   CAZCredentials *m_credentials;
   CAZOutbox *m_outbox;
   CAZTelegram *m_telegram;
   AZDeliveryMode m_delivery_mode;
   string m_home;
   AZBinding m_binding;
   AZServiceConfig m_config;
   AZServiceSnapshot m_snapshot;
   AZCalendar m_calendar;
   AZClockEvidence m_evidence;
   AZClockMap m_map;
   bool m_map_loaded;
   string m_map_digest;
   string m_evidence_map_digest;
   AZClockSample m_samples[];
   bool m_collecting;
   bool m_stop;
   bool m_clock_resolved;
   bool m_calendar_resolved;
   string m_calendar_fetch_status;
   long m_next_calendar;
   long m_next_clock;
   long m_next_config;
   long m_sequence;
   string m_digest;
   long m_calendar_verified_utc;
   long m_calendar_server_at_fetch;
   string m_last_action;
   string m_last_error;
   string m_last_served;
   string m_outbox_status;
   bool ParseConfig(const string text,AZServiceConfig &config,AZError &error)
   {
      AZServiceConfig parsed; string lines[]; int n=StringSplit(text,'\n',lines),seen=0;
      for(int i=0;i<n;i++)
      {
         string line=lines[i]; int len=StringLen(line);
         if(len>0 && StringSubstr(line,len-1)=="\r") line=StringSubstr(line,0,len-1);
         if(StringLen(line)==0 && i==n-1) continue;
         int eq=StringFind(line,"=");
         if(eq<=0) return AZFail(error,"service_config_malformed","malformed service config line");
         string key=StringSubstr(line,0,eq),value=StringSubstr(line,eq+1); int bit=0;
         if(key=="server") { bit=1; parsed.binding.server=value; }
         else if(key=="login") { bit=2; parsed.binding.login=value; }
         else if(key=="symbol") { bit=4; parsed.binding.symbol=value; }
         else if(key=="magic") { bit=8; parsed.binding.magic=value; }
         else if(key=="config_id") { bit=16; parsed.config_id=value; }
         else if(key=="config_version") { bit=32; parsed.config_version=value; }
         else return AZFail(error,"service_config_malformed","unknown service config key");
         if((seen&bit)!=0 || StringLen(value)==0) return AZFail(error,"service_config_malformed","duplicate or empty service config field");
         seen|=bit;
         for(int j=0;j<StringLen(value);j++)
         {
            ushort c=StringGetCharacter(value,j);
            if(c<32 || c==127) return AZFail(error,"service_config_malformed","control character in service config field");
            if((key=="config_id" || key=="config_version") && c==32) return AZFail(error,"service_config_malformed","whitespace in service config id or version");
         }
      }
      if(seen!=63 || !AZBindingValid(parsed.binding)) return AZFail(error,"service_config_incomplete","complete service config binding required");
      if(!AZServiceBindingMatches(parsed.binding,m_binding)) return AZFail(error,"service_config_binding","service config binding differs from loop binding");
      parsed.loaded=true; config=parsed; return true;
   }
   bool ReloadClockMap(AZError &error)
   {
      uchar payload[]; AZClockMap staged;
      if(!AZReadCommittedBinary(m_home+"clockmap.bin","az03-clockmap-v1",payload,error)) return false;
      CAZBinaryIO io; io.Decode(payload);
      if(!AZStateCodeAZClockMap(io,staged) || !io.End() || !staged.verified || StringLen(staged.id)==0 || StringLen(staged.map_version)==0)
         return AZFail(error,"service_clock_map","provisioned clock map is incomplete");
      string digest; if(!AZClockMapDigest(staged,digest)) return AZFail(error,"service_clock_map","provisioned clock map digest failed");
      m_map=staged; m_map_loaded=true; m_map_digest=digest; return true;
   }
   long UtcNowEstimate(const long now_server)
   {
      if(m_map_loaded)
      {
         datetime mapped=0; AZError ignored;
         if(AZMapTime(now_server,m_map,mapped,ignored)) return (long)mapped;
      }
      if(m_calendar.verified && m_calendar_server_at_fetch>0 && m_calendar_verified_utc>0)
         return m_calendar_verified_utc+(now_server-m_calendar_server_at_fetch);
      return -1;
   }
   string CalendarStatusNow(const long now_server)
   {
      if(m_calendar.verified)
      {
         long utc=UtcNowEstimate(now_server);
         if(utc>=0 && utc>=m_calendar.from_utc && utc<m_calendar.until_utc && utc>=m_calendar_verified_utc &&
            utc-m_calendar_verified_utc<=43200) return "ready";
         if(!m_calendar_resolved && m_sequence>0) return m_snapshot.calendar_status;
         return "stale";
      }
      if(!m_calendar_resolved && m_sequence>0) return m_snapshot.calendar_status;
      if(m_calendar_fetch_status=="empty") return "empty";
      if(m_calendar_fetch_status=="failed") return "failed";
      return "waiting";
   }
   string ClockStatusNow(const long now_server)
   {
      if(m_evidence.verified && m_map_loaded && m_map_digest==m_evidence_map_digest && now_server<m_evidence.expires_server)
         return "ready";
      if(!m_clock_resolved && m_sequence>0) return m_snapshot.clock_status;
      if(m_evidence.verified && now_server>=m_evidence.expires_server) return "stale";
      return "waiting";
   }
   AZCalendarEvidence CalendarEvidence()
   {
      AZCalendarEvidence e; e.binding=m_binding; e.id=""; e.source_id="";
      if(StringLen(m_calendar.week_id)>0) { e.id=m_calendar.week_id; e.source_id=m_calendar.source_id; e.from_utc=m_calendar.from_utc; e.until_utc=m_calendar.until_utc; ArrayResize(e.events,ArraySize(m_calendar.events)); for(int i=0;i<ArraySize(m_calendar.events);i++) e.events[i]=m_calendar.events[i]; }
      return e;
   }
   AZServiceSnapshot BuildSnapshot(const long now_server)
   {
      AZServiceSnapshot s; s.binding=m_binding; s.id="az03-service-v1"; s.sequence=m_sequence; s.clock_proof_id="";
      s.produced_server=m_snapshot.produced_server; s.expires_server=m_snapshot.expires_server;
      s.clock_status=ClockStatusNow(now_server); s.calendar_status=CalendarStatusNow(now_server);
      if(m_map_loaded) s.clock=m_map;
      s.calendar=CalendarEvidence();
      s.clock_source_id=AZ03_CLOCK_SOURCE_ID; s.clock_source_version=AZ03_CLOCK_SOURCE_VERSION;
      if(m_evidence.verified && m_map_loaded && m_map_digest==m_evidence_map_digest)
      {
         s.clock_proof_id=m_evidence.proof_id; s.clock_observed_server=m_evidence.observed_server; s.clock_expires_server=m_evidence.expires_server;
      }
      if(m_config.loaded) { s.config_id=m_config.config_id; s.config_version=m_config.config_version; }
      return s;
   }
   bool WriteStatus(const long now_server)
   {
      // Before the first committed service publication, status remains
      // unavailable. The monitor requires a positive committed sequence.
      if(m_sequence<=0) return true;
      string json="{\"schema\":1,\"producer_schema\":\"az03.service.status.v1\",\"binding\":"+AZServiceBindingJSON(m_binding)+
         ",\"sequence\":"+IntegerToString(m_sequence)+",\"clock_status\":"+AZJsonString(ClockStatusNow(now_server))+
         ",\"calendar_status\":"+AZJsonString(CalendarStatusNow(now_server))+",\"outbox\":"+AZJsonString(m_outbox_status)+
         ",\"delivery_mode\":"+AZJsonString(m_delivery_mode==AZ_DELIVERY_TELEGRAM ? "telegram" : "disabled")+
         ",\"config_id\":"+AZJsonString(m_config.loaded ? m_config.config_id : "")+",\"config_version\":"+AZJsonString(m_config.loaded ? m_config.config_version : "")+
         ",\"clock_proof_id\":"+AZJsonString(m_evidence.proof_id)+",\"calendar_id\":"+AZJsonString(m_calendar.week_id)+
         ",\"produced_server\":"+IntegerToString(m_snapshot.produced_server)+",\"expires_server\":"+IntegerToString(m_snapshot.expires_server)+
         ",\"last_error\":"+AZJsonString(m_last_error)+",\"stopping\":"+(m_stop ? "true" : "false")+",\"action\":"+AZJsonString(m_last_action)+"}";
      string digest;
      if(!AZServiceHash(json,digest) || !AZServiceWrite(m_home+"service.status.json",json)) return false;
      // Each replacement is atomic; publish the commit marker last. A
      // crash between them leaves a checksum mismatch for the reader,
      // never a partly published status accepted as current evidence.
      string marker="{\"schema\":1,\"sequence\":"+IntegerToString(m_sequence)+",\"sha256\":"+AZJsonString(digest)+"}";
      return AZServiceWrite(m_home+"service.status.json.commit",marker);
   }
   string CheckpointJson()
   {
      string events="[";
      for(int i=0;i<ArraySize(m_calendar.events);i++)
      {
         AZCalendarEvent e=m_calendar.events[i]; if(i>0) events+=",";
         events+="{\"id\":"+AZJsonString(e.id)+",\"currency\":"+AZJsonString(e.currency)+",\"from_utc\":"+IntegerToString(e.from_utc)+",\"until_utc\":"+IntegerToString(e.until_utc)+"}";
      }
      events+="]";
      return "{\"binding\":"+AZServiceBindingJSON(m_binding)+",\"sequence\":"+IntegerToString(m_sequence)+",\"digest\":"+AZJsonString(m_digest)+
         ",\"produced_server\":"+IntegerToString(m_snapshot.produced_server)+",\"expires_server\":"+IntegerToString(m_snapshot.expires_server)+
         ",\"config_id\":"+AZJsonString(m_config.loaded ? m_config.config_id : "")+",\"config_version\":"+AZJsonString(m_config.loaded ? m_config.config_version : "")+
         ",\"next_calendar_server\":"+IntegerToString(m_next_calendar)+",\"next_clock_server\":"+IntegerToString(m_next_clock)+",\"next_config_server\":"+IntegerToString(m_next_config)+
         ",\"calendar_id\":"+AZJsonString(m_calendar.week_id)+",\"calendar_source_id\":"+AZJsonString(m_calendar.source_id)+
         ",\"calendar_from_utc\":"+IntegerToString(m_calendar.from_utc)+",\"calendar_until_utc\":"+IntegerToString(m_calendar.until_utc)+
         ",\"calendar_verified_utc\":"+IntegerToString(m_calendar_verified_utc)+",\"calendar_server_at_fetch\":"+IntegerToString(m_calendar_server_at_fetch)+
         ",\"calendar_status\":"+AZJsonString(m_snapshot.calendar_status)+",\"clock_status\":"+AZJsonString(m_snapshot.clock_status)+
         ",\"clock_proof_id\":"+AZJsonString(m_evidence.proof_id)+",\"clock_observed_server\":"+IntegerToString(m_evidence.observed_server)+
         ",\"clock_expires_server\":"+IntegerToString(m_evidence.expires_server)+",\"clock_map_digest\":"+AZJsonString(m_evidence_map_digest)+
         ",\"calendar_events\":"+events+"}";
   }
   bool SaveCheckpoint()
   {
      string body=CheckpointJson(),digest;
      return AZServiceHash(body,digest) && AZServiceWrite(m_home+"service-state.json",
         "{\"schema\":1,\"sha256\":"+AZJsonString(digest)+",\"state_json\":"+AZJsonString(body)+"}");
   }
   bool LoadCheckpoint(AZError &error)
   {
      string body; CAZServiceJson j;
      if(!AZLoopEnvelopeRead(m_home+"service-state.json",body) || !j.Parse(body) || j.Type(0)!="object" ||
         !j.Only(0,"binding|sequence|digest|produced_server|expires_server|config_id|config_version|next_calendar_server|next_clock_server|next_config_server|calendar_id|calendar_source_id|calendar_from_utc|calendar_until_utc|calendar_verified_utc|calendar_server_at_fetch|calendar_status|clock_status|clock_proof_id|clock_observed_server|clock_expires_server|clock_map_digest|calendar_events") ||
         !AZServiceBindingJSONMatches(j,j.Find(0,"binding"),m_binding))
         return AZFail(error,"service_state_corrupt","durable service checkpoint refused; never reset");
      long sequence=0,produced=0,expires=0,next_cal=0,next_clock=0,next_cfg=0,cal_from=0,cal_until=0,cal_verified=0,cal_server=0,clk_obs=0,clk_exp=0;
      string digest,config_id,config_version,cal_id,cal_source,cal_status,clk_status,clk_proof,clk_digest;
      if(!j.Integer(0,"sequence",sequence) || sequence<0 || !j.String(0,"digest",digest) ||
         !j.Integer(0,"produced_server",produced) || !j.Integer(0,"expires_server",expires) ||
         !j.String(0,"config_id",config_id) || !j.String(0,"config_version",config_version) ||
         !j.Integer(0,"next_calendar_server",next_cal) || !j.Integer(0,"next_clock_server",next_clock) || !j.Integer(0,"next_config_server",next_cfg) ||
         !j.String(0,"calendar_id",cal_id) || !j.String(0,"calendar_source_id",cal_source) ||
         !j.Integer(0,"calendar_from_utc",cal_from) || !j.Integer(0,"calendar_until_utc",cal_until) ||
         !j.Integer(0,"calendar_verified_utc",cal_verified) || !j.Integer(0,"calendar_server_at_fetch",cal_server) ||
         !j.String(0,"calendar_status",cal_status) || !j.String(0,"clock_status",clk_status) ||
         !j.String(0,"clock_proof_id",clk_proof) || !j.Integer(0,"clock_observed_server",clk_obs) || !j.Integer(0,"clock_expires_server",clk_exp) ||
         !j.String(0,"clock_map_digest",clk_digest))
         return AZFail(error,"service_state_corrupt","durable service checkpoint fields refused");
      int events_node=j.Find(0,"calendar_events");
      if(j.Type(events_node)!="array") return AZFail(error,"service_state_corrupt","checkpoint calendar events refused");
      AZCalendar cal; cal.week_id=cal_id; cal.source_id=cal_source; cal.from_utc=cal_from; cal.until_utc=cal_until;
      cal.verified_utc=cal_verified; cal.verified=(cal_status=="ready" && StringLen(cal_id)>0);
      int count=j.ChildCount(events_node);
      if(count>256) return AZFail(error,"service_state_corrupt","checkpoint calendar events exceed bound");
      ArrayResize(cal.events,count);
      for(int i=0;i<count;i++)
      {
         int node=j.Child(events_node,i); string id,currency; long from=0,until=0;
         if(j.Type(node)!="object" || !j.Only(node,"id|currency|from_utc|until_utc") || !j.String(node,"id",id) ||
            !j.String(node,"currency",currency) || !j.Integer(node,"from_utc",from) || !j.Integer(node,"until_utc",until))
            return AZFail(error,"service_state_corrupt","checkpoint calendar event refused");
         cal.events[i].id=id; cal.events[i].currency=currency; cal.events[i].from_utc=from; cal.events[i].until_utc=until;
      }
      cal.event_count=count;
      m_sequence=sequence; m_digest=digest; m_next_calendar=next_cal; m_next_clock=next_clock; m_next_config=next_cfg;
      m_calendar=cal; m_calendar_verified_utc=cal_verified; m_calendar_server_at_fetch=cal_server;
      m_evidence_map_digest=clk_digest;
      if(StringLen(clk_proof)>0) { m_evidence.verified=true; m_evidence.proof_id=clk_proof; m_evidence.observed_server=clk_obs; m_evidence.expires_server=clk_exp; m_evidence.source_id=AZ03_CLOCK_SOURCE_ID; m_evidence.source_version=AZ03_CLOCK_SOURCE_VERSION; }
      if(StringLen(config_id)>0) { m_config.loaded=true; m_config.binding=m_binding; m_config.config_id=config_id; m_config.config_version=config_version; }
      m_clock_resolved=true; m_calendar_resolved=true;
      // The checkpoint is the durable truth for the last publication, so
      // the in-memory snapshot is restored from it (clock map bytes live
      // in clockmap.bin and are re-attached by either rebuild path below
      // whenever the map loads; the digest check there arbitrates).
      m_snapshot.binding=m_binding; m_snapshot.id="az03-service-v1"; m_snapshot.sequence=sequence;
      m_snapshot.produced_server=produced; m_snapshot.expires_server=expires;
      m_snapshot.clock_status=clk_status; m_snapshot.calendar_status=cal_status;
      m_snapshot.calendar.binding=m_binding; m_snapshot.calendar.id=cal_id; m_snapshot.calendar.source_id=cal_source;
      m_snapshot.calendar.from_utc=cal_from; m_snapshot.calendar.until_utc=cal_until;
      ArrayResize(m_snapshot.calendar.events,ArraySize(cal.events));
      for(int i=0;i<ArraySize(cal.events);i++) m_snapshot.calendar.events[i]=cal.events[i];
      m_snapshot.clock_proof_id=clk_proof; m_snapshot.clock_observed_server=clk_obs; m_snapshot.clock_expires_server=clk_exp;
      m_snapshot.clock_source_id=AZ03_CLOCK_SOURCE_ID; m_snapshot.clock_source_version=AZ03_CLOCK_SOURCE_VERSION;
      m_snapshot.config_id=config_id; m_snapshot.config_version=config_version;
      return true;
   }
   bool PublishIfChanged(const long now_server,AZError &error)
   {
      if(now_server<=0) return AZFail(error,"service_clock_unavailable","broker server time required for publication");
      AZServiceSnapshot candidate=BuildSnapshot(now_server);
      if(m_sequence>0)
      {
         string compared; if(!AZServiceDigest(candidate,compared)) return AZFail(error,"service_publish_encode","service snapshot digest failed");
         bool extend=m_snapshot.expires_server>0 && now_server>=m_snapshot.expires_server-3600;
         if(compared==m_digest && !extend) return true;
         candidate.sequence=m_sequence+1;
      }
      else candidate.sequence=1;
      candidate.produced_server=now_server; candidate.expires_server=now_server+43200;
      if(!AZPublishServiceSnapshot(m_home,candidate,error)) return false;
      m_sequence=candidate.sequence; m_snapshot=candidate;
      if(!AZServiceDigest(candidate,m_digest)) return AZFail(error,"service_publish_encode","service snapshot digest failed");
      m_outbox_status=m_delivery_mode==AZ_DELIVERY_TELEGRAM ? m_outbox.StatusSummary() : "disabled";
      if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint failed after publication");
      if(!WriteStatus(now_server)) return AZFail(error,"service_state_write","service status publication failed");
      return true;
   }
public:
   CAZServiceLoop() { m_cloudflare=NULL; m_google=NULL; m_calendar_http=NULL; m_credentials=NULL; m_outbox=NULL; m_telegram=NULL; m_delivery_mode=AZ_DELIVERY_DISABLED; m_home=""; m_map_loaded=false; m_map_digest=""; m_evidence_map_digest=""; m_collecting=false; m_stop=false; m_clock_resolved=false; m_calendar_resolved=false; m_calendar_fetch_status=""; m_next_calendar=0; m_next_clock=0; m_next_config=0; m_sequence=0; m_digest=""; m_calendar_verified_utc=0; m_calendar_server_at_fetch=0; m_last_action="idle"; m_last_error=""; m_last_served=""; m_outbox_status=""; }
   bool Configure(const AZDeliveryMode delivery_mode,IAZHttp *cloudflare,IAZHttp *google,IAZHttp *calendar_http,CAZCredentials *credentials,CAZOutbox *outbox,CAZTelegram *telegram,const string home,const AZBinding &binding,AZError &error)
   {
      string root="AZ03-Native/",expected_home;
      if(MQLInfoInteger(MQL_TESTER)) root="AZ03-Test/"+StringSubstr(home,10,32)+"/";
      if(CheckPointer(cloudflare)==POINTER_INVALID || CheckPointer(google)==POINTER_INVALID || CheckPointer(calendar_http)==POINTER_INVALID ||
         (delivery_mode!=AZ_DELIVERY_DISABLED && delivery_mode!=AZ_DELIVERY_TELEGRAM) ||
         !AZStorageDirectory(root,binding,expected_home,error) || expected_home!=home)
         return AZFail(error,"service_loop_config","explicit delivery mode, bound home and clock/calendar transports required");
      if(delivery_mode==AZ_DELIVERY_TELEGRAM &&
         (CheckPointer(credentials)==POINTER_INVALID || CheckPointer(outbox)==POINTER_INVALID || CheckPointer(telegram)==POINTER_INVALID ||
          !credentials.BindingMatches(binding) || !outbox.BindingMatches(binding) || home!=outbox.Home() || !telegram.BindingMatches(binding,credentials,outbox)))
         return AZFail(error,"service_loop_config","bound credentials, durable outbox and delivery session required");
      m_delivery_mode=delivery_mode;
      m_cloudflare=cloudflare; m_google=google; m_calendar_http=calendar_http;
      m_credentials=delivery_mode==AZ_DELIVERY_TELEGRAM ? credentials : NULL;
      m_outbox=delivery_mode==AZ_DELIVERY_TELEGRAM ? outbox : NULL;
      m_telegram=delivery_mode==AZ_DELIVERY_TELEGRAM ? telegram : NULL;
      m_outbox_status=delivery_mode==AZ_DELIVERY_TELEGRAM ? "" : "disabled";
      m_home=home; m_binding=binding;
      bool have_checkpoint=FileIsExist(home+"service-state.json",FILE_COMMON);
      bool have_bin=FileIsExist(home+"service.bin",FILE_COMMON);
      if(have_checkpoint && !LoadCheckpoint(error)) return false;
      if(have_bin)
      {
         CAZServiceInputs inputs; AZServiceSnapshot staged; AZError load_error;
         if(!inputs.Configure(home,binding,load_error) || !inputs.Load(staged,load_error))
         {
            if(!have_checkpoint || m_sequence==0) return AZFail(error,"service_state_recovery","committed service publication corrupt without a usable checkpoint; never reset");
            // Checkpoint is the durable truth: rebuild the publication
            // from it byte-exactly (same sequence, produced and digest).
            // Attach the loadable clock map whenever it loads and let
            // the digest check below arbitrate: the published snapshot
            // carries the map whenever it was loaded (BuildSnapshot),
            // even before any clock validation, while the checkpoint's
            // evidence map digest is empty until the first validation,
            // so gating on that digest would make the common
            // unvalidated-clock rebuild unreproducible. A substituted
            // map cannot reproduce m_digest, and a publication whose
            // snapshot carried a map cannot reproduce its digest without
            // one, so both genuinely unreproducible cases still fail
            // closed below instead of resetting the sequence.
            AZServiceSnapshot candidate=m_snapshot;
            {
               AZError map_error;
               if(ReloadClockMap(map_error)) candidate.clock=m_map;
            }
            string rebuilt_digest;
            if(!AZServiceDigest(candidate,rebuilt_digest) || rebuilt_digest!=m_digest)
               return AZFail(error,"service_state_recovery","checkpoint snapshot does not reproduce the published digest; never republish a different snapshot under the same sequence");
            if(!AZPublishServiceSnapshot(home,candidate,error)) return false;
            m_snapshot=candidate;
            if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint repair failed");
         }
         else
         {
         string digest; if(!AZServiceDigest(staged,digest)) return AZFail(error,"service_publish_encode","service snapshot digest failed");
         if(have_checkpoint && (m_sequence!=staged.sequence || m_digest!=digest))
         {
            // Published artifact is newer than the checkpoint (crash window):
            // adopt it, never restart its sequence. Calendar age is then
            // estimated from the publication time until the next fetch.
            m_sequence=staged.sequence; m_digest=digest; m_snapshot=staged;
            m_calendar.week_id=staged.calendar.id; m_calendar.source_id=staged.calendar.source_id;
            m_calendar.from_utc=staged.calendar.from_utc; m_calendar.until_utc=staged.calendar.until_utc;
            m_calendar.verified=staged.calendar_status=="ready";
            ArrayResize(m_calendar.events,ArraySize(staged.calendar.events));
            for(int i=0;i<ArraySize(staged.calendar.events);i++) m_calendar.events[i]=staged.calendar.events[i];
            m_calendar.event_count=ArraySize(m_calendar.events);
            if(staged.clock_proof_id!="") { m_evidence.verified=true; m_evidence.proof_id=staged.clock_proof_id; m_evidence.observed_server=staged.clock_observed_server; m_evidence.expires_server=staged.clock_expires_server; }
            if(staged.config_id!="") { m_config.loaded=true; m_config.binding=binding; m_config.config_id=staged.config_id; m_config.config_version=staged.config_version; }
            m_calendar_verified_utc=0; m_calendar_server_at_fetch=0; m_next_calendar=0; m_next_clock=0; m_next_config=0;
            m_calendar_resolved=false; m_clock_resolved=false;
            if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint repair failed");
         }
         else if(!have_checkpoint)
         {
            m_sequence=staged.sequence; m_digest=digest; m_snapshot=staged;
            m_calendar.week_id=staged.calendar.id; m_calendar.source_id=staged.calendar.source_id;
            m_calendar.from_utc=staged.calendar.from_utc; m_calendar.until_utc=staged.calendar.until_utc;
            m_calendar.verified=staged.calendar_status=="ready";
            ArrayResize(m_calendar.events,ArraySize(staged.calendar.events));
            for(int i=0;i<ArraySize(staged.calendar.events);i++) m_calendar.events[i]=staged.calendar.events[i];
            m_calendar.event_count=ArraySize(m_calendar.events);
            if(staged.clock_proof_id!="") { m_evidence.verified=true; m_evidence.proof_id=staged.clock_proof_id; m_evidence.observed_server=staged.clock_observed_server; m_evidence.expires_server=staged.clock_expires_server; }
            if(staged.config_id!="") { m_config.loaded=true; m_config.binding=binding; m_config.config_id=staged.config_id; m_config.config_version=staged.config_version; }
            m_calendar_verified_utc=0; m_calendar_server_at_fetch=0; m_next_calendar=0; m_next_clock=0; m_next_config=0;
            m_calendar_resolved=false; m_clock_resolved=false;
            if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint repair failed");
         }
         else
         {
            m_snapshot=staged;
            AZError map_error; if(ReloadClockMap(map_error)) { /* map available for later validation */ }
         }
         }
      }
      else if(have_checkpoint && m_sequence>0)
      {
         // Checkpoint without a publication: rebuild it byte-exactly from
         // the checkpoint snapshot (same sequence, produced and digest).
         // Same attach-and-arbitrate rule as the corrupt-bin path above:
         // a loadable map is attached whenever it loads (including the
         // unvalidated-clock case, where the evidence map digest is
         // empty), and the digest check below refuses a substituted map
         // or a missing map that the publication actually carried.
         AZServiceSnapshot candidate=m_snapshot;
         {
            AZError map_error;
            if(ReloadClockMap(map_error)) candidate.clock=m_map;
         }
         string rebuilt_digest;
         if(!AZServiceDigest(candidate,rebuilt_digest) || rebuilt_digest!=m_digest)
            return AZFail(error,"service_state_recovery","checkpoint snapshot does not reproduce the published digest; never republish a different snapshot under the same sequence");
         if(!AZPublishServiceSnapshot(home,candidate,error)) return false;
         m_snapshot=candidate;
         if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint repair failed");
      }
      return true;
   }
   bool ReloadConfig(AZError &error)
   {
      string text; AZServiceConfig parsed;
      if(!AZServiceRead(m_home+"az03-services.config",text)) return AZFail(error,"service_config_missing","service config unavailable; last-good config kept");
      if(!ParseConfig(text,parsed,error)) return false;
      m_config=parsed; return true;
   }
   void RequestStop() { m_stop=true; }
   void Snapshot(AZServiceSnapshot &snapshot) { snapshot=m_snapshot; }
   long Sequence() { return m_sequence; }
   string LastAction() { return m_last_action; }
   string LastError() { return m_last_error; }
   string ConfigId() { return m_config.loaded ? m_config.config_id : ""; }
   string ConfigVersion() { return m_config.loaded ? m_config.config_version : ""; }
   string Home() { return m_home; }
   bool Step(const datetime now,AZServiceSnapshot &snapshot,AZError &error)
   {
      snapshot=m_snapshot; error.code=""; error.message="";
      if(m_stop) { m_last_action="stopped"; snapshot=m_snapshot; return true; }
      long now_server=(long)now;
      if(now_server<=0) { m_last_error="service_clock_unavailable"; m_last_action="idle"; return true; }
      if(now_server>=m_next_config)
      {
         // Config reload and credential reload share this block. Both
         // are file I/O only (no HTTP), so the one-request-per-Step
         // rule is unaffected; a failed credential reload keeps the
         // last-good credentials and retries after 60 s with config.
         AZError config_error;
         bool config_ok=ReloadConfig(config_error);
         AZError credential_error; bool credential_ok=true;
         if(m_delivery_mode==AZ_DELIVERY_TELEGRAM) credential_ok=m_credentials.Reload(credential_error);
         if(!credential_ok) m_last_error=credential_error.code;
         m_next_config=now_server+(config_ok && credential_ok ? 300 : 60);
         SaveCheckpoint();
      }
      AZEvent delivery_event; AZError delivery_error;
      bool have_delivery=false;
      if(m_delivery_mode==AZ_DELIVERY_TELEGRAM) have_delivery=m_outbox.Next((datetime)now_server,delivery_event,delivery_error);
      bool clock_due=m_collecting || now_server>=m_next_clock;
      bool calendar_due=now_server>=m_next_calendar;
      string action="";
      if(m_collecting) action="clock";
      else
      {
         string cycle[]={"delivery","clock","calendar"};
         int start=0;
         for(int i=0;i<3;i++) if(cycle[i]==m_last_served) start=i+1;
         for(int k=0;k<3;k++)
         {
            string kind=cycle[(start+k)%3];
            if(kind=="delivery" && have_delivery) { action="delivery"; break; }
            if(kind=="clock" && clock_due) { action="clock"; break; }
            if(kind=="calendar" && calendar_due) { action="calendar"; break; }
         }
      }
      m_last_action=action=="" ? "idle" : action;
      if(action=="clock")
      {
         AZError clock_error;
         if(!ReloadClockMap(clock_error))
         {
            m_next_clock=now_server+60; m_collecting=false; ArrayResize(m_samples,0); m_last_error=clock_error.code; m_clock_resolved=true;
         }
         else
         {
            if(m_evidence.verified && m_map_digest!=m_evidence_map_digest)
            {
               AZClockEvidence cleared; m_evidence=cleared; m_evidence_map_digest=""; ArrayResize(m_samples,0); m_collecting=false;
            }
            int count=ArraySize(m_samples);
            IAZHttp *http=(count==0 ? m_cloudflare : m_google);
            string source=(count==0 ? "cloudflare_trace" : "google_generate_204");
            string endpoint=(count==0 ? "https://www.cloudflare.com/cdn-cgi/trace?az03="+IntegerToString(now_server)
                                      : "https://www.google.com/generate_204?az03="+IntegerToString(now_server));
            uchar empty_body[]; AZHttpReply reply;
            if(!http.Request("GET",endpoint,empty_body,3000,reply,clock_error))
            {
               m_next_clock=now_server+60; m_collecting=false; ArrayResize(m_samples,0); m_last_error=clock_error.code; m_clock_resolved=true;
            }
            else
            {
               AZClockSample sample;
               if(!AZClockSampleFromReply(source,now_server,reply,sample,clock_error))
               {
                  m_next_clock=now_server+60; m_collecting=false; ArrayResize(m_samples,0); m_last_error=clock_error.code; m_clock_resolved=true;
               }
               else
               {
                  ArrayResize(m_samples,count+1); m_samples[count]=sample;
                  if(ArraySize(m_samples)>=2)
                  {
                     AZClockEvidence validated;
                     if(AZValidateClockAgainstMap(m_samples,m_map,validated,clock_error))
                     {
                        m_evidence=validated; m_evidence_map_digest=m_map_digest; m_next_clock=now_server+300; m_last_error="";
                     }
                     else { m_next_clock=now_server+60; m_last_error=clock_error.code; }
                     m_collecting=false; ArrayResize(m_samples,0); m_clock_resolved=true;
                  }
                  else m_collecting=true;
               }
            }
         }
         m_last_served="clock";
      }
      else if(action=="calendar")
      {
         AZError calendar_error;
         if(!ReloadClockMap(calendar_error))
         {
            m_next_calendar=now_server+60; m_last_error=calendar_error.code; m_calendar_resolved=true;
         }
         else
         {
            datetime utc_dt=0;
            if(!AZMapTime(now_server,m_map,utc_dt,calendar_error))
            {
               m_next_calendar=now_server+60; m_last_error=calendar_error.code; m_calendar_resolved=true;
            }
            else
            {
               uchar empty_body[]; AZHttpReply reply;
               if(!m_calendar_http.Request("GET",AZ03_CALENDAR_URL,empty_body,3000,reply,calendar_error))
               {
                  m_next_calendar=now_server+60; m_last_error=calendar_error.code; m_calendar_resolved=true;
               }
               else
               {
                  AZCalendar parsed;
                  if(AZParseCalendar(reply,(long)utc_dt,parsed,calendar_error))
                  {
                     m_calendar=parsed; m_calendar_verified_utc=(long)utc_dt; m_calendar_server_at_fetch=now_server;
                     m_next_calendar=now_server+3600; m_calendar_resolved=true; m_calendar_fetch_status="ok"; m_last_error="";
                  }
                  else
                  {
                     m_next_calendar=now_server+60; m_last_error=calendar_error.code; m_calendar_resolved=true;
                     m_calendar_fetch_status=(parsed.status=="empty" ? "empty" : "failed");
                  }
               }
            }
         }
         m_last_served="calendar";
      }
      else if(action=="delivery")
      {
         AZDelivery result; AZError delivery_attempt_error;
         if(!m_telegram.DeliverAt(delivery_event,(datetime)now_server,result,delivery_attempt_error)) m_last_error=delivery_attempt_error.code;
         else m_last_error="";
         m_outbox_status=m_outbox.StatusSummary();
         WriteStatus(now_server);
         m_last_served="delivery";
      }
      AZError publish_error;
      if(!PublishIfChanged(now_server,publish_error)) m_last_error=publish_error.code;
      snapshot=m_snapshot; return true;
   }
};
#endif

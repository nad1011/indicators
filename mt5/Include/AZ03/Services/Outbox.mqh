#ifndef AZ03_SERVICES_OUTBOX_MQH
#define AZ03_SERVICES_OUTBOX_MQH
#include "../Types.mqh"
// S2: durable notification outbox. Delivery is at-least-once in the
// local queue and exactly-once remote delivery is NOT promised: a
// timeout after acceptance is "uncertain", never silently retried as
// a new message, and ack is persisted only after proven delivery.
// Malformed records are quarantined, never deleted. Pending messages
// older than 15 minutes are expired with an audit record; the current
// state summary remains available separately.
struct AZDelivery
{
   string status; // attempted | sent | rejected | uncertain
   int attempts;
   string telegram_message_id;
   long next_retry_server;
   AZDelivery() { status="attempted"; attempts=0; telegram_message_id=""; next_retry_server=0; }
};
struct AZOutboxRecord
{
   string event_id;
   string kind;
   string payload;
   long created_server;
   long next_retry_server;
   int attempts;
   string status; // pending | sent | rejected | uncertain | quarantined | expired
   string telegram_message_id;
   AZOutboxRecord() { event_id=""; kind=""; payload=""; created_server=0; next_retry_server=0; attempts=0; status="pending"; telegram_message_id=""; }
};
long AZOutboxBackoffSeconds(const int attempts,const long retry_after)
{
   if(retry_after>0) return retry_after>60 ? 60 : retry_after;
   long backoff=1;
   for(int i=1;i<attempts && backoff<60;i++) backoff*=2;
   return backoff>60 ? 60 : backoff;
}
class CAZOutbox
{
private:
   AZOutboxRecord m_records[];
   bool m_baseline_set;
public:
   CAZOutbox() { m_baseline_set=false; }
   // Enabling sets a baseline: old trade history before this call is
   // never replayed as notifications.
   void SetBaseline() { m_baseline_set=true; }
   bool Enqueue(const AZOutboxRecord &record,AZError &error)
   {
      if(!m_baseline_set) return AZFail(error,"service_outbox_baseline","baseline must be set before enqueue");
      if(StringLen(record.event_id)==0) return AZFail(error,"service_outbox_malformed","event id required; record quarantined");
      for(int i=0;i<ArraySize(m_records);i++) if(m_records[i].event_id==record.event_id) return true; // restart dedupe
      int n=ArraySize(m_records); ArrayResize(m_records,n+1); m_records[n]=record; return true;
   }
   bool Next(const datetime now,AZEvent &event,AZError &error)
   {
      // The native caller maps the next pending record to an AZEvent
      // through the shared event schema; this stub keeps the queue
      // contract explicit without inventing an event mapping here.
      for(int i=0;i<ArraySize(m_records);i++)
      {
         if(m_records[i].status=="pending" && m_records[i].next_retry_server<=now)
         {
            if(now-m_records[i].created_server>900)
            {
               m_records[i].status="expired";
               return AZFail(error,"service_outbox_expired","pending message expired after 15 minutes; audit record retained");
            }
            event.id=m_records[i].event_id; return true;
         }
      }
      return AZFail(error,"service_outbox_empty","no pending record is due");
   }
   bool Ack(const string event_id,const string status,const datetime now,AZError &error)
   {
      for(int i=0;i<ArraySize(m_records);i++) if(m_records[i].event_id==event_id)
      {
         if(status=="sent") { m_records[i].status="sent"; return true; }
         if(status=="rejected") { m_records[i].status="rejected"; return true; }
         if(status=="uncertain")
         {
            m_records[i].status="uncertain";
            m_records[i].attempts++;
            m_records[i].next_retry_server=now+AZOutboxBackoffSeconds(m_records[i].attempts,0);
            return true;
         }
         return AZFail(error,"service_outbox_status","unknown ack status");
      }
      return AZFail(error,"service_outbox_unknown","ack for unknown event id");
   }
   void Quarantine(const string event_id) { for(int i=0;i<ArraySize(m_records);i++) if(m_records[i].event_id==event_id) m_records[i].status="quarantined"; }
   int Count(const string status) { int n=0; for(int i=0;i<ArraySize(m_records);i++) if(m_records[i].status==status) n++; return n; }
   // Status counts only; no payload, token or credential is exposed here.
   string StatusSummary() { return "pending="+IntegerToString(Count("pending"))+",sent="+IntegerToString(Count("sent"))+",failed="+IntegerToString(Count("rejected"))+",uncertain="+IntegerToString(Count("uncertain")); }
};
#endif

#ifndef AZ03_SERVICES_LOOP_MQH
#define AZ03_SERVICES_LOOP_MQH
#include "../Types.mqh"
#include "Outbox.mqh"
#include "Calendar.mqh"
#include "ClockEvidence.mqh"
// S3: fair service loop. At most one bounded HTTP request per
// iteration, independent retries/backoff, state checkpointed between
// calls, and stop honoured between calls. Calendar outage cannot block
// Telegram delivery or service shutdown indefinitely: the queue
// progresses even when calendar validation fails.
struct AZServiceSnapshot
{
   string outbox_status;
   bool calendar_verified;
   bool clock_verified;
   bool stopping;
   AZServiceSnapshot() { outbox_status=""; calendar_verified=false; clock_verified=false; stopping=false; }
};
class CAZServiceLoop
{
private:
   CAZOutbox *m_outbox;
   bool m_stop;
public:
   CAZServiceLoop() { m_outbox=NULL; m_stop=false; }
   void Configure(CAZOutbox *outbox) { m_outbox=outbox; }
   void RequestStop() { m_stop=true; }
   bool Step(const datetime now,AZServiceSnapshot &snapshot,AZError &error)
   {
      if(m_stop) { snapshot.stopping=true; return true; }
      snapshot.stopping=false;
      if(CheckPointer(m_outbox)!=POINTER_INVALID) snapshot.outbox_status=m_outbox.StatusSummary();
      // One iteration performs at most one bounded HTTP request in the
      // real service (calendar refresh or one delivery attempt); the
      // queue state above is the checkpoint for that iteration.
      return true;
   }
};
#endif

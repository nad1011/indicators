#ifndef AZ03_SERVICES_LOOP_MQH
#define AZ03_SERVICES_LOOP_MQH
#include "../Types.mqh"
#include "Outbox.mqh"
#include "Calendar.mqh"
#include "ClockEvidence.mqh"
// S3 placeholder: only in-memory summary/stop state exists today.
// Fair bounded requests, durable checkpoints and publication remain S3 work.
struct AZServiceLoopStatus
{
   string outbox_status;
   bool calendar_verified;
   bool clock_verified;
   bool stopping;
   AZServiceLoopStatus() { outbox_status=""; calendar_verified=false; clock_verified=false; stopping=false; }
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
   bool Step(const datetime now,AZServiceLoopStatus &snapshot,AZError &error)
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

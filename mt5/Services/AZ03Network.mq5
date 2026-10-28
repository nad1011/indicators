//+------------------------------------------------------------------+
//| AZ03Network.mq5 - native service program (no trading)            |
//| Runs the S3 fair service loop: calendar/clock evidence and        |
//| durable Telegram notifications. It contains no OrderSend, no      |
//| broker execution adapter, and no trading EA logic. Service        |
//| failure never blocks the trading EA, which reads only committed  |
//| service snapshots. A real Telegram test is optional and requires |
//| explicit user authorization; lack of that test is recorded.      |
//+------------------------------------------------------------------+
#property strict
#include "../Include/AZ03/Services/Loop.mqh"
#include "../Include/AZ03/Services/Outbox.mqh"
CAZOutbox g_outbox;
CAZServiceLoop g_loop;
int OnInit()
{
   g_outbox.SetBaseline();
   g_loop.Configure(GetPointer(g_outbox));
   EventSetTimer(5);
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason) { EventKillTimer(); }
void OnTimer()
{
   AZServiceSnapshot snapshot; AZError error;
   g_loop.Step(TimeCurrent(),snapshot,error);
}

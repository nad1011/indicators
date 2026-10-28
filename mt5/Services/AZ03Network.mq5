// AZ03 native network service scaffold, compiled by S1.
// S2 durable delivery primitives are available; S3 runtime scheduling/publication pending.
// No trading adapter or automatic activation. Production HTTP remains opt-in.
#property strict
#property service
#include "../Include/AZ03/Services/Loop.mqh"
#include "../Include/AZ03/Services/Credentials.mqh"
#include "../Include/AZ03/Services/Telegram.mqh"
CAZOutbox g_outbox;
CAZServiceLoop g_loop;
// S1 compile-only entrypoint. S3 must implement acquisition/publication before use.
void OnStart()
{
   Print("AZ03 network service inactive: S3 runtime integration pending");
}

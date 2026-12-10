// AZ03 native network service (S3 runtime).
// Publishes verified calendar/clock service inputs and delivers durable
// outbox notifications. This service never trades: it holds no execution
// adapter, places no orders and amends no protection. It only reads the
// bound outbox, performs bounded HTTP fetches through per-host transports
// (Telegram, Cloudflare trace, Google generate_204, ForexFactory calendar),
// and publishes service.bin + service-status.json in the bound Common
// Files namespace. HTTP work runs here, never in the trading EA.
// Binding is supplied as service inputs and must match the locally
// provisioned credentials, service config and clock map in the bound home.
// If any bound component fails to configure, the service prints the
// failure code (never a secret) and stops without publishing anything.
// Real Telegram delivery requires explicit local provisioning; the test
// harness never enables the production transports.
// Delivery is disabled by default. Clock/calendar do not read Telegram
// credentials or claim outbox records until the operator chooses Telegram.
#property strict
#property service
#property version "1.00"
#include "../Include/AZ03/Services/Loop.mqh"
#include "../Include/AZ03/Services/Credentials.mqh"
#include "../Include/AZ03/Services/Telegram.mqh"
input string InpServer = "";
input string InpLogin = "";
input string InpSymbol = "NAS100";
input string InpMagic = "";
input AZDeliveryMode InpDeliveryMode = AZ_DELIVERY_DISABLED;
CAZWebRequest g_telegram_http;
CAZWebRequest g_cloudflare_http;
CAZWebRequest g_google_http;
CAZWebRequest g_calendar_http;
CAZCredentials g_credentials;
CAZOutbox g_outbox;
CAZTelegram g_telegram;
CAZServiceLoop g_loop;
void OnStart()
{
   AZBinding binding; binding.server=InpServer; binding.login=InpLogin; binding.symbol=InpSymbol; binding.magic=InpMagic;
   AZError error;
   if(!AZBindingValid(binding)) { Print("AZ03 network service refused: valid binding inputs required"); return; }
   string home;
   if(!AZStorageDirectory("AZ03-Native/",binding,home,error)) { Print("AZ03 network service refused: ",error.code); return; }
   if(!g_cloudflare_http.Configure(true,"www.cloudflare.com",error) ||
      !g_google_http.Configure(true,"www.google.com",error) ||
      !g_calendar_http.Configure(true,"nfs.faireconomy.media",error))
   { Print("AZ03 network service refused: ",error.code); return; }
   datetime now=TimeCurrent();
   if(now<=0) { Print("AZ03 network service refused: broker server time unavailable"); return; }
   if(!AZConfigureServiceDelivery(InpDeliveryMode,GetPointer(g_telegram_http),GetPointer(g_credentials),GetPointer(g_outbox),GetPointer(g_telegram),
                                  "AZ03-Native/",home,binding,now,error))
   { Print("AZ03 network service refused: ",error.code); return; }
   // ROUND14 Task 2: production observation via the native
   // SymbolInfoTick provider. This is the code-level answer to the
   // ROUND13 residual (this service never called SetBoundQuote):
   // production proof comes from the per-request provider bound here
   // (NULL selects the native provider inside the Configure overload),
   // and SetBoundQuote is never called for production proof — it
   // remains harness-compatibility only.
   if(!g_loop.Configure(InpDeliveryMode,GetPointer(g_cloudflare_http),GetPointer(g_google_http),GetPointer(g_calendar_http),
                        GetPointer(g_credentials),GetPointer(g_outbox),GetPointer(g_telegram),home,binding,NULL,error))
   { Print("AZ03 network service refused: ",error.code); return; }
   Print("AZ03 network service started for bound home; one bounded request per iteration");
   while(!IsStopped())
   {
      AZServiceSnapshot snapshot; AZError step_error;
      datetime current=TimeCurrent();
      if(current>0) g_loop.Step(current,snapshot,step_error);
      if(step_error.code!="") Print("AZ03 network service step: ",step_error.code);
      Sleep(1000);
   }
   g_loop.RequestStop();
   AZServiceSnapshot final_snapshot; AZError final_error;
   g_loop.Step(TimeCurrent(),final_snapshot,final_error);
   Print("AZ03 network service stopped; last sequence=",g_loop.Sequence());
}

#property strict
#property version "1.00"
#property description "AZ03 native Observe runtime. Production execution remains disarmed."
#include "AZ03Build.mqh"
#include <AZ03/Controller.mqh>
input string BoundServer="";
input string BoundLogin="";
input string AZ03Magic="260324";
CAZController az03;
int OnInit()
{
   // Explicit account binding is configuration, never account-order permission.
   AZBinding binding; binding.server=BoundServer; binding.login=BoundLogin; binding.symbol="NAS100"; binding.magic=AZ03Magic;
   string known_server=AccountInfoString(ACCOUNT_SERVER); long known_login=AccountInfoInteger(ACCOUNT_LOGIN);
   if(_Symbol!="NAS100" || StringLen(BoundServer)==0 || !AZDecimalID(BoundLogin) ||
      (StringLen(known_server)>0 && BoundServer!=known_server) || (known_login>0 && BoundLogin!=(string)known_login))
   { Print("AZ03 Observe requires explicit matching USD hedge account/server and NAS100 chart binding"); return INIT_FAILED; }
   AZError error;
   if(!az03.Init("AZ03-Native/",binding,AZ03_BUILD_HASH,AZ03_REFERENCE_HASH,error)) { Print("AZ03 startup: ",error.code," ",error.message); return INIT_FAILED; }
   if(!EventSetMillisecondTimer(100)) { az03.Shutdown(); return INIT_FAILED; }
   return INIT_SUCCEEDED;
}
void OnTick() { AZError error; az03.Tick(error); }
void OnTimer() { AZError error; az03.Timer(error); }
void OnTradeTransaction(const MqlTradeTransaction &transaction,const MqlTradeRequest &request,const MqlTradeResult &result) { az03.TradeChanged(); }
void OnChartEvent(const int id,const long &lparam,const double &dparam,const string &sparam) { AZError error; if(!az03.ChartEvent(id,sparam,error)) Print("AZ03 local control: ",error.code," ",error.message); }
void OnDeinit(const int reason) { EventKillTimer(); az03.Shutdown(); }

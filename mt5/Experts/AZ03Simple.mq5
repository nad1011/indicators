#property strict
#property version "1.00"
#property description "AZ03 Simple: M5/H1 cố định, một nút bật mở lệnh mới, khởi động luôn tắt."
#include <AZ03/Simple/Controller.mqh>
#include <AZ03/Simple/Panel.mqh>
input string AZ03Symbol="NAS100";
input string AZ03Magic="260324";
input string AZ03Profile="profile.bin";
CAZSimpleController az03_simple;
CAZSimplePanel az03_simple_panel;
void AZ03SimpleRender() { AZSimpleStatus status; az03_simple.Status(status); az03_simple_panel.Render(status); }
int OnInit()
{
   AZError error;
   bool configured=az03_simple.Configure(AZ03Symbol,AZ03Magic,error);
   if(configured) az03_simple.Init(AZ03Profile,error); else az03_simple.Unavailable(error.code);
   // Missing/corrupt input keeps its reason visible and cannot enable entries.
   // Returning INIT_FAILED here would remove that useful status panel.
   if(!EventSetTimer(1)) az03_simple.Unavailable("simple_timer_unavailable");
   AZ03SimpleRender(); return INIT_SUCCEEDED;
}
void OnTick() { az03_simple.Tick(); }
void OnTimer() { az03_simple.Timer(); AZ03SimpleRender(); }
void OnTradeTransaction(const MqlTradeTransaction &transaction,const MqlTradeRequest &request,const MqlTradeResult &result)
{ az03_simple.TradeTransaction(); AZ03SimpleRender(); }
void OnChartEvent(const int id,const long &lparam,const double &dparam,const string &sparam)
{ if(az03_simple_panel.IsToggle(id,sparam)) { az03_simple.ToggleEntries(); AZ03SimpleRender(); } }
void OnDeinit(const int reason)
{ EventKillTimer(); az03_simple.Shutdown(); az03_simple_panel.Destroy(); }

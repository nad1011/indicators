#property strict
#property version "1.00"
// Ordinary fixture lanes stay disarmed. The separately guarded execution_tester
// uses only its nonce custom symbol inside MQL_TESTER simulation. No account orders.
#define AZ03_HARNESS
#include "RunBinding.mqh"
#include "Assert.mqh"

#ifdef AZ03_BOOTSTRAP
void OnStart()
{
   const string binding = "AZ03-Test/" + AZ03_RUN_NONCE + "/";
   // Identity reads precede all fixture writes; no account transactions are supported.
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO ||
      IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) != AZ03_DEMO_LOGIN ||
      AccountInfoString(ACCOUNT_SERVER) != AZ03_DEMO_SERVER ||
      AccountInfoString(ACCOUNT_CURRENCY) != "USD" ||
      IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) == AZ03_FORBIDDEN_LOGIN ||
      AccountInfoString(ACCOUNT_SERVER) == AZ03_FORBIDDEN_SERVER ||
      TerminalInfoString(TERMINAL_DATA_PATH) != AZ03_DEMO_ROOT)
   {
      Print("AZ03 fixture provisioning rejected account/root binding");
      return;
   }
#ifdef AZ03_EXECUTION_TESTER
   const string symbol=AZ03_TEST_SYMBOL;
#else
   const string symbol = "AZ03-FIXTURE";
#endif
   if(!SymbolInfoInteger(symbol, SYMBOL_EXIST) && !CustomSymbolCreate(symbol,"AZ03-Test"))
      return;
   if(!SymbolInfoInteger(symbol,SYMBOL_CUSTOM)) return;
   CustomSymbolSetInteger(symbol,SYMBOL_DIGITS,2);
   CustomSymbolSetDouble(symbol,SYMBOL_POINT,0.01);
   CustomSymbolSetDouble(symbol,SYMBOL_TRADE_TICK_SIZE,0.01);
   CustomSymbolSetDouble(symbol,SYMBOL_TRADE_TICK_VALUE,1.0);
   CustomSymbolSetDouble(symbol,SYMBOL_TRADE_CONTRACT_SIZE,100.0);
   CustomSymbolSetInteger(symbol,SYMBOL_TRADE_CALC_MODE,SYMBOL_CALC_MODE_CFD);
#ifdef AZ03_EXECUTION_TESTER
   CustomSymbolSetInteger(symbol,SYMBOL_TRADE_MODE,SYMBOL_TRADE_MODE_FULL);
   CustomSymbolSetInteger(symbol,SYMBOL_FILLING_MODE,SYMBOL_FILLING_FOK);
   CustomSymbolSetInteger(symbol,SYMBOL_TRADE_EXEMODE,SYMBOL_TRADE_EXECUTION_MARKET);
   CustomSymbolSetInteger(symbol,SYMBOL_ORDER_MODE,SYMBOL_ORDER_MARKET|SYMBOL_ORDER_SL|SYMBOL_ORDER_TP);
   CustomSymbolSetInteger(symbol,SYMBOL_TRADE_STOPS_LEVEL,0); CustomSymbolSetInteger(symbol,SYMBOL_TRADE_FREEZE_LEVEL,0);
   // The new custom symbol starts with max=1e-8; raise it before setting min=.01.
   ResetLastError(); bool max_set=CustomSymbolSetDouble(symbol,SYMBOL_VOLUME_MAX,100); int max_error=GetLastError();
   ResetLastError(); bool min_set=CustomSymbolSetDouble(symbol,SYMBOL_VOLUME_MIN,0.01); int min_error=GetLastError();
   ResetLastError(); bool step_set=CustomSymbolSetDouble(symbol,SYMBOL_VOLUME_STEP,0.01); int step_error=GetLastError();
   Print("AZ03 bootstrap volume setters min=",min_set,"/",min_error," max=",max_set,"/",max_error," step=",step_set,"/",step_error," actual=",DoubleToString(SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN),8),"/",DoubleToString(SymbolInfoDouble(symbol,SYMBOL_VOLUME_MAX),8),"/",DoubleToString(SymbolInfoDouble(symbol,SYMBOL_VOLUME_STEP),8));
   if(!min_set || !max_set || !step_set || SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN)!=0.01 ||
      SymbolInfoDouble(symbol,SYMBOL_VOLUME_MAX)!=100 || SymbolInfoDouble(symbol,SYMBOL_VOLUME_STEP)!=0.01) return;
   for(int day=0;day<7;day++) CustomSymbolSetSessionTrade(symbol,(ENUM_DAY_OF_WEEK)day,0,0,86399);
#else
   CustomSymbolSetInteger(symbol,SYMBOL_TRADE_MODE,SYMBOL_TRADE_MODE_DISABLED);
#endif
#ifdef AZ03_BROKER_SESSIONS_SUITE
   CustomSymbolSetSessionTrade(symbol,MONDAY,0,0,86400);
   CustomSymbolSetSessionQuote(symbol,MONDAY,0,0,86400);
   for(uint i=0;i<9;i++) {
      CustomSymbolSetSessionTrade(symbol,WEDNESDAY,i,(datetime)(i*7200),(datetime)(i*7200+3600));
      CustomSymbolSetSessionQuote(symbol,WEDNESDAY,i,(datetime)(i*7200),(datetime)(i*7200+3600));
   }
#endif
   CustomSymbolSetString(symbol,SYMBOL_CURRENCY_BASE,"USD");
   CustomSymbolSetString(symbol,SYMBOL_CURRENCY_PROFIT,"USD");
   CustomSymbolSetString(symbol,SYMBOL_CURRENCY_MARGIN,"USD");
   MqlRates rates[];
   MqlTick ticks[];
   ArrayResize(rates,4320);
   ArrayResize(ticks,17280);
#ifdef AZ03_EXECUTION_TESTER
   const datetime first=D'2025.12.30 00:00:00';
#else
   const datetime first = D'2025.12.31 00:00:00';
#endif
   for(int i=0;i<4320;i++)
   {
      rates[i].time=first+i*60;
      rates[i].open=100.0+(i%10)*0.01;
      rates[i].high=rates[i].open+0.03;
      rates[i].low=rates[i].open-0.03;
      rates[i].close=rates[i].open+0.01;
      rates[i].tick_volume=4;
      rates[i].spread=2;
      rates[i].real_volume=4;
      for(int j=0;j<4;j++)
      {
         const int k=i*4+j;
         ticks[k].time=rates[i].time+j*15;
         ticks[k].time_msc=(long)ticks[k].time*1000;
         ticks[k].bid=(j==0 ? rates[i].open : (j==1 ? rates[i].high :
                      (j==2 ? rates[i].low : rates[i].close)));
         ticks[k].ask=ticks[k].bid+0.02;
         ticks[k].last=ticks[k].bid;
         ticks[k].volume=1;
         ticks[k].volume_real=1.0;
         ticks[k].flags=TICK_FLAG_BID|TICK_FLAG_ASK|TICK_FLAG_LAST|TICK_FLAG_VOLUME;
      }
   }
#ifdef AZ03_EXECUTION_TESTER
   int tickfile=FileOpen(binding+"execution-ticks.bin",FILE_WRITE|FILE_BIN|FILE_COMMON);
   if(tickfile==INVALID_HANDLE) return;
   for(int i=0;i<ArraySize(ticks);i++)
   { FileWriteLong(tickfile,(long)ticks[i].time); FileWriteLong(tickfile,ticks[i].time_msc); FileWriteDouble(tickfile,ticks[i].bid); FileWriteDouble(tickfile,ticks[i].ask); FileWriteDouble(tickfile,ticks[i].last); }
   FileFlush(tickfile); FileClose(tickfile);
#endif
   int count=CustomRatesReplace(symbol,first,first+4320*60-1,rates);
   int tick_count=CustomTicksReplace(symbol,(long)first*1000,
                                   (long)(first+4320*60)*1000-1,ticks);
   if(count!=4320 || tick_count!=17280 || !SymbolSelect(symbol,true))
   {
      Print("AZ03 fixture provisioning failed rates=",count," ticks=",tick_count,
            " error=",GetLastError());
      return;
   }
   int handle=FileOpen(binding+"bootstrap.json",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON,
                       0,CP_UTF8);
   if(handle==INVALID_HANDLE) return;
   string extra_spec="";
#ifdef AZ03_EXECUTION_TESTER
   extra_spec=StringFormat(",\"execution_spec\":{\"volume_min\":%.8f,\"volume_max\":%.8f,\"volume_step\":%.8f,\"contract_size\":%.8f,\"tick_size\":%.8f,\"calc_mode\":%d,\"volume_setters_verified\":true}",
      SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN),SymbolInfoDouble(symbol,SYMBOL_VOLUME_MAX),SymbolInfoDouble(symbol,SYMBOL_VOLUME_STEP),
      SymbolInfoDouble(symbol,SYMBOL_TRADE_CONTRACT_SIZE),SymbolInfoDouble(symbol,SYMBOL_TRADE_TICK_SIZE),(int)SymbolInfoInteger(symbol,SYMBOL_TRADE_CALC_MODE));
#endif
   FileWriteString(handle,StringFormat(
      "{\"nonce\":\"%s\",\"failed\":0,\"symbol\":\"%s\",\"rates\":%d,"
      "\"ticks\":%d,\"trade_mode\":%d,\"login\":\"%s\",\"server\":\"%s\"%s}",
      AZ03_RUN_NONCE,symbol,count,tick_count,(int)AccountInfoInteger(ACCOUNT_TRADE_MODE),
      AZ03_DEMO_LOGIN,AZ03_DEMO_SERVER,extra_spec));
   FileClose(handle);
   Print("AZ03 FIXTURE READY nonce=",AZ03_RUN_NONCE);
}
#else
#include "ContractCases.mqh"
#include "FeedCases.mqh"
#include "H1Cases.mqh"
#include "IfvgCases.mqh"
#include "OrderBlockCases.mqh"
#include "StrategyCases.mqh"
#include "ReplayCases.mqh"
#include "StateCases.mqh"
#include "RiskCases.mqh"
#include "ExecutionCases.mqh"
#include "ManagementCases.mqh"
#include "ControllerCases.mqh"
#include "ServiceCases.mqh"
#include "MigrationCases.mqh"
#include "ObserveCases.mqh"
#include "BrokerSessionsCases.mqh"
#include "BrokerSessionsDriverCases.mqh"
#include "ClockProvisioningCases.mqh"
#include "ClockProducerCases.mqh"
#include "ClockIntegrationCases.mqh"
#include "SimpleCases.mqh"
int OnInit()
{
   const string binding = "AZ03-Test/" + AZ03_RUN_NONCE + "/";
#ifdef AZ03_EXECUTION_TESTER
   const string fixture_symbol=AZ03_TEST_SYMBOL;
#else
   const string fixture_symbol = "AZ03-FIXTURE";
#endif
   if(StringLen(AZ03_RUN_NONCE) != 32 || StringFind(binding,"AZ03-Native") >= 0)
      return INIT_FAILED;
   if(!MQLInfoInteger(MQL_TESTER) || _Symbol != fixture_symbol)
   {
      Print("AZ03 fixture harness requires isolated Tester and custom fixture symbol");
      return INIT_FAILED;
   }
   const long actual_native_version = TerminalInfoInteger(TERMINAL_BUILD);
   // smoke-red deliberately falsifies the assertion; it still records observed build.
   AZAssert(actual_native_version > 0 && !AZ03_DELIBERATE_FAILURE,
            "actual_native_version");
   string extra_cases="";
#ifdef AZ03_SERVICES_SUITE
   extra_cases=","+AZServiceCases();
#endif
#ifdef AZ03_CONTRACT_SUITE
   extra_cases=","+AZContractCases();
#endif
#ifdef AZ03_FEED_SUITE
   extra_cases=","+AZFeedCases();
#endif
#ifdef AZ03_H1_SUITE
   extra_cases=","+AZH1Cases();
#endif
#ifdef AZ03_IFVG_SUITE
   extra_cases=","+AZIfvgCases();
#endif
#ifdef AZ03_ORDER_BLOCK_SUITE
   extra_cases=","+AZOrderBlockCases();
#endif
#ifdef AZ03_STRATEGY_SUITE
   extra_cases=","+AZStrategyCases();
#endif
#ifdef AZ03_REPLAY_SUITE
   extra_cases=","+AZReplayCases();
#endif
#ifdef AZ03_STATE_SUITE
   extra_cases=","+AZStateCases();
#endif
#ifdef AZ03_RISK_SUITE
   extra_cases=","+AZRiskCases();
#endif
#ifdef AZ03_EXECUTION_SUITE
   extra_cases=","+AZExecutionCases();
#endif
#ifdef AZ03_MANAGEMENT_SUITE
   extra_cases=","+AZManagementCases();
#endif
#ifdef AZ03_CONTROLLER_SUITE
   extra_cases=","+AZControllerCases();
#endif
#ifdef AZ03_MIGRATION_SUITE
   extra_cases=","+AZMigrationCases();
#endif
#ifdef AZ03_BROKER_SESSIONS_SUITE
   extra_cases=","+AZBrokerSessionsCases()+","+AZBrokerSessionsDriverCases();
#endif
#ifdef AZ03_OBSERVE_SUITE
   extra_cases=","+AZObserveCases();
#endif
#ifdef AZ03_CLOCK_PROVISIONING_SUITE
   extra_cases=","+AZClockProvisioningCases();
#endif
#ifdef AZ03_CLOCK_PRODUCER_SUITE
   extra_cases=","+AZClockProducerCases();
#endif
#ifdef AZ03_CLOCK_INTEGRATION_SUITE
   extra_cases=","+AZClockIntegrationCases();
#endif
#ifdef AZ03_SIMPLE_SUITE
   extra_cases=","+AZSimpleCases();
#endif
#ifdef AZ03_EXECUTION_TESTER
   if(AZExecutionTesterInit()) return INIT_SUCCEEDED;
#endif
   const string filename = binding + "native_summary.json";
   int handle = FileOpen(filename, FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON, 0, CP_UTF8);
   if(handle == INVALID_HANDLE)
   {
      Print("AZ03 summary write failed: ", GetLastError());
      return INIT_FAILED;
   }
   FileWriteString(handle, StringFormat(
      "{\"nonce\":\"%s\",\"binding\":\"%s\",\"failed\":%d,\"case_count\":%d,"
      "\"execution_context\":\"tester\",\"cases\":{\"actual_native_version\":%d%s}}",
      AZ03_RUN_NONCE, binding, az_failures, az_assertions, actual_native_version,extra_cases));
   FileFlush(handle);
   FileClose(handle);
   Print("AZ03 NATIVE COMPLETE nonce=", AZ03_RUN_NONCE, " failed=", az_failures);
   return INIT_SUCCEEDED;
}
void OnTick()
{
#ifdef AZ03_EXECUTION_TESTER
   AZExecutionTesterTick();
#else
   TesterStop();
#endif
}
#endif

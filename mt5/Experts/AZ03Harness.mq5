#property strict
#property version "1.00"
// Fixture execution only: the production broker cannot configure in Tester.
// No network, DLL imports or account transactions are performed by this harness.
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
   const string symbol = "AZ03-FIXTURE";
   if(!SymbolInfoInteger(symbol, SYMBOL_EXIST) && !CustomSymbolCreate(symbol,"AZ03-Test"))
      return;
   if(!SymbolInfoInteger(symbol,SYMBOL_CUSTOM)) return;
   CustomSymbolSetInteger(symbol,SYMBOL_DIGITS,2);
   CustomSymbolSetDouble(symbol,SYMBOL_POINT,0.01);
   CustomSymbolSetDouble(symbol,SYMBOL_TRADE_TICK_SIZE,0.01);
   CustomSymbolSetDouble(symbol,SYMBOL_TRADE_TICK_VALUE,1.0);
   CustomSymbolSetDouble(symbol,SYMBOL_TRADE_CONTRACT_SIZE,100.0);
   CustomSymbolSetInteger(symbol,SYMBOL_TRADE_CALC_MODE,SYMBOL_CALC_MODE_CFD);
   CustomSymbolSetInteger(symbol,SYMBOL_TRADE_MODE,SYMBOL_TRADE_MODE_DISABLED);
   CustomSymbolSetString(symbol,SYMBOL_CURRENCY_BASE,"USD");
   CustomSymbolSetString(symbol,SYMBOL_CURRENCY_PROFIT,"USD");
   CustomSymbolSetString(symbol,SYMBOL_CURRENCY_MARGIN,"USD");
   MqlRates rates[];
   MqlTick ticks[];
   ArrayResize(rates,4320);
   ArrayResize(ticks,17280);
   const datetime first = D'2025.12.31 00:00:00';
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
   FileWriteString(handle,StringFormat(
      "{\"nonce\":\"%s\",\"failed\":0,\"symbol\":\"%s\",\"rates\":%d,"
      "\"ticks\":%d,\"trade_mode\":%d,\"login\":\"%s\",\"server\":\"%s\"}",
      AZ03_RUN_NONCE,symbol,count,tick_count,(int)AccountInfoInteger(ACCOUNT_TRADE_MODE),
      AZ03_DEMO_LOGIN,AZ03_DEMO_SERVER));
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
int OnInit()
{
   const string binding = "AZ03-Test/" + AZ03_RUN_NONCE + "/";
   const string fixture_symbol = "AZ03-FIXTURE";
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
void OnTick() { TesterStop(); }
#endif

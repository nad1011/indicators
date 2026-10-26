#ifndef AZ03_FAKE_BROKER_MQH
#define AZ03_FAKE_BROKER_MQH
#include "Broker.mqh"
// Only fixtures implement conversion deterministically; no account/order API here.
class CAZFakeBroker : public IAZBroker
{
public:
   AZAccountSnapshot account; AZBrokerHistory history;
   bool fail_snapshot,fail_quote,fail_profit,fail_margin,wrong_sign;
   int last_profit_type,last_margin_type; double dollars_per_point,margin_per_lot;
   CAZFakeBroker() { fail_snapshot=false; fail_quote=false; fail_profit=false; fail_margin=false;
      wrong_sign=false; last_profit_type=-1; last_margin_type=-1; dollars_per_point=1; margin_per_lot=100; }
   virtual bool Snapshot(AZAccountSnapshot &value,AZError &error)
   { if(fail_snapshot) return AZFail(error,"fake_snapshot","injected native read failure"); value=account; return true; }
   virtual bool Quote(string symbol,AZQuote &value,AZError &error)
   { if(fail_quote || symbol!=account.quote.envelope.binding.symbol) return AZFail(error,"fake_quote","quote unavailable"); value=account.quote; return true; }
   virtual bool CalcProfit(int type,string symbol,double lots,double entry,double stop,double &profit,AZError &error)
   {
      last_profit_type=type;
      if(fail_profit || (type!=ORDER_TYPE_BUY && type!=ORDER_TYPE_SELL) || StringLen(symbol)==0)
         return AZFail(error,"fake_profit","native conversion rejected");
      profit=(stop-entry)*lots*dollars_per_point*(type==ORDER_TYPE_BUY ? 1 : -1);
      if(wrong_sign) profit=-profit; return true;
   }
   virtual bool CalcMargin(int type,string symbol,double lots,double price,double &margin,AZError &error)
   {
      last_margin_type=type;
      if(fail_margin || (type!=ORDER_TYPE_BUY && type!=ORDER_TYPE_SELL)) return AZFail(error,"fake_margin","native margin rejected");
      margin=lots*margin_per_lot; return true;
   }
   virtual bool Check(const MqlTradeRequest &request,MqlTradeCheckResult &result,AZError &error)
   { return AZFail(error,"fixture_no_execution","fixture has no execution adapter"); }
   virtual bool Send(const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)
   { return AZFail(error,"fixture_no_execution","fixture has no execution adapter"); }
   virtual bool History(datetime from,datetime until,AZBrokerHistory &value,AZError &error)
   { value=history; return true; }
};
#endif

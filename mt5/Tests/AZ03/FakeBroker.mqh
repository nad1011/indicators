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
// Read-only fixture seam into the SAME capture pair used by native Snapshot.
// Private native configuration/execution flags remain inaccessible and false.
class CAZProducerReads : public CAZNativeBroker
{
public:
   AZAccountSnapshot raw;
   bool margin_failure,digits_failure,foreign_quote_failure,quote_failure,inventory_failure,tick_value_failure;
   CAZProducerReads() { margin_failure=false; digits_failure=false; foreign_quote_failure=false;
      quote_failure=false; inventory_failure=false; tick_value_failure=false; }
   bool Produce(AZAccountSnapshot &snapshot,AZError &error)
   { return SnapshotFromReads(raw.envelope.binding,raw.economics,snapshot,error); }
   virtual bool CalcProfit(int type,string symbol,double lots,double entry,double stop,double &profit,AZError &error)
   { profit=(stop-entry)*lots*(type==ORDER_TYPE_BUY ? 1 : -1); return true; }
   virtual bool CalcMargin(int type,string symbol,double lots,double price,double &margin,AZError &error)
   { if(margin_failure) return AZFail(error,"broker_margin","injected native margin failure: 4756"); margin=lots*100; return true; }
protected:
   virtual bool Account(AZAccountSnapshot &a,AZError &error) { a=raw; return true; }
   virtual bool ServerObservation(long &epoch,long &observed,AZError &error)
   { epoch=raw.server_epoch; observed=raw.observed_msc; return true; }
   virtual bool ReadQuote(const string symbol,AZQuote &quote,AZError &error)
   {
      if(quote_failure || (foreign_quote_failure && symbol!="NAS100")) return AZFail(error,"broker_quote","injected native quote failure: 4302");
      quote=raw.quote; quote.envelope.binding.symbol=symbol; quote.id="producer-"+symbol; return true;
   }
   virtual bool Number(const string symbol,const ENUM_SYMBOL_INFO_DOUBLE key,double &value,AZError &error)
   {
      AZSymbolSpec s=raw.economics[0].spec;
      if(tick_value_failure && key==SYMBOL_TRADE_TICK_VALUE) return AZFail(error,"broker_symbol","injected native tick value failure: 4303");
      if(key==SYMBOL_TRADE_TICK_SIZE) value=s.tick_size;
      else if(key==SYMBOL_TRADE_TICK_VALUE) value=s.tick_value;
      else if(key==SYMBOL_POINT) value=s.point;
      else if(key==SYMBOL_TRADE_CONTRACT_SIZE) value=s.contract_size;
      else if(key==SYMBOL_VOLUME_MIN) value=s.volume_min;
      else if(key==SYMBOL_VOLUME_MAX) value=s.volume_max;
      else if(key==SYMBOL_VOLUME_STEP) value=s.volume_step;
      else if(key==SYMBOL_VOLUME_LIMIT) value=raw.economics[0].volume_limit;
      else return AZFail(error,"fixture_property","unexpected producer property");
      return true;
   }
   virtual bool IntegerRead(const string symbol,const ENUM_SYMBOL_INFO_INTEGER key,long &value,int &native_code)
   { native_code=digits_failure ? 4802 : 0; if(digits_failure) return false; value=raw.economics[0].spec.digits; return true; }
   virtual bool ReadPositions(AZBrokerPosition &positions[],AZError &error)
   {
      if(inventory_failure) return AZFail(error,"broker_positions","injected native inventory failure: 4701");
      ArrayResize(positions,ArraySize(raw.positions)); for(int i=0;i<ArraySize(raw.positions);i++) positions[i]=raw.positions[i]; return true;
   }
   virtual bool ReadOrders(AZBrokerOrder &orders[],AZError &error)
   { ArrayResize(orders,ArraySize(raw.orders)); for(int i=0;i<ArraySize(raw.orders);i++) orders[i]=raw.orders[i]; return true; }
};
#endif

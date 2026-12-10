#ifndef AZ03_SIMPLE_BROKER_MQH
#define AZ03_SIMPLE_BROKER_MQH
#include "Model.mqh"
#include "../Broker.mqh"
// Reserved Send outcome contract: this exact code is emitted ONLY when the
// adapter knows OrderSend was never called. Generic false/zero-result replies
// have no such meaning and always retain unknown execution.
const string AZ_SIMPLE_NATIVE_NO_ORDER_SEND="simple_native_no_order_send";
// Native facts captured immediately before Check/Send. No execution token or
// tester arming path exists; the old adapter is composed for reads only.
struct AZSimpleNativeRules
{
   bool permissions,session_open; long filling,trade_mode,order_mode;
   double point,tick,stop_points,freeze_points,volume_min,volume_max,volume_step;
   AZSimpleNativeRules() { permissions=false; session_open=false; filling=0; trade_mode=0; order_mode=0;
      point=0; tick=0; stop_points=0; freeze_points=0; volume_min=0; volume_max=0; volume_step=0; }
};
double AZSimpleTarget(const string direction,const double entry,const double initial_stop,const AZSymbolSpec &spec)
{
   bool buy=direction=="long"; double target=entry+(buy ? 1 : -1)*2.25*MathAbs(entry-initial_stop);
   return NormalizeDouble((buy ? MathCeil(target/spec.tick_size-1e-9) : MathFloor(target/spec.tick_size+1e-9))*spec.tick_size,spec.digits);
}
bool AZSimpleTickPrice(const double price,const double tick)
{ return AZPositive(price) && AZPositive(tick) && MathAbs(price/tick-MathRound(price/tick))<1e-6; }
bool AZSimpleRequestGuard(const MqlTradeRequest &r,const AZBinding &binding,const AZAccountSnapshot &a,const AZSimpleNativeRules &rules,AZError &e)
{
   if(!AZBindingSame(a.envelope.binding,binding) || a.login!=binding.login || a.currency!="USD" || !a.hedge ||
      !a.connected || !a.trade_allowed || !a.expert_allowed || !rules.permissions || !rules.session_open ||
      !AZQuoteValid(a.quote,binding.symbol,a.server_epoch) || !AZBindingSame(a.quote.envelope.binding,binding) ||
      r.symbol!=binding.symbol || r.magic!=(ulong)StringToInteger(binding.magic) || r.position_by!=0 || r.order!=0 ||
      r.stoplimit!=0 || r.expiration!=0 || r.type_time!=ORDER_TIME_GTC || StringLen(r.comment)<1 || StringLen(r.comment)>31 ||
      !AZPositive(rules.point) || !AZPositive(rules.tick) || !AZNonnegative(rules.stop_points) || !AZNonnegative(rules.freeze_points) ||
      !AZSimpleTickPrice(r.sl,rules.tick) || !AZSimpleTickPrice(r.tp,rules.tick))
      return AZFail(e,"simple_native_scope","bound USD hedge account, fresh quote, permissions, session and exact protected request required");
   double distance=MathMax(rules.tick,MathMax(rules.stop_points,rules.freeze_points)*rules.point);
   bool buy=false;
   if(r.action==TRADE_ACTION_DEAL)
   {
      buy=r.type==ORDER_TYPE_BUY;
      int economics=AZEconomicsIndex(a,binding.symbol);
      if(economics<0 || !AZEconomicsValid(a.economics[economics],a.server_epoch) ||
         (r.type!=ORDER_TYPE_BUY && r.type!=ORDER_TYPE_SELL) || r.position!=0 ||
         r.type_filling!=ORDER_FILLING_FOK || (rules.filling&SYMBOL_FILLING_FOK)==0 ||
         rules.trade_mode==SYMBOL_TRADE_MODE_DISABLED || rules.trade_mode==SYMBOL_TRADE_MODE_CLOSEONLY ||
         (buy && rules.trade_mode==SYMBOL_TRADE_MODE_SHORTONLY) || (!buy && rules.trade_mode==SYMBOL_TRADE_MODE_LONGONLY) ||
         !AZPositive(rules.volume_step) || r.volume<rules.volume_min-1e-9 || r.volume>rules.volume_max+1e-9 ||
         MathAbs(r.volume/rules.volume_step-MathRound(r.volume/rules.volume_step))>1e-6 ||
         r.price!=(buy ? a.quote.ask : a.quote.bid) || !AZSimpleTickPrice(r.price,rules.tick) ||
         r.tp!=AZSimpleTarget(buy ? "long" : "short",r.price,r.sl,a.economics[economics].spec) ||
         (buy ? r.sl>=r.price || r.tp<=r.price : r.sl<=r.price || r.tp>=r.price))
         return AZFail(e,"simple_native_entry","FOK, native volume/direction and unchanged executable protected prices required");
   }
   else if(r.action==TRADE_ACTION_SLTP)
   {
      int found=-1; for(int i=0;i<ArraySize(a.positions);i++) if(a.positions[i].ticket==(string)r.position) found=i;
      if(found<0 || r.position==0 || r.volume!=0 || r.price!=0)
         return AZFail(e,"simple_native_ticket","exact selected owned ticket required");
      AZBrokerPosition p=a.positions[found]; buy=p.direction=="long";
      if(p.symbol!=binding.symbol || p.magic!=binding.magic || !AZDecimalID(p.identifier) ||
         !AZQuoteValid(p.quote,p.symbol,a.server_epoch) || !AZBindingSame(p.quote.envelope.binding,binding))
         return AZFail(e,"simple_native_owner","selected position symbol/magic/identifier differs");
      bool correction=StringFind(r.comment,"T3")==0 && r.sl==p.stop && r.tp!=p.target && p.spec_ready &&
         (buy ? p.stop<p.entry : p.stop>p.entry) && r.tp==AZSimpleTarget(p.direction,p.entry,p.stop,p.spec);
      if(!correction && (r.tp!=p.target || (buy ? r.sl<=p.stop : r.sl>=p.stop)))
         return AZFail(e,"simple_native_protection","BE must improve SL and keep TP; fill correction must keep original SL");
   }
   else return AZFail(e,"simple_native_action","only protected entry and own SLTP supported");
   double liquidation=buy ? a.quote.bid : a.quote.ask;
   if((buy ? liquidation-r.sl : r.sl-liquidation)<distance-1e-8 ||
      (buy ? r.tp-liquidation : liquidation-r.tp)<distance-1e-8)
      return AZFail(e,"simple_native_distance","native tick/stops/freeze distance required");
   e.code=""; e.message=""; return true;
}
class CAZSimpleBroker : public IAZBroker
{
private:
   CAZNativeBroker m_reads; AZBinding m_binding; AZAccountSnapshot m_last; bool m_configured;
   bool Session(const long server)
   {
      // Today's and yesterday's overnight sessions; raw native times stay in
      // broker seconds. Absence is a closed session, never a weekday heuristic.
      for(int back=0;back<2;back++)
      {
         long day=AZServerMidnight(server)-back*86400; MqlDateTime t;
         if(!TimeToStruct((datetime)day,t)) return false;
         for(uint i=0;i<32;i++)
         {
            datetime from=0,until=0;
            if(!SymbolInfoSessionTrade(m_binding.symbol,(ENUM_DAY_OF_WEEK)t.day_of_week,i,from,until)) break;
            long start=day+(long)from%86400,end=day+(long)until%86400; if(end<=start) end+=86400;
            if(server>=start && server<end) return true;
         }
      }
      return false;
   }
   bool Guard(const MqlTradeRequest &r,AZError &e)
   {
#ifdef AZ03_HARNESS
      return AZFail(e,"simple_native_disarmed","HARNESS has no native execution");
#else
      if(MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_PROGRAM_TYPE)!=PROGRAM_EXPERT || !m_configured)
         return AZFail(e,"simple_native_disarmed","ordinary Tester and non-EA native execution forbidden");
      if(AccountInfoString(ACCOUNT_SERVER)!=m_binding.server || (string)AccountInfoInteger(ACCOUNT_LOGIN)!=m_binding.login ||
         AccountInfoString(ACCOUNT_CURRENCY)!="USD" || AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
         return AZFail(e,"simple_native_account","actual account changed");
      // Preserve prior selected stable identifier across the fresh native read.
      string identifier="";
      if(r.action==TRADE_ACTION_SLTP) for(int i=0;i<ArraySize(m_last.positions);i++)
         if(m_last.positions[i].ticket==(string)r.position) identifier=m_last.positions[i].identifier;
      AZAccountSnapshot a; if(!m_reads.Snapshot(a,e)) return false;
      if(r.action==TRADE_ACTION_DEAL)
      {
         // Trading has admitted the last full snapshot. A newer account,
         // quote, economics or source second requires a new admission, never
         // an adapter-side silent substitution after durable intent.
         AZAccountSnapshot comparison=a; comparison.observed_msc=m_last.observed_msc; string digest;
         if(!AZSnapshotDigest(comparison,digest) || digest!=m_last.content_digest)
            return AZFail(e,"simple_native_admission_changed","native admitted account/quote changed before irreversible send");
      }
      AZSimpleNativeRules rules;
      rules.permissions=TerminalInfoInteger(TERMINAL_CONNECTED) && TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) &&
         MQLInfoInteger(MQL_TRADE_ALLOWED) && AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) && AccountInfoInteger(ACCOUNT_TRADE_EXPERT);
      rules.session_open=Session(a.server_epoch);
      long stops=0,freeze=0;
      if(!SymbolInfoInteger(r.symbol,SYMBOL_FILLING_MODE,rules.filling) ||
         !SymbolInfoInteger(r.symbol,SYMBOL_TRADE_MODE,rules.trade_mode) ||
         !SymbolInfoInteger(r.symbol,SYMBOL_ORDER_MODE,rules.order_mode) ||
         !SymbolInfoInteger(r.symbol,SYMBOL_TRADE_STOPS_LEVEL,stops) || !SymbolInfoInteger(r.symbol,SYMBOL_TRADE_FREEZE_LEVEL,freeze) ||
         !SymbolInfoDouble(r.symbol,SYMBOL_POINT,rules.point) || !SymbolInfoDouble(r.symbol,SYMBOL_TRADE_TICK_SIZE,rules.tick) ||
         !SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN,rules.volume_min) || !SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MAX,rules.volume_max) ||
         !SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_STEP,rules.volume_step)) return AZFail(e,"simple_native_spec","native request properties unavailable");
      rules.stop_points=(double)stops; rules.freeze_points=(double)freeze;
      if((rules.order_mode&SYMBOL_ORDER_SL)==0 || (rules.order_mode&SYMBOL_ORDER_TP)==0 ||
         (r.action==TRADE_ACTION_DEAL && (rules.order_mode&SYMBOL_ORDER_MARKET)==0))
         return AZFail(e,"simple_native_order_mode","native protected market/SL/TP support required");
      if(!AZSimpleRequestGuard(r,m_binding,a,rules,e)) return false;
      if(r.action==TRADE_ACTION_DEAL)
      {
         double profit=0,margin=0;
         if(!m_reads.CalcProfit((int)r.type,r.symbol,r.volume,r.price,r.sl,profit,e) ||
            !m_reads.CalcMargin((int)r.type,r.symbol,r.volume,r.price,margin,e) ||
            !MathIsValidNumber(profit) || profit>=0 || -profit>1000+1e-8 || !AZNonnegative(margin))
            return AZFail(e,"simple_native_risk","native request exceeds original USD1000 price loss or conversion unavailable");
         AZAccountSnapshot final_sample; if(!m_reads.Snapshot(final_sample,e)) return false;
         final_sample.observed_msc=a.observed_msc; string final_digest;
         if(!AZSnapshotDigest(final_sample,final_digest) || final_digest!=a.content_digest)
            return AZFail(e,"simple_native_admission_changed","native inventory/quote changed during final conversion");
      }
      if(r.action==TRADE_ACTION_SLTP)
      {
         if(identifier=="" || !PositionSelectByTicket(r.position) ||
            (string)PositionGetInteger(POSITION_IDENTIFIER)!=identifier || PositionGetString(POSITION_SYMBOL)!=m_binding.symbol ||
            (string)PositionGetInteger(POSITION_MAGIC)!=m_binding.magic)
            return AZFail(e,"simple_native_selection_changed","actual selected ticket ownership/identifier changed");
         for(int i=0;i<ArraySize(a.positions);i++) if(a.positions[i].ticket==(string)r.position &&
            (a.positions[i].identifier!=identifier || PositionGetDouble(POSITION_SL)!=a.positions[i].stop ||
             PositionGetDouble(POSITION_TP)!=a.positions[i].target || PositionGetDouble(POSITION_VOLUME)!=a.positions[i].lots ||
             PositionGetDouble(POSITION_PRICE_OPEN)!=a.positions[i].entry))
            return AZFail(e,"simple_native_selection_changed","selected live protection changed");
      }
      m_last=a; return true;
#endif
   }
public:
   CAZSimpleBroker() { m_configured=false; }
   bool Configure(const AZSimpleProfile &p,AZError &e)
   { m_configured=false; m_binding=p.binding; if(!m_reads.Configure(p.binding,p.economics,p.anchor,e)) return false; m_configured=true; return true; }
   virtual bool Snapshot(AZAccountSnapshot &a,AZError &e)
   { if(!m_reads.Snapshot(a,e)) return false; m_last=a; return true; }
   virtual bool Quote(string symbol,AZQuote &q,AZError &e) { return m_reads.Quote(symbol,q,e); }
   virtual bool CalcProfit(int type,string symbol,double lots,double entry,double stop,double &value,AZError &e)
   { return m_reads.CalcProfit(type,symbol,lots,entry,stop,value,e); }
   virtual bool CalcMargin(int type,string symbol,double lots,double price,double &value,AZError &e)
   { return m_reads.CalcMargin(type,symbol,lots,price,value,e); }
   virtual bool History(datetime from,datetime until,AZBrokerHistory &h,AZError &e) { return m_reads.History(from,until,h,e); }
   virtual bool Check(const MqlTradeRequest &r,MqlTradeCheckResult &v,AZError &e)
   {
      ZeroMemory(v); if(!Guard(r,e)) return false;
      if(!OrderCheck(r,v) || (v.retcode!=0 && v.retcode!=TRADE_RETCODE_DONE))
         return AZFail(e,"simple_native_check","native OrderCheck failed: "+IntegerToString(v.retcode));
      return true;
   }
   virtual bool Send(const MqlTradeRequest &r,MqlTradeResult &v,AZError &e)
   {
      ZeroMemory(v); MqlTradeCheckResult check;
      if(!Check(r,check,e) || !Guard(r,e))
      { string detail=e.code+": "+e.message; return AZFail(e,AZ_SIMPLE_NATIVE_NO_ORDER_SEND,detail); }
      bool returned=OrderSend(r,v);
      if(!returned || (v.retcode!=TRADE_RETCODE_DONE && v.retcode!=TRADE_RETCODE_DONE_PARTIAL && v.retcode!=TRADE_RETCODE_PLACED))
         return AZFail(e,"simple_native_send_unknown","native outcome requires history reconciliation: "+IntegerToString(v.retcode));
      return true;
   }
};
#endif

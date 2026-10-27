#ifndef AZ03_BROKER_MQH
#define AZ03_BROKER_MQH
#include "Types.mqh"
#include "Ownership.mqh"
#include "Clock.mqh"
#include "Numeric.mqh"
class IAZBroker
{
public:
   virtual bool Snapshot(AZAccountSnapshot &snapshot,AZError &error)=0;
   virtual bool Quote(string symbol,AZQuote &quote,AZError &error)=0;
   virtual bool CalcProfit(int type,string symbol,double lots,double entry,double stop,double &profit,AZError &error)=0;
   virtual bool CalcMargin(int type,string symbol,double lots,double price,double &margin,AZError &error)=0;
   virtual bool Check(const MqlTradeRequest &request,MqlTradeCheckResult &result,AZError &error)=0;
   virtual bool Send(const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)=0;
   virtual bool History(datetime from,datetime until,AZBrokerHistory &history,AZError &error)=0;
   virtual bool CheckManual(const AZManualRecord &record,const MqlTradeRequest &request,MqlTradeCheckResult &result,AZError &error)
   { return AZFail(error,"manual_adapter_disabled","explicit consent-backed SLTP adapter required"); }
   virtual bool SendManual(const AZManualRecord &record,const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)
   { return AZFail(error,"manual_adapter_disabled","explicit consent-backed SLTP adapter required"); }
};
bool AZPositive(const double value) { return MathIsValidNumber(value) && value>0; }
bool AZNonnegative(const double value) { return MathIsValidNumber(value) && value>=0; }
int AZOrderType(const string direction)
{ return direction=="long" ? (int)ORDER_TYPE_BUY : (direction=="short" ? (int)ORDER_TYPE_SELL : -1); }
string AZServerDay(const long epoch)
{ MqlDateTime t; if(epoch<=0 || !TimeToStruct((datetime)epoch,t)) return ""; return StringFormat("%04d-%02d-%02d",t.year,t.mon,t.day); }
long AZServerMidnight(const long epoch)
{ MqlDateTime t; if(epoch<=0 || !TimeToStruct((datetime)epoch,t)) return 0; t.hour=0; t.min=0; t.sec=0; return (long)StructToTime(t); }
bool AZBEPolicyValid(const AZBEPolicy &p,const AZBinding &binding)
{ return AZBindingSame(p.binding,binding) && StringLen(p.id)>0 && StringLen(p.source_id)>0 && StringLen(p.version)>0 &&
   p.reserve_per_lot.present && AZNonnegative(p.reserve_per_lot.value); }
bool AZManualSelectionSame(const AZManualRecord &r,const AZBrokerPosition &p,const double stop)
{
   AZManualConsent c=r.consent;
   return c.ticket==p.ticket && c.identifier==p.identifier && c.symbol==p.symbol && c.magic==p.magic && c.direction==p.direction &&
      c.lots==p.lots && c.entry==p.entry && stop==p.stop && c.target==p.target;
}
bool AZManualRequestValid(const AZManualRecord &r,const AZBinding &binding,const AZBrokerPosition &live,const MqlTradeRequest &request)
{
   return AZBindingSame(r.consent.envelope.binding,binding) && r.consent.confirmed && r.consent.magic!=binding.magic &&
      r.status=="watching" && r.amendment_phase=="unknown" && r.amendment_id==request.comment &&
      AZManualSelectionSame(r,live,r.expected_stop) && request.action==TRADE_ACTION_SLTP && request.position_by==0 && request.volume==0 &&
      request.order==0 && request.price==0 && request.position==(ulong)StringToInteger(r.consent.ticket) &&
      request.magic==(ulong)StringToInteger(r.consent.magic) && request.symbol==binding.symbol && request.sl==r.pending_sl && request.tp==r.consent.target;
}
bool AZEconomicsValid(const AZExecutionEconomics &e,const long epoch)
{
   return StringLen(e.id)>0 && StringLen(e.source_id)>0 && StringLen(e.symbol)>0 &&
      e.spec.envelope.binding.symbol==e.symbol && e.spec.currency=="USD" &&
      e.valid_from>0 && epoch>=e.valid_from && epoch<e.valid_until &&
      AZPositive(e.spec.tick_size) && AZPositive(e.spec.tick_value) && AZPositive(e.spec.point) && AZPositive(e.spec.contract_size) &&
      AZPositive(e.spec.volume_min) && e.spec.volume_max>=e.spec.volume_min && AZPositive(e.spec.volume_step) &&
      e.spec.digits>=0 && e.spec.digits<=8 && AZNonnegative(e.volume_limit) &&
      AZNonnegative(e.commission_per_lot) && AZNonnegative(e.future_swap_per_lot) && AZNonnegative(e.deviation_per_lot);
}
int AZEconomicsIndex(const AZAccountSnapshot &a,const string symbol)
{ int found=-1; for(int i=0;i<ArraySize(a.economics);i++) if(a.economics[i].symbol==symbol) { if(found>=0) return -1; found=i; } return found; }
double AZFutureCosts(const AZExecutionEconomics &e)
{ return e.commission_per_lot+e.future_swap_per_lot+e.deviation_per_lot; }
bool AZQuoteValid(const AZQuote &q,const string symbol,const long server)
{ return StringLen(q.id)>0 && q.envelope.binding.symbol==symbol && AZPositive(q.bid) && q.ask>=q.bid &&
   AZNonnegative(q.spread) && MathAbs(q.ask-q.bid-q.spread)<1e-7 && q.server_epoch>0 && q.server_epoch<=server && server-q.server_epoch<=15; }
bool AZEncodeBinding(CAZBinaryIO &io,AZBinding &b)
{ return io.Text(b.server) && io.Text(b.login) && io.Text(b.symbol) && io.Text(b.magic); }
bool AZEncodeQuote(CAZBinaryIO &io,AZQuote &q)
{ return AZEncodeBinding(io,q.envelope.binding) && io.Text(q.id) && io.Long(q.server_epoch) && io.Double(q.bid) && io.Double(q.ask) && io.Double(q.spread); }
bool AZEncodeError(CAZBinaryIO &io,AZError &error) { return io.Text(error.code) && io.Text(error.message); }
bool AZEncodeSpec(CAZBinaryIO &io,AZSymbolSpec &s)
{ return AZEncodeBinding(io,s.envelope.binding) && io.Double(s.tick_size) && io.Double(s.tick_value) && io.Double(s.point) &&
   io.Double(s.contract_size) && io.Double(s.volume_min) && io.Double(s.volume_max) && io.Double(s.volume_step) && io.Int(s.digits) && io.Text(s.currency); }
bool AZEncodeEconomics(CAZBinaryIO &io,AZExecutionEconomics &e)
{
   return io.Text(e.symbol) && io.Text(e.id) && io.Text(e.source_id) && io.Long(e.valid_from) && io.Long(e.valid_until) &&
      AZEncodeBinding(io,e.spec.envelope.binding) && io.Double(e.spec.tick_size) && io.Double(e.spec.tick_value) &&
      io.Double(e.spec.point) && io.Double(e.spec.contract_size) && io.Double(e.spec.volume_min) && io.Double(e.spec.volume_max) &&
      io.Double(e.spec.volume_step) && io.Int(e.spec.digits) && io.Text(e.spec.currency) && io.Double(e.volume_limit) &&
      io.Double(e.commission_per_lot) && io.Double(e.future_swap_per_lot) && io.Double(e.deviation_per_lot);
}
bool AZSnapshotDigest(const AZAccountSnapshot &snapshot,string &digest)
{
   AZAccountSnapshot a=snapshot; CAZBinaryIO io; long observed=(long)a.observed_msc;
   if(!AZEncodeBinding(io,a.envelope.binding) || !io.Text(a.login) || !io.Text(a.currency) || !io.Bool(a.hedge) ||
      !io.Double(a.balance) || !io.Double(a.equity) || !io.Double(a.margin) || !io.Double(a.free_margin) ||
      !io.Text(a.day) || !io.Long(a.server_epoch) || !io.Long(observed) || !io.Bool(a.complete) || !io.Bool(a.connected) ||
      !io.Bool(a.trade_allowed) || !io.Bool(a.expert_allowed) || !AZEncodeQuote(io,a.quote) ||
      !io.Bool(a.entry_ready) || !AZEncodeError(io,a.entry_error) || !io.Bool(a.quote_ready) || !AZEncodeError(io,a.quote_error)) return false;
   int n=ArraySize(a.economics); if(!io.Int(n)) return false;
   for(int i=0;i<n;i++) if(!AZEncodeEconomics(io,a.economics[i])) return false;
   n=ArraySize(a.positions); if(!io.Int(n)) return false;
   for(int i=0;i<n;i++)
   {
      AZBrokerPosition p=a.positions[i];
      if(!io.Text(p.ticket) || !io.Text(p.identifier) || !io.Text(p.symbol) || !io.Text(p.magic) || !io.Text(p.direction) || !io.Text(p.economics_id) ||
         !io.Long(p.opened_server) || !io.Double(p.lots) || !io.Double(p.entry) || !io.Double(p.stop) || !io.Double(p.target) ||
         !io.Double(p.accrued_swap) || !AZEncodeQuote(io,p.quote) || !io.Double(p.remaining_price_loss) ||
         !io.Double(p.future_cost_reserve) || !io.Double(p.margin) || !AZEncodeSpec(io,p.spec) || !io.Bool(p.quote_ready) ||
         !io.Bool(p.spec_ready) || !io.Bool(p.valuation_ready) || !AZEncodeError(io,p.quote_error) || !AZEncodeError(io,p.spec_error) ||
         !AZEncodeError(io,p.valuation_error)) return false;
   }
   n=ArraySize(a.orders); if(!io.Int(n)) return false;
   for(int i=0;i<n;i++) if(!io.Text(a.orders[i].ticket) || !io.Text(a.orders[i].symbol) || !io.Double(a.orders[i].lots)) return false;
   uchar bytes[]; return io.Bytes(bytes) && AZBinaryDigest(bytes,digest);
}
bool AZSealSnapshot(AZAccountSnapshot &snapshot,AZError &error)
{
   string digest; if(!AZSnapshotDigest(snapshot,digest)) return AZFail(error,"snapshot_digest","snapshot could not be sealed");
   snapshot.content_digest=digest; snapshot.id="snapshot-"+digest; return true;
}
bool AZSnapshotValid(const AZAccountSnapshot &a,AZError &error)
{
   string digest; long now=(long)GetTickCount64(); bool symbol_allowed=a.envelope.binding.symbol=="NAS100";
#ifdef AZ03_EXECUTION_TESTER
   symbol_allowed=symbol_allowed || (MQLInfoInteger(MQL_TESTER) && a.envelope.binding.symbol==AZ03_TEST_SYMBOL);
#endif
   if(!a.complete || !a.connected || !AZBindingValid(a.envelope.binding) || !symbol_allowed || a.login!=a.envelope.binding.login ||
      a.currency!="USD" || !a.hedge || a.server_epoch<=0 || a.day!=AZServerDay(a.server_epoch) ||
      a.observed_msc<=0 || a.observed_msc>now || now-a.observed_msc>15000 || !AZPositive(a.balance) || !AZPositive(a.equity) ||
      !AZNonnegative(a.margin) || !MathIsValidNumber(a.free_margin) ||
      (a.quote_ready ? !AZQuoteValid(a.quote,a.envelope.binding.symbol,a.server_epoch) || !AZBindingSame(a.quote.envelope.binding,a.envelope.binding) : StringLen(a.quote_error.code)==0) ||
      (!a.entry_ready && StringLen(a.entry_error.code)==0) || !AZSnapshotDigest(a,digest) ||
      a.content_digest!=digest || a.id!="snapshot-"+digest)
      return AZFail(error,"snapshot_invalid","incomplete, stale, unbound or mutated native snapshot");
   for(int i=0;i<ArraySize(a.positions);i++)
   {
      AZBrokerPosition p=a.positions[i];
      if(!AZDecimalID(p.ticket) || !AZDecimalID(p.identifier) || !AZDecimalID(p.magic) || StringLen(p.symbol)==0 ||
         AZOrderType(p.direction)<0 || !AZPositive(p.lots) || !AZPositive(p.entry) || !AZNonnegative(p.stop) || !AZNonnegative(p.target) ||
         !MathIsValidNumber(p.accrued_swap) || (!p.quote_ready && StringLen(p.quote_error.code)==0) ||
         (!p.spec_ready && StringLen(p.spec_error.code)==0) || (!p.valuation_ready && StringLen(p.valuation_error.code)==0))
         return AZFail(error,"snapshot_inventory_invalid","raw ticket data or explicit component-error evidence missing");
   }
   return true;
}
bool AZEntrySnapshotValid(const AZAccountSnapshot &a,AZError &error)
{
   if(!AZSnapshotValid(a,error)) return false;
   if(!a.entry_ready || !a.quote_ready) return AZFail(error,"entry_snapshot_unready",a.entry_error.code+": "+a.entry_error.message);
   for(int i=0;i<ArraySize(a.economics);i++) if(!AZEconomicsValid(a.economics[i],a.server_epoch))
      return AZFail(error,"entry_snapshot_unready","current entry economics incomplete/expired");
   for(int i=0;i<ArraySize(a.positions);i++) if(!a.positions[i].valuation_ready || !a.positions[i].quote_ready || !a.positions[i].spec_ready)
      return AZFail(error,"entry_snapshot_unready","current per-ticket entry valuation unavailable");
   return true;
}
bool AZHistoryDigest(const AZBrokerHistory &history,string &digest)
{
   AZBrokerHistory h=history; CAZBinaryIO io;
   if(!AZEncodeBinding(io,h.envelope.binding) || !io.Text(h.id) || !io.Text(h.coverage_id) || !io.Long(h.from_server) || !io.Long(h.until_server) ||
      !io.Bool(h.synchronized) || !io.Bool(h.complete) || !io.Bool(h.flat_at_start) || !io.Double(h.opening_balance)) return false;
   int n=ArraySize(h.deals); if(!io.Int(n)) return false;
   for(int i=0;i<n;i++) { AZCashDeal d=h.deals[i]; if(!io.Text(d.id) || !io.Text(d.kind) || !io.Text(d.position_id) ||
      !io.Text(d.direction) || !io.Long(d.server_epoch) || !io.Long(d.server_msc) || !io.Double(d.cash) || !io.Double(d.lots) || !io.Text(d.order_id) || !io.Text(d.symbol) || !io.Text(d.magic) || !io.Text(d.reason) || !io.Double(d.price)) return false; }
   n=ArraySize(h.orders); if(!io.Int(n)) return false;
   for(int i=0;i<n;i++) { AZHistoryOrder o=h.orders[i]; if(!io.Text(o.ticket) || !io.Text(o.position_id) || !io.Text(o.symbol) ||
      !io.Text(o.magic) || !io.Text(o.direction) || !io.Text(o.comment) || !io.Text(o.status) || !io.Long(o.created_server) ||
      !io.Double(o.initial_lots) || !io.Double(o.remaining_lots) || !io.Double(o.stop) || !io.Double(o.target)) return false; }
   uchar bytes[]; return io.Bytes(bytes) && AZBinaryDigest(bytes,digest);
}
bool AZHistoryExtension(const AZBrokerHistory &anchor,const AZBrokerHistory &first,const AZBrokerHistory &second,AZBrokerHistory &result,AZError &error)
{
   AZBrokerHistory empty; result=empty; string one,two;
   if(!AZBindingValid(anchor.envelope.binding) || !AZBindingSame(anchor.envelope.binding,first.envelope.binding) || !AZBindingSame(anchor.envelope.binding,second.envelope.binding) ||
      StringLen(anchor.id)==0 || StringLen(anchor.coverage_id)==0 || !anchor.complete || !anchor.synchronized || !anchor.flat_at_start ||
      anchor.from_server<=0 || anchor.until_server<anchor.from_server || StringLen(anchor.ledger_digest)!=64 ||
      !first.synchronized || !second.synchronized || first.from_server!=anchor.from_server || second.from_server!=anchor.from_server ||
      first.until_server<anchor.until_server || first.until_server!=second.until_server ||
      first.coverage_id!=anchor.coverage_id || second.coverage_id!=anchor.coverage_id ||
      first.opening_balance!=anchor.opening_balance || second.opening_balance!=anchor.opening_balance ||
      !AZHistoryDigest(first,one) || !AZHistoryDigest(second,two) || one!=two)
      return AZFail(error,"history_capture_disagreement","two coherent native interval captures and trusted complete prefix required; wait");
   AZBrokerHistory prefix=first; prefix.id=anchor.id; prefix.until_server=anchor.until_server; prefix.complete=anchor.complete;
   prefix.flat_at_start=anchor.flat_at_start; ArrayResize(prefix.deals,0); ArrayResize(prefix.orders,0);
   for(int i=0;i<ArraySize(first.orders);i++) if(first.orders[i].created_server<=anchor.until_server)
   { int n=ArraySize(prefix.orders); ArrayResize(prefix.orders,n+1); prefix.orders[n]=first.orders[i]; } long previous=first.from_server*1000;
   for(int i=0;i<ArraySize(first.deals);i++)
   {
      AZCashDeal d=first.deals[i];
      // HistorySelect uses inclusive seconds; explicit deal milliseconds are retained.
      if(StringLen(d.id)==0 || d.server_msc<previous || d.server_msc<first.from_server*1000 ||
         d.server_msc>=(first.until_server+1)*1000 || d.server_epoch!=d.server_msc/1000 || !MathIsValidNumber(d.cash) || !AZNonnegative(d.lots))
         return AZFail(error,"history_records_invalid","missing/invalid ordered native interval record");
      for(int j=0;j<i;j++) if(first.deals[j].id==d.id) return AZFail(error,"history_records_duplicate","duplicate native deal");
      previous=d.server_msc;
      if(d.server_msc<(anchor.until_server+1)*1000) { int n=ArraySize(prefix.deals); ArrayResize(prefix.deals,n+1); prefix.deals[n]=d; }
   }
   string retained; if(!AZHistoryDigest(prefix,retained) || retained!=anchor.ledger_digest)
      return AZFail(error,"history_prefix_changed","missing, rotated or changed trusted native ledger prefix");
   AZBrokerHistory complete=second; complete.complete=true; complete.flat_at_start=anchor.flat_at_start;
   if(!AZHistoryDigest(complete,complete.ledger_digest)) return AZFail(error,"history_digest","cannot seal acquired native ledger");
   result=complete; error.code=""; error.message=""; return true;
}

// Sole native trading boundary. Ordinary production/fixture execution stays disarmed.
// Only the separately compiled, runner-bound execution tester may arm simulation.
class CAZNativeBroker : public IAZBroker
{
private:
   AZBinding m_binding; AZExecutionEconomics m_policies[]; AZBrokerHistory m_anchor;
   bool m_configured,m_execution; AZAccountSnapshot m_snapshot;
#ifdef AZ03_EXECUTION_TESTER
   bool m_tester; string m_testroot;
   bool TesterBound(AZError &error)
   {
      if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) || StringLen(AZ03_RUN_NONCE)!=32 ||
         m_testroot!="AZ03-Test/"+AZ03_RUN_NONCE+"/" || _Symbol!=AZ03_TEST_SYMBOL ||
         StringFind(_Symbol,"AZ03-EXEC-")!=0 || !SymbolInfoInteger(_Symbol,SYMBOL_CUSTOM) ||
         TerminalInfoString(TERMINAL_PATH)!=AZ03_DEMO_ROOT ||
         AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO || AccountInfoString(ACCOUNT_CURRENCY)!="USD" ||
         IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))!=AZ03_DEMO_LOGIN || AccountInfoString(ACCOUNT_SERVER)!=AZ03_DEMO_SERVER ||
         AZ03_DEMO_LOGIN==AZ03_FORBIDDEN_LOGIN || AZ03_DEMO_SERVER==AZ03_FORBIDDEN_SERVER)
         return AZFail(error,"tester_isolation_binding","explicit isolated tester/custom-symbol/demo/root/nonce binding failed");
      int handle=FileOpen(m_testroot+"execution-capability.txt",FILE_READ|FILE_BIN|FILE_COMMON|FILE_SHARE_READ);
      if(handle==INVALID_HANDLE) return AZFail(error,"tester_capability_missing","immutable runner capability required");
      uchar bytes[]; int size=(int)FileSize(handle); ArrayResize(bytes,size); uint read=FileReadArray(handle,bytes,0,size); FileClose(handle);
      string digest; if(size<=0 || read!=(uint)size || !AZBinaryDigest(bytes,digest) || digest!=AZ03_EXECUTION_MANIFEST_HASH)
         return AZFail(error,"tester_capability_changed","runner manifest or deterministic tick provenance changed");
      return true;
   }
#endif
   bool AllowedSymbol(const string symbol,AZError &error)
   {
#ifdef AZ03_EXECUTION_TESTER
      if(m_tester && symbol!=AZ03_TEST_SYMBOL) return AZFail(error,"tester_symbol_rejected","only the nonce-bound custom symbol is executable");
#endif
      return true;
   }
   bool ManualRequest(const AZManualRecord &record,const MqlTradeRequest &request,AZError &error)
   {
      if(!AllowedSymbol(request.symbol,error)) return false;
      AZAccountSnapshot a; if(!Snapshot(a,error) || !AZSnapshotValid(a,error)) return false;
      int matches=0; for(int i=0;i<ArraySize(a.positions);i++) if(AZManualRequestValid(record,m_binding,a.positions[i],request)) matches++;
      if(matches==1) return true;
      return AZFail(error,"manual_request_rejected","exact consent-backed SLTP only; no generic manual ownership");
   }
   bool ProtectionDistance(const MqlTradeRequest &request,AZError &error)
   {
      if(request.action!=TRADE_ACTION_SLTP) return true;
      long stops=0,freeze=0; double point=0,tick=0; MqlTick quote;
      if(!SymbolInfoInteger(request.symbol,SYMBOL_TRADE_STOPS_LEVEL,stops) || !SymbolInfoInteger(request.symbol,SYMBOL_TRADE_FREEZE_LEVEL,freeze) ||
         !SymbolInfoDouble(request.symbol,SYMBOL_POINT,point) || !SymbolInfoDouble(request.symbol,SYMBOL_TRADE_TICK_SIZE,tick) ||
         !SymbolInfoTick(request.symbol,quote) || !PositionSelectByTicket(request.position) || PositionGetString(POSITION_SYMBOL)!=request.symbol ||
         stops<0 || freeze<0 || !AZPositive(point) || !AZPositive(tick))
         return AZFail(error,"broker_sltp_distance_unavailable","native target stops/freeze/quote/position required");
      bool buy=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY; double price=buy ? quote.bid : quote.ask;
      double minimum=MathMax(tick,MathMax(stops,freeze)*point);
      bool outside=false;
      if(!AZBeyondChecked(price,request.sl,minimum,buy ? 1 : -1,outside,error) || !outside)
         return AZFail(error,"broker_sltp_freeze_or_stops","stop improvement inside current native minimum");
      return true;
   }
   bool ProtectedRequest(const MqlTradeRequest &request,AZError &error)
   {
      if(!AllowedSymbol(request.symbol,error) || request.symbol!=m_binding.symbol || (string)request.magic!=m_binding.magic ||
         !AZPositive(request.sl) || !AZPositive(request.tp) ||
         (request.action!=TRADE_ACTION_DEAL && request.action!=TRADE_ACTION_SLTP))
         return AZFail(error,"broker_request_rejected","only bound protected entries and SLTP amendments are supported");
      if(request.action==TRADE_ACTION_DEAL && (request.position!=0 || request.position_by!=0 ||
         (request.type!=ORDER_TYPE_BUY && request.type!=ORDER_TYPE_SELL) || request.type_filling!=ORDER_FILLING_FOK || !AZPositive(request.volume)))
         return AZFail(error,"broker_request_rejected","FOK protected entry only; no close or naked fallback");
      if(request.action==TRADE_ACTION_SLTP && (request.position==0 || request.position_by!=0 || request.volume!=0))
         return AZFail(error,"broker_request_rejected","position-targeted protection amendment only");
      return true;
   }
   bool Bound(AZError &error)
   {
#ifdef AZ03_EXECUTION_TESTER
      if(m_tester) return TesterBound(error);
#endif
      if(!m_configured || MQLInfoInteger(MQL_TESTER) || !TerminalInfoInteger(TERMINAL_CONNECTED) ||
         AccountInfoString(ACCOUNT_SERVER)!=m_binding.server || IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))!=m_binding.login ||
         AccountInfoString(ACCOUNT_CURRENCY)!="USD" || AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
         return AZFail(error,"broker_binding","bound connected USD hedge account required");
      return true;
   }
protected:
   virtual bool Number(const string symbol,const ENUM_SYMBOL_INFO_DOUBLE key,double &value,AZError &error)
   { ResetLastError(); if(!SymbolInfoDouble(symbol,key,value) || !MathIsValidNumber(value)) return AZFail(error,"broker_symbol","native symbol value unavailable: "+IntegerToString(GetLastError())); return true; }
   virtual bool IntegerRead(const string symbol,const ENUM_SYMBOL_INFO_INTEGER key,long &value,int &native_code)
   { ResetLastError(); bool ok=SymbolInfoInteger(symbol,key,value); native_code=GetLastError(); return ok; }
   bool Integer(const string symbol,const ENUM_SYMBOL_INFO_INTEGER key,long &value,AZError &error)
   {
      int native_code=0;
      if(!IntegerRead(symbol,key,value,native_code))
         return AZFail(error,"broker_symbol_integer",symbol+" integer property "+IntegerToString((int)key)+" unavailable: "+IntegerToString(native_code));
      return true;
   }
   // Stop improvement needs current executable tick/point/digits, independently
   // of entry conversion, lot/margin economics and future fee/swap policy.
   bool ManagementSpec(const string symbol,AZSymbolSpec &spec,AZError &error)
   {
      AZSymbolSpec s; s.envelope.binding=m_binding; s.envelope.binding.symbol=symbol; long digits=0;
      if(!Integer(symbol,SYMBOL_DIGITS,digits,error) || !Number(symbol,SYMBOL_TRADE_TICK_SIZE,s.tick_size,error) ||
         !Number(symbol,SYMBOL_POINT,s.point,error)) return false;
      s.digits=(int)digits;
      if(!AZPositive(s.tick_size) || !AZPositive(s.point) || digits<0 || digits>8) return AZFail(error,"broker_management_spec","invalid current stop-improvement symbol specification");
      spec=s; return true;
   }
   bool Economics(const string symbol,const long epoch,AZExecutionEconomics &e,AZError &error)
   {
      int found=-1; for(int i=0;i<ArraySize(m_policies);i++) if(m_policies[i].symbol==symbol) { if(found>=0) return AZFail(error,"broker_economics","duplicate policy"); found=i; }
      if(found<0) return AZFail(error,"broker_economics","explicit current per-instrument cost policy required");
      e=m_policies[found]; e.spec.envelope.binding=m_binding; e.spec.envelope.binding.symbol=symbol;
      long digits=0;
      if(!Integer(symbol,SYMBOL_DIGITS,digits,error) || !Number(symbol,SYMBOL_TRADE_TICK_SIZE,e.spec.tick_size,error) ||
         !Number(symbol,SYMBOL_TRADE_TICK_VALUE,e.spec.tick_value,error) || !Number(symbol,SYMBOL_POINT,e.spec.point,error) ||
         !Number(symbol,SYMBOL_TRADE_CONTRACT_SIZE,e.spec.contract_size,error) || !Number(symbol,SYMBOL_VOLUME_MIN,e.spec.volume_min,error) ||
         !Number(symbol,SYMBOL_VOLUME_MAX,e.spec.volume_max,error) || !Number(symbol,SYMBOL_VOLUME_STEP,e.spec.volume_step,error) ||
         !Number(symbol,SYMBOL_VOLUME_LIMIT,e.volume_limit,error)) return false;
      e.spec.digits=(int)digits; e.spec.currency="USD";
      if(!AZEconomicsValid(e,epoch)) return AZFail(error,"broker_economics","expired or invalid economics policy"); return true;
   }
   virtual bool Account(AZAccountSnapshot &a,AZError &error)
   {
      a.envelope.binding=m_binding; a.login=m_binding.login; a.currency=AccountInfoString(ACCOUNT_CURRENCY);
      a.hedge=AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
      a.connected=TerminalInfoInteger(TERMINAL_CONNECTED)!=0;
      a.trade_allowed=AccountInfoInteger(ACCOUNT_TRADE_ALLOWED)!=0 && TerminalInfoInteger(TERMINAL_TRADE_ALLOWED)!=0;
      a.expert_allowed=AccountInfoInteger(ACCOUNT_TRADE_EXPERT)!=0 && MQLInfoInteger(MQL_TRADE_ALLOWED)!=0;
      ResetLastError(); a.balance=AccountInfoDouble(ACCOUNT_BALANCE); a.equity=AccountInfoDouble(ACCOUNT_EQUITY);
      a.margin=AccountInfoDouble(ACCOUNT_MARGIN); a.free_margin=AccountInfoDouble(ACCOUNT_MARGIN_FREE);
      if(GetLastError()!=0) return AZFail(error,"broker_account","native account read failed");
      return true;
   }
   virtual bool ServerObservation(long &epoch,long &observed,AZError &error)
   { epoch=(long)TimeTradeServer(); observed=(long)GetTickCount64(); return true; }
   virtual bool ReadQuote(const string symbol,AZQuote &quote,AZError &error)
   {
      AZQuote empty; quote=empty; MqlTick tick;
      ResetLastError(); if(!SymbolInfoTick(symbol,tick) || tick.time_msc<=0) return AZFail(error,"broker_quote","native quote unavailable");
      AZQuote q; q.envelope.binding=m_binding; q.envelope.binding.symbol=symbol; q.server_epoch=(long)tick.time;
      q.bid=tick.bid; q.ask=tick.ask; q.spread=q.ask-q.bid; q.id=symbol+":"+IntegerToString(tick.time_msc)+":"+DoubleToString(q.bid,8)+":"+DoubleToString(q.ask,8);
      if(!AZQuoteValid(q,symbol,(long)TimeTradeServer())) return AZFail(error,"broker_quote","native quote invalid/stale"); quote=q; return true;
   }
   virtual bool ReadPositions(AZBrokerPosition &positions[],AZError &error)
   {
      ResetLastError(); int count=PositionsTotal();
      if(count<0 || GetLastError()!=0) return AZFail(error,"broker_positions","native position count failed");
      if(ArrayResize(positions,count)!=count) return AZFail(error,"broker_allocation","positions allocation failed");
      for(int i=0;i<count;i++)
      {
         ulong ticket=PositionGetTicket(i); if(ticket==0 || !PositionSelectByTicket(ticket)) return AZFail(error,"broker_position","position selection failed");
         ResetLastError(); AZBrokerPosition p; p.ticket=(string)ticket; p.identifier=IntegerToString(PositionGetInteger(POSITION_IDENTIFIER));
         p.symbol=PositionGetString(POSITION_SYMBOL); p.magic=IntegerToString(PositionGetInteger(POSITION_MAGIC));
         long type=PositionGetInteger(POSITION_TYPE); if(type!=POSITION_TYPE_BUY && type!=POSITION_TYPE_SELL) return AZFail(error,"broker_position","unknown position direction");
         p.direction=type==POSITION_TYPE_BUY ? "long" : "short"; p.opened_server=PositionGetInteger(POSITION_TIME);
         p.lots=PositionGetDouble(POSITION_VOLUME); p.entry=PositionGetDouble(POSITION_PRICE_OPEN); p.stop=PositionGetDouble(POSITION_SL);
         p.target=PositionGetDouble(POSITION_TP); p.accrued_swap=PositionGetDouble(POSITION_SWAP);
         if(GetLastError()!=0) return AZFail(error,"broker_position","native position property read failed");
         positions[i]=p;
      }
      return true;
   }
   virtual bool ReadOrders(AZBrokerOrder &orders[],AZError &error)
   {
      ResetLastError(); int count=OrdersTotal();
      if(count<0 || GetLastError()!=0) return AZFail(error,"broker_orders","native order count failed");
      if(ArrayResize(orders,count)!=count) return AZFail(error,"broker_allocation","orders allocation failed");
      for(int i=0;i<count;i++) { ulong ticket=OrderGetTicket(i); if(ticket==0) return AZFail(error,"broker_order","pending selection failed");
         ResetLastError(); orders[i].ticket=(string)ticket; orders[i].symbol=OrderGetString(ORDER_SYMBOL); orders[i].lots=OrderGetDouble(ORDER_VOLUME_CURRENT);
         if(GetLastError()!=0) return AZFail(error,"broker_order","native pending property read failed"); }
      return true;
   }
   bool Capture(AZAccountSnapshot &a,AZError &error)
   {
      if(!Account(a,error) || !ServerObservation(a.server_epoch,a.observed_msc,error)) return false;
      a.day=AZServerDay(a.server_epoch); a.entry_ready=true; a.entry_error.code=""; a.entry_error.message="";
      AZQuote empty_quote; a.quote=empty_quote; a.quote_error.code=""; a.quote_error.message="";
      a.quote_ready=ReadQuote(m_binding.symbol,a.quote,a.quote_error);
      if(!a.quote_ready) EntryFailure(a,a.quote_error);
      int count=ArraySize(m_policies); if(ArrayResize(a.economics,count)!=count) return AZFail(error,"broker_allocation","economics allocation failed");
      bool economics_ready[]; AZError economics_errors[]; ArrayResize(economics_ready,count); ArrayResize(economics_errors,count);
      for(int i=0;i<count;i++)
      {
         economics_ready[i]=Economics(m_policies[i].symbol,a.server_epoch,a.economics[i],economics_errors[i]);
         if(!economics_ready[i]) EntryFailure(a,economics_errors[i]);
      }
      if(!ReadPositions(a.positions,error)) return false;
      for(int i=0;i<ArraySize(a.positions);i++)
      {
         AZBrokerPosition p=a.positions[i]; int e=AZEconomicsIndex(a,p.symbol);
         p.quote=empty_quote; AZSymbolSpec empty_spec; p.spec=empty_spec;
         p.quote_error.code=""; p.quote_error.message=""; p.spec_error.code=""; p.spec_error.message="";
         p.valuation_error.code=""; p.valuation_error.message=""; p.valuation_ready=false;
         p.remaining_price_loss=0; p.future_cost_reserve=0; p.margin=0; p.economics_id="";
         p.quote_ready=ReadQuote(p.symbol,p.quote,p.quote_error);
         p.spec_ready=ManagementSpec(p.symbol,p.spec,p.spec_error);
         if(!p.quote_ready) p.valuation_error=p.quote_error;
         else if(!p.spec_ready) p.valuation_error=p.spec_error;
         else if(e<0) AZFail(p.valuation_error,"broker_economics","explicit current per-instrument cost policy required");
         else if(!economics_ready[e]) p.valuation_error=economics_errors[e];
         else if(!AZPositive(p.stop)) AZFail(p.valuation_error,"broker_exposure","unprotected manual or bot exposure");
         double liquidation=p.direction=="long" ? p.quote.bid : p.quote.ask,profit=0;
         if(StringLen(p.valuation_error.code)==0)
         {
            if((p.direction=="long" && p.stop>=liquidation) || (p.direction=="short" && p.stop<=liquidation))
               AZFail(p.valuation_error,"broker_exposure","active stop is not executable protection");
            else if(CalcProfit(AZOrderType(p.direction),p.symbol,p.lots,liquidation,p.stop,profit,p.valuation_error))
            {
               if(!MathIsValidNumber(profit) || profit>0) AZFail(p.valuation_error,"broker_exposure","invalid current stop-price conversion");
               else if(CalcMargin(AZOrderType(p.direction),p.symbol,p.lots,liquidation,p.margin,p.valuation_error))
               {
                  p.remaining_price_loss=-profit; p.future_cost_reserve=p.lots*AZFutureCosts(a.economics[e]);
                  p.economics_id=a.economics[e].id; p.valuation_ready=true;
               }
            }
         }
         if(!p.valuation_ready) EntryFailure(a,p.valuation_error);
         a.positions[i]=p;
      }
      if(!ReadOrders(a.orders,error)) return false;
      a.complete=true; return true;
   }
   void EntryFailure(AZAccountSnapshot &a,AZError &failure)
   {
      if(StringLen(failure.code)==0) AZFail(failure,"broker_entry_valuation","entry read/valuation failed without native detail");
      a.entry_ready=false; if(StringLen(a.entry_error.code)==0) a.entry_error=failure;
   }
   // Shared producer seam, not an execution/configuration capability. Public
   // Snapshot must pass Bound; fixtures override every underlying native read.
   bool SnapshotFromReads(const AZBinding &binding,const AZExecutionEconomics &policies[],AZAccountSnapshot &snapshot,AZError &error)
   {
      AZAccountSnapshot empty; snapshot=empty; m_binding=binding;
      if(ArrayResize(m_policies,ArraySize(policies))!=ArraySize(policies)) return AZFail(error,"broker_allocation","policy allocation failed");
      for(int i=0;i<ArraySize(policies);i++) m_policies[i]=policies[i];
      AZAccountSnapshot first,second; if(!Capture(first,error) || !Capture(second,error)) return false;
      second.observed_msc=first.observed_msc; string one,two;
      if(!AZSnapshotDigest(first,one) || !AZSnapshotDigest(second,two) || one!=two) return AZFail(error,"broker_snapshot_changed","native account/quotes changed during coherent capture; wait");
      if(!AZSealSnapshot(second,error) || !AZSnapshotValid(second,error)) return false;
      snapshot=second; error.code=""; error.message=""; return true;
   }
public:
   CAZNativeBroker() { m_configured=false; m_execution=false;
#ifdef AZ03_EXECUTION_TESTER
      m_tester=false; m_testroot="";
#endif
   }
#ifdef AZ03_EXECUTION_TESTER
   bool ConfigureExecutionTester(const string root,AZError &error)
   {
      m_execution=false; m_configured=false; m_tester=false; m_testroot=root;
      if(!TesterBound(error)) return false;
      m_binding.server=AZ03_DEMO_SERVER; m_binding.login=AZ03_DEMO_LOGIN; m_binding.symbol=AZ03_TEST_SYMBOL; m_binding.magic="9401";
      m_tester=true; m_configured=true; m_execution=true; error.code=""; error.message=""; return true;
   }
   bool ConfigureExecutionTesterLedger(const string root,const AZExecutionEconomics &policies[],const AZBrokerHistory &anchor,const bool executor_phase,AZError &error)
   {
      if(!ConfigureExecutionTester(root,error)) return false;
      m_binding.magic=executor_phase ? "9402" : "9401";
      string digest;
      if(!AZBindingSame(anchor.envelope.binding,m_binding) || anchor.id!="tester-known-flat-anchor" ||
         anchor.coverage_id!="immutable-100000-after-deposit-before-any-request" || anchor.from_server!=(long)D'2025.12.31 00:00:01' ||
         anchor.until_server!=anchor.from_server || !anchor.complete || !anchor.synchronized || !anchor.flat_at_start || anchor.opening_balance!=100000 ||
         ArraySize(anchor.orders)!=0 || ArraySize(anchor.deals)!=0 || !AZHistoryDigest(anchor,digest) || digest!=anchor.ledger_digest ||
         ArraySize(policies)!=1 || policies[0].symbol!=AZ03_TEST_SYMBOL || policies[0].id!="tester-zero-cost-policy" ||
         policies[0].source_id!="immutable-simulated-zero-fees" || policies[0].commission_per_lot!=0 || policies[0].future_swap_per_lot!=0 || policies[0].deviation_per_lot!=0)
      { m_execution=false; return AZFail(error,"tester_ledger_binding","immutable known-flat deposit fixture, distinct phase magic and explicit cost policy required"); }
      m_anchor=anchor; ArrayResize(m_policies,1); m_policies[0]=policies[0]; return true;
   }
#endif
   bool Configure(const AZBinding &binding,const AZExecutionEconomics &policies[],const AZBrokerHistory &anchor,AZError &error)
   {
      m_configured=false; m_execution=false; AZAccountSnapshot empty; m_snapshot=empty;
      if(MQLInfoInteger(MQL_TESTER) || !AZBindingValid(binding) || binding.symbol!="NAS100") return AZFail(error,"broker_configuration","native adapter unavailable in fixture Tester");
      m_binding=binding; m_anchor=anchor;
      if(ArrayResize(m_policies,ArraySize(policies))!=ArraySize(policies)) return AZFail(error,"broker_allocation","policy allocation failed");
      for(int i=0;i<ArraySize(policies);i++) m_policies[i]=policies[i]; m_configured=true;
      if(!Bound(error)) { m_configured=false; return false; } return true;
   }
   virtual bool Snapshot(AZAccountSnapshot &snapshot,AZError &error)
   {
      AZAccountSnapshot empty; snapshot=empty; m_snapshot=empty; if(!Bound(error)) return false;
      if(!SnapshotFromReads(m_binding,m_policies,snapshot,error)) return false;
      m_snapshot=snapshot; return true;
   }
   virtual bool Quote(string symbol,AZQuote &quote,AZError &error)
   { AZQuote empty; quote=empty; if(!Bound(error)) return false; return ReadQuote(symbol,quote,error); }
   virtual bool CalcProfit(int type,string symbol,double lots,double entry,double stop,double &profit,AZError &error)
   {
      profit=0; if(!Bound(error) || !AllowedSymbol(symbol,error)) return false;
      if((type!=ORDER_TYPE_BUY && type!=ORDER_TYPE_SELL) || !AZPositive(lots) || !AZPositive(entry) || !AZPositive(stop)) return AZFail(error,"broker_profit_input","explicit BUY/SELL and positive inputs required");
      double value=0; ResetLastError();
      if(!OrderCalcProfit((ENUM_ORDER_TYPE)type,symbol,lots,entry,stop,value) || !MathIsValidNumber(value)) return AZFail(error,"broker_profit","native USD conversion failed: "+IntegerToString(GetLastError()));
#ifdef AZ03_EXECUTION_TESTER
      Print("AZ03 native profit probe type=",type," lots=",DoubleToString(lots,8)," entry=",DoubleToString(entry,8)," stop=",DoubleToString(stop,8)," result=",DoubleToString(value,8));
#endif
      profit=value; return true;
   }
   virtual bool CalcMargin(int type,string symbol,double lots,double price,double &margin,AZError &error)
   {
      margin=0; if(!Bound(error) || !AllowedSymbol(symbol,error)) return false;
      if((type!=ORDER_TYPE_BUY && type!=ORDER_TYPE_SELL) || !AZPositive(lots) || !AZPositive(price)) return AZFail(error,"broker_margin_input","explicit BUY/SELL and positive inputs required");
      double value=0; ResetLastError();
      if(!OrderCalcMargin((ENUM_ORDER_TYPE)type,symbol,lots,price,value) || !AZNonnegative(value)) return AZFail(error,"broker_margin","native margin conversion failed: "+IntegerToString(GetLastError()));
      margin=value; return true;
   }
   virtual bool Check(const MqlTradeRequest &request,MqlTradeCheckResult &result,AZError &error)
   {
      ZeroMemory(result); if(!Bound(error)) return false;
      if(!m_execution) return AZFail(error,"broker_execution_disabled","native execution has no ordinary production or fixture arming capability");
      if(!ProtectedRequest(request,error) || !ProtectionDistance(request,error)) return false;
      ResetLastError(); if(!OrderCheck(request,result)) return AZFail(error,"broker_check","native OrderCheck failed"); return true;
   }
   virtual bool Send(const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)
   {
      ZeroMemory(result); if(!Bound(error)) return false;
      if(!m_execution) return AZFail(error,"broker_execution_disabled","native execution has no ordinary production or fixture arming capability");
      if(!ProtectedRequest(request,error) || !ProtectionDistance(request,error)) return false;
#ifdef AZ03_EXECUTION_TESTER
      if(m_tester && TimeCurrent()<=D'2026.01.01') return AZFail(error,"tester_no_request_phase","immutable flat fixture phase forbids all sends through midnight");
#endif
      ResetLastError(); if(!OrderSend(request,result)) return AZFail(error,"broker_send","native OrderSend failed"); return true;
   }
   virtual bool CheckManual(const AZManualRecord &record,const MqlTradeRequest &request,MqlTradeCheckResult &result,AZError &error)
   {
      ZeroMemory(result); if(!Bound(error)) return false;
      if(!m_execution) return AZFail(error,"broker_execution_disabled","manual SLTP remains disarmed");
      if(!ManualRequest(record,request,error) || !ProtectionDistance(request,error)) return false;
      ResetLastError(); if(!OrderCheck(request,result)) return AZFail(error,"manual_check","native OrderCheck denied SLTP"); return true;
   }
   virtual bool SendManual(const AZManualRecord &record,const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)
   {
      ZeroMemory(result); if(!Bound(error)) return false;
      if(!m_execution) return AZFail(error,"broker_execution_disabled","manual SLTP remains disarmed");
      if(!ManualRequest(record,request,error) || !ProtectionDistance(request,error)) return false;
#ifdef AZ03_EXECUTION_TESTER
      if(m_tester && TimeCurrent()<=D'2026.01.01') return AZFail(error,"tester_no_request_phase","immutable flat fixture phase forbids all sends through midnight");
#endif
      ResetLastError(); if(!OrderSend(request,result)) return AZFail(error,"manual_send","SLTP acceptance unknown"); return true;
   }
private:
   bool ReadHistory(datetime from,datetime until,AZBrokerHistory &history,AZError &error)
   {
      AZBrokerHistory empty; history=empty; if(!Bound(error)) return false;
      // A trusted previous complete prefix anchors retention. New coherent native
      // records extend it automatically; no external full-current hash is required.
      if(!AZBindingSame(m_anchor.envelope.binding,m_binding) || !m_anchor.complete || !m_anchor.flat_at_start ||
         StringLen(m_anchor.coverage_id)==0 || StringLen(m_anchor.ledger_digest)!=64 || from!=m_anchor.from_server ||
         until<m_anchor.until_server || until<=from || until>(datetime)TimeTradeServer())
         return AZFail(error,"broker_history_coverage","complete native ledger anchor required");
      ResetLastError(); if(!HistorySelect(from,until)) return AZFail(error,"broker_history","native history synchronization failed");
      AZBrokerHistory h=m_anchor; h.until_server=(long)until; h.synchronized=true;
      h.id=m_anchor.coverage_id+":"+IntegerToString((long)until);
      ResetLastError(); int count=HistoryDealsTotal();
      if(count<0 || GetLastError()!=0) return AZFail(error,"broker_history","native deal count failed");
      if(ArrayResize(h.deals,count)!=count) return AZFail(error,"broker_history","native history allocation failed");
      for(int i=0;i<count;i++)
      {
         ulong ticket=HistoryDealGetTicket(i); if(ticket==0) return AZFail(error,"broker_history","native deal selection failed");
         ResetLastError(); AZCashDeal d; d.id=(string)ticket; d.server_epoch=HistoryDealGetInteger(ticket,DEAL_TIME);
         d.server_msc=HistoryDealGetInteger(ticket,DEAL_TIME_MSC);
         long type=HistoryDealGetInteger(ticket,DEAL_TYPE),entry=HistoryDealGetInteger(ticket,DEAL_ENTRY);
         d.cash=HistoryDealGetDouble(ticket,DEAL_PROFIT)+HistoryDealGetDouble(ticket,DEAL_COMMISSION)+
            HistoryDealGetDouble(ticket,DEAL_FEE)+HistoryDealGetDouble(ticket,DEAL_SWAP);
         if(type==DEAL_TYPE_BUY || type==DEAL_TYPE_SELL)
         {
            if(entry!=DEAL_ENTRY_IN && entry!=DEAL_ENTRY_OUT) return AZFail(error,"broker_history","unsupported close-by/reversal ledger");
            d.kind=entry==DEAL_ENTRY_IN ? "open" : "close"; d.direction=type==DEAL_TYPE_BUY ? "long" : "short";
            d.position_id=IntegerToString(HistoryDealGetInteger(ticket,DEAL_POSITION_ID)); d.lots=HistoryDealGetDouble(ticket,DEAL_VOLUME);
            d.order_id=IntegerToString(HistoryDealGetInteger(ticket,DEAL_ORDER)); d.symbol=HistoryDealGetString(ticket,DEAL_SYMBOL);
            d.magic=IntegerToString(HistoryDealGetInteger(ticket,DEAL_MAGIC)); d.reason=IntegerToString(HistoryDealGetInteger(ticket,DEAL_REASON));
            d.price=HistoryDealGetDouble(ticket,DEAL_PRICE);
         }
         else if(type==DEAL_TYPE_BALANCE || type==DEAL_TYPE_CREDIT || type==DEAL_TYPE_CHARGE || type==DEAL_TYPE_CORRECTION ||
                 type==DEAL_TYPE_BONUS || type==DEAL_TYPE_COMMISSION || type==DEAL_TYPE_COMMISSION_DAILY || type==DEAL_TYPE_COMMISSION_MONTHLY ||
                 type==DEAL_TYPE_INTEREST || type==DEAL_DIVIDEND || type==DEAL_DIVIDEND_FRANKED || type==DEAL_TAX)
            d.kind="cash";
         else return AZFail(error,"broker_history","unknown cash/deal type");
         if(GetLastError()!=0) return AZFail(error,"broker_history","native deal property read failed");
         h.deals[i]=d;
      }
      int orders=HistoryOrdersTotal(); if(orders<0 || ArrayResize(h.orders,orders)!=orders) return AZFail(error,"broker_history","native order count/allocation failed");
      for(int i=0;i<orders;i++)
      {
         ulong ticket=HistoryOrderGetTicket(i); if(ticket==0) return AZFail(error,"broker_history","native order selection failed");
         ResetLastError(); AZHistoryOrder o; o.ticket=(string)ticket; o.position_id=IntegerToString(HistoryOrderGetInteger(ticket,ORDER_POSITION_ID));
         o.symbol=HistoryOrderGetString(ticket,ORDER_SYMBOL); o.magic=IntegerToString(HistoryOrderGetInteger(ticket,ORDER_MAGIC));
         o.comment=HistoryOrderGetString(ticket,ORDER_COMMENT); o.created_server=HistoryOrderGetInteger(ticket,ORDER_TIME_SETUP);
         long type=HistoryOrderGetInteger(ticket,ORDER_TYPE),status=HistoryOrderGetInteger(ticket,ORDER_STATE);
         o.direction=type==ORDER_TYPE_BUY ? "long" : type==ORDER_TYPE_SELL ? "short" : "unsupported";
         o.status=status==ORDER_STATE_FILLED ? "filled" : status==ORDER_STATE_CANCELED ? "cancelled" : status==ORDER_STATE_REJECTED ? "rejected" : status==ORDER_STATE_EXPIRED ? "cancelled" : "pending";
         o.initial_lots=HistoryOrderGetDouble(ticket,ORDER_VOLUME_INITIAL); o.remaining_lots=HistoryOrderGetDouble(ticket,ORDER_VOLUME_CURRENT);
         o.stop=HistoryOrderGetDouble(ticket,ORDER_SL); o.target=HistoryOrderGetDouble(ticket,ORDER_TP);
         if(GetLastError()!=0) return AZFail(error,"broker_history","native order property read failed"); h.orders[i]=o;
      }
      if(!AZHistoryDigest(h,h.ledger_digest)) return AZFail(error,"broker_history_digest","native history cannot be sealed");
      history=h; return true;
   }
public:
   virtual bool History(datetime from,datetime until,AZBrokerHistory &history,AZError &error)
   {
      AZBrokerHistory empty; history=empty;
      if(!Bound(error) || !AZSnapshotValid(m_snapshot,error)) return false;
      if(until!=m_snapshot.server_epoch) return AZFail(error,"broker_history_cutoff","history must bind latest immutable native snapshot cutoff");
      AZBrokerHistory first,second,complete;
      if(!ReadHistory(from,until,first,error) || !ReadHistory(from,until,second,error) ||
         !AZHistoryExtension(m_anchor,first,second,complete,error)) return false;
      AZAccountSnapshot after; if(!Capture(after,error)) return false;
      // The inclusive server-second interval is fixed. Account, all ticket state,
      // quote identities and economics must still match the snapshot after reads.
      after.server_epoch=m_snapshot.server_epoch; after.day=m_snapshot.day; after.observed_msc=m_snapshot.observed_msc;
      string digest;
      if(!AZSnapshotDigest(after,digest) || digest!=m_snapshot.content_digest)
         return AZFail(error,"broker_history_snapshot_changed","account/tickets/quotes changed while acquiring ledger; wait");
      history=complete; error.code=""; error.message=""; return true;
   }
};
#endif

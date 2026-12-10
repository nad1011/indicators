#ifndef AZ03_SIMPLE_CASES_MQH
#define AZ03_SIMPLE_CASES_MQH
// Unconditional include closure for every guarded harness compilation.
#include "SimpleStoreCases.mqh"
#include "SimpleMarketCases.mqh"
#include "SimpleTradingCases.mqh"
#include "SimpleControllerCases.mqh"
#include "SimpleSessionCases.mqh"
bool AZSimpleBytesEqual(const uchar &a[],const uchar &b[])
{
   if(ArraySize(a)!=ArraySize(b)) return false;
   for(int i=0;i<ArraySize(a);i++) if(a[i]!=b[i]) return false;
   return true;
}
void AZSimpleInteropCases()
{
#ifdef AZ03_SIMPLE_SUITE
   CAZSimpleFile file; uchar original[],encoded[],manifest[]; string digest; AZError e;
   const string root="AZ03-Test/"+AZ03_RUN_NONCE+"/inputs/";
   AZAssert(file.Read(root+"manifest.json",manifest) && AZBinaryDigest(manifest,digest) && digest==AZ03_SIMPLE_PACK_HASH,
      "simple_python_manifest_hash_bound");
   AZBinding b; b.server="AZ03-Simple-Fixture"; b.login="10001"; b.symbol="NAS100"; b.magic="93401";
   AZSimpleProfile p; bool read=file.Read(root+"simple-profile.bin",original);
   AZAssert(read && AZSimpleProfileDecode(original,b,p,e),"simple_python_profile_decode");
   AZAssert(p.id=="fixture-profile" && p.version=="1" && p.source_id!="" && p.spec.tick_size==0.01 && ArraySize(p.clock.rows)>0 &&
      ArraySize(p.economics)>0 && p.economics[0].commission_per_lot==3.5 && p.be_policy.reserve_per_lot.value==6.5 && p.clock.id=="fixture-map","simple_python_profile_fields");
   AZAssert(AZSimpleProfileEncode(p,encoded,e) && AZSimpleBytesEqual(original,encoded),"simple_python_profile_exact_bytes");
   AZSimpleState s; read=file.Read(root+"simple-state.bin",original);
   AZAssert(read && AZSimpleStateDecode(original,b,s,e),"simple_python_state_decode");
   AZAssert(s.generation==3 && s.reconciliation_phase=="unknown" && s.startup_cutoff==1700000000 &&
      s.last_strategy_close==1699999800 && s.engine.strategy.opening.windows[1].phase==3 &&
      s.engine.strategy.opening.windows[1].count==9 && s.engine.liquidity.index==761 &&
      s.engine.ifvg.context_floor==622 && s.engine.order_block.index==761 &&
      ArraySize(s.engine.consumed_regions)==1 && s.engine.consumed_regions[0].region_id=="used-region" &&
      ArraySize(s.engine.attempts)==1 && s.engine.attempts[0].id=="fixture-attempt" &&
      ArraySize(s.engine.intents)==1 && s.engine.intents[0].id=="fixture-intent" && s.engine.intents[0].status=="unknown" &&
      ArraySize(s.requests)==1 && ArraySize(s.pending_m5)==2 && s.m5_cursor==1 && ArraySize(s.pending_h1)==1 && s.h1_cursor==0 &&
      s.current_checked_server==1700000000 && s.current_checked_utc==1699992800 &&
      s.current_expires_server==1700000300 && s.current_offset_seconds==7200 && s.utc_source_a=="fixture-a" && s.utc_source_b=="fixture-b","simple_python_state_lifecycle");
   AZAssert(ArraySize(s.requests)>0 && s.requests[0].request.symbol=="NAS100" && s.requests[0].request.magic==93401 &&
      s.requests[0].intent_id=="fixture-intent" && s.requests[0].request.action==TRADE_ACTION_DEAL &&
      s.requests[0].request.order==9223372036854775807 && s.requests[0].request.volume==0.25 &&
      s.requests[0].request.price==100.25 && s.requests[0].request.stoplimit==99.75 &&
      s.requests[0].request.sl==99 && s.requests[0].request.tp==103.0625 && s.requests[0].request.deviation==37 &&
      s.requests[0].request.type==ORDER_TYPE_BUY && s.requests[0].request.type_filling==ORDER_FILLING_FOK &&
      s.requests[0].request.type_time==ORDER_TIME_SPECIFIED && s.requests[0].request.expiration==1700003600 &&
      s.requests[0].request.comment=="fixture-intent" && s.requests[0].request.position==7654321 && s.requests[0].request.position_by==(ulong)-1,"simple_python_frozen_request_fields");
   AZAssert(AZSimpleStateEncode(s,encoded,e) && AZSimpleBytesEqual(original,encoded),"simple_python_state_exact_bytes");
#endif
}
void AZSimpleStage(const string stage)
{
   Print("AZ03_SIMPLE_STAGE ",stage);
#ifdef AZ03_SIMPLE_SUITE
   if(!MQLInfoInteger(MQL_TESTER)) return;
   int handle=FileOpen("AZ03-Test/"+AZ03_RUN_NONCE+"/simple-stage.txt",FILE_COMMON|FILE_WRITE|FILE_TXT|FILE_SHARE_READ);
   if(handle==INVALID_HANDLE) return;
   FileWriteString(handle,stage+"\r\n"); FileFlush(handle); FileClose(handle);
#endif
}
string AZSimpleCases()
{
   const int before=az_assertions,failed=az_failures;
   AZSimpleStage("before_store"); AZSimpleStoreCases(); AZSimpleStage("after_store");
   AZSimpleStage("before_market"); AZSimpleMarketCases(); AZSimpleStage("after_market");
   // Only Tester fixtures may seed fake legacy owner markers. No production home.
   string magics[]={"93101","93102","93112","93114","93115","93120","93121","93122","93123","93124"};
   for(int i=0;i<ArraySize(magics);i++) {
      AZBinding b=AZStateBinding(magics[i]); b.symbol="NAS100";
      AZError e; string home; bool seeded=false;
      if(MQLInfoInteger(MQL_TESTER) && AZStorageDirectory("AZ03-T/"+AZ03_RUN_NONCE+"/",b,home,e)) {
         int h=FileOpen(home+"owner.bin",FILE_BIN|FILE_COMMON|FILE_WRITE);
         if(h!=INVALID_HANDLE) { FileWriteInteger(h,71); FileFlush(h); FileClose(h); seeded=true; }
      }
      AZAssert(seeded,"simple_trading_fake_owner_"+magics[i]);
   }
   AZSimpleStage("before_trading"); AZSimpleTradingCases(); AZSimpleStage("after_trading");
   AZSimpleStage("before_controller"); AZSimpleControllerCases(); AZSimpleStage("after_controller");
   AZSimpleStage("before_session"); AZSimpleSessionControllerCases(); AZSimpleSessionEndpointCases();
   AZSimpleSessionRealSignalCase(); AZSimpleStage("after_session");
   AZSimpleStage("before_interop"); AZSimpleInteropCases(); AZSimpleStage("after_interop");
   return StringFormat("\"simple\":{\"assertions\":%d,\"passed\":%s}",az_assertions-before,az_failures==failed ? "true" : "false");
}
#endif

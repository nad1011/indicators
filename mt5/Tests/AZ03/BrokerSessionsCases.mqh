#ifndef AZ03_BROKER_SESSION_CASES_MQH
#define AZ03_BROKER_SESSION_CASES_MQH
#include "BrokerSessions.mqh"
// Synthetic Tester fixtures only. No production session evidence or orders.
class CAZBrokerSessionFailFile : public CAZObserveFile
{
public:
   bool fail_append;
   CAZBrokerSessionFailFile() { fail_append=false; }
   virtual bool Append(const string name,const string text)
   { if(fail_append) return false; return CAZObserveFile::Append(name,text); }
};
string AZBrokerFixtureBinding()
{ return "{\"login\":\"123\",\"magic\":\"9713\",\"server\":\"fixture-broker\",\"symbol\":\"NAS100\"}"; }
string AZBrokerFixtureMigration()
{ return "{\"commit_generation\":1,\"commit_sequence\":2,\"receipt_sha256\":\"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc\"}"; }
bool AZBrokerFixtureConfigure(CAZBrokerSessionsWriter &writer,const string dir,AZError &error,CAZObserveFile *file=NULL)
{ return writer.Configure(dir,AZBrokerFixtureBinding(),"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
   "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","cfg-1","1",AZBrokerFixtureMigration(),error,file); }
void AZBrokerFixtureWindow(AZBrokerSession &out[],const long day,const long from,const long to)
{ ArrayResize(out,1); out[0].raw_from=from; out[0].raw_to=to; AZError e;
  AZBrokerSessionCanonical(day,from,to,out[0].start_server,out[0].end_server,e); }
string AZBrokerSessionsCases()
{
   int before=az_failures; AZError error; long day=(long)D'2026.02.17 00:00',start=0,end=0;
   AZAssert(AZBrokerSessionCanonical(day,3600,7200,start,end,error) && start==day+3600 && end==day+7200,"broker_session_canonical");
   AZAssert(AZBrokerSessionCanonical(day,82800,3600,start,end,error) && end==day+90000,"broker_session_overnight");
   AZAssert(AZBrokerSessionCanonical(day,0,86400,start,end,error) && end==day+86400,"broker_session_full_day");
   AZAssert(!AZBrokerSessionCanonical(day,-1,0,start,end,error),"broker_session_negative_raw_refused");
   AZAssert(!AZBrokerSessionCanonical(day+60,0,3600,start,end,error),"broker_session_non_midnight_refused");
   long midnight=0; int weekday=-1; string date="";
   AZAssert(AZBrokerServerDay(day+3600,midnight,weekday,date,error) && midnight==day && weekday==2 && date=="2026-02-17","broker_server_day_roundtrip");
   AZBrokerSession parsed[],trade[],quote[],empty[];
   AZAssert(AZBrokerSessionsParse("{\"trade_sessions\":[]}","trade_sessions",parsed,error) && ArraySize(parsed)==0,"broker_session_empty_array");
   AZAssert(!AZBrokerSessionsParse("{\"trade_sessions\":[{}]}","trade_sessions",parsed,error),"broker_session_missing_fields");
   AZAssert(!AZBrokerSessionCollect("AZ03-ABSENT-"+AZ03_RUN_NONCE,2,day,trade,quote,error),"broker_session_unknown_symbol_refused");
   // Bootstrap provisions these custom-symbol API windows in the private demo.
   AZAssert(AZBrokerSessionCollect(_Symbol,1,day,trade,quote,error) && ArraySize(trade)==1 && ArraySize(quote)==1 && trade[0].end_server==day+86400,"broker_session_actual_api_equal_endpoints");
   AZAssert(!AZBrokerSessionCollect(_Symbol,3,day,trade,quote,error),"broker_session_ninth_window_refused");
   string root="AZ03-Test/"+AZ03_RUN_NONCE+"/broker-sessions-fixture/";
   CAZBrokerSessionsWriter writer; CAZBrokerSessionFailFile file;
   AZAssert(!writer.BeginDay(day,error),"broker_session_unconfigured_refused");
   AZAssert(AZBrokerFixtureConfigure(writer,root,error,GetPointer(file)),"broker_session_configure");
   AZAssert(!writer.NoteTick(day,error),"broker_session_tick_before_day_refused");
   AZAssert(!writer.BeginDay(day+60,error),"broker_session_shifted_day_refused");
   AZAssert(writer.BeginDay(day,error),"broker_session_begin_day");
   AZAssert(!writer.BeginDay(day+86400,error),"broker_session_cannot_replace_active_day");
   AZAssert(!writer.NoteTick(day-1,error) && !writer.NoteTick(day+86400,error),"broker_session_outside_ticks_refused");
   AZBrokerFixtureWindow(trade,day,3600,79200); AZBrokerFixtureWindow(quote,day,0,86399);
   AZAssert(writer.NoteTick(day+3600,error) && writer.NoteTick(day+79200,error),"broker_session_ticks");
   AZAssert(!writer.NoteTick(day+72000,error),"broker_session_backward_tick_refused");
   AZAssert(!writer.AppendDay(day,2,"2026-02-17",trade,quote,day+80000,"proof","map",day+80600,error),"broker_session_early_finalize_refused");
   AZAssert(!writer.AppendDay(day,2,"2026-02-17",trade,quote,day+90000,"proof","map",day+90000,error),"broker_session_expired_clock_refused");
   AZAssert(writer.AppendDay(day,2,"2026-02-17",trade,quote,day+90000,"proof","map",day+90600,error) && writer.Sequence()==1,"broker_session_first_publish");
   CAZBrokerSessionsWriter recovered;
   AZAssert(AZBrokerFixtureConfigure(recovered,root,error) && recovered.Recover(error) && recovered.DayCount()==1,"broker_session_recover_native_bytes");
   AZAssert(!recovered.BeginDay(day,error),"broker_session_duplicate_day_refused");
   long next=day+86400;
   AZBrokerFixtureWindow(trade,next,3600,79200); AZBrokerFixtureWindow(quote,next,0,86399);
   AZAssert(recovered.BeginDay(next,error) && recovered.NoteTick(next+3600,error) && recovered.NoteTick(next+79200,error) &&
      recovered.AppendDay(next,3,"2026-02-18",trade,quote,next+90000,"proof","map",next+90600,error),"broker_session_second_day");
   // Session-less days must survive the native empty-array parser on restart.
   next+=86400;
   AZAssert(recovered.BeginDay(next,error) && recovered.AppendDay(next,4,"2026-02-19",empty,empty,next+90000,"proof","map",next+90600,error),"broker_session_empty_day_publish");
   CAZBrokerSessionsWriter empty_recovered;
   AZAssert(AZBrokerFixtureConfigure(empty_recovered,root,error) && empty_recovered.Recover(error) && empty_recovered.Sequence()==3,"broker_session_empty_day_recovery");
   string raw; CAZObserveFile native;
   AZAssert(native.Read(root+"records.jsonl",raw) && StringFind(raw,"\"tick_first_server\":null")>=0,"broker_session_empty_day_null_ticks");
   string other=root+"mismatch/"; FolderCreate(other,FILE_COMMON);
   FileCopy(root+"manifest.json",FILE_COMMON,other+"manifest.json",FILE_COMMON);
   FileCopy(root+"manifest.commit.json",FILE_COMMON,other+"manifest.commit.json",FILE_COMMON);
   FileCopy(root+"records.jsonl",FILE_COMMON,other+"records.jsonl",FILE_COMMON);
   CAZBrokerSessionsWriter wrong;
   AZAssert(wrong.Configure(other,AZBrokerFixtureBinding(),"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
      "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","cfg-1","1",AZBrokerFixtureMigration(),error) && !wrong.Recover(error),"broker_session_binding_mismatch_refused");
   string failed=root+"failed/"; CAZBrokerSessionsWriter broken;
   AZAssert(AZBrokerFixtureConfigure(broken,failed,error,GetPointer(file)) && broken.BeginDay(day,error),"broker_session_failed_writer_configure");
   file.fail_append=true;
   AZAssert(!broken.AppendDay(day,2,"2026-02-17",empty,empty,day+90000,"proof","map",day+90600,error),"broker_session_uncertain_append_refused");
   AZAssert(!broken.BeginDay(day+86400,error),"broker_session_failed_writer_stays_blocked");
   // Preserve successful collection; corruption test uses its own copy.
   native.Write(other+"manifest.json","");
   CAZBrokerSessionsWriter corrupt;
   AZAssert(AZBrokerFixtureConfigure(corrupt,other,error) && !corrupt.Recover(error),"broker_session_corrupt_manifest_refused");
   return "\"broker_sessions_writer\":{\"synthetic_fixture\":true,\"retained\":\"broker-sessions-fixture\",\"passed\":"+(az_failures==before ? "true" : "false")+"}";
}
#endif

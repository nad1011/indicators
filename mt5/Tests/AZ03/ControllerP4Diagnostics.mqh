#ifndef AZ03_CONTROLLER_P4_DIAG_MQH
#define AZ03_CONTROLLER_P4_DIAG_MQH
// ROUND18 Item 4 (P4 diagnostics). Diagnostic-only helpers: Print, never
// AZAssert, so they add zero native assertions and leave suites.json
// unchanged. They wrap the REAL calls at the call site; they never stub
// Load, never mock the service, and never send anything to production.
// The fixture brokers are the existing fake brokers, so the SLTP counts
// below are counts of attempted sends inside the test harness, recorded
// only, never executed against a production account.
//
// SECRET HYGIENE: no helper prints a path, an account number, a binding
// value, a nonce, a credential, or any file content. The service.bin
// probe prints only presence and byte size (FileSize, no read of the
// payload) plus the relative directory LENGTH (an integer), never the
// directory string itself. Tickets printed by the state line are the
// fixture literals from the management case (3000/3002), not real
// account tickets.
// TIMING: elapsed time is measured with GetTickCount64 (real monotonic
// milliseconds) and GetMicrosecondCount. Strategy Tester Sleep advances
// VIRTUAL time, so no Sleep is used anywhere here and no elapsed figure
// is taken from TimeCurrent/server_epoch, which are simulated in the
// Tester. GetTickCount64 start/end values are printed so a gap can be
// placed against the agent/terminal log timestamps even if the log
// itself is flushed late (process stall vs log-flush discrimination).
// This file must be included AFTER Controller.mqh (as ControllerCases
// does), because it uses AZHealth/AZState from that include chain.
void AZP4DiagServiceBin(const string tag,const string dir)
{
   string path=dir+"service.bin";
   bool exists=FileIsExist(path,FILE_COMMON);
   long size=-1;
   int h=FileOpen(path,FILE_BIN|FILE_COMMON|FILE_READ|FILE_SHARE_READ);
   if(h!=INVALID_HANDLE) { size=(long)FileSize(h); FileClose(h); }
   Print("p4 servicebin tag=",tag," exists=",exists," size=",size," dir_len=",StringLen(dir));
}
void AZP4DiagElapsed(const string tag,const ulong mono0,const ulong mono1,const ulong micro0,const ulong micro1)
{
   Print("p4 elapsed tag=",tag," mono_start=",mono0," mono_end=",mono1," mono_ms=",mono1-mono0," micro_ms=",(micro1-micro0)/1000.0);
}
string AZP4DiagHealthLine(const AZHealth &health)
{
   string line="ready="+(health.ready ? "true" : "false")+" reason="+health.reason+" callback_ms="+DoubleToString(health.callback_ms,6)+" mode="+health.effective_mode+" server_epoch="+IntegerToString(health.server_epoch)+" components=[";
   for(int i=0;i<ArraySize(health.components);i++)
   {
      if(i>0) line+=";";
      line+=health.components[i].name+"="+health.components[i].status+"/"+health.components[i].reason;
   }
   return line+"]";
}
string AZP4DiagStateLine(const AZState &state)
{
   string line="journal_seq="+IntegerToString(state.journal.sequence)+" strategy_configured="+(state.strategy.configured ? "true" : "false")+" last_strategy_close="+IntegerToString(state.controller.last_strategy_close)+" service_seq="+IntegerToString(state.controller.service_sequence)+" pending_m5="+IntegerToString(ArraySize(state.controller.pending_m5))+" feed_last_close="+(ArraySize(state.feed.m5)>0 ? IntegerToString(state.feed.m5[ArraySize(state.feed.m5)-1].server_close) : "none")+" positions=[";
   for(int i=0;i<ArraySize(state.positions);i++)
   {
      if(i>0) line+=";";
      line+=state.positions[i].ticket+":stop="+DoubleToString(state.positions[i].current_stop,6)+"/init="+DoubleToString(state.positions[i].initial_stop,6)+"/atr="+DoubleToString(state.positions[i].original_atr,6);
   }
   line+="] manual=[";
   for(int i=0;i<ArraySize(state.manual);i++)
   {
      if(i>0) line+=";";
      line+=state.manual[i].status+":target="+DoubleToString(state.manual[i].consent.target,6)+"/atr="+DoubleToString(state.manual[i].consent.original_atr,6);
   }
   return line+"]";
}
#endif

#property strict
#property version "1.00"
// No broker adapter, network, DLL imports, account transactions or order APIs.
#include "RunBinding.mqh"
#include "Assert.mqh"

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
   const string filename = binding + "native_summary.json";
   int handle = FileOpen(filename, FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON, 0, CP_UTF8);
   if(handle == INVALID_HANDLE)
   {
      Print("AZ03 summary write failed: ", GetLastError());
      return INIT_FAILED;
   }
   FileWriteString(handle, StringFormat(
      "{\"nonce\":\"%s\",\"binding\":\"%s\",\"failed\":%d,\"case_count\":%d,"
      "\"execution_context\":\"tester\",\"cases\":{\"actual_native_version\":%d}}",
      AZ03_RUN_NONCE, binding, az_failures, az_assertions, actual_native_version));
   FileFlush(handle);
   FileClose(handle);
   Print("AZ03 NATIVE COMPLETE nonce=", AZ03_RUN_NONCE, " failed=", az_failures);
   TesterStop();
   return INIT_SUCCEEDED;
}
void OnTick() {}

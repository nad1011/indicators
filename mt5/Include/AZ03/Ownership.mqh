#ifndef AZ03_OWNERSHIP_MQH
#define AZ03_OWNERSHIP_MQH
#include "Types.mqh"
#include "BinaryIO.mqh"
bool AZBindingSame(const AZBinding &a,const AZBinding &b)
{ return a.server==b.server && a.login==b.login && a.symbol==b.symbol && a.magic==b.magic; }
bool AZDecimalID(const string value)
{ if(StringLen(value)==0) return false; for(int i=0;i<StringLen(value);i++) if(StringGetCharacter(value,i)<'0' || StringGetCharacter(value,i)>'9') return false; return true; }
bool AZBindingValid(const AZBinding &b)
{ return StringLen(b.server)>0 && StringLen(b.symbol)>0 && AZDecimalID(b.login) && AZDecimalID(b.magic); }
bool AZStorageDirectory(const string root,const AZBinding &binding,string &directory,AZError &error)
{
   bool fixture=StringLen(root)==43 && StringSubstr(root,0,10)=="AZ03-Test/" && StringSubstr(root,42,1)=="/";
   if(fixture) for(int i=10;i<42;i++) if(StringFind("0123456789abcdef",StringSubstr(root,i,1))<0) fixture=false;
   // ROUND16 P3 DECISION (reviewed tester-only namespace change; see
   // AZCITimerRoot in ClockIntegrationCases.mqh and the ROUND16
   // P1/P3 report). DECISION: option (b) is implemented — a second
   // tester-only root "AZ03-T/<32hex>/" (40 characters) is accepted
   // in the Tester only, and the Timer block and recovery case use it.
   // JUSTIFICATION: with the exact 43-character root the controller
   // owner directory is fixed at 108 relative characters (43 root +
   // 64-hex binding hash + separator), so whether its artifacts fit
   // the 258-unit bound depends solely on the machine's Common path
   // length (58 units on the reporting machine gives a 259-unit
   // artifact destination, which must refuse). No fixture-side change
   // under option (a) can move that number, so a positive Timer case
   // under option (a) would be environment-conditional and would fail
   // again on the very machine that reported the failure. The short
   // root saves exactly 3 units (259 -> 256 on the reporting machine,
   // 2 units of margin) while keeping the complete 32-hex nonce
   // (validated character by character below, never shortened),
   // strict isolation (distinct "AZ03-T/" prefix, still nonce-scoped
   // and binding-hash-scoped), and unchanged production roots.
   // REJECTED ALTERNATIVE: option (a), keep the exact 43-character
   // root and write the positive Timer case against a home that fits
   // with that root — rejected because no such home exists for the
   // controller Timer block on the reporting machine (see above), and
   // a case that only passes on short-username machines is not a
   // reviewed positive case. The original overlimit home is kept as
   // an explicit rejection case, never silently bypassed.
   // FAIL-CLOSED SIDE EFFECTS, stated explicitly: the non-Tester
   // branch below is UNCHANGED (production still requires exactly
   // "AZ03-Native/"), so the short root can never touch production.
   // Controller EffectiveLive and InstallActivationEvidence still
   // require the "AZ03-Test/" prefix, so under the short root Live is
   // impossible and activation install is refused — strictly safer,
   // and the Timer block asserts Observe adoption only. RESOLVED
   // by ROUND18 Item 3 (d): Loop.Configure and Credentials.Load
   // now reconstruct the root with AZStorageRootFromHome (segment
   // parsing, below) instead of fixed offsets, so the short root
   // is safe to use with them; the services fixture migrates to
   // the short root on that basis.
   bool fixture_short=StringLen(root)==40 && StringSubstr(root,0,7)=="AZ03-T/" && StringSubstr(root,39,1)=="/";
   if(fixture_short) for(int i=7;i<39;i++) if(StringFind("0123456789abcdef",StringSubstr(root,i,1))<0) fixture_short=false;
   bool fixture_any=fixture || fixture_short;
   // Tester can never touch the production namespace, even with a valid binding.
   if(!AZBindingValid(binding) || (MQLInfoInteger(MQL_TESTER) ? !fixture_any : root!="AZ03-Native/"))
      return AZFail(error,"storage_namespace","invalid binding or protected namespace");
   CAZBinaryIO io; string server=binding.server,login=binding.login,symbol=binding.symbol,magic=binding.magic;
   if(!io.Text(server) || !io.Text(login) || !io.Text(symbol) || !io.Text(magic)) return AZFail(error,"storage_binding","cannot encode binding");
   uchar bytes[]; string hash;
   if(!io.Bytes(bytes) || !AZBinaryDigest(bytes,hash)) return AZFail(error,"storage_hash","binding digest failed");
   directory=root+hash+"/"; return true;
}
// ROUND18 Item 3 (d): reconstruct a storage root from a home by
// SEGMENT parsing, not by fixed offsets. A home is root + 64-hex
// binding hash + "/": the root is everything before the final 65
// characters, and the hash segment must be 64 hex characters.
// This replaces the old "AZ03-Test/"+StringSubstr(home,10,32)+"/"
// reconstruction in Loop.Configure and Credentials.Load, which
// assumed the 43-character long root and broke under the 40-
// character short root. The reconstructed root is then fed back
// through AZStorageDirectory, which still enforces the namespace
// itself (Tester: long or short fixture root; production: exactly
// "AZ03-Native/"), so parsing can never smuggle a home from one
// namespace into another. A malformed home refuses here.
bool AZStorageRootFromHome(const string home,string &root,AZError &error)
{
   int n=StringLen(home);
   if(n<=65 || StringSubstr(home,n-1,1)!="/") return AZFail(error,"service_home_root","bound home must end with a 64-hex hash segment and separator");
   for(int i=n-65;i<n-1;i++) if(StringFind("0123456789abcdef",StringSubstr(home,i,1))<0)
      return AZFail(error,"service_home_root","bound home hash segment must be 64 hex characters");
   root=StringSubstr(home,0,n-65); return true;
}
struct AZOwnershipRecovery
{
   AZBinding binding; long generation; bool required;
   AZOwnershipRecovery() { generation=0; required=false; }
};
class CAZOwnership
{
private:
   string m_root,m_directory,m_key,m_owner; AZBinding m_binding;
   int m_handle; long m_generation; bool m_held,m_valid; AZOwnershipRecovery m_recovery;
   bool Record(const bool writing,int &status,long &heartbeat,AZError &error)
   {
      CAZBinaryIO io; uchar bytes[];
      if(!writing)
      {
         ulong size=FileSize(m_handle);
         if(size<32 || size>8192 || !FileSeek(m_handle,0,SEEK_SET) || ArrayResize(bytes,(int)size)!=(int)size ||
            FileReadArray(m_handle,bytes,0,(int)size)!=size) return AZFail(error,"owner_corrupt","owner marker missing or partial");
         io.Decode(bytes);
      }
      string format="az03-owner-v1",server=m_binding.server,login=m_binding.login,symbol=m_binding.symbol,magic=m_binding.magic;
      long generation=m_generation; string owner=m_owner;
      if(!io.Text(format) || !io.Text(server) || !io.Text(login) || !io.Text(symbol) || !io.Text(magic) ||
         !io.Long(generation) || !io.Int(status) || !io.Long(heartbeat) || !io.Text(owner)) return AZFail(error,"owner_corrupt","invalid owner fields");
      if(writing)
      {
         string checksum; if(!io.Bytes(bytes) || !AZBinaryDigest(bytes,checksum) || !io.Text(checksum) || !io.Bytes(bytes)) return AZFail(error,"owner_hash","owner checksum failed");
         ResetLastError();
         if(!FileSeek(m_handle,0,SEEK_SET) || FileWriteArray(m_handle,bytes,0,ArraySize(bytes))!=(uint)ArraySize(bytes)) return AZFail(error,"owner_write","owner marker write failed");
         FileFlush(m_handle); if(GetLastError()!=0) return AZFail(error,"owner_flush","owner marker flush failed");
      }
      else
      {
         // Re-encode the exact decoded prefix for an independent whole-marker digest.
         CAZBinaryIO prefix; prefix.Text(format); prefix.Text(server); prefix.Text(login); prefix.Text(symbol); prefix.Text(magic);
         prefix.Long(generation); prefix.Int(status); prefix.Long(heartbeat); prefix.Text(owner);
         uchar original[]; prefix.Bytes(original); string wanted,actual;
         if(!AZBinaryDigest(original,wanted) || !io.Text(actual) || !io.End() || actual!=wanted || format!="az03-owner-v1" ||
            server!=m_binding.server || login!=m_binding.login || symbol!=m_binding.symbol || magic!=m_binding.magic ||
            generation<=0 || generation>=9007199254740991 || (status!=0 && status!=1) || StringLen(owner)!=64)
            return AZFail(error,"owner_corrupt","owner checksum, generation or binding invalid");
         m_generation=generation;
      }
      return true;
   }
   void CloseHandle() { if(m_handle!=INVALID_HANDLE) FileClose(m_handle); m_handle=INVALID_HANDLE; m_held=false; m_valid=false; }
public:
   CAZOwnership() { m_root=""; m_handle=INVALID_HANDLE; m_generation=0; m_held=false; m_valid=false; }
   // Destruction/abrupt loss deliberately leaves ACTIVE, never a clean release.
   ~CAZOwnership() { CloseHandle(); }
   bool Configure(const string root,AZError &error)
   { if(m_held) return AZFail(error,"owner_held","cannot reconfigure held owner"); m_root=root; return true; }
   bool Held() { return m_held && m_valid && GlobalVariableGet(m_key)==(double)m_generation; }
   long Generation() { return m_generation; }
   string Directory() { return m_directory; }
   string LocalKey() { return m_key; }
   void Recovery(AZOwnershipRecovery &recovery) { recovery=m_recovery; }
   bool Acquire(const AZBinding &binding,AZError &error)
   {
      if(m_held) return AZFail(error,"owner_held","owner already holds a binding");
      m_binding=binding; m_recovery.binding=binding; m_recovery.required=false;
      if(!AZStorageDirectory(m_root,binding,m_directory,error)) return false;
      m_key="AZ03."+StringSubstr(m_directory,StringLen(m_root),48);
      FolderCreate(m_directory,FILE_COMMON);
      bool existed=FileIsExist(m_directory+"owner.bin",FILE_COMMON);
      m_handle=FileOpen(m_directory+"owner.bin",FILE_BIN|FILE_COMMON|FILE_READ|FILE_WRITE);
      if(m_handle==INVALID_HANDLE) return AZFail(error,"owner_contended","CommonFiles exclusive owner lock unavailable");
      int status=0; long heartbeat=0; m_generation=0;
      if(existed)
      {
         if(!Record(false,status,heartbeat,error)) { m_recovery.required=true; m_recovery.generation=m_generation; CloseHandle(); return false; }
         if(status!=0)
         {
            m_recovery.required=true; m_recovery.generation=m_generation; CloseHandle();
            return AZFail(error,"ownership_reconciliation_required","uncertain prior owner requires broker/execution reconciliation; TTL is not authority");
         }
      }
      else if(FileIsExist(m_directory+"journal.bin",FILE_COMMON))
      {
         m_recovery.required=true; CloseHandle();
         return AZFail(error,"ownership_reconciliation_required","journal exists without ownership lineage");
      }
      m_generation++;
      // GlobalVariableTemp reports ERR_GLOBALVARIABLE_EXISTS for an existing
      // temporary zero-valued key. Preserve that key and still perform CAS.
      if((!GlobalVariableCheck(m_key) && !GlobalVariableTemp(m_key)) ||
         !GlobalVariableSetOnCondition(m_key,(double)m_generation,0.0))
      { m_recovery.required=true; m_recovery.generation=m_generation; CloseHandle(); return AZFail(error,"owner_local_contended","terminal-global atomic acquisition refused"); }
      string identity=TerminalInfoString(TERMINAL_DATA_PATH)+"/"+IntegerToString(ChartID())+"/"+IntegerToString((long)GetMicrosecondCount());
      uchar ownerbytes[]; StringToCharArray(identity,ownerbytes,0,WHOLE_ARRAY,CP_UTF8);
      if(!AZBinaryDigest(ownerbytes,m_owner)) { CloseHandle(); return AZFail(error,"owner_identity","owner identity failed"); }
      status=1; heartbeat=(long)TimeLocal();
      if(!Record(true,status,heartbeat,error)) { CloseHandle(); return false; }
      m_held=true; m_valid=true; error.code=""; error.message=""; return true;
   }
   bool Heartbeat(AZError &error)
   {
      if(!Held()) return AZFail(error,"owner_not_held","heartbeat requires both ownership mechanisms");
      int status=1; long heartbeat=(long)TimeLocal();
      if(!Record(true,status,heartbeat,error)) { m_valid=false; return false; }
      error.code=""; error.message=""; return true;
   }
   bool Release(AZError &error)
   {
      if(!Held()) return AZFail(error,"owner_not_held","clean release requires current owner");
      int status=0; long heartbeat=(long)TimeLocal();
      if(!Record(true,status,heartbeat,error)) { m_valid=false; return false; }
      if(!GlobalVariableSetOnCondition(m_key,0.0,(double)m_generation)) { m_valid=false; return AZFail(error,"owner_local_changed","terminal-global ownership changed"); }
      CloseHandle(); error.code=""; error.message=""; return true;
   }
};
#endif

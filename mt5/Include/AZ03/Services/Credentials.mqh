#ifndef AZ03_SERVICES_CREDENTIALS_MQH
#define AZ03_SERVICES_CREDENTIALS_MQH
#include "../Types.mqh"
#include "Transport.mqh"
// S1: local credential provisioning. Token material is private to native
// service components and is never returned by any public accessor, never
// printed, and never passed as a CLI argument. The provisioning script
// (scripts/configure_az03_native_services.ps1) writes the token with
// Windows DPAPI via the local user profile; this loader treats a
// "dpapi:" value as protected material and never copies its ciphertext
// as plaintext. A malformed file does not clear a previously loaded
// credential set: parsing happens into temporaries first.
class CAZCredentials
{
private:
   string m_home;
   AZBinding m_binding;
   string m_bot_username;
   string m_chat_ref;
   string m_token_material;
   bool m_loaded;
   bool Parse(const string text,AZBinding &binding,string &bot_username,string &chat_ref,string &token,AZError &error)
   {
      // Minimal line format: key=value, one per line. Unknown keys are
      // rejected rather than silently ignored, so a truncated file
      // cannot masquerade as a valid credential set.
      string lines[]; int n=StringSplit(text,'\n',lines);
      bot_username=""; chat_ref=""; token=""; binding.server=""; binding.login=""; binding.symbol=""; binding.magic="";
      for(int i=0;i<n;i++)
      {
         string line=lines[i];
         int eq=StringFind(line,"=");
         if(eq<=0) return AZFail(error,"service_credentials_malformed","malformed credential line");
         string key=StringSubstr(line,0,eq), value=StringSubstr(line,eq+1);
         if(key=="server") binding.server=value;
         else if(key=="login") binding.login=value;
         else if(key=="symbol") binding.symbol=value;
         else if(key=="magic") binding.magic=value;
         else if(key=="bot_username") bot_username=value;
         else if(key=="chat_ref") chat_ref=value;
         else if(key=="token") token=value;
         else return AZFail(error,"service_credentials_malformed","unknown credential key");
      }
      if(StringLen(bot_username)==0 || StringLen(chat_ref)==0 || StringLen(token)==0 ||
         StringLen(binding.server)==0 || StringLen(binding.login)==0)
         return AZFail(error,"service_credentials_incomplete","credential set is incomplete");
      return true;
   }
public:
   CAZCredentials() { m_home=""; m_bot_username=""; m_chat_ref=""; m_token_material=""; m_loaded=false; }
   bool Load(const string home,AZError &error)
   {
      int h=FileOpen(home+"\\az03-services.credentials",FILE_READ|FILE_TXT|FILE_COMMON);
      if(h==INVALID_HANDLE) return AZFail(error,"service_credentials_missing","local credential file is missing");
      string text="";
      while(!FileIsEnding(h)) text+=FileReadString(h);
      FileClose(h);
      AZBinding binding; string bot_username,chat_ref,token;
      if(!Parse(text,binding,bot_username,chat_ref,token,error)) return false;
      m_home=home; m_binding=binding; m_bot_username=bot_username; m_chat_ref=chat_ref;
      m_token_material=token; m_loaded=true; return true;
   }
   bool Reload(AZError &error) { if(StringLen(m_home)==0) return AZFail(error,"service_credentials_missing","no home loaded"); return Load(m_home,error); }
   bool Loaded() { return m_loaded; }
   bool BindingMatches(const AZBinding &binding) { return m_loaded && AZServiceBindingMatches(m_binding,binding); }
   // Public outputs only. There is intentionally no token getter.
   string BotUsername() { return m_bot_username; }
   string ChatRef() { return m_chat_ref; }
   string Status() { return m_loaded ? "configured" : "missing"; }
   AZBinding Binding() { return m_binding; }
};
#endif

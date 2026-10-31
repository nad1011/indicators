#ifndef AZ03_SERVICES_CREDENTIALS_MQH
#define AZ03_SERVICES_CREDENTIALS_MQH
#include "../Ownership.mqh"
#include "Transport.mqh"
// Local owner-only ACL plaintext. No DLL/DPAPI dependency; no token getter.
// S2 receives only RequestTelegram(), never the secret endpoint.
class CAZCredentials
{
private:
   string m_home,m_bot_username,m_chat_ref,m_token;
   AZBinding m_binding; bool m_bound,m_loaded;
   bool Parse(const string text,AZBinding &binding,string &bot,string &chat,string &token,AZError &error)
   {
      string lines[]; int n=StringSplit(text,'\n',lines),seen=0;
      for(int i=0;i<n;i++)
      {
         string line=lines[i]; int len=StringLen(line);
         if(len>0 && StringSubstr(line,len-1)=="\r") line=StringSubstr(line,0,len-1);
         if(StringLen(line)==0 && i==n-1) continue;
         int eq=StringFind(line,"=");
         if(eq<=0) return AZFail(error,"service_credentials_malformed","malformed credential line");
         string key=StringSubstr(line,0,eq),value=StringSubstr(line,eq+1); int bit=0;
         if(key=="server") { bit=1; binding.server=value; }
         else if(key=="login") { bit=2; binding.login=value; }
         else if(key=="symbol") { bit=4; binding.symbol=value; }
         else if(key=="magic") { bit=8; binding.magic=value; }
         else if(key=="bot_username") { bit=16; bot=value; }
         else if(key=="chat_ref") { bit=32; chat=value; }
         else if(key=="token") { bit=64; token=value; }
         else return AZFail(error,"service_credentials_malformed","unknown credential key");
         if((seen&bit)!=0 || StringLen(value)==0) return AZFail(error,"service_credentials_malformed","duplicate or empty credential field");
         seen|=bit;
         for(int j=0;j<StringLen(value);j++)
            if(StringGetCharacter(value,j)<32) return AZFail(error,"service_credentials_malformed","control character in credential field");
      }
      if(seen!=127 || !AZBindingValid(binding)) return AZFail(error,"service_credentials_incomplete","complete credential binding required");
      int colon=StringFind(token,":");
      if(colon<=0 || !AZDecimalID(StringSubstr(token,0,colon)) || colon>=StringLen(token)-1)
         return AZFail(error,"service_credentials_token","native plaintext token required; reprovision protected credentials locally");
      for(int i=colon+1;i<StringLen(token);i++)
         if(StringFind("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-",StringSubstr(token,i,1))<0)
            return AZFail(error,"service_credentials_token","invalid native token encoding");
      return true;
   }
public:
   CAZCredentials() { m_home=""; m_bot_username=""; m_chat_ref=""; m_token=""; m_bound=false; m_loaded=false; }
   virtual bool Configure(const AZBinding &binding,AZError &error)
   {
      if(!AZBindingValid(binding)) return AZFail(error,"service_credentials_binding","valid expected binding required");
      if(m_bound && !AZServiceBindingMatches(binding,m_binding)) return AZFail(error,"service_credentials_binding","credential instance cannot change binding");
      m_binding=binding; m_bound=true; return true;
   }
   virtual bool Load(const string home,AZError &error)
   {
      if(!m_bound) return AZFail(error,"service_credentials_binding","expected binding must be configured first");
      // ROUND18 Item 3 (d): segment-parsed root (see
      // AZStorageRootFromHome in Ownership.mqh): long fixture,
      // short fixture, and production roots alike; the namespace
      // is still enforced by AZStorageDirectory below.
      string root="",directory;
      if(!AZStorageRootFromHome(home,root,error)) return AZFail(error,"service_credentials_home","exact bound Common Files directory required");
      if(!AZStorageDirectory(root,m_binding,directory,error) || home!=directory)
         return AZFail(error,"service_credentials_home","exact bound Common Files directory required");
      int h=FileOpen(home+"az03-services.credentials",FILE_READ|FILE_BIN|FILE_COMMON);
      if(h==INVALID_HANDLE) return AZFail(error,"service_credentials_missing","local credential file unavailable");
      ulong size=FileSize(h); uchar bytes[]; bool ok=size>0 && size<=16384;
      if(ok) { ArrayResize(bytes,(int)size); ok=FileReadArray(h,bytes,0,(int)size)==size; }
      FileClose(h);
      if(!ok) return AZFail(error,"service_credentials_malformed","bounded complete credential file required");
      int start=ArraySize(bytes)>=3 && bytes[0]==239 && bytes[1]==187 && bytes[2]==191 ? 3 : 0;
      string text=CharArrayToString(bytes,start,ArraySize(bytes)-start,CP_UTF8);
      uchar check[]; int count=StringToCharArray(text,check,0,WHOLE_ARRAY,CP_UTF8)-1;
      if(count!=ArraySize(bytes)-start) return AZFail(error,"service_credentials_malformed","valid UTF8 required");
      for(int i=0;i<count;i++) if(check[i]!=bytes[i+start]) return AZFail(error,"service_credentials_malformed","exact UTF8 required");
      AZBinding binding; string bot,chat,token;
      if(!Parse(text,binding,bot,chat,token,error)) return false;
      if(!AZServiceBindingMatches(binding,m_binding)) return AZFail(error,"service_credentials_binding","credential binding differs from configured service");
      m_home=home; m_bot_username=bot; m_chat_ref=chat; m_token=token; m_loaded=true; return true;
   }
   virtual bool Reload(AZError &error) { if(!m_loaded) return AZFail(error,"service_credentials_missing","no home loaded"); return Load(m_home,error); }
   bool RequestTelegram(IAZHttp *http,const uchar &body[],AZHttpReply &reply,AZError &error)
   {
      if(!m_loaded || CheckPointer(http)==POINTER_INVALID) return AZFail(error,"service_credentials_missing","configured credentials and transport required");
      AZError private_error;
      bool ok=http.Request("POST","https://api.telegram.org/bot"+m_token+"/sendMessage",body,3000,reply,private_error);
      if(!ok) { AZHttpReply empty; reply=empty; return AZFail(error,"service_http_failure","Telegram request failed; remote acceptance unknown"); }
      // Remote diagnostics may echo request paths. They are not public telemetry.
      StringReplace(reply.body,m_token,"[REDACTED]"); StringReplace(reply.headers,m_token,"[REDACTED]"); return true;
   }
   bool Loaded() { return m_loaded; }
   bool BindingMatches(const AZBinding &binding) { return m_loaded && AZServiceBindingMatches(m_binding,binding); }
   string BotUsername() { return m_bot_username; }
   string ChatRef() { return m_chat_ref; }
   string Status() { return m_loaded ? "configured" : "missing"; }
};
#endif

#ifndef AZ03_SERVICES_TRANSPORT_MQH
#define AZ03_SERVICES_TRANSPORT_MQH
#include "../Types.mqh"
// S1: native service transport. No trading EA includes this file, and no
// WebRequest call exists in the trading EA. The production transport can
// only be constructed outside harness mode with an explicit opt-in, so
// test fixtures cannot accidentally perform real network calls.
struct AZHttpReply
{
   int status;
   string headers;
   string body;
   long start_msc;
   long end_msc;
   AZHttpReply() { status=0; headers=""; body=""; start_msc=0; end_msc=0; }
};
class IAZHttp
{
public:
   virtual bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error)=0;
};
// Redact a Telegram bot token from an endpoint/error string. The token
// segment after "/bot" up to the next "/" is replaced, never logged.
string AZServiceRedactEndpoint(const string endpoint)
{
   int bot=StringFind(endpoint,"/bot");
   if(bot<0) return endpoint;
   int slash=StringFind(endpoint,"/",bot+4);
   if(slash<0) return StringSubstr(endpoint,0,bot+4)+"[REDACTED]";
   return StringSubstr(endpoint,0,bot+4)+"[REDACTED]"+StringSubstr(endpoint,slash);
}
class CAZWebRequest : public IAZHttp
{
private:
   bool m_allow_production;
   string m_allowlist_host;
public:
   CAZWebRequest() { m_allow_production=false; m_allowlist_host=""; }
   // Explicit opt-in only. In Tester/harness mode without the opt-in,
   // every request is refused before any network call.
   bool Configure(const bool allow_production,const string allowlist_host,AZError &error)
   {
      if(StringLen(allowlist_host)==0) return AZFail(error,"service_transport_config","allowlist host required");
      m_allow_production=allow_production; m_allowlist_host=allowlist_host; return true;
   }
   bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error) override
   {
      if(MQLInfoInteger(MQL_TESTER) && !m_allow_production)
         return AZFail(error,"service_harness_production_blocked","production transport is not available in harness mode");
      if(StringFind(endpoint,m_allowlist_host)<0)
         return AZFail(error,"service_transport_allowlist","endpoint is outside the MT5 URL allowlist: "+AZServiceRedactEndpoint(endpoint));
      int effective_timeout=timeout_ms>3000 ? 3000 : timeout_ms;
      if(effective_timeout<=0) effective_timeout=3000;
      string headers="Content-Type: application/json\r\n";
      char result[]; string result_headers="";
      reply.start_msc=(long)GetTickCount64();
      ResetLastError();
      int code=WebRequest(method,endpoint,headers,effective_timeout,body,result,result_headers);
      reply.end_msc=(long)GetTickCount64();
      if(code==-1)
         return AZFail(error,"service_http_failure","request failed at "+AZServiceRedactEndpoint(endpoint));
      reply.status=code; reply.headers=result_headers;
      int n=ArraySize(result);
      if(n>1048576) n=1048576;
      reply.body=CharArrayToString(result,0,n,CP_UTF8);
      return true;
   }
};
bool AZServiceBindingMatches(const AZBinding &a,const AZBinding &b)
{
   return a.server==b.server && a.login==b.login && a.symbol==b.symbol && a.magic==b.magic;
}
#endif

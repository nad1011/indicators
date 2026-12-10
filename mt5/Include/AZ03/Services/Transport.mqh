#ifndef AZ03_SERVICES_TRANSPORT_MQH
#define AZ03_SERVICES_TRANSPORT_MQH
#include "../Types.mqh"
struct AZHttpReply
{
   int status; string headers,body; long start_msc,end_msc;
   // ROUND14 Task 2: exact raw response bytes, populated from the
   // actual WebRequest result BEFORE text decoding. This is an internal
   // struct field, not a serialized contract. Artifacts hash and store
   // these exact bytes, including an empty 204 body (zero bytes with
   // the SHA256 of empty, valid when present; absent still fails).
   uchar raw_body[];
   AZHttpReply() { status=0; headers=""; body=""; start_msc=0; end_msc=0; }
};
class IAZHttp
{
public:
   virtual bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error)=0;
};
// Errors never contain endpoints. This helper is only for explicitly redacted diagnostics.
string AZServiceRedactEndpoint(const string endpoint)
{
   if(StringFind(endpoint,"/bot")>=0) return "https://api.telegram.org/bot[REDACTED]";
   return "[REDACTED ENDPOINT]";
}
bool AZServiceHttpsHost(const string endpoint,const string host)
{
   if(StringLen(host)==0 || StringFind(endpoint,"https://")!=0) return false;
   for(int i=0;i<StringLen(host);i++)
      if(StringFind("abcdefghijklmnopqrstuvwxyz0123456789.-",StringSubstr(host,i,1))<0) return false;
   string prefix="https://"+host;
   if(StringSubstr(endpoint,0,StringLen(prefix))!=prefix) return false;
   string tail=StringSubstr(endpoint,StringLen(prefix));
   if(StringLen(tail)>0 && StringSubstr(tail,0,1)!="/" && StringSubstr(tail,0,1)!="?") return false;
   for(int i=0;i<StringLen(endpoint);i++)
      if(StringGetCharacter(endpoint,i)<=32 || StringSubstr(endpoint,i,1)=="\\" || StringSubstr(endpoint,i,1)=="#") return false;
   return true;
}
int AZServiceTimeout(const int requested) { return requested<=0 || requested>3000 ? 3000 : requested; }
bool AZServiceDecodeResponse(const char &bytes[],const string headers,AZHttpReply &reply,AZError &error)
{
   if(ArraySize(bytes)>1048576 || StringLen(headers)>65536)
      return AZFail(error,"service_http_oversize","response exceeds bounded acceptance limit");
   // Exact raw bytes first, before any text decoding; an empty body
   // keeps a zero-length raw_body (present-empty), never a missing one.
   ArrayResize(reply.raw_body,ArraySize(bytes));
   for(int i=0;i<ArraySize(bytes);i++) reply.raw_body[i]=(uchar)bytes[i];
   reply.body=ArraySize(bytes)==0 ? "" : CharArrayToString(bytes,0,ArraySize(bytes),CP_UTF8);
   reply.headers=headers; return true;
}
class CAZWebRequest : public IAZHttp
{
private:
   bool m_allow_production; string m_allowlist_host;
public:
   CAZWebRequest() { m_allow_production=false; m_allowlist_host=""; }
   virtual bool Configure(const bool allow_production,const string allowlist_host,AZError &error)
   {
      m_allow_production=false; m_allowlist_host="";
#ifdef AZ03_HARNESS
      return AZFail(error,"service_harness_production_blocked","production transport unavailable in harness");
#else
      if(MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_PROGRAM_TYPE)!=PROGRAM_SERVICE)
         return AZFail(error,"service_harness_production_blocked","production transport requires standalone service outside Tester");
      if(!allow_production || !AZServiceHttpsHost("https://"+allowlist_host,allowlist_host))
         return AZFail(error,"service_transport_config","explicit capability and exact HTTPS host required");
      m_allow_production=true; m_allowlist_host=allowlist_host; return true;
#endif
   }
   bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error) override
   {
      AZHttpReply empty; reply=empty;
#ifdef AZ03_HARNESS
      return AZFail(error,"service_harness_production_blocked","production transport unavailable in harness");
#else
      if(MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_PROGRAM_TYPE)!=PROGRAM_SERVICE)
         return AZFail(error,"service_harness_production_blocked","production transport requires standalone service outside Tester");
      if(!m_allow_production) return AZFail(error,"service_transport_disabled","production capability not configured");
      if(!AZServiceHttpsHost(endpoint,m_allowlist_host))
         return AZFail(error,"service_transport_allowlist","endpoint is outside configured HTTPS host");
      if((method!="GET" && method!="POST") || ArraySize(body)>1048576)
         return AZFail(error,"service_http_request","bounded GET or POST required");
      char data[],result[]; ArrayResize(data,ArraySize(body));
      for(int i=0;i<ArraySize(body);i++) data[i]=(char)body[i];
      string result_headers="";
      reply.start_msc=(long)GetTickCount64(); ResetLastError();
      int code=WebRequest(method,endpoint,"Content-Type: application/json\r\n",AZServiceTimeout(timeout_ms),data,result,result_headers);
      reply.end_msc=(long)GetTickCount64();
      if(code==-1) return AZFail(error,"service_http_failure","HTTP request failed; remote acceptance unknown");
      // ROUND14 Task 2: reply.raw_body is populated here from the actual
      // WebRequest result BEFORE text decoding (see the decode helper).
      if(!AZServiceDecodeResponse(result,result_headers,reply,error)) return false;
      reply.status=code; return true;
#endif
   }
};
bool AZServiceBindingMatches(const AZBinding &a,const AZBinding &b)
{ return a.server==b.server && a.login==b.login && a.symbol==b.symbol && a.magic==b.magic; }
#endif

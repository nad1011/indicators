#ifndef AZ03_TESTS_FAKE_TRANSPORT_MQH
#define AZ03_TESTS_FAKE_TRANSPORT_MQH
#include "Services/Transport.mqh"
// S1 test double. Records exact UTF-8 body bytes and returns scripted
// responses, so service tests never touch a real network.
class CAZFakeTransport : public IAZHttp
{
public:
   int scripted_status;
   string scripted_body;
   string scripted_error;
   string scripted_headers;
   uchar last_body[];
   string last_endpoint;
   int requests;
   CAZFakeTransport() { scripted_status=200; scripted_body="{\"ok\":true}"; scripted_error=""; scripted_headers=""; requests=0; ArrayResize(last_body,0); }
   string LastBodyHex()
   {
      string hex="";
      for(int i=0;i<ArraySize(last_body);i++) hex+=StringFormat("%02X",last_body[i]);
      return hex;
   }
   bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error) override
   {
      requests++; last_endpoint=endpoint;
      ArrayResize(last_body,ArraySize(body));
      for(int i=0;i<ArraySize(body);i++) last_body[i]=body[i];
      reply.start_msc=0; reply.end_msc=1; reply.status=scripted_status; reply.body=scripted_body; reply.headers=scripted_headers;
      if(scripted_status>=400 && StringLen(scripted_error)>0) return AZFail(error,"service_http_failure",scripted_error);
      return true;
   }
};
#endif

#ifndef AZ03_SERVICES_TELEGRAM_MQH
#define AZ03_SERVICES_TELEGRAM_MQH
#include "../Types.mqh"
#include "Transport.mqh"
#include "Outbox.mqh"
// S2: Telegram delivery. Success requires Telegram's own ok/result,
// not HTTP 200 alone. A rejected intent never renders an entry-filled
// notification: the caller must pass only confirmed events, and this
// class refuses any payload whose kind is a rejected entry claim.
// Payloads are capped at Telegram's 4096-character message limit; the
// full local event is retained in the outbox, not truncated there.
string AZTelegramEscape(const string text)
{
   string out="";
   for(int i=0;i<StringLen(text);i++)
   {
      ushort c=StringGetCharacter(text,i);
      if(c=='"') out+="\\\"";
      else if(c=='\\') out+="\\\\";
      else if(c=='\n') out+="\\n";
      else out+=ShortToString(c);
   }
   return out;
}
class CAZTelegram
{
private:
   IAZHttp *m_http;
   string m_endpoint;
   string m_chat_ref;
public:
   CAZTelegram() { m_http=NULL; m_endpoint=""; m_chat_ref=""; }
   bool Configure(IAZHttp *http,const string endpoint,const string chat_ref,AZError &error)
   {
      if(CheckPointer(http)==POINTER_INVALID || StringLen(endpoint)==0 || StringLen(chat_ref)==0) return AZFail(error,"service_telegram_config","http transport, endpoint and chat ref required");
      m_http=http; m_endpoint=endpoint; m_chat_ref=chat_ref; return true;
   }
   bool Deliver(const AZEvent &event,AZDelivery &result,AZError &error)
   {
      if(StringLen(event.name)==0) return AZFail(error,"service_telegram_event","event name required");
      if(event.name=="entry_rejected") return AZFail(error,"service_telegram_rejected","a rejected intent cannot render an entry-filled notification");
      string text=event.name+": "+event.id;
      if(StringLen(text)>4096) text=StringSubstr(text,0,4096);
      string body="{\"chat_id\":\""+AZTelegramEscape(m_chat_ref)+"\",\"text\":\""+AZTelegramEscape(text)+"\"}";
      // The chat ref comes from the provisioning configuration at
      // runtime; this file never embeds a token or chat secret.
      uchar bytes[]; StringToCharArray(body,bytes,0,WHOLE_ARRAY,CP_UTF8);
      ArrayResize(bytes,ArraySize(bytes)-1);
      AZHttpReply reply;
      result.attempts++;
      if(!m_http.Request("POST",m_endpoint,bytes,3000,reply,error))
      {
         result.status="uncertain"; return false;
      }
      if(reply.status!=200 || StringFind(reply.body,"\"ok\":true")<0)
      {
         result.status = (reply.status==400 || reply.status==429 || reply.status>=500) ? "uncertain" : "rejected";
         return AZFail(error,"service_telegram_delivery","Telegram ok/result not proven; HTTP status alone is not delivery");
      }
      result.status="sent"; return true;
   }
};
#endif

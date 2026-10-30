#ifndef AZ03_SERVICES_TELEGRAM_MQH
#define AZ03_SERVICES_TELEGRAM_MQH
#include "Credentials.mqh"
#include "Outbox.mqh"
string AZTelegramEscape(const string text) { string json=AZJsonString(text); return StringSubstr(json,1,StringLen(json)-2); }
bool AZTelegramText(const AZEvent &event,string &text)
{
   string label="";
   bool deal=event.proof_basis=="native_deal" && AZDigits(event.deal_id) && AZDigits(event.order_id) && AZDigits(event.position_id);
   bool protection=event.proof_basis=="native_sltp_observed" && event.ticket_basis=="position" && AZDigits(event.position_id);
   if((event.name=="entry_filled" || event.name=="position_opened") && deal) label="Đã xác nhận mở vị thế";
   else if((event.name=="position_exit" || event.name=="position_closed") && deal) label="Đã xác nhận đóng vị thế";
   else if(event.name=="position_volume" && deal) label="Đã xác nhận thay đổi khối lượng";
   else if(event.name=="BE_confirmed" && protection) label="BE đã được xác nhận";
   else if(event.name=="SLTP_changed" && protection) label="SL/TP đã được xác nhận";
   else if(event.proof_basis=="operational") label="Trạng thái AZ03";
   else if(event.proof_basis=="request" && (event.name=="entry_rejected" || event.name=="entry_result" || event.name=="entry_intent" || event.name=="entry_pending" || event.name=="BE_pending")) label="Yêu cầu chưa xác nhận khớp lệnh";
   else return false;
   // Critical linkage precedes potentially large details. Keep the exact full event locally.
   text=label+"\n"+event.name+"\nSự kiện: "+event.id+"\nThiết lập: "+event.setup_id+"\nVị thế: "+event.position_id+"\nTicket: "+event.ticket+"\nLệnh: "+event.order_id+"\nDeal: "+event.deal_id+"\nNguồn: "+event.source_id+"\nYêu cầu: "+event.attempt_id+"\nLý do: "+event.reason+"\n"+event.detail_json;
   if(StringLen(text)>4096) { text=StringSubstr(text,0,4095); ushort last=StringGetCharacter(text,StringLen(text)-1); if(last>=0xd800 && last<=0xdbff) text=StringSubstr(text,0,StringLen(text)-1); text+="…"; }
   return true;
}
class CAZTelegram
{
private:
   IAZHttp *m_http; CAZCredentials *m_credentials; CAZOutbox *m_outbox;
public:
   CAZTelegram() { m_http=NULL; m_credentials=NULL; m_outbox=NULL; }
   virtual bool Configure(IAZHttp *http,CAZCredentials *credentials,CAZOutbox *outbox,const AZBinding &binding,AZError &error)
   {
      if(CheckPointer(http)==POINTER_INVALID || CheckPointer(credentials)==POINTER_INVALID || CheckPointer(outbox)==POINTER_INVALID || !credentials.BindingMatches(binding) || !outbox.BindingMatches(binding)) return AZFail(error,"service_telegram_config","bound credentials, durable outbox and transport required");
      m_http=http; m_credentials=credentials; m_outbox=outbox; return true;
   }
   bool BindingMatches(const AZBinding &binding,CAZCredentials *credentials,CAZOutbox *outbox)
   {
      return CheckPointer(m_http)!=POINTER_INVALID && CheckPointer(m_credentials)!=POINTER_INVALID && CheckPointer(m_outbox)!=POINTER_INVALID &&
         m_credentials==credentials && m_outbox==outbox && m_credentials.BindingMatches(binding) && m_outbox.BindingMatches(binding);
   }
   bool Deliver(const AZEvent &event,AZDelivery &result,AZError &error) { return DeliverAt(event,TimeCurrent(),result,error); }
   virtual bool DeliverAt(const AZEvent &event,const datetime now,AZDelivery &result,AZError &error)
   {
      if(CheckPointer(m_http)==POINTER_INVALID || CheckPointer(m_credentials)==POINTER_INVALID || CheckPointer(m_outbox)==POINTER_INVALID) return AZFail(error,"service_telegram_config","configured delivery session required");
      // Persist uncertainty BEFORE entering transport. Crash/restart never resends
      // an attempt whose remote acceptance is unknown. Expiry is audited by Next.
      if(!m_outbox.Begin(event,now,result,error)) return false;
      string text;
      if(!AZTelegramText(event,text)) { result.status="rejected"; if(!m_outbox.Complete(event.id,result,error)) return false; return AZFail(error,"service_telegram_event","notification requires declared event proof"); }
      string body="{\"chat_id\":"+AZJsonString(m_credentials.ChatRef())+",\"text\":"+AZJsonString(text)+"}";
      uchar bytes[]; StringToCharArray(body,bytes,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(bytes,ArraySize(bytes)-1);
      AZHttpReply reply;
      if(!m_credentials.RequestTelegram(m_http,bytes,reply,error)) return false;
      CAZServiceJson j; bool structured=j.Parse(reply.body) && j.Type(0)=="object";
      int ok=j.Find(0,"ok"); bool success=structured && j.Type(ok)=="bool" && j.Text(ok)=="true";
      long message_id=0;
      if(reply.status==200 && success && j.Type(j.Find(0,"result"))=="object" && j.Integer(j.Find(0,"result"),"message_id",message_id) && message_id>0)
      { result.status="sent"; result.telegram_message_id=IntegerToString(message_id); }
      else
      {
         long code=0,retry=0;
         bool known=structured && j.Type(ok)=="bool" && j.Text(ok)=="false" && j.Integer(0,"error_code",code) && code==reply.status;
         if(known && reply.status==400) result.status="rejected";
         else if(known && (reply.status==429 || (reply.status>=500 && reply.status<=599)))
         {
            bool rate=reply.status!=429 || (j.Type(j.Find(0,"parameters"))=="object" && j.Integer(j.Find(0,"parameters"),"retry_after",retry) && retry>0 && retry<=2147483647);
            if(rate) { result.status="attempted"; result.next_retry_server=now+AZOutboxBackoffSeconds(result.attempts,retry); }
         }
      }
      if(!m_outbox.Complete(event.id,result,error)) { result.status="uncertain"; result.telegram_message_id=""; return false; }
      if(result.status!="sent") return AZFail(error,"service_telegram_delivery","delivery not proven; durable result retained");
      return true;
   }
};
#endif

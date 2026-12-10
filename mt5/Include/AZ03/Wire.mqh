#ifndef AZ03_WIRE_MQH
#define AZ03_WIRE_MQH
#include "Types.mqh"
#include "Identity.mqh"
string AZJsonString(const string text)
{
   string encoded="\"";
   for(int i=0;i<StringLen(text);i++)
   {
      ushort c=StringGetCharacter(text,i);
      if(c=='"') encoded+="\\\"";
      else if(c=='\\') encoded+="\\\\";
      else if(c<32) encoded+=StringFormat("\\u%04x",(int)c);
      else encoded+=ShortToString(c);
   }
   return encoded+"\"";
}
bool AZDigits(const string value)
{
   if(StringLen(value)==0) return false;
   for(int i=0;i<StringLen(value);i++)
      if(StringGetCharacter(value,i)<'0' || StringGetCharacter(value,i)>'9') return false;
   return true;
}
bool AZEncodeEvent(const AZEvent &event,string &json,AZError &error)
{
   json=""; error.code=""; error.message="";
   if(event.version!="az03-native-v1" || event.kind!="event")
      return AZFail(error,"wire_version","declared event version required");
   bool diagnostic=event.proof_basis=="operational" || event.proof_basis=="decision" || event.proof_basis=="request";
   if(event.id=="" || event.name=="" || event.binding.server=="" || event.binding.symbol=="" ||
      !AZDigits(event.binding.login) || !AZDigits(event.binding.magic) || (!AZDigits(event.ticket) && !(diagnostic && StringLen(event.ticket)==0)))
      return AZFail(error,"wire_binding","complete string binding and ticket required");
   string stamp,money,iso=event.utc;
   if(StringSubstr(iso,StringLen(iso)-1)=="Z") iso=StringSubstr(iso,0,StringLen(iso)-1)+"+00:00";
   if(event.time_basis=="broker")
   { if(!diagnostic || StringLen(event.utc)>0 || event.server_msc<0) return AZFail(error,"wire_time","unmapped diagnostics require null UTC and explicit broker basis"); }
   else if(!AZPythonDatetime(iso,false,stamp,error) || StringSubstr(iso,StringLen(iso)-6)!="+00:00" || event.time_basis!="utc")
      return AZFail(error,"wire_time","explicit UTC timestamp required");
   if(!AZPythonFloat(event.money,money,error)) return false;
   bool identity=StringLen(event.ticket_basis)>0 || StringLen(event.order_id)>0 || StringLen(event.position_id)>0 || StringLen(event.deal_id)>0;
   if(diagnostic && identity) return AZFail(error,"wire_proof_basis","operational/decision/request records cannot claim native deal or protection identity");
   if(StringLen(event.proof_basis)>0 && !diagnostic && event.proof_basis!="native_deal" && event.proof_basis!="native_sltp_observed")
      return AZFail(error,"wire_proof_basis","declared native proof basis required");
   bool execution=identity || event.proof_basis=="native_deal" || event.proof_basis=="native_sltp_observed" || (!diagnostic && event.server_msc!=0);
   string extra="";
   if(execution)
   {
      bool observation=event.proof_basis=="native_sltp_observed";
      if((event.ticket_basis!="position" && event.ticket_basis!="order") || !AZDigits(event.position_id) ||
         (!observation && (!AZDigits(event.order_id) || !AZDigits(event.deal_id))) ||
         (observation && (event.ticket_basis!="position" || StringLen(event.deal_id)>0 || (StringLen(event.order_id)>0 && !AZDigits(event.order_id)))) ||
         StringLen(event.reason)==0 || event.server_msc<=0 || (event.ticket_basis=="order" && event.ticket!=event.order_id))
         return AZFail(error,"wire_execution_event","complete native execution identity/basis/reason/time required");
      extra=",\"ticket_basis\":"+AZJsonString(event.ticket_basis)+",\"position_id\":"+AZJsonString(event.position_id)+
         ",\"reason\":"+AZJsonString(event.reason)+",\"server_msc\":"+IntegerToString(event.server_msc);
      if(StringLen(event.order_id)>0) extra+=",\"order_id\":"+AZJsonString(event.order_id);
      if(StringLen(event.deal_id)>0) extra+=",\"deal_id\":"+AZJsonString(event.deal_id);
   }
   if(!execution && event.server_msc>0) extra+=",\"server_msc\":"+IntegerToString(event.server_msc);
   if(!execution && StringLen(event.reason)>0) extra+=",\"reason\":"+AZJsonString(event.reason);
   if(StringLen(event.proof_basis)>0) extra+=",\"proof_basis\":"+AZJsonString(event.proof_basis);
   if(StringLen(event.setup_id)>0) extra+=",\"setup_id\":"+AZJsonString(event.setup_id);
   if(StringLen(event.source_id)>0) extra+=",\"source_id\":"+AZJsonString(event.source_id);
   if(StringLen(event.attempt_id)>0) extra+=",\"attempt_id\":"+AZJsonString(event.attempt_id);
   if(StringLen(event.detail_json)>0) extra+=",\"detail_json\":"+AZJsonString(event.detail_json);
   json="{\"version\":"+AZJsonString(event.version)+",\"kind\":\"event\",\"id\":"+AZJsonString(event.id)+
      ",\"utc\":"+(event.time_basis=="broker" ? "null" : AZJsonString(event.utc))+",\"time_basis\":"+AZJsonString(event.time_basis)+",\"binding\":{\"server\":"+
      AZJsonString(event.binding.server)+",\"login\":"+AZJsonString(event.binding.login)+
      ",\"symbol\":"+AZJsonString(event.binding.symbol)+",\"magic\":"+AZJsonString(event.binding.magic)+
      "},\"name\":"+AZJsonString(event.name)+",\"ticket\":"+(StringLen(event.ticket)>0 ? AZJsonString(event.ticket) : "null")+",\"money\":"+money+extra+"}";
   return true;
}
// Caller stages this on its local next-state before Commit+Stamp+publication.
bool AZQueueEvent(AZState &state,const AZEvent &event,AZError &error)
{
   string json;
   if(!AZEncodeEvent(event,json,error) || event.binding.server!=state.envelope.binding.server ||
      event.binding.login!=state.envelope.binding.login || event.binding.symbol!=state.envelope.binding.symbol ||
      event.binding.magic!=state.envelope.binding.magic)
      return AZFail(error,"event_binding","valid exact-bound event required");
   for(int i=0;i<ArraySize(state.pending_events);i++) if(state.pending_events[i].event.id==event.id) return true;
   if(state.event_sequence>=LONG_MAX-1) return AZFail(error,"event_sequence","event sequence exhausted");
   AZEventRecord record; record.sequence=++state.event_sequence; record.journal_sequence=state.journal.sequence+1; record.event=event;
   int n=ArraySize(state.pending_events); ArrayResize(state.pending_events,n+1); state.pending_events[n]=record;
   state.last_event_id.present=true; state.last_event_id.value=event.id; return true;
}
#endif

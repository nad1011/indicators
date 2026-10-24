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
   if(event.id=="" || event.name=="" || event.binding.server=="" || event.binding.symbol=="" ||
      !AZDigits(event.binding.login) || !AZDigits(event.binding.magic) || !AZDigits(event.ticket))
      return AZFail(error,"wire_binding","complete string binding and ticket required");
   string stamp,money,iso=event.utc;
   if(StringSubstr(iso,StringLen(iso)-1)=="Z") iso=StringSubstr(iso,0,StringLen(iso)-1)+"+00:00";
   if(!AZPythonDatetime(iso,false,stamp,error) ||
      StringSubstr(iso,StringLen(iso)-6)!="+00:00" || event.time_basis!="utc")
      return AZFail(error,"wire_time","explicit UTC timestamp required");
   if(!AZPythonFloat(event.money,money,error)) return false;
   json="{\"version\":"+AZJsonString(event.version)+",\"kind\":\"event\",\"id\":"+AZJsonString(event.id)+
      ",\"utc\":"+AZJsonString(event.utc)+",\"time_basis\":\"utc\",\"binding\":{\"server\":"+
      AZJsonString(event.binding.server)+",\"login\":"+AZJsonString(event.binding.login)+
      ",\"symbol\":"+AZJsonString(event.binding.symbol)+",\"magic\":"+AZJsonString(event.binding.magic)+
      "},\"name\":"+AZJsonString(event.name)+",\"ticket\":"+AZJsonString(event.ticket)+",\"money\":"+money+"}";
   return true;
}
#endif

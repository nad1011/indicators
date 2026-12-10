#ifndef AZ03_SERVICES_DELIVERY_MODE_MQH
#define AZ03_SERVICES_DELIVERY_MODE_MQH
#include "Telegram.mqh"
enum AZDeliveryMode { AZ_DELIVERY_DISABLED=0, AZ_DELIVERY_TELEGRAM=1 };
// Startup and Step use the same explicit mode. In disabled mode even valid
// dependency pointers are opaque: do not configure, load or probe them.
bool AZConfigureServiceDelivery(const AZDeliveryMode mode,CAZWebRequest *http,CAZCredentials *credentials,CAZOutbox *outbox,CAZTelegram *telegram,
                               const string root,const string home,const AZBinding &binding,const datetime now,AZError &error)
{
   if(mode==AZ_DELIVERY_DISABLED) return true;
   if(mode!=AZ_DELIVERY_TELEGRAM || CheckPointer(http)==POINTER_INVALID || CheckPointer(credentials)==POINTER_INVALID ||
      CheckPointer(outbox)==POINTER_INVALID || CheckPointer(telegram)==POINTER_INVALID)
      return AZFail(error,"service_delivery_config","explicit delivery mode and bound delivery dependencies required");
   if(!http.Configure(true,"api.telegram.org",error) || !credentials.Configure(binding,error) || !credentials.Load(home,error)) return false;
   if(now<=0) return AZFail(error,"service_clock_unavailable","broker server time required for delivery startup");
   return outbox.Configure(root,binding,now,error) && telegram.Configure(http,credentials,outbox,binding,error);
}
#endif

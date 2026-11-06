#ifndef AZ03_OPERATOR_APPROVAL_MQH
#define AZ03_OPERATOR_APPROVAL_MQH
#include "Types.mqh"
#include "Identity.mqh"
// Separate operator authority. No certificate, reviewer or trust file is forged.
// Memory only: chart Request Live -> Confirm, cleared on Observe/revoke/restart.
// The existing seven-day maximum is retained; restart usually ends it sooner.
class CAZOperatorLiveApproval
{
private:
   AZBinding m_binding; string m_config_id,m_config_version,m_build,m_reference;
   long m_generation,m_staged_uptime,m_expires_server; bool m_pending,m_active;
   bool Hash(const string value)
   {
      if(StringLen(value)!=64) return false;
      for(int i=0;i<64;i++) { int c=StringGetCharacter(value,i); if(!((c>='0' && c<='9') || (c>='a' && c<='f'))) return false; }
      return true;
   }
   bool Matches(const AZBinding &binding,const AZLocalConfiguration &config,const string build,const string reference,const long generation)
   {
      return AZBindingSame(m_binding,binding) && AZBindingSame(config.binding,binding) && config.confirmed &&
         config.id==m_config_id && config.version==m_config_version && config.build_hash==build && config.reference_hash==reference &&
         build==m_build && reference==m_reference && generation==m_generation;
   }
public:
   CAZOperatorLiveApproval() { m_generation=0; m_staged_uptime=0; m_expires_server=0; m_pending=false; m_active=false; }
   bool Active() { return m_active; }
   bool Pending() { return m_pending; }
   long ExpiresServer() { return m_active ? m_expires_server : 0; }
   void Cancel() { m_pending=false; }
   void Revoke() { m_pending=false; m_active=false; m_expires_server=0; }
   bool Stage(const AZBinding &binding,const AZLocalConfiguration &config,const string build,const string reference,const long generation,const long uptime,AZError &error)
   {
      Revoke();
      if(!AZBindingValid(binding) || !AZBindingSame(config.binding,binding) || !config.confirmed || StringLen(config.id)==0 || StringLen(config.version)==0 ||
         !Hash(build) || !Hash(reference) || config.build_hash!=build || config.reference_hash!=reference || generation<=0 || uptime<0)
         return AZFail(error,"operator_configuration_required","confirm the configuration for this account/build before requesting Live");
      m_binding=binding; m_config_id=config.id; m_config_version=config.version; m_build=build; m_reference=reference;
      m_generation=generation; m_staged_uptime=uptime; m_pending=true; return true;
   }
   bool Confirm(const AZBinding &binding,const AZLocalConfiguration &config,const string build,const string reference,const long generation,const long uptime,const long server,AZError &error)
   {
      bool staged=m_pending; m_pending=false;
      if(!staged || uptime<m_staged_uptime || uptime-m_staged_uptime>60000 || server<=0 || server>32535215999-604800 ||
         !Matches(binding,config,build,reference,generation))
      { Revoke(); return AZFail(error,"operator_confirmation_expired_or_changed","Request Live and Confirm within60seconds on the same account/config/build"); }
      m_expires_server=server+604800; m_active=true; return true;
   }
   bool Permitted(const AZBinding &binding,const AZLocalConfiguration &config,const string build,const string reference,const long generation,const long server)
   { return m_active && server>0 && server<m_expires_server && Matches(binding,config,build,reference,generation); }
};
#endif

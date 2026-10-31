#ifndef AZ03_PANEL_MQH
#define AZ03_PANEL_MQH
#include "ServiceInputs.mqh"
#include "ClockProvisioning.mqh"
struct AZControlRequest
{
   AZBinding binding; string action,consent_id; AZLocalConfiguration configuration;
   AZDailyEvidence baseline; AZManualConsent consent; long confirmed_server,expires_server; bool confirmed;
   // Operating-clock proposals (Panel Review/Confirm only; a file can
   // never confirm them). clock_lease_policy stages an authorization for
   // one current offset and finite limits; clock_recovery stages an I3
   // recovery candidate. Same-offset refresh never uses these actions.
   AZClockLeasePolicy lease_policy; AZClockRecoveryProposal recovery_proposal;
   AZControlRequest() { confirmed_server=0; expires_server=0; confirmed=false; }
};
// Review then confirm is local to this EA instance. Files can propose evidence;
// they cannot confirm an action, grant release readiness or trigger a send.
class CAZPanel
{
private:
   AZBinding m_binding; string m_directory,m_preview; AZControlRequest m_staged; bool m_pending,m_visible;
   void Button(const string key,const string label,const int x,const int y,const int width)
   {
      string name="AZ03."+key; ObjectCreate(0,name,OBJ_BUTTON,0,0,0);
      ObjectSetInteger(0,name,OBJPROP_XDISTANCE,x); ObjectSetInteger(0,name,OBJPROP_YDISTANCE,y);
      ObjectSetInteger(0,name,OBJPROP_XSIZE,width); ObjectSetInteger(0,name,OBJPROP_YSIZE,24);
      ObjectSetString(0,name,OBJPROP_TEXT,label);
   }
public:
   CAZPanel() { m_pending=false; m_visible=false; }
   void Configure(const AZBinding &binding,const string directory,const bool visible)
   {
      m_binding=binding; m_directory=directory; m_visible=visible;
      if(!visible) return;
      Button("Observe","Observe",10,45,80); Button("Live","Request Live",95,45,110);
      Button("Pause","Pause entries",210,45,110); Button("Resume","Resume entries",325,45,115);
      // Task 14: migration import and commit are explicit two-step Panel
      // actions. Import alone never commits; commit alone never imports.
      Button("ImportMigration","Import migration",10,135,185); Button("CommitMigration","Commit migration",200,135,200);
      Button("Review","Review local evidence",10,105,185); Button("Confirm","Confirm reviewed action",200,105,200); Button("Cancel","Cancel",405,105,70);
      ObjectCreate(0,"AZ03.File",OBJ_EDIT,0,0,0); ObjectSetInteger(0,"AZ03.File",OBJPROP_XDISTANCE,10);
      ObjectSetInteger(0,"AZ03.File",OBJPROP_YDISTANCE,75); ObjectSetInteger(0,"AZ03.File",OBJPROP_XSIZE,465);
      ObjectSetInteger(0,"AZ03.File",OBJPROP_YSIZE,24); ObjectSetString(0,"AZ03.File",OBJPROP_TEXT,"");
   }
   bool Stage(const AZControlRequest &request,const long server,AZError &error)
   {
      if(!AZBindingSame(request.binding,m_binding) || server<=0 ||
         (request.action!="Observe" && request.action!="Live" && request.action!="Pause" && request.action!="Resume" &&
          request.action!="configuration" && request.action!="clock_extension" && request.action!="baseline" && request.action!="adopt" && request.action!="release" &&
          request.action!="import_migration" && request.action!="commit_migration" &&
          request.action!="clock_lease_policy" && request.action!="clock_recovery"))
         return AZFail(error,"panel_request","bound supported local action required");
      m_staged=request; m_staged.confirmed=false; m_staged.confirmed_server=server; m_staged.expires_server=server+60;
      m_pending=true; m_preview=request.action;
      if(request.action=="configuration" || request.action=="clock_extension") m_preview+=" id="+request.configuration.id+" version="+request.configuration.version+" source="+request.configuration.source_id+
         " clock="+request.configuration.clock.id+"/"+request.configuration.clock.map_version+" reserve="+(request.configuration.be_policy.reserve_per_lot.present ? DoubleToString(request.configuration.be_policy.reserve_per_lot.value,4) : "MISSING");
      if(request.action=="clock_extension") m_preview+=" FORWARD APPEND ONLY; Observe/flat required; broker rows="+IntegerToString(ArraySize(request.configuration.clock.rows))+" until="+IntegerToString(request.configuration.clock.server_until);
      if(request.action=="baseline") m_preview+=" OFFICIAL day="+request.baseline.day+" source="+request.baseline.source_id+" balance="+DoubleToString(request.baseline.starting_balance,2)+" equity="+DoubleToString(request.baseline.starting_equity,2);
      if(request.action=="adopt") m_preview+=" ticket="+request.consent.ticket+" identifier="+request.consent.identifier+" lots="+DoubleToString(request.consent.lots,4)+" originalSL="+DoubleToString(request.consent.initial_stop,5)+" ATR="+DoubleToString(request.consent.original_atr,5)+" TP="+DoubleToString(request.consent.target,5);
      if(request.action=="release") m_preview+=" consent="+request.consent_id+"; server SL/TP retained";
      if(request.action=="import_migration") m_preview+=" staged Observe handoff only; journal commit follows on Confirm; no Live";
      if(request.action=="commit_migration") m_preview+=" imported_observe only; journal commit then migration.commit.json; no Live";
      if(request.action=="clock_lease_policy") m_preview+=" policy="+request.lease_policy.id+" config="+request.lease_policy.config_id+"/"+request.lease_policy.config_version+" generation="+IntegerToString(request.lease_policy.generation)+" offset="+IntegerToString(request.lease_policy.offset_seconds)+" lease600/renew300; Observe/flat required; UNCONFIRMED until Confirm";
      if(request.action=="clock_recovery") m_preview+=" recovery generation="+IntegerToString(request.recovery_proposal.policy.generation)+" offset="+IntegerToString(request.recovery_proposal.policy.offset_seconds)+" map="+request.recovery_proposal.policy.historical_digest+" candidate lease expires="+IntegerToString(request.recovery_proposal.candidate_lease.expires_utc)+"; Observe/flat required; UNCONFIRMED until Confirm rechecks fresh lease";
      return true;
   }
   bool Confirm(const long server,AZControlRequest &request,AZError &error)
   {
      if(!m_pending || server<m_staged.confirmed_server || server>m_staged.expires_server)
      { m_pending=false; return AZFail(error,"panel_confirmation_expired","review then explicitly confirm within60seconds"); }
      request=m_staged; request.confirmed=true; request.confirmed_server=server; request.expires_server=server+60;
      m_pending=false; m_preview=""; return true;
   }
   void Cancel() { m_pending=false; m_preview=""; }
   // ROUND16 Section C (task 1): publish an evidence-only candidate
   // request to the owner directory (wrapped request file + immutable
   // artifact at clock-proof/artifacts/<request_digest>). The Panel
   // owns publication mechanics; the Controller supplies the
   // journal/challenge context. Publication grants no authority.
   bool PublishCandidateRequest(const AZClockCandidateRequest &request,string &digest,AZError &error)
   {
      return AZPublishCandidateRequest(m_directory,request,digest,error);
   }
   bool ReviewFile(const string leaf,const long server,AZError &error)
   {
      if(StringLen(leaf)==0 || StringFind(leaf,"/")>=0 || StringFind(leaf,"\\")>=0 || StringFind(leaf,":")>=0 || StringFind(leaf,"..")>=0)
         return AZFail(error,"panel_file","one local input filename required");
      uchar bytes[]; if(!AZReadCommittedBinary(m_directory+"inputs/"+leaf,"az03-control-v1",bytes,error)) return false;
      CAZBinaryIO io; io.Decode(bytes); AZControlRequest request;
      if(!AZStateCodeAZBinding(io,request.binding) || !io.Text(request.action)) return AZFail(error,"panel_file","typed action header required");
      bool ok=false;
      if(request.action=="configuration" || request.action=="clock_extension") ok=AZStateCodeAZLocalConfiguration(io,request.configuration);
      else if(request.action=="clock_lease_policy") ok=AZOperatingCodeAZClockLeasePolicy(io,request.lease_policy);
      else if(request.action=="clock_recovery") ok=AZOperatingCodeAZClockRecoveryProposal(io,request.recovery_proposal);
      else if(request.action=="baseline") ok=AZStateCodeAZDailyEvidence(io,request.baseline);
      else if(request.action=="adopt") ok=AZStateCodeAZManualConsent(io,request.consent);
      else if(request.action=="release") ok=io.Text(request.consent_id);
      if(!ok || !io.End()) return AZFail(error,"panel_file","typed evidence payload incomplete or unsupported");
      string digest; AZBinaryDigest(bytes,digest);
      if(!Stage(request,server,error)) return false; m_preview+=" payloadSHA256="+digest; return true;
   }
   bool ChartEvent(const int id,const string object,const long server,AZControlRequest &request,bool &confirmed,AZError &error)
   {
      confirmed=false; if(id!=CHARTEVENT_OBJECT_CLICK || StringFind(object,"AZ03.")!=0) return true;
      ObjectSetInteger(0,object,OBJPROP_STATE,false); string action=StringSubstr(object,5);
      if(action=="Cancel") { Cancel(); return true; }
      if(action=="Confirm") { confirmed=Confirm(server,request,error); return confirmed; }
      if(action=="Review") return ReviewFile(ObjectGetString(0,"AZ03.File",OBJPROP_TEXT),server,error);
      AZControlRequest staged; staged.binding=m_binding;
      if(action=="ImportMigration") staged.action="import_migration";
      else if(action=="CommitMigration") staged.action="commit_migration";
      else staged.action=action;
      return Stage(staged,server,error);
   }
   void Render(const AZState &state,const AZHealth &health)
   {
      if(!m_visible) return;
      Comment("AZ03 native | requested ",state.controls.requested_mode," | effective ",health.effective_mode,
         state.controls.pause_entries ? " | ENTRIES PAUSED; eligible BE continues in effective Live" : "",
         "\n",health.reason,"\n",m_pending ? "REVIEW: "+m_preview+"\nConfirm within60seconds; release proof remains independent." : "Local input filename: configuration / official baseline / per-ticket consent / release.");
   }
   void Shutdown()
   { if(m_visible) { ObjectsDeleteAll(0,"AZ03."); Comment(""); } m_visible=false; Cancel(); }
};
#endif

#ifndef AZ03_PANEL_MQH
#define AZ03_PANEL_MQH
#include "ServiceInputs.mqh"
#include "ClockProvisioning.mqh"
struct AZControlRequest
{
   AZBinding binding; string action,consent_id; AZLocalConfiguration configuration;
   AZDailyEvidence baseline; AZManualConsent consent; long confirmed_server,expires_server; bool confirmed;
   // ROUND29 Item 2 — production activation carrier (design C7).
   // activation_id is a LOOKUP KEY ONLY: the capability payload never
   // travels in the Panel request struct; the full validated
   // capability lives in the Controller-side staged slot and Apply
   // looks it up BY this id. activation_preview is the Stage-time
   // preview text built by the Controller from that staged slot
   // (never from the file). activation_review /
   // activation_revoke_review are ChartEvent route markers: the
   // Panel never stages an activation itself — ReviewActivation
   // defers to the Controller's ReviewProductionActivation loader
   // and RevokeActivation defers to the Controller's revoke staging
   // — so no half-stage can exist in the Panel alone.
   string activation_id,activation_preview; bool activation_review,activation_revoke_review;
   // Operating-clock proposals (Panel Review/Confirm only; a file can
   // never confirm them). clock_lease_policy stages an authorization for
   // one current offset and finite limits; clock_recovery stages an I3
   // recovery candidate. Same-offset refresh never uses these actions.
   AZClockLeasePolicy lease_policy; AZClockRecoveryProposal recovery_proposal;
   AZControlRequest() { confirmed_server=0; expires_server=0; confirmed=false; activation_review=false; activation_revoke_review=false; }
};
// Review then confirm is local to this EA instance. Files can propose evidence;
// they cannot confirm an action, grant release readiness or trigger a send.
class CAZPanel
{
private:
   AZBinding m_binding; string m_directory,m_preview; AZControlRequest m_staged; bool m_pending,m_visible;
   // ROUND18 Item 2 (a): the digest of the candidate request most
   // recently published for the currently staged action, and whether
   // such a publication happened. Stage() resets both (a new stage
   // supersedes any earlier publication); Confirm() deliberately
   // keeps them, because the Controller's Apply runs after Confirm
   // and must still be able to require the published file. A
   // published flag that survives Confirm is what makes
   // deleted-after-publish fail closed instead of silently falling
   // back to the legacy Panel-direct path.
   string m_candidate_digest; bool m_candidate_published;
   // ROUND18 Item 3 (g): attempted-publish latch (F2). Set only
   // when a candidate publication for the staged action FAILS;
   // cleared on a successful publication, on a new Stage (a new
   // stage supersedes the attempt) and on Cancel (the operator
   // explicitly abandons the attempt). Confirm() deliberately
   // keeps it, so the Controller's Apply — which runs after
   // Confirm — can refuse a bare Confirm after a failed publish.
   // The latch refuses ONLY the absent-file legacy path: a
   // present file is still validated in full, so valid evidence
   // is never blocked by a stale latch. Restart clears the stage
   // itself, so no latch can outlive its stage.
   bool m_candidate_publish_failed;
   void Button(const string key,const string label,const int x,const int y,const int width)
   {
      string name="AZ03."+key; ObjectCreate(0,name,OBJ_BUTTON,0,0,0);
      ObjectSetInteger(0,name,OBJPROP_XDISTANCE,x); ObjectSetInteger(0,name,OBJPROP_YDISTANCE,y);
      ObjectSetInteger(0,name,OBJPROP_XSIZE,width); ObjectSetInteger(0,name,OBJPROP_YSIZE,24);
      ObjectSetString(0,name,OBJPROP_TEXT,label);
   }
public:
   CAZPanel() { m_pending=false; m_visible=false; m_candidate_digest=""; m_candidate_published=false; m_candidate_publish_failed=false; }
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
      // ROUND29 Item 2: production activation has its OWN buttons
      // and its OWN ChartEvent route. ReviewActivation is NOT the
      // ReviewFile route: ReviewFile reads inputs/<leaf> under an
      // az03-control-v1 wrapper, which is the wrong source for an
      // activation (owner-directory activation-capability.txt, C1).
      Button("ReviewActivation","Review activation",10,165,185); Button("RevokeActivation","Revoke activation",200,165,200);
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
          request.action!="clock_lease_policy" && request.action!="clock_recovery" &&
          request.action!="activation" && request.action!="activation_revoke"))
         return AZFail(error,"panel_request","bound supported local action required");
      m_staged=request; m_staged.confirmed=false; m_staged.confirmed_server=server; m_staged.expires_server=server+60;
      m_pending=true; m_candidate_published=false; m_candidate_digest=""; m_candidate_publish_failed=false;
      m_preview=request.action;
      if(request.action=="Live" && StringLen(request.activation_preview)>0) m_preview=request.activation_preview;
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
      // ROUND29 Item 2: the activation preview is built by the
      // Controller from the staged slot (never from the file) and
      // carried in activation_preview, including the FULL 64-hex
      // verifier hash. The Panel never truncates it and never
      // builds it from file bytes. A revoke preview names the
      // currently active id (or "none active"), supplied the same way.
      if(request.action=="activation" || request.action=="activation_revoke")
         m_preview=StringLen(request.activation_preview)>0 ? request.activation_preview : request.action+" id="+request.activation_id+"; UNCONFIRMED until Confirm";
      return true;
   }
   string Preview() { return m_preview; }
   bool Confirm(const long server,AZControlRequest &request,AZError &error)
   {
      if(!m_pending || server<m_staged.confirmed_server || server>m_staged.expires_server)
      { m_pending=false; return AZFail(error,"panel_confirmation_expired","review then explicitly confirm within60seconds"); }
      request=m_staged; request.confirmed=true; request.confirmed_server=server; request.expires_server=server+60;
      m_pending=false; m_preview=""; return true;
   }
   void Cancel() { m_pending=false; m_preview=""; m_candidate_published=false; m_candidate_digest=""; m_candidate_publish_failed=false; }
   // ROUND16 Section C (task 1): publish an evidence-only candidate
   // request to the owner directory (wrapped request file + immutable
   // artifact at clock-proof/artifacts/<request_digest>). The Panel
   // owns publication mechanics; the Controller supplies the
   // journal/challenge context. Publication grants no authority.
   // ROUND18 Item 2 (a): a successful publication records its
   // digest as the published digest for the staged action; a failed
   // publication records nothing, so a failed publish can never be
   // mistaken for a published candidate at Confirm time.
   // ROUND18 Item 3 (g): a failed publication additionally sets
   // the attempted-publish latch, so a later bare Confirm cannot
   // silently fall back to the legacy absent path for this stage;
   // a successful publication clears it.
   bool PublishCandidateRequest(const AZClockCandidateRequest &request,string &digest,AZError &error)
   {
      if(!AZPublishCandidateRequest(m_directory,request,digest,error)) { m_candidate_published=false; m_candidate_digest=""; m_candidate_publish_failed=true; return false; }
      m_candidate_published=true; m_candidate_digest=digest; m_candidate_publish_failed=false; return true;
   }
   bool CandidatePublishFailed() { return m_candidate_publish_failed; }
   // The staged request for the ReviewFile route, without consuming
   // it: the Controller builds the candidate from this copy (with
   // the journal/challenge context the Panel does not own) and
   // publishes it through PublishCandidateRequest above.
   bool StagedRequest(AZControlRequest &request,AZError &error)
   {
      if(!m_pending) return AZFail(error,"panel_request","no staged action to publish a candidate for");
      request=m_staged; return true;
   }
   bool CandidatePublished(string &digest) { digest=m_candidate_digest; return m_candidate_published; }
   // ROUND18 Item 2 (a): publish a candidate request for the
   // currently staged clock action. CORRECTION (ROUND18 Item 3,
   // Item 2 finding F1): this method is NOT the production route
   // — its only caller is the native integration test. The real
   // production route is ChartEvent -> Controller.
   // PublishStagedClockCandidateRequest -> Controller.
   // PublishClockCandidateRequest -> Panel.PublishCandidateRequest
   // above; the Controller builds the candidate itself (with the
   // journal sequence, owner generation, journal digest and, for
   // a lease policy, the current configuration clock map) BEFORE
   // the service is asked to acquire anything, and before Confirm.
   // This Panel method duplicates that construction (same id and
   // expiry rule) and must be kept in agreement with it; the two
   // construction sites drifting apart is a carried risk owned by
   // the service/EA owner, not silently fixed here. For a recovery
   // proposal the historical map comes from the proposal itself,
   // never from the supplied map argument. The request id is
   // candidate-<system uptime>-<challenge nonce> and the expiry is
   // the publication uptime + 60000 ms, exactly as in the
   // Controller's direct publication; the staged policy stays
   // unconfirmed until Confirm revalidates everything.
   bool PublishStagedCandidateRequest(const AZClockChallenge &challenge,const long journal_sequence,const long owner_generation,const string journal_digest,const AZClockMap &historical,string &digest,AZError &error)
   {
      if(!m_pending) return AZFail(error,"panel_request","no staged action to publish a candidate for");
      if(m_staged.action!="clock_lease_policy" && m_staged.action!="clock_recovery")
         return AZFail(error,"panel_request","candidate publication requires a staged clock action");
      if(!AZBindingSame(m_staged.binding,m_binding))
         return AZFail(error,"panel_request","staged action binding mismatch");
      AZClockCandidateRequest cand; cand.binding=m_staged.binding;
      cand.request_id="candidate-"+IntegerToString((long)GetTickCount64())+"-"+challenge.nonce;
      cand.action=m_staged.action; cand.challenge=challenge;
      cand.staged_journal_sequence=journal_sequence; cand.staged_owner_generation=owner_generation;
      cand.expires_uptime_msc=(long)GetTickCount64()+60000; cand.staged_state_digest=journal_digest;
      if(m_staged.action=="clock_lease_policy") { cand.historical=historical; cand.policy=m_staged.lease_policy; }
      else { cand.historical=m_staged.recovery_proposal.historical; cand.policy=m_staged.recovery_proposal.policy; }
      return PublishCandidateRequest(cand,digest,error);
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
      // ROUND29 Item 2 (re-review N-2): the activation Review route
      // is DISTINCT from ReviewFile. The Panel stages nothing here:
      // it marks the request and the Controller's ChartEvent handler
      // runs the C1 loader (owner-directory exact basename, Panel
      // Review action only, never polling) and stages BOTH halves
      // together. Routing activation through ReviewFile would read
      // inputs/<leaf> under an az03-control-v1 wrapper and is
      // FORBIDDEN for activation.
      if(action=="ReviewActivation") { request.binding=m_binding; request.action="activation"; request.activation_review=true; return true; }
      if(action=="RevokeActivation") { request.binding=m_binding; request.action="activation_revoke"; request.activation_revoke_review=true; return true; }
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

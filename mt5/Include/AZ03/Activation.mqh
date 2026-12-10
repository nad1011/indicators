#ifndef AZ03_ACTIVATION_MQH
#define AZ03_ACTIVATION_MQH
#include "Types.mqh"
#include "Ownership.mqh"
#include "OperatorApproval.mqh"
// ROUND13 Task 4 — dormant native activation reader. DORMANT means:
// this file is NOT included by Controller.mqh, it is never called by
// any production path, and its output is never stored into the
// Controller's m_activation. InstallActivationEvidence still refuses
// production (release_producer_unavailable) and EffectiveLive is
// still Tester-only, so a capability that passes this reader —
// fixture or otherwise — grants NO Live authority by itself.
// What this reader does: it re-checks every binding field of a
// capability record against expected live EA state, in the same
// field order and with the same refusal codes as the Python mirror
// in src/az03_native/activation.py, so the logic is testable in
// both languages. What it does NOT do: verify any Ed25519 signature.
// Signature verification lives in the Python verifier
// (observe.evaluate_review / trust_record.check_activation_inputs):
// a signed final review, a current approved trust record (C5), and
// a passed certificate must all exist BEFORE an operator may issue
// a capability file. This reader is that second layer only.
// Capability format "az03-activation-v1": plain key=value lines.
// The file lives OUTSIDE Git, in the operator's private setup area,
// transported over a private channel; it is never committed, never
// contains a private key, and never contains account credentials —
// only the binding identifiers already present in the EA
// configuration, plus hashes and ids. Wiring this reader into a
// production path, and adding native signature verification, is a
// separately-reviewed future step; it must not be done by editing
// this file's checks to be looser, and no Python boolean grants
// native authority. Trading parameters, risk computation (USD1000
// per order per the plan budget), and BE logic are untouched by
// this reader: it reads no economics, no SL/TP, and no BE policy.
// Refusal codes, in check order: activation_capability_missing,
// activation_capability_version, activation_capability_malformed,
// activation_capability_missing_field, activation_revoked_type,
// activation_binding_invalid, activation_binding_mismatch,
// activation_config_mismatch, activation_build_invalid,
// activation_build_mismatch, activation_reference_invalid,
// activation_reference_mismatch, activation_generation_invalid,
// activation_generation_mismatch, activation_expires_invalid,
// activation_capability_expired, activation_certificate_not_passed,
// activation_not_allowed, activation_review_age_invalid,
// activation_review_key_revoked, activation_trust_missing,
// activation_verifier_invalid, activation_verifier_mismatch.
// A revoked-key list is a string array in native code, so a bare
// string cannot be passed at all; an empty element in the array
// refuses as activation_revoked_type (the ROUND8 bare-string rule,
// enforced by the type system here rather than a runtime check).
struct AZActivationEvidence
{
   string certificate_status,review_key_id,verifier_source_sha256;
   long review_max_age_days; bool review_max_age_present;
   AZActivationEvidence() { review_max_age_days=-1; review_max_age_present=false; }
};
bool AZActivationIsHex64(const string value)
{
   if(StringLen(value)!=64) return false;
   for(int i=0;i<64;i++)
   {
      int c=StringGetCharacter(value,i);
      if(!((c>='0' && c<='9') || (c>='a' && c<='f'))) return false;
   }
   return true;
}
bool AZActivationKnownField(const string key)
{
   return key=="id" || key=="evidence_id" || key=="binding_server" ||
      key=="binding_login" || key=="binding_symbol" || key=="binding_magic" ||
      key=="config_id" || key=="config_version" || key=="build_hash" ||
      key=="reference_hash" || key=="owner_generation" || key=="expires_server" ||
      key=="certificate_status" || key=="live_activation_allowed" ||
      key=="review_max_age_days" || key=="review_key_id" ||
      key=="verifier_source_sha256";
}
string AZActivationFieldName(const int index)
{
   if(index==0) return "id";
   if(index==1) return "evidence_id";
   if(index==2) return "binding_server";
   if(index==3) return "binding_login";
   if(index==4) return "binding_symbol";
   if(index==5) return "binding_magic";
   if(index==6) return "config_id";
   if(index==7) return "config_version";
   if(index==8) return "build_hash";
   if(index==9) return "reference_hash";
   if(index==10) return "owner_generation";
   if(index==11) return "expires_server";
   if(index==12) return "certificate_status";
   if(index==13) return "live_activation_allowed";
   if(index==14) return "review_max_age_days";
   if(index==15) return "review_key_id";
   return "verifier_source_sha256";
}
bool AZActivationGet(const string &keys[],const string &values[],const string key,string &value)
{
   for(int i=0;i<ArraySize(keys);i++) if(keys[i]==key) { value=values[i]; return true; }
   return false;
}
bool AZActivationValidateCapability(const string capability_text,const AZBinding &expected_binding,
   const string expected_config_id,const string expected_config_version,
   const string expected_build_hash,const string expected_reference_hash,
   const long expected_owner_generation,const string expected_verifier_source_sha256,
   const string &revoked_key_ids[],const long now_server,
   AZActivationCapability &out,AZActivationEvidence &evidence,AZError &error)
{
   if(StringLen(capability_text)==0)
      return AZFail(error,"activation_capability_missing","capability text is empty");
   string lines[]; int n=StringSplit(capability_text,'\n',lines);
   if(n<=0) return AZFail(error,"activation_capability_missing","capability text is empty");
   string first=lines[0];
   if(StringLen(first)>0 && StringGetCharacter(first,StringLen(first)-1)==13)
      first=StringSubstr(first,0,StringLen(first)-1);
   if(first!="az03-activation-v1")
      return AZFail(error,"activation_capability_version","first line must be exactly az03-activation-v1");
   string keys[]; string values[];
   for(int i=1;i<n;i++)
   {
      string line=lines[i];
      if(StringLen(line)>0 && StringGetCharacter(line,StringLen(line)-1)==13)
         line=StringSubstr(line,0,StringLen(line)-1);
      if(StringLen(line)==0)
      {
         if(i==n-1) continue;
         return AZFail(error,"activation_capability_malformed","every capability line must be key=value");
      }
      int eq=StringFind(line,"=");
      if(eq<0) return AZFail(error,"activation_capability_malformed","every capability line must be key=value");
      string key=StringSubstr(line,0,eq); string value=StringSubstr(line,eq+1);
      if(!AZActivationKnownField(key)) return AZFail(error,"activation_capability_malformed","unknown capability field: "+key);
      string seen=""; if(AZActivationGet(keys,values,key,seen))
         return AZFail(error,"activation_capability_malformed","duplicate capability field: "+key);
      int k=ArraySize(keys); ArrayResize(keys,k+1); ArrayResize(values,k+1); keys[k]=key; values[k]=value;
   }
   for(int f=0;f<17;f++)
   {
      string field=AZActivationFieldName(f); string value="";
      if(!AZActivationGet(keys,values,field,value) || StringLen(value)==0)
         return AZFail(error,"activation_capability_missing_field","missing capability field: "+field);
   }
   for(int r=0;r<ArraySize(revoked_key_ids);r++) if(StringLen(revoked_key_ids[r])==0)
      return AZFail(error,"activation_revoked_type","revoked_key_ids must be non-empty strings");
   AZBinding binding; string v="";
   AZActivationGet(keys,values,"binding_server",binding.server);
   AZActivationGet(keys,values,"binding_login",binding.login);
   AZActivationGet(keys,values,"binding_symbol",binding.symbol);
   AZActivationGet(keys,values,"binding_magic",binding.magic);
   if(!AZBindingValid(binding))
      return AZFail(error,"activation_binding_invalid","capability binding is not well-formed");
   if(!AZBindingSame(binding,expected_binding))
      return AZFail(error,"activation_binding_mismatch","capability binding does not match expected binding");
   string config_id=""; string config_version="";
   AZActivationGet(keys,values,"config_id",config_id);
   AZActivationGet(keys,values,"config_version",config_version);
   if(config_id!=expected_config_id || config_version!=expected_config_version)
      return AZFail(error,"activation_config_mismatch","capability config does not match expected config");
   string build_hash=""; string reference_hash="";
   AZActivationGet(keys,values,"build_hash",build_hash);
   AZActivationGet(keys,values,"reference_hash",reference_hash);
   if(!AZActivationIsHex64(build_hash))
      return AZFail(error,"activation_build_invalid","build_hash is not lowercase hex64");
   if(build_hash!=expected_build_hash)
      return AZFail(error,"activation_build_mismatch","capability build does not match expected build");
   if(!AZActivationIsHex64(reference_hash))
      return AZFail(error,"activation_reference_invalid","reference_hash is not lowercase hex64");
   if(reference_hash!=expected_reference_hash)
      return AZFail(error,"activation_reference_mismatch","capability reference does not match expected reference");
   string generation=""; AZActivationGet(keys,values,"owner_generation",generation);
   if(!AZDecimalID(generation))
      return AZFail(error,"activation_generation_invalid","owner_generation is not a non-negative integer");
   if(StringToInteger(generation)!=expected_owner_generation)
      return AZFail(error,"activation_generation_mismatch","capability owner generation does not match expected generation");
   string expires_text=""; AZActivationGet(keys,values,"expires_server",expires_text);
   if(!AZDecimalID(expires_text))
      return AZFail(error,"activation_expires_invalid","expires_server is not a non-negative integer");
   long expires=StringToInteger(expires_text);
   if(expires<=now_server)
      return AZFail(error,"activation_capability_expired","capability has expired");
   string certificate_status=""; AZActivationGet(keys,values,"certificate_status",certificate_status);
   if(certificate_status!="passed")
      return AZFail(error,"activation_certificate_not_passed","certificate status is not passed");
   string allowed=""; AZActivationGet(keys,values,"live_activation_allowed",allowed);
   if(allowed!="true")
      return AZFail(error,"activation_not_allowed","live_activation_allowed is not exactly true");
   string age_text=""; AZActivationGet(keys,values,"review_max_age_days",age_text);
   if(!AZDecimalID(age_text))
      return AZFail(error,"activation_review_age_invalid","review_max_age_days is not a non-negative integer");
   long age=StringToInteger(age_text);
   if(age>90)
      return AZFail(error,"activation_review_age_invalid","review_max_age_days is looser than the 90-day production policy");
   string review_key_id=""; AZActivationGet(keys,values,"review_key_id",review_key_id);
   for(int r=0;r<ArraySize(revoked_key_ids);r++) if(revoked_key_ids[r]==review_key_id)
      return AZFail(error,"activation_review_key_revoked","review key id is revoked");
   if(StringLen(expected_verifier_source_sha256)==0)
      return AZFail(error,"activation_trust_missing","no approved verifier-source hash was supplied");
   string verifier_hash=""; AZActivationGet(keys,values,"verifier_source_sha256",verifier_hash);
   if(!AZActivationIsHex64(verifier_hash))
      return AZFail(error,"activation_verifier_invalid","verifier_source_sha256 is not lowercase hex64");
   if(verifier_hash!=expected_verifier_source_sha256)
      return AZFail(error,"activation_verifier_mismatch","verifier source hash does not match the approved record (stale or substituted verifier copy)");
   out.binding=binding; AZActivationGet(keys,values,"id",out.id);
   AZActivationGet(keys,values,"evidence_id",out.evidence_id);
   out.config_id=config_id; out.config_version=config_version;
   out.build_hash=build_hash; out.reference_hash=reference_hash;
   out.owner_generation=StringToInteger(generation); out.expires_server=expires; out.verified=true;
   evidence.certificate_status=certificate_status; evidence.review_key_id=review_key_id;
   evidence.verifier_source_sha256=verifier_hash; evidence.review_max_age_days=age;
   evidence.review_max_age_present=true;
   return true;
}
// ROUND29 Item 2 — production activation. The dormant reader above is
// UNCHANGED (same fields, same check order, same codes). N-3
// SERIALIZATION (re-review): capability publication (P3), trust
// publication (T2), and the EA's own committed publications all
// stage through the SAME fixed basename stg.tmp in the same owner
// directory, so publications MUST be serialized — the operator
// procedure (design section 3.7 sequence: producer run, then trust
// provisioning, then Panel Review) is sequential, and a clobbered
// publication MUST be re-published through stg.tmp + rename, never
// written directly into the final basename. A clobber outcome is
// fail-closed (a swapped file fails its first-line/format/field
// checks and refuses); it can never authorize. Everything
// below is the NEW production layer specified by the re-reviewed
// design (ACCEPT WITH LIMITATIONS, rulings in its section 5):
// operator-provisioned trust file, id-form and 7-day window gates,
// the corrected clock-branch selector, the revocation latch flip
// classification, the mode-disjoint production predicate as a pure
// function (so the Tester harness can execute the production-shaped
// logic without MQL_TESTER), and the Panel preview builder. No new
// refusal code is introduced here: every code below is either an
// existing code or one of the design section 3.8 ratified codes
// (activation_mode_mismatch, activation_trust_malformed,
// activation_capability_revoked, activation_already_active,
// operating_source_unbound, activation_validity_window), and
// activation_not_confirmed is used ONLY as a health reason, never
// raised as a refusal code. No Ed25519 verification is implemented
// (design J1); the EA verifies no signature and must never claim to.
struct AZActivationTrust
{
   string verifier_source_sha256; string revoked_key_ids[]; string revoked_capability_ids[];
   AZActivationTrust() { verifier_source_sha256=""; }
};
struct AZProductionActivationSlot
{
   AZActivationCapability capability; string verifier_source_sha256; string review_key_id; bool installed;
   AZProductionActivationSlot() { verifier_source_sha256=""; review_key_id=""; installed=false; }
};
struct AZStagedActivation
{
   AZProductionActivationSlot slot; AZActivationTrust trust; bool latched_at_stage; long staged_server; bool present;
   AZStagedActivation() { latched_at_stage=false; staged_server=0; present=false; }
};
bool AZActivationIsIdValid(const string value)
{
   int n=StringLen(value);
   if(n<1 || n>128) return false;
   for(int i=0;i<n;i++)
   {
      int c=StringGetCharacter(value,i);
      if(!((c>='A' && c<='Z') || (c>='a' && c<='z') || (c>='0' && c<='9') || c=='_' || c=='-')) return false;
   }
   return true;
}
// Trust-file parser (design section 3.2 T2, re-review ruling N-4):
// whitespace handling MIRRORS the capability reader exactly — a
// single trailing CR per line is stripped and nothing else is
// trimmed, so any other whitespace stays part of the value and fails
// the hex64 / non-empty checks below. First line exactly
// az03-activation-trust-v1; then exactly one verifier line; then
// only revoked lines. A revoked line before the verifier line, a
// second verifier line, an unknown field, a non-hex64 verifier, or
// an empty revoked id refuses as activation_trust_malformed. A
// blank line is allowed only as the final line terminator, exactly
// as in the capability reader. Duplicate revoked ids are SET
// semantics (union, duplicates ignored, never an error).
bool AZActivationParseTrust(const string text,AZActivationTrust &trust,AZError &error)
{
   AZActivationTrust empty; trust=empty;
   string lines[]; int n=StringSplit(text,'\n',lines);
   if(n<=0) return AZFail(error,"activation_trust_malformed","trust text is empty");
   string first=lines[0];
   if(StringLen(first)>0 && StringGetCharacter(first,StringLen(first)-1)==13)
      first=StringSubstr(first,0,StringLen(first)-1);
   if(first!="az03-activation-trust-v1")
      return AZFail(error,"activation_trust_malformed","first line must be exactly az03-activation-trust-v1");
   bool seen_verifier=false,seen_revoked=false;
   for(int i=1;i<n;i++)
   {
      string line=lines[i];
      if(StringLen(line)>0 && StringGetCharacter(line,StringLen(line)-1)==13)
         line=StringSubstr(line,0,StringLen(line)-1);
      if(StringLen(line)==0)
      {
         if(i==n-1) continue;
         return AZFail(error,"activation_trust_malformed","every trust line must be key=value");
      }
      int eq=StringFind(line,"=");
      if(eq<0) return AZFail(error,"activation_trust_malformed","every trust line must be key=value");
      string key=StringSubstr(line,0,eq); string value=StringSubstr(line,eq+1);
      if(key=="verifier_source_sha256")
      {
         if(seen_verifier || seen_revoked)
            return AZFail(error,"activation_trust_malformed","verifier line must be exactly one and precede all revoked lines");
         if(!AZActivationIsHex64(value))
            return AZFail(error,"activation_trust_malformed","verifier_source_sha256 is not lowercase hex64");
         trust.verifier_source_sha256=value; seen_verifier=true;
      }
      else if(key=="revoked_key_id" || key=="revoked_capability_id")
      {
         if(!seen_verifier)
            return AZFail(error,"activation_trust_malformed","revoked line before the verifier line refuses");
         if(StringLen(value)==0)
            return AZFail(error,"activation_trust_malformed","revoked id must be non-empty");
         seen_revoked=true;
         if(key=="revoked_key_id")
         {
            bool dup=false; for(int r=0;r<ArraySize(trust.revoked_key_ids);r++) if(trust.revoked_key_ids[r]==value) dup=true;
            if(!dup) { int k=ArraySize(trust.revoked_key_ids); ArrayResize(trust.revoked_key_ids,k+1); trust.revoked_key_ids[k]=value; }
         }
         else
         {
            bool dup=false; for(int r=0;r<ArraySize(trust.revoked_capability_ids);r++) if(trust.revoked_capability_ids[r]==value) dup=true;
            if(!dup) { int k=ArraySize(trust.revoked_capability_ids); ArrayResize(trust.revoked_capability_ids,k+1); trust.revoked_capability_ids[k]=value; }
         }
      }
      else return AZFail(error,"activation_trust_malformed","unknown trust field: "+key);
   }
   if(!seen_verifier)
      return AZFail(error,"activation_trust_malformed","trust file requires exactly one verifier line");
   return true;
}
// 7-day code gate (design section 3.4 E6, ruling J6): install only.
// After install, the per-evaluation server_epoch < expires_server
// check is the ongoing bound; this window grants no extra life.
bool AZActivationWindowOk(const long expires_server,const long now_server)
{
   return expires_server>now_server && expires_server-now_server<=604800;
}
// Corrected clock-branch selector (design section 3.6, R-1): the OR
// is the whole point — either an operating frame OR a committed
// checkpoint selects operating, so a v1 snapshot CANNOT deselect
// operating once a checkpoint exists.
bool AZClockBranchOperating(const AZServiceSnapshot &service,const bool operating_present)
{
   return AZServiceHasOperating(service) || operating_present;
}
// Revocation/trust-loss flip classification (design sections 3.2 T4
// and 3.4 E4/E7). Returns "" when there is no flip. The caller
// latches ONLY when a production slot is installed: with no slot
// installed this returns "" regardless of trust content, so a
// pre-activation restore, absence, or malformation never latches.
// When trust_present is false, trust_error_code carries the
// read/parse failure code (activation_trust_missing or
// activation_trust_malformed) and THAT code is the flip reason.
string AZProductionTrustFlipCode(const bool slot_installed,const bool trust_present,const string trust_error_code,
   const AZActivationTrust &trust,const AZProductionActivationSlot &slot)
{
   if(!slot_installed) return "";
   if(!trust_present) return trust_error_code;
   for(int r=0;r<ArraySize(trust.revoked_key_ids);r++) if(trust.revoked_key_ids[r]==slot.review_key_id)
      return "activation_review_key_revoked";
   for(int r=0;r<ArraySize(trust.revoked_capability_ids);r++) if(trust.revoked_capability_ids[r]==slot.capability.id)
      return "activation_capability_revoked";
   if(trust.verifier_source_sha256!=slot.verifier_source_sha256)
      return "activation_verifier_mismatch";
   return "";
}
// Production-mode loader gate (design section 3.3 C2, narrowed per
// J7): the production loader MUST NOT run in Tester at all. The
// vacuous "Tester install in production" half is deleted because
// InstallActivationEvidence already refuses outside Tester.
bool AZProductionLoaderModeOk(const bool is_tester,AZError &error)
{
   if(is_tester) return AZFail(error,"activation_mode_mismatch","production loader must not run in Tester");
   return true;
}
// The production predicate as a pure function (design section 3.5).
// The Controller computes every input from live state and passes the
// clock result (clock_ok + clock_code) from ClockAuthorized; this
// function itself performs no clock, account, or file access, so the
// Tester harness can execute production-shaped evaluations. Reason
// mapping: a specific failing code where the design names one;
// observe_release_pending for waiting/default states (no slot, no
// Live request, not-ready account), never a generic mask over a
// specific activation failure. The latched reason is the flip code
// recorded when the latch was set (E7); it is passed in, never
// invented here.
struct AZProductionLiveInputs
{
   bool slot_installed,verified,latched,binding_same,config_same,build_same,reference_same,generation_same,owner_held;
   bool key_revoked,capability_revoked,trust_present,requested_live,config_confirmed,runtime_ready,waiting_account;
   bool account_connected,poisoned,clock_ok,currency_ok,margin_ok;
   string id,evidence_id,latched_reason,trust_verifier,slot_verifier,clock_code;
   long server_epoch,expires_server;
   AZProductionLiveInputs() { slot_installed=false; verified=false; latched=false; binding_same=false; config_same=false; build_same=false; reference_same=false; generation_same=false; owner_held=false; key_revoked=false; capability_revoked=false; trust_present=false; requested_live=false; config_confirmed=false; runtime_ready=false; waiting_account=false; account_connected=false; poisoned=false; clock_ok=false; currency_ok=true; margin_ok=true; server_epoch=0; expires_server=0; }
};
// Both authority paths share these operational gates. Authority alone never
// replaces current clock, configuration, account or runtime readiness.
bool AZLiveOperationalEvaluate(const AZProductionLiveInputs &inputs,string &reason)
{
   reason="";
   if(!inputs.requested_live) { reason="observe_release_pending"; return false; }
   if(!inputs.config_confirmed) { reason="configuration_missing"; return false; }
   if(inputs.poisoned) { reason="controller_storage_or_startup"; return false; }
   if(!inputs.runtime_ready || inputs.waiting_account || !inputs.account_connected) { reason="observe_release_pending"; return false; }
   if(!inputs.clock_ok) { reason=StringLen(inputs.clock_code)>0 ? inputs.clock_code : "clock_live_source_or_status"; return false; }
   if(!inputs.currency_ok || !inputs.margin_ok) { reason="controller_binding_changed"; return false; }
   return true;
}
bool AZProductionLiveEvaluate(const AZProductionLiveInputs &inputs,string &reason)
{
   reason="";
   // Latched is checked BEFORE installed, deliberately: a latched
   // slot is always cleared in the same Drive (E7), so installed-
   // first would mask the flip code with the default reason. The
   // predicate OUTCOME is identical either way (false); E7 requires
   // the health reason to be the latched flip code, so the latched
   // reason wins whenever the latch is set.
   if(inputs.latched) { reason=StringLen(inputs.latched_reason)>0 ? inputs.latched_reason : "observe_release_pending"; return false; }
   if(!inputs.slot_installed) { reason="observe_release_pending"; return false; }
   if(!inputs.verified) { reason="activation_capability_malformed"; return false; }
   if(StringLen(inputs.id)==0 || StringLen(inputs.evidence_id)==0 || !AZActivationIsIdValid(inputs.id) || !AZActivationIsIdValid(inputs.evidence_id))
      { reason="activation_capability_malformed"; return false; }
   if(!inputs.binding_same) { reason="activation_binding_mismatch"; return false; }
   if(!inputs.config_same) { reason="activation_config_mismatch"; return false; }
   if(!inputs.build_same) { reason="activation_build_mismatch"; return false; }
   if(!inputs.reference_same) { reason="activation_reference_mismatch"; return false; }
   if(!inputs.generation_same) { reason="activation_generation_mismatch"; return false; }
   if(!inputs.owner_held) { reason="owner_not_held"; return false; }
   if(!(inputs.server_epoch<inputs.expires_server)) { reason="activation_capability_expired"; return false; }
   if(inputs.key_revoked) { reason="activation_review_key_revoked"; return false; }
   if(inputs.capability_revoked) { reason="activation_capability_revoked"; return false; }
   if(!inputs.trust_present) { reason="activation_trust_missing"; return false; }
   if(inputs.trust_verifier!=inputs.slot_verifier) { reason="activation_verifier_mismatch"; return false; }
   return AZLiveOperationalEvaluate(inputs,reason);
}
// Panel preview builder (design sections 3.3 C3/C7): built from the
// staged slot, never from the file, so the preview cannot diverge
// from what Confirm revalidates. The FULL 64-hex verifier hash is
// displayed; a truncated hash MUST NOT appear anywhere. Build and
// reference hashes appear as first-16 prefixes only (full hashes
// are already in configuration/state); the verifier hash is a tree
// hash, not a secret, and is journaled in full at Confirm (C5).
string AZProductionActivationPreview(const AZProductionActivationSlot &slot,const AZActivationTrust &trust,const long now_server)
{
   return "activation id="+slot.capability.id+" evidence_id="+slot.capability.evidence_id+
      " binding="+slot.capability.binding.server+"/"+slot.capability.binding.login+"/"+slot.capability.binding.symbol+"/"+slot.capability.binding.magic+
      " config="+slot.capability.config_id+"/"+slot.capability.config_version+
      " build="+StringSubstr(slot.capability.build_hash,0,16)+" reference="+StringSubstr(slot.capability.reference_hash,0,16)+
      " generation="+IntegerToString(slot.capability.owner_generation)+
      " expires_server="+IntegerToString(slot.capability.expires_server)+" ("+TimeToString((datetime)slot.capability.expires_server,TIME_DATE|TIME_SECONDS)+")"+
      " review_key_id="+slot.review_key_id+" verifier_source_sha256="+slot.verifier_source_sha256+
      " revoked_keys="+IntegerToString(ArraySize(trust.revoked_key_ids))+" revoked_capabilities="+IntegerToString(ArraySize(trust.revoked_capability_ids))+
      " window_seconds="+IntegerToString(slot.capability.expires_server-now_server)+" window_ok="+(AZActivationWindowOk(slot.capability.expires_server,now_server) ? "true" : "false")+
      " COMPARE the full verifier hash character-for-character against the independently obtained C5 record before Confirm; Confirm attests to that comparison.";
}
// Owner-directory text read for the production loader (C1): reads
// ONLY the exact basename passed in; stg.tmp and consumed files are
// never activation inputs because the caller never passes those
// names. Absent/unreadable refuses with the caller-supplied missing
// code (activation_trust_missing for the trust file,
// activation_capability_missing for the capability file).
bool AZActivationReadOwnerText(const string directory,const string basename,const string missing_code,string &text,AZError &error)
{
   string path=directory+basename;
   if(!FileIsExist(path,FILE_COMMON)) return AZFail(error,missing_code,"owner file absent: "+basename);
   int h=FileOpen(path,FILE_COMMON|FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE,0,CP_UTF8);
   if(h==INVALID_HANDLE) return AZFail(error,missing_code,"owner file unreadable: "+basename);
   text="";
   while(!FileIsEnding(h)) text+=FileReadString(h)+"\n";
   FileClose(h); return true;
}
// C6 consume rename (best-effort): authority is the in-memory slot,
// never the file, so a failed rename never un-installs; the caller
// journals a warning event when this returns false. Deliberately
// no AZError code is set here: a consume failure is NOT a refusal
// and MUST NOT invent a refusal code (design section 3.8 closure).
bool AZActivationConsumeFile(const string directory,const string id)
{
   string from=directory+"activation-capability.txt";
   string to=directory+"activation-capability.consumed-"+id+".txt";
   if(!FileIsExist(from,FILE_COMMON)) return false;
   return FileMove(from,FILE_COMMON,to,FILE_COMMON|FILE_REWRITE);
}
#endif

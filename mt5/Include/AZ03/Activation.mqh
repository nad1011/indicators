#ifndef AZ03_ACTIVATION_MQH
#define AZ03_ACTIVATION_MQH
#include "Types.mqh"
#include "Ownership.mqh"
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
#endif

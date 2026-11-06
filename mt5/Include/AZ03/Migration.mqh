//+------------------------------------------------------------------+
//| Migration.mqh — Task 14 native migration importer, checkpoint,   |
//| Panel commit receipt and restart republication.                  |
//|                                                                  |
//| Flow (Observe only, never Live, never a cutover):                |
//|  prepared -> fenced -> staged (Python apply-observe, under the   |
//|  shared cross-home guard) -> imported_observe (this importer,    |
//|  via an explicit Panel action, then a journal commit) ->         |
//|  committed_native (explicit Panel commit action, then a journal   |
//|  commit, then migration.commit.json). Python finalize-observe    |
//|  only mirrors that committed receipt; it creates no receipt.     |
//|                                                                  |
//| Import-once semantics: the importer refuses when the in-memory   |
//| checkpoint phase is already set, or when migration.checkpoint.   |
//| bin already exists in the bound directory. A second import is    |
//| never silently re-applied and never bumps a generation by hand:  |
//| journal sequence/generation are journal-authoritative (Stamp    |
//| after Commit). The importer only anticipates the next journal    |
//| sequence (current sequence + 1) as imported_sequence. A schema-1 |
//| journal payload is rejected by CAZJournal; it is never reset.   |
//| No trading, no chart/AlgoTrading activation, nothing deleted,    |
//| no order closed. Full hash/binding/flat/evidence verification    |
//| runs in Python before apply-observe stages the handoff; the     |
//| native importer re-verifies schema, staged state, binding,      |
//| artifact/projection SHA256 and the typed projection bytes.       |
//+------------------------------------------------------------------+
#ifndef AZ03_MIGRATION_MQH
#define AZ03_MIGRATION_MQH
#include "StateCodec.mqh"
#include "Wire.mqh"
#include "Services/Json.mqh"

// Explicit native cutover is mandatory for operator-approved production Live.
bool AZMigrationHash(const string value)
{
   if(StringLen(value)!=64) return false;
   for(int i=0;i<64;i++) { int c=StringGetCharacter(value,i); if(!((c>='0' && c<='9') || (c>='a' && c<='f'))) return false; }
   return true;
}
bool AZMigrationLiveReady(const AZState &state,const string reference,AZError &error)
{
   AZMigrationCheckpoint m=state.migration;
   if(m.version!="az03-migration-checkpoint-v1" || m.phase!="committed_native" || m.commit_sequence<=0 || m.commit_generation<=0 ||
      m.commit_sequence>=9007199254740992 || m.commit_generation>=9007199254740992 ||
      !AZMigrationHash(m.artifact_hash) || !AZMigrationHash(m.projection_sha256) || !AZMigrationHash(m.source_archive_sha256) ||
      m.reference_sha256!=reference || StringLen(m.source_home)==0)
      return AZFail(error,"operator_migration_required","complete the native Import / Commit handoff first");
   return true;
}

string AZMigrationDirectory(const string directory)
{
   if(StringLen(directory)==0) return "";
   if(StringSubstr(directory,StringLen(directory)-1)!="/") return directory+"/";
   return directory;
}
bool AZMigrationReadCommon(const string path,uchar &bytes[],AZError &error)
{
   int handle=FileOpen(path,FILE_BIN|FILE_COMMON|FILE_READ|FILE_SHARE_READ);
   if(handle==INVALID_HANDLE) return AZFail(error,"migration_missing","migration file missing: "+path);
   ulong size=FileSize(handle);
   if(size>67108864 || ArrayResize(bytes,(int)size)!=(int)size)
   { FileClose(handle); return AZFail(error,"migration_size","migration file oversized"); }
   bool ok=FileReadArray(handle,bytes,0,(int)size)==size;
   FileClose(handle);
   if(!ok) return AZFail(error,"migration_read","migration file partial read");
   return true;
}
bool AZMigrationReadText(const string path,string &text,AZError &error)
{
   uchar bytes[]; if(!AZMigrationReadCommon(path,bytes,error)) return false;
   text=CharArrayToString(bytes,0,ArraySize(bytes),CP_UTF8); return true;
}
// Use the same bounded strict parser as the native services. It decodes Windows
// paths/escaped strings and rejects duplicate keys and malformed scalar values.
// Binding fields are taken only from the explicit binding object; unrelated
// nested metadata and root aliases cannot substitute for that identity.
int AZMigrationJsonNode(CAZServiceJson &json,const string key)
{
   if(key=="server" || key=="login" || key=="symbol" || key=="magic")
   {
      int binding=json.Find(0,"binding");
      if(json.Type(binding)!="object") return -1;
      return json.Find(binding,key);
   }
   return json.Find(0,key);
}
bool AZMigrationJsonText(const string content,const string key,string &value,AZError &error)
{
   CAZServiceJson json;
   if(!json.Parse(content) || json.Type(0)!="object")
      return AZFail(error,"migration_field","migration JSON object malformed");
   int node=AZMigrationJsonNode(json,key);
   if(json.Type(node)!="string") return AZFail(error,"migration_field","migration string field missing: "+key);
   value=json.Text(node); return true;
}
// Absence is allowed; a present non-string halt is explicitly non-empty so
// the caller fails closed instead of treating invalid evidence as unhalted.
bool AZMigrationJsonOptionalText(const string content,const string key,string &value,bool &present,AZError &error)
{
   present=false; value="";
   CAZServiceJson json;
   if(!json.Parse(content) || json.Type(0)!="object")
      return AZFail(error,"migration_field","migration JSON object malformed");
   int node=AZMigrationJsonNode(json,key);
   if(node<0) return true;
   present=true; value=json.Type(node)=="string" ? json.Text(node) : "non-string";
   return true;
}
bool AZMigrationJsonLong(const string content,const string key,long &value,AZError &error)
{
   CAZServiceJson json;
   if(!json.Parse(content) || json.Type(0)!="object" || !json.Integer(0,key,value))
      return AZFail(error,"migration_field","migration nonnegative integer field invalid: "+key);
   return true;
}
bool AZMigrationCheckpointBytes(const AZMigrationCheckpoint &checkpoint,uchar &bytes[],AZError &error)
{
   if(checkpoint.version!="az03-migration-checkpoint-v1")
      return AZFail(error,"migration_checkpoint_version","migration checkpoint version mismatch");
   CAZBinaryIO io; AZMigrationCheckpoint copy=checkpoint;
   if(!AZStateCodeAZMigrationCheckpoint(io,copy) || !io.Bytes(bytes))
      return AZFail(error,"migration_checkpoint_encode","migration checkpoint encoding failed");
   return true;
}
bool AZMigrationWriteBytes(const string path,const uchar &bytes[],AZError &error)
{
   int handle=FileOpen(path,FILE_BIN|FILE_COMMON|FILE_WRITE);
   if(handle==INVALID_HANDLE) return AZFail(error,"migration_write","cannot write migration file: "+path);
   ResetLastError();
   bool ok=FileWriteArray(handle,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes);
   FileFlush(handle); ok=ok && GetLastError()==0; FileClose(handle);
   if(!ok) return AZFail(error,"migration_write","migration file write/flush failed: "+path);
   return true;
}
bool AZMigrationWriteText(const string path,const string text,AZError &error)
{
   uchar bytes[]; StringToCharArray(text,bytes,0,WHOLE_ARRAY,CP_UTF8);
   if(ArraySize(bytes)>0) ArrayResize(bytes,ArraySize(bytes)-1);
   string tmp=path+".tmp";
   if(!AZMigrationWriteBytes(tmp,bytes,error)) return false;
   if(!FileMove(tmp,FILE_COMMON,path,FILE_COMMON|FILE_REWRITE))
      return AZFail(error,"migration_write","migration publication failed: "+path);
   return true;
}
bool AZMigrationWriteCheckpoint(const string directory,const AZMigrationCheckpoint &checkpoint,AZError &error)
{
   string path=AZMigrationDirectory(directory)+"migration.checkpoint.bin";
   uchar bytes[]; if(!AZMigrationCheckpointBytes(checkpoint,bytes,error)) return false;
   if(FileIsExist(path,FILE_COMMON))
   {
      uchar existing[]; if(!AZMigrationReadCommon(path,existing,error)) return false;
      if(ArraySize(existing)!=ArraySize(bytes)) return AZFail(error,"migration_checkpoint_conflict","existing migration checkpoint differs");
      for(int i=0;i<ArraySize(bytes);i++) if(existing[i]!=bytes[i])
         return AZFail(error,"migration_checkpoint_conflict","existing migration checkpoint differs");
      return true;
   }
   return AZMigrationWriteBytes(path,bytes,error);
}
// Typed projection decoder. Field order is the CAZBinaryIO contract in
// CONTINUE-HERE: version, binding, canonical source hashes, consumed rows,
// attempts rows, last-close tail. No ID is rewritten; an attempt setup_id
// keeps the original attempt string, utc is empty and status is
// legacy_recorded. Absent last-close is exactly false/null/""/0/0/""/"".
bool AZMigrationDecodeProjection(const uchar &bytes[],AZBinding &binding,string &source_home,string &reference_sha256,
   string &source_archive_sha256,AZConsumedRegion &consumed[],AZAttempt &attempts[],AZMigrationCheckpoint &tail,AZError &error)
{
   CAZBinaryIO io; io.Decode(bytes); string version;
   if(!io.Text(version) || version!="az03-migration-projection-v1")
      return AZFail(error,"migration_projection_schema","migration projection version mismatch");
   if(!io.Text(binding.server) || !io.Text(binding.login) || !io.Text(binding.symbol) || !io.Text(binding.magic))
      return AZFail(error,"migration_projection","migration projection binding incomplete");
   if(!io.Text(source_home) || !io.Text(reference_sha256) || !io.Text(source_archive_sha256))
      return AZFail(error,"migration_projection","migration projection source identity incomplete");
   int n_consumed=0; if(!io.Int(n_consumed) || n_consumed<0 || n_consumed>100000)
      return AZFail(error,"migration_projection","migration projection consumed count invalid");
   ArrayResize(consumed,0);
   for(int i=0;i<n_consumed;i++)
   {
      AZConsumedRegion row; string structure; bool was_null=false;
      if(!io.Text(row.region_id) || !io.Text(row.setup_id) || !io.Text(row.evidence_id) || !io.Text(structure) ||
         !io.Bool(was_null) || !io.Double(row.low) || !io.Double(row.high) || !io.Long(row.entered) || !io.Text(row.utc))
         return AZFail(error,"migration_projection","migration projection consumed row incomplete");
      row.structure_id=structure;
      if(StringLen(row.region_id)==0 || StringLen(row.setup_id)==0 || StringLen(row.evidence_id)==0 ||
         row.low<=0 || row.low>row.high || row.entered<=0 || StringLen(row.utc)==0)
         return AZFail(error,"migration_projection","migration projection consumed row invalid");
      for(int j=0;j<i;j++) if(consumed[j].region_id==row.region_id)
         return AZFail(error,"migration_projection","duplicate legacy region ID");
      int n=ArraySize(consumed); ArrayResize(consumed,n+1); consumed[n]=row;
   }
   int n_attempts=0; if(!io.Int(n_attempts) || n_attempts<0 || n_attempts>100000)
      return AZFail(error,"migration_projection","migration projection attempts count invalid");
   ArrayResize(attempts,0);
   for(int i=0;i<n_attempts;i++)
   {
      AZAttempt row;
      if(!io.Text(row.id) || !io.Text(row.setup_id) || !io.Text(row.utc) || !io.Text(row.status))
         return AZFail(error,"migration_projection","migration projection attempt row incomplete");
      if(StringLen(row.id)==0 || StringLen(row.setup_id)==0 || row.utc!="" || row.status!="legacy_recorded")
         return AZFail(error,"migration_projection","migration projection attempt row invalid");
      for(int j=0;j<i;j++) if(attempts[j].id==row.id)
         return AZFail(error,"migration_projection","duplicate legacy attempt ID");
      int n=ArraySize(attempts); ArrayResize(attempts,n+1); attempts[n]=row;
   }
   if(!io.Bool(tail.has_last_close) || !io.Text(tail.original_last_close_json) || !io.Text(tail.last_close_utc_text) ||
      !io.Long(tail.last_close_utc) || !io.Long(tail.last_close_server) || !io.Text(tail.clock_map_id) || !io.Text(tail.clock_map_hash))
      return AZFail(error,"migration_projection","migration projection last-close tail incomplete");
   if(tail.has_last_close)
   {
      if(StringLen(tail.original_last_close_json)==0 || StringLen(tail.last_close_utc_text)==0 || tail.last_close_utc<=0 ||
         tail.last_close_server<=0 || StringLen(tail.clock_map_id)==0 || StringLen(tail.clock_map_hash)==0)
         return AZFail(error,"migration_projection","migration projection last-close invalid");
   }
   else if(tail.original_last_close_json!="null" || tail.last_close_utc_text!="" || tail.last_close_utc!=0 ||
      tail.last_close_server!=0 || tail.clock_map_id!="" || tail.clock_map_hash!="")
      return AZFail(error,"migration_projection","migration projection absent last-close must be null/empty/zero");
   if(!io.End()) return AZFail(error,"migration_projection","migration projection trailing bytes");
   return true;
}
bool AZImportMigration(const string directory,AZState &state,AZError &error)
{
   string root=AZMigrationDirectory(directory);
   if(StringLen(root)==0) return AZFail(error,"migration_directory","bound migration directory required");
   if(StringLen(state.migration.phase)>0)
      return AZFail(error,"migration_already_imported","migration already imported; second import refused");
   if(state.controls.requested_mode!="Observe")
      return AZFail(error,"migration_mode","migration import requires Observe mode");
   if(ArraySize(state.positions)>0 || ArraySize(state.intents)>0 || ArraySize(state.manual)>0 ||
      ArraySize(state.consumed_regions)>0 || ArraySize(state.attempts)>0)
      return AZFail(error,"migration_state_not_fresh","migration import requires a flat fresh native state");
   if(!AZBindingValid(state.envelope.binding))
      return AZFail(error,"migration_binding","native state binding incomplete");
   if(FileIsExist(root+"migration.checkpoint.bin",FILE_COMMON))
      return AZFail(error,"migration_already_imported","existing migration checkpoint; second import refused");
   if(FileIsExist(root+"migration.halt",FILE_COMMON))
      return AZFail(error,"migration_halted","halt-marked migration refused");
   string marker;
   if(!AZMigrationReadText(root+"migration.staged.json",marker,error)) return false;
   // Fix round B2/I1: schema, state and halt are exact FIELD values, not
   // substrings. A marker whose schema is wrong but whose source_home
   // contains "az03.migration.v1", or whose state is "prepared" but whose
   // source_home contains "\"staged\"", is refused here. A halt field
   // is refused whenever it is present and non-empty, compact
   // ("halt":"stop") or spaced ("halt": "stop"); an absent halt, or a
   // halt that is exactly empty, is not a refusal. The migration.halt
   // FILE check above is unchanged and unaffected.
   string marker_schema,marker_state,halt_value; bool halt_present=false;
   if(!AZMigrationJsonText(marker,"schema",marker_schema,error) || marker_schema!="az03.migration.v1")
      return AZFail(error,"migration_schema","migration schema mismatch");
   if(!AZMigrationJsonText(marker,"state",marker_state,error) || marker_state!="staged")
      return AZFail(error,"migration_not_staged","migration handoff is not staged");
   if(!AZMigrationJsonOptionalText(marker,"halt",halt_value,halt_present,error)) return false;
   if(halt_present && StringLen(halt_value)>0)
      return AZFail(error,"migration_halted","halted migration refused");
   AZBinding staged_binding; string artifact_hash,projection_sha256,source_home,reference_sha256,source_archive_sha256,mode;
   if(!AZMigrationJsonText(marker,"server",staged_binding.server,error) ||
      !AZMigrationJsonText(marker,"login",staged_binding.login,error) ||
      !AZMigrationJsonText(marker,"symbol",staged_binding.symbol,error) ||
      !AZMigrationJsonText(marker,"magic",staged_binding.magic,error) ||
      !AZMigrationJsonText(marker,"artifact_hash",artifact_hash,error) ||
      !AZMigrationJsonText(marker,"projection_sha256",projection_sha256,error) ||
      !AZMigrationJsonText(marker,"source_home",source_home,error) ||
      !AZMigrationJsonText(marker,"reference_sha256",reference_sha256,error) ||
      !AZMigrationJsonText(marker,"source_archive_sha256",source_archive_sha256,error) ||
      !AZMigrationJsonText(marker,"mode",mode,error))
      return false;
   if(!AZBindingSame(staged_binding,state.envelope.binding) || mode!="Observe" ||
      StringLen(artifact_hash)!=64 || StringLen(projection_sha256)!=64)
      return AZFail(error,"migration_binding","staged migration binding/mode/hash mismatch");
   uchar artifact_bytes[],projection_bytes[]; string artifact_digest,projection_digest;
   if(!AZMigrationReadCommon(root+"migration.artifact.json",artifact_bytes,error) ||
      !AZMigrationReadCommon(root+"migration.projection.bin",projection_bytes,error) ||
      !AZBinaryDigest(artifact_bytes,artifact_digest) || !AZBinaryDigest(projection_bytes,projection_digest))
      return false;
   if(artifact_digest!=artifact_hash || projection_digest!=projection_sha256)
      return AZFail(error,"migration_hash","staged artifact/projection hash changed; import refused");
   AZBinding projection_binding; string projection_home,projection_reference,projection_archive;
   AZConsumedRegion consumed[]; AZAttempt attempts[]; AZMigrationCheckpoint tail;
   if(!AZMigrationDecodeProjection(projection_bytes,projection_binding,projection_home,projection_reference,projection_archive,
      consumed,attempts,tail,error)) return false;
   if(!AZBindingSame(projection_binding,state.envelope.binding) || projection_home!=source_home ||
      projection_reference!=reference_sha256 || projection_archive!=source_archive_sha256)
      return AZFail(error,"migration_projection_identity","projection identity differs from staged marker");
   ArrayResize(state.consumed_regions,ArraySize(consumed));
   for(int i=0;i<ArraySize(consumed);i++) state.consumed_regions[i]=consumed[i];
   ArrayResize(state.attempts,ArraySize(attempts));
   for(int i=0;i<ArraySize(attempts);i++) state.attempts[i]=attempts[i];
   AZMigrationCheckpoint checkpoint;
   checkpoint.source_home=source_home; checkpoint.artifact_hash=artifact_hash;
   checkpoint.reference_sha256=reference_sha256; checkpoint.source_archive_sha256=source_archive_sha256;
   checkpoint.projection_sha256=projection_sha256; checkpoint.phase="imported_observe";
   // Journal-authoritative anticipation only: the caller's Commit assigns
   // this sequence; the importer never fabricates a generation.
   checkpoint.imported_sequence=state.journal.sequence+1;
   checkpoint.import_generation=state.journal.owner_generation;
   checkpoint.commit_sequence=0; checkpoint.commit_generation=0;
   checkpoint.has_last_close=tail.has_last_close;
   checkpoint.original_last_close_json=tail.has_last_close ? tail.original_last_close_json : "null";
   checkpoint.last_close_utc_text=tail.last_close_utc_text;
   checkpoint.last_close_utc=tail.last_close_utc; checkpoint.last_close_server=tail.last_close_server;
   checkpoint.clock_map_id=tail.clock_map_id; checkpoint.clock_map_hash=tail.clock_map_hash;
   state.migration=checkpoint;
   return true;
}
// Panel commit readiness: imported_observe only, flat everywhere, Observe mode.
bool AZMigrationCommitReady(const AZState &state,const AZAccountSnapshot &account,AZError &error)
{
   if(state.migration.phase!="imported_observe")
      return AZFail(error,"migration_not_imported","Panel commit requires a successful Observe import first");
   if(state.controls.requested_mode!="Observe")
      return AZFail(error,"migration_mode","Panel commit requires Observe mode");
   if(ArraySize(state.positions)>0 || ArraySize(state.intents)>0 || ArraySize(account.positions)>0 || ArraySize(account.orders)>0)
      return AZFail(error,"migration_not_flat","Panel commit requires flat native and broker inventory");
   for(int i=0;i<ArraySize(state.manual);i++)
      if(state.manual[i].amendment_phase=="unknown")
         return AZFail(error,"migration_unresolved_amendment","Panel commit requires no unresolved manual amendment");
   return true;
}
string AZMigrationReceiptJson(const AZState &state,const string build_hash,const string journal_payload_sha256,const string checkpoint_sha256)
{
   AZMigrationCheckpoint c=state.migration; AZBinding b=state.envelope.binding;
   return "{\"schema\":\"az03.migration.commit.v1\",\"state\":\"committed_native\",\"mode\":\"Observe\",\"binding\":{\"server\":"+AZJsonString(b.server)+
      ",\"login\":"+AZJsonString(b.login)+",\"symbol\":"+AZJsonString(b.symbol)+",\"magic\":"+AZJsonString(b.magic)+
      "},\"source_home\":"+AZJsonString(c.source_home)+",\"artifact_hash\":"+AZJsonString(c.artifact_hash)+
      ",\"reference_sha256\":"+AZJsonString(c.reference_sha256)+",\"source_archive_sha256\":"+AZJsonString(c.source_archive_sha256)+
      ",\"projection_sha256\":"+AZJsonString(c.projection_sha256)+",\"build_hash\":"+AZJsonString(build_hash)+
      ",\"owner_generation\":"+IntegerToString(state.journal.owner_generation)+
      ",\"journal_sequence\":"+IntegerToString(state.journal.sequence)+
      ",\"commit_sequence\":"+IntegerToString(c.commit_sequence)+
      ",\"commit_generation\":"+IntegerToString(c.commit_generation)+
      ",\"journal_payload_sha256\":"+AZJsonString(journal_payload_sha256)+
      ",\"checkpoint_sha256\":"+AZJsonString(checkpoint_sha256)+"}";
}
// Writes (or republishes after restart) the commit receipt. The ORIGINAL
// commit identity (artifact hash, commit_sequence, commit_generation) is
// never rewritten: an existing receipt with a different commit identity
// refuses. Only the current journal_sequence/owner_generation/payload
// digest may advance, and only after a current-generation journal record
// has been appended by the caller.
bool AZWriteMigrationReceipt(const string directory,const AZState &state,const string build_hash,
   const string journal_payload_sha256,AZError &error)
{
   if(state.migration.phase!="committed_native" || state.migration.commit_sequence<=0 || state.migration.commit_generation<=0 ||
      StringLen(build_hash)!=64 || StringLen(journal_payload_sha256)!=64)
      return AZFail(error,"migration_receipt_identity","committed migration identity/build/payload digest required");
   string root=AZMigrationDirectory(directory),receipt_path=root+"migration.commit.json";
   uchar checkpoint_bytes[]; string checkpoint_digest;
   if(!AZMigrationCheckpointBytes(state.migration,checkpoint_bytes,error) ||
      !AZBinaryDigest(checkpoint_bytes,checkpoint_digest)) return false;
   if(FileIsExist(receipt_path,FILE_COMMON))
   {
      string existing; if(!AZMigrationReadText(receipt_path,existing,error)) return false;
      long old_commit_sequence=0,old_commit_generation=0; string old_artifact;
      if(!AZMigrationJsonLong(existing,"commit_sequence",old_commit_sequence,error) ||
         !AZMigrationJsonLong(existing,"commit_generation",old_commit_generation,error) ||
         !AZMigrationJsonText(existing,"artifact_hash",old_artifact,error)) return false;
      if(old_commit_sequence!=state.migration.commit_sequence || old_commit_generation!=state.migration.commit_generation ||
         old_artifact!=state.migration.artifact_hash)
         return AZFail(error,"migration_receipt_conflict","existing receipt commit identity differs; never rewritten");
   }
   string receipt=AZMigrationReceiptJson(state,build_hash,journal_payload_sha256,checkpoint_digest);
   if(!AZMigrationWriteText(receipt_path,receipt,error)) return false;
   uchar receipt_bytes[]; StringToCharArray(receipt,receipt_bytes,0,WHOLE_ARRAY,CP_UTF8);
   if(ArraySize(receipt_bytes)>0) ArrayResize(receipt_bytes,ArraySize(receipt_bytes)-1);
   string receipt_digest; if(!AZBinaryDigest(receipt_bytes,receipt_digest)) return AZFail(error,"migration_receipt_hash","receipt digest failed");
   string marker="{\"schema\":1,\"sha256\":"+AZJsonString(receipt_digest)+
      ",\"sequence\":"+IntegerToString(state.journal.sequence)+
      ",\"owner_generation\":"+IntegerToString(state.journal.owner_generation)+"}";
   return AZMigrationWriteText(receipt_path+".commit",marker,error);
}
#endif

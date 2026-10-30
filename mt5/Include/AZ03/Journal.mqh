#ifndef AZ03_JOURNAL_MQH
#define AZ03_JOURNAL_MQH
#include "StateCodec.mqh"
#include "OperatingClock.mqh"
#include "Ownership.mqh"
#include "Regions.mqh"
#include "Feed.mqh"
#include "Wire.mqh"
// Injectable file boundary: production uses real CommonFiles append/flush. Fault
// fixtures override only writes/flushes while retaining the actual disk file.
class CAZJournalFile
{
protected:
   int m_handle; string m_name;
public:
   CAZJournalFile() { m_handle=INVALID_HANDLE; }
   ~CAZJournalFile() { Close(); }
   bool Open(const string name)
   {
      if(m_handle!=INVALID_HANDLE) return m_name==name;
      m_name=name;
      // A session permits readers but denies every other writer and deletion.
      m_handle=FileOpen(name,FILE_BIN|FILE_COMMON|FILE_READ|FILE_WRITE|FILE_SHARE_READ);
      return m_handle!=INVALID_HANDLE && FileSeek(m_handle,0,SEEK_END);
   }
   ulong Size() { return m_handle==INVALID_HANDLE ? 0 : FileSize(m_handle); }
   bool TipMatches(const ulong size,const ulong start,const long sequence,const long generation,const string digest)
   {
      if(m_handle==INVALID_HANDLE || FileSize(m_handle)!=size) return false;
      if(sequence==0) return size==0 && FileSeek(m_handle,0,SEEK_END);
      if(start>size || size-start<108 || !FileSeek(m_handle,(long)start,SEEK_SET)) return false;
      long tag=FileReadLong(m_handle),seq=FileReadLong(m_handle),gen=FileReadLong(m_handle);
      int length=FileReadInteger(m_handle,INT_VALUE); uchar bytes[]; ArrayResize(bytes,64);
      if(tag!=0x415A30334A4E4C31 || seq!=sequence || gen!=generation || length<=0 ||
         size-start!=(ulong)length+108 || FileReadArray(m_handle,bytes,0,64)!=64 ||
         CharArrayToString(bytes,0,64,CP_UTF8)!=digest || !FileSeek(m_handle,(long)size-16,SEEK_SET)) return false;
      long marker=FileReadLong(m_handle),committed=FileReadLong(m_handle);
      return marker==0x415A3033434F4D31 && committed==sequence && FileSeek(m_handle,0,SEEK_END);
   }
   virtual bool Write(const uchar &bytes[])
   { return m_handle!=INVALID_HANDLE && FileWriteArray(m_handle,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes); }
   virtual bool Flush()
   { if(m_handle==INVALID_HANDLE) return false; ResetLastError(); FileFlush(m_handle); return GetLastError()==0; }
   void Close() { if(m_handle!=INVALID_HANDLE) FileClose(m_handle); m_handle=INVALID_HANDLE; }
};
bool AZJournalStateValid(const AZState &state,const AZBinding &binding,AZError &error)
{
   if(state.envelope.version!="az03-native-v1" || state.envelope.kind!="state" || !AZBindingSame(state.envelope.binding,binding) ||
      // Task 14: whole-state journal schema is 2. A schema-1 payload fails
      // here, so Load rejects it; it is never silently reset or upgraded.
      state.journal.schema!=2 || state.journal.sequence<0 || state.journal.owner_generation<0)
      return AZFail(error,"journal_binding","state schema, sequence or account binding invalid");
   for(int i=0;i<ArraySize(state.positions);i++)
   {
      AZPositionState p=state.positions[i];
      if(!AZDecimalID(p.ticket) || !AZBindingSame(p.envelope.binding,binding) || p.setup_id!=p.setup.id ||
         !AZRegionSetupValid(p.setup) || !AZBindingSame(p.setup.envelope.binding,binding))
         return AZFail(error,"journal_position","position original setup/binding unavailable");
      for(int j=0;j<i;j++) if(state.positions[j].ticket==p.ticket) return AZFail(error,"journal_position","duplicate broker ticket");
   }
   for(int i=0;i<ArraySize(state.manual);i++)
   {
      AZManualRecord r=state.manual[i]; AZManualConsent c=r.consent;
      if(!AZBindingSame(c.envelope.binding,binding) || !c.confirmed || StringLen(c.id)==0 || !AZDecimalID(c.ticket) ||
         !AZDecimalID(c.identifier) || !AZDecimalID(c.magic) || c.magic==binding.magic || c.symbol!=binding.symbol ||
         (c.direction!="long" && c.direction!="short") || c.lots<=0 || c.entry<=0 || c.initial_stop<=0 || c.original_atr<=0 ||
         c.original_tick_size<=0 || r.expected_stop<=0 || c.target<0 || r.adopted_server<=0 || r.managed_close<r.adopted_server ||
         (r.status!="watching" && r.status!="be_set" && r.status!="released" && r.status!="blocked") ||
         (r.amendment_phase=="unknown" && (StringLen(r.amendment_id)==0 || r.pending_sl<=0 || r.amendment_close<=0)))
         return AZFail(error,"journal_manual_consent","invalid explicit manual identity/original risk or unresolved amendment");
      for(int j=0;j<i;j++) if(state.manual[j].consent.id==c.id) return AZFail(error,"journal_manual_consent","duplicate manual consent ID");
   }
   for(int i=0;i<ArraySize(state.consumed_regions);i++)
   {
      AZConsumedRegion r=state.consumed_regions[i];
      if(StringLen(r.region_id)==0 || StringLen(r.setup_id)==0 || StringLen(r.evidence_id)==0 || r.low<=0 || r.low>r.high || r.entered<=0 || AZH1Epoch(r.utc)!=r.entered)
         return AZFail(error,"journal_region","invalid consumed region");
   }
   for(int i=0;i<ArraySize(state.intents);i++)
   {
      if(StringLen(state.intents[i].id)==0 || !AZBindingSame(state.intents[i].envelope.binding,binding)) return AZFail(error,"journal_intent","invalid intent binding");
      for(int j=0;j<i;j++) if(state.intents[i].id==state.intents[j].id) return AZFail(error,"journal_intent","duplicate intent");
   }
   for(int i=0;i<ArraySize(state.attempts);i++)
   {
      if(StringLen(state.attempts[i].id)==0) return AZFail(error,"journal_attempt","missing attempt identity");
      for(int j=0;j<i;j++) if(state.attempts[i].id==state.attempts[j].id) return AZFail(error,"journal_attempt","duplicate attempt");
   }
   if(state.feed.next_revision_sequence<=state.feed.last_acknowledged_revision || state.feed.last_acknowledged_revision<0 ||
      ArraySize(state.feed.volume_revisions)!=state.feed.next_revision_sequence-state.feed.last_acknowledged_revision-1)
      return AZFail(error,"journal_feed","missing pending revision sequence");
   for(int i=0;i<ArraySize(state.feed.volume_revisions);i++)
      if(state.feed.volume_revisions[i].sequence!=state.feed.last_acknowledged_revision+i+1)
         return AZFail(error,"journal_feed","corrupt pending revision order");
   if(state.published_sequence<0 || state.event_sequence<state.published_sequence ||
      ArraySize(state.pending_events)!=state.event_sequence-state.published_sequence)
      return AZFail(error,"journal_events","durable publication prefix missing");
   for(int i=0;i<ArraySize(state.pending_events);i++)
   {
      AZEventRecord r=state.pending_events[i]; string json;
      if(r.sequence!=state.published_sequence+i+1 || r.journal_sequence<=0 || r.journal_sequence>state.journal.sequence+1 ||
         !AZBindingSame(r.event.binding,binding) || !AZEncodeEvent(r.event,json,error))
         return AZFail(error,"journal_events","invalid bound committed publication record");
      for(int j=0;j<i;j++) if(r.event.id==state.pending_events[j].event.id)
         return AZFail(error,"journal_events","duplicate publication identity");
   }
   return true;
}
class CAZJournal
{
private:
   string m_name; AZBinding m_binding; CAZOwnership *m_owner; CAZJournalFile m_native; CAZJournalFile *m_file;
   long m_sequence,m_generation; ulong m_size,m_tail_start; string m_digest; bool m_loaded,m_poisoned;
   // Pending replacement is consumed by one commit attempt. The current
   // durable trailer is retained by ordinary commits until explicitly
   // replaced; legacy payloads with no trailer remain unchanged.
   uchar m_pending_trailer[]; bool m_pending_trailer_set;
   uchar m_trailer[]; bool m_trailer_present;
   void ResetTrailers()
   {
      m_pending_trailer_set=false; m_trailer_present=false;
      ArrayResize(m_pending_trailer,0); ArrayResize(m_trailer,0);
   }
public:
   CAZJournal() { m_owner=NULL; m_file=GetPointer(m_native); m_sequence=0; m_generation=0; m_size=0; m_tail_start=0; m_loaded=false; m_poisoned=false; ResetTrailers(); }
   ~CAZJournal() { Close(); }
   bool Configure(const string root,const AZBinding &binding,CAZOwnership *owner,AZError &error,CAZJournalFile *file=NULL)
   {
      string directory; if(!AZStorageDirectory(root,binding,directory,error)) return false;
      if(CheckPointer(owner)==POINTER_INVALID || !owner.Held() || owner.Directory()!=directory)
         return AZFail(error,"journal_owner","journal requires exclusive bound owner");
      Close(); m_name=directory+"journal.bin"; m_binding=binding; m_owner=owner;
      m_file=file==NULL ? GetPointer(m_native) : file; m_sequence=0; m_loaded=false; m_poisoned=false;
      m_generation=0; m_size=0; m_tail_start=0; m_digest="";
      error.code=""; error.message=""; return true;
   }
   string Path() { return m_name; }
   bool SetOperatingTrailer(const uchar &trailer[],AZError &error)
   {
      // A refused replacement also cancels any earlier uncommitted proposal.
      m_pending_trailer_set=false; ArrayResize(m_pending_trailer,0);
      AZOperatingClockCheckpoint checkpoint; bool present=false;
      if(!AZOperatingTrailerDecode(trailer,checkpoint,present,error) || !present) return AZFail(error,"operating_trailer_partial","staged trailer must decode as a present operating trailer");
      ArrayResize(m_pending_trailer,ArraySize(trailer)); ArrayCopy(m_pending_trailer,trailer,0,0,ArraySize(trailer));
      m_pending_trailer_set=true; return true;
   }
   bool TrailerPresent() { return m_trailer_present; }
   bool Trailer(uchar &trailer[]) { ArrayResize(trailer,ArraySize(m_trailer)); ArrayCopy(trailer,m_trailer,0,0,ArraySize(m_trailer)); return m_trailer_present; }
   void Close() { if(CheckPointer(m_file)!=POINTER_INVALID) m_file.Close(); m_loaded=false; ResetTrailers(); }
   long Sequence() { return m_sequence; }
   // Task 14: SHA256 hex of the last committed journal payload. The Panel
   // commit receipt binds this digest; the payload itself stays in journal.bin.
   string Digest() { return m_digest; }
   void Stamp(AZState &state)
   { state.journal.schema=2; state.journal.sequence=m_sequence; if(CheckPointer(m_owner)!=POINTER_INVALID) state.journal.owner_generation=m_owner.Generation(); }
   bool Load(AZState &state,AZError &error)
   {
      if(m_name=="") return AZFail(error,"journal_unconfigured","journal not configured");
      if(CheckPointer(m_owner)==POINTER_INVALID || !m_owner.Held() || m_name!=m_owner.Directory()+"journal.bin")
         return AZFail(error,"journal_owner","load requires current ownership of this exact binding");
      if(!FileIsExist(m_name,FILE_COMMON)) return AZFail(error,"journal_missing","no committed journal; explicit first creation required");
      if(CheckPointer(m_file)==POINTER_INVALID || !m_file.Open(m_name))
         return AZFail(error,"journal_session_contended","journal already has a writable session");
      int handle=FileOpen(m_name,FILE_BIN|FILE_COMMON|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
      if(handle==INVALID_HANDLE) { m_file.Close(); return AZFail(error,"journal_read","cannot read held journal"); }
      long sequence=0,prior_generation=0; ulong tail_start=0,size=FileSize(handle); string last_digest=""; bool ok=true; AZState latest;
      uchar last_trailer[]; bool last_trailer_present=false;
      while(FileTell(handle)<FileSize(handle) && ok)
      {
         ulong record_start=FileTell(handle);
         if(FileSize(handle)-FileTell(handle)<92) { ok=false; break; }
         long tag=FileReadLong(handle),next=FileReadLong(handle),generation=FileReadLong(handle);
         int n=FileReadInteger(handle,INT_VALUE); uchar digestbytes[]; ArrayResize(digestbytes,64);
         if(FileReadArray(handle,digestbytes,0,64)!=64 || tag!=0x415A30334A4E4C31 || next!=sequence+1 ||
            generation<=0 || generation<prior_generation || generation>m_owner.Generation() || n<=0 || n>67108864 ||
            FileSize(handle)-FileTell(handle)<(ulong)n+16) { ok=false; break; }
         string digest=CharArrayToString(digestbytes,0,64,CP_UTF8); uchar payload[]; ArrayResize(payload,n);
         if(FileReadArray(handle,payload,0,n)!=(uint)n) { ok=false; break; }
         string actual; long marker=FileReadLong(handle),committed=FileReadLong(handle);
         if(marker!=0x415A3033434F4D31 || committed!=next || !AZBinaryDigest(payload,actual) || actual!=digest) { ok=false; break; }
         // Operating trailer: split before the exact-End check, which
         // applies to the legacy state part only. A present-but-invalid
         // trailer refuses the record; absence is legacy behaviour.
         uchar legacy[]; bool trailer_present=false; uchar trailer_bytes[]; AZError split_error;
         if(!AZOperatingTrailerSplit(payload,legacy,trailer_bytes,trailer_present,split_error)) { error=split_error; ok=false; break; }
         CAZBinaryIO io; io.Decode(legacy); AZState candidate;
         if(!AZStateCodeAZState(io,candidate) || !io.End() || candidate.journal.sequence!=next ||
            candidate.journal.owner_generation!=generation || !AZJournalStateValid(candidate,m_binding,error)) { ok=false; break; }
         latest=candidate; sequence=next; prior_generation=generation; tail_start=record_start; last_digest=digest;
         last_trailer_present=trailer_present;
         ArrayResize(last_trailer,ArraySize(trailer_bytes)); ArrayCopy(last_trailer,trailer_bytes,0,0,ArraySize(trailer_bytes));
      }
      FileClose(handle);
      if(!ok || sequence==0)
      { m_poisoned=true; m_file.Close(); return AZFail(error,"journal_corrupt","incomplete/corrupt/foreign journal; preserved state requires reconciliation"); }
      // Transactional publication: no caller/cursor changes before the complete
      // append chain, including the last commit marker, has been verified.
      state=latest; m_sequence=sequence; m_loaded=true; m_poisoned=false;
      m_size=size; m_tail_start=tail_start; m_digest=last_digest; m_generation=prior_generation;
      m_trailer_present=last_trailer_present;
      ArrayResize(m_trailer,ArraySize(last_trailer)); ArrayCopy(m_trailer,last_trailer,0,0,ArraySize(last_trailer));
      m_pending_trailer_set=false; ArrayResize(m_pending_trailer,0);
      error.code=""; error.message=""; return true;
   }
   bool Create(AZState &state,AZError &error)
   {
      if(m_name=="" || FileIsExist(m_name,FILE_COMMON) || state.journal.sequence!=0)
         return AZFail(error,"journal_create","explicit creation requires absent journal and new state");
      if(CheckPointer(m_file)==POINTER_INVALID || !m_file.Open(m_name)) return AZFail(error,"journal_session_contended","cannot create writable journal session");
      ResetTrailers(); m_loaded=true; m_sequence=0; m_size=0; m_generation=0; m_tail_start=0; m_digest=""; Stamp(state);
      if(!Commit(state,error)) return false;
      Stamp(state); return true;
   }
   bool Commit(const AZState &state,AZError &error)
   {
      // Consume the pending replacement even when a pre-write validation
      // refuses this attempt. A later retry cannot acquire stale authority.
      bool next_trailer_present=m_pending_trailer_set || m_trailer_present;
      uchar next_trailer[];
      if(m_pending_trailer_set)
      { ArrayResize(next_trailer,ArraySize(m_pending_trailer)); ArrayCopy(next_trailer,m_pending_trailer,0,0,ArraySize(m_pending_trailer)); }
      else if(m_trailer_present)
      { ArrayResize(next_trailer,ArraySize(m_trailer)); ArrayCopy(next_trailer,m_trailer,0,0,ArraySize(m_trailer)); }
      m_pending_trailer_set=false; ArrayResize(m_pending_trailer,0);
      if(!m_loaded || m_poisoned || CheckPointer(m_owner)==POINTER_INVALID || !m_owner.Held() ||
         m_name!=m_owner.Directory()+"journal.bin" || CheckPointer(m_file)==POINTER_INVALID)
         return AZFail(error,"journal_unavailable","load/creation and current exclusive ownership required");
      // Full-chain verification occurs at startup only. The retained Windows
      // handle denies external mutation/replacement. Check the exact cached tip
      // under that same handle; no O(history) work in the ordinary append path.
      if(!m_file.TipMatches(m_size,m_tail_start,m_sequence,m_generation,m_digest))
      { m_poisoned=true; m_file.Close(); return AZFail(error,"journal_session_changed","journal size/tail changed; full reload required"); }
      if(state.journal.sequence!=m_sequence || state.journal.owner_generation!=m_owner.Generation() || m_sequence>=9223372036854775806 ||
         !AZJournalStateValid(state,m_binding,error)) return AZFail(error,"journal_stale","stale sequence/generation or invalid state");
      AZState snapshot=state; snapshot.journal.sequence=m_sequence+1;
      CAZBinaryIO io; if(!AZStateCodeAZState(io,snapshot)) return AZFail(error,"journal_encode","full state encoding failed");
      uchar payload[]; string digest;
      if(!io.Bytes(payload) || !AZBinaryDigest(payload,digest)) return AZFail(error,"journal_hash","snapshot digest failed");
      // Preserve the exact committed trailer on ordinary state appends.
      // A staged replacement changes current authority only after durability.
      if(next_trailer_present)
      {
         int old=ArraySize(payload); ArrayResize(payload,old+ArraySize(next_trailer));
         ArrayCopy(payload,next_trailer,old,0,ArraySize(next_trailer));
         if(!AZBinaryDigest(payload,digest)) return AZFail(error,"journal_hash","snapshot digest failed");
      }
      CAZBinaryIO head; long tag=0x415A30334A4E4C31,next=m_sequence+1,generation=m_owner.Generation(); int size=ArraySize(payload);
      head.Long(tag); head.Long(next); head.Long(generation); head.Int(size);
      uchar header[],hashbytes[]; head.Bytes(header); StringToCharArray(digest,hashbytes,0,64,CP_UTF8);
      int old=ArraySize(header); ArrayResize(header,old+64); ArrayCopy(header,hashbytes,old,0,64);
      CAZBinaryIO tail; long marker=0x415A3033434F4D31; tail.Long(marker); tail.Long(next); uchar commit[]; tail.Bytes(commit);
      bool ok=m_file.Write(header) && m_file.Write(payload) && m_file.Flush() && m_file.Write(commit) && m_file.Flush();
      if(!ok) { m_poisoned=true; m_file.Close(); return AZFail(error,"journal_write","append/flush/commit failed; acknowledgement forbidden"); }
      // No cursor/cache publication until BOTH durable flushes succeeded.
      m_tail_start=m_size; m_size=m_file.Size(); m_generation=generation; m_digest=digest;
      m_trailer_present=next_trailer_present;
      ArrayResize(m_trailer,ArraySize(next_trailer)); ArrayCopy(m_trailer,next_trailer,0,0,ArraySize(next_trailer));
      m_sequence=next; error.code=""; error.message=""; return true;
   }
   bool CommitFeed(CAZFeed &feed,AZState &state,AZError &error)
   {
      feed.Checkpoint(state); long through=state.feed.next_revision_sequence-1;
      if(!Commit(state,error)) return false;
      Stamp(state);
      if(!feed.AcknowledgeVolumeRevisions(through,error)) return false;
      feed.Checkpoint(state);
      // If this second commit fails, the previous durable pending prefix still
      // exists and is replayed/idempotently acknowledged after reconciliation.
      if(!Commit(state,error)) return false;
      Stamp(state); return true;
   }
};
#endif

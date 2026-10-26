#ifndef AZ03_REPLAY_STREAM_MQH
#define AZ03_REPLAY_STREAM_MQH
#include "ReplayCodec.mqh"
#ifndef AZ03_REPLAY_PACK_HASH
#define AZ03_REPLAY_PACK_HASH ""
#define AZ03_REPLAY_CODEC_HASH ""
#define AZ03_REPLAY_TYPES_HASH ""
#define AZ03_REPLAY_BUILD_HASH ""
#endif
// Closed historical input adapter only. Never supplies invented feed successors.
string AZReplayRoot() { return "AZ03-Test/"+AZ03_RUN_NONCE+"/"; }
class CAZReplaySource
{
private:
   int m_handle; string m_timeframe;
public:
   CAZReplaySource() { m_handle=INVALID_HANDLE; }
   ~CAZReplaySource() { Close(); }
   bool Open(const string timeframe,const long offset=0)
   {
      Close(); m_timeframe=timeframe; string lower=timeframe; StringToLower(lower);
      m_handle=FileOpen(AZReplayRoot()+"inputs/"+lower+".tsv",FILE_READ|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
      return m_handle!=INVALID_HANDLE && FileSeek(m_handle,offset,SEEK_SET);
   }
   void Close() { if(m_handle!=INVALID_HANDLE) { FileClose(m_handle); m_handle=INVALID_HANDLE; } }
   long Position() { return (long)FileTell(m_handle); }
   bool Read(AZBar &bar)
   {
      if(m_handle==INVALID_HANDLE || FileIsEnding(m_handle)) return false;
      string cells[]; string line=FileReadString(m_handle);
      if(StringSplit(line,'\t',cells)!=10) { Print("replay malformed input ",m_timeframe); return false; }
      AZBar fresh; bar=fresh;
      bar.id=cells[0]; bar.timeframe=m_timeframe; bar.envelope.time_basis="utc";
      bar.envelope.binding.symbol="NAS100"; bar.server_open=StringToInteger(cells[1]);
      bar.server_close=bar.server_open+(m_timeframe=="M5" ? 300 : 3600);
      bar.utc_open.present=true; bar.utc_open.value=cells[8];
      bar.utc_close.present=true; bar.utc_close.value=AZH1Stamp(bar.server_close);
      bar.open=StringToDouble(cells[2]); bar.high=StringToDouble(cells[3]);
      bar.low=StringToDouble(cells[4]); bar.close=StringToDouble(cells[5]); bar.volume=StringToDouble(cells[6]);
      bar.spread.present=cells[7]!="null"; if(bar.spread.present) bar.spread.value=StringToDouble(cells[7]);
      if(cells[9]!="") { ArrayResize(bar.quality_flags,1); bar.quality_flags[0]=cells[9]; }
      return true;
   }
};
string AZReplayBinding()
{
   int handle=FileOpen(AZReplayRoot()+"inputs/binding.json",FILE_READ|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
   if(handle==INVALID_HANDLE) return "";
   string result=""; while(!FileIsEnding(handle)) result+=FileReadString(handle);
   FileClose(handle); return result;
}
bool AZReplayConfigure(AZSymbolSpec &spec,AZClockMap &map)
{
   const string base=AZReplayRoot()+"inputs/";
   int handle=FileOpen(base+"spec.tsv",FILE_READ|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
   if(handle==INVALID_HANDLE) return false;
   string cells[]; int count=StringSplit(FileReadString(handle),'\t',cells); FileClose(handle);
   if(count!=7) return false;
   spec.envelope.binding.symbol="NAS100"; spec.tick_size=StringToDouble(cells[0]); spec.tick_value=StringToDouble(cells[1]);
   spec.point=StringToDouble(cells[2]); spec.digits=(int)StringToInteger(cells[3]);
   spec.volume_min=StringToDouble(cells[4]); spec.volume_max=StringToDouble(cells[5]); spec.volume_step=StringToDouble(cells[6]);
   map.id="archive-label-as-UTC-test-v1"; map.map_version=map.id;
   map.verified=true; map.evidence_id.present=true; map.evidence_id.value="declared test assumption; NOT certified historical broker mapping";
   handle=FileOpen(base+"clock.tsv",FILE_READ|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
   if(handle==INVALID_HANDLE) return false;
   bool ok=true;
   while(!FileIsEnding(handle) && ok)
   {
      count=StringSplit(FileReadString(handle),'\t',cells);
      if(count==6 && cells[0]=="server")
      {
         int n=ArraySize(map.rows); ArrayResize(map.rows,n+1);
         map.rows[n].server_from=StringToInteger(cells[1]); map.rows[n].server_until=StringToInteger(cells[2]);
         map.rows[n].utc_from=StringToInteger(cells[3]); map.rows[n].utc_until=StringToInteger(cells[4]); map.rows[n].offset_seconds=(int)StringToInteger(cells[5]);
         map.rows[n].provenance=map.evidence_id.value; map.rows[n].version=map.map_version;
      }
      else if(count==4 && cells[0]=="ny")
      {
         int n=ArraySize(map.ny_rows); ArrayResize(map.ny_rows,n+1);
         map.ny_rows[n].utc_from=StringToInteger(cells[1]); map.ny_rows[n].utc_until=StringToInteger(cells[2]); map.ny_rows[n].offset_seconds=(int)StringToInteger(cells[3]);
         map.ny_rows[n].provenance="explicit dated NY test interval"; map.ny_rows[n].version=map.map_version;
      }
      else ok=false;
   }
   FileClose(handle);
   return ok && ArraySize(map.rows)>0 && ArraySize(map.ny_rows)>0;
}
// Test checkpoint: exactly the five pure strategy Save sections and stream cursors.
// Neither full production AZState persistence nor durable journal/migration proof.
bool AZReplayCheckpoint(const string name,const bool reading,AZState &state,long &sequence,long &h1_cursor,long &m5_offset,long &h1_offset)
{
   CAZReplayIO io; if(!io.Open(AZReplayRoot()+name,reading)) return false;
   string version="az03-pure-strategy-replay-checkpoint-v1",nonce=AZ03_RUN_NONCE,pack=AZ03_REPLAY_PACK_HASH;
   string codec=AZ03_REPLAY_CODEC_HASH,types=AZ03_REPLAY_TYPES_HASH,build=AZ03_REPLAY_BUILD_HASH;
   bool ok=io.Text(version) && io.Text(nonce) && io.Text(pack) && io.Text(codec) && io.Text(types) && io.Text(build);
   ok=ok && version=="az03-pure-strategy-replay-checkpoint-v1" && nonce==AZ03_RUN_NONCE && pack==AZ03_REPLAY_PACK_HASH &&
      codec==AZ03_REPLAY_CODEC_HASH && types==AZ03_REPLAY_TYPES_HASH && build==AZ03_REPLAY_BUILD_HASH;
   long next_sequence=sequence,next_h1=h1_cursor,next_m5_offset=m5_offset,next_h1_offset=h1_offset;
   AZState decoded; if(!reading) decoded=state;
   ok=ok && io.Long(next_sequence) && io.Long(next_h1) && io.Long(next_m5_offset) && io.Long(next_h1_offset) &&
      next_sequence>=0 && next_sequence<=129092 && next_h1>=0 && next_h1<=10887 && next_m5_offset>=0 && next_h1_offset>=0;
   ok=ok && AZReplayCodeState(io,decoded);
   string seal="complete-pure-strategy-checkpoint";
   ok=ok && io.Text(seal) && seal=="complete-pure-strategy-checkpoint" && io.End(); io.Close();
   if(ok && reading) { state=decoded; sequence=next_sequence; h1_cursor=next_h1; m5_offset=next_m5_offset; h1_offset=next_h1_offset; }
   return ok;
}
string AZReplayRow(const AZBar &bar,const long sequence,const long h1_cursor,const AZStrategyStages &s,const AZDecision &ds[])
{
   string out[18]; for(int i=0;i<18;i++) out[i]="";
   for(int i=0;i<ArraySize(s.s04);i++) AZAppendJSON(out[0],AZStrategySetupJSON(s.s04[i]));
   for(int i=0;i<ArraySize(s.opening);i++) AZAppendJSON(out[1],AZStrategySetupJSON(s.opening[i]));
   for(int i=0;i<ArraySize(s.prepared);i++) AZAppendJSON(out[2],AZStrategySetupJSON(s.prepared[i]));
   for(int i=0;i<ArraySize(s.trend);i++) AZAppendJSON(out[3],AZStrategySetupJSON(s.trend[i]));
   for(int i=0;i<ArraySize(s.required);i++) AZAppendJSON(out[4],AZStrategySetupJSON(s.required[i]));
   for(int i=0;i<ArraySize(s.final_setups);i++) AZAppendJSON(out[5],AZStrategySetupJSON(s.final_setups[i]));
   string streams[]={"opening","protection_timeline","trend","trend_merge","required_protection","required_merge","optional_protection","optional_merge"};
   for(int i=0;i<ArraySize(ds);i++)
   {
      if(ds[i].stream=="h1") AZAppendJSON(out[14],AZH1DecisionJSON(ds[i]));
      else if(ds[i].stream=="liquidity") AZAppendJSON(out[15],AZDailyDecisionJSON(ds[i]));
      else if(ds[i].stream=="ifvg") AZAppendJSON(out[16],AZIfvgDecisionJSON(ds[i]));
      else if(ds[i].stream=="order_block") AZAppendJSON(out[17],AZOBDecisionJSON(ds[i]));
      else for(int j=0;j<8;j++) if(ds[i].stream==streams[j]) AZAppendJSON(out[6+j],AZStrategyDecisionJSON(ds[i]));
   }
   string fields[]={"s04","opening","prepared","trend","required","setups","opening_decisions","protection_timeline","trend_decisions","trend_merge",
      "required_protection","required_merge","optional_protection","optional_merge","h1_decisions","daily_decisions","ifvg_decisions","block_decisions"};
   string quality=""; for(int i=0;i<ArraySize(bar.quality_flags);i++) AZAppendJSON(quality,AZJsonString(bar.quality_flags[i]));
   string row="{\"kind\":\"close\",\"sequence\":"+IntegerToString(sequence)+",\"id\":"+AZJsonString(bar.id)+",\"open\":"+IntegerToString(bar.server_open)+
      ",\"close\":"+IntegerToString(bar.server_close)+",\"h1_cursor\":"+IntegerToString(h1_cursor)+",\"quality\":["+quality+"],\"stages\":{";
   for(int i=0;i<18;i++) { if(i>0) row+=","; row+=AZJsonString(fields[i])+ ":["+out[i]+"]"; }
   return AZH1CanonicalTestText(row+"}}");
}
int AZReplayTrace(const string name,const string binding)
{
   int handle=FileOpen(AZReplayRoot()+name,FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
   if(handle!=INVALID_HANDLE) FileWriteString(handle,"{\"kind\":\"header\",\"version\":\"az03-replay-v1\",\"nonce\":"+AZJsonString(AZ03_RUN_NONCE)+
      ",\"input_manifest_sha256\":"+AZJsonString(AZ03_REPLAY_PACK_HASH)+",\"binding\":"+binding+"}\n");
   return handle;
}
void AZReplayFooter(const int handle,const long closes,const long h1_cursor)
{ FileWriteString(handle,"{\"kind\":\"footer\",\"complete\":true,\"closes\":"+IntegerToString(closes)+",\"h1_consumed\":"+IntegerToString(h1_cursor)+"}\n"); FileFlush(handle); FileClose(handle); }
struct AZReplayTiming
{
   long count,total,maximum,parsing,encoding,checkpoint,restart,elapsed,eligible,eligible_max;
   long samples[];
   AZReplayTiming() { count=0; total=0; maximum=0; parsing=0; encoding=0; checkpoint=0; restart=0; elapsed=0; eligible=0; eligible_max=0; }
};
bool AZReplayRun(const string name,const AZSymbolSpec &spec,const AZClockMap &map,const int chunk,const int restore_point,AZReplayTiming &timing)
{
   ulong started=GetMicrosecondCount(); bool measured=name=="replay-baseline.jsonl";
   CAZReplaySource m5,h1; CAZStrategy *strategy=new CAZStrategy; AZError error;
   long sequence=0,h1_cursor=0,m5_offset=0,h1_offset=0;
   bool ok=true;
   if(restore_point>0)
   {
      ulong stamp=GetMicrosecondCount(); AZState fresh;
      ok=AZReplayCheckpoint("replay-checkpoint-"+IntegerToString(restore_point)+".bin",true,fresh,sequence,h1_cursor,m5_offset,h1_offset) &&
         sequence==restore_point && strategy.Restore(fresh,error);
      timing.restart+=(long)(GetMicrosecondCount()-stamp);
   }
   else ok=strategy.Init(spec,map,error);
   ok=ok && m5.Open("M5",m5_offset) && h1.Open("H1",h1_offset);
   AZBar pending; bool have_h1=ok && h1.Read(pending);
   int trace=ok ? AZReplayTrace(name,AZReplayBinding()) : INVALID_HANDLE;
   if(trace==INVALID_HANDLE) ok=false;
   int checkpoints[]={200,64546,120000};
   while(ok && sequence<129092)
   {
      long end=MathMin(129092,sequence+chunk);
      while(ok && sequence<end)
      {
         ulong stamp=GetMicrosecondCount(); AZBar bar;
         ok=m5.Read(bar); AZBar supplied[];
         while(ok && have_h1 && pending.server_close<=bar.server_close)
         {
            int n=ArraySize(supplied); ArrayResize(supplied,n+1); supplied[n]=pending; h1_cursor++;
            h1_offset=h1.Position(); have_h1=h1.Read(pending);
         }
         if(measured) timing.parsing+=(long)(GetMicrosecondCount()-stamp);
         AZDecision ds[]; AZSetup ps[];
         stamp=GetMicrosecondCount(); ok=ok && strategy.Step(bar,supplied,ds,ps,error);
         long step=(long)(GetMicrosecondCount()-stamp);
         if(measured && ok)
         { int n=ArraySize(timing.samples); ArrayResize(timing.samples,n+1,4096); timing.samples[n]=step;
           timing.count++; timing.total+=step; timing.maximum=MathMax(timing.maximum,step); }
         if(!ok) break;
         stamp=GetMicrosecondCount(); AZStrategyStages stages; strategy.Stages(stages);
         string row=AZReplayRow(bar,sequence,h1_cursor,stages,ds);
         if(FileWriteString(trace,row+"\n")==0) ok=false;
         if(measured) timing.encoding+=(long)(GetMicrosecondCount()-stamp);
         sequence++; m5_offset=m5.Position();
         if(measured) for(int k=0;k<3;k++) if(sequence==checkpoints[k])
         {
            stamp=GetMicrosecondCount(); AZState saved; ok=strategy.Save(saved,error) &&
               AZReplayCheckpoint("replay-checkpoint-"+IntegerToString(sequence)+".bin",false,saved,sequence,h1_cursor,m5_offset,h1_offset);
            AZState decoded; long a=0,b=0,c=0,d=0;
            ok=ok && AZReplayCheckpoint("replay-checkpoint-"+IntegerToString(sequence)+".bin",true,decoded,a,b,c,d) &&
               a==sequence && b==h1_cursor && c==m5_offset && d==h1_offset && AZReplayEqualState(saved,decoded);
            timing.checkpoint+=(long)(GetMicrosecondCount()-stamp);
         }
         if(sequence%4096==0)
         { FileFlush(trace); Print("AZ03 REPLAY PROGRESS nonce=",AZ03_RUN_NONCE," trace=",name," closes=",sequence); }
      }
      // File chunk boundaries do not reset, copy or reconstruct the strategy.
      if(ok && chunk<129092 && sequence<129092)
      { m5.Close(); h1.Close(); ok=m5.Open("M5",m5_offset) && h1.Open("H1",h1_offset); have_h1=ok && h1.Read(pending); }
   }
   AZBar extra; if(ok && (m5.Read(extra) || have_h1 || h1_cursor!=10887)) ok=false;
   if(ok) AZReplayFooter(trace,sequence,h1_cursor); else if(trace!=INVALID_HANDLE) FileClose(trace);
   if(!ok) Print("AZ03 replay failed trace=",name," close=",sequence," error=",error.code," ",error.message);
   m5.Close(); h1.Close(); delete strategy;
   if(measured) timing.elapsed=(long)(GetMicrosecondCount()-started);
   return ok;
}
#endif

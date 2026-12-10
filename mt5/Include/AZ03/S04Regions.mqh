#ifndef AZ03_S04_REGIONS_MQH
#define AZ03_S04_REGIONS_MQH
#include "OrderBlock.mqh"
bool AZS04RegionalId(const string label,const string parent,string &id,AZError &error)
{
   AZIdentityPart p[]; ArrayResize(p,3); for(int i=0;i<3;i++) ArrayResize(p[i].tokens,1);
   p[0].tokens[0].kind="str"; p[0].tokens[0].value=label;
   p[1].tokens[0].kind="str"; p[1].tokens[0].value=parent;
   ArrayResize(p[2].tokens,8); p[2].tokens[0].kind="rule"; p[2].tokens[0].value="RegionalRule";
   string fields[]={"mode","lookback","buffer_atr"},kinds[]={"str","int","float"},values[]={"union","6","0.05"};
   for(int i=0;i<3;i++) { p[2].tokens[1+2*i].kind="field"; p[2].tokens[1+2*i].value=fields[i];
      p[2].tokens[2+2*i].kind=kinds[i]; p[2].tokens[2+2*i].value=values[i]; }
   p[2].tokens[7].kind="end"; p[2].tokens[7].value=""; return AZStableId(p,id,error);
}
AZSourceRegion AZS04Region(const string name,const AZEvidence &e)
{
   AZSourceRegion r; r.name=name; r.id=e.id; r.low=e.low.value; r.high=e.high.value;
   r.known_at=AZH1Epoch(e.known_at); return r;
}
bool AZS04SourceValid(const AZSetup &parent,const AZBar &history[],const AZSymbolSpec &spec,AZError &error)
{
   if(parent.id=="" || parent.envelope.binding.symbol!=spec.envelope.binding.symbol || spec.tick_size<=0 ||
      !MathIsValidNumber(spec.tick_size) || (parent.direction!="long" && parent.direction!="short") ||
      !AZH1SecondUTC(parent.inversion_time) || !MathIsValidNumber(parent.atr) || parent.atr<0 ||
      !MathIsValidNumber(parent.entry) || parent.entry<=0 || !MathIsValidNumber(parent.stop) || !MathIsValidNumber(parent.target))
      return AZFail(error,"s04_input","original source/spec required");
   bool found=false;
   for(int i=0;i<ArraySize(history);i++)
   { if(!AZM5BarValid(history[i],spec.envelope.binding.symbol) || (i>0 &&
        (history[i].server_open<history[i-1].server_close || AZH1Epoch(history[i].utc_open.value)<AZH1Epoch(history[i-1].utc_close.value))))
        return AZFail(error,"s04_input","ordered original history required");
     if(AZH1Epoch(history[i].utc_close.value)==AZH1Epoch(parent.inversion_time)) found=true; }
   return found ? true : AZFail(error,"s04_input","observed signal close required");
}
// Exact ob_pdh_ifvg.regionalize stage. Stops/targets remain unchanged.
bool AZRegionalizeS04(const AZSetup &parent,const AZBar &history[],const AZSymbolSpec &spec,AZSetup &child,AZError &error)
{
   if(!AZS04SourceValid(parent,history,spec,error) || parent.s04.regional_present)
      return AZFail(error,"s04_regional","original nonregional source required");
   AZSetup next=parent; AZSourceRegion components[];
   bool ob=parent.source=="order_block";
   if(ob)
   {
      if(!parent.ob.present || !parent.ob.sweep.present) return AZFail(error,"s04_regional","wrapped block sweep required");
      ArrayResize(components,3); components[0]=parent.ob.block; components[0].name="block";
      components[1]=parent.ob.origin; components[1].name="origin";
      components[2].name="sweep"; components[2].low=parent.ob.sweep.low; components[2].high=parent.ob.sweep.high;
      components[2].known_at=parent.ob.sweep.known_at;
      if(!AZSourceId("ob-sweep-region",components[2].known_at,parent.direction,components[2].id,error)) return false;
      if(!AZOBId("ob-regional-setup",parent.id,"str","","","","",next.id,error) ||
         !AZOBId("ob-regional",parent.id,"str","","","","",next.s04.regional.id,error)) return false;
      if(!AZOBId("ob-pdh-physical-v1",parent.direction,"str",AZH1ISO(parent.ob.formation),"datetime",parent.inversion_time,"datetime",next.priority,error)) return false;
   }
   else
   {
      int count=parent.ifvg.origin.id=="" ? 2 : 3; ArrayResize(components,count);
      components[0]=AZS04Region("ifvg",parent.ifvg.ifvg_region);
      if(count==3) components[1]=AZS04Region("origin",parent.ifvg.origin);
      components[count-1]=AZS04Region("sweep",parent.ifvg.sweep_region);
      if(!AZS04RegionalId("regional-setup",parent.id,next.id,error) ||
         !AZS04RegionalId("regional-stop",parent.id,next.s04.regional.id,error)) return false;
      AZIdentityPart p[]; ArrayResize(p,5); for(int i=0;i<5;i++) ArrayResize(p[i].tokens,1);
      string kinds[]={"str","str","datetime","datetime","datetime"};
      string values[]={"h1-fvg-ifvg-physical-v1",parent.direction,parent.fvg_time.value,parent.inversion_time,parent.inversion_time};
      for(int i=0;i<5;i++) { p[i].tokens[0].kind=kinds[i]; p[i].tokens[0].value=values[i]; }
      if(!AZStableId(p,next.priority,error)) return false;
   }
   long clock=AZH1Epoch(parent.inversion_time);
   for(int i=0;i<ArraySize(components);i++)
   {
      AZSourceRegion c=components[i];
      if(c.id=="" || c.known_at<=0 || c.known_at>clock || !MathIsValidNumber(c.low) || !MathIsValidNumber(c.high) || c.low<=0 || c.high<c.low)
         return AZFail(error,"s04_regional","known original component required");
      if(i==0) { next.s04.regional.low=c.low; next.s04.regional.high=c.high; }
      else { next.s04.regional.low=MathMin(next.s04.regional.low,c.low); next.s04.regional.high=MathMax(next.s04.regional.high,c.high); }
   }
   next.s04.regional.known_at=clock; next.s04.parent_id=parent.id; next.s04.regional_present=true;
   next.s04.buffer_atr=0.05; next.s04.tick_size=spec.tick_size;
   ArrayResize(next.s04.components,ArraySize(components)); for(int i=0;i<ArraySize(components);i++) next.s04.components[i]=components[i];
   child=next; return true;
}
bool AZWidenS04(const AZSetup &parent,AZSetup &child,AZError &error)
{
   if(!parent.s04.regional_present || parent.s04.buffer_atr!=0.05 || parent.s04.annotated || ArraySize(parent.s04.components)==0)
      return AZFail(error,"s04_widen","original .05 regional child required");
   long clock=AZH1Epoch(parent.inversion_time);
   if(parent.s04.regional.known_at>clock) return AZFail(error,"s04_widen","future original region");
   for(int i=0;i<ArraySize(parent.s04.components);i++) if(parent.s04.components[i].known_at>clock)
      return AZFail(error,"s04_widen","future original component");
   AZSetup next=parent;
   if(!AZOBId("h1-continuity-wider-stop-v1",parent.id,"str","union","str","0.25","float",next.id,error) ||
      !AZOBId("h1-continuity-wider-region-v1",next.id,"str","","","","",next.s04.regional.id,error)) return false;
   next.s04.buffer_atr=0.25; next.s04.original_regional_id=parent.id; next.s04.regional.known_at=clock;
   child=next; return true;
}
bool AZPrepareS04(const AZSetup &parent,const AZBar &history[],const AZSymbolSpec &spec,AZSetup &child,AZError &error)
{ AZSetup regional,next; if(!AZRegionalizeS04(parent,history,spec,regional,error) || !AZWidenS04(regional,next,error)) return false; child=next; return true; }
bool AZAnnotateS04(const AZSetup &parent,const AZBar &history[],const AZSymbolSpec &spec,AZSetup &child,AZError &error)
{
   if(!AZS04SourceValid(parent,history,spec,error) || !parent.s04.regional_present || parent.s04.annotated)
      return AZFail(error,"s04_structure","regional source required");
   int entry=-1,origin=-1,formation=-1; long clock=AZH1Epoch(parent.inversion_time);
   bool ob=parent.source=="order_block";
   for(int i=0;i<ArraySize(history);i++)
   {
      long t=AZH1Epoch(history[i].utc_close.value); if(t==clock) entry=i;
      if(ob) { if(t==parent.ob.block.candle_time) origin=i; if(t==parent.ob.formation) formation=i; }
      else if(t==AZH1Epoch(parent.fvg_time.value)) formation=i;
   }
   if(!ob) origin=formation-2;
   if(origin<0 || formation<0 || entry<0 || (ob ? !(origin<formation && formation<=entry) : formation>=entry))
      return AZFail(error,"s04_structure","observed forming candles required");
   for(int i=origin;i<entry;i++) if(AZH1Epoch(history[i].utc_close.value)!=AZH1Epoch(history[i+1].utc_open.value))
      return AZFail(error,"s04_structure","contiguous source leg required");
   AZSetup next=parent; double low,high; long low_at,high_at,known; string evidence;
   if(ob)
   {
      low=history[origin].low; high=history[origin].high; low_at=high_at=AZH1Epoch(history[origin].utc_close.value);
      known=AZH1Epoch(history[formation].utc_close.value); evidence=parent.ob.block.id;
      if(parent.ob.block.known_at!=known || parent.ob.block.low!=low || parent.ob.block.high!=high)
         return AZFail(error,"s04_structure","actual block candle required");
      next.s04.structure_kind="new_displaced_order_block";
   }
   else
   {
      bool up=parent.direction=="long";
      low=up ? history[formation].high : history[origin].high; high=up ? history[origin].low : history[formation].low;
      low_at=AZH1Epoch(history[up ? formation : origin].utc_close.value);
      high_at=AZH1Epoch(history[up ? origin : formation].utc_close.value);
      known=AZH1Epoch(history[formation].utc_close.value); evidence=parent.ifvg.ifvg_region.id;
      if(AZH1Epoch(parent.ifvg.ifvg_region.known_at)!=known || parent.ifvg.ifvg_region.low.value!=low || parent.ifvg.ifvg_region.high.value!=high)
         return AZFail(error,"s04_structure","actual opposing gap required");
      next.s04.structure_kind="new_formed_then_inverted_fvg";
   }
   double zone_low=ob ? parent.ob.block.low : parent.ifvg.zone.low,zone_high=ob ? parent.ob.block.high : parent.ifvg.zone.high;
   if(low>=high || low!=zone_low || high!=zone_high) return AZFail(error,"s04_structure","original zone geometry required");
   if(!AZOBId("new-source-structure-v1",evidence,"str","","","","",next.s04.structure_id,error)) return false;
   bool up=parent.direction=="long"; next.s04.broken=up ? high : low; next.s04.protected_price=up ? low : high;
   next.s04.broken_at=up ? high_at : low_at; next.s04.protected_at=up ? low_at : high_at;
   next.s04.structure_known_at=ob ? known : clock; next.s04.campaign=parent.s04.regional;
   next.s04.evidence_id=evidence; next.s04.campaign_known_at=known;
   next.s04.campaign_policy="new_source_formation_full_risk_region"; next.s04.annotated=true;
   child=next; return true;
}
// Source-stage collision semantics: smallest IFVG ID wins, otherwise largest OB ID.
bool AZMergeS04Sources(const AZSetup &ifvg[],const AZSetup &blocks[],AZSetup &selected[],AZError &error)
{
   AZSetup next[];
   for(int source=0;source<2;source++)
   {
      int count=source==0 ? ArraySize(blocks) : ArraySize(ifvg);
      for(int i=0;i<count;i++)
      {
         AZSetup p; if(source==0) p=blocks[i]; else p=ifvg[i];
         if(p.id=="" || !AZH1SecondUTC(p.inversion_time) || (p.direction!="long" && p.direction!="short")) return AZFail(error,"s04_merge","valid source identity required");
         int found=-1;
         for(int j=0;j<ArraySize(next);j++) if(next[j].direction==p.direction && next[j].inversion_time==p.inversion_time) { found=j; break; }
         if(found<0) { found=ArraySize(next); ArrayResize(next,found+1); next[found]=p; }
         else if(source==1 ? next[found].source=="order_block" || p.id<next[found].id : p.id>next[found].id) next[found]=p;
      }
   }
   for(int i=0;i<ArraySize(next);i++) for(int j=i+1;j<ArraySize(next);j++)
      if(next[j].inversion_time<next[i].inversion_time || (next[j].inversion_time==next[i].inversion_time &&
         (next[j].direction<next[i].direction || (next[j].direction==next[i].direction && next[j].id<next[i].id))))
      { AZSetup temp=next[i]; next[i]=next[j]; next[j]=temp; }
   ArrayResize(selected,ArraySize(next)); for(int i=0;i<ArraySize(next);i++) selected[i]=next[i]; return true;
}
#endif

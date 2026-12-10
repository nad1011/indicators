#ifndef AZ03_REGIONS_MQH
#define AZ03_REGIONS_MQH
#include "Types.mqh"
#include "H1Context.mqh"
// Port of frozen StructureCampaignLedger: original campaign/evidence clocks,
// inclusive overlap, consumed after exit, and every live position.
AZSourceRegion AZCampaignRegion(const AZSetup &setup)
{ return StringLen(setup.s04.campaign.id)>0 ? setup.s04.campaign : setup.s04.regional; }
bool AZRegionSetupValid(const AZSetup &setup)
{
   AZSourceRegion region=AZCampaignRegion(setup);
   return StringLen(setup.id)>0 && StringLen(setup.priority)>0 && StringLen(setup.structure_id)>0 && setup.s04.annotated &&
      StringLen(region.id)>0 && MathIsValidNumber(region.low) && MathIsValidNumber(region.high) &&
      region.low>0 && region.low<=region.high && StringLen(setup.s04.evidence_id)>0 &&
      setup.s04.campaign_known_at>0 && AZH1Epoch(setup.inversion_time)>0;
}
bool AZRegionOverlap(const double a_low,const double a_high,const double b_low,const double b_high)
{ return a_low<=b_high && b_low<=a_high; }
bool AZRegionCheck(const AZSetup &setup,const AZState &state,string &reason)
{
   reason="";
   if(!AZRegionSetupValid(setup)) { reason="invalid_original_structure"; return false; }
   AZSourceRegion region=AZCampaignRegion(setup);
   for(int i=0;i<ArraySize(state.positions);i++)
   {
      if(!AZRegionSetupValid(state.positions[i].setup)) { reason="invalid_live_structure"; return false; }
      AZSourceRegion live=AZCampaignRegion(state.positions[i].setup);
      if(AZRegionOverlap(region.low,region.high,live.low,live.high)) { reason="live_region_overlap"; return false; }
   }
   for(int i=0;i<ArraySize(state.consumed_regions);i++)
   {
      AZConsumedRegion previous=state.consumed_regions[i];
      if(previous.evidence_id==setup.s04.evidence_id) { reason="consumed_evidence"; return false; }
      if(!AZRegionOverlap(region.low,region.high,previous.low,previous.high)) continue;
      bool fresh=StringLen(setup.s04.structure_id)>0 && setup.s04.structure_id!=previous.structure_id &&
         setup.s04.structure_known_at>previous.entered && setup.s04.structure_known_at<=AZH1Epoch(setup.inversion_time) &&
         setup.s04.broken_at>previous.entered && setup.s04.protected_at>previous.entered &&
         setup.s04.campaign_known_at>previous.entered;
      if(!fresh) { reason="consumed_region"; return false; }
   }
   return true;
}
bool AZRegionConsume(const AZSetup &setup,datetime fill_utc,AZState &state,AZError &error)
{
   if((long)fill_utc<AZH1Epoch(setup.inversion_time)) return AZFail(error,"region_fill_clock","fill cannot precede source confirmation");
   // The frozen consume method checks consumed locks. check_live is the separate
   // admission check and must happen before recording the broker-confirmed fill.
   AZState consumed_only; ArrayResize(consumed_only.consumed_regions,ArraySize(state.consumed_regions));
   for(int i=0;i<ArraySize(state.consumed_regions);i++) consumed_only.consumed_regions[i]=state.consumed_regions[i];
   string reason; if(!AZRegionCheck(setup,consumed_only,reason)) return AZFail(error,"region_consume",reason);
   AZSourceRegion region=AZCampaignRegion(setup); AZConsumedRegion next;
   next.region_id=region.id; next.low=region.low; next.high=region.high; next.setup_id=setup.id;
   next.evidence_id=setup.s04.evidence_id; next.structure_id=setup.s04.structure_id; next.entered=(long)fill_utc;
   if(!AZUTCText((long)fill_utc,next.utc,error)) return false;
   int n=ArraySize(state.consumed_regions);
   if(ArrayResize(state.consumed_regions,n+1)!=n+1) return AZFail(error,"region_allocation","cannot retain consumed region");
   state.consumed_regions[n]=next; error.code=""; error.message=""; return true;
}
#endif

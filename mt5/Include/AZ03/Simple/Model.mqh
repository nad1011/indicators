#ifndef AZ03_SIMPLE_MODEL_MQH
#define AZ03_SIMPLE_MODEL_MQH
#include "../Types.mqh"
// Data only. None of these records grants entry permission. Expired evidence
// remains loadable for protection/refresh; its use requires current validation.
struct AZSimpleProfile
{
   AZBinding binding;
   string id,version,source_id,source_digest;
   long created_utc,expires_utc;
   AZSymbolSpec spec; AZClockMap clock;
   AZExecutionEconomics economics[]; AZBEPolicy be_policy;
   AZBrokerHistory anchor; AZDailyEvidence baseline; AZCalendarEvidence calendar;
   long calendar_checked_utc,current_checked_server,current_checked_utc,current_expires_server;
   int current_offset_seconds; string utc_source_a,utc_source_b;
   AZSimpleProfile() { created_utc=0; expires_utc=0; calendar_checked_utc=0; current_checked_server=0;
      current_checked_utc=0; current_expires_server=0; current_offset_seconds=0; utc_source_a=""; utc_source_b=""; }
};
// AZIntent retains strategy/result lineage. This record additionally freezes
// EVERY native request field before Send, including deviation and filling mode.
struct AZSimpleRequest
{
   string intent_id; MqlTradeRequest request;
   AZSimpleRequest() { ZeroMemory(request); }
};
struct AZSimpleState
{
   AZBinding binding; string profile_id,profile_version; long generation;
   // In-memory interoperability carrier. The compact codec deliberately omits
   // controls (except genuine baseline), components, events, migration and the
   // legacy operating trailer. Manual adoption is outside Simple's own scope.
   AZState engine;
   AZBar pending_m5[],pending_h1[]; int m5_cursor,h1_cursor;
   long startup_cutoff,last_strategy_close,reconciled_server;
   string reconciliation_phase; AZSimpleRequest requests[];
   // Effective historical map and sourced current caches commit atomically
   // with lifecycle; a refreshed profile file is never a second transaction.
   AZClockMap clock; AZCalendarEvidence calendar;
   long calendar_checked_utc,current_checked_server,current_checked_utc,current_expires_server;
   int current_offset_seconds; string utc_source_a,utc_source_b;
   AZSimpleState() { generation=0; m5_cursor=0; h1_cursor=0; startup_cutoff=0;
      last_strategy_close=0; reconciled_server=0; reconciliation_phase="required";
      calendar_checked_utc=0; current_checked_server=0; current_checked_utc=0; current_expires_server=0; current_offset_seconds=0;
      utc_source_a=""; utc_source_b=""; }
};
struct AZSimpleStatus
{
   bool entries_enabled,protection_ok,ready; string reason,position,setup;
   double planned_risk,lots,stop,target;
   AZSimpleStatus() { entries_enabled=false; protection_ok=false; ready=false;
      planned_risk=0; lots=0; stop=0; target=0; }
};
#endif

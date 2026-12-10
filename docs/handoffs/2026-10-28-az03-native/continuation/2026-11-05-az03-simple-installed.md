# AZ03Simple — local installation status, 2026-11-05

Installed alongside the existing AZ03 in the actual portable terminal data directory:
`C:\Program Files\Five Percent Online MetaTrader 5`.
New entries default OFF; no real orders or Telegram messages were sent.
The operator has not attached or enabled Simple. Actual Observe verification remains pending.

The approved simpler EA uses one entries enable/pause button, fixed H1/M5 reads,
USD1,000 entry-to-SL risk (1% original USD100,000), structural SL, TP2.25,
liquidity sweep/rejection BE and existing account/region restrictions.
It does not require the legacy service or Review/Confirm file workflow.

## Verified frozen source

- EA and common harness compile: 0 errors, 0 warnings, build6230.
- Guarded Simple: **269/269**, accepted nonce `b4eebd205c3e47069c6ab32b7032e861`.
- Guarded state: **103/103**, accepted nonce `3c90f9c7e87b417e86654414437a096d`.
- Final Windows Python: **3184 passed, 26 skipped**, 239.17s, exit0.
- Earlier relevant native regressions: risk112, management403, strategy588 passed.
  These preceded the allocation-only BinaryIO reserve change; exact byte comparisons,
  final state103 and final Simple269 cover the subsequent codec change.
- Actual exported profile/state and provisioned private candidate passed exact native
  binary roundtrip and real Market.Configure/Restore. All536 retained bars preserved.
- Scoped reviews approved the codec allocation, optional NULL-ID handling and outward
  setup binding corrections. Strategy checkpoints, IDs and trading geometry preserved.

Provenance and the 27-file final source hash manifest are retained under this plan's
local `.superpowers/sdd/2026-11-04-az03-simple-ea/` workspace. No commit or push performed;
prior pending ROUND32–39 work remains intact.

## Installed and checked

- `MQL5/Experts/AZ03Simple.ex5`: exact tested artifact,730378bytes.
- `MQL5/Profiles/Presets/AZ03Simple.set`: exact staged preset.
- Binding Common Files `simple/profile.bin` and `simple/state.bin` exactly match the
  reviewed legacy export, generation1. No Simple owner.lock exists: Simple has not run.
- Installer completed with original legacy artifacts unchanged and retained rollback
  transaction `.tmp/simple-install-final-20261105/`.
- Profile expiry: **2026-11-08 19:34:24 UTC**. Missing historical clock coverage after
  prolonged offline/exposure still pauses entries; automatic historical recovery is
  intentionally not implemented.

## Resume here

The installer finished at approximately23:46 local. The operator subsequently opened
the production terminal (PID15948, launched by PowerToys). Root asked them to close it
once before the last state-only clock provisioning step. Do not kill this user-owned
terminal or attach/enable any EA automatically.

Fresh03's bounded bootstrap interval expired at23:42:46 local during the installer;
**do not apply its staged state**. No stale candidate was installed. Fresh04 acquisition
was correctly refused before mutation because the terminal was open; its directory
has not been created.

Once all terminals/testers are actually closed:

1. Root acquires a new read-only three-symbol/current-UTC capture using the existing
   private `capture-install-clock-evidence.py --tag installfresh04 --with-utc`, then
   closes only the exact root-launched terminal. Confirm flat inventory and binding.
2. Run the private offline `prepare-fresh-clock-provisioning.py --capture-dir .../installfresh04`.
   Review exact dated intervals, directly supported endpoint singletons and current600s
   bracket. Preserve the original18 rows/NY mapping and536 retained bars. Create the
   root review manifest only after that review, then stage privately using the emitted argv.
3. Compile/run the existing actual-restore diagnostic against that exact fresh staged
   state. The original Simple269/state103/Python source remains frozen; no code rerun
   is required merely because private clock evidence is refreshed.
4. Build the exact root apply manifest following `root-clock-apply-utility-handoff.md`,
   with the genuine `.tmp/simple-install-final-20261105/rollback.json` pristine-install
   proof. Validate, then execute the reviewed state-only atomic transaction while
   holding ownership. Preserve profile/engine/lifecycle/legacy bytes; only state.clock
   and generation advance. Never create a missing owner marker.
5. Open MT5 and ask the user to attach **AZ03Simple** and load its preset, entries OFF.
   Check actual logs/state for feed warmup, current clock, calendar and reconciliation.
   Only the user enables entries/AlgoTrading. No real test trade or Telegram.

The private progress ledger contains the exact current artifact paths and hashes.
This is an installation/validation report, not a release certificate or Live claim.

## Latest operator steering: wait for flat

After the operator closed MT5, fresh04 acquisition stopped correctly because actual
inventory contained one position. Three independent native reads returned1 position,
0 orders with successful API status. The existing NAS100 sell6.73lots has SL/TP and
is outside Simple ownership. Simple has never run; installed generation1 is unchanged.
The root-owned read terminal was closed. No existing trade was closed or amended.

The operator explicitly chose **keep the position and wait until the account is flat**.
Pause remaining clock provisioning/actual Observe until that condition is reported and
verified. Do not relax the flat gate or ask them to close a trade for installation.
Fresh04 is an incomplete retained directory; resume with fresh05 or another unique tag.
Source validation already passed; no test rerun is needed solely for new clock evidence.

## 2026-11-06: flat verified; clock provisioning applied

Operator reported flat. Direct native capture confirmed 0 positions and 0 pending orders. Fresh sourced clock staging and actual native Restore passed. The state-only transaction completed and verified generation 2, preserving profile, engine/lifecycle and legacy artifacts. Retained transaction: private ledger installfresh05/applied-transaction. The previous wait-for-flat and generation-1 resume instructions above are superseded; never repeat initial provisioning over a newer runtime state. Source remains frozen. Next: manual AZ03Simple attachment with installed AZ03Simple.set, entries OFF, then actual feed/clock/calendar/reconciliation checks. No Live activation or real test order performed.

## 2026-11-06: actual operation check and manual enablement

Operator attached AZ03Simple, loaded preset and confirmed enabling new entries on the panel. Root independently checked actual broker permissions, connected build6230, flat inventory, valid clock/calendar and ready reconciliation. The 18:25UTC M5 close was processed, and the clock automatically renewed from the initial observation to a fresh two-source observation. No order was manufactured for testing; actual send/fill/BE behavior on this account remains unobserved. Entry-toggle state is operator-reported UI state, not a persisted/directly-read flag. Keep terminal running; each EA reinitialization disables new entries. Profile expiry remains 2026-11-09 02:34:24 Asia/Bangkok (2026-11-08 19:34:24UTC); profile renewal is not automatic. Private before-enable/operator-confirmed/next-bar-renewal evidence retained under installfresh05.

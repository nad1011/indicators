### Task 14: Audited migration and read-only integration

**Dependencies:** Core1-13 and all companion-plan tasks pass first.

**Files:** Create `src/az03_native/migration.py`, `scripts/migrate_az03_native.py`,
`scripts/install_az03_native.ps1`, `tests/test_az03_native_migration.py`;
`mt5/Include/AZ03/Migration.mqh`, `mt5/Tests/AZ03/MigrationCases.mqh`;
modify `src/az03_mt5/runtime.py:main` startup/config-owner checks,
`src/az03_mt5/execution.py:enabled`/send-boundary ownership checks and the relevant
setup sections of `docs/az03-mql5-ea.md`; create
`tests/test_az03_native_legacy_ownership.py` for those narrow legacy gates.

**Interfaces:** `build_migration(home: Path, reference: Path, output: Path) -> dict`
defaults dry-run; `verify_migration(artifact: dict, broker: dict) -> dict`;
`AZImportMigration(const string path,AZState&,AZError&)`. CLI has separate
`inspect`, `prepare` and `apply-observe` actions; none can enable Live.
Installer accepts explicit verified terminal/data paths and validates binding;
no arbitrary deletion/move or automatic chart/AlgoTrading activation.

- [ ] Tests assert exact preservation of consumed regions/attempt IDs/last close, source hash and binding. Refuse halted/unknown execution, open AZ03 positions, pending orders/amendments, wrong account, expired daily evidence and changed artifact hash. Expired/stopped manual consents do not auto-adopt trades.

```python
assert imported_state["consumed"] == original_state["consumed"]
assert imported_state["attempts"] == original_state["attempts"]
assert unknown_intent_migration["applied"] is False
assert native_owner_legacy_attempt["send_count"] == 0
```
- [ ] Run migration Python/native suites RED.
- [ ] Implement local backups and checksummed artifact verification, stopped Python-runner/lock checks and exclusive execution-owner handoff. Set durable `execution_owner="native"` in the legacy local config only at validated cutover; legacy CLI startup and Executor send/amend boundaries must refuse native ownership. Default missing key retains Python behavior. Do not require clearing a missing-history halt by deleting state: resolve it from fresh coherent broker data and proven no send in flight, retain recovery audit. Preserve original files; import into new namespace only once with durable marker. Start Observe only by the documented native attach step. Provision existing Telegram locally without printing its token; service attachment remains explicit.
- [ ] Dry-run on bound read-only account state. Apply only after declared checks pass; if positions/unknowns exist, leave migration pending. Stage the new read-only dashboard launcher and disable legacy live launch/control paths at cutover without deleting rollback evidence. Test that old Python entry points cannot start while native ownership marker is active. Rollback requires importing native locks/fills before Python can regain ownership.
- [ ] Commit: `feat: add audited AZ03 native migration and observe installation`.


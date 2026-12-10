### Task 8: Full differential replay and timing gate

**Files:** Create `src/az03_native/compare.py`, `scripts/compare_az03_native.py`;
`tests/test_az03_native_compare.py`; extend `AZ03Harness.mq5` replay mode.

**Interfaces:** `compare_journals(reference: Path,native: Path,manifest: Path) -> dict`;
CLI `--pack <dir> --native <journal> --report <json>` exits1 on any unexplained
discrete/quantized discrepancy, missing row/decision, hash failure or restart mismatch.

- [ ] Tests assert a one-tick SL difference, changed source priority, omitted no-trade close, changed ID and incomplete native run all fail. Raw diagnostic float tolerance must not hide a changed gate/price. Include >2^53 IDs and source null fields.

```python
assert compare_journals(reference, one_tick_wrong, manifest)["passed"] is False
assert compare_journals(reference, omitted_close, manifest)["passed"] is False
assert compare_journals(reference, exact_native, manifest)["passed"] is True
```
- [ ] Run Python comparator tests RED.
- [ ] Implement comparator and native full-window replay with serialized intermediate checkpoints. Use the complete declared exported live/recent window plus synthetic coverage; bind source hashes, time assumptions and all quality flags. Export reference stage decisions through a read-only wrapper of existing pure functions, not a reimplementation of their logic.
- [ ] Run comparator tests, native `replay -InputPack <pack>` and checkpoint restores; require zero unexplained mismatches. Measure per-close processing max/p95 and first-eligible setup delay against15seconds on the declared machine/build. Fail if any eligible fixture can only be evaluated after its entry window. Do not infer market truth from parity.
- [ ] Commit: `test: prove full-window native AZ03 decision parity`.


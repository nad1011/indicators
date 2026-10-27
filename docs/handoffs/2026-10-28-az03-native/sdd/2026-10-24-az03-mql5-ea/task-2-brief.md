### Task 2: Define wire types, exact identity and numeric boundary primitives

**Files:** Create `contracts/az03-native-v1.schema.json`; `src/az03_native/contracts.py`;
`mt5/Include/AZ03/{Types,Wire,Identity,Numeric}.mqh`;
`mt5/Tests/AZ03/ContractCases.mqh`; `tests/test_az03_native_contracts.py`.

**Interfaces:** `validate_record(record: dict, kind: str) -> dict`;
`AZEncodeEvent(const AZEvent &event,string &json,AZError &error)`;
`AZPythonPart(const AZIdentityPart &part,string &text,AZError &error)` and
`AZStableId(const AZIdentityPart &parts[],string &id,AZError &error)`.
Add `AZIdentityPart` to Types. `AZOutward(double price,double tick,bool up)` and
`AZBeyond(double quote,double level,double tick,int sign)` implement reference
rounding/comparison; rational decimal operands have explicit overflow detection.

- [ ] Write native fixtures with expected `stable_id(*parts)` bytes/hash for null, bool, datetime, integers/floats, tuples, dict insertion order and every rule dataclass reachable in frozen AZ03. Assert `ticket="9007199254740993"` round-trips, exact tick crossing passes, just-below fails, outward rounding is directional.

```python
assert cases["python_identity"]["ids"] == frozen_reference_ids
assert cases["large_ticket"]["ticket"] == "9007199254740993"
assert cases["tick_threshold"]["decisions"] == [True, False]
```
- [ ] Run Python contract tests and native `contracts`; expect missing serializers/primitives to fail.
- [ ] Implement typed schema, transport JSON and separate identity serialization. `domain.stable_id` is SHA256 of `"|".join(str(p)...)` truncated to24hex, not SHA256 of canonical JSON. Preserve Python datetime/float/dataclass string forms using frozen vectors; reject unsupported representations. Use `CryptEncode` SHA256. Use decimal/rational comparisons where Python uses Decimal; no global tolerance. Define types referenced by subsequent tasks here, including constructors and nullability.
- [ ] Run both gates; compare hashes and discrete boundary outcomes exactly. Assert schema rejects nonfinite money, missing binding and undeclared versions.
- [ ] Commit: `feat: add AZ03 native contracts identity and numeric primitives`.


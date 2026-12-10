# Round 3 Observe scoped independent review

Reviewed read-only: changes from `cb4d27f` to working tree in `observe.py`,
`test_az03_native_observe.py`, `pyproject.toml`; certificate adapter integration.
No native invocation or source edits. Reproductions use the existing TEST
FIXTURE helpers, with their test-only reviewer key explicitly installed in the
Python process. No production trust was provisioned. Native writer files are
moving under another agent and were excluded from this review.

## P1 — Certificate accepts unrelated Observe/migration/monitor identities

Location: `src/az03_native/certificate.py:685` through adapter calls at 702/706.

The observation identity is checked only against caller-supplied `expected`;
it is not derived from/cross-checked against the accepted release manifest.
Migration verifies its own receipt/journal, and monitor verifies its own
caller-provided binding, but neither is joined to that observation/release
identity. Source-review closure equality does not establish these relations.

Reproduction executed with the unchanged current fixture helpers:

```python
import test_az03_native_observe as t
import az03_native.observe as o
from az03_native.certificate import certify
o.TRUSTED_REVIEW_KEYS = {'fixture-key-1': (
    'independent-reviewer-fixture',
    t.REVIEW_FIXTURE_KEY.public_key().public_bytes_raw(),
)}
manifest, results, files = t.release_fixture(tmp_path)
data = t.bundle(tmp_path, files)
cert = certify(manifest, results, data, now=t.NOW)
assert cert['coverage']['observation']['status'] == 'failed'  # FAILS
```

Observed actual identities:

- Release: login `123`, server `fixture-demo`, actual source-closure build hash.
- Observe: login `123`, server `fixture-broker`, build `a` repeated 64,
  reference `b` repeated 64, migration receipt digest `c` repeated 64.
- Migration receipt: login `1`, server `s`, build `b` repeated 64, actual
  migration reference `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
- Monitor independently uses the Observe fixture binding, unrelated to release
  and migration.

Despite these differences, `sources`, `native:smoke`, `observation`,
`migration_audit`, `monitor_native_integration`, `current_time_calendar`, and
`final_review` all return `passed`. Current overall remains pending because
other native gates are missing; the production key registry is also empty.
Those current barriers do not repair the absent relational check once genuine
remaining evidence and a reviewer pin become available.

Fix direction: derive one typed certification identity from authoritative
release/config/reference artifacts; compare account fields across the differing
release/Observe binding schemas explicitly. Join actual migration receipt
digest, commit sequence/generation and reference/build to Observe; join monitor
snapshot build/reference/binding and configuration as required. Do not accept
caller `expected` as an independent root of trust. The current positive wiring
test explicitly blesses cross-bound inputs and needs realistic matching data.

## P1 — Caller-controlled calendar time defeats current-calendar gate

Location: `src/az03_native/certificate.py:697`.

`certify(now=...)` uses an observation-supplied `now_utc` whenever supplied,
instead of certification time. Raw feed reparsing correctly checks internal
consistency but freshness can be checked against a stale historical time.

After constructing `manifest/results/files/data` as above:

```python
data['calendar'] = t.calendar_evidence()
data['now_utc'] = data['calendar']['verified_utc']
cert = certify(manifest, results, data, now=t.NOW)
assert cert['coverage']['current_time_calendar']['status'] == 'failed'  # FAILS
```

Executed result: calendar time `1792445800`, certification time `1793181600`
(over eight days later); `current_time_calendar` still `passed`.
Derive calendar freshness from authoritative `cert_now`, and validate any
supplied clock/server timestamp against that certified time mapping rather
than permitting unrelated caller times to establish freshness.

## P1 — Newly loadable trailing gap can bypass resume and count outage day

Locations: `observe.py:875` (`open`), `_append` gap_pending transition near 956,
`_complete_days` extension only for immediately following `start` at 440.

`open()` can now recover a persisted gap, but its returned writer accepts a
direct heartbeat without `resume()`. Coverage extends an outage through resumed
start only, so a direct post-open heartbeat escapes the extension. A first
heartbeat within day-edge tolerance can then certify an outage day.

Executed complete reproduction:

```python
from az03_native.observe import ObserveProducer, evaluate_observe
prod = t.producer(tmp_path)
start = t.BASE - 1800
prod.start(start, t.clock(start))
prod.record_gap(start, t.BASE - 300, 'persisted-before-restart', t.clock(t.BASE - 300))
reopened = ObserveProducer.open(tmp_path / 'observe')
reopened.heartbeat(t.BASE + 600, t.clock(t.BASE + 600))  # no resume
for day in range(2):
    for offset in range(1500, 86400, 900):
        epoch = t.BASE + day * 86400 + offset
        reopened.heartbeat(epoch, t.clock(epoch))
    if day == 0:
        epoch = t.BASE + 86400 + 600
        reopened.heartbeat(epoch, t.clock(epoch))
        reopened.record_rollover(epoch, t.clock(epoch))
        reopened.record_accepted_setup(epoch, t.clock(epoch), 'setup-after-reopened-gap')
epoch = t.BASE + 2 * 86400
reopened.stop(epoch, t.clock(epoch))
result = evaluate_observe(tmp_path / 'observe', t.expected())
assert result['status'] == 'failed'  # FAILS: actual passed
```

Actual `complete_days` is `[1728000000, 1728086400]`, count 2; record count
197, rollover 1, accepted setup 1. The first day includes the reopen outage
through +600 seconds. Fix must also cover hostile hand-built chains rather
than only prohibit one producer method. Conservatively extending each gap to
the first following recovery/coverage record, or explicitly modeling and
verifying recovery state, avoids relying solely on the immediate `start` kind.

## Checks without additional findings

Raw calendar parser comparison now binds full parsed rows and catches the
previous Medium-to-High id forgery. This remains consistency with supplied raw
response, not proof of transport origin; the patch correctly states that limit.
Ed25519 verification uses an established crypto library, signs the full strict
review envelope, compares actual source closure, pins reviewer identity/key
outside evidence, and ships no production test key. `cryptography>=43` is
declared. No cryptographic bypass found in reviewed code.

Scoped Observe/certificate tests were also run read-only; this does not
constitute full-tree, native, release or real Observe acceptance.

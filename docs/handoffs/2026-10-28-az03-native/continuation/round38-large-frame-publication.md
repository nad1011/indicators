# ROUND38 — large operating-frame publication

Continuation of the authorized runtime repair after ROUND37. Live and Telegram
remain disabled; this document does not certify a release.

## Actual failure and repair

After the operator confirmed `j.bin`, the actual service and EA marker/challenge
matched in twelve consecutive observations. With 452 retained coverage rows,
however, quote-proof observations arrived about 4.7–4.9 seconds apart. Newly
committed frames were already roughly three seconds old. Runtime refused with
`operating_observation_gap` / `operating_runtime_freshness`.

The native benchmark isolated the cost to the service-v2 publisher's repeated
per-byte hex string concatenation. Replaced that loop with the existing
preallocated `AZOperatingBytesToHex` helper in `ServiceInputs.mqh`. The payload,
wrapper, checksum, staging/rename protocol and three-second freshness limit are
unchanged. The v1 publisher is unchanged. No proof, journal, clock policy or
historical coverage was reset or invented.

## Regression evidence

Six new services assertions exercise a 512-row synthetic codec frame, measuring
encoding, wrapping, publishing and reading separately. This fixture is never
adopted as clock authority. It proves codec/publication performance and exact
byte equivalence, not historical coverage or proof replay authority.

- RED: `round38-red-services01`, nonce
  `3cea355c5fcd4fb7b2cd4ac6f39cbe13`; compile 0/0, exactly one timing failure.
  Encoding 12 ms, wrapping 1 ms, publication 3297 ms, reading 9 ms.
- GREEN: `round38-final-services01`, nonce
  `abda21bf60c34cc2871bf361a8455f9d`; 420/420 accepted, compile 0/0.
  Encoding 12 ms, wrapping 0 ms, publication 13 ms, reading 12 ms.
- Roundtrip field/digest and complete committed-wrapper byte equality passed in
  both runs. Payload lengths differ between runs because instance IDs differ;
  equality is checked against the reference within each run.
- Publishing and reading each have a fixture bound of 1000 ms, retaining
  headroom for the service's one-second sleep within runtime freshness.
- Registry services count is 420; native aggregate is 3910. Producer 108,
  integration 112 and controller 429 remain unchanged.
- Full Windows Python: 3101 passed, 26 skipped, 183.70 seconds;
  `.tmp/round38-full-python-final.log`.
- Final producer: `round38-final-producer01`, nonce
  `99a09d60e6594810a01a2002474e3475`; 108/108 accepted, compile 0/0.
- Final integration: `round38-final-integration01`, nonce
  `c3d3661f64fa4b10a81c5df3a366717d`; 112/112 accepted, compile 0/0.
- Scoped Ruff and `git diff --check` passed. Independent read-only review found
  no remaining Important defect or misleading evidence claim in this repair.

- Final controller: `round38-final-controller01`, nonce
  `01bd4e152d8240649592c8c4e64d43f5`; 429/429 accepted, EA/harness compile 0/0.
- `.tmp/verify-round38.py` independently checked retained artifact hashes,
  summary counts/nonces, protected-before/after equality, complete current
  native source maps and their equality across the four final runs. The five
  actual protected production files also matched their pre-test hashes.

All four affected suites passed (1069 assertions). This is not the full native
matrix.
Evidence is retained under `.tmp/round14-validation/round38-*`; private binding
and protected-file records stay private. Earlier diagnostic failures are not
accepted final evidence.

## Operator continuation

Installer preview and Apply succeeded. Independently compared installed binaries
with their accepted retained artifacts:

- Build: `13e4065b260d7f10a7a2bf42c79c1329cb85dd1b3ec0e2da490af3b0658c04a6`.
- EA SHA256: `d8e721d826d3d0a7f5ba3bd15307e898af3b7e13ee1eb3e085cacaa83c4f4177`.
- Service SHA256: `e52f18a9a9dea9b21651513df166fb94740f4b0628a12e6b829ae2d58d749bf4`.
- Reference remains `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.

Logs: `.tmp/round38-install-preview.log`, `.tmp/round38-install-apply.log`.
Final verification record: `.tmp/round38-final-verification.json`.

Prepared identity-only `k.bin` from actual journal tip 1405. Every non-build
configuration byte and the confirmed clock policy are preserved. Protected files
remained unchanged after installation/proposal creation. At that point the
proposal required manual Review/Confirm in MT5 and service startup with the
existing Telegram-disabled inputs. Do not repeat old clock confirmations.

The operator subsequently confirmed `k.bin` and started the service. Read-only
mechanical decoding and byte-exact re-encoding of committed journal tip 1422
verified the new build is confirmed, all non-build configuration bytes equal tip
1405, and the confirmed policy is identical. `k.bin` must not be reconfirmed.

Actual 30-second publication sampling: 120 reads, no decode errors, 29 distinct
produced observations, current marker/challenge matched throughout; frame ages
78–1172 ms, maximum observation interval 1125 ms. This establishes the service
publication improvement on retained production data, not clock adoption.

EA telemetry still reported `operating_runtime_stale_check` and UTC null in this
initial window. Later sampling found the telemetry publication frozen. Terminal
logs explain the latter: at 21:42:53 local (+07), the chart changed to H1, AZ03
initialization failed and MT5 removed the EA. An earlier M1 initialization had
also failed. These removed instances cannot provide current clock-readiness
evidence. The operator was asked to reattach AZ03 on NAS100 M5, keep that chart
at M5 and keep the service running. No further clock/build confirmation is
required. Any persistent runtime refusal after reattachment still needs fresh
diagnosis; do not infer it was resolved by publication timings.

Actual cadence, freshness and replay catch-up must then be checked with the
retained production proof. Fixture results alone do not establish actual clock
readiness. Historical warmup/outage coverage and other entry gates remain subject
to their real evidence. Risk remains USD 1000 entry-to-SL, costs separate, with
unchanged TP/structural SL/liquidity BE and manual Live confirmation.

# ROUND14 proof batch pathname — internal contract ruling

Read-only review of the approved proof-store requirements, the reviewed raw-v2 plan, current batch encoder/store paths, the services publication diagnosis, and the previously supplied empty-production inventory. No native execution, tests, product edits, subagents, account actions, installation, Live or Telegram. Only this report is written.

## Ruling

**APPROVED: adopt the fixed-length locator `v2-<SHA256(complete_wrapped_batch)>.bin` as the narrow documented internal amendment for the new raw-v2 stream. Additional user permission is unnecessary.** This changes a storage locator within the already approved capability; it changes no authorization, typed proof payload, record digest, sequence/prefix rule, observation interval, retained evidence, or trading behavior.

The original design284 and the current plan57 specify sequence-bearing filenames, so the change must be explicit rather than presented as the same literal contract. That naming detail is an engineering choice, unlike changing who can confirm policy or changing raw proof preimage semantics. The intended production home was absent at the supplied `2026-10-30T12:59:18.185244+00:00` inventory, with no journal/head/policy/service or proof files. Given no deployed raw-v2 stream or consumed dependency, no production migration or user authority change is involved. Recheck/refuse conflicting state at initialization; this historical observation does not authorize resetting a subsequently nonempty stream.

The coordinator supplied the completed native probe result after the initial diagnosis: the original260character absolute/195character relative pathname failed FileOpen with error5003; the identical5154bytes in the same folder under a shorter191character absolute pathname opened, wrote all5154bytes and flushed with zero error. This establishes the pathname boundary as the cause of that publication failure. This reviewer did not execute the probe. A filename ruling does not establish that the services suite passes or resolve its separately identified fixture collision/pointer failures.

## Exact locator contract

1. Encode the complete raw-v2 batch payload with unchanged binding, first/last sequence, previous batch name/SHA and ordered complete records. Apply the unchanged `az03-clock-proof-batch-v2` committed wrapper. Let `B` be those exact complete wrapped bytes and `H=lowercase_hex(SHA256(B))`.
2. The only canonical production basename is `v2-` + `H` + `.bin`, exactly71ASCII characters. Retain the full64hex digest. No directory component, drive syntax, traversal, alternate spelling, extra suffix, uppercase hash or truncated hash is accepted.
3. `head.last_batch_name` must equal that canonical basename, `head.last_batch_sha256` must equal H, and hashing the bytes actually read must produce H. The last record digest remains `head.last_digest`; it must not be confused with this batch hash.
4. Every noninitial batch's `previous_batch_name` must be the canonical basename derived from its `previous_batch_sha256`. Replay checks that relation before following it and then checks the actual predecessor bytes, decoded sequence range and record hash/prefix chain. Only the first batch has empty previous fields. Empty-head rules remain unchanged.
5. Preserve existing raw-v2 batch/head wrapper names and all field order. No new field or v3 wrapper is needed before production: the locator is already carried as a string, and the explicit amendment freezes its canonical value. Current sequence-named synthetic raw-v2 archives remain byte-exact for inspection and are not silently renamed, converted, imported or accepted by a fallback production resolver. Hex-v1 prototype wrappers remain refused.
6. Write/verify immutable batch bytes and all referenced artifacts before the exact retained head, latest raw-v2 head pointer and referencing service frame. Existing-addressed files must match exactly; no overwrite, truncation, prefix reset or substitute-latest lookup is allowed.

There is no circular hash: the batch contains its predecessor's filename, not its own filename or the future head. Compute its wrapper first, hash it, derive its name, then construct the referencing head. Later batch/head preimages naturally include the amended previous-name strings; regenerate new synthetic expected bytes/digests accordingly without rewriting archives or legacy state/migration/reference oracles.

## Path budget and the limit of this remedy

Fixed names prevent sequence growth from increasing the basename. The existing prefixed name is75characters with one-digit endpoints and87characters when both endpoints reach1048576; removing only `v2-` would leave the original design's same12character growth problem. A stable locator is narrower than changing the runner root, binding derivation, nonce namespace or validation/isolation model.

It does **not** make arbitrary Windows roots valid. Define `P` as the UTF16-code-unit length of the actual normalized absolute bound home including its trailing separator. For the proposed layout:

| Destination | Absolute length excluding terminating NULL |
| --- | ---: |
| `clock-proof/v2-<64hex>.bin` | P + 83 |
| `clock-proof/artifacts/<64hex>` | P + 86 |
| Same artifact with an appended `.tmp` | P + 90 |

Enforce the conservative259character maximum excluding NULL on **every absolute final and staging path**, including the full Common data directory and `Files` prefix. Final batch paths require P<=176 and artifact paths require P<=173. Appending `.tmp` to the longest artifact name would require P<=169. The diagnosed fixture has P=173: its proposed final batch would be256characters and its artifact259, so a same-name `.tmp` staging policy would still fail. Use a stricter runtime boundary if subsequently established; do not assume OS long-path configuration changes MQL FileOpen behavior.

**Required engineering guard:** budget all final and staging names before the first proof write. Current C1a `AZLoopWriteBinary` writes directly and adds no temporary suffix. Task3's immutable writer must use bounded shorter staging basenames in the same appropriate directory to support atomic publish without lengthening the64hex destination; reserve their complete fixed length, transaction uniqueness, exclusive-writer handling, flush and rename behavior explicitly. Refuse an unsupported home up front with a specific path-capacity error. Never truncate hashes, guess another home, drop nonce/binding isolation, relocate an existing stream, or let filename errors publish partial authority. Include pointers, descriptors and other proof files in this check and preserve prospective retained-byte/capacity preflight. Python must count Windows UTF16 units for non-ASCII roots rather than UTF8 bytes or Unicode scalar count. Task3 also owns global existing-home/prototype-stream refusal; the C1a codec amendment does not claim that writer safeguard has been implemented.

## Scoped changes and acceptance evidence

- Amend the current plan's filename rule and add this ruling as the locator-contract decision. Preserve the approved capability and legacy/frozen evidence.
- Update native/Python batch encoders, the canonical-name validator/resolver, head/previous-link checks and synthetic bytes/digest fixtures together. **Both native and Python replay must require exact basename hash = head/link batch SHA = SHA256(actual complete wrapped bytes)**, not merely accept a short arbitrary filename.
- Pin deterministic complete-wrapper hash/name parity,71character names at sequence1 and1048576, two linked batches, exact head resolution, malformed/hash-mismatched filenames, changed wrapped bytes, traversal and prototype refusal. Keep decoded sequence metadata validation independent of filenames.
- Retain the native lane's confirmed FileOpen/write/flush/error probe evidence. Verify the applicable boundary for final and staging publication paths, then real service batch/artifact/head publication before frame publication and restart replay at the approved fixture root. Include a maximum-sequence batch, supported-limit and one-unit-over-limit path preflight, and every staging path; no production writes are needed for this evidence.

This ruling permits the narrow engineering correction in C1a once the coordinator records the locator amendment in the plan. Implementation remains subject to its focused native/Python checks and independent review. It grants no production readiness or operator authority; Live/Telegram and all risk/strategy/clock recovery restrictions remain unchanged.

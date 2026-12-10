# ROUND15 pre-implementation engineering review: physical path and coalesce digest

Read-only review before next patch. No code edits/tests/native runs. Reviewed integration04-artifact-boundary-evidence.json and current store/writer/producer source. Controller01 left undisturbed.

Decision: proposed narrow fixes are technically justified, subject to constraints below. They repair availability/canonical publication defects; they do not complete operating-clock authority integration or resolve the seven earlier findings.

## Physical path guard

Evidence file contains five retained artifacts with 63-character names, absolute path_length258, and full content SHA256 equal to that name plus its missing last hex digit. This is strong evidence for the reported truncation at intended259-unit destinations in this MT5/Windows lane. It establishes the observed boundary defect; it does not certify all <=258 operations across environments.

Current OperatingClock.mqh:35–47 permits259; writer Begin at:1945 guards only HomeIsAbsolute. Native production store homes are Common Files relative. CAZFileProofStore.Configure(:1806–1810) currently only checks nonempty string; PutBytesAtomic(:1843–1863) trusts FileMove success without checking the canonical target. Thus relative-home resolution must be validated at store boundary, before creating directories or publishing any artifact/batch/head. Updating only Writer's absolute-home guard would leave production gap open.

Required constraints:

- Compute physical root from TerminalInfoString(TERMINAL_COMMONDATA_PATH)+Files+the Common Files relative home; normalize separator/trailing-separator convention consistently. Keep actual native I/O paths relative with FILE_COMMON, rather than replacing them with unsupported absolute I/O paths.
- Define supported relative-home syntax. Reject drive-qualified/rooted/UNC homes and parent traversal or normalize them unambiguously before validation. Calculate UTF16 units, not UTF8 bytes/code points; supplementary characters count twice in Python mirror.
- Enforce max258 for every longest final and staging destination before writes (83-character batch suffix,86-character artifact suffix,20-character head suffix for a trailing-separated home). Preserve full64 SHA256 artifact and71-character v2 batch names. Do not truncate, rename hashes, silently relocate production homes or edit frozen evidence.
- Store must remain unusable after failed Configure; prevent a failed reconfiguration silently retaining an older writable home. Public writer/store write methods should not bypass an unconfigured/failed guard. Validating store home independently of the Writer-supplied home avoids mismatched-home bypass.
- Native/Python path helpers/constants/docs/current tests must use the same258 bound. Python on-disk stores can retain host-path behavior outside the explicit Windows compatibility guard; do not accidentally reject normal POSIX temporary paths using a Windows-only absolute syntax parser. State clearly what the mirror validates.
- Shortening only the isolated positive Timer fixture home is legitimate to place its artifacts within supported native capacity; keep it nonce-scoped under AZ03-Test. The original overlong relative-home case must become an explicit refusal/no-artifact/no-batch/no-head/no-frame regression. Assert the resolved physical length, not an assumed username/root length.
- Add exact258 acceptance and259 refusal cases with Unicode UTF16 accounting, plus canonical final filename/read-back assertions for the actual native file-store path. Consider verifying canonical final existence/bytes immediately after FileMove before returning success; this protects against silent rename anomalies even inside the declared bound. This extra verification should not claim rollback if a truncated orphan already exists.

This stricter guard may refuse reading/recovery setup on already unsupported homes if Configure is shared by read/write consumers. Treat that as an explicit fail-closed limitation; do not delete/migrate old evidence or claim the shortened fixture repairs existing production data.

## Coalesce committed-record digest

ClockProducer.mqh:91–104 BuildRecords derives base and previous digest from current writer state. Poll commits quote/step/coalesce at:424, advancing writer.NextSequence/LastDigest, then calls BuildRecords again at:440–444. That second construction represents a hypothetical later batch, not the committed records; row spans can replay correctly while proof_chain_digests disagree. The diagnosed cause is confirmed by source.

Using writer.LastDigest immediately after successful CommitBatch is correct in the emit_coalesce branch because that branch emits exactly three records and coalesce is the final kind at index2. Preserve coalesce_seq=precommitbase+2 and step digest from precommit BuildRecords. Avoid any postcommit reconstruction or fallible second encoding. Capture the returned writer head digest before any other mutation; ideally assert/test that head.last_sequence equals coalesce_seq. Existing single-writer transaction discipline must remain.

Retain the 300-step producer/replay exact coverage equality RED case, checking digest and proof_chain_digests, not merely45 mapping rows. Also verify coalesce thresholds256/512/768/1024 (where exercised), writer failure leaves prior view/head unchanged, and subsequent steps after a coalesce retain correct row proof digest. No recomputation of historical frozen reports is authorized.

## Scope and claim limits

Both proposals preserve serialized formats, evidence identities, risk/session/account logic and clock thresholds. Changes must be independently reviewed after implementation and tested on actual native file operations plus Python mirror. No Live, production attach, migration or Telegram action follows. Existing orphan-transition component fixtures remain component inputs and confer no journal authority.

"""ROUND14 Task B (repair-plan Tasks 2/3) Python mirror: real per-request
pair acquisition, continuous coverage, immutable global writer, bounded
replay cursor.

This is a MIRROR of the native implementation in
mt5/Include/AZ03/Services/ClockProducer.mqh and the cursor/writer in
mt5/Include/AZ03/OperatingClock.mqh. Native is authoritative; nothing here
grants operating capability, Live authority, or release, and no function
here wires a controller commit (MarkAccepted only records a cursor state
after the caller asserts its journal transaction committed; that wiring
belongs to Task 4 and is deliberately absent).

Fixed numbers (repair plan, verified against the plan text): lease 600 s
half-open, renewal 300 s, failure retry 60 s, one HTTP request per Step,
each request <= 3000 ms, normalized disagreement <= 2000 ms, poll target
1 s, observation/check gap 3000 ms allowed / 3001 ms breaks continuation,
records <= 1048576, all retained evidence <= 1 GiB, each record <= 64 KiB,
batch 1..256 records, every complete wrapper <= 1 MiB, view <= 512
segments, batch basename exactly v2-<SHA256(complete wrapped batch)>.bin
(71 chars), absolute path preflight 258 UTF16 units, coalesce <= 1024
raw-step references per payload, groups emitted after 256/512/768/1024
raw steps, sealed at 1024, <= 255 uncoalesced tail rows.

Production-provider resolution (ROUND13 residual): AZ03Network never
called SetBoundQuote. SetBoundQuote remains harness-compatibility only
and can NEVER satisfy per-request production proof. Production proof
comes from the per-request SymbolInfoTick provider (native
CAZNativeClockObservationSource in ClockProducer.mqh): one fresh bound
quote read before AND after EACH HTTP request, with server/login and
exact-symbol checks. A single quote before each Step or a pair-wide
bracket cannot satisfy this plan, and no pair-level alternative exists.

F2 resolution (ROUND16 Section A): Python _enc_optional_text now emits
the Text always, byte-identical to native AZStateCodeAZOptionalText;
the old Python-only absent format survives only as the versioned legacy
decoder in service_contracts.py (decode_clock_map_legacy) for migration
of retained old bytes, never for new cross-language bytes. Fixtures in
this module still use present optionals; absent-optional vectors live
in tests/test_az03_native_sectionA.py and ClockProvisioningCases.mqh
(sectionA_* cases, native NOT RUN here).
"""

import hashlib
import math
import os
from enum import IntEnum

from az03_native.service_contracts import (
    CANDIDATE_OFFSETS,
    COVERAGE_MAX_ROWS,
    LEASE_MAX_SECONDS,
    MAX_OBSERVATION_GAP_MSC,
    MAX_OFFSET_DISAGREEMENT_MSC,
    PROOF_BATCH_MAX_RECORDS,
    PROOF_MAX_BYTES,
    PROOF_MAX_RECORDS,
    PROOF_RECORD_MAX_BYTES,
    _dec_binding,
    _Reader,
    _unwrap_committed,
    clock_map_digest,
    coverage_digest,
    decode_proof_batch,
    encode_proof_batch,
    encode_proof_head,
    encode_proof_record,
    policy_digest,
    proof_batch_name,
    proof_path_capacity,
    resolve_proof_home,
    validate_lease_policy,
    validate_lease_structural,
)

RETRY_SECONDS = 60
REQUEST_MAX_MSC = 3000
COALESCE_THRESHOLDS = (256, 512, 768, 1024)
VIEW_MAX_SEGMENTS = 512
PATH_CAPACITY_UNITS = 258
RESERVE_BYTES = 134217728  # 128 MiB, per the repair plan
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()


class ClockError(ValueError):
    """Clock failure carrying the native-style refusal code."""

    def __init__(self, code, message=""):
        super().__init__(code)
        self.code = code
        self.message = message or code


def _fail(code):
    raise ClockError(code)


# ---------------------------------------------------------------- HTTP date

_MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
           "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}


def _header_value(headers, name):
    wanted = name.lower()
    for line in headers.split("\n"):
        line = line.rstrip("\r")
        if ":" not in line:
            continue
        field, value = line.split(":", 1)
        if field.strip().lower() == wanted:
            return value.strip()
    return None


def _headers_cached(headers):
    age = _header_value(headers, "Age")
    if age is not None and age != "0":
        return True
    return _header_value(headers, "CF-Cache-Status") == "HIT"


def parse_http_date(headers):
    """Parse an RFC 1123 GMT Date header to a UTC epoch (mirror of the
    native AZParseHttpDate / AZOperatingReplayHttpDate rules)."""
    import datetime

    value = _header_value(headers, "Date")
    if value is None:
        _fail("operating_http_proof")
    parts = value.split(" ")
    if len(parts) != 6 or len(parts[0]) != 4 or not parts[0].endswith(","):
        _fail("operating_http_proof")
    time_parts = parts[4].split(":")
    if (parts[2] not in _MONTHS or len(time_parts) != 3 or parts[5] != "GMT"
            or not all(p.isdigit() for p in (parts[1], parts[3], *time_parts))):
        _fail("operating_http_proof")
    second = int(time_parts[2])
    if second > 60:
        _fail("operating_http_proof")
    try:
        moment = datetime.datetime(int(parts[3]), _MONTHS[parts[2]],
                                   int(parts[1]), int(time_parts[0]),
                                   int(time_parts[1]),
                                   59 if second == 60 else second,
                                   tzinfo=datetime.UTC)
    except ValueError:
        _fail("operating_http_proof")
    return int(moment.timestamp()) + (1 if second == 60 else 0)


# ------------------------------------------------------- pair normalization

def normalize_pair(requests, pair_uptime):
    """Exact repair-plan normalization. requests: two dicts with
    start/end (uptime ms) and date (UTC epoch seconds). Returns the
    projections, anchor and lease observed UTC second. Date rounding and
    lease-second quantization live inside the 2000 ms tolerance; no extra
    tolerance is added anywhere."""
    if len(requests) != 2:
        _fail("operating_clock_source")
    projections = []
    for request in requests:
        start, end, date = request["start"], request["end"], request["date"]
        if end < start or end - start > REQUEST_MAX_MSC:
            _fail("operating_clock_slow")
        mid = (start + end) // 2
        ref = date * 1000 + 500  # the Date second's midpoint
        projections.append(ref + (pair_uptime - mid))
    if abs(projections[0] - projections[1]) > MAX_OFFSET_DISAGREEMENT_MSC:
        _fail("operating_clock_skew")
    anchor = (projections[0] + projections[1]) // 2
    return {"projections": projections, "anchor_msc": anchor,
            "observed_utc": anchor // 1000}


def check_candidate_offset(requests, quotes_per_request, observed_utc,
                           pair_uptime, authorized_offset):
    """For each candidate in {7200, 10800}: each request's broker quote
    midpoint against ref_i, plus each before/after quote against
    observed_utc*1000 + (quote_uptime - pair_uptime) + offset*1000, all
    within 2000 ms after quantization. Returns the fitting candidates."""
    fitting = []
    for offset in CANDIDATE_OFFSETS:
        ok = True
        for request, (before, after) in zip(requests, quotes_per_request, strict=False):
            ref = request["date"] * 1000 + 500
            midpoint = (before["server_msc"] + after["server_msc"]) // 2
            if abs(midpoint - (ref + offset * 1000)) > MAX_OFFSET_DISAGREEMENT_MSC:
                ok = False
            for quote in (before, after):
                predicted = (observed_utc * 1000
                             + (quote["observed_uptime_msc"] - pair_uptime)
                             + offset * 1000)
                if abs(quote["server_msc"] - predicted) > MAX_OFFSET_DISAGREEMENT_MSC:
                    ok = False
        if ok:
            fitting.append(offset)
    return fitting


def history_digest(rows, binding):
    """Digest of the historical map built from rows (present optionals
    in this helper; absent optionals are canonical since Section A)."""
    clock_map = {
        "envelope": {"version": "1", "kind": "clock_map",
                     "time_basis": "server", "binding": dict(binding),
                     "utc": (True, "2026-01-01T00:00:00+00:00")},
        "id": "clock-1",
        "server_from": rows[0]["server_from"] if rows else 0,
        "server_until": rows[-1]["server_until"] if rows else 0,
        "offset_seconds": rows[0]["offset_seconds"] if rows else 0,
        "verified": True,
        "evidence_id": (True, "ev-1"),
        "map_version": "1",
        "rows": [dict(r) for r in rows],
        "ny_rows": [],
    }
    return clock_map_digest(clock_map)


def _validate_quote_payload(payload, binding=None):
    if (not payload.get("symbol") or type(payload.get("server_msc")) is not int
            or payload["server_msc"] <= 0
            or type(payload.get("observed_uptime_msc")) is not int
            or payload["observed_uptime_msc"] < 0
            or type(payload.get("active_lease_record")) is not int
            or payload["active_lease_record"] < 0
            or not payload.get("bid", 0) > 0
            or not payload.get("ask", 0) >= payload["bid"]):
        _fail("operating_quote_proof")
    if binding is not None and payload["symbol"] != binding["symbol"]:
        _fail("operating_quote_binding")


def _validate_row(row):
    if (row["server_from"] >= row["server_until"]
            or row["utc_from"] >= row["utc_until"]
            or row["server_from"] - row["offset_seconds"] != row["utc_from"]
            or row["server_until"] - row["offset_seconds"] != row["utc_until"]
            or row["offset_seconds"] not in CANDIDATE_OFFSETS
            or not row["provenance"] or not row["version"]):
        _fail("operating_row_invalid")


# ------------------------------------------------------------- proof stores

class DictStore:
    """Minimal dict-backed store (used for corruption tests)."""

    def __init__(self, batches, artifacts):
        self.batches = dict(batches)
        self.artifacts = dict(artifacts)
        self.heads = {}
        self.latest_head = None
        self.latest_head_bytes = None

    def put_batch(self, name, data):
        self.batches[name] = data

    def put_artifact(self, sha256, data):
        if hashlib.sha256(data).hexdigest() != sha256:
            _fail("operating_artifact_sha")
        # Content-addressed immutability (mirrors FileProofStore and
        # the native store): a different payload under an existing
        # address refuses instead of silently replacing it.
        existing = self.artifacts.get(sha256)
        if existing is not None and existing != data:
            _fail("operating_artifact_sha")
        self.artifacts[sha256] = data

    def read_batch(self, name):
        if name not in self.batches:
            _fail("operating_batch_missing")
        return self.batches[name]

    def read_artifact(self, sha256):
        if sha256 not in self.artifacts:
            _fail("operating_artifact_missing")
        data = self.artifacts[sha256]
        if hashlib.sha256(data).hexdigest() != sha256:
            _fail("operating_artifact_sha")
        return data


class CountingStore:
    """Wraps a store and counts batch/artifact reads (replay instrumentation)."""

    def __init__(self, inner):
        self.inner = inner
        self.batch_reads = 0
        self.artifact_reads = 0
        self.batches = getattr(inner, "batches", None)
        self.artifacts = getattr(inner, "artifacts", None)

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def put_batch(self, name, data):
        return self.inner.put_batch(name, data)

    def put_artifact(self, sha256, data):
        return self.inner.put_artifact(sha256, data)

    def read_batch(self, name):
        self.batch_reads += 1
        return self.inner.read_batch(name)

    def read_artifact(self, sha256):
        self.artifact_reads += 1
        return self.inner.read_artifact(sha256)


class FileProofStore:
    """Filesystem proof store with bounded shorter same-directory staging
    basenames: artifacts/batches stage as 'a.tmp'/'b.tmp' and the head
    pointer as 'h.tmp' in the same directory, then rename to the final
    name. No guessed relocation: the caller preflights the destination
    with ProofWriter's absolute-home capacity check."""

    def __init__(self, directory):
        self.directory = directory
        os.makedirs(os.path.join(directory, "clock-proof", "artifacts"),
                    exist_ok=True)

    def _atomic_write(self, final_path, staging_name, data):
        staging = os.path.join(os.path.dirname(final_path), staging_name)
        with open(staging, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(staging, final_path)

    def put_batch(self, name, data):
        final = os.path.join(self.directory, "clock-proof", name)
        self._atomic_write(final, "b.tmp", data)

    def put_artifact(self, sha256, data):
        if hashlib.sha256(data).hexdigest() != sha256:
            _fail("operating_artifact_sha")
        final = os.path.join(self.directory, "clock-proof", "artifacts", sha256)
        if os.path.exists(final):
            if open(final, "rb").read() != data:
                _fail("operating_artifact_sha")
            return
        self._atomic_write(final, "a.tmp", data)

    def read_batch(self, name):
        path = os.path.join(self.directory, "clock-proof", name)
        if not os.path.exists(path):
            _fail("operating_batch_missing")
        with open(path, "rb") as handle:
            return handle.read()

    def read_artifact(self, sha256):
        # Present-empty is VALID: an empty file is returned, not refused.
        # Absent still fails. (This is Task 3's owned piece of the
        # empty-data story; generic SHA256(empty) was fixed in f1ddeac.)
        path = os.path.join(self.directory, "clock-proof", "artifacts", sha256)
        if not os.path.exists(path):
            _fail("operating_artifact_missing")
        with open(path, "rb") as handle:
            data = handle.read()
        if hashlib.sha256(data).hexdigest() != sha256:
            _fail("operating_artifact_sha")
        return data


def _empty_head(binding):
    return {"binding": dict(binding), "first_sequence": 0, "last_sequence": 0,
            "last_digest": "", "last_batch_name": "", "last_batch_sha256": "",
            "retained_record_count": 0, "retained_byte_count": 0,
            "manifest_digest": ""}


def _batch_header(raw):
    """Batch header fields only (no record decode): binding, first, last,
    previous name/sha, record count."""
    payload = _unwrap_committed(raw, "az03-clock-proof-batch-v2")
    reader = _Reader(payload)
    binding = _dec_binding(reader)
    first, last = reader.long(), reader.long()
    previous_name, previous_sha = reader.text(), reader.text()
    count = reader.integer()
    return {"binding": binding, "first_sequence": first, "last_sequence": last,
            "previous_batch_name": previous_name,
            "previous_batch_sha256": previous_sha, "count": count}

# ----------------------------------------------------------- global writer

class ProofWriter:
    """One bound proof-writer transaction at a time (callers serialize;
    a busy writer blocks the operation instead of racing or resetting).

    Retained-byte semantics (native writer, review I1): head
    retained_byte_count is the FULL retained total -- batches +
    artifacts + distinct head payloads + the current pointer -- never
    batches only. The cursor checks record count exactly and the byte
    total only against the 1 GiB bound.

    Flush order (never reordered): artifacts -> immutable batch ->
    immutable head payload -> latest head pointer -> referencing frame
    (the frame step is the caller's, after commit returns). Preflight
    (record/batch/wrapper/capacity/path) runs atomically before any
    store write, so a refused commit writes nothing and changes no
    sequence. fail_after in {"artifact", "batch", "head", "pointer"}
    fault-injects after that stage for boundary tests: already-written
    immutable bytes remain, but the pointer (and therefore any frame)
    never references an incomplete commit."""

    def __init__(self, store, binding, absolute_home=None, fail_after=None,
                 relative_home=None, common_data_path=None):
        # ROUND16 P1 store-boundary preflight, absolute AND relative
        # homes alike. A refusal here raises before the writer object
        # escapes, so no failed configuration leaves a usable writer
        # (Python has no reconfigure; the native store/writer
        # Configure invalidation is covered by native cases).
        if absolute_home is not None and relative_home is not None:
            _fail("operating_path_capacity")
        if absolute_home is not None and not proof_path_capacity(absolute_home):
            _fail("operating_path_capacity")
        if relative_home is not None:
            try:
                resolved = resolve_proof_home(relative_home, common_data_path)
            except ValueError:
                _fail("operating_path_capacity")
            if not proof_path_capacity(resolved):
                _fail("operating_path_capacity")
        self.store = store
        self.binding = dict(binding)
        self.fail_after = fail_after
        self.head = _empty_head(binding)
        self.next_sequence = 1
        self.last_digest = ""
        self.prev_batch_name = ""
        self.prev_batch_sha = ""
        self._heads = {}  # head SHA256 -> wrapped head payload bytes
        self._pointer_bytes = b""
        # ROUND16 Section B: bounded begin state. begin_step advances
        # the retained-head verification by at most one batch per call;
        # begin() loops it only for callers that explicitly want a
        # single-shot startup (tests, service startup).
        self._begin_cursor = None
        self._begin_head = None
        self._begin_lineages = []

    def _store_put(self, kind, *args):
        if kind == "batch":
            self.store.put_batch(*args)
        else:
            self.store.put_artifact(*args)

    def begin_step(self, lineages=None):
        """One bounded begin step: returns PENDING (call again; the
        cursor is retained) or READY (head installed; the writer may
        allocate sequences). An ERROR raises ClockError and discards
        the begin cursor (never resumed from an error). Each step
        decodes at most one batch (<= 256 records); the latest head
        pointer is read once, at the first step."""
        latest = getattr(self.store, "latest_head", None)
        if latest is None:
            return ReplayStatus.READY
        if self._begin_cursor is None:
            self._begin_cursor = ReplayCursor()
            self._begin_head = dict(latest)
            self._begin_lineages = list(lineages or [])
            status = self._begin_cursor.reset_and_verify(
                self._begin_head, self.store, self._begin_lineages)
        else:
            status = self._begin_cursor.advance(
                self._begin_head, self.store, self._begin_lineages)
        if status == ReplayStatus.READY:
            latest = self._begin_head
            self._begin_cursor = None
            self._begin_head = None
            self.head = dict(latest)
            self._install_head(latest)
            return status
        if status == ReplayStatus.ERROR:
            code = self._begin_cursor.error_code()
            self._begin_cursor = None
            self._begin_head = None
            _fail(code or "operating_replay_error")
        return status

    def _install_head(self, latest):
        self.next_sequence = latest["last_sequence"] + 1
        self.last_digest = latest["last_digest"]
        self.prev_batch_name = latest["last_batch_name"]
        self.prev_batch_sha = latest["last_batch_sha256"]
        heads = getattr(self.store, "heads", None)
        if isinstance(heads, dict):
            self._heads = dict(heads)
        pointer = getattr(self.store, "latest_head_bytes", None)
        if isinstance(pointer, bytes):
            self._pointer_bytes = pointer

    def begin(self, lineages=None):
        """Restore the global writer head and verify the full retained
        prefix at process startup BEFORE allocating the next sequence.
        Restores no runtime anchors. lineages=None accepts the stream's
        own first non-candidate lineage as active. Single-shot
        convenience: loops the bounded begin_step primitive; Timer
        paths must drive begin_step once per call instead."""
        latest = getattr(self.store, "latest_head", None)
        if latest is None:
            return self.head
        status = self.begin_step(lineages)
        while status == ReplayStatus.PENDING:
            status = self.begin_step(lineages)
        # READY already installed the head via _install_head.
        return self.head

    def commit(self, records, artifacts):
        """records: dicts (digest computed if absent, verified if
        present); artifacts: (sha256, bytes) pairs. Returns the new head.
        Raises before writing anything on any preflight failure."""
        if not records:
            _fail("operating_batch_size")
        # --- preflight: encode everything, check every bound first ---
        prepared = []
        expected_sequence = self.next_sequence
        expected_previous = self.last_digest
        for record in records:
            staged = dict(record)
            if staged.get("sequence") != expected_sequence:
                _fail("operating_record_sequence")
            if staged.get("previous_digest") != expected_previous:
                _fail("operating_record_chain")
            if staged.get("kind") not in ("quote", "http", "lease", "step",
                                          "coalesce", "transition"):
                _fail("operating_proof_kind")
            # The mirror encoder requires the exact pre-digest key set.
            claimed_digest = staged.pop("digest", None)
            try:
                encoded = encode_proof_record(staged)
            except ValueError as exc:
                _fail(str(exc) or "operating_encode")
            raw = _record_bytes(encoded)
            if len(raw) > PROOF_RECORD_MAX_BYTES:
                _fail("operating_record_size")
            if claimed_digest and claimed_digest != encoded["digest"]:
                _fail("operating_record_digest")
            staged["digest"] = encoded["digest"]
            prepared.append(staged)
            expected_sequence += 1
            expected_previous = staged["digest"]
        for sha256, data in artifacts:
            if hashlib.sha256(data).hexdigest() != sha256:
                _fail("operating_artifact_sha")
        if self.head["retained_record_count"] + len(prepared) > PROOF_MAX_RECORDS:
            _fail("operating_proof_capacity")
        # Split into batches of <= 256 records; encode each batch and the
        # head before writing anything.
        batches = []  # (name, wrapped)
        prev_name, prev_sha = self.prev_batch_name, self.prev_batch_sha
        for start in range(0, len(prepared), PROOF_BATCH_MAX_RECORDS):
            chunk = prepared[start:start + PROOF_BATCH_MAX_RECORDS]
            try:
                name, wrapped = encode_proof_batch(chunk, previous_name=prev_name,
                                                   previous_sha=prev_sha)
            except ValueError as exc:
                _fail(str(exc) or "operating_encode")
            if len(wrapped) > 1048576:
                _fail("operating_wrapper_size")
            batches.append((name, wrapped))
            prev_name, prev_sha = name, hashlib.sha256(wrapped).hexdigest()
        new_bytes = sum(len(w) for _, w in batches)
        new_head = dict(self.head)
        new_head["first_sequence"] = (self.head["first_sequence"]
                                      if self.head["last_sequence"] > 0
                                      else prepared[0]["sequence"])
        new_head["last_sequence"] = prepared[-1]["sequence"]
        new_head["last_digest"] = prepared[-1]["digest"]
        new_head["last_batch_name"], new_head["last_batch_sha256"] = batches[-1]
        new_head["last_batch_sha256"] = hashlib.sha256(batches[-1][1]).hexdigest()
        new_head["retained_record_count"] = (self.head["retained_record_count"]
                                             + len(prepared))
        # Full-total retained semantics, matching the native writer
        # (review I1): retained_byte_count counts batches + artifacts
        # + distinct head payloads + the current pointer, NOT batches
        # only. Native formula, mirrored here in two passes like the
        # native writer: encode a provisional head to learn the wrapped
        # head size, then set the total and re-encode (the published
        # head). Artifact bytes are counted unconditionally per commit,
        # as in the native formula, so a repeated identical artifact
        # overstates the physical total by that artifact's size in both
        # languages (fail-closed, same direction as native).
        new_head["retained_byte_count"] = (self.head["retained_byte_count"]
                                           + new_bytes)
        # The mirror head encoder requires the exact pre-manifest key set.
        head_for_encode = {k: v for k, v in new_head.items()
                           if k != "manifest_digest"}
        try:
            wrapped_head, full_head = encode_proof_head(head_for_encode)
        except ValueError as exc:
            _fail(str(exc) or "operating_encode")
        if len(wrapped_head) > 1048576:
            _fail("operating_wrapper_size")
        old_pointer = (len(self._pointer_bytes)
                       if isinstance(self._pointer_bytes, bytes) else 0)
        artifact_bytes = sum(len(data) for _, data in artifacts)
        new_total = (self.head["retained_byte_count"] - old_pointer
                     + 2 * len(wrapped_head) + new_bytes + artifact_bytes)
        if new_total > PROOF_MAX_BYTES:
            _fail("operating_proof_capacity")
        new_head["retained_byte_count"] = new_total
        head_for_encode = {k: v for k, v in new_head.items()
                           if k != "manifest_digest"}
        try:
            wrapped_head, full_head = encode_proof_head(head_for_encode)
        except ValueError as exc:
            _fail(str(exc) or "operating_encode")
        if len(wrapped_head) > 1048576:
            _fail("operating_wrapper_size")
        head_sha = hashlib.sha256(wrapped_head).hexdigest()
        # --- flush order: artifacts, batch, head payload, pointer ---
        # ROUND16 P1 canonical-publication verification (mirrors the
        # native store): after a put, the artifact/batch must be
        # addressable by its full name with matching content, before
        # the writer state advances or any pointer references it. A
        # failed verification raises before the head advances, so no
        # frame can reference an unverified publication. Stores that
        # expose no read method skip verification (nothing to check
        # against); every store in this tree exposes reads.
        for sha256, data in artifacts:
            existing = None
            try:
                existing = self.store.read_artifact(sha256)
            except Exception:
                existing = None
            if existing is not None:
                if hashlib.sha256(existing).hexdigest() != sha256:
                    _fail("operating_artifact_sha")
            else:
                self._store_put("artifact", sha256, data)
                read_back = getattr(self.store, "read_artifact", None)
                if read_back is not None:
                    try:
                        back = read_back(sha256)
                    except Exception:
                        back = None
                    if back is None or hashlib.sha256(back).hexdigest() != sha256:
                        _fail("operating_artifact_sha")
        if self.fail_after == "artifact":
            _fail("operating_publish_write")
        for name, wrapped in batches:
            self.store.put_batch(name, wrapped)
            read_batch = getattr(self.store, "read_batch", None)
            if read_batch is not None:
                try:
                    back = read_batch(name)
                except Exception:
                    back = None
                if back != wrapped:
                    _fail("operating_store_write")
        if self.fail_after == "batch":
            _fail("operating_publish_write")
        self._heads[head_sha] = wrapped_head
        try:
            store_heads = getattr(self.store, "heads", None)
            if not isinstance(store_heads, dict):
                self.store.heads = {}
                store_heads = self.store.heads
            store_heads[head_sha] = wrapped_head
        except Exception:
            pass
        if self.fail_after == "head":
            _fail("operating_publish_write")
        self.store.latest_head_bytes = wrapped_head
        self.store.latest_head = dict(full_head)
        if self.fail_after == "pointer":
            _fail("operating_publish_write")
        # Only now does the writer state advance: no publication may
        # reference incomplete evidence.
        self.head = dict(full_head)
        self.next_sequence = prepared[-1]["sequence"] + 1
        self.last_digest = prepared[-1]["digest"]
        self.prev_batch_name, self.prev_batch_sha = batches[-1]
        self.prev_batch_sha = hashlib.sha256(batches[-1][1]).hexdigest()
        self._pointer_bytes = wrapped_head
        return dict(self.head)


def _record_bytes(encoded_record):
    """Full encoded record bytes (for the 64 KiB bound)."""
    from az03_native.service_contracts import _record_canonical

    return _record_canonical(encoded_record, with_digest=True)


def read_all_records(store, head):
    """Read the whole retained stream for a head, ascending by sequence."""
    if head["last_sequence"] == 0:
        return []
    names = []
    name = head["last_batch_name"]
    while True:
        raw = store.read_batch(name)
        header = _batch_header(raw)
        names.append(name)
        if not header["previous_batch_name"]:
            break
        name = header["previous_batch_name"]
    records = []
    for batch_name in reversed(names):
        batch = decode_proof_batch(store.read_batch(batch_name))
        records.extend(batch["records"])
    return records


def count_retained_bytes(store, head):
    """Count ALL on-disk retained evidence once by physical immutable
    artifact (batches, raw bodies, descriptor artifacts, head payloads),
    plus pointers as retained bytes. Heads are counted per distinct
    retained head payload; the latest pointer is one more file."""
    batches_total = 0
    seen_batches = set()
    name = head["last_batch_name"] if head["last_sequence"] > 0 else ""
    while name and name not in seen_batches:
        seen_batches.add(name)
        raw = store.read_batch(name)
        batches_total += len(raw)
        header = _batch_header(raw)
        name = header["previous_batch_name"]
    artifacts_total = 0
    artifacts = getattr(store, "artifacts", None)
    if isinstance(artifacts, dict):
        for _sha256, data in artifacts.items():
            artifacts_total += len(data)
    heads = getattr(store, "heads", None)
    head_total = 0
    if isinstance(heads, dict):
        head_total = sum(len(data) for data in heads.values())
    pointer = getattr(store, "latest_head_bytes", None)
    pointer_total = len(pointer) if isinstance(pointer, bytes) else 0
    total = batches_total + artifacts_total + head_total + pointer_total
    return {"batches": batches_total, "artifacts": artifacts_total,
            "head_payload": head_total, "pointer": pointer_total,
            "total": total}


# ------------------------------------------------------------ replay cursor

class ReplayStatus(IntEnum):
    ERROR = -1
    PENDING = 0
    READY = 1


class ReplayCursor:
    """Process-local incremental replay. PENDING has an empty error and
    confers no capability; ERROR supplies a refusal code; READY means
    completely verified, not committed authority. The cursor is never
    serialized or restored as proof. MarkAccepted only records a cursor
    state after the caller asserts its journal transaction committed;
    the journal transaction itself belongs to Task 4 and is NOT wired
    here, so an orphan transition can never install authority through
    this cursor."""

    def __init__(self):
        self._reset_state()

    def _reset_state(self):
        self._target = None
        self._lineages = []
        self._active_id = None
        self._raw_batches = {}       # name -> raw bytes (read once)
        self._batch_order = []       # ascending batch names for the target
        self._batch_index = {}       # name -> header dict (cached links)
        self._decode_pos = 0         # index into _batch_order decoded so far
        self._records = {}           # sequence -> record (verified)
        self._next_sequence = 1
        self._last_digest = ""
        self._view = []              # (row, proof_seq, digest, constituents)
        self._raw_steps = {}         # step sequence -> row
        self._quotes = {}
        self._https = {}
        self._leases = {}
        self._active_lease = None
        self._active_lease_seq = None
        self._frozen = False
        self._frozen_coverages = {}
        self._error = ""
        self._ready = None
        self._ready_head = None
        self._accepted_head = None
        self._accepted_coverage = None
        self._decode_count = 0
        self._coalesce_ref_counts = {}
        self._processed_bytes = 0

    # -- public status -------------------------------------------------
    def error_code(self):
        return self._error

    def ready_coverage(self):
        if self._ready is None:
            _fail("operating_replay_pending")
        return self._ready

    def segment_coverage(self, lineage_id, historical_digest, generation):
        """Coverage for ONE lineage only, mirroring native
        VerifiedCoverageForLineage (OperatingClock.mqh): the
        active lineage's view rows, or the frozen coverage kept
        for a non-active lineage, headed by the caller-supplied
        candidate descriptor values (historical digest and
        generation) — never by the active lease. A lineage with
        no rows yields an empty coverage, never the active
        lineage's rows. ROUND20 Item 8: validate_candidate_proof
        compares this segment, not the whole/active coverage, so
        a combined store's frozen operating rows can no longer
        falsely refuse a candidate whose own segment is empty."""
        if self._ready is None:
            _fail("operating_replay_pending")
        if lineage_id == self._active_id:
            view = self._view
        else:
            view = self._frozen_coverages.get(lineage_id, [])
        return self._coverage_dict(self._target["binding"],
                                   historical_digest, generation, view)

    def active_lineage_id(self):
        return self._active_id

    def coalesce_ref_counts(self):
        return dict(self._coalesce_ref_counts)

    def decode_count(self):
        return self._decode_count

    # -- target setup --------------------------------------------------
    def _set_target(self, head, store, lineages):
        self._reset_state()
        self._target = dict(head)
        self._lineages = list(lineages or [])
        if head["retained_byte_count"] > PROOF_MAX_BYTES:
            self._error = "operating_proof_capacity"
            return ReplayStatus.ERROR
        if head["last_sequence"] == 0:
            if head["last_batch_name"] or head["last_digest"]:
                self._error = "operating_head_empty"
                return ReplayStatus.ERROR
            self._ready = self._coverage_dict(head["binding"], "", 0, [])
            self._ready_head = dict(head)
            return ReplayStatus.READY
        # Walk the batch chain backwards reading RAW bytes only (headers
        # give the links; records are decoded one batch per call, <= 256
        # records per call, so no call decodes more than one batch).
        name, sha = head["last_batch_name"], head["last_batch_sha256"]
        order = []
        try:
            while True:
                if name != proof_batch_name(sha):
                    _fail("operating_batch_name")
                if name in self._batch_index:
                    raw = self._raw_batches[name]
                else:
                    raw = store.read_batch(name)
                    if hashlib.sha256(raw).hexdigest() != sha:
                        _fail("operating_batch_sha")
                    self._raw_batches[name] = raw
                header = _batch_header(raw)
                self._batch_index[name] = header
                order.append(name)
                if not header["previous_batch_name"]:
                    if header["previous_batch_sha256"]:
                        _fail("operating_batch_link")
                    break
                name, sha = (header["previous_batch_name"],
                             header["previous_batch_sha256"])
        except ClockError as exc:
            self._error = exc.code
            return ReplayStatus.ERROR
        except ValueError as exc:
            self._error = str(exc) or "operating_replay_error"
            return ReplayStatus.ERROR
        order.reverse()
        self._batch_order = order
        return None

    def _coverage_dict(self, binding, historical_digest, generation, view,
                       *, include_empty=False):
        # Preserve old empty-step preimages internally for exact coalesce
        # digest reconstruction; public coverage never contains empty rows.
        if not include_empty:
            view = [entry for entry in view
                    if entry[0]["server_from"] < entry[0]["server_until"]]
        coverage = {"binding": dict(binding),
                    "historical_digest": historical_digest,
                    "previous_digest": "", "digest": "",
                    "policy_generation": generation,
                    "sequence": len(view),
                    "rows": [row for row, _, _, _ in view],
                    "row_proof_records": [seq for _, seq, _, _ in view],
                    "proof_chain_digests": [digest for _, _, digest, _ in view]}
        coverage["digest"] = coverage_digest(coverage)
        return coverage

    def reset_and_verify(self, head, store, lineages):
        setup = self._set_target(head, store, lineages)
        if setup is not None:
            return setup
        return self._process(store)

    def advance(self, head, store, lineages):
        if self._target is None:
            return self.reset_and_verify(head, store, lineages)
        if (self._ready_head is not None
                and head["last_digest"] == self._ready_head["last_digest"]
                and head["last_sequence"] == self._ready_head["last_sequence"]):
            return ReplayStatus.READY  # repeated head is idempotent
        if (self._ready_head is None
                and head["last_digest"] == self._target["last_digest"]
                and head["last_sequence"] == self._target["last_sequence"]):
            return self._process(store)  # resume a mid-replay target
        if self._ready_head is not None and self._is_suffix(head, store):
            self._target = dict(head)
            self._ready = None
            self._ready_head = None
            return self._process(store)
        # A different, non-suffix head needs a fresh full replay.
        setup = self._set_target(head, store, lineages)
        if setup is not None:
            return setup
        return self._process(store)

    def _is_suffix(self, head, store):
        """True if the new head's chain reaches the verified prefix's
        LAST batch via cached links plus reads of new batches only (no
        reads of old batches). On success, _batch_order is extended with
        the new ascending batches and _decode_pos points at the first
        not-yet-decoded batch."""
        old_order = list(self._batch_order)
        if not old_order:
            return False
        old_set = set(old_order)
        name, sha = head["last_batch_name"], head["last_batch_sha256"]
        new_names_reversed = []
        try:
            while name not in old_set:
                if name != proof_batch_name(sha):
                    return False
                if name not in self._raw_batches:
                    raw = store.read_batch(name)
                    if hashlib.sha256(raw).hexdigest() != sha:
                        return False
                    self._raw_batches[name] = raw
                    self._batch_index[name] = _batch_header(raw)
                header = self._batch_index[name]
                new_names_reversed.append(name)
                if not header["previous_batch_name"]:
                    return False
                name, sha = (header["previous_batch_name"],
                             header["previous_batch_sha256"])
        except Exception:
            return False
        if name != old_order[-1]:
            return False  # branches from a middle batch: not a suffix
        new_order = list(reversed(new_names_reversed))
        self._batch_order = old_order + new_order
        self._decode_pos = len(old_order)
        return True

    def _process(self, store):
        """Decode and fold at most one batch (<= 256 records) per call."""
        if self._ready is not None:
            return ReplayStatus.READY
        if self._decode_pos >= len(self._batch_order):
            return self._finish()
        name = self._batch_order[self._decode_pos]
        self._decode_pos += 1
        try:
            batch = decode_proof_batch(self._raw_batches[name])
            self._decode_count += len(batch["records"])
            self._processed_bytes += len(self._raw_batches[name])
            for record in batch["records"]:
                self._fold(record, store)
        except ClockError as exc:
            self._error = exc.code
            return ReplayStatus.ERROR
        except ValueError as exc:
            self._error = str(exc) or "operating_replay_error"
            return ReplayStatus.ERROR
        if self._decode_pos < len(self._batch_order):
            return ReplayStatus.PENDING
        return self._finish()

    def _finish(self):
        head = self._target
        if self._next_sequence - 1 != head["last_sequence"]:
            self._error = "operating_batch_sequence"
            return ReplayStatus.ERROR
        if self._last_digest != head["last_digest"]:
            self._error = "operating_head_digest"
            return ReplayStatus.ERROR
        if len(self._records) != head["retained_record_count"]:
            self._error = "operating_head_count"
            return ReplayStatus.ERROR
        # Bound check, not exact batch equality (review I1, matching
        # the native cursor): a native-style head carries the FULL
        # retained total (batches + artifacts + head payloads +
        # pointer), which a batch-only processed-byte sum can never
        # equal. Record count above is still exact; the byte total is
        # checked only against the 1 GiB bound, as natively.
        # _processed_bytes is still accumulated for instrumentation
        # but no longer gates acceptance.
        if head["retained_byte_count"] > PROOF_MAX_BYTES:
            self._error = "operating_proof_capacity"
            return ReplayStatus.ERROR
        historical = (self._active_lease["historical_digest"]
                      if self._active_lease else "")
        generation = (self._active_lease["policy_generation"]
                      if self._active_lease else 0)
        self._ready = self._coverage_dict(head["binding"], historical,
                                          generation, self._view)
        self._ready_head = dict(head)
        return ReplayStatus.READY

    # -- fold ----------------------------------------------------------
    def _lineage_role(self, record):
        lineage_id = record["lineage_id"]
        if lineage_id.startswith("candidate-"):
            return "candidate"
        if lineage_id.startswith("transition-"):
            return "transition"
        if not self._lineages:
            if self._active_id is None:
                self._active_id = lineage_id
            return "active" if lineage_id == self._active_id else "unknown"
        ids = [lineage.get("id") for lineage in self._lineages]
        if lineage_id not in ids:
            # Initial candidate records bind the exact policy BEFORE manual
            # confirmation. Retain that immutable pair prefix as evidence,
            # never as an active lease or coverage. A changed policy field,
            # or a candidate appearing after an active lease, still refuses.
            first = self._lineages[0]
            policy = first.get("policy")
            if self._active_lease is None and policy and policy["confirmed"]:
                confirmed_id = f"lineage-{policy['generation']}-{policy_digest(policy)}"
                candidate = dict(policy, confirmed=False)
                candidate_id = f"lineage-{policy['generation']}-{policy_digest(candidate)}"
                if first.get("id") == confirmed_id and lineage_id == candidate_id:
                    return "candidate"
            return "unknown"
        active = self._lineages[-1]
        for lineage in self._lineages:
            if lineage.get("active"):
                active = lineage
                break
        self._active_id = active.get("id")
        if lineage_id == active.get("id"):
            return "active"
        return "frozen"

    def _fold(self, record, store):
        if record["sequence"] != self._next_sequence:
            _fail("operating_record_sequence")
        if record["previous_digest"] != self._last_digest:
            _fail("operating_record_chain")
        self._next_sequence += 1
        self._last_digest = record["digest"]
        self._records[record["sequence"]] = record
        kind, payload = record["kind"], record["payload"]
        role = self._lineage_role(record) if kind != "transition" else "transition"
        if role == "unknown":
            _fail("operating_replay_lineage")
        if kind == "quote":
            _validate_quote_payload(payload)
            self._quotes[record["sequence"]] = payload
        elif kind == "http":
            self._fold_http(record, payload, store)
        elif kind == "lease":
            self._fold_lease(record, payload, role)
        elif kind == "step":
            if role == "candidate":
                _fail("operating_step_proof")
            if role == "frozen" and self._frozen:
                return  # unaccepted old suffix never expands frozen lineage
            self._fold_step(record, payload, role)
        elif kind == "coalesce":
            if role == "candidate":
                _fail("operating_coalesce_proof")
            if role == "frozen" and self._frozen:
                return
            self._fold_coalesce(record, payload, role)
        elif kind == "transition":
            self._fold_transition(record, payload)
        else:
            _fail("operating_proof_kind")

    def _fold_http(self, record, payload, store):
        expected = 204 if payload["source"] == "google_generate_204" else 200
        if (payload["source"] not in ("cloudflare_trace", "google_generate_204")
                or payload["status"] != expected
                or payload["request_end_uptime_msc"] < payload["request_start_uptime_msc"]
                or payload["request_end_uptime_msc"]
                - payload["request_start_uptime_msc"] > REQUEST_MAX_MSC):
            _fail("operating_http_proof")
        date = parse_http_date(payload["response_headers"])
        if _headers_cached(payload["response_headers"]):
            _fail("operating_http_proof")
        body = store.read_artifact(payload["response_body_sha256"])
        if hashlib.sha256(body).hexdigest() != payload["response_body_sha256"]:
            _fail("operating_artifact_sha")
        _validate_quote_payload(payload["before"])
        _validate_quote_payload(payload["after"])
        if payload["before"]["server_msc"] > payload["after"]["server_msc"]:
            _fail("operating_http_proof")
        if (payload["before"]["observed_uptime_msc"]
                > payload["request_start_uptime_msc"]
                or payload["request_end_uptime_msc"]
                > payload["after"]["observed_uptime_msc"]):
            _fail("operating_http_proof")
        self._https[record["sequence"]] = {"date": date, "payload": payload}

    def _fold_lease(self, record, payload, role):
        lease = payload["lease"]
        if role == "candidate" and not record["lineage_id"].startswith("candidate-"):
            validate_lease_structural(lease, self._lineages[0]["policy"])
        if (lease["source_version"] != "az03-clock-lease-v1"
                or lease["expires_utc"] != lease["observed_utc"] + LEASE_MAX_SECONDS
                or lease["expires_server"] != lease["observed_server"] + LEASE_MAX_SECONDS):
            _fail("operating_lease_proof")
        refs = {"cloudflare_trace": payload["cloudflare_http_record"],
                "google_generate_204": payload["google_http_record"]}
        for source, ref in refs.items():
            entry = self._https.get(ref)
            if entry is None or entry["payload"]["source"] != source:
                _fail("operating_lease_proof_ref")
        dates = [self._https[refs["cloudflare_trace"]]["date"],
                 self._https[refs["google_generate_204"]]["date"]]
        if abs(dates[0] - dates[1]) > 2:
            _fail("operating_http_proof")
        # Replay recomputes the exact pair normalization from raw
        # timestamps (start/end uptimes and reparsed Dates) and the
        # candidate-offset fit; it never trusts the lease summary.
        requests = []
        quotes = []
        for source in ("cloudflare_trace", "google_generate_204"):
            entry = self._https[refs[source]]["payload"]
            requests.append({"start": entry["request_start_uptime_msc"],
                             "end": entry["request_end_uptime_msc"],
                             "date": self._https[refs[source]]["date"]})
            quotes.append((entry["before"], entry["after"]))
        normalized = normalize_pair(requests, lease["pair_uptime_msc"])
        if normalized["observed_utc"] != lease["observed_utc"]:
            _fail("operating_lease_proof")
        fitting = check_candidate_offset(requests, quotes, lease["observed_utc"],
                                         lease["pair_uptime_msc"],
                                         lease["offset_seconds"])
        if fitting != [lease["offset_seconds"]]:
            _fail("operating_offset_ambiguous_or_unauthorized")
        if role != "candidate":
            # Candidate leases never enter coverage lookup. Frozen leases
            # remain available to the mirror's historical segment replay.
            self._leases[record["sequence"]] = lease
        if role == "active":
            if self._active_lease is not None:
                old = self._active_lease
                if (old["historical_digest"] != lease["historical_digest"]
                        or old["policy_generation"] != lease["policy_generation"]
                        or old["policy_id"] != lease["policy_id"]):
                    _fail("operating_lease_proof")
            self._active_lease = lease
            self._active_lease_seq = record["sequence"]

    def _fold_step(self, record, payload, role):
        from_rec = self._quotes.get(payload["from_quote_record"])
        to_rec = self._quotes.get(payload["to_quote_record"])
        lease = self._leases.get(payload["lease_record"])
        if (from_rec is None or to_rec is None or lease is None
                or from_rec["active_lease_record"] != payload["lease_record"]
                or to_rec["server_msc"] <= from_rec["server_msc"]):
            _fail("operating_step_proof")
        if to_rec["active_lease_record"] != payload["lease_record"]:
            # Renewal split point: the to-quote is the first quote under
            # a newer lease of the same policy/generation/history, its
            # observation is at or after that lease's pair, and its UTC
            # lies inside the newer lease's window. The step itself
            # still closes under the OLD lease (window checked below).
            # Any other mismatch refuses.
            new_lease = self._leases.get(to_rec["active_lease_record"])
            if new_lease is None:
                _fail("operating_step_proof")
            # Validity under the newer lease is agreement within
            # 2000 ms of its anchor prediction at the quote's uptime
            # (the same check the producer applies on poll), not a
            # second-boundary window check: a shared quote may sit one
            # second below the new lease's anchor second while still
            # agreeing with it, exactly as a fresh pair's first quote
            # may precede its anchor second.
            to_utc_msc = (to_rec["server_msc"]
                          - new_lease["offset_seconds"] * 1000)
            predicted = (new_lease["observed_utc"] * 1000
                         + (to_rec["observed_uptime_msc"]
                            - new_lease["pair_uptime_msc"]))
            if (new_lease["policy_id"] != lease["policy_id"]
                    or new_lease["policy_generation"] != lease["policy_generation"]
                    or new_lease["historical_digest"] != lease["historical_digest"]
                    or to_rec["observed_uptime_msc"] < new_lease["pair_uptime_msc"]
                    or abs(to_utc_msc - predicted) > MAX_OFFSET_DISAGREEMENT_MSC):
                _fail("operating_step_proof")
        gap = (to_rec["observed_uptime_msc"] - from_rec["observed_uptime_msc"])
        if gap < 0 or gap > MAX_OBSERVATION_GAP_MSC:
            _fail("operating_step_proof")
        row = payload["row"]
        empty = (row["provenance"] == "operating"
                 and row["version"] == "observed-second-v1"
                 and from_rec["server_msc"] // 1000 == to_rec["server_msc"] // 1000
                 and row["server_from"] == from_rec["server_msc"] // 1000 + 1
                 and row["server_from"] == row["server_until"]
                 and row["utc_from"] == row["utc_until"])
        if not empty:
            _validate_row(row)
        legacy = (row["server_from"] == from_rec["server_msc"] // 1000
                  and row["server_until"] == to_rec["server_msc"] // 1000)
        observed = (row["provenance"] == "operating"
                    and row["version"] == "observed-second-v1"
                    and row["server_from"] == from_rec["server_msc"] // 1000 + 1
                    and row["server_until"] == to_rec["server_msc"] // 1000 + 1
                    and row["server_until"] >= row["server_from"])
        if not (legacy or observed):
            _fail("operating_step_proof")
        if (row["offset_seconds"] != lease["offset_seconds"]
                or row["utc_from"] != row["server_from"] - lease["offset_seconds"]
                or row["utc_until"] != row["server_until"] - lease["offset_seconds"]):
            _fail("operating_step_proof")
        if (row["utc_from"] < lease["observed_utc"]
                or row["utc_from"] >= lease["expires_utc"]
                or row["utc_until"] > lease["expires_utc"]):
            _fail("operating_step_proof")
        if self._view and row["server_from"] < self._view[-1][0]["server_until"]:
            _fail("operating_coverage_overlap")
        self._raw_steps[record["sequence"]] = row
        if role == "active":
            self._view.append((row, record["sequence"], record["digest"],
                               (record["sequence"],)))
        else:
            frozen = self._frozen_coverages.setdefault(
                self._lineage_id_of(record), [])
            frozen.append((row, record["sequence"], record["digest"],
                           (record["sequence"],)))

    def _lineage_id_of(self, record):
        return record["lineage_id"]

    def _fold_coalesce(self, record, payload, role):
        refs = payload["step_records"]
        if not refs or len(refs) > 1024 or len(set(refs)) != len(refs):
            _fail("operating_coalesce_proof")
        if refs != sorted(refs):
            _fail("operating_coalesce_proof")
        rows = []
        for ref in refs:
            if ref not in self._raw_steps:
                _fail("operating_coalesce_proof_ref")
            # Cached preimage/index only: a raw step is never re-read
            # from the store for a coalesce, and participates in at most
            # the four successive growing-group coalesces (256/512/768/
            # 1024) by construction of the producer.
            self._coalesce_ref_counts[ref] = \
                self._coalesce_ref_counts.get(ref, 0) + 1
            rows.append(self._raw_steps[ref])
        for first, second in zip(rows, rows[1:], strict=False):
            if (first["server_until"] != second["server_from"]
                    or first["utc_until"] != second["utc_from"]
                    or first["offset_seconds"] != second["offset_seconds"]):
                _fail("operating_coalesce_gap")
        row = payload["row"]
        _validate_row(row)
        if (row["server_from"] != rows[0]["server_from"]
                or row["server_until"] != rows[-1]["server_until"]
                or row["utc_from"] != rows[0]["utc_from"]
                or row["utc_until"] != rows[-1]["utc_until"]
                or row["offset_seconds"] != rows[0]["offset_seconds"]):
            _fail("operating_coalesce_proof")
        view = self._view if role == "active" else \
            self._frozen_coverages.setdefault(self._lineage_id_of(record), [])
        historical = (self._active_lease["historical_digest"]
                      if self._active_lease else "")
        generation = (self._active_lease["policy_generation"]
                      if self._active_lease else 0)
        pre = self._coverage_dict(self._target["binding"], historical,
                                  generation, view)
        if pre["digest"] != payload["prior_coverage_digest"]:
            legacy_pre = self._coverage_dict(
                self._target["binding"], historical, generation, view,
                include_empty=True)
            if legacy_pre["digest"] != payload["prior_coverage_digest"]:
                _fail("operating_coalesce_proof")
        refset = set(refs)
        kept = []
        for entry in view:
            span = entry[0]
            constituents = set(entry[3])
            if (span["server_from"] >= row["server_from"]
                    and span["server_until"] <= row["server_until"]
                    and constituents <= refset):
                continue  # wholly covered, including a prior coalesced prefix
            if (span["server_from"] < row["server_until"]
                    and span["server_until"] > row["server_from"]):
                _fail("operating_coalesce_proof")
            kept.append(entry)
        kept.append((row, record["sequence"], record["digest"], tuple(refs)))
        if role == "active":
            self._view = kept
        else:
            self._frozen_coverages[self._lineage_id_of(record)] = kept

    def _fold_transition(self, record, payload):
        if payload["old_policy_generation"] >= payload["new_policy_generation"]:
            _fail("operating_transition_proof")
        for field in ("old_lineage_root", "new_lineage_root",
                      "old_historical_digest", "new_historical_digest",
                      "old_proof_digest", "new_policy_digest",
                      "candidate_lease_digest", "preserved_state_digest",
                      "consumed_mapping_digest"):
            value = payload.get(field)
            if type(value) is not str or not value:
                _fail("operating_transition_proof")
        # A valid transition with NO matching committed controller
        # transaction remains retained evidence only: it freezes the old
        # lineage coverage and installs nothing. Activation is Task 4.
        self._frozen = True

    # -- adoption helpers (no authority is granted here) ----------------
    def proves_coverage_advance(self, accepted_head, accepted_coverage,
                                target_head, proposed_coverage):
        """Requires accepted == last MarkAccepted state and target ==
        completely verified READY target; replays every intervening
        retained coverage transition in temporary state. Temporary
        versions grant no authority and are never committed."""
        if self._accepted_head is None or self._accepted_coverage is None:
            return False
        if (accepted_head.get("last_digest") != self._accepted_head.get("last_digest")
                or accepted_head.get("last_sequence")
                != self._accepted_head.get("last_sequence")):
            return False
        if (accepted_coverage.get("digest") != self._accepted_coverage.get("digest")
                or accepted_coverage.get("rows") != self._accepted_coverage.get("rows")):
            return False
        if self._ready_head is None or self._ready is None:
            return False
        if (target_head.get("last_digest") != self._ready_head.get("last_digest")
                or target_head.get("last_sequence")
                != self._ready_head.get("last_sequence")):
            return False
        if (proposed_coverage.get("digest") != self._ready.get("digest")
                or proposed_coverage.get("rows") != self._ready.get("rows")):
            return False
        # Temporary fold from the accepted view over the intervening
        # verified records (step/coalesce only, in sequence order).
        view = [(row, seq, digest, (seq,))
                for row, seq, digest in zip(
                    accepted_coverage["rows"],
                    accepted_coverage["row_proof_records"],
                    accepted_coverage["proof_chain_digests"], strict=False)]
        # Rebuild constituents from the verified stream: for steps the
        # constituent is itself; for coalesces it is the referenced set.
        # The temporary fold below recomputes the view from the accepted
        # rows plus intervening records, then compares byte-for-byte.
        temp_view = list(view)
        start = accepted_head["last_sequence"]
        for sequence in range(start + 1, target_head["last_sequence"] + 1):
            record = self._records.get(sequence)
            if record is None:
                return False
            if record["kind"] == "step":
                row = record["payload"]["row"]
                temp_view.append((row, sequence, record["digest"], (sequence,)))
            elif record["kind"] == "coalesce":
                refs = record["payload"]["step_records"]
                row = record["payload"]["row"]
                refset = set(refs)
                kept = []
                for entry in temp_view:
                    if (entry[0]["server_from"] >= row["server_from"]
                            and entry[0]["server_until"] <= row["server_until"]
                            and set(entry[3]) <= refset):
                        continue
                    kept.append(entry)
                kept.append((row, sequence, record["digest"], tuple(refs)))
                temp_view = kept
        historical = (self._active_lease["historical_digest"]
                      if self._active_lease else "")
        generation = (self._active_lease["policy_generation"]
                      if self._active_lease else 0)
        temp = self._coverage_dict(target_head["binding"], historical,
                                   generation, temp_view)
        return (temp["rows"] == proposed_coverage["rows"]
                and temp["digest"] == proposed_coverage["digest"])

    def mark_accepted(self, head, coverage):
        """Cursor operation ONLY: records acceptance after the caller
        asserts the exact journal transaction committed. It cannot mark
        a different or unverified head/coverage accepted, and it wires
        no journal transaction (Task 4)."""
        if self._ready_head is None or self._ready is None:
            return False
        if (head.get("last_digest") != self._ready_head.get("last_digest")
                or head.get("last_sequence")
                != self._ready_head.get("last_sequence")):
            return False
        if (coverage.get("digest") != self._ready.get("digest")
                or coverage.get("rows") != self._ready.get("rows")):
            return False
        self._accepted_head = dict(head)
        self._accepted_coverage = dict(coverage)
        return True


def coverage_advance_verified(accepted, proposed, replayed, historical):
    """Structural/equality/partition checks plus direct-step validation:
    each real predecessor-to-successor mutation must advance sequence
    and name its immediate predecessor digest. This cannot establish a
    transitive chain from summary arguments alone; skipped versions
    require the cursor's proves_coverage_advance over retained records."""
    if accepted["binding"] != proposed["binding"]:
        _fail("operating_coverage_binding")
    if accepted["rows"]:
        if proposed["previous_digest"] != accepted["digest"]:
            _fail("operating_coverage_chain")
        if proposed["sequence"] <= accepted["sequence"]:
            _fail("operating_coverage_sequence")
        for i, row in enumerate(accepted["rows"]):
            if i >= len(proposed["rows"]) or proposed["rows"][i] != row:
                # Coalescing is the only permitted non-prefix change:
                # the replayed coverage must equal the proposed view.
                if replayed["rows"] != proposed["rows"]:
                    _fail("operating_coverage_prefix")
                break
    if proposed["digest"] != coverage_digest(proposed):
        _fail("operating_coverage_digest")
    if replayed["rows"] != proposed["rows"]:
        _fail("operating_coverage_replay")
    if len(proposed["rows"]) > COVERAGE_MAX_ROWS:
        _fail("operating_coverage_capacity")
    return True

# ------------------------------------------------------- record builders

def quote_record(binding, sequence, previous_digest, lineage_id, quote):
    return {"binding": dict(binding), "sequence": sequence,
            "lineage_id": lineage_id, "kind": "quote",
            "previous_digest": previous_digest, "payload": dict(quote)}


def http_record(binding, sequence, previous_digest, lineage_id, payload):
    return {"binding": dict(binding), "sequence": sequence,
            "lineage_id": lineage_id, "kind": "http",
            "previous_digest": previous_digest, "payload": dict(payload)}


def lease_record(binding, sequence, previous_digest, lineage_id, lease,
                 cloudflare_http_record, google_http_record):
    return {"binding": dict(binding), "sequence": sequence,
            "lineage_id": lineage_id, "kind": "lease",
            "previous_digest": previous_digest,
            "payload": {"lease": dict(lease),
                        "cloudflare_http_record": cloudflare_http_record,
                        "google_http_record": google_http_record}}


def step_record(binding, sequence, previous_digest, lineage_id,
                from_quote_record, to_quote_record, lease_record_seq, row):
    return {"binding": dict(binding), "sequence": sequence,
            "lineage_id": lineage_id, "kind": "step",
            "previous_digest": previous_digest,
            "payload": {"from_quote_record": from_quote_record,
                        "to_quote_record": to_quote_record,
                        "lease_record": lease_record_seq,
                        "row": dict(row)}}


def coalesce_record(binding, sequence, previous_digest, lineage_id,
                    prior_coverage_digest, step_records, row):
    return {"binding": dict(binding), "sequence": sequence,
            "lineage_id": lineage_id, "kind": "coalesce",
            "previous_digest": previous_digest,
            "payload": {"prior_coverage_digest": prior_coverage_digest,
                        "step_records": list(step_records),
                        "row": dict(row)}}


def transition_record(binding, sequence, previous_digest,
                      old_generation, new_generation):
    """A valid transition record (evidence only). The record's lineage
    id is transition-<SHA256(descriptor payload)> per the repair plan;
    no controller commit is involved, so it installs nothing."""
    payload = {
        "binding": dict(binding),
        "old_lineage_root": hashlib.sha256(b"old-root").hexdigest(),
        "new_lineage_root": hashlib.sha256(b"new-root").hexdigest(),
        "old_historical_digest": hashlib.sha256(b"old-hist").hexdigest(),
        "new_historical_digest": hashlib.sha256(b"new-hist").hexdigest(),
        "old_policy_generation": old_generation,
        "new_policy_generation": new_generation,
        "old_proof_sequence": sequence - 1,
        "old_proof_digest": previous_digest,
        "new_policy_digest": hashlib.sha256(b"new-policy").hexdigest(),
        "candidate_lease_digest": hashlib.sha256(b"cand-lease").hexdigest(),
        "preserved_state_digest": hashlib.sha256(b"preserved").hexdigest(),
        "consumed_mapping_digest": hashlib.sha256(b"consumed").hexdigest(),
    }
    from az03_native.service_contracts import encode_payload

    descriptor_sha = hashlib.sha256(encode_payload("transition", payload)).hexdigest()
    record = {"binding": dict(binding), "sequence": sequence,
              "lineage_id": "transition-" + descriptor_sha, "kind": "transition",
              "previous_digest": previous_digest, "payload": payload}
    return encode_proof_record(record)


# ------------------------------------------------------------- the producer

class ClockProducer:
    """Continuous proof producer. Polls every Step (including calendar /
    idle Steps: poll() makes no HTTP request, it only observes). One
    HTTP request per Step is a transport property of acquire_pair: each
    of the two pair requests happens on its own Step in production
    wiring; in this mirror a pair acquisition performs exactly two
    requests (one per source) and continuity polls perform none.

    The producer never touches Telegram: telegram_ops stays 0, and no
    Telegram endpoint is ever requested through its transports."""

    def __init__(self, binding, policy, historical_rows, challenge, writer,
                 source, http, candidate=False):
        validate_lease_policy(policy)
        # ROUND20 Item 1: a candidate producer pairs under the staged
        # UNCONFIRMED policy (native Configure accepts unconfirmed;
        # the operating producer still requires confirmed). A
        # candidate lease is evidence-only: it is never installed
        # as an operating lease, never renewed, and never stepped
        # (poll refuses), so its coverage stays zero rows.
        if not candidate and not policy["confirmed"]:
            _fail("operating_policy_unconfirmed")
        self.candidate = bool(candidate)
        if policy["historical_digest"] != history_digest(historical_rows, binding):
            _fail("operating_policy_map_digest")
        self.binding = dict(binding)
        self.policy = dict(policy)
        self.historical_rows = [dict(r) for r in historical_rows]
        self._challenge = challenge
        self.writer = writer
        self.source = source
        self.http = http
        self.telegram_ops = 0
        self.lineage_id = ("lineage-%d-%s"  # noqa: UP031 - Preserve native wire identity preimage.
                           % (policy["generation"], policy_digest(policy)))
        self.lease = None
        self._lease_record_seq = None
        self._old_lease = None
        self._old_lease_record_seq = None
        self._split_pending = False
        self._last_quote = None       # (quote payload, record sequence)
        self._last_observation_uptime = None
        self._pending_first = False
        self._bootstrap_required = False
        self._restored_from_proof = False
        self._view = []               # (row, proof_seq, digest, constituents)
        self._group_steps = []        # raw step sequences, current group
        self._group_coalesce = None   # view entry of current group coalesce
        self._pending_coalesce = None  # (group, row) installed post-commit
        self.pair_uptime_msc = 0
        self.produced_uptime_msc = 0
        self.gap = False
        self.next_retry_uptime = None
        self.marker_published = True  # fresh process marker precedes frames
        self._frame = None

    # -- helpers -------------------------------------------------------
    def lineages(self):
        return [{"id": self.lineage_id,
                 "historical_digest": self.policy["historical_digest"],
                 "policy_digest": policy_digest(self.policy),
                 "generation": self.policy["generation"], "active": True}]

    def coverage_rows(self):
        return [dict(row) for row, _, _, _ in self._view]

    def _coverage_dict(self):
        coverage = {"binding": dict(self.binding),
                    "historical_digest": self.policy["historical_digest"],
                    "previous_digest": "", "digest": "",
                    "policy_generation": self.policy["generation"],
                    "sequence": len(self._view),
                    "rows": [row for row, _, _, _ in self._view],
                    "row_proof_records": [seq for _, seq, _, _ in self._view],
                    "proof_chain_digests": [d for _, _, d, _ in self._view]}
        coverage["digest"] = coverage_digest(coverage)
        return coverage

    def _current_challenge(self):
        if isinstance(self._challenge, dict):
            return dict(self._challenge)
        return dict(self._challenge.current())

    def _frame_dict(self):
        return {"produced_uptime_msc": self.produced_uptime_msc,
                "pair_uptime_msc": self.pair_uptime_msc,
                "head": dict(self.writer.head),
                "coverage_rows": self.coverage_rows(),
                "lease": dict(self.lease) if self.lease else None,
                "service_instance": self._current_challenge().get("service_instance", ""),
                "consumer_instance": self._current_challenge().get("consumer_instance", ""),
                "challenge_nonce": self._current_challenge().get("nonce", ""),
                "marker_published": self.marker_published}

    def _check_challenge_frozen(self, frozen):
        if self._current_challenge() != frozen:
            _fail("operating_challenge_changed")

    # -- restart view restore (ROUND16 Section B) -----------------------
    def restore_from_coverage(self, coverage, head):
        """Restore the producer view from a cursor the caller already
        drove to READY in bounded slices (one advance per Step; this
        method itself verifies nothing from the store). The coverage
        digest is recomputed from the copied rows/proofs/digests and
        must equal the supplied digest, and binding/history/
        generation must equal this policy's; otherwise the view is
        refused and left untouched. The restore NEVER revives a
        runtime anchor: the lease stays None, the last quote is
        cleared, the coalesce group starts empty, and the producer is
        in gap until a fresh pair is acquired under the fresh
        challenge held at construction. Old mappings are preserved
        exactly; the outage between the last retained row and the next
        fresh-pair step is never backfilled (the first post-pair step
        starts a new group, and a row discontinuity resets the group
        before counting, as in poll). Restored rows carry
        constituents of just their own proof sequence: a future
        coalesce can only absorb rows of its own new group, never a
        restored row, because new-group spans never overlap restored
        spans. The caller must have restored the writer head to the
        same head first (ProofWriter.begin_step loop). May only run
        once, on a fresh producer (empty view, no lease)."""
        if self.lease is not None or self._view:
            _fail("operating_producer_restore")
        if (self.writer.head.get("last_digest") != head.get("last_digest")
                or self.writer.head.get("last_sequence")
                != head.get("last_sequence")):
            _fail("operating_producer_restore")
        if (coverage.get("binding") != self.binding
                or coverage.get("historical_digest")
                != self.policy["historical_digest"]
                or coverage.get("policy_generation")
                != self.policy["generation"]):
            _fail("operating_producer_restore")
        rows = coverage.get("rows", [])
        proofs = coverage.get("row_proof_records", [])
        digests = coverage.get("proof_chain_digests", [])
        if not (len(rows) == len(proofs) == len(digests)):
            _fail("operating_producer_restore")
        for row in rows:
            _validate_row(row)
        view = [(dict(row), seq, digest, (seq,))
                for row, seq, digest in zip(rows, proofs, digests, strict=False)]
        # Recompute the digest over the restored view exactly as
        # _coverage_dict does, without trusting the supplied digest.
        check = {"binding": dict(self.binding),
                 "historical_digest": self.policy["historical_digest"],
                 "previous_digest": "", "digest": "",
                 "policy_generation": self.policy["generation"],
                 "sequence": len(view),
                 "rows": [row for row, _, _, _ in view],
                 "row_proof_records": [seq for _, seq, _, _ in view],
                 "proof_chain_digests": [d for _, _, d, _ in view]}
        check["digest"] = coverage_digest(check)
        if check["digest"] != coverage.get("digest"):
            _fail("operating_producer_restore")
        self._view = view
        # Fresh group: the next step after a fresh pair can never join
        # the pre-restart group (its raw-step prefix is not carried in
        # a coverage), and a row discontinuity would reset it anyway.
        self._group_steps = []
        self._group_coalesce = None
        self._pending_coalesce = None
        self._group_start_row = None
        self._group_last_until = None
        self._last_quote = None
        self._old_lease = None
        self._old_lease_record_seq = None
        self._split_pending = False
        self._pending_first = True
        self._bootstrap_required = True
        self.gap = True
        self._frame = self._frame_dict()
        return dict(self._frame)

    # -- pair acquisition (Task 2) --------------------------------------
    def acquire_pair(self, renewal=False):
        """Acquire one two-source pair with a fresh bound quote before
        and after EACH HTTP request (four actual quote reads). On
        failure the confirmed policy and any previous lease keep their
        original expiry; a failed renewal only arms a 60 s retry."""
        # ROUND20 Item 1: a candidate lease is evidence-only and is
        # never renewed — the Loop always pairs a candidate with
        # renewal=False, and a renewal of a candidate pair refuses
        # instead of installing anything.
        if self.candidate and renewal:
            _fail("operating_candidate_renewal")
        if renewal and self.lease is None:
            _fail("operating_lease_absent")
        # ROUND20 Item 1 fix (review I3): a candidate producer may
        # re-pair over a completed lease. Native PairStep restages a
        # pair over a completed lease (it resets m_pair_count on
        # completion and never checks lease presence), which is
        # exactly what the native Loop does when a stored candidate
        # result goes stale (Loop.mqh:1193-1213: clear result_ready,
        # fall through to PairStep). The lease-present guard stays
        # for operating producers, whose leases are installed.
        if (not renewal and self.lease is not None and not self.gap
                and not self.candidate):
            _fail("operating_lease_present")
        frozen = self._current_challenge()
        for field in ("service_instance", "consumer_instance", "nonce"):
            if not frozen.get(field):
                _fail("operating_challenge_changed")
        try:
            return self._acquire_pair_inner(renewal, frozen)
        except ClockError:
            now = self.source.uptime_msc()
            self.next_retry_uptime = now + RETRY_SECONDS * 1000
            raise

    def _acquire_pair_inner(self, renewal, frozen):
        requests = []
        quotes_per_request = []
        replies = []
        for source_name in ("cloudflare_trace", "google_generate_204"):
            before = self.source.quote(self.binding)
            _validate_quote_payload(before, self.binding)
            if before["symbol"] != self.binding["symbol"]:
                _fail("operating_quote_binding")
            reply = self.http.request(source_name)
            self._check_challenge_frozen(frozen)
            after = self.source.quote(self.binding)
            _validate_quote_payload(after, self.binding)
            if after["symbol"] != self.binding["symbol"]:
                _fail("operating_quote_binding")
            if after["server_msc"] < before["server_msc"]:
                _fail("operating_quote_backwards")
            self._check_challenge_frozen(frozen)
            expected_status = 204 if source_name == "google_generate_204" else 200
            if reply["status"] != expected_status:
                _fail("operating_clock_http")
            duration = (reply["request_end_uptime_msc"]
                        - reply["request_start_uptime_msc"])
            if duration < 0 or duration > REQUEST_MAX_MSC:
                _fail("operating_clock_slow")
            if _headers_cached(reply["response_headers"]):
                _fail("operating_clock_cached")
            date = parse_http_date(reply["response_headers"])
            if not (before["observed_uptime_msc"]
                    <= reply["request_start_uptime_msc"]
                    <= reply["request_end_uptime_msc"]
                    <= after["observed_uptime_msc"]):
                _fail("operating_http_proof")
            requests.append({"start": reply["request_start_uptime_msc"],
                             "end": reply["request_end_uptime_msc"],
                             "date": date})
            quotes_per_request.append((before, after))
            replies.append(reply)
        pair_uptime = quotes_per_request[-1][1]["observed_uptime_msc"]
        normalized = normalize_pair(requests, pair_uptime)
        observed_utc = normalized["observed_utc"]
        fitting = check_candidate_offset(requests, quotes_per_request,
                                         observed_utc, pair_uptime,
                                         self.policy["offset_seconds"])
        if fitting != [self.policy["offset_seconds"]]:
            _fail("operating_offset_ambiguous_or_unauthorized")
        # Historical mapping is checked ONLY for first startup/bootstrap
        # overlap (at the first post-pair quote) and candidate-map
        # validation. Renewals of the same confirmed policy use prior
        # validated continuation, independent UTC and actual quotes.
        base = self.writer.next_sequence
        lease_seq = base + 6
        previous_digest = ""
        if self.lease is not None:
            previous_digest = self._lease_digest(self.lease)
        lease = {
            "binding": dict(self.binding),
            "id": "az03-clock-lease-%d-%s" % (observed_utc, self.policy["id"]),  # noqa: UP031 - Preserve native wire identity preimage.
            "policy_id": self.policy["id"],
            "historical_digest": self.policy["historical_digest"],
            "source_id": "cloudflare_trace+google_generate_204",
            "source_version": "az03-clock-lease-v1",
            "previous_digest": previous_digest,
            "service_instance": frozen["service_instance"],
            "consumer_instance": frozen["consumer_instance"],
            "challenge_nonce": frozen["nonce"],
            "policy_generation": self.policy["generation"],
            "sequence": lease_seq,
            "observed_server": max(q["server_msc"] // 1000
                                   for _, q in quotes_per_request),
            "observed_utc": observed_utc,
            "expires_server": max(q["server_msc"] // 1000
                                  for _, q in quotes_per_request) + LEASE_MAX_SECONDS,
            "expires_utc": observed_utc + LEASE_MAX_SECONDS,
            "pair_uptime_msc": pair_uptime,
            "offset_seconds": self.policy["offset_seconds"],
            "cloudflare_sample_digest": hashlib.sha256(
                ("cloudflare_trace|%d|%d|%d"  # noqa: UP031 - Preserve native wire identity preimage.
                 % (quotes_per_request[0][0]["server_msc"] // 1000,
                    requests[0]["date"],
                    requests[0]["end"] - requests[0]["start"])).encode()).hexdigest(),
            "google_sample_digest": hashlib.sha256(
                ("google_generate_204|%d|%d|%d"  # noqa: UP031 - Preserve native wire identity preimage.
                 % (quotes_per_request[1][0]["server_msc"] // 1000,
                    requests[1]["date"],
                    requests[1]["end"] - requests[1]["start"])).encode()).hexdigest(),
            "quote_sample_digest": hashlib.sha256(
                "|".join(str(q["server_msc"] // 1000)
                         for pair in quotes_per_request for q in pair).encode()
            ).hexdigest(),
        }
        records = []
        previous = self.writer.last_digest
        seq = base
        http_seqs = {}
        for index, (source_name, reply, (before, after)) in enumerate(
                zip(("cloudflare_trace", "google_generate_204"),
                    replies, quotes_per_request, strict=False)):
            for quote in (before, after):
                payload = {"symbol": quote["symbol"],
                           "server_msc": quote["server_msc"],
                           "observed_uptime_msc": quote["observed_uptime_msc"],
                           "active_lease_record": 0,
                           "bid": quote["bid"], "ask": quote["ask"]}
                records.append(quote_record(self.binding, seq, previous,
                                            self.lineage_id, payload))
                seq += 1
            body_sha = hashlib.sha256(reply["raw_body"]).hexdigest()
            payload = {"source": source_name, "status": reply["status"],
                       "response_headers": reply["response_headers"],
                       "response_body_sha256": body_sha,
                       "request_start_uptime_msc": reply["request_start_uptime_msc"],
                       "request_end_uptime_msc": reply["request_end_uptime_msc"],
                       "before": self._quote_payload(quotes_per_request[index][0]),
                       "after": self._quote_payload(quotes_per_request[index][1])}
            http_seqs[source_name] = seq
            records.append(http_record(self.binding, seq,
                                       records[-1]["previous_digest"]
                                       if False else "", self.lineage_id, payload))
            seq += 1
        # Rebuild the record chain with exact digests in order (the
        # writer verifies sequence/previous/digest on commit).
        chained = []
        previous = self.writer.last_digest
        for record in records:
            record = dict(record)
            record["previous_digest"] = previous
            encoded = encode_proof_record(record)
            record["digest"] = encoded["digest"]
            previous = encoded["digest"]
            chained.append(record)
        lease_payload_record = lease_record(
            self.binding, lease_seq, previous, self.lineage_id, lease,
            http_seqs["cloudflare_trace"], http_seqs["google_generate_204"])
        lease_encoded = encode_proof_record(lease_payload_record)
        lease_payload_record["digest"] = lease_encoded["digest"]
        chained.append(lease_payload_record)
        artifacts = [(hashlib.sha256(reply["raw_body"]).hexdigest(),
                      reply["raw_body"]) for reply in replies]
        self.writer.commit(chained, artifacts)
        old_lease = self.lease
        old_seq = self._lease_record_seq
        self.lease = lease
        self._lease_record_seq = lease_seq
        self.pair_uptime_msc = pair_uptime
        self.produced_uptime_msc = pair_uptime
        self._last_observation_uptime = pair_uptime
        self.next_retry_uptime = None
        if renewal:
            self._old_lease = old_lease
            self._old_lease_record_seq = old_seq
            self._split_pending = True
            self._pending_first = False
            self._bootstrap_required = False
        else:
            self._old_lease = None
            self._old_lease_record_seq = None
            self._split_pending = False
            self._pending_first = True
            self._bootstrap_required = True
            self._last_quote = None
        self.gap = False
        self._frame = self._frame_dict()
        return dict(lease)

    @staticmethod
    def _quote_payload(quote):
        return {"symbol": quote["symbol"], "server_msc": quote["server_msc"],
                "observed_uptime_msc": quote["observed_uptime_msc"],
                "active_lease_record": 0,
                "bid": quote["bid"], "ask": quote["ask"]}

    @staticmethod
    def _lease_digest(lease):
        from az03_native.service_contracts import lease_digest

        return lease_digest(lease)

    # -- continuous polling (Task 3) ------------------------------------
    def poll(self):
        """One Step of continuous coverage. Polls every Step including
        calendar/idle Steps (the caller polls; no HTTP is made here).
        Publishes fresh produced uptime and the exact proof head each
        valid Step even if coverage did not advance; never resets pair
        age on a duplicate quote/frame."""
        # ROUND20 Item 1: a candidate producer is never polled —
        # the native Loop never calls Poll on it, and the native
        # BuildCandidateResult refuses any coverage row. The mirror
        # enforces the same invariant at the poll call itself, so
        # a stepped candidate producer can never feed a candidate
        # frame.
        if self.candidate:
            _fail("operating_candidate_coverage")
        if self.lease is None:
            _fail("operating_lease_absent")
        if self.gap:
            _fail("operating_observation_gap")
        quote = self.source.quote(self.binding)
        _validate_quote_payload(quote, self.binding)
        now_uptime = quote["observed_uptime_msc"]
        if self._last_observation_uptime is not None:
            elapsed = now_uptime - self._last_observation_uptime
            if elapsed < 0:
                self.gap = True
                _fail("operating_runtime_clock_jump")
            if elapsed > MAX_OBSERVATION_GAP_MSC:
                self.gap = True
                _fail("operating_observation_gap")
        lease = self.lease
        derived = (lease["observed_utc"] * 1000
                   + (now_uptime - lease["pair_uptime_msc"]))
        if derived >= lease["expires_utc"] * 1000:
            _fail("operating_lease_expired")
        quote_utc = quote["server_msc"] - lease["offset_seconds"] * 1000
        if abs(quote_utc - derived) > MAX_OFFSET_DISAGREEMENT_MSC:
            self.gap = True
            _fail("operating_quote_stale")
        payload = {"symbol": quote["symbol"], "server_msc": quote["server_msc"],
                   "observed_uptime_msc": now_uptime,
                   "active_lease_record": self._lease_record_seq,
                   "bid": quote["bid"], "ask": quote["ask"]}
        records = []
        base = self.writer.next_sequence
        quote_seq = base
        records.append(quote_record(self.binding, quote_seq,
                                    self.writer.last_digest,
                                    self.lineage_id, payload))
        step_seq = None
        step_row = None
        step_lease_seq = self._lease_record_seq
        if self._split_pending:
            step_row, step_lease_seq = self._split_step(quote, payload)
        elif self._pending_first:
            self._check_bootstrap(quote)
            self._pending_first = False
        elif self._last_quote is not None:
            step_row = self._continuation_row(self._last_quote[0], quote, lease)
        if step_row is not None:
            step_seq = quote_seq + 1
            records.append(step_record(self.binding, step_seq, "",
                                       self.lineage_id,
                                       self._last_quote[1], quote_seq,
                                       step_lease_seq, step_row))
        # Chain the records with exact digests, then commit.
        chained = []
        previous = self.writer.last_digest
        for record in records:
            record = dict(record)
            record["previous_digest"] = previous
            encoded = encode_proof_record(record)
            record["digest"] = encoded["digest"]
            previous = encoded["digest"]
            chained.append(record)
        coalesce = None
        coalesce_group = None
        coalesce_row = None
        if step_row is not None:
            # A gap in the row stream ends the current coalesce group
            # BEFORE counting this step: a later coalesce must never
            # join rows across a discontinuity.
            last_until = getattr(self, "_group_last_until", None)
            if (self._group_steps and last_until is not None
                    and step_row["server_from"] != last_until):
                self._group_steps = []
                self._group_start_row = None
            coalesce, coalesce_group, coalesce_row = self._maybe_coalesce(
                step_seq, step_row, chained[-1]["digest"])
        if coalesce is not None:
            coalesce = dict(coalesce)
            coalesce["previous_digest"] = previous
            encoded = encode_proof_record(coalesce)
            coalesce["digest"] = encoded["digest"]
            chained.append(coalesce)
        self.writer.commit(chained, [])
        # --- in-memory state advances only after the commit succeeds ---
        self._last_observation_uptime = now_uptime
        self.produced_uptime_msc = now_uptime
        if step_row is not None:
            # The coalesce group advances only on a committed batch:
            # a failed commit must not consume the step's group slot.
            # Installed before the view updates because _apply_step_view
            # reads the group length for the group's first row.
            self._group_steps = coalesce_group
            if coalesce is not None:
                self._pending_coalesce = (coalesce_group, coalesce_row)
            self._apply_step_view(step_row, step_seq, chained[-2 if coalesce else -1]["digest"]
                                  if False else self._step_digest(chained, step_seq))
        if coalesce is not None:
            self._apply_coalesce_view(coalesce)
        self._last_quote = (dict(payload), quote_seq)
        if self._split_pending:
            # The shared quote is now the new lease's pending quote.
            self._split_pending = False
            self._old_lease = None
            self._old_lease_record_seq = None
            self._pending_first = False
        self._frame = self._frame_dict()
        return dict(self._frame)

    def _step_digest(self, chained, step_seq):
        for record in chained:
            if record["sequence"] == step_seq:
                return record["digest"]
        return ""

    def _check_bootstrap(self, quote):
        """First post-pair active-lease quote: requires historical
        overlap through its second+1, and produces NO step until a
        subsequent advancing quote. No seed/backfill record, no
        uncovered initial second."""
        if not self._bootstrap_required:
            return
        if self._restored_from_proof and self.policy["confirmed"]:
            # A verified retained prefix plus a NEW independently acquired
            # lease permits a fresh seed after an outage. No outage span is
            # emitted: only the next advancing quote can create a step.
            return
        second = quote["server_msc"] // 1000
        for row in self.historical_rows:
            if row["server_from"] <= second and row["server_until"] >= second + 1:
                return
        _fail("operating_bootstrap_overlap")

    def _split_step(self, quote, payload):
        """Renewal split: the first post-renewal quote must be valid
        under BOTH adjacent leases; the step (if any) closes under the
        OLD lease, and the quote seeds the NEW lease. Returns
        (row-or-None, lease_record_seq)."""
        old = self._old_lease
        new = self.lease
        if old is None or self._last_quote is None:
            return None, self._lease_record_seq
        quote_utc = quote["server_msc"] - new["offset_seconds"] * 1000
        valid_old = (old["observed_utc"] <= quote_utc // 1000 < old["expires_utc"]
                     and abs((quote["server_msc"] - old["offset_seconds"] * 1000)
                             - (old["observed_utc"] * 1000
                                + (quote["observed_uptime_msc"]
                                   - old["pair_uptime_msc"])))
                     <= MAX_OFFSET_DISAGREEMENT_MSC)
        if not valid_old:
            return None, self._lease_record_seq
        previous = self._last_quote[0]
        if quote["server_msc"] <= previous["server_msc"]:
            return None, self._lease_record_seq
        row = self._row_between(previous, quote, old)
        if row is None:
            return None, self._lease_record_seq
        return row, self._old_lease_record_seq

    def _continuation_row(self, previous, quote, lease):
        if quote["server_msc"] <= previous["server_msc"]:
            if quote["server_msc"] < previous["server_msc"]:
                self.gap = True
                _fail("operating_quote_backwards")
            return None  # duplicate tick: quote record only, no coverage
        return self._row_between(previous, quote, lease)

    @staticmethod
    def _row_between(previous, quote, lease):
        start = previous["server_msc"] // 1000 + 1
        until = quote["server_msc"] // 1000 + 1
        if until <= start:
            return None
        row = {"server_from": start, "server_until": until,
               "utc_from": start - lease["offset_seconds"],
               "utc_until": until - lease["offset_seconds"],
               "offset_seconds": lease["offset_seconds"],
               "provenance": "operating", "version": "observed-second-v1"}
        if (row["utc_from"] < lease["observed_utc"]
                or row["utc_from"] >= lease["expires_utc"]
                or row["utc_until"] > lease["expires_utc"]):
            _fail("operating_step_proof")
        return row

    def _maybe_coalesce(self, step_seq, step_row, step_digest):
        """Within one contiguous same-offset/policy/lineage group emit
        coalesces after 256/512/768/1024 raw steps, each naming the
        full group's raw-step prefix. Returns (coalesce-or-None, group,
        coalesce-row-or-None). This method computes but never installs
        group state: the caller installs the group only after the batch
        commits, matching the native producer, so a failed commit does
        not consume the step's group slot and a retry reuses the same
        step sequence exactly once. The view update happens in
        _apply_coalesce_view after commit."""
        group = self._group_steps + [step_seq]
        if len(group) not in COALESCE_THRESHOLDS:
            return None, group, None
        # The coalesce row is the union of the group's raw steps; the
        # prior digest is the view digest BEFORE this coalesce.
        view_before = list(self._view)
        # Temporarily include the new step row for the prior-digest
        # computation? No: prior_coverage_digest is the digest of the
        # coverage exactly as it stood before this coalesce, which
        # INCLUDES the new step row (the step is already a view row
        # before coalescing replaces it). The producer view is updated
        # after commit, so compute the digest over view+new step here.
        extended = view_before + [(step_row, step_seq, step_digest,
                                   (step_seq,))]
        coverage = {"binding": dict(self.binding),
                    "historical_digest": self.policy["historical_digest"],
                    "previous_digest": "", "digest": "",
                    "policy_generation": self.policy["generation"],
                    "sequence": len(extended),
                    "rows": [r for r, _, _, _ in extended],
                    "row_proof_records": [s for _, s, _, _ in extended],
                    "proof_chain_digests": [d for _, _, d, _ in extended]}
        prior = coverage_digest(coverage)
        first_row = self._group_first_row(step_row)
        row = {"server_from": first_row["server_from"],
               "server_until": step_row["server_until"],
               "utc_from": first_row["utc_from"],
               "utc_until": step_row["utc_until"],
               "offset_seconds": step_row["offset_seconds"],
               "provenance": "operating", "version": "observed-second-v1"}
        record = coalesce_record(self.binding, step_seq + 1, "",
                                 self.lineage_id, prior, group, row)
        return record, group, row

    def _group_first_row(self, step_row):
        # The group's first raw step row is tracked via _group_start_row
        # (set when the group's first step is applied, or to the
        # coalesce row after a growing-group coalesce).
        return getattr(self, "_group_start_row", step_row)

    def _apply_step_view(self, step_row, step_seq, step_digest):
        if not self._group_steps or len(self._group_steps) == 1:
            self._group_start_row = dict(step_row)
        self._view.append((dict(step_row), step_seq, step_digest, (step_seq,)))
        self._group_last_until = step_row["server_until"]

    def _apply_coalesce_view(self, coalesce):
        group, row = self._pending_coalesce
        refset = set(group)
        kept = []
        for entry in self._view:
            span, constituents = entry[0], set(entry[3])
            if (span["server_from"] >= row["server_from"]
                    and span["server_until"] <= row["server_until"]
                    and constituents <= refset):
                continue
            kept.append(entry)
        kept.append((dict(row), coalesce["sequence"], coalesce["digest"],
                     tuple(group)))
        self._view = kept
        if len(group) >= 1024:
            self._group_steps = []
            self._group_start_row = None
        else:
            self._group_start_row = dict(row)
        self._pending_coalesce = None


# ------------------------------------------------------------ capacity
# (startup restore lives just above this section)


def startup_restore_producer(fresh_producer, writer, store, lineages):
    """ROUND18 Item 2 (b): the production service-startup restore,
    mirroring native CAZServiceLoop.ConfigureProducer's restore
    block. The caller has already run the writer's bounded
    begin_step loop (writer.begin_step until READY, i.e. the
    retained head is installed) and constructed the fresh producer
    (the Configure equivalent: fresh challenge frozen, no lease,
    empty view). This function then, BEFORE any pair is
    established: drives a fresh replay cursor to READY over the
    retained writer head, and restores the producer view DIRECTLY
    from the cursor's verified coverage — never from a rebuilt
    coverage. It returns the verified coverage. A fresh home (no
    retained head: last_sequence 0) skips the restore and returns
    None. A retained head under a different policy/generation
    refuses (unknown lineage in the cursor), so a policy change
    cannot silently restore under the wrong policy. After a
    successful restore the producer still holds no lease and is in
    gap, so the next pair is a NEW pair under the fresh challenge
    and the outage gap is never backfilled. This function itself
    verifies nothing from the store beyond what the cursor's READY
    already proved; restore_from_coverage re-derives the coverage
    digest and refuses a mismatch."""
    head = dict(writer.head)
    if head.get("last_sequence", 0) == 0:
        return None
    cursor = ReplayCursor()
    status = cursor.reset_and_verify(head, store, lineages)
    guard = 0
    while status == ReplayStatus.PENDING and guard < 100000:
        status = cursor.advance(head, store, lineages)
        guard += 1
    if status != ReplayStatus.READY:
        _fail(cursor.error_code() or "operating_replay_error")
    verified = cursor.ready_coverage()
    if (not verified["rows"] and not verified["historical_digest"]
            and verified["policy_generation"] == 0):
        verified = cursor.segment_coverage(
            fresh_producer.lineage_id,
            fresh_producer.policy["historical_digest"],
            fresh_producer.policy["generation"])
    fresh_producer.restore_from_coverage(verified, head)
    fresh_producer._restored_from_proof = True
    if fresh_producer.lease is not None or not fresh_producer.gap:
        _fail("operating_producer_restore")
    return verified


def measure_capacity_components():
    """Capacity evidence from ACTUAL measured encoder sizes (not
    assumed): an ordinary quote+step batch, a retained raw head, a
    1024-reference coalesce record, descriptor/pointer sizes, and the
    plan's 48 h arithmetic (172800 dense observations)."""
    binding = {"server": "round14-fixture", "login": "1", "symbol": "NAS100",
               "magic": "1"}
    quote = {"symbol": "NAS100", "server_msc": 1700010800000,
             "observed_uptime_msc": 100000, "active_lease_record": 1048576,
             "bid": 100.0, "ask": 100.5}
    row = {"server_from": 1700010801, "server_until": 1700010802,
           "utc_from": 1700000001, "utc_until": 1700000002,
           "offset_seconds": 10800, "provenance": "operating",
           "version": "observed-second-v1"}
    qrec = quote_record(binding, 1048576, "0" * 64, "lineage-1-" + "0" * 64, quote)
    srec = step_record(binding, 1048577, "0" * 64, "lineage-1-" + "0" * 64,
                       1048576, 1048576, 1048576, row)
    qrec = encode_proof_record(qrec)
    srec = encode_proof_record({**srec, "previous_digest": qrec["digest"]})
    _, wrapped_batch = encode_proof_batch(
        [qrec, srec], previous_name="v2-" + "0" * 64 + ".bin",
        previous_sha="0" * 64)
    head = {"binding": binding, "first_sequence": 1,
            "last_sequence": 1048576, "last_digest": "0" * 64,
            "last_batch_name": "v2-" + "0" * 64 + ".bin",
            "last_batch_sha256": "0" * 64,
            "retained_record_count": 1048576,
            "retained_byte_count": 1073741824}
    wrapped_head, _ = encode_proof_head(head)
    from az03_native.service_contracts import _enc_proof_head

    head_payload_bytes = len(_enc_proof_head(dict(head, manifest_digest="0" * 64)))
    coalesce = coalesce_record(binding, 1048576, "0" * 64,
                               "lineage-1-" + "0" * 64, "0" * 64,
                               list(range(1, 1025)), row)
    coalesce_bytes = len(_record_bytes(encode_proof_record(coalesce)))
    seconds = 172800
    groups = math.ceil(seconds / 1024)
    segments = (groups - 1) + 1 + 255  # sealed groups + current + tail
    record_bound = (2 * seconds + 16 * (math.ceil(seconds / 300) + 1)
                    + 4 * math.ceil(seconds / 1024) + 64)
    # Reserve use, from measured component sizes: coalesce records
    # (4 per sealed group), renewal pair batches, HTTP bodies (2 per
    # renewal, <= 4096 each), and a small descriptor/pointer allowance.
    renewals = math.ceil(seconds / 300) + 1
    reserve_use = (groups * 4 * coalesce_bytes + renewals * len(wrapped_batch)
                   + renewals * 2 * 4096 + 1048576)
    total = seconds * (4096 + 768) + RESERVE_BYTES
    # Honest discrepancy (see report): the plan's 768-byte head bound
    # holds for the unwrapped retained head payload (350 bytes here),
    # but the complete wrapped head is 817 bytes. Recomputing the 48 h
    # total with wrapped heads still fits 1 GiB with margin.
    total_wrapped = seconds * (4096 + len(wrapped_head)) + RESERVE_BYTES
    return {"quote_step_batch": len(wrapped_batch),
            "raw_head": head_payload_bytes,
            "raw_head_wrapped": len(wrapped_head),
            "coalesce_record_1024": coalesce_bytes,
            "pointer": len(wrapped_head),
            "segments_48h": segments,
            "groups_48h": groups,
            "record_bound_48h": record_bound,
            "reserve_use_estimate": reserve_use,
            "reserve_bytes": RESERVE_BYTES,
            "total_48h": total,
            "total_48h_wrapped": total_wrapped,
            "reserve_remaining": PROOF_MAX_BYTES - total,
            "reserve_remaining_wrapped": PROOF_MAX_BYTES - total_wrapped}

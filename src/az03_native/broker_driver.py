"""ROUND6: Python logic mirror of the native BrokerSessions driver.

This module mirrors the *decision logic* of
``mt5/Include/AZ03/BrokerSessionsDriver.mqh`` in pure Python so the
driver's gate and day-lifecycle rules can be unit-tested on Linux.
It is NOT a producer and NOT evidence:

* The native MQL driver is authoritative. It performs the canonical
  migration-receipt byte reconstruction, the exact clock-map
  (``AZMapTime``) check, and the real broker session API queries.
  This mirror checks the same field identities and bounds, but it
  does not reimplement ``AZMapTime`` or canonical receipt bytes, and
  it never writes a ``broker_sessions/`` bundle. Any bundle used in
  tests here is an explicitly labelled TEST FIXTURE.
* ``BrokerDriverTracker`` keeps day records in memory only. Its
  records are not chained, hashed, or written to disk; the chained
  format is verified separately by ``broker_sessions``.
* The broker-local server day in this mirror is ``epoch // 86400``
  (the fixture lane, where broker-local midnight is a multiple of
  86400 s, as the native writer requires). The native driver derives
  the day from ``TimeTradeServer`` via ``AZBrokerServerDay``; a
  broker-local midnight that is not a multiple of 86400 s is refused
  by both (``broker_driver_off_midnight`` / ``broker_session_day``).

Gate order mirrors the native driver (ownership -> account ->
configuration -> migration state -> fresh service clock -> committed
migration identity -> writer recovery). Day lifecycle mirrors the
native Pump: begin, tick, rollover finalize with the current clock,
stale-day discard without backfill, Observe trailing-gap refusal,
9th-session refusal with per-index diagnostics, session-less days
recorded (but not counted as trading days by the adapter), and
off-midnight / backward-tick refusal. A gate failure suspends the
tracker: it writes nothing and backfills nothing; a later gated call
resumes forward from the current day only.

ROUND6 Stage 3 mirror fixes (review F2/F3): ``gate_driver`` now
enforces the native 2^53 upper bound on commit sequence/generation;
``check_migration_identity`` now verifies the CURRENT receipt marker
digest as well as the archive marker digest (it requires the current
raw receipt bytes, exactly as the native ``ReceiptCheck`` reads the
current receipt pair); ``diagnose_sessions`` now mirrors the native
``AZBrokerSessionQueryDiag`` per kind (ok indices 0-7, then
``present`` at index 8, otherwise ``absent`` at the termination
index, stopping at the first bound kind, as the native
``CollectDiag`` short-circuits); ``BrokerDriverTracker.pump`` itself
still does NOT run gates -- it is a lifecycle mirror, and gates are
tested separately -- but ``gated_pump`` runs ``gate_driver`` first
and refuses without writing on any gate failure, mirroring the
native Pump, which always gates first. ``note_tick`` accepts an
optional ``server_epoch`` bound (ROUND6 Stage 3 F2): a tick epoch
after the account server epoch refuses with
``broker_driver_tick_future``, before any OnTick wiring; the native
driver enforces the same bound in ``NoteTick``.
"""

from datetime import UTC, datetime
from math import isfinite

from az03_native.broker_sessions import (
    MAX_DAYS,
    MAX_SESSIONS_PER_DAY_PER_KIND,
    MIN_DAY_FINALIZE_SECONDS,
    _canonical_session,
)
from az03_native.observe import _binding_valid, _check_migration, _digest, _is_hex64
from az03_native.service_contracts import certify_operating_coverage

DAY_SECONDS = 86400
CLOCK_WINDOW_SECONDS = 600
MAX_SAFE_INTEGER = 1 << 53  # Native Gate bound: sequence/generation < 2^53.


def _fail(code, reasons=None):
    return {"ok": False, "code": code, "reasons": list(reasons or [code])}


def _ok():
    return {"ok": True, "code": "", "reasons": []}


def gate_driver(state, account, service, *, build_hash, reference_hash):
    """Mirror of CAZBrokerSessionsDriver::Gate, without writer recovery.

    ``state``/``account``/``service`` are dicts with the keys the
    native structs carry (see the module docstring). Returns a result
    dict; the first failing gate step wins, in native order.
    """
    try:
        if (
            not isinstance(state, dict)
            or not isinstance(account, dict)
            or not isinstance(service, dict)
        ):
            return _fail("broker_driver_owner")
        if (
            not state.get("owner_held")
            or type(state.get("journal_sequence")) is not int
            or state["journal_sequence"] <= 0
            or state.get("journal_owner_generation") != state.get("owner_generation")
        ):
            return _fail("broker_driver_owner")
        binding = state.get("binding")
        if not _binding_valid(binding):
            return _fail("broker_driver_account")
        if (
            not _binding_valid(account.get("binding"))
            or account["binding"] != binding
            or not account.get("connected")
            or not account.get("complete")
            or type(account.get("server_epoch")) is not int
            or account["server_epoch"] <= 0
        ):
            return _fail("broker_driver_account")
        config = state.get("configuration") or {}
        if (
            state.get("requested_mode") != "Observe"
            or not config.get("confirmed")
            or config.get("binding") != binding
            or config.get("build_hash") != build_hash
            or config.get("reference_hash") != reference_hash
            or not config.get("id")
            or not config.get("version")
        ):
            return _fail("broker_driver_configuration")
        migration = state.get("migration") or {}
        if (
            migration.get("phase") != "committed_native"
            or type(migration.get("commit_sequence")) is not int
            or migration["commit_sequence"] <= 0
            or migration["commit_sequence"] >= MAX_SAFE_INTEGER
            or type(migration.get("commit_generation")) is not int
            or migration["commit_generation"] <= 0
            or migration["commit_generation"] >= MAX_SAFE_INTEGER
        ):
            return _fail("broker_driver_migration")
        try:
            _check_migration(
                {
                    "receipt_sha256": migration.get("receipt_sha256"),
                    "commit_sequence": migration.get("commit_sequence"),
                    "commit_generation": migration.get("commit_generation"),
                }
            )
        except ValueError:
            return _fail("broker_driver_migration_provenance")
        if (
            not _is_hex64(migration.get("artifact_hash"))
            or migration.get("reference_sha256") != reference_hash
            or not _is_hex64(migration.get("projection_sha256"))
            or not _is_hex64(migration.get("source_archive_sha256"))
            or not migration.get("source_home")
        ):
            return _fail("broker_driver_migration_provenance")
        now = account["server_epoch"]
        clock_map = config.get("clock_map")
        if (
            service.get("binding") != binding
            or service.get("config_id") != config.get("id")
            or service.get("config_version") != config.get("version")
            or service.get("clock_status") != "ready"
            or not service.get("clock_proof_id")
            or service.get("clock_source_id") != "cloudflare_trace+google_generate_204"
            or service.get("clock_source_version") != "az03-clock-v1"
            or service.get("clock_map") != clock_map
            or type(service.get("clock_observed_server")) is not int
            or type(service.get("clock_expires_server")) is not int
            or service["clock_observed_server"] <= 0
            or service["clock_observed_server"] > now
            or service["clock_expires_server"] <= service["clock_observed_server"]
            or service["clock_expires_server"] - service["clock_observed_server"]
            > CLOCK_WINDOW_SECONDS
            or now - service["clock_observed_server"] >= CLOCK_WINDOW_SECONDS
            or now >= service["clock_expires_server"]
            or type(service.get("produced_server")) is not int
            or service["produced_server"] <= 0
            or service["produced_server"] > now
            or type(service.get("expires_server")) is not int
            or now >= service["expires_server"]
        ):
            return _fail("broker_driver_clock")
        return _ok()
    except (TypeError, KeyError, AttributeError):
        return _fail("broker_driver_owner")


def operating_service_accepted(service, *, store=None, lineages=None):
    """Task 2 Task C evidence gate, driver-shaped (ROUND14 Task 5).

    A driver service frame certifies operating coverage only when it
    carries lease-v1 evidence and a proof head covering every coverage
    proof reference AND the bound store/lineages replay to that exact
    coverage. Without store/lineages it fails closed: a summary head
    never certifies. A historical v1 frame -- the shape
    :func:`gate_driver` accepts for the historical path -- is refused
    here: the old source version cannot certify new coverage.
    """
    if not isinstance(service, dict):
        return False
    coverage = service.get("coverage")
    evidence = {
        "source_version": service.get("clock_source_version"),
        "proof_head": service.get("proof_head"),
    }
    accepted, _reasons = certify_operating_coverage(
        coverage, evidence, store=store, lineages=lineages)
    return accepted


def check_migration_identity(
    current_receipt,
    current_marker,
    archive_receipt,
    archive_raw,
    archive_marker,
    *,
    state,
    build_hash,
    reference_hash,
    owner_generation,
    journal_sequence,
    current_raw=None,
):
    """Mirror of the native driver's committed migration identity check.

    Receipt dicts carry the native receipt fields. The native driver
    reconstructs the canonical receipt bytes exactly; this mirror
    checks field identity and, when ``current_raw`` is given, the
    CURRENT receipt marker digest exactly (marker must equal
    ``{"schema": 1, "sha256": digest(current_raw), "sequence": ...,
    "owner_generation": ...}``, the native current-pair marker
    format). ``current_raw`` is required: without the raw current
    receipt bytes the current marker digest cannot be verified, so
    omitting it fails closed with ``broker_driver_migration_receipt``
    instead of silently skipping the digest check (the Stage 2
    review F3b overstatement). The archive marker digest is
    verified the same way. Returns ``(result, archive_digest_or_None)``.
    """
    try:
        migration = state.get("migration") or {}
        binding = state.get("binding")

        def static_identity(receipt):
            return (
                receipt.get("schema") == "az03.migration.commit.v1"
                and receipt.get("state") == "committed_native"
                and receipt.get("mode") == "Observe"
                and receipt.get("binding") == binding
                and receipt.get("source_home") == migration.get("source_home")
                and receipt.get("artifact_hash") == migration.get("artifact_hash")
                and receipt.get("reference_sha256") == reference_hash
                and receipt.get("source_archive_sha256") == migration.get("source_archive_sha256")
                and receipt.get("projection_sha256") == migration.get("projection_sha256")
                and receipt.get("build_hash") == build_hash
                and receipt.get("commit_sequence") == migration.get("commit_sequence")
                and receipt.get("commit_generation") == migration.get("commit_generation")
                and _is_hex64(receipt.get("journal_payload_sha256"))
            )

        if not isinstance(current_receipt, dict) or not static_identity(current_receipt):
            return _fail("broker_driver_migration_uncommitted"), None
        if current_raw is None:
            return _fail("broker_driver_migration_receipt"), None
        if (
            not isinstance(current_marker, dict)
            or current_marker
            != {
                "schema": 1,
                "sha256": _digest(current_raw),
                "sequence": current_receipt.get("journal_sequence"),
                "owner_generation": current_receipt.get("owner_generation"),
            }
            or current_receipt.get("owner_generation") != owner_generation
            or type(current_receipt.get("journal_sequence")) is not int
            or current_receipt["journal_sequence"] > journal_sequence
        ):
            return _fail("broker_driver_migration_receipt"), None
        if archive_receipt is None or archive_raw is None or archive_marker is None:
            return _fail("broker_driver_observe_archive_missing"), None
        if not static_identity(archive_receipt):
            return _fail("broker_driver_migration_archive"), None
        digest = _digest(archive_raw)
        if archive_marker != {"schema": 1, "sha256": digest}:
            return _fail("broker_driver_migration_archive"), None
        if (
            type(archive_receipt.get("journal_sequence")) is not int
            or type(archive_receipt.get("owner_generation")) is not int
            or archive_receipt["journal_sequence"] < migration.get("commit_sequence")
            or archive_receipt["owner_generation"] < migration.get("commit_generation")
            or archive_receipt["journal_sequence"] > journal_sequence
            or archive_receipt["owner_generation"] > state.get("journal_owner_generation", 0)
        ):
            return _fail("broker_driver_migration_archive"), None
        return _ok(), digest
    except (TypeError, KeyError, AttributeError):
        return _fail("broker_driver_migration_receipt"), None


def diagnose_sessions(trade, quote):
    """Per-index session diagnostics, mirroring CollectDiag output.

    Returns ``(diagnostics, bound)`` where ``diagnostics`` names every
    probed index and ``bound`` is True only when a 9th session (index
    8) is present. Per kind, indices 0-7 that are present are
    ``ok``, a present index 8 is ``present`` (bound, and probing
    stops at that kind, exactly as native ``CollectDiag``
    short-circuits on the first bound kind), and the first absent
    index is ``absent`` (normal termination, not an error). Lists
    longer than 9 are reported as a bound refusal, never truncated;
    indices beyond 8 are never emitted as ``ok``.
    """
    parts = []
    for kind, sessions in (("trade", trade), ("quote", quote)):
        for index in range(9):
            if index >= len(sessions):
                parts.append(f"{kind} index={index} absent; ")
                break
            if index == 8:
                parts.append(f"{kind} index=8 present; ")
                return "".join(parts), True
            parts.append(f"{kind} index={index} ok; ")
    return "".join(parts), False


def _server_day(epoch):
    day_start = (epoch // DAY_SECONDS) * DAY_SECONDS
    moment = datetime.fromtimestamp(day_start, UTC)
    weekday = (moment.weekday() + 1) % 7  # Python Monday=0 -> MQL Sunday=0
    return day_start, weekday, moment.strftime("%Y-%m-%d")


class BrokerDriverTracker:
    """In-memory day lifecycle mirror of the native driver.

    Records are plain dicts, not a chained bundle. Use
    :func:`az03_native.broker_sessions.evaluate_broker_sessions` for
    chained-bundle verification; this tracker proves only the driver
    rules (gates are checked separately by :func:`gate_driver`, or
    together with the lifecycle by ``gated_pump``).
    """

    def __init__(self, identity):
        self.identity = dict(identity)
        self.records = []
        self.active_day = 0
        self.active_weekday = 0
        self.active_date = ""
        self.tick_first = -1
        self.tick_last = -1
        self.tick_count = 0
        self.suspended = False
        self.failed = False
        self.discarded_day = 0
        self.diagnostics = ""
        self.last_quote_id = ""

    @property
    def sequence(self):
        return len(self.records)

    def _last_day(self):
        return self.records[-1]["day_start_server"] if self.records else 0

    def begin_day(self, day_start, weekday, date):
        if self.failed:
            return _fail("broker_driver_uncertain")
        if day_start <= 0 or day_start % DAY_SECONDS:
            return _fail("broker_driver_off_midnight")
        if self.active_day:
            return _fail("broker_driver_day")
        if day_start <= self._last_day():
            return _fail("broker_driver_day")
        if not 0 <= weekday <= 6 or len(date) != 10:
            return _fail("broker_driver_day")
        self.active_day = day_start
        self.active_weekday = weekday
        self.active_date = date
        self.tick_first = -1
        self.tick_last = -1
        self.tick_count = 0
        return _ok()

    def note_tick(self, epoch, *, server_epoch=None):
        """Accumulate one tick, optionally bounded by the server epoch.

        ROUND6 Stage 3 F2: when ``server_epoch`` is given, a tick
        epoch after it refuses with ``broker_driver_tick_future``
        and suspends, so a future tick cannot wedge later ticks
        (backward refusals) until the server epoch passes it. The
        native driver enforces the same bound in ``NoteTick`` with
        the account server epoch. Without ``server_epoch`` the
        bound is not checked (legacy test calls); production
        callers must always supply it, and ``gated_pump`` does.
        """
        if self.failed:
            return _fail("broker_driver_uncertain")
        if not self.active_day:
            self.suspended = True
            return _fail("broker_driver_day")
        if type(server_epoch) is int and epoch > server_epoch:
            self.suspended = True
            return _fail("broker_driver_tick_future")
        if not self.active_day <= epoch < self.active_day + DAY_SECONDS:
            self.suspended = True
            return _fail("broker_driver_tick_day")
        if self.tick_count and epoch < self.tick_last:
            self.suspended = True
            return _fail("broker_driver_tick_backward")
        if self.tick_count == 0:
            self.tick_first = epoch
        self.tick_last = epoch
        self.tick_count += 1
        self.suspended = False
        return _ok()

    def finalize_active(self, captured, clock, trade, quote, *, observe_trailing_kind=None):
        if self.failed:
            return _fail("broker_driver_uncertain")
        if not self.active_day:
            return _ok()
        if observe_trailing_kind == "gap":
            self.suspended = True
            return _fail("broker_driver_observe_gap_pending")
        diagnostics, bound = diagnose_sessions(trade, quote)
        self.diagnostics = diagnostics
        if bound:
            self.suspended = True
            return _fail("broker_session_bound")
        if len(self.records) >= MAX_DAYS:
            return _fail("broker_session_bound")
        day_start = self.active_day
        sessions = []
        for _kind, windows in (("trade", trade), ("quote", quote)):
            if len(windows) > MAX_SESSIONS_PER_DAY_PER_KIND:
                return _fail("broker_session_bound")
            previous_end = None
            for position, window in enumerate(windows):
                if window.get("index") != position:
                    return _fail("broker_session_parse")
                start, end = _canonical_session(
                    day_start,
                    window["raw_from"],
                    window["raw_to"],
                )
                if window.get("start_server") != start or window.get("end_server") != end:
                    return _fail("broker_session_canonical")
                if not 0 < end - start <= DAY_SECONDS:
                    return _fail("broker_session_duration")
                if previous_end is not None and start < previous_end:
                    return _fail("broker_session_overlap")
                previous_end = end
                sessions.append((start, end))
        if captured < day_start + MIN_DAY_FINALIZE_SECONDS:
            return _fail("broker_session_finalize")
        if any(captured < end for _start, end in sessions):
            return _fail("broker_session_finalize")
        if (
            not clock.get("proof_id")
            or not clock.get("map_id")
            or type(clock.get("expires_server")) is not int
            or clock["expires_server"] <= captured
            or clock["expires_server"] > captured + CLOCK_WINDOW_SECONDS
        ):
            return _fail("broker_driver_clock")
        if self.tick_count == 0:
            if self.tick_first != -1 or self.tick_last != -1:
                return _fail("broker_session_tick")
        elif not day_start <= self.tick_first <= self.tick_last < day_start + DAY_SECONDS:
            return _fail("broker_session_tick")
        record = {
            "day_start_server": day_start,
            "weekday": self.active_weekday,
            "date": self.active_date,
            "trade_sessions": list(trade),
            "quote_sessions": list(quote),
            "tick_first_server": self.tick_first if self.tick_count else None,
            "tick_last_server": self.tick_last if self.tick_count else None,
            "tick_count": self.tick_count,
            "captured_server": captured,
        }
        self.records.append(record)
        self.active_day = 0
        self.active_weekday = 0
        self.active_date = ""
        self.tick_first = -1
        self.tick_last = -1
        self.tick_count = 0
        self.suspended = False
        return _ok()

    def discard_active(self):
        if self.failed:
            return _fail("broker_driver_uncertain")
        if not self.active_day:
            return _fail("broker_driver_day")
        discarded = self.active_day
        self.active_day = 0
        self.active_weekday = 0
        self.active_date = ""
        self.tick_first = -1
        self.tick_last = -1
        self.tick_count = 0
        self.discarded_day = discarded
        self.diagnostics = (
            f"discarded_day={discarded}; stale uncommitted day left unrecorded; no backfill; "
        )
        return _ok()

    def sample_quote(self, quote, epoch, *, quote_ready=True):
        """Mirror SampleQuote: AZQuoteValid plus exact binding and quote-ID deduplication.

        An unavailable quote is not activity. It must not block day rollover.
        The actual quote timestamp, never the Timer clock, bounds activity.
        ROUND8: ``quote_ready`` is checked here, inside the sampler, exactly
        as the native ``SampleQuote`` checks ``account.quote_ready`` itself;
        it is not left to a caller pre-filter. A quote dict that itself
        carries ``quote_ready`` False is likewise refused, fail closed.
        """
        self.suspended = False
        if quote_ready is not True:
            return _ok()
        if not isinstance(quote, dict):
            return _ok()
        if quote.get("quote_ready") is False:
            return _ok()
        try:
            stamp = quote.get("server_epoch")
            bid, ask, spread = (quote.get(key) for key in ("bid", "ask", "spread"))
            if (
                quote.get("binding") != self.identity["binding"]
                or not isinstance(quote.get("id"), str) or not quote["id"]
                or type(stamp) is not int or not 0 < stamp <= epoch
                or epoch - stamp > 15
                or not all(isinstance(v, (int, float)) and isfinite(v)
                           for v in (bid, ask, spread))
                or bid <= 0 or ask < bid or spread < 0
                or abs(ask - bid - spread) >= 1e-7
                or not self.active_day <= stamp < self.active_day + DAY_SECONDS
                or quote["id"] == self.last_quote_id
            ):
                return _ok()
        except (TypeError, KeyError):
            return _ok()
        result = self.note_tick(stamp, server_epoch=epoch)
        if result["ok"]:
            self.last_quote_id = quote["id"]
        return result

    def pump(self, epoch, *, collect, clock, observe_trailing_kind=None,
             actual_quote=None, quote_ready=True):
        """Mirror of the native Pump for one server epoch.

        ``collect(day_start, weekday)`` returns ``(trade, quote)``
        session lists for finalization, mirroring the broker API
        query. Only a fresh, bound, distinct ``actual_quote`` with
        ``quote_ready`` is activity; absent quotes still permit finalizing
        a day with zero observed ticks.

        NOTE (Stage 2 review F3d, kept explicit): this method does
        NOT run ``gate_driver()``; it is a lifecycle mirror and
        gates are tested separately. Production native Pump always
        gates first. Callers that need the gated behaviour in
        Python must use ``gated_pump()``.
        """
        if self.failed:
            return _fail("broker_driver_uncertain")
        day_start, weekday, date = _server_day(epoch)
        if day_start % DAY_SECONDS:
            self.suspended = True
            return _fail("broker_driver_off_midnight")
        if not self.active_day:
            result = self.begin_day(day_start, weekday, date)
            if not result["ok"]:
                self.suspended = True
                return result
            return self.sample_quote(actual_quote, epoch, quote_ready=quote_ready)
        if day_start == self.active_day:
            return self.sample_quote(actual_quote, epoch, quote_ready=quote_ready)
        if day_start < self.active_day:
            self.suspended = True
            return _fail("broker_driver_day")
        if day_start >= self.active_day + 2 * DAY_SECONDS:
            result = self.discard_active()
            if not result["ok"]:
                self.suspended = True
                return result
            result = self.begin_day(day_start, weekday, date)
            if not result["ok"]:
                self.suspended = True
                return result
            return self.sample_quote(actual_quote, epoch, quote_ready=quote_ready)
        trade, quote = collect(self.active_day, self.active_weekday)
        result = self.finalize_active(
            epoch,
            clock,
            trade,
            quote,
            observe_trailing_kind=observe_trailing_kind,
        )
        if not result["ok"]:
            self.suspended = True
            return result
        result = self.begin_day(day_start, weekday, date)
        if not result["ok"]:
            self.suspended = True
            return result
        return self.sample_quote(actual_quote, epoch, quote_ready=quote_ready)

    def gated_pump(
        self,
        state,
        account,
        service,
        epoch,
        *,
        collect,
        clock,
        build_hash,
        reference_hash,
        observe_trailing_kind=None,
    ):
        """Pump only after ``gate_driver`` passes, mirroring native Pump.

        A failing gate suspends the tracker and writes, finalizes,
        and backfills nothing -- exactly the native gate-first
        behaviour. ``account["server_epoch"]`` must equal ``epoch``
        for the captured server-clock bound; a mismatch refuses as a
        clock failure rather than silently ticking at a stale epoch.
        """
        if account.get("server_epoch") != epoch:
            self.suspended = True
            return _fail("broker_driver_clock")
        result = gate_driver(
            state,
            account,
            service,
            build_hash=build_hash,
            reference_hash=reference_hash,
        )
        if not result["ok"]:
            self.suspended = True
            return result
        return self.pump(
            epoch,
            collect=collect,
            clock=clock,
            observe_trailing_kind=observe_trailing_kind,
            actual_quote=account.get("quote"),
            quote_ready=account.get("quote_ready") is True,
        )

import ast

import pytest
from cross_asset_sources import source_phase
from cross_asset_strategy_catalog import modern_runners, normalized_manager


def test_preparation_marker_requires_every_exact_profile_and_rejects_stale_binding():
    from cross_asset_preparation_complete import registration_errors

    expected = {
        "family:A": {"source_binding_sha256": "new", "category": "sources",
                     "original_config": {"maximum_positions": 6}}
    }
    record = {"origins": ["family:A"], "origin_provenance": {
        "family:A": dict(expected["family:A"])}}
    assert registration_errors(expected, {"book": record}) == []
    assert registration_errors(expected, {}) == ["missing family:A"]
    record["origin_provenance"]["family:A"]["source_binding_sha256"] = "old"
    assert registration_errors(expected, {"book": record}) == ["stale family:A"]
    record["origin_provenance"]["family:A"] = dict(expected["family:A"])
    assert "duplicate family:A" in registration_errors(expected, {"a": record, "b": record})
    record["origins"] = ["family:unknown"]
    assert "unexpected family:unknown" in registration_errors(expected, {"book": record})


def test_preparation_inventory_profiles_come_from_original_declarations():
    from cross_asset_older_sources import archived_configurations
    from cross_asset_preparation_complete import declared_profile_keys

    assert declared_profile_keys("sources", "run_confirmed_pullback") == {"S04", "P01", "P02", "P03", "P04"}
    configs = archived_configurations("run_earned_target_monthly")
    assert declared_profile_keys("old-sources", "run_earned_target_monthly", configs) == {
        f"O{i+1:03d}" for i in range(12)
    }
    with pytest.raises(ValueError, match="configuration"):
        declared_profile_keys("old-sources", "run_earned_target_monthly", configs[:-1])


def test_learned_publication_keeps_warmup_separate_from_eligible_zero_months():
    from render_cross_asset_all_strategies import learned_period_metrics

    months = [dict(month=m, partial_month=False, net_account_r=r)
              for m, r in [("2025-12", 0), ("2026-01", 2), ("2026-02", 0), ("2026-07", -1)]]
    direct = learned_period_metrics("direct-ifvg-temporal-quality", months)
    assert direct["warmup_months_in_report"] == 1
    assert direct["eligible_full_months"] == 3
    assert direct["eligible_mean_monthly_r"] == pytest.approx(1/3)
    assert direct["eligible_positive_months"] == 1
    tiers = learned_period_metrics("temporal-tiers", months)
    assert tiers["eligible_full_months"] == 1
    assert tiers["warmup_months_in_report"] == 3
    assert learned_period_metrics("component-selection", months) is None


def test_final_publication_requires_exact_exhaustive_audit_and_current_registry():
    from render_cross_asset_all_strategies import audit_binding_errors

    hashes = {"a": {"summary_sha256": "s", "declaration_sha256": "d"}}
    audit = dict(status="PASS", registry_sha256="r", input_binding_sha256="i",
                 books=[dict(book="a", **hashes["a"])])
    assert audit_binding_errors(audit, "r", "i", hashes) == []
    assert "registry mismatch" in audit_binding_errors(audit, "new", "i", hashes)
    audit["books"][0]["summary_sha256"] = "old"
    assert "account hashes mismatch a" in audit_binding_errors(audit, "r", "i", hashes)
    audit["books"] = []
    assert "audit book inventory mismatch" in audit_binding_errors(audit, "r", "i", hashes)


def test_final_publication_rejects_changed_checkpoint_after_independent_audit(tmp_path):
    from cross_asset_strategy_catalog import digest
    from render_cross_asset_all_strategies import audited_file_hashes_match

    path = tmp_path / "cycle.gz"
    path.write_bytes(b"original audited checkpoint")
    hashes = {str(path): digest(path)}
    assert audited_file_hashes_match(hashes)
    path.write_bytes(b"changed checkpoint")
    assert not audited_file_hashes_match(hashes)


def test_publication_hash_checks_use_parallel_reads_and_check_later_batches(tmp_path, monkeypatch):
    import threading

    import render_cross_asset_all_strategies as renderer

    paths = [tmp_path / f"checkpoint-{i}.gz" for i in range(270)]
    for i, path in enumerate(paths):
        path.write_bytes(f"audited checkpoint {i}".encode())
    hashes = {str(p): renderer.digest(p) for p in paths}
    original_digest = renderer.digest
    barrier = threading.Barrier(8)
    first_paths = {str(p) for p in paths[:8]}

    def simultaneous_digest(path):
        if str(path) in first_paths:
            barrier.wait(timeout=5)
        return original_digest(path)

    monkeypatch.setattr(renderer, "digest", simultaneous_digest)
    assert renderer.audited_file_hashes_match(hashes)
    monkeypatch.setattr(renderer, "digest", original_digest)
    paths[-1].write_bytes(b"changed after independent audit")
    assert not renderer.audited_file_hashes_match(hashes)
    paths[-1].write_bytes(b"audited checkpoint 269")
    paths[-2].unlink()
    assert not renderer.audited_file_hashes_match(hashes)


def test_report_reads_real_utf8_bom_month_column_for_eligible_metrics(tmp_path):
    from render_cross_asset_all_strategies import read_months

    path = tmp_path / "monthly.csv"
    path.write_text("month,partial_month,net_account_r\n2026-01,False,2.5\n", encoding="utf-8-sig")
    rows = read_months(path)
    assert rows == [dict(month="2026-01", partial_month=False, net_account_r=2.5)]


def test_stream_profiles_preserves_numbers_timestamps_and_order(tmp_path):
    import gzip
    import json

    from cross_asset_profile_stream import iter_profiles
    from run_h1_m5_daily_three_search import restore

    from indicators.domain import canonical_json

    value = {
        "Z": [
            {
                "clock": "2025-01-01T00:00:00+00:00",
                "n": 2**90,
                "x": 0.12345678912345678,
                "zero": -0.0,
            }
        ],
        "A": [],
    }
    path = tmp_path / "source.json.gz"
    with gzip.open(path, "wt", encoding="utf-8") as stream:
        json.dump(value, stream)
    rows = list(iter_profiles(path))
    assert [key for key, _ in rows] == ["Z", "A"]
    assert canonical_json(dict(rows)) == canonical_json(restore(value))


def test_compact_provenance_keeps_exact_adaptation_ledger_and_rejects_tampering(tmp_path):
    import gzip
    import json

    from cross_asset_profile_stream import compact_provenance

    from indicators.domain import canonical_json

    adaptations = [{"setup_id": "a", "changes": ["source regional lock"]}]
    original = {"origin": "test:A", "adaptations": adaptations}
    result = compact_provenance(original, tmp_path)
    assert original["adaptations"] == adaptations
    assert "adaptations" not in result
    ref = result["adaptations_ref"]
    assert ref["count"] == 1
    with gzip.open(ref["file"], "rt", encoding="utf-8") as stream:
        assert canonical_json(json.load(stream)) == canonical_json(adaptations)
    assert compact_provenance(original, tmp_path) == result
    with gzip.open(ref["file"], "wt", encoding="utf-8") as stream:
        json.dump([], stream)
    with pytest.raises(ValueError, match="ledger"):
        compact_provenance(original, tmp_path)
    from cross_asset_profile_stream import validate_adaptations

    with pytest.raises(ValueError, match="ledger"):
        validate_adaptations(result)


def test_financial_primary_restores_only_execution_metadata_from_original_declaration(tmp_path):
    import json

    from cross_asset_profile_stream import restore_financial_primary

    original = {"origin": "test:A", "registry_sha256": "before", "adaptations": []}
    path = tmp_path / "declaration.json"
    path.write_text(json.dumps({"input_binding": {"source_provenance": original}}))
    record = {
        "primary_provenance": original
        | {"registry_sha256": "after", "preparation_utility_sha256": "new"}
    }
    repaired = restore_financial_primary(record, path)
    assert repaired and record["primary_provenance"] == original
    record["primary_provenance"] = original | {"original_config": {"new_stop": 2}}
    with pytest.raises(ValueError, match="source provenance"):
        restore_financial_primary(record, path)


def test_registered_preparation_skip_requires_exact_source_binding_config_and_mode():
    from cross_asset_book_registry import already_prepared

    existing = {
        "origin": "family:P",
        "source_binding_sha256": "abc",
        "original_config": {"buffer_atr": 0.25},
        "category": "sources",
    }
    assert already_prepared(existing, "abc", {"buffer_atr": 0.25}, "sources")
    assert not already_prepared(existing, "changed", {"buffer_atr": 0.25}, "sources")
    assert not already_prepared(existing, "abc", {"buffer_atr": 0.05}, "sources")
    assert not already_prepared(existing, "abc", {"buffer_atr": 0.25}, "old-sources")


def test_account_partition_is_disjoint_and_stable_when_catalog_grows():
    from run_cross_asset_all_strategies import book_partition

    books = [f"{n:064x}" for n in range(47)]
    groups = [{b for b in books if book_partition(b, slot, 4)} for slot in range(4)]
    assert set.union(*groups) == set(books)
    assert sum(len(g) for g in groups) == len(books)
    assert book_partition(books[19], 3, 4)
    assert not book_partition(books[19], 2, 4)
    with pytest.raises(ValueError, match="partition"):
        book_partition(books[0], 4, 4)


def test_clock_comparison_matches_origin_and_keeps_lower_profit_not_best_clock():
    from render_cross_asset_all_strategies import paired_clock_rows

    def row(mode, book, origins, profit, positive, floor=0):
        return {
            "asset": "xauusd",
            "mode": mode,
            "book": book,
            "origins": origins,
            "summary": {
                "mean_monthly_r": profit,
                "positive_months": positive,
                "median_monthly_r": 1.0,
                "observed_floor_months": floor,
                "actual_close_margin_bars": 0,
                "risk_violations": 0,
                "region_violations": 0,
                "actual_entry_margin_failures": 0,
            },
        }

    values = [
        row("NY7", "a", ["test:P", "alias:P"], 8, 16),
        row("EET", "b", ["test:P", "alias:P"], 3, 12, 1),
        row("NY7", "c", ["pending:P"], 20, 21),
    ]
    pairs = paired_clock_rows(values)
    assert len(pairs) == 1
    assert pairs[0]["lower_mean_monthly_r"] == 3
    assert pairs[0]["lower_positive_months"] == 12
    assert pairs[0]["no_observed_breaches"] is False
    assert pairs[0]["origins"] == ["alias:P", "test:P"]


def test_prepared_publication_preserves_existing_bytes_and_rejects_incomplete_file(tmp_path):
    import gzip

    from cross_asset_profile_stream import publish_prepared

    path = tmp_path / "prepared.json.gz"
    publish_prepared(path, [{"id": "a"}])
    original = path.read_bytes()
    publish_prepared(path, [{"id": "a"}])
    assert path.read_bytes() == original
    with gzip.open(path, "wt", encoding="utf-8") as stream:
        stream.write("")
    with pytest.raises(ValueError, match="prepared"):
        publish_prepared(path, [{"id": "a"}])


def test_atomic_dump_retries_windows_reader_lock(tmp_path, monkeypatch):
    import json
    from pathlib import Path

    from run_cross_asset_all_strategies import dump

    actual = Path.replace
    failures = []

    def replace(path, target):
        if not failures:
            failures.append(True)
            raise PermissionError("reader holds Windows file handle")
        return actual(path, target)

    monkeypatch.setattr(Path, "replace", replace)
    dump(tmp_path / "value.json", {"done": True})
    assert json.loads((tmp_path / "value.json").read_text()) == {"done": True}


def test_account_queue_selects_only_unfinished_books_in_its_partition(tmp_path):
    from run_cross_asset_account_queue import pending_books

    registry = {f"{n:064x}": {"origins": ["x:A"]} for n in range(6)}
    finished = tmp_path / "books" / f"{0:064x}" / "account"
    finished.mkdir(parents=True)
    (finished / "summary.json").write_text("{}")
    registry[f"{4:064x}"]["origins"] = []
    assert pending_books(tmp_path, registry, 0, 2) == {f"{2:064x}"}
    assert pending_books(tmp_path, registry, 1, 2) == {f"{n:064x}" for n in (1, 3, 5)}


def test_preparation_memo_requires_whole_raw_profile_and_buffer_and_independent_copies():
    from dataclasses import asdict, replace

    from cross_asset_profile_stream import ProfilePreparer
    from test_h1_m5_account import SPEC
    from test_new_zone_structure import ifvg_sample

    from indicators.domain import canonical_json

    setup, bars = ifvg_sample()
    events = [None] * len(bars)
    preparer = ProfilePreparer(bars, SPEC, events)
    raw = [asdict(setup)]
    first, changes = preparer.prepare(raw, 0.05)
    second, repeated = preparer.prepare(raw, 0.05)
    assert canonical_json(first) == canonical_json(second)
    assert changes == repeated
    first[0].details["campaign_region"]["low"] = 0
    changes[0]["changes"].append("mutation")
    assert second[0].details["campaign_region"]["low"] != 0
    assert "mutation" not in repeated[0]["changes"]
    new_score = setup.score | {"memo_regression": 1}
    changed, _ = preparer.prepare([asdict(replace(setup, score=new_score))], 0.05)
    assert changed[0].score == new_score
    buffered, _ = preparer.prepare(raw, 0.25)
    assert buffered[0].details["region_buffer_atr"] == 0.25


def test_coverage_never_matches_same_config_from_unrelated_family(tmp_path, monkeypatch):
    import json

    import cross_asset_coverage as coverage

    cfg = {"maximum_positions": 6, "source": "same"}
    folder = tmp_path / "xauusd" / "NY7" / "old-sources" / "run_breaker_monthly"
    folder.mkdir(parents=True)
    (folder / "adapter-binding.json").write_text(
        json.dumps({"configs": [cfg], "profiles": {"O001": 1}})
    )
    empty_map = tmp_path / "map.json"
    empty_map.write_text("[]")
    monkeypatch.setattr(coverage, "ROOT", tmp_path)
    monkeypatch.setattr(coverage, "MAP", empty_map)
    monkeypatch.setattr(
        coverage,
        "historical_origins",
        lambda: [{"family": "breaker-confirmation-monthly", "index": 0, "config": cfg}],
    )
    monkeypatch.setattr(coverage, "modern_runners", lambda: [])
    row = coverage.reconcile_case("xauusd", "NY7")["rows"][0]
    assert row["status"] == "SOURCE_PENDING"
    assert row["aliases"] == []


def test_coverage_keeps_unavailable_and_missing_search_profiles_visible(tmp_path, monkeypatch):
    import json

    import cross_asset_coverage as coverage

    folder = tmp_path / "xauusd" / "NY7" / "search-sources" / "study"
    folder.mkdir(parents=True)
    (folder / "adapter-binding.json").write_text(
        json.dumps({"profiles": {"G0001": {"status": "UNAVAILABLE_SMT_PEER"}}})
    )
    source_map = tmp_path / "map.json"
    source_map.write_text(
        json.dumps([{"origin": "study", "identities": [{}, {}], "execution_evidence": []}])
    )
    monkeypatch.setattr(coverage, "ROOT", tmp_path)
    monkeypatch.setattr(coverage, "MAP", source_map)
    monkeypatch.setattr(coverage, "historical_origins", lambda: [])
    monkeypatch.setattr(coverage, "modern_runners", lambda: [])
    result = coverage.reconcile_case("xauusd", "NY7")
    rows = [r for r in result["rows"] if r["origin"].startswith("study:")]
    assert rows[1]["status"] == "SOURCE_PENDING"
    assert result["unavailable_origins"] == 1
    assert result["all_origins_executed"] is False


def test_catalog_contains_all_modern_families_and_namespaces_ids():
    runners = modern_runners()
    assert len(runners) == 48
    assert len(set(runners)) == 48
    assert "run_av02_final_enhancements" in runners


def test_manager_never_extends_target_or_arms_profit_only_be():
    original = dict(
        target_r=1.5,
        support_mode="breakout",
        trailing=True,
        be_mode="profit",
        maximum_positions=3,
        buffer_atr=0.25,
    )
    manager, adaptations = normalized_manager(original)
    assert manager["target_r"] == 2.25
    assert manager["support_mode"] == "none"
    assert manager["trailing"] is False
    assert manager["be_mode"] == "liquidity"
    assert manager["maximum_positions"] == 3
    assert len(adaptations) >= 4
    assert original["target_r"] == 1.5


def test_source_phase_never_executes_archived_money_or_main_guards():
    source = """
def main():
    forbidden_preflight()
    bars,h1,spec,_,quality=load_recent()
    profiles=scan(bars,h1,spec)
    prior=json.load(gzip.open('reports/nas100/old/sources.json.gz','rt'))
    assert profiles == prior
    evaluate_profiles(profiles,bars,spec,quality)
    forbidden_money()
"""
    phase, changes = source_phase(source)
    code = ast.unparse(phase)
    assert "scan(" in code
    assert "reports/nas100" not in code
    assert "evaluate_profiles" not in code
    assert "forbidden" not in code
    assert len(changes) == 2


def test_unexpected_archived_read_rejected_not_silently_transferred():
    source = """
def main():
    bars,h1,spec,_,quality=load_recent()
    profiles=json.load(open('reports/nas100/secret.json'))
    evaluate_profiles(profiles,bars,spec,quality)
"""
    with pytest.raises(ValueError, match="archived"):
        source_phase(source)


def test_real_modern_phases_are_bounded_and_account_free():
    from pathlib import Path

    for name in modern_runners():
        phase, _ = source_phase(Path("scripts", name + ".py").read_text(), name)
        code = ast.unparse(phase)
        assert "reports/nas100" not in code
        assert "evaluate_profiles(" not in code
        assert "simulate(" not in code


def test_old_source_phase_replaces_native_spread_floor_and_frozen_loader():
    from cross_asset_older_sources import old_source_phase

    source = """
def main():
    declaration_write()
    bars,h1,spec=load(DATABASE)
    series=CandleSeries(bars)
    series.bars=[replace(b,spread=max(b.spread,math.ceil(1.52/spec.point))) for b in bars]
    with gzip.open(SOURCE,'rt') as f:
        saved=restore(json.load(f))
    parents=[Setup(**p) for p in saved['setups']]
    cache={}
    for cfg in configs[::2]:
        cache[cfg['source']]=scan(parents,series,spec,cfg['rule'])
    groups,rows=[],[]
    for cfg in configs:
        simulate(cache[cfg['source']],series,spec)
"""
    phase, changes = old_source_phase(source)
    code = ast.unparse(phase)
    assert "scan(" in code
    assert "simulate(" not in code
    assert "gzip.open(SOURCE" not in code
    assert "1.52" not in code
    assert "declaration_write" not in code
    assert len(changes) >= 3


def test_transfer_manager_adds_causal_locks_without_changing_structural_stop():
    from cross_asset_accounts import prepare_campaign
    from test_h1_m5_account import SPEC
    from test_new_zone_structure import ifvg_sample

    setup, bars = ifvg_sample()
    child, adaptation = prepare_campaign(setup, bars, SPEC, [None] * len(bars))
    assert child.details["stop_regions"] == setup.details["stop_regions"]
    assert child.details["campaign_evidence"]["known_at"] == setup.fvg_time
    assert child.details["execution_rule"]["cash_only"] is False
    assert adaptation


def test_btc_financing_reaches_minute_and_fixed_accounts_then_restores():
    from datetime import UTC, datetime

    from cross_asset_accounts import financing_scope

    from indicators import fixed_structure_account, minute_pullback_account

    old = minute_pullback_account.financing_points
    with financing_scope("btcusd"):
        start = datetime(2026, 10, 9, 23, tzinfo=UTC)
        end = datetime(2026, 10, 12, 0, tzinfo=UTC)
        for module in (fixed_structure_account, minute_pullback_account):
            assert module.financing_points(start, end, "long", {"long": 68.8}) == pytest.approx(
                206.4
            )
    assert minute_pullback_account.financing_points is old


def test_non_fvg_source_uses_real_pivot_lock_and_preserves_evidence_clock():
    from dataclasses import replace

    from cross_asset_accounts import prepare_campaign
    from test_h1_m5_account import SPEC
    from test_new_zone_structure import ifvg_sample

    setup, bars = ifvg_sample()
    setup = replace(setup, fvg_time=None, sweep_time=bars[0].close_time)
    child, _ = prepare_campaign(setup, bars, SPEC, [None] * len(bars))
    assert child.details["campaign_evidence"]["known_at"] == bars[0].close_time
    assert child.details["m5_structure"] is None


def test_native_margin_uses_ask_for_each_long_and_bid_for_short():
    from types import SimpleNamespace

    from cross_asset_accounts import native_margin

    bar = SimpleNamespace(open=100, spread=2)
    spec = SimpleNamespace(point=1, money_per_point=1)
    assert native_margin([dict(lots=1, sign=-1)], 1, 1, bar, spec, 0.5) == 101
    # Old100 formula admits an account with100.5; native101 must reject it.
    assert native_margin([], 2, 1, bar, spec, 0.5) > 100.5


def test_checkpoint_detects_content_change_and_wrong_binding(tmp_path):
    from cross_asset_accounts import load_checkpoint, save_checkpoint

    path = tmp_path / "cycle.json.gz"
    save_checkpoint(path, dict(binding_sha256="bound", result=dict(balance=10000)))
    assert load_checkpoint(path, "bound")["result"]["balance"] == 10000
    with pytest.raises(ValueError, match="binding"):
        load_checkpoint(path, "other")
    path.write_bytes(path.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="content"):
        load_checkpoint(path, "bound")


def test_entry_audit_requires_actual_quote_instead_of_silently_skipping():
    from dataclasses import replace
    from types import SimpleNamespace

    from cross_asset_accounts import native_simulator, verify
    from test_minute_pullback_account import SPEC, minutes, source

    from indicators import minute_pullback_account
    from indicators.research import Costs

    spec = replace(SPEC, point=0.1)
    setup, m5 = source()
    bars = minutes([(100, 101, 99.5, 100)], setup.inversion_time)
    result = native_simulator(minute_pullback_account)(
        [setup],
        bars,
        m5,
        spec,
        Costs(),
        None,
        mode="market",
        campaign=True,
        start=bars[0].open_time,
        end=bars[-1].close_time,
    )
    assert result["trade_count"] == 1
    with pytest.raises(ValueError, match="entry quote"):
        verify(result, SimpleNamespace(bars=[], by_close={}), spec, 0.04)


@pytest.mark.parametrize("engine", ["fixed", "minute"])
def test_real_simulator_rejects_ask_margin_boundary(engine):
    from dataclasses import replace

    from cross_asset_accounts import native_simulator
    from test_minute_pullback_account import SPEC, minutes, source

    from indicators import fixed_structure_account, minute_pullback_account
    from indicators.research import Costs
    from indicators.research_search import CandleSeries

    setup, m5 = source()
    spec = replace(
        SPEC,
        point=0.01,
        tick_size=0.01,
        tick_value=0.01,
        volume_step=1,
        volume_min=1,
        volume_max=200,
    )
    # Risk <.5 fixes lot size at cap200. Bid margin10000; ask margin10001.
    setup = replace(
        setup,
        details=setup.details
        | dict(
            region_buffer_atr=0.05,
            execution_rule=dict(cash_only=False),
            stop_regions=dict(regional=dict(low=99.6, high=99.7, known_at=setup.inversion_time)),
        ),
    )
    if engine == "minute":
        bars = [
            replace(b, spread=1) for b in minutes([(100, 100.1, 99.9, 100)], setup.inversion_time)
        ]
        args = ([setup], bars, m5, spec, Costs("native", use_historical_spread=True), None)
        kw = dict(
            mode="market",
            campaign=True,
            margin_rate=0.5,
            start=bars[0].open_time,
            end=bars[-1].close_time,
        )
        module = minute_pullback_account
    else:
        bars = [replace(b, open=100, high=100.1, low=99.9, close=100, spread=1) for b in m5.bars]
        args = (
            [setup],
            CandleSeries(bars),
            spec,
            Costs("native", use_historical_spread=True),
            None,
        )
        kw = dict(campaign=True, margin_rate=0.5)
        module = fixed_structure_account
    old = module.simulate(*args, **kw)
    new = native_simulator(module)(*args, **kw)
    assert old["trade_count"] == 1
    assert new["trade_count"] == 0
    assert any(d["reason"] == "insufficient_margin" for d in new["entry_decisions"])


def test_old_h1_shape_control_reconstructs_extreme_source_not_breaker():
    from pathlib import Path

    from cross_asset_older_sources import OlderSources
    from test_h1_extreme_reclaim import sample
    from test_h1_m5_account import SPEC

    bars, h1, contexts = sample()
    older = OlderSources(bars, h1, SPEC, bars[0].open_time, bars[-1].close_time, Path("."))
    older.memo["base"] = dict(context_events=contexts)
    ns = dict(frozen_source=None)
    older.bind_frozen_scanners("run_h1_entry_shape_monthly", ns)
    raw = ns["frozen_source"]("h1extreme_1_reclaim")
    assert raw["setups"]
    assert all(s.version == "h1-extreme-reclaim-v1" for s in raw["setups"])
    with pytest.raises(ValueError, match="unknown"):
        ns["frozen_source"]("unexpected-control")


def test_book_identity_retains_source_geometry_capacity_and_minute_execution():
    from dataclasses import replace

    from cross_asset_book_registry import book_identity
    from test_new_zone_structure import ifvg_sample

    setup, _ = ifvg_sample()
    a = book_identity([setup], dict(target_r=1.5, support_mode="breakout"))
    assert a == book_identity([setup], dict(target_r=2.25, support_mode="none"))
    assert a != book_identity([setup], dict(maximum_positions=1))
    assert a != book_identity([setup], {}, minute_mode="market")
    assert a != book_identity([replace(setup, zone_low=setup.zone_low - 0.1)], {})


def test_minute_registered_configuration_preserves_original_six_position_admission():
    from cross_asset_book_registry import modern_config

    assert modern_config("run_minute_pullback", "L01")["maximum_positions"] == 6
    assert modern_config("run_minute_pullback", "M01")["maximum_positions"] == 6


def test_earned_archived_configurations_use_existing_origin_without_synthetic_v2_path():
    from cross_asset_older_sources import archived_configurations

    configs = archived_configurations("run_earned_target_monthly")
    assert len(configs) == 12


def test_legacy_stop_adapter_uses_observed_zone_and_preserves_sweep_buffer():
    from cross_asset_search_sources import structural_source
    from test_h1_extreme_reclaim import sample
    from test_h1_m5_account import SPEC

    from indicators.domain import Setup

    bars, _, _ = sample()
    setup = Setup(
        "legacy",
        SPEC.symbol,
        "long",
        bars[22].close_time,
        100,
        96,
        110,
        2.5,
        sweep_time=bars[22].close_time,
        fvg_time=bars[21].close_time,
        zone_low=98,
        zone_high=99,
        details=dict(atr_inversion=4),
    )
    child = structural_source(setup, bars, SPEC, dict(mode="atr", multiple=0.75))
    region = child.details["stop_regions"]["regional"]
    assert region["low"] == 94
    assert child.stop_loss < 94
    assert child.details["legacy_stop_adaptation"]["original_rule"]["mode"] == "atr"


def test_search_origin_reports_missing_peer_and_training_without_fabricated_results():
    from cross_asset_search_sources import entry_status

    assert entry_status(dict(filter=dict(smt="divergent"))) == "UNAVAILABLE_SMT_PEER"
    assert entry_status(dict(training_months=24)) == "INSUFFICIENT_TRAINING_WINDOW"
    assert entry_status(dict(training_months=None)) == "TRANSFERABLE"


def test_legacy_source_gate_rejects_unreviewed_hash():
    from cross_asset_book_registry import source_gate

    with pytest.raises(ValueError, match="reviewed"):
        source_gate({}, "unreviewed")


def test_original_refinement_source_phase_stops_before_archived_accounts():
    from pathlib import Path

    phase, _ = source_phase(Path("scripts/run_s04_refinement.py").read_text(), "run_s04_refinement")
    code = ast.unparse(phase)
    assert "profiles =" in code
    assert "ORIGINAL.read_text" not in code
    assert "month_account(" not in code


def test_legacy_search_observation_preserves_original_bias_source_selection(monkeypatch):
    from cross_asset_search_sources import SearchSources
    from test_h1_extreme_reclaim import sample
    from test_h1_m5_account import SPEC
    from test_new_zone_structure import ifvg_sample

    from indicators import direct_ifvg_context, research

    bars, h1, _ = sample()
    setup, _ = ifvg_sample()
    calls = []

    def source(values, use_bias=True):
        calls.append(use_bias)
        return [setup] if use_bias else []

    monkeypatch.setattr(research, "ifvg_control", source)
    monkeypatch.setattr(direct_ifvg_context, "annotate", lambda values, *args: values)
    loader = SearchSources(bars, h1, SPEC, bars[0].open_time, bars[-1].close_time)
    loader.start, loader.end = setup.inversion_time, setup.inversion_time.replace(year=2030)
    result = loader.source("ifvg_observation")
    assert calls == [True]
    assert [s.setup_id for s in result] == [setup.setup_id]


def test_learned_transfer_preserves_warmup_and_original_selection_rules():
    from datetime import UTC, datetime

    from cross_asset_learned_sources import evaluation_start, forecast_passes

    start = datetime(2025, 1, 1, tzinfo=UTC)
    assert evaluation_start("context-tiers", start) == datetime(2026, 7, 1, tzinfo=UTC)
    assert evaluation_start("direct-ifvg-temporal-quality", start) == datetime(
        2026, 1, 1, tzinfo=UTC
    )
    assert forecast_passes(dict(selection_rule="all"), dict(predicted_r=-1, calibrated_tier="C"))
    assert not forecast_passes(
        dict(selection_rule="r01"), dict(predicted_r=0.09, calibrated_tier="S")
    )
    assert forecast_passes(dict(selection_rule="A_plus"), dict(predicted_r=-1, calibrated_tier="A"))
    assert not forecast_passes(
        dict(expected_r_threshold=0.1), dict(predicted_r=0.05, calibrated_tier="S")
    )
    assert forecast_passes(dict(selection_rule="B_plus"), dict(predicted_r=-1, calibrated_tier="B"))
    assert not forecast_passes(
        dict(selection_rule="B_plus"), dict(predicted_r=1, calibrated_tier="C")
    )


def test_early_union_retains_reclaim_pullback_extrema():
    from dataclasses import replace

    from cross_asset_early_sources import protective_transform
    from test_h1_m5_account import SPEC
    from test_new_zone_structure import ifvg_sample

    from indicators.regional_stop import RegionalRule

    setup, bars = ifvg_sample()
    pullback = dict(
        low=setup.zone_low - 10, high=setup.zone_high + 10, known_at=setup.inversion_time
    )
    setup = replace(
        setup,
        details=setup.details
        | dict(stop_regions=setup.details["stop_regions"] | dict(pullback=pullback)),
    )
    child = protective_transform(setup, bars, SPEC, RegionalRule())
    region = child.details["stop_regions"]["regional"]
    assert region["low"] <= pullback["low"]
    assert region["high"] >= pullback["high"]
    assert any(c["name"] == "pullback" for c in child.details["regional_evidence"]["components"])


def test_search_distinguishes_training_windows_and_preserves_top_level_h1(monkeypatch):
    from dataclasses import replace
    from types import SimpleNamespace

    import cross_asset_search_sources as adapter
    from cross_asset_search_sources import SearchSources
    from test_h1_m5_account import SPEC
    from test_new_zone_structure import ifvg_sample

    from indicators import entry_confirmation, stop_architecture

    setup, bars = ifvg_sample()
    setup = replace(setup, h1_status="opposed", quality="valid")
    source = SearchSources(bars, [], SPEC, bars[0].open_time, bars[-1].close_time)
    source.source = lambda *args: [setup]
    source.learned = SimpleNamespace(
        predictions=lambda *args: {setup.setup_id: dict(predicted_r=1, calibrated_tier="S")}
    )
    monkeypatch.setattr(stop_architecture, "transform", lambda s, *args: s)
    monkeypatch.setattr(entry_confirmation, "confirm", lambda s, *args: dict(allowed=True, setup=s))
    monkeypatch.setattr(adapter, "structural_source", lambda s, *args: s)
    data, denied, _ = source.static(
        "temporal-tiers",
        dict(training_months=None, penalty=100, selection_rule="all"),
        dict(windows=[12, 24, None]),
    )
    assert [s.setup_id for s in data] == [setup.setup_id]
    data, denied, _ = source.static("intraday-context", dict(h1="aligned"), dict(windows={}))
    assert data == []
    assert denied[0]["reason"] == "original_filter"


def test_report_pareto_retains_profit_and_consistency_tradeoff_and_excludes_partial():
    from render_cross_asset_all_strategies import full_month_metrics, nondominated

    rows = [
        dict(book="profit", mean_monthly_r=5, positive_months=12),
        dict(book="steady", mean_monthly_r=3, positive_months=17),
        dict(book="inferior", mean_monthly_r=2, positive_months=11),
    ]
    assert {r["book"] for r in nondominated(rows)} == {"profit", "steady"}
    value = full_month_metrics(
        [
            dict(partial_month=False, net_account_r=2),
            dict(partial_month=False, net_account_r=-1),
            dict(partial_month=True, net_account_r=100),
        ]
    )
    assert value["mean_monthly_r"] == 0.5
    assert value["positive_months"] == 1


def test_paired_shortlist_keeps_consistency_frontier_outside_top_profit_and_risk_tradeoff():
    import render_cross_asset_all_strategies as report

    def row(book, profit, positive, clean=False):
        return dict(asset="btcusd", books=[book, book], lower_mean_monthly_r=profit,
                    lower_positive_months=positive, no_observed_breaches=clean)

    rows = [row(str(i), 10-i, 8) for i in range(9)]
    rows += [row("steady", 0.9, 15), row("clean", 0.8, 12, True),
             row("dominated", 0.1, 10, True)]
    assert hasattr(report, "paired_shortlist"), "paired table needs both profit and consistency candidates"
    selected = report.paired_shortlist(rows)
    books = {r["books"][0] for r in selected}
    assert {"0", "steady", "clean"} <= books
    assert "dominated" not in books
    assert len(selected) == len(books)

import hashlib
import json
import sys
from pathlib import Path

import pytest
from test_breaker import sample
from test_h1_m5_account import SPEC

sys.path.insert(0, str(Path("scripts").resolve()))
from run_breaker_confirmation_monthly import configurations, cycle_journal
from run_breaker_confirmation_monthly import monthly_account as previous_account
from run_breaker_priority_monthly import monthly_account, verify_frozen_sources

from indicators.breaker import BreakerRule
from indicators.breaker import regionalize as old_region
from indicators.breaker import scan as old_scan
from indicators.breaker_confirmation import regionalize, scan
from indicators.breaker_execution_priority import prioritize
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_normalized_strict_source_has_same_monthly_money_and_physical_entry_as_original():
    configs = configurations()
    for short in (False, True):
        bars, contexts = sample(short)
        old = old_region(
            old_scan(bars, contexts, SPEC, BreakerRule())["setups"][0], bars, SPEC, "origin"
        )
        new = prioritize(
            regionalize(
                scan(bars, contexts, SPEC, configs[4]["pattern_rule"])["setups"][0],
                bars,
                SPEC,
                "origin",
            )
        )
        window = dict(
            month="2026-01", partial_month=True, start=bars[18].open_time, end=bars[-1].close_time
        )
        for before_cfg, after_cfg in ((configs[0], configs[4]), (configs[1], configs[5])):
            before = previous_account(
                [old], CandleSeries(bars), SPEC, Costs(), window, before_cfg, swap=None
            )
            after = monthly_account(
                [new], CandleSeries(bars), SPEC, Costs(), window, after_cfg, swap=None
            )
            before_month, _ = cycle_journal(before, before_cfg, window)
            after_month, journal = cycle_journal(after, after_cfg, window)
            assert before_month == after_month
            b, a = before["trades"][0], after["trades"][0]
            for key in (
                "entry_price",
                "initial_stop",
                "initial_target",
                "lots",
                "entry_risk_budget_money",
            ):
                assert a[key] == b[key]
            assert journal[0]["profit_money"] is None
            assert "failure_and_entry" in journal[0]["entry_reason"]


def test_source_reuse_rejects_stale_pass_when_manifest_and_file_are_changed_together(tmp_path):
    source = tmp_path / "source.gz"
    source.write_bytes(b"reviewed source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest = dict(source=dict(file=source.name, sha256=digest, setups=1, decisions=2))
    path = tmp_path / "source-manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    proof = dict(
        status="PASS",
        source_manifest_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        verified_sources=dict(source=dict(sha256=digest)),
        database_sha256="database",
    )
    (tmp_path / "independent-source-review.json").write_text(json.dumps(proof), encoding="utf-8")
    (tmp_path / "source_evidence_audit.json").write_text(
        json.dumps(dict(status="PASS")), encoding="utf-8"
    )
    verify_frozen_sources(tmp_path, "database")
    source.write_bytes(b"unreviewed source")
    manifest["source"]["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="reviewed source manifest"):
        verify_frozen_sources(tmp_path, "database")


def test_source_reuse_rejects_wrong_database_and_stale_reviewed_file_hash(tmp_path):
    source = tmp_path / "source.gz"
    source.write_bytes(b"data")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest = dict(source=dict(file=source.name, sha256=digest, setups=1, decisions=2))
    path = tmp_path / "source-manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    proof = dict(
        status="PASS",
        source_manifest_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        verified_sources=dict(source=dict(sha256="stale")),
        database_sha256="wrong database",
    )
    evidence = tmp_path / "independent-source-review.json"
    evidence.write_text(json.dumps(proof), encoding="utf-8")
    (tmp_path / "source_evidence_audit.json").write_text(
        json.dumps(dict(status="PASS")), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="reviewed database"):
        verify_frozen_sources(tmp_path, "database")
    proof["database_sha256"] = "database"
    evidence.write_text(json.dumps(proof), encoding="utf-8")
    with pytest.raises(ValueError, match="reviewed source hash"):
        verify_frozen_sources(tmp_path, "database")

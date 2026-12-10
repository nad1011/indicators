"""Post-selection paired R diagnostic, distinct from account DD simulation."""

import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np


def main():
    folder = Path("reports/nas100/regime-management")
    rows = json.loads((folder / "shortlist.json").read_text())
    trades = json.loads((folder / "shortlist_trades.json").read_text())
    identities = ["1a441eec66fa6a0571c4359c", "2a0483fd5e4e719b4c242f53"]
    comparator = "85fa18c29fe8a795eb44ff95"
    reference = [
        t for t in trades if t["candidate_id"] == comparator and t["cost_scenario"] == "stress"
    ]
    base = {t["setup_id"]: t for t in reference}
    results = {}
    for identity in identities:
        ts = [t for t in trades if t["candidate_id"] == identity and t["cost_scenario"] == "stress"]
        compare = {t["setup_id"]: t for t in ts}
        assert compare.keys() == base.keys()
        deltas = np.asarray([compare[t["setup_id"]]["net_r"] - t["net_r"] for t in reference])
        assert (
            abs(deltas.sum() - (sum(t["net_r"] for t in ts) - sum(t["net_r"] for t in reference)))
            < 1e-9
        )
        yearly = defaultdict(float)
        monthly = defaultdict(float)
        for t, delta in zip(reference, deltas, strict=True):
            yearly[t["entry_time"][:4]] += float(delta)
            monthly[t["entry_time"][:7]] += float(delta)
        boot = {}
        for block in [10, 20]:
            rng = np.random.default_rng(71026)
            n = len(deltas)
            begins = rng.integers(0, n, size=(2000, (n + block - 1) // block))
            indices = ((begins[..., None] + np.arange(block)) % n).reshape(2000, -1)[:, :n]
            samples = deltas[indices].mean(axis=1)
            boot[str(block)] = dict(
                mean_delta_r_95=np.quantile(samples, [0.025, 0.975]).tolist(),
                fraction_nonpositive_mean=float(np.mean(samples <= 0)),
            )
        row = next(r for r in rows if r["candidate_id"] == identity)
        results[identity] = dict(
            trades=n,
            changed_outcomes=int(np.sum(np.abs(deltas) > 1e-9)),
            total_delta_r=float(deltas.sum()),
            mean_delta_r=float(deltas.mean()),
            paired_entry_year_delta_r=dict(sorted(yearly.items())),
            paired_entry_month_delta_r=dict(sorted(monthly.items())),
            bootstrap=boot,
            selected_mean_r=row["stress"]["stability"]["mean_r"],
            selected_total_r=row["stress"]["total_r"],
            approx_total_r_per_month=row["stress"]["total_r"] / 60,
        )
    output = dict(
        source_trades_sha256=hashlib.sha256(
            (folder / "shortlist_trades.json").read_bytes()
        ).hexdigest(),
        implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        comparator_id=comparator,
        results=results,
        limitations=[
            "POST-SELECTION DIAGNOSTIC, unadjusted for thousands of priorcomparisons",
            "Allclosedstress tradeIDs shared; signed pairedRdelta, notaccountcashreturn/DD",
            "Two2000circularblock samples perdesign preserve Rsequence chunks only, "
            "not NYcalendar/overlap/lotrounding",
            "Selection sameviewedhistory; nofreshvalidation; fractionsnotfutureprobabilities",
            "R/month approx dividesfiveyearTotalRby60, not guaranteed monthlytarget; "
            "2021/2026calendarbins partial",
        ],
    )
    (folder / "paired_diagnostic.json").write_text(json.dumps(output, indent=2), encoding="utf-8")
    print("REGIME_PAIRED_DIAGNOSTIC", json.dumps(results))


if __name__ == "__main__":
    main()

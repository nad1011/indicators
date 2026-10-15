"""Bounded profile parsing and exact invocation-local campaign preparation."""

import gzip
import hashlib
import json
from collections import OrderedDict
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

import ijson
from cross_asset_accounts import prepare_campaign
from cross_asset_strategy_catalog import digest
from run_h1_m5_daily_three_search import restore

from indicators.domain import Setup, canonical_json

GENERATOR_SHA256 = digest(__file__)


def json_numbers(value):
    # json.load uses arbitrary-size integers and binary floats, including -0.0.
    # ijson's default Decimal mode avoids its use_float integer overflow limit.
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {key: json_numbers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_numbers(item) for item in value]
    return value


def iter_profiles(path):
    with gzip.open(path, "rb") as stream:
        for key, raw in ijson.kvitems(stream, ""):
            yield key, restore(json_numbers(raw))


def publish_prepared(path, setups):
    path = Path(path)
    payload = canonical_json(setups)
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            if stream.read() != payload:
                raise ValueError("existing prepared source differs from expected complete profile")
        return
    temporary = path.with_suffix(".pending.gz")
    with gzip.open(temporary, "wt", encoding="utf-8") as stream:
        stream.write(payload)
    temporary.replace(path)


def compact_provenance(provenance, root):
    payload = canonical_json(provenance["adaptations"])
    content_hash = hashlib.sha256(payload.encode()).hexdigest()
    path = Path(root) / "adaptation-ledgers" / (content_hash + ".json.gz")
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            if stream.read() != payload:
                raise ValueError("adaptation ledger content mismatch")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".pending.gz")
        with gzip.open(temporary, "wt", encoding="utf-8") as stream:
            stream.write(payload)
        temporary.replace(path)
    return {key: value for key, value in provenance.items() if key != "adaptations"} | dict(
        adaptations_ref=dict(
            file=str(path),
            count=len(provenance["adaptations"]),
            canonical_sha256=content_hash,
            file_sha256=digest(path),
        )
    )


def validate_adaptations(provenance):
    ref = provenance.get("adaptations_ref")
    if ref is None:
        return provenance.get("adaptations", [])
    path = Path(ref["file"])
    if not path.exists() or digest(path) != ref["file_sha256"]:
        raise ValueError("adaptation ledger file digest mismatch")
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        payload = stream.read()
    if hashlib.sha256(payload.encode()).hexdigest() != ref["canonical_sha256"]:
        raise ValueError("adaptation ledger canonical digest mismatch")
    value = json.loads(payload)
    if len(value) != ref["count"]:
        raise ValueError("adaptation ledger count mismatch")
    return value


def restore_financial_primary(record, declaration):
    declaration = Path(declaration)
    if not declaration.exists():
        return False
    original = json.loads(declaration.read_text())["input_binding"]["source_provenance"]
    current = record["primary_provenance"]
    if canonical_json(original) == canonical_json(current):
        return False
    metadata = {"registry_sha256", "preparation_utility_sha256"}
    if canonical_json({k: v for k, v in original.items() if k not in metadata}) != canonical_json(
        {k: v for k, v in current.items() if k not in metadata}
    ):
        raise ValueError("financial source provenance mismatch beyond execution metadata")
    record["primary_provenance"] = original
    return True


class ProfilePreparer:
    def __init__(self, bars, spec, events, capacity=2):
        self.bars, self.spec, self.events = bars, spec, events
        self.capacity = capacity
        self.cache = OrderedDict()

    def prepare(self, raw, buffer):
        key = hashlib.sha256(canonical_json(dict(raw=raw, buffer=buffer)).encode()).hexdigest()
        if key not in self.cache:
            prepared, adaptations = [], []
            for row in raw:
                setup, changes = prepare_campaign(
                    Setup(**row), self.bars, self.spec, self.events, buffer=buffer
                )
                prepared.append(setup)
                if changes:
                    adaptations.append(dict(setup_id=setup.setup_id, changes=changes))
            self.cache[key] = prepared, adaptations
        self.cache.move_to_end(key)
        while len(self.cache) > self.capacity:
            self.cache.popitem(last=False)
        return deepcopy(self.cache[key])

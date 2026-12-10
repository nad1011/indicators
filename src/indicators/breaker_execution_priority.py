"""Physical execution priority independent of confirmation policy."""

from dataclasses import replace

from indicators.breaker import BreakerRule
from indicators.domain import stable_id


def prioritize(setup):
    evidence = setup.details["breaker"]
    seed = evidence["seed"]
    block = stable_id("breaker-block-v1", evidence["block"]["candle_time"], seed["direction"])
    formation = stable_id("breaker-seed-v1", block, seed["formation_known_at"])
    zone = stable_id("breaker-zone-v1", formation, evidence["failure_known_at"])
    priority = stable_id("breaker-signal-v1", zone, BreakerRule("near"), setup.inversion_time)
    return replace(setup, details=setup.details | dict(execution_priority=priority))

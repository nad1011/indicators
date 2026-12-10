"""Causal economics availability on the original direct IFVG opportunity stream."""

from dataclasses import asdict

from indicators.entry_economics import snapshot


def snapshot_known(setup, series, spec):
    i = series.by_close.get(setup.inversion_time)
    if i is not None and i >= 72 and any(series.unresolved[i - 71 : i + 1]):
        return None, "unverified_gap_in_required_economics_context"
    try:
        return snapshot(setup, series, spec), None
    except ValueError as error:
        return None, str(error)


def decision(gate, values, unavailable_reason=None):
    if not any(v is not None for v in asdict(gate).values()):
        return dict(allowed=True, reasons=[])
    if values is None:
        return dict(allowed=False, reasons=[unavailable_reason or "economics_unavailable"])
    return gate.allow(values)

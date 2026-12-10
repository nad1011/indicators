"""Independent regional episodes with the same zero-reserve management as accounts."""

from indicators.h1_m5_management import manage, process_bar
from indicators.regional_account import initialize


def episode(
    setup,
    series,
    spec,
    costs,
    swap,
    *,
    target_r=2.25,
    support_mode="none",
    trailing=False,
    stop_mode="regional",
):
    i = series.by_close.get(setup.inversion_time)
    if (
        i is None
        or i + 1 >= len(series.bars)
        or series.bars[i + 1].open_time != setup.inversion_time
    ):
        return None
    state = initialize(
        setup, series.bars[i + 1], spec, costs, swap, target_r=target_r, stop_mode=stop_mode
    )
    state["entry_index"] = i + 1
    path = []
    for j in range(i + 1, len(series.bars)):
        path.append(
            process_bar(state, series.bars[j], spec, gap=j > i + 1 and bool(series.unresolved[j]))
        )
        if state["exit_time"] is not None:
            break
        manage(state, series, j, spec, support_mode, trailing)
    state["unresolved_open"] = state["exit_time"] is None
    state["path"] = path
    return state

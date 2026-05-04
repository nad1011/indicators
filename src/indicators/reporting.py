from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def create_trade_report(
    *,
    data: pd.DataFrame,
    setups: pd.DataFrame,
    trades: pd.DataFrame,
    stats: pd.Series,
    symbol: str,
    output_path: str | Path,
) -> None:
    """Write an interactive HTML report focused on FVG long/short decisions."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    market = data.copy()
    market.index = pd.to_datetime(market.index)

    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.035,
        row_heights=[0.68, 0.18, 0.14],
        subplot_titles=("Price / FVG / Trades", "Equity Curve", "Volume"),
    )

    _add_candles(fig, market)
    _add_fvg_zones(fig, market, setups)
    _add_setup_markers(fig, setups)
    _add_trade_markers(fig, market, trades)
    _add_equity_curve(fig, stats)
    _add_volume(fig, market)

    fig.update_layout(
        title=_build_title(symbol, stats),
        template="plotly_white",
        height=980,
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=60, r=40, t=90, b=45),
        xaxis_rangeslider_visible=False,
    )
    fig.update_xaxes(showspikes=True, spikemode="across", spikesnap="cursor")
    fig.update_yaxes(showspikes=True, spikemode="across")

    fig.write_html(
        str(output),
        include_plotlyjs=True,
        full_html=True,
        config={"displaylogo": False, "scrollZoom": True, "responsive": True},
    )


def _add_candles(fig: go.Figure, market: pd.DataFrame) -> None:
    fig.add_trace(
        go.Candlestick(
            x=market.index,
            open=market["Open"],
            high=market["High"],
            low=market["Low"],
            close=market["Close"],
            name="Candles",
            increasing_line_color="#15803d",
            increasing_fillcolor="#22c55e",
            decreasing_line_color="#b91c1c",
            decreasing_fillcolor="#ef4444",
        ),
        row=1,
        col=1,
    )


def _add_fvg_zones(fig: go.Figure, market: pd.DataFrame, setups: pd.DataFrame) -> None:
    if setups.empty:
        return

    for setup in setups.itertuples(index=False):
        created_at = pd.to_datetime(setup.created_at)
        signal_at = pd.to_datetime(setup.signal_at)
        x1 = signal_at if signal_at > created_at else _forward_time(market, created_at, 1)
        fill = (
            "rgba(34, 197, 94, 0.15)"
            if setup.source_direction == "bullish"
            else "rgba(239, 68, 68, 0.14)"
        )
        line = "#16a34a" if setup.source_direction == "bullish" else "#dc2626"
        if setup.case == "ifvg":
            fill = "rgba(245, 158, 11, 0.20)"
            line = "#d97706"

        fig.add_shape(
            type="rect",
            xref="x",
            yref="y",
            x0=created_at,
            x1=x1,
            y0=float(setup.zone_low),
            y1=float(setup.zone_high),
            fillcolor=fill,
            line=dict(color=line, width=1),
            layer="below",
        )


def _add_setup_markers(fig: go.Figure, setups: pd.DataFrame) -> None:
    if setups.empty:
        return

    long_setups = setups[setups["side"] == "long"]
    short_setups = setups[setups["side"] == "short"]

    if not long_setups.empty:
        fig.add_trace(
            go.Scatter(
                x=pd.to_datetime(long_setups["signal_at"]),
                y=long_setups["entry"],
                mode="markers",
                name="Long Signal",
                marker=dict(symbol="triangle-up", size=12, color="#16a34a", line=dict(width=1)),
                customdata=long_setups[["case", "stop_loss", "take_profit"]],
                hovertemplate=(
                    "Long %{customdata[0]}<br>"
                    "Signal: %{x}<br>"
                    "Entry idea: %{y:.2f}<br>"
                    "SL: %{customdata[1]:.2f}<br>"
                    "TP: %{customdata[2]:.2f}<extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )

    if not short_setups.empty:
        fig.add_trace(
            go.Scatter(
                x=pd.to_datetime(short_setups["signal_at"]),
                y=short_setups["entry"],
                mode="markers",
                name="Short Signal",
                marker=dict(symbol="triangle-down", size=12, color="#dc2626", line=dict(width=1)),
                customdata=short_setups[["case", "stop_loss", "take_profit"]],
                hovertemplate=(
                    "Short %{customdata[0]}<br>"
                    "Signal: %{x}<br>"
                    "Entry idea: %{y:.2f}<br>"
                    "SL: %{customdata[1]:.2f}<br>"
                    "TP: %{customdata[2]:.2f}<extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )


def _add_trade_markers(fig: go.Figure, market: pd.DataFrame, trades: pd.DataFrame) -> None:
    if trades.empty:
        return

    normalized = trades.copy()
    normalized["EntryTime"] = pd.to_datetime(normalized["EntryTime"])
    normalized["ExitTime"] = pd.to_datetime(normalized["ExitTime"])
    normalized["Side"] = normalized["Size"].map(lambda size: "long" if float(size) > 0 else "short")

    longs = normalized[normalized["Side"] == "long"]
    shorts = normalized[normalized["Side"] == "short"]

    if not longs.empty:
        fig.add_trace(
            go.Scatter(
                x=longs["EntryTime"],
                y=longs["EntryPrice"],
                mode="markers",
                name="Long Fill",
                marker=dict(symbol="arrow-up", size=13, color="#0f766e"),
                customdata=longs[["SL", "TP", "PnL", "Tag"]],
                hovertemplate=(
                    "Long fill<br>Entry: %{y:.2f}<br>SL: %{customdata[0]:.2f}<br>"
                    "TP: %{customdata[1]:.2f}<br>PnL: %{customdata[2]:.2f}<br>"
                    "%{customdata[3]}<extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )

    if not shorts.empty:
        fig.add_trace(
            go.Scatter(
                x=shorts["EntryTime"],
                y=shorts["EntryPrice"],
                mode="markers",
                name="Short Fill",
                marker=dict(symbol="arrow-down", size=13, color="#991b1b"),
                customdata=shorts[["SL", "TP", "PnL", "Tag"]],
                hovertemplate=(
                    "Short fill<br>Entry: %{y:.2f}<br>SL: %{customdata[0]:.2f}<br>"
                    "TP: %{customdata[1]:.2f}<br>PnL: %{customdata[2]:.2f}<br>"
                    "%{customdata[3]}<extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )

    fig.add_trace(
        go.Scatter(
            x=normalized["ExitTime"],
            y=normalized["ExitPrice"],
            mode="markers",
            name="Exit",
            marker=dict(symbol="x", size=11, color="#111827", line=dict(width=2)),
            customdata=normalized[["PnL", "ReturnPct"]],
            hovertemplate=(
                "Exit %{x}<br>Price: %{y:.2f}<br>PnL: %{customdata[0]:.2f}<br>"
                "Return: %{customdata[1]:.2%}<extra></extra>"
            ),
        ),
        row=1,
        col=1,
    )

    for trade in normalized.itertuples(index=False):
        x0 = trade.EntryTime
        x1 = (
            trade.ExitTime
            if trade.ExitTime > trade.EntryTime
            else _forward_time(market, trade.EntryTime, 1)
        )
        _add_trade_line(fig, x0=x0, x1=x1, y=float(trade.EntryPrice), color="#2563eb", name="Entry")
        _add_trade_line(fig, x0=x0, x1=x1, y=float(trade.SL), color="#dc2626", name="SL")
        _add_trade_line(fig, x0=x0, x1=x1, y=float(trade.TP), color="#16a34a", name="TP")


def _add_trade_line(
    fig: go.Figure,
    *,
    x0: pd.Timestamp,
    x1: pd.Timestamp,
    y: float,
    color: str,
    name: str,
) -> None:
    if pd.isna(y):
        return

    fig.add_shape(
        type="line",
        xref="x",
        yref="y",
        x0=x0,
        x1=x1,
        y0=y,
        y1=y,
        line=dict(color=color, width=1, dash="dot"),
    )
    fig.add_annotation(
        x=x1,
        y=y,
        text=name,
        showarrow=False,
        font=dict(size=10, color=color),
        bgcolor="rgba(255,255,255,0.72)",
        bordercolor=color,
        borderwidth=1,
        xanchor="left",
        yanchor="middle",
    )


def _add_equity_curve(fig: go.Figure, stats: pd.Series) -> None:
    equity = stats.get("_equity_curve")
    if equity is None or equity.empty:
        return

    equity_curve = equity.copy()
    equity_curve.index = pd.to_datetime(equity_curve.index)
    fig.add_trace(
        go.Scatter(
            x=equity_curve.index,
            y=equity_curve["Equity"],
            mode="lines",
            name="Equity",
            line=dict(color="#1d4ed8", width=2),
            hovertemplate="Equity: %{y:.2f}<extra></extra>",
        ),
        row=2,
        col=1,
    )


def _add_volume(fig: go.Figure, market: pd.DataFrame) -> None:
    colors = [
        "#86efac" if close >= open_ else "#fecaca"
        for open_, close in zip(market["Open"], market["Close"], strict=False)
    ]
    fig.add_trace(
        go.Bar(
            x=market.index,
            y=market["Volume"],
            name="Volume",
            marker_color=colors,
            hovertemplate="Volume: %{y}<extra></extra>",
        ),
        row=3,
        col=1,
    )


def _build_title(symbol: str, stats: pd.Series) -> str:
    return_pct = stats.get("Return [%]", 0)
    win_rate = stats.get("Win Rate [%]", 0)
    trades = stats.get("# Trades", 0)
    return (
        f"{symbol.upper()} FVG Backtest UI "
        f"| Return {return_pct:.2f}% | Win Rate {win_rate:.2f}% | Trades {trades:.0f}"
    )


def _forward_time(market: pd.DataFrame, timestamp: pd.Timestamp, bars: int) -> pd.Timestamp:
    index = market.index
    position = index.searchsorted(timestamp)
    if position < len(index) - 1:
        return index[min(position + bars, len(index) - 1)]

    if len(index) > 1:
        delta = index.to_series().diff().dropna().median()
        return timestamp + delta

    return timestamp + pd.Timedelta(days=1)

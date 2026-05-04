from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

import pandas as pd

LIGHTWEIGHT_CHARTS_CDN = (
    "https://unpkg.com/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"
)


def create_trade_report(
    *,
    data: pd.DataFrame,
    setups: pd.DataFrame,
    trades: pd.DataFrame,
    stats: pd.Series,
    symbol: str,
    output_path: str | Path,
) -> None:
    """Write a TradingView-like dashboard HTML report."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "symbol": symbol.upper(),
        "market": _market_payload(data),
        "setups": _setups_payload(setups),
        "trades": _trades_payload(trades),
        "equity": _equity_payload(stats),
        "stats": _stats_payload(stats),
    }

    report = _html_template()
    report = report.replace("__REPORT_TITLE__", html.escape(f"{symbol.upper()} FVG Dashboard"))
    report = report.replace("__LIGHTWEIGHT_CHARTS_CDN__", LIGHTWEIGHT_CHARTS_CDN)
    report = report.replace("__REPORT_PAYLOAD__", json.dumps(payload, allow_nan=False))
    output.write_text(report, encoding="utf-8")


def _market_payload(data: pd.DataFrame) -> list[dict[str, Any]]:
    market = data.copy()
    market.index = pd.to_datetime(market.index)

    rows: list[dict[str, Any]] = []
    for timestamp, row in market.iterrows():
        rows.append(
            {
                "time": _unix_time(timestamp),
                "label": timestamp.strftime("%Y-%m-%d %H:%M"),
                "open": _clean_float(row["Open"]),
                "high": _clean_float(row["High"]),
                "low": _clean_float(row["Low"]),
                "close": _clean_float(row["Close"]),
                "volume": _clean_float(row["Volume"]),
            }
        )
    return rows


def _setups_payload(setups: pd.DataFrame) -> list[dict[str, Any]]:
    if setups.empty:
        return []

    rows: list[dict[str, Any]] = []
    for setup in setups.itertuples(index=False):
        rows.append(
            {
                "createdTime": _unix_time(setup.created_at),
                "signalTime": _unix_time(setup.signal_at),
                "case": str(setup.case),
                "side": str(setup.side),
                "entry": _clean_float(setup.entry),
                "stopLoss": _clean_float(setup.stop_loss),
                "takeProfit": _clean_float(setup.take_profit),
                "zoneLow": _clean_float(setup.zone_low),
                "zoneHigh": _clean_float(setup.zone_high),
                "sourceDirection": str(setup.source_direction),
                "barsAfterFvg": int(setup.bars_after_fvg),
                "invertedTime": _optional_unix_time(setup.inverted_at),
            }
        )
    return rows


def _trades_payload(trades: pd.DataFrame) -> list[dict[str, Any]]:
    if trades.empty:
        return []

    rows: list[dict[str, Any]] = []
    for trade in trades.itertuples(index=False):
        size = _clean_float(trade.Size) or 0
        rows.append(
            {
                "side": "long" if size > 0 else "short",
                "entryTime": _unix_time(trade.EntryTime),
                "exitTime": _unix_time(trade.ExitTime),
                "entryPrice": _clean_float(trade.EntryPrice),
                "exitPrice": _clean_float(trade.ExitPrice),
                "stopLoss": _clean_float(trade.SL),
                "takeProfit": _clean_float(trade.TP),
                "pnl": _clean_float(trade.PnL),
                "returnPct": _clean_float(trade.ReturnPct),
                "tag": str(trade.Tag),
                "duration": str(trade.Duration),
            }
        )
    return rows


def _equity_payload(stats: pd.Series) -> list[dict[str, Any]]:
    equity = stats.get("_equity_curve")
    if equity is None or equity.empty:
        return []

    curve = equity.copy()
    curve.index = pd.to_datetime(curve.index)
    return [
        {"time": _unix_time(timestamp), "value": _clean_float(row["Equity"])}
        for timestamp, row in curve.iterrows()
    ]


def _stats_payload(stats: pd.Series) -> dict[str, Any]:
    return {
        "returnPct": _clean_float(stats.get("Return [%]", 0)),
        "buyHoldPct": _clean_float(stats.get("Buy & Hold Return [%]", 0)),
        "winRatePct": _clean_float(stats.get("Win Rate [%]", 0)),
        "trades": _clean_int(stats.get("# Trades", 0)),
        "maxDrawdownPct": _clean_float(stats.get("Max. Drawdown [%]", 0)),
        "profitFactor": _clean_float(stats.get("Profit Factor", 0)),
        "sharpe": _clean_float(stats.get("Sharpe Ratio", 0)),
        "equityFinal": _clean_float(stats.get("Equity Final [$]", 0)),
    }


def _unix_time(value: object) -> int:
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is not None:
        timestamp = timestamp.tz_convert("UTC").tz_localize(None)
    return int(timestamp.timestamp())


def _optional_unix_time(value: object) -> int | None:
    if value is None or pd.isna(value):
        return None
    return _unix_time(value)


def _clean_float(value: object) -> float | None:
    numeric = pd.to_numeric(value, errors="coerce")
    if pd.isna(numeric):
        return None
    return float(numeric)


def _clean_int(value: object) -> int:
    numeric = _clean_float(value)
    if numeric is None:
        return 0
    return int(numeric)


def _html_template() -> str:
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>__REPORT_TITLE__</title>
  <script src="__LIGHTWEIGHT_CHARTS_CDN__"></script>
  <style>
    :root {
      --bg: #0b0f14;
      --panel: #111820;
      --panel-2: #151f2a;
      --line: #243241;
      --line-strong: #33485d;
      --text: #e5edf5;
      --muted: #8da1b5;
      --green: #20c997;
      --green-soft: rgba(32, 201, 151, 0.16);
      --red: #ff5c70;
      --red-soft: rgba(255, 92, 112, 0.15);
      --amber: #f6c453;
      --blue: #5ea2ff;
      --shadow: 0 24px 60px rgba(0, 0, 0, 0.34);
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      background:
        radial-gradient(circle at 18% 0%, rgba(32, 201, 151, 0.12), transparent 34%),
        linear-gradient(180deg, #0d141c 0%, #080c11 100%);
      color: var(--text);
      font-family: "Aptos", "Segoe UI", sans-serif;
    }

    .shell {
      min-height: 100vh;
      padding: 18px;
      display: grid;
      grid-template-rows: auto auto 1fr;
      gap: 14px;
    }

    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
      min-width: 0;
    }

    .logo {
      width: 42px;
      height: 42px;
      border-radius: 12px;
      background: linear-gradient(135deg, var(--green), var(--blue));
      display: grid;
      place-items: center;
      color: #071017;
      font-weight: 900;
      box-shadow: 0 10px 30px rgba(32, 201, 151, 0.18);
    }

    h1 {
      margin: 0;
      font-size: clamp(20px, 2vw, 30px);
      letter-spacing: 0;
    }

    .subtitle {
      color: var(--muted);
      font-size: 13px;
      margin-top: 3px;
    }

    .actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }

    button {
      border: 1px solid var(--line-strong);
      background: #0d141c;
      color: var(--text);
      padding: 9px 12px;
      border-radius: 8px;
      cursor: pointer;
      font-weight: 700;
    }

    button.active {
      border-color: var(--green);
      background: rgba(32, 201, 151, 0.14);
      color: #baf7e6;
    }

    .stats {
      display: grid;
      grid-template-columns: repeat(8, minmax(110px, 1fr));
      gap: 10px;
    }

    .stat {
      background: linear-gradient(180deg, rgba(255,255,255,0.035), rgba(255,255,255,0.015));
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 12px;
      box-shadow: var(--shadow);
    }

    .stat .label {
      color: var(--muted);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }

    .stat .value {
      margin-top: 6px;
      font-size: 20px;
      font-weight: 800;
    }

    .positive { color: var(--green); }
    .negative { color: var(--red); }

    .workspace {
      min-height: 0;
      display: grid;
      grid-template-columns: minmax(0, 1fr) 360px;
      gap: 14px;
    }

    .chart-card, .side-card {
      background: rgba(17, 24, 32, 0.92);
      border: 1px solid var(--line);
      border-radius: 12px;
      box-shadow: var(--shadow);
      overflow: hidden;
    }

    .chart-header {
      min-height: 50px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 12px 14px;
      border-bottom: 1px solid var(--line);
      background: rgba(255,255,255,0.02);
    }

    .legend {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      color: var(--muted);
      font-size: 12px;
    }

    .dot {
      display: inline-block;
      width: 9px;
      height: 9px;
      border-radius: 99px;
      margin-right: 5px;
    }

    .chart-wrap {
      height: calc(100vh - 245px);
      min-height: 540px;
      position: relative;
    }

    #price-chart {
      height: 76%;
      border-bottom: 1px solid var(--line);
      position: relative;
    }

    #equity-chart {
      height: 24%;
    }

    .zone-layer {
      position: absolute;
      inset: 0;
      pointer-events: none;
      z-index: 2;
    }

    .fvg-zone {
      position: absolute;
      border: 1px solid;
      border-radius: 4px;
      min-width: 2px;
    }

    .fvg-zone.bullish {
      background: var(--green-soft);
      border-color: rgba(32, 201, 151, 0.65);
    }

    .fvg-zone.bearish {
      background: var(--red-soft);
      border-color: rgba(255, 92, 112, 0.65);
    }

    .fvg-zone.ifvg {
      background: rgba(246, 196, 83, 0.16);
      border-color: rgba(246, 196, 83, 0.78);
    }

    .side-card {
      min-height: 0;
      display: grid;
      grid-template-rows: auto auto minmax(0, 1fr);
    }

    .panel-title {
      padding: 14px;
      border-bottom: 1px solid var(--line);
      font-weight: 800;
    }

    .selected {
      padding: 14px;
      display: grid;
      gap: 10px;
      border-bottom: 1px solid var(--line);
      background: linear-gradient(180deg, rgba(94, 162, 255, 0.10), rgba(255,255,255,0.01));
    }

    .selected-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px;
    }

    .mini {
      border: 1px solid var(--line);
      background: rgba(0,0,0,0.16);
      border-radius: 8px;
      padding: 9px;
    }

    .mini span {
      display: block;
      color: var(--muted);
      font-size: 11px;
      margin-bottom: 4px;
    }

    .mini strong {
      font-size: 14px;
    }

    .list {
      overflow: auto;
      padding: 10px;
      display: grid;
      gap: 8px;
      align-content: start;
    }

    .trade-row {
      border: 1px solid var(--line);
      background: #0c1219;
      border-radius: 9px;
      padding: 10px;
      cursor: pointer;
      transition: border-color 120ms ease, background 120ms ease;
    }

    .trade-row:hover, .trade-row.selected-row {
      border-color: var(--blue);
      background: #111b26;
    }

    .trade-top {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 7px;
      font-weight: 800;
    }

    .pill {
      border-radius: 999px;
      padding: 3px 8px;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }

    .pill.long {
      background: rgba(32, 201, 151, 0.15);
      color: #a7f3d0;
    }

    .pill.short {
      background: rgba(255, 92, 112, 0.15);
      color: #fecdd3;
    }

    .muted { color: var(--muted); }

    .trade-meta {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 6px;
      font-size: 12px;
      color: var(--muted);
    }

    .load-error {
      position: absolute;
      inset: 0;
      display: none;
      place-items: center;
      padding: 24px;
      text-align: center;
      color: var(--muted);
      background: rgba(11, 15, 20, 0.94);
      z-index: 5;
    }

    @media (max-width: 1180px) {
      .stats { grid-template-columns: repeat(4, 1fr); }
      .workspace { grid-template-columns: 1fr; }
      .chart-wrap { height: 660px; }
    }

    @media (max-width: 720px) {
      .shell { padding: 10px; }
      .topbar { align-items: flex-start; flex-direction: column; }
      .stats { grid-template-columns: repeat(2, 1fr); }
      .chart-wrap { height: 620px; min-height: 520px; }
    }
  </style>
</head>
<body>
  <main class="shell">
    <section class="topbar">
      <div class="brand">
        <div class="logo">FVG</div>
        <div>
          <h1 id="headline">FVG Dashboard</h1>
          <div class="subtitle">TradingView-style backtest review with zones, long/short fills, SL and TP.</div>
        </div>
      </div>
      <div class="actions">
        <button class="filter active" data-filter="all">All</button>
        <button class="filter" data-filter="long">Long</button>
        <button class="filter" data-filter="short">Short</button>
        <button class="filter" data-filter="ifvg">IFVG</button>
        <button id="fit">Fit Chart</button>
      </div>
    </section>

    <section class="stats" id="stats"></section>

    <section class="workspace">
      <section class="chart-card">
        <div class="chart-header">
          <div class="legend">
            <span><i class="dot" style="background: var(--green)"></i>Bullish FVG / Long</span>
            <span><i class="dot" style="background: var(--red)"></i>Bearish FVG / Short</span>
            <span><i class="dot" style="background: var(--amber)"></i>IFVG</span>
            <span><i class="dot" style="background: var(--blue)"></i>Entry line</span>
          </div>
          <div class="muted" id="range-label"></div>
        </div>
        <div class="chart-wrap">
          <div id="price-chart">
            <div class="zone-layer" id="zone-layer"></div>
          </div>
          <div id="equity-chart"></div>
          <div class="load-error" id="load-error">
            TradingView chart library could not load. Check internet access for the CDN script.
          </div>
        </div>
      </section>

      <aside class="side-card">
        <div class="panel-title">Trade Review</div>
        <div class="selected" id="selected-trade"></div>
        <div class="list" id="trade-list"></div>
      </aside>
    </section>
  </main>

  <script>
    const report = __REPORT_PAYLOAD__;
    const money = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });
    const pct = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });
    let priceChart;
    let equityChart;
    let candleSeries;
    let volumeSeries;
    let equitySeries;
    let currentFilter = "all";
    let selectedTradeIndex = null;
    let selectedPriceLines = [];

    window.addEventListener("load", () => {
      if (!window.LightweightCharts) {
        document.getElementById("load-error").style.display = "grid";
        return;
      }

      document.getElementById("headline").textContent = `${report.symbol} FVG Dashboard`;
      renderStats();
      createCharts();
      renderTradeList();
      selectTrade(0);
      bindControls();
    });

    function renderStats() {
      const stats = report.stats;
      const items = [
        ["Return", `${fmt(stats.returnPct)}%`, stats.returnPct >= 0 ? "positive" : "negative"],
        ["Buy & Hold", `${fmt(stats.buyHoldPct)}%`, stats.buyHoldPct >= 0 ? "positive" : "negative"],
        ["Win Rate", `${fmt(stats.winRatePct)}%`, ""],
        ["Trades", String(stats.trades), ""],
        ["Max DD", `${fmt(stats.maxDrawdownPct)}%`, "negative"],
        ["Profit Factor", fmt(stats.profitFactor), ""],
        ["Sharpe", fmt(stats.sharpe), ""],
        ["Final Equity", `$${money.format(stats.equityFinal || 0)}`, ""],
      ];
      document.getElementById("stats").innerHTML = items.map(([label, value, className]) => `
        <div class="stat">
          <div class="label">${label}</div>
          <div class="value ${className}">${value}</div>
        </div>
      `).join("");
    }

    function createCharts() {
      const priceEl = document.getElementById("price-chart");
      const equityEl = document.getElementById("equity-chart");
      const baseOptions = {
        layout: {
          background: { type: LightweightCharts.ColorType.Solid, color: "#111820" },
          textColor: "#8da1b5",
          fontFamily: "Aptos, Segoe UI, sans-serif",
        },
        grid: {
          vertLines: { color: "#1d2a36" },
          horzLines: { color: "#1d2a36" },
        },
        rightPriceScale: { borderColor: "#263746" },
        timeScale: {
          borderColor: "#263746",
          timeVisible: true,
          secondsVisible: false,
        },
        crosshair: {
          mode: LightweightCharts.CrosshairMode.Normal,
          vertLine: { color: "#5ea2ff", labelBackgroundColor: "#243241" },
          horzLine: { color: "#5ea2ff", labelBackgroundColor: "#243241" },
        },
      };

      priceChart = LightweightCharts.createChart(priceEl, baseOptions);
      candleSeries = priceChart.addCandlestickSeries({
        upColor: "#20c997",
        downColor: "#ff5c70",
        borderUpColor: "#20c997",
        borderDownColor: "#ff5c70",
        wickUpColor: "#8ff3d7",
        wickDownColor: "#ff9aa8",
      });
      candleSeries.setData(report.market.map(row => ({
        time: row.time,
        open: row.open,
        high: row.high,
        low: row.low,
        close: row.close,
      })));

      volumeSeries = priceChart.addHistogramSeries({
        priceScaleId: "volume",
        priceFormat: { type: "volume" },
      });
      volumeSeries.setData(report.market.map(row => ({
        time: row.time,
        value: row.volume,
        color: row.close >= row.open ? "rgba(32, 201, 151, 0.35)" : "rgba(255, 92, 112, 0.35)",
      })));
      volumeSeries.priceScale().applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });

      candleSeries.setMarkers(buildMarkers(report.trades, report.setups));

      equityChart = LightweightCharts.createChart(equityEl, {
        ...baseOptions,
        rightPriceScale: { borderColor: "#263746", scaleMargins: { top: 0.16, bottom: 0.18 } },
      });
      equitySeries = equityChart.addAreaSeries({
        lineColor: "#5ea2ff",
        topColor: "rgba(94, 162, 255, 0.35)",
        bottomColor: "rgba(94, 162, 255, 0.03)",
        priceFormat: { type: "price", precision: 0, minMove: 1 },
      });
      equitySeries.setData(report.equity);

      priceChart.timeScale().subscribeVisibleTimeRangeChange(syncZoneLayer);
      priceChart.timeScale().subscribeVisibleLogicalRangeChange(range => {
        if (range) equityChart.timeScale().setVisibleLogicalRange(range);
        syncZoneLayer();
      });
      equityChart.timeScale().subscribeVisibleLogicalRangeChange(range => {
        if (range) priceChart.timeScale().setVisibleLogicalRange(range);
      });
      window.addEventListener("resize", resizeCharts);
      resizeCharts();
      priceChart.timeScale().fitContent();
      equityChart.timeScale().fitContent();
      syncZoneLayer();
    }

    function buildMarkers(trades, setups) {
      const signalMarkers = setups.map(setup => ({
        time: setup.signalTime,
        position: setup.side === "long" ? "belowBar" : "aboveBar",
        color: setup.case === "ifvg" ? "#f6c453" : setup.side === "long" ? "#20c997" : "#ff5c70",
        shape: setup.side === "long" ? "arrowUp" : "arrowDown",
        text: setup.case === "ifvg" ? "IFVG" : setup.side.toUpperCase(),
        size: 1,
      }));
      const tradeMarkers = trades.flatMap((trade, index) => [
        {
          time: trade.entryTime,
          position: trade.side === "long" ? "belowBar" : "aboveBar",
          color: trade.side === "long" ? "#38e7b7" : "#ff7586",
          shape: trade.side === "long" ? "arrowUp" : "arrowDown",
          text: `#${index + 1}`,
          size: 1,
        },
        {
          time: trade.exitTime,
          position: trade.pnl >= 0 ? "aboveBar" : "belowBar",
          color: trade.pnl >= 0 ? "#20c997" : "#ff5c70",
          shape: "circle",
          text: trade.pnl >= 0 ? "TP/Exit" : "SL/Exit",
          size: 1,
        },
      ]);
      return [...signalMarkers, ...tradeMarkers].sort((a, b) => a.time - b.time);
    }

    function renderTradeList() {
      const list = document.getElementById("trade-list");
      const filtered = filteredTrades();
      if (filtered.length === 0) {
        list.innerHTML = `<div class="muted">No trades for this filter.</div>`;
        return;
      }
      list.innerHTML = filtered.map(({ trade, index }) => `
        <div class="trade-row ${index === selectedTradeIndex ? "selected-row" : ""}" data-index="${index}">
          <div class="trade-top">
            <span><span class="pill ${trade.side}">${trade.side}</span> ${trade.tag}</span>
            <span class="${trade.pnl >= 0 ? "positive" : "negative"}">${trade.pnl >= 0 ? "+" : ""}$${fmt(trade.pnl)}</span>
          </div>
          <div class="trade-meta">
            <span>Entry ${fmt(trade.entryPrice)}</span>
            <span>SL ${fmt(trade.stopLoss)}</span>
            <span>TP ${fmt(trade.takeProfit)}</span>
          </div>
        </div>
      `).join("");

      list.querySelectorAll(".trade-row").forEach(row => {
        row.addEventListener("click", () => selectTrade(Number(row.dataset.index)));
      });
    }

    function selectTrade(index) {
      if (!report.trades[index]) return;
      selectedTradeIndex = index;
      const trade = report.trades[index];
      renderSelectedTrade(trade, index);
      renderTradeList();
      drawSelectedTrade(trade);
      priceChart.timeScale().setVisibleRange({
        from: trade.entryTime - 86400 * 10,
        to: trade.exitTime + 86400 * 10,
      });
      equityChart.timeScale().setVisibleRange({
        from: trade.entryTime - 86400 * 10,
        to: trade.exitTime + 86400 * 10,
      });
    }

    function renderSelectedTrade(trade, index) {
      const selected = document.getElementById("selected-trade");
      selected.innerHTML = `
        <div class="trade-top">
          <span><span class="pill ${trade.side}">${trade.side}</span> Trade #${index + 1}</span>
          <span class="${trade.pnl >= 0 ? "positive" : "negative"}">${trade.pnl >= 0 ? "+" : ""}$${fmt(trade.pnl)}</span>
        </div>
        <div class="muted">${formatTime(trade.entryTime)} to ${formatTime(trade.exitTime)}</div>
        <div class="selected-grid">
          <div class="mini"><span>Entry</span><strong>${fmt(trade.entryPrice)}</strong></div>
          <div class="mini"><span>Exit</span><strong>${fmt(trade.exitPrice)}</strong></div>
          <div class="mini"><span>Stop Loss</span><strong class="negative">${fmt(trade.stopLoss)}</strong></div>
          <div class="mini"><span>Take Profit</span><strong class="positive">${fmt(trade.takeProfit)}</strong></div>
          <div class="mini"><span>Return</span><strong>${fmt((trade.returnPct || 0) * 100)}%</strong></div>
          <div class="mini"><span>Duration</span><strong>${trade.duration}</strong></div>
        </div>
      `;
    }

    function drawSelectedTrade(trade) {
      selectedPriceLines.forEach(line => candleSeries.removePriceLine(line));
      selectedPriceLines = [];
      const lines = [
        [trade.entryPrice, "#5ea2ff", "Entry"],
        [trade.stopLoss, "#ff5c70", "SL"],
        [trade.takeProfit, "#20c997", "TP"],
      ];
      lines.forEach(([price, color, title]) => {
        if (price === null || Number.isNaN(Number(price))) return;
        selectedPriceLines.push(candleSeries.createPriceLine({
          price,
          color,
          lineWidth: 2,
          lineStyle: LightweightCharts.LineStyle.Dashed,
          axisLabelVisible: true,
          title,
        }));
      });
    }

    function syncZoneLayer() {
      if (!priceChart || !candleSeries) return;
      const layer = document.getElementById("zone-layer");
      layer.innerHTML = "";

      const priceBox = document.getElementById("price-chart").getBoundingClientRect();
      report.setups.forEach(setup => {
        if (!setupMatchesFilter(setup)) return;
        const x0 = priceChart.timeScale().timeToCoordinate(setup.createdTime);
        const x1 = priceChart.timeScale().timeToCoordinate(setup.signalTime);
        const yHigh = candleSeries.priceToCoordinate(setup.zoneHigh);
        const yLow = candleSeries.priceToCoordinate(setup.zoneLow);
        if ([x0, x1, yHigh, yLow].some(value => value === null)) return;

        const node = document.createElement("div");
        node.className = `fvg-zone ${setup.case === "ifvg" ? "ifvg" : setup.sourceDirection}`;
        node.title = `${setup.case} ${setup.side} ${fmt(setup.zoneLow)}-${fmt(setup.zoneHigh)}`;
        node.style.left = `${Math.min(x0, x1)}px`;
        node.style.width = `${Math.max(4, Math.abs(x1 - x0))}px`;
        node.style.top = `${Math.min(yHigh, yLow)}px`;
        node.style.height = `${Math.max(4, Math.abs(yLow - yHigh))}px`;
        if (Number(node.style.left.replace("px", "")) > priceBox.width) return;
        layer.appendChild(node);
      });
    }

    function bindControls() {
      document.querySelectorAll(".filter").forEach(button => {
        button.addEventListener("click", () => {
          currentFilter = button.dataset.filter;
          document.querySelectorAll(".filter").forEach(item => item.classList.remove("active"));
          button.classList.add("active");
          renderTradeList();
          syncZoneLayer();
        });
      });
      document.getElementById("fit").addEventListener("click", () => {
        priceChart.timeScale().fitContent();
        equityChart.timeScale().fitContent();
        syncZoneLayer();
      });
    }

    function filteredTrades() {
      return report.trades
        .map((trade, index) => ({ trade, index }))
        .filter(({ trade }) => {
          if (currentFilter === "all") return true;
          if (currentFilter === "ifvg") return trade.tag.includes("ifvg");
          return trade.side === currentFilter;
        });
    }

    function setupMatchesFilter(setup) {
      if (currentFilter === "all") return true;
      if (currentFilter === "ifvg") return setup.case === "ifvg";
      return setup.side === currentFilter;
    }

    function resizeCharts() {
      const priceEl = document.getElementById("price-chart");
      const equityEl = document.getElementById("equity-chart");
      priceChart.applyOptions({ width: priceEl.clientWidth, height: priceEl.clientHeight });
      equityChart.applyOptions({ width: equityEl.clientWidth, height: equityEl.clientHeight });
      syncZoneLayer();
    }

    function fmt(value) {
      if (value === null || value === undefined || Number.isNaN(Number(value))) return "-";
      return money.format(Number(value));
    }

    function formatTime(seconds) {
      return new Date(seconds * 1000).toISOString().slice(0, 10);
    }
  </script>
</body>
</html>
"""

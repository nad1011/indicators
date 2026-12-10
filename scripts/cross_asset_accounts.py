"""Mandatory fixed manager and asset economics; saved paths expose actual breaches."""

import gzip
import hashlib
import json
import sys
import ast
import inspect
from bisect import bisect_left, bisect_right
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

from cross_asset_strategy_catalog import digest, normalized_manager
from indicators import fixed_structure_account, h1_m5_management, minute_pullback_account, research_search
from indicators.domain import canonical_json, stable_id
from indicators.h1_m5_management import target
from indicators.h1_m5_margin_audit import correct
from indicators.monthly_reset import month_windows
from indicators.research import Costs
from indicators.structure_campaign import StructureCampaignLedger
from run_btcusd_az03_transfer import btc_financing_points
from run_xauusd_az03_transfer import aggregate, csv_rows, month_view

_STREAM_HASHES = {}


def stream_digest(stream):
    key = id(stream)
    if key not in _STREAM_HASHES:
        _STREAM_HASHES[key] = (stream, hashlib.sha256(canonical_json(stream).encode()).hexdigest())
    assert _STREAM_HASHES[key][0] is stream
    return _STREAM_HASHES[key][1]

def save_checkpoint(path, saved):
    path = Path(path)
    temporary = path.with_suffix('.pending.gz')
    with gzip.open(temporary, 'wt', encoding='utf-8') as stream:
        stream.write(canonical_json(saved))
    temporary.replace(path)
    path.with_suffix('.sha256').write_text(digest(path), encoding='utf-8')


def load_checkpoint(path, binding):
    path = Path(path)
    manifest = path.with_suffix('.sha256')
    if not manifest.exists() or manifest.read_text() != digest(path):
        raise ValueError('checkpoint content digest mismatch')
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        saved = json.load(stream)
    if saved['binding_sha256'] != binding:
        raise ValueError('checkpoint binding mismatch')
    return saved


@contextmanager
def financing_scope(asset):
    originals = []
    if asset == 'btcusd':
        for name, module in list(sys.modules.items()):
            if name.startswith('indicators.') and hasattr(module, 'financing_points'):
                originals.append((module, module.financing_points))
                module.financing_points = btc_financing_points
    try:
        yield
    finally:
        for module, original in originals:
            module.financing_points = original


def prepare_campaign(setup, bars, spec, events, buffer=.05):
    details = dict(setup.details)
    changes = []
    if 'campaign_evidence' not in details:
        # Standard opposing IFVG/OB exposes its original extrema, with no SL widening.
        from indicators.new_zone_structure import annotate
        try:
            if setup.fvg_time is None and details.get('source_kind') != 'order_block':
                raise ValueError('source is not opposing IFVG or displaced OB')
            setup = annotate(setup, bars, spec)
            details = dict(setup.details)
            changes.append('source formation regional lock added')
        except (KeyError, ValueError):
            region = details['stop_regions']['regional']
            formed = setup.fvg_time or setup.sweep_time or setup.inversion_time
            if formed > setup.inversion_time:
                raise ValueError('future source evidence')
            identity = details.get('parent_setup_id', setup.setup_id)
            details['campaign_evidence'] = dict(id=stable_id('legacy-source-lock-v1', identity), known_at=formed)
            i = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
            event = events[i] if i >= 0 else None
            details['m5_structure'] = event if event and event['direction'] == setup.direction else None
            details['campaign_region'] = region.copy()
            details['campaign_policy'] = 'legacy_source_lock_with_actual_confirmed_pivots'
            changes.append('legacy source lock added; only actual pivot structure unlocks')
    rule = details.get('execution_rule')
    cash = rule.get('cash_only', False) if isinstance(rule, dict) else getattr(rule, 'cash_only', False)
    if rule is None or not (isinstance(rule, dict) and 'cash_only' in rule or hasattr(rule, 'cash_only')):
        details['original_execution_rule'] = rule
        details['execution_rule'] = dict(cash_only=bool(cash))
    details.setdefault('region_buffer_atr', buffer)
    assert details['region_buffer_atr'] >= 0
    return replace(setup, details=details), changes


def native_margin(live, lots, sign, bar, spec, rate):
    spread = bar.spread * spec.point
    return (sum(s['lots'] * (bar.open + (spread if s['sign'] == 1 else 0)) for s in live)
            + lots * (bar.open + (spread if sign == 1 else 0))) * spec.money_per_point * rate


def native_simulator(module):
    """Exactly one audited admission expression changes; original files remain frozen."""
    tree = ast.parse(inspect.getsource(module.simulate))
    count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'margin' for t in node.targets):
            if ast.unparse(node.value) == "(sum((s['lots'] for s in live)) + lots) * bar.open * money * margin_rate":
                node.value = ast.parse('native_margin(live, lots, state["sign"], bar, spec, margin_rate)', mode='eval').body
                count += 1
    assert count == 1, 'native margin adapter must change exactly one original admission expression'
    ns = dict(vars(module)) | dict(native_margin=native_margin)
    exec(compile(ast.fix_missing_locations(tree), module.__file__ + ':native-margin', 'exec'), ns)
    return ns['simulate']


def verify(result, view, spec, margin_rate):
    trades = result['trades']
    assert abs(10000 + sum(t.get('pnl_money', 0) for t in trades) - result['balance']) < 1e-6
    ledger = StructureCampaignLedger()
    violations = 0
    for t in sorted(trades, key=lambda t: t['entry_time']):
        live = [p for p in trades if p['entry_time'] < t['entry_time'] and
                (p['exit_time'] is None or p['exit_time'] > t['entry_time'])]
        violations += bool(ledger.check(t['setup']))
        violations += bool(ledger.check_live(t['setup'], live))
        ledger.consume(t['setup'], entered_at=t['entry_time'])
        assert abs(t['entry_risk_budget_money'] - .01 * t['entry_equity']) < 1e-7
        assert t['planned_risk_money'] <= t['entry_risk_budget_money'] + 1e-7
        region = t['stop_region']
        assert t['sign'] * (t['initial_stop'] - (region['low'] if t['sign'] == 1 else region['high'])) < 0
        assert t['initial_target'] == target(t['entry_price'], t['initial_stop'], 2.25, spec.tick_size, t['sign'])
        assert t['active_target'] == t['initial_target'] and not t['partial_fills']
        for update in t['management_updates']:
            assert update['kind'] == 'breakeven_stop'
            assert update['evidence']['liquidity_rejection']
    floor, margin, entry_margin = [], [], []
    by_open = {b.open_time: b for b in view.bars}
    for trade in trades:
        bar = by_open.get(trade['entry_time'])
        if bar is None:
            raise ValueError('missing actual entry quote')
        live = [t for t in trades if t['entry_time'] < trade['entry_time'] and
                (t['exit_time'] is None or t['exit_time'] > trade['entry_time'])]
        required = native_margin(live, trade['lots'], trade['sign'], bar, spec, margin_rate)
        if required > trade['entry_equity'] + 1e-8:
            entry_margin.append(dict(time=trade['entry_time'], required=required, equity=trade['entry_equity']))
    for row in result['equity_book']:
        if row['equity'] < 9000 - 1e-8:
            floor.append(row)
        if row.get('kind') == 'open_gap_exit':
            continue
        i = view.by_close.get(row['time'])
        if i is None:
            continue
        bar = view.bars[i]
        live = [t for t in trades if t['entry_time'] < row['time'] and
                (t['exit_time'] is None or t['exit_time'] > row['time'])]
        required = sum(t['lots'] * (bar.close + (bar.spread * spec.point if t['sign'] == 1 else 0))
                       for t in live) * spec.money_per_point * margin_rate
        if required > row['equity'] + 1e-8:
            margin.append(dict(time=row['time'], required=required, equity=row['equity']))
    return dict(region_violations=violations, observed_floor=floor, actual_close_margin=margin,
                actual_entry_margin=entry_margin)


def run_profile(asset, source_id, setups, series, spec, quality, start, end, destination,
                config=None, minutes=None, minute_mode=None, input_binding=None):
    destination = Path(destination)
    if not input_binding or not input_binding.get('quality_sha256'):
        raise ValueError('hash-bound asset bars and retained quality required')
    config = config or {}
    manager, modifications = normalized_manager(config)
    buffer = manager.pop('region_buffer_atr')
    rate = .5 if asset == 'btcusd' else .04
    costs = Costs(asset + '_native_historical_spread', use_historical_spread=True)
    snapshot = Path(f'reports/{asset}/az03-validation-20261013/contract-snapshot.json')
    calibration = json.loads(snapshot.read_text())['calibration']
    swap = dict(long=calibration['long_points_per_day'], short=calibration['short_points_per_day'],
                triple_weekday=calibration['triple_weekday'])
    binding = dict(source=source_id, source_sha256=hashlib.sha256(canonical_json(setups).encode()).hexdigest(),
                   manager=manager, modifications=modifications, margin_rate=rate, costs=costs,
                   swap=swap, contract_sha256=digest(snapshot), start=start, end=end,
                   minute_mode=minute_mode, version='cross-asset-v1', input_binding=input_binding,
                   symbol_spec=spec, bar_stream_sha256=stream_digest(series.bars),
                   m1_stream_sha256=stream_digest(minutes) if minute_mode else None,
                   implementation={str(p): digest(p) for p in [Path(__file__),
                       Path('scripts/cross_asset_strategy_catalog.py'),
                       Path('scripts/run_btcusd_az03_transfer.py'),
                       Path('scripts/run_xauusd_az03_transfer.py'),
                       *Path('src/indicators').glob('*.py')]})
    declaration = destination / 'declaration.json'
    destination.mkdir(parents=True, exist_ok=True)
    if declaration.exists():
        assert declaration.read_text() == canonical_json(binding), 'financial declaration changed'
    else:
        declaration.write_text(canonical_json(binding), encoding='utf-8')
    months, public, daily, decisions = [], [], [], []
    destination.joinpath('cycles').mkdir(exist_ok=True)
    with financing_scope(asset):
        account = native_simulator(minute_pullback_account if minute_mode else fixed_structure_account)
        for window in month_windows(start, end):
            path = destination / 'cycles' / (window['month'] + '.json.gz')
            view = month_view(series, window)
            audit_view = view
            if minute_mode:
                from types import SimpleNamespace
                left = bisect_left(minutes, window['start'], key=lambda b: b.open_time)
                right = bisect_left(minutes, window['end'], key=lambda b: b.open_time)
                audit_view = SimpleNamespace(bars=minutes[left:right],
                    by_close={b.close_time: i for i, b in enumerate(minutes[left:right])})
            if path.exists():
                saved = load_checkpoint(path, digest(declaration))
                from run_h1_m5_daily_three_search import restore
                from indicators.domain import Setup
                result = restore(saved['result'])
                for trade in result['trades']:
                    trade['setup'] = Setup(**trade['setup'])
                current = verify(result, audit_view, spec, rate)
                assert canonical_json(current) == canonical_json(saved['audit']), 'checkpoint audit mismatch'
                assert saved['monthly']['entries'] == len(result['trades']) == len(saved['trades'])
                assert saved['monthly']['net_account_r'] == (result['equity'] - 10000)/100
                assert saved['monthly']['ending_equity'] == result['equity']
                for raw, public_trade in zip(result['trades'], saved['trades'], strict=True):
                    assert raw['setup'].setup_id == public_trade['setup_id']
                    assert canonical_json(raw['entry_time']) == canonical_json(public_trade['entry_time'])
                    assert raw.get('pnl_money') == public_trade['pnl_money']
                months.append(saved['monthly'])
                public.extend(saved['trades'])
                daily.extend(saved['daily'])
                decisions.extend(saved['decisions'])
                continue
            selected = [s for s in setups if window['start'] <= s.inversion_time < window['end']]
            if minute_mode:
                left = bisect_left(minutes, window['start'], key=lambda b: b.open_time)
                right = bisect_left(minutes, window['end'], key=lambda b: b.open_time)
                result = account(selected, minutes[left:right], view, spec, costs,
                    swap, campaign=True, mode=minute_mode, maximum_positions=manager['maximum_positions'],
                    start=window['start'], end=window['end'], margin_rate=rate)
            else:
                result = account(selected, view, spec, costs, swap,
                    campaign=True, start=window['start'], end=window['end'], margin_rate=rate, **manager)
            result = correct(result, audit_view, spec, margin_rate=rate)
            audit = verify(result, audit_view, spec, rate)
            pt = []
            for t in result['trades']:
                exposure = quality.exposure(t['setup'], t['entry_time'], t['exit_time'] or window['end'])
                t['minute_quality'] = exposure
                pt.append(dict(month=window['month'], partial_month=window['partial_month'],
                    setup_id=t['setup'].setup_id, source_family=t['setup'].details.get('source_family', 'legacy'),
                    entry_time=t['entry_time'], entry=t['entry_price'], initial_stop=t['initial_stop'],
                    target=t['initial_target'], lots=t['lots'], direction=t['setup'].direction,
                    exit_time=t['exit_time'], exit_reason=t['exit_reason'], pnl_money=t.get('pnl_money'),
                    risk_budget_money=t['entry_risk_budget_money'], planned_risk_money=t['planned_risk_money'],
                    setup_quality_flags=exposure['setup_m5_flags'] + exposure['setup_h1_flags'],
                    holding_quality_flags=exposure['holding_m5_flags']))
            month = dict(month=window['month'], partial_month=window['partial_month'], entries=len(pt),
                net_account_r=(result['equity'] - 10000)/100, ending_equity=result['equity'],
                observed_weekdays=len(result['daily_counts']), zero_entry_days=sum(v == 0 for v in result['daily_counts'].values()),
                unresolved_positions=result['unresolved_open_positions'],
                floor_bound_breach=result['minimum_equity_bound'] < 9000 - 1e-8,
                observed_floor_breach=bool(audit['observed_floor']), actual_close_margin_bars=len(audit['actual_close_margin']),
                conservative_margin_bars=result['margin_breach_bars'], risk_violations=result['risk_budget_violations'],
                region_violations=audit['region_violations'], actual_entry_margin_failures=len(audit['actual_entry_margin']))
            pd = [dict(month=window['month'], partial_month=window['partial_month'], date=day, entries=n)
                  for day, n in result['daily_counts'].items()]
            dd = [d | dict(month=window['month'], partial_month=window['partial_month']) for d in result['entry_decisions']]
            saved = dict(window=window, result=result, audit=audit, monthly=month, trades=pt, daily=pd,
                         decisions=dd, binding_sha256=digest(declaration))
            save_checkpoint(path, saved)
            months.append(month); public.extend(pt); daily.extend(pd); decisions.extend(dd)
            print(f'{asset} {source_id} {window["month"]}: {len(pt)} entries {month["net_account_r"]:.3f}R', flush=True)
    summary = aggregate(months, public)
    summary.update(source_id=source_id, partial_months=[m for m in months if m['partial_month']],
                   source_count=len(setups), manager_modifications=modifications,
                   quality_setup_exposed_trades=sum(t['setup_quality_flags'] > 0 for t in public if not t['partial_month']),
                   quality_holding_exposed_trades=sum(t['holding_quality_flags'] > 0 for t in public if not t['partial_month']))
    summary['actual_entry_margin_failures'] = sum(m['actual_entry_margin_failures'] for m in months if not m['partial_month'])
    for name, rows in [('monthly', months), ('trades', public), ('daily', daily), ('decisions', decisions)]:
        csv_rows(destination / (name + '.csv'), rows)
    (destination / 'summary.json').write_text(canonical_json(summary), encoding='utf-8')
    return summary

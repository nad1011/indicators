"""Reconstruct old scanners; never load archived NAS prices or geometry."""

import ast
import importlib
from copy import deepcopy
from dataclasses import fields, replace
from pathlib import Path
from types import FunctionType

from indicators.domain import canonical_json, stable_id
from indicators.h1_session_continuity import SignalRule
from indicators.regional_stop import RegionalRule, transform
from indicators.research import Costs
from indicators.research_search import CandleSeries
from cross_asset_strategy_catalog import digest

GENERATOR_SHA256 = digest(__file__)


def archived_configurations(name):
    import json
    family = name.removeprefix('run_').replace('_', '-')
    return json.loads(Path('reports/nas100', family, 'declaration.json').read_text())['configurations']


def old_source_phase(source):
    tree = ast.parse(source)
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    active, nodes, changes = False, [], []
    for node in main.body:
        text = ast.unparse(node)
        if isinstance(node, ast.Assign) and 'bars' in text.split('=')[0] and (
            'load(DATABASE)' in text or 'load_recent()' in text
        ):
            active = True
            changes.append(dict(line=node.lineno, reason='new asset bars injected'))
            continue
        if not active:
            continue
        if text.startswith(('groups', 'observed_days', 'rows =', 'for cfg in configs:')):
            break
        if text.startswith(('series.bars =', 'original.bars =')):
            changes.append(dict(line=node.lineno, reason='remove NAS spread floor; native spread'))
            continue
        if isinstance(node, ast.With) and 'gzip.open(SOURCE' in text:
            changes.append(dict(line=node.lineno, reason='regenerated base source injected'))
            continue
        if text.startswith('shutil.copyfile') or text.startswith('control_path ='):
            changes.append(dict(line=node.lineno, reason='no archived output/source copy'))
            continue
        class RewriteFrozenCopies(ast.NodeTransformer):
            def visit_Expr(self, value):
                if ast.unparse(value).startswith('shutil.copyfile(FROZEN'):
                    changes.append(dict(line=value.lineno, reason='write regenerated scanned source instead of NAS frozen copy'))
                    return ast.parse("with gzip.open(path, 'wt', encoding='utf-8') as stream:\n    stream.write(canonical_json(scanned))").body[0]
                return self.generic_visit(value)
        node = RewriteFrozenCopies().visit(node)
        text = ast.unparse(node)
        if 'reports/nas100' in text or 'simulate(' in text or any(
            isinstance(n, ast.Name) and n.id in {'FROZEN', 'PRIOR', 'DATABASE', 'SOURCE', 'frozen_manifest'}
            for n in ast.walk(node)
        ):
            raise ValueError('unexpected archived source read or account call')
        nodes.append(node)
    return ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), changes


class OlderSources:
    def __init__(self, bars, h1, spec, start, end, out):
        self.bars, self.h1, self.spec = bars, h1, spec
        self.start, self.end, self.out = start, end, Path(out)
        self.memo = {}
        self.exclusions = []

    def base(self):
        if 'base' not in self.memo:
            from indicators.h1_session_continuity import scan
            self.memo['base'] = scan(self.bars, self.h1, self.spec, SignalRule(
                h1_pivot_width=1, h1_hours=24, zone_bars=30, sweep_bars=12,
                sweep_required=False, entry_mode='inversion'))
        return self.memo['base']

    def contexts(self, model):
        if model not in self.memo:
            if model == 'swing':
                self.memo[model] = self.base()['context_events']
            elif model == 'delivery':
                from indicators.h1_cisd_context import timeline
                self.memo[model] = timeline(self.h1, self.spec)['context_events']
            elif model == 'continuity':
                from indicators.h1_fvg_continuity import timeline
                self.memo[model] = timeline(self.h1, self.spec)['context_events']
            else:
                from indicators.h1_fvg_delivery import DeliveryRule, timeline
                self.memo[model] = timeline(self.h1, self.spec, DeliveryRule(
                    'respected' if model == 'reset' else model))['context_events']
        return self.memo[model]

    def regional(self, parents, priority=None):
        result, denied = [], []
        for parent in parents:
            if not self.start <= parent.inversion_time < self.end:
                continue
            try:
                child = transform(parent, self.bars, self.spec, RegionalRule('union', 6, .05))
                if priority:
                    child = replace(child, details=child.details | dict(execution_priority=priority(parent)))
                result.append(child)
            except ValueError as exc:
                denied.append(dict(id=parent.setup_id, reason=str(exc)))
        self.exclusions.extend(denied)
        return result

    def continuity(self):
        if 'continuity_streams' not in self.memo:
            from indicators.ob_pdh_ifvg import merge_sources, order_block_source, previous_day_levels, regionalize
            from indicators.ob_pdh_ifvg_scan import scan
            daily = previous_day_levels(self.bars)['levels']
            streams = {}
            for model in ('reset', 'continuity'):
                contexts = self.contexts(model)
                ifvg = scan(self.bars, contexts, self.spec, SignalRule(
                    h1_hours=24, zone_bars=30, sweep_required=True, entry_mode='inversion'), daily)['setups']
                ob = order_block_source(self.bars, contexts, self.spec, daily)['setups']
                for kind, parents in dict(ifvg_external=ifvg, ob_external=ob,
                                          combined=merge_sources(ifvg, ob)).items():
                    selected = []
                    for parent in parents:
                        if self.start <= parent.inversion_time < self.end:
                            try:
                                if kind == 'ifvg_external' or kind == 'combined' and parent.details.get('source_kind') != 'order_block':
                                    parent = replace(parent, details=parent.details | dict(ifvg_signal_rule=SignalRule(
                                        h1_hours=24, zone_bars=30, sweep_required=True, entry_mode='inversion')))
                                selected.append(regionalize(parent, self.bars, self.spec))
                            except ValueError as exc:
                                self.exclusions.append(dict(id=parent.setup_id, reason=str(exc), source=model + '_' + kind))
                    streams[model + '_' + kind] = selected
            self.memo['continuity_streams'] = streams
        return self.memo['continuity_streams']

    def explicit(self, name, configs):
        """Exact reconstructed hooks for formerly frozen-only geometry loaders."""
        if name in ('run_h1_fvg_continuity_monthly', 'run_h1_continuity_execution_monthly'):
            return self.continuity()
        if name == 'run_h1_continuity_stop_region_monthly':
            from run_h1_continuity_stop_region_monthly import region_child
            result = {}
            for cfg in configs:
                key = cfg['geometry_key']
                if key not in result:
                    result[key] = [region_child(s, self.bars, self.spec, cfg['regional_mode'], cfg['buffer_atr'])
                                   for s in self.continuity()['continuity_combined']]
            return result
        if name in ('run_fvg_sweep_optional_monthly', 'run_h1_fvg_delivery_monthly', 'run_fvg_h1_zone_monthly'):
            from indicators.fvg_sweep_optional import FvgRule, scan
            result = {}
            for cfg in configs:
                key = cfg['source']
                if key in result:
                    continue
                parts = key.split('_')
                model, depth, policy = parts[:3]
                token = ('fvg', model, depth, policy)
                if token not in self.memo:
                    raw = scan(self.bars, self.contexts(model), self.spec, FvgRule(depth, policy))
                    self.memo[token] = self.regional(raw['setups'], lambda p: stable_id(
                        'fvg-sweep-optional-physical-v1', p.direction, p.fvg_time, p.inversion_time))
                selected = self.memo[token]
                if name == 'run_fvg_h1_zone_monthly':
                    from indicators.fvg_h1_zone import ZoneRule, select
                    selected = select(selected, self.h1, self.contexts(model), self.spec,
                                      ZoneRule(parts[3]))['setups']
                result[key] = selected
            return result
        if name == 'run_h1_cisd_liquidity_monthly':
            from indicators.liquidity_reclaim import ReclaimRule, scan
            result = {}
            for cfg in configs:
                key = cfg['source']
                if key in result:
                    continue
                model, level, confirmation = key.split('_')
                raw = scan(self.bars, self.contexts(model), self.spec, ReclaimRule(level, confirmation))
                def priority(p):
                    s = p.details['sweep']
                    return stable_id('h1-cisd-liquidity-physical-v1', s['level']['known_at'],
                                     s['level']['price'], s['known_at'], p.direction, p.inversion_time)
                result[key] = self.regional(raw['setups'], priority)
            return result
        if name == 'run_h1_fvg_ifvg_monthly':
            from indicators.h1_fvg_ifvg import scan
            result = {}
            for cfg in configs:
                key = cfg['source']
                if key in result:
                    continue
                model, entry, policy = key.split('_')
                rule = SignalRule(h1_hours=24, zone_bars=30, sweep_required=policy == 'required', entry_mode=entry)
                raw = scan(self.bars, self.contexts(model), self.spec, rule)
                selected = self.regional(raw['setups'], lambda p: stable_id(
                    'h1-fvg-ifvg-physical-v1', p.direction, p.fvg_time,
                    p.details.get('original_inversion_time', p.inversion_time), p.inversion_time))
                result[key] = [replace(s, details=s.details | dict(ifvg_signal_rule=rule)) for s in selected]
            return result
        if name in ('run_ob_pdh_ifvg_monthly', 'run_ob_pdh_ifvg_monthly_v2'):
            from indicators.ob_pdh_ifvg import order_block_source, previous_day_levels, merge_sources, regionalize
            from indicators.ob_pdh_ifvg_scan import scan
            result = {}
            daily = previous_day_levels(self.bars)['levels']
            for model in ('fresh', 'respected'):
                hourly = self.contexts(model)
                rule = SignalRule(h1_hours=24, zone_bars=30, sweep_required=True, entry_mode='inversion')
                pivot = scan(self.bars, hourly, self.spec, rule, ())['setups']
                external = scan(self.bars, hourly, self.spec, rule, daily)['setups']
                ob = order_block_source(self.bars, hourly, self.spec, daily)['setups']
                for key, parents in dict(ifvg_pivot=pivot, ifvg_external=external, ob_external=ob,
                                         combined=merge_sources(external, ob)).items():
                    selected = []
                    for parent in parents:
                        if self.start <= parent.inversion_time < self.end:
                            try:
                                if key.startswith('ifvg') or key == 'combined' and parent.details.get('source_kind') != 'order_block':
                                    parent = replace(parent, details=parent.details | dict(ifvg_signal_rule=rule))
                                selected.append(regionalize(parent, self.bars, self.spec))
                            except ValueError as exc:
                                self.exclusions.append(dict(id=parent.setup_id, reason=str(exc), source=model + '_' + key))
                    result[model + '_' + key] = selected
            return result
        if name in ('run_h1_continuation_fvg_monthly', 'run_final_two_rounds'):
            from indicators.ob_pdh_ifvg import previous_day_levels
            from run_h1_continuity_stop_region_monthly import region_child
            from indicators.h1_continuation_fvg import merge, regionalize
            if name == 'run_final_two_rounds':
                from indicators.h1_continuation_fvg_body import FvgRule, scan, merge, regionalize
            else:
                from indicators.h1_continuation_fvg import FvgRule, scan
            levels = previous_day_levels(self.bars)['levels']
            control = self.continuity()['continuity_combined']
            streams = dict(control=control)
            for edge in ('near', 'midpoint'):
                parents = scan(self.bars, self.contexts('continuity'), self.spec, FvgRule(edge), levels)['setups']
                selected = [s for s in parents if self.start <= s.inversion_time < self.end]
                streams['ordinary_' + edge] = selected
                streams['combined_' + edge] = merge(control, selected)
            streams['ordinary_union'] = merge(streams['ordinary_near'], streams['ordinary_midpoint'])
            result = {}
            for key, parents in streams.items():
                children = [s if s.details.get('source_kind') != 'ordinary_fvg'
                            else regionalize(s, self.bars, self.spec) for s in parents]
                children = [region_child(s, self.bars, self.spec, 'union', .25) for s in children]
                if name == 'run_final_two_rounds':
                    from run_final_two_rounds import filter_source
                    if key in ('control', 'combined_near', 'combined_midpoint'):
                        for mode in ('all', 'ny_day', 'strong_confirmation'):
                            result[key + '_' + mode] = filter_source(children, self.bars, mode)[0]
                else:
                    result[key] = children
            return result
        return None

    def generate(self, name):
        module = importlib.import_module(name)
        out = self.out / name
        out.mkdir(parents=True, exist_ok=True)
        ns = dict(vars(module))
        if hasattr(module, 'configurations'):
            configs = module.configurations()
        else:
            configs = archived_configurations(name)
        ns.update(OUT=out, START=self.start, END=self.end, bars=self.bars, h1=self.h1,
                  spec=self.spec, base=self.base(), saved=self.saved_for(name), configs=configs,
                  COSTS=[Costs(self.spec.symbol.lower() + '_native_historical_spread', use_historical_spread=True)],
                  source_hash='regenerated-native-asset', control_path=out / 'regenerated-base.json.gz')
        ns['parents'] = [s for s in ns['saved']['setups'] if self.start <= s.inversion_time < self.end]
        ns['contexts'] = ns['saved']['context_events']
        # Old main code expects deserialized setup dictionaries. A local constructor
        # accepts regenerated objects without converting clock/rule dataclasses away.
        ns['Setup'] = lambda **kwargs: importlib.import_module('indicators.domain').Setup(**kwargs)
        ns['saved'] = deepcopy(ns['saved'])
        ns['saved']['setups'] = [{f.name: getattr(s, f.name) for f in fields(s)}
                                 for s in ns['saved']['setups']]
        for key, value in list(ns.items()):
            if isinstance(value, FunctionType) and value.__module__ == module.__name__:
                ns[key] = FunctionType(value.__code__, ns, key, value.__defaults__, value.__closure__)
                ns[key].__kwdefaults__ = value.__kwdefaults__
        explicit = self.explicit(name, configs)
        if explicit is not None:
            cache = explicit
            changes = [dict(reason='explicit regenerated scanner chain replaces NAS frozen loader')]
        else:
            phase, changes = old_source_phase(Path(module.__file__).read_text())
            if 'prepare_sources' in ns:
                # A scanner-backed hook is safe only if its body does not read archived NAS files.
                prepare = next(n for n in ast.parse(Path(module.__file__).read_text()).body
                               if isinstance(n, ast.FunctionDef) and n.name == 'prepare_sources')
                if 'reports/nas100' in ast.unparse(prepare):
                    raise ValueError('explicit loader reconstruction required: ' + name)
            self.bind_frozen_scanners(name, ns)
            (out / 'source-phase.py').write_text(ast.unparse(phase), encoding='utf-8')
            exec(compile(phase, str(out / 'source-phase.py'), 'exec'), ns)
            cache = ns['cache']
        return cache, configs, changes

    def saved_for(self, name):
        if name in ('run_liquidity_reclaim_monthly', 'run_fvg_continuation_monthly'):
            from indicators.h1_session_continuity import structure_timeline
            contexts = structure_timeline(self.h1, self.spec, pivot_width=1)
            if name == 'run_fvg_continuation_monthly':
                from indicators.ict_sweep_fvg import PatternRule, scan
                result = scan(self.bars, contexts, self.spec, PatternRule('range', 'all'))
            else:
                from indicators.fvg_continuation import ContinuationRule, scan
                result = scan(self.bars, contexts, self.spec,
                              ContinuationRule(sweep_timing='before_formation', entry_depth='near'))
            return result | dict(context_events=contexts)
        return self.base()

    def bind_frozen_scanners(self, name, ns):
        if 'frozen_source' not in ns:
            return
        from indicators.breaker import BreakerRule, scan as breaker_scan
        from indicators.breaker_confirmation import ConfirmationRule, scan as confirmation_scan
        from indicators.breaker_execution_priority import prioritize
        def frozen(key):
            if key == 'h1extreme_1_reclaim':
                from indicators.h1_extreme_reclaim import ExtremeRule, scan as extreme_scan
                return extreme_scan(self.bars, self.h1, self.base()['context_events'], self.spec,
                                    ExtremeRule(1, 'reclaim'))
            if key.startswith('breakerconfirm_'):
                timing, body = key.removeprefix('breakerconfirm_').rsplit('_', 1)
                raw = confirmation_scan(self.bars, self.base()['context_events'], self.spec,
                                        ConfirmationRule(timing, float(body)))
            elif key == 'breaker_near':
                raw = breaker_scan(self.bars, self.base()['context_events'], self.spec, BreakerRule('near'))
            else:
                raise ValueError('unknown frozen source key: ' + key)
            if name != 'run_breaker_confirmation_monthly':
                raw = raw | dict(setups=[prioritize(s) for s in raw['setups']])
            return raw
        ns['frozen_source'] = frozen

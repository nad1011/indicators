"""Audited bounded source phases using new asset inputs and output directories."""

import ast
import importlib
from copy import deepcopy
from dataclasses import fields, is_dataclass, replace
from pathlib import Path
from types import FunctionType

from cross_asset_strategy_catalog import digest

GENERATOR_SHA256 = digest(__file__)

def source_phase(source, name=''):
    tree = ast.parse(source)
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    selected, removed, active = [], [], False
    for node in main.body:
        code = ast.unparse(node)
        if 'load_recent()' in code:
            active = True
        if active and (code.startswith('evaluate_profiles(') or
                       (name in ('run_minute_pullback', 'run_s04_refinement') and code.startswith('series = CandleSeries'))):
            break
        if not active:
            continue
        assigned = [t.id for t in node.targets if isinstance(t, ast.Name)] if isinstance(node, ast.Assign) else []
        if name == 'run_s04_refinement' and ('geometry_root' in code or code.startswith('record =')):
            removed.append(dict(line=node.lineno, reason='NAS archived source geometry parity read', code=code))
            continue
        if assigned and all(t in {'prior', 'prior_retest', 'frozen'} for t in assigned):
            removed.append(dict(line=node.lineno, reason='NAS archived parent parity read', code=code))
            continue
        if isinstance(node, ast.Assert) and (any(
            isinstance(n, ast.Name) and n.id in {'prior', 'prior_retest', 'frozen'} for n in ast.walk(node)
        ) or 'BASE' in code):
            removed.append(dict(line=node.lineno, reason='NAS archived parity assertion', code=code))
            continue
        if code.startswith('dump(') and any(s in code for s in (
            "'opening-source-parity.json'", "'control-source-parity.json'", "'retest-source-parity.json'",
            "'source-binding.json'"
        )):
            removed.append(dict(line=node.lineno, reason='not claiming NAS asset parity', code=code))
            continue
        if 'reports/nas100' in code or 'BASE /' in code or 'simulate(' in code:
            raise ValueError(f'unexpected archived source read or account call: {name}:{node.lineno}')
        selected.append(node)
    if not selected:
        raise ValueError('no bounded source phase')
    return ast.fix_missing_locations(ast.Module(body=selected, type_ignores=[])), removed


def fixed_target_rule(rule):
    if is_dataclass(rule) and any(f.name == 'target_r' and f.init for f in fields(rule)):
        return replace(rule, target_r=2.25)
    return rule


def generate_modern(name, bars, h1, spec, quality, start, end, out, cache, minutes=None):
    module = importlib.import_module(name)
    ns = dict(vars(module))
    ns.update(OUT=Path(out), START=start, END=end,
              load_recent=lambda: (bars, h1, spec, None, quality))
    if 'Costs' in ns:
        original_costs = ns['Costs']
        ns['Costs'] = lambda name, **kwargs: original_costs(spec.symbol.lower() + '_native_historical_spread', **kwargs)
    if 'RULES' in ns:
        if isinstance(ns['RULES'], dict):
            ns['RULES'] = {k: fixed_target_rule(v) for k, v in ns['RULES'].items()}
    if 'TARGETS' in ns:
        ns['TARGETS'] = {k: 2.25 for k in ns['TARGETS']}
    for key, value in list(ns.items()):
        if isinstance(value, FunctionType) and value.__module__ == module.__name__:
            ns[key] = FunctionType(value.__code__, ns, key, value.__defaults__, value.__closure__)
            ns[key].__kwdefaults__ = value.__kwdefaults__
    for key in ('sources', 'trend_timeline'):
        if key in ns:
            original = ns[key]
            def memo(*args, _function=original, **kwargs):
                # These functions receive the exact same full asset stream in every modern phase.
                # Prefix calls receive shorter streams and use separate identities.
                token = (_function.__module__, _function.__name__,
                         tuple(id(x) for x in args), tuple(sorted(kwargs.items())))
                if token not in cache:
                    cache[token] = _function(*args, **kwargs)
                return deepcopy(cache[token])
            ns[key] = memo
    if name == 'run_minute_pullback':
        if minutes is None:
            raise ValueError('native M1 required')
        ns['load_minutes'] = lambda *_: (minutes, dict(asset=spec.symbol, native_m1=True))
    Path(out).mkdir(parents=True, exist_ok=True)
    source = Path(module.__file__).read_text()
    phase, removed = source_phase(source, name)
    path = Path(out) / 'source-phase.py'
    path.write_text(ast.unparse(phase), encoding='utf-8')
    exec(compile(phase, str(path), 'exec'), ns)
    return ns['profiles'], dict(runner=name, runner_sha256=digest(module.__file__),
                                phase_sha256=digest(path), removed=removed,
                                target=2.25, native_asset=spec.symbol,
                                generator_sha256=GENERATOR_SHA256)

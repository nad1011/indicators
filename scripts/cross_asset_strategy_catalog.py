"""Provenance inventory; never run archived NAS account runners."""

import ast
import hashlib
import json
from pathlib import Path

from indicators.domain import canonical_json

ROOT = Path('reports/cross-asset/all-strategies-20261013')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def modern_runners():
    tree = ast.parse(Path('scripts/finalize_new_structure_research.py').read_text())
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    units = next(n.value for n in main.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'units' for t in n.targets))
    return [item.elts[0].id for item in units.elts]


def normalized_manager(config):
    fixed = dict(target_r=2.25, stop_mode='regional', support_mode='none', trailing=False,
                 be_mode='liquidity', addition_policy='control', minimum_extension_r=1)
    result = fixed | dict(maximum_positions=config.get('maximum_positions', 6),
                          region_buffer_atr=config.get('buffer_atr', .05))
    changes = [dict(field=k, original=config[k], transferred=v)
               for k, v in fixed.items() if k in config and config[k] != v]
    if config.get('spread_floor_points'):
        changes.append(dict(field='spread_floor_points', original=config['spread_floor_points'],
                            transferred=0, reason='native asset historical spread'))
    return result, changes


def historical_origins():
    """Every declaration config is retained, including source-only and duplicate controls."""
    rows = []
    for path in sorted(Path('reports/nas100').glob('*/declaration.json')):
        declaration = json.loads(path.read_text(encoding='utf-8'))
        configs = declaration.get('configurations', [])
        for index, config in enumerate(configs):
            rows.append(dict(origin=str(path), origin_sha256=digest(path), family=path.parent.name,
                             index=index, config=config,
                             config_sha256=hashlib.sha256(canonical_json(config).encode()).hexdigest(),
                             saved_cycles=bool(list(path.parent.glob('*cycles*.gz')))))
    return rows

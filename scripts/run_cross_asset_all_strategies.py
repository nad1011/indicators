"""New cross-asset study. Existing financial books and strategy files are immutable."""

import argparse
import gzip
import json
import sqlite3
import importlib
import time
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from cross_asset_sources import generate_modern
from cross_asset_strategy_catalog import ROOT, digest, historical_origins, modern_runners
from indicators.domain import Candle, SymbolSpec, canonical_json
from indicators.recent_input_quality import QualityIndex

START = datetime(2025, 1, 1, tzinfo=ZoneInfo('America/New_York')).astimezone(UTC)
CASES = [('xauusd', 'NY7'), ('xauusd', 'EET'), ('btcusd', 'FIXED2'), ('btcusd', 'FIXED3')]


def dump(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + '.pending')
    temporary.write_text(canonical_json(value), encoding='utf-8')
    for attempt in range(50):
        try:
            temporary.replace(path)
            break
        except PermissionError:
            if attempt == 49:
                raise
            time.sleep(0.1)


def load_case(asset, mode):
    parent = Path(f'reports/{asset}/az03-transfer-test-20261013/{mode}')
    binding = json.loads((parent / 'input-binding.json').read_text())
    assert digest(binding['database']) == binding['database_sha256']
    assert digest(f'data/processed/{asset}-native-unverified-20261013.sqlite') == binding['raw_database_sha256']
    with sqlite3.connect(Path(binding['database']).resolve().as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        spec = SymbolSpec(**json.loads(db.execute('SELECT payload FROM metadata').fetchone()[0]))
        streams = {tf: [Candle(**json.loads(p)) for (p,) in db.execute(
            'SELECT payload FROM candles WHERE symbol=? AND timeframe=? ORDER BY open_time',
            (spec.symbol, tf))] for tf in ('M5', 'H1')}
    quality_path = parent / 'derived-quality.json.gz'
    with gzip.open(quality_path, 'rt', encoding='utf-8') as f:
        flags = json.load(f)
    assert len(flags) == binding['quality_flags']
    quality = QualityIndex(flags, min(v[0].open_time for v in streams.values()))
    return streams, spec, quality, datetime.fromisoformat(binding['end']), binding | dict(
        quality_file=str(quality_path), quality_sha256=digest(quality_path),
        original_binding_sha256=digest(parent / 'input-binding.json'))


def generate_case(asset, mode, only=None):
    streams, spec, quality, end, binding = load_case(asset, mode)
    out = ROOT / asset / mode
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'input-binding.json', binding)
    cache = {}
    minutes = None
    for name in modern_runners() + ['run_s04_refinement']:
        if only and name not in only:
            continue
        destination = out / 'sources' / name
        if (destination / 'adapter-binding.json').exists():
            print(f'SKIP completed sources {asset}/{mode}/{name}', flush=True)
            continue
        print(f'GENERATE {asset}/{mode}/{name}', flush=True)
        if name == 'run_minute_pullback' and minutes is None:
            minutes = load_minutes(asset, mode, spec)
        profiles, audit = generate_modern(name, streams['M5'], streams['H1'], spec, quality,
                                         START, end, destination, cache, minutes=minutes)
        audit['profiles'] = {k: len(v) for k, v in profiles.items()}
        audit['source_sha256'] = digest(destination / 'sources.json.gz')
        dump(destination / 'adapter-binding.json', audit)
        print(f'COMPLETE {asset}/{mode}/{name}: {audit["profiles"]}', flush=True)


def load_minutes(asset, mode, spec):
    from importlib import import_module
    from indicators.minute_pullback import Minute
    clock = import_module('run_' + asset + '_az03_transfer').assumed_utc
    manifest = json.loads(Path(f'reports/{asset}/az03-validation-20261013/raw-manifest.json').read_text())
    hashes = {str(Path(r['file'])): r['sha256'] for r in manifest['records']}
    minutes = []
    for path in sorted(Path(f'data/raw/{asset}-native-20261013').glob('*M1*.json.gz')):
        with gzip.open(path, 'rt', encoding='utf-8') as stream:
            raw = json.load(stream)
        assert digest(path) == hashes[str(path)]
        records = raw['rows']
        for row in records:
            opened = clock(datetime.fromtimestamp(row['time'], UTC), mode)
            if opened < START:
                continue
            minutes.append(Minute(symbol=spec.symbol, open_time=opened,
                                  open=row['open'], high=row['high'], low=row['low'], close=row['close'],
                                  spread=row['spread']))
    # Native archive chunks are disjoint in retrieval windows; require exact duplicates if any.
    unique = {}
    for bar in minutes:
        if bar.open_time in unique:
            assert unique[bar.open_time] == bar
        unique[bar.open_time] = bar
    assert unique, 'native M1 files required'
    return sorted(unique.values(), key=lambda b: b.open_time)


def generate_old_case(asset, mode, only=None):
    from cross_asset_older_sources import OlderSources
    from cross_asset_older_sources import GENERATOR_SHA256
    import ast
    streams, spec, quality, end, binding = load_case(asset, mode)
    out = ROOT / asset / mode / 'old-sources'
    older = OlderSources(streams['M5'], streams['H1'], spec, START, end, out)
    reviewed = json.loads(Path('reports/cross-asset/all-strategies-20261013-review/exact-runner-source-config-map.json').read_text())
    names = [Path(r['file']).stem for r in reviewed if not r['file'].endswith('run_ob_pdh_ifvg_monthly.py')]
    names += ['run_continuity_reclaim_monthly', 'run_earned_target_monthly']
    for name in names:
        if only and name not in only:
            continue
        destination = out / name
        if (destination / 'adapter-binding.json').exists():
            print(f'SKIP old sources {asset}/{mode}/{name}', flush=True)
            continue
        print(f'GENERATE old {asset}/{mode}/{name}', flush=True)
        cache, configs, changes = older.generate(name)
        reviewed_row = next((r for r in reviewed if Path(r['file']).stem == name), None)
        if reviewed_row:
            accesses = [r['expression'] for r in reviewed_row['cache_selection_expressions']
                        if r['expression'].startswith('cache[')]
            expression = accesses[-1]
        elif name == 'run_continuity_reclaim_monthly':
            expression = "cache[cfg['entry_mode'], cfg['lookback']]"
        else:
            expression = "cache[cfg['lookback']]"
        profiles = {}
        for index, cfg in enumerate(configs):
            env = dict(cache=cache, cfg=cfg, config=cfg, family=cfg['source'],
                       costs=importlib.import_module('indicators.research').Costs(
                           spec.symbol.lower() + '_native_historical_spread', use_historical_spread=True))
            profiles[f'O{index + 1:03d}'] = eval(compile(ast.parse(expression, mode='eval'), name, 'eval'), env)
        with gzip.open(destination / 'sources.json.gz', 'wt', encoding='utf-8') as stream:
            stream.write(canonical_json(profiles))
        dump(destination / 'adapter-binding.json', dict(runner=name, runner_sha256=digest(f'scripts/{name}.py'),
            configs=configs, changes=changes, source_sha256=digest(destination / 'sources.json.gz'),
            generator_sha256=GENERATOR_SHA256, input_sha256=binding['database_sha256'],
            profiles={k: len(v) for k, v in profiles.items()}, exclusions=older.exclusions,
            status='REGENERATED_OLD_ENTRIES_MANAGER_ADAPTATION_PENDING'))
        print(f'COMPLETE old {name}: ' + str({k: len(v) for k, v in profiles.items()}), flush=True)


def prepare_books(asset, mode, only=None):
    from cross_asset_book_registry import registered_books
    from cross_asset_profile_stream import compact_provenance, restore_financial_primary, validate_adaptations, publish_prepared
    streams, spec, _, end, binding = load_case(asset, mode)
    out = ROOT / asset / mode
    registry_path = out / 'book-registry.json'
    registry = json.loads(registry_path.read_text()) if registry_path.exists() else {}
    origin_books = {}
    existing = {}
    repaired = []
    for book, record in registry.items():
        if restore_financial_primary(record, out / 'books' / book / 'account/declaration.json'):
            repaired.append(book)
        validate_adaptations(record['primary_provenance'])
        if record['origins']:
            assert digest(record['source']) == record['prepared_source_sha256']
        for origin in record['origins']:
            assert origin not in origin_books, 'duplicate active origin assignment'
            origin_books[origin] = book
            existing[origin] = record['origin_provenance'][origin]
            validate_adaptations(existing[origin])
    if repaired:
        dump(out / 'registry-history' / 'execution-metadata-restored.json', dict(
            books=repaired, reason='restore exact immutable financial declaration provenance; source/account geometry unchanged'))
        dump(registry_path, registry)
    for index, (book, setups, config, minute_mode, provenance) in enumerate(registered_books(out, streams['M5'], spec, only, existing=existing)):
        provenance = compact_provenance(provenance, out)
        destination = out / 'books' / book
        destination.mkdir(parents=True, exist_ok=True)
        source = destination / 'prepared-sources.json.gz'
        publish_prepared(source, setups)
        record = registry.setdefault(book, dict(book=book, source=str(source),
            prepared_source_sha256=digest(source), config=config, minute_mode=minute_mode,
            primary_provenance=provenance, origins=[], origin_provenance={}))
        assert record['prepared_source_sha256'] == digest(source)
        previous_book = origin_books.get(provenance['origin'])
        if previous_book is not None and previous_book != book:
            previous = registry[previous_book]
            previous['origins'].remove(provenance['origin'])
            previous.get('origin_provenance', {}).pop(provenance['origin'], None)
        origin_books[provenance['origin']] = book
        if provenance['origin'] not in record['origins']:
            record['origins'].append(provenance['origin'])
        record.setdefault('origin_provenance', {})[provenance['origin']] = provenance
        # Existing primaries remain byte-equivalent, including unfunded records.
        if index % 25 == 0:
            dump(registry_path, registry)
        print(f'REGISTER {asset}/{mode} {provenance["origin"]}: {len(setups)} sources {book[:12]}', flush=True)
    dump(registry_path, registry)
    return registry


def book_partition(book, index, count):
    if count < 1 or not 0 <= index < count:
        raise ValueError('invalid account partition')
    return int(book, 16) % count == index


def accounts_case(asset, mode, only=None, partition_index=0, partition_count=1):
    from cross_asset_accounts import run_profile
    from indicators.domain import Setup
    from indicators.research_search import CandleSeries
    from run_h1_m5_daily_three_search import restore
    streams, spec, quality, end, binding = load_case(asset, mode)
    out = ROOT / asset / mode
    integrity = out / 'history-integrity.json'
    assert json.loads(integrity.read_text())['database_sha256'] == binding['database_sha256']
    registry = json.loads((out / 'book-registry.json').read_text())
    series = CandleSeries(streams['M5'])
    minutes = None
    for book, record in registry.items():
        if not book_partition(book, partition_index, partition_count):
            continue
        if not record['origins']:
            continue
        if only and not any(origin.split(':')[0] in only for origin in record['origins']):
            continue
        source = Path(record['source'])
        assert digest(source) == record['prepared_source_sha256']
        with gzip.open(source, 'rt', encoding='utf-8') as stream:
            setups = [Setup(**row) for row in restore(json.load(stream))]
        if record['minute_mode'] and minutes is None:
            minutes = load_minutes(asset, mode, spec)
        run_profile(asset, book, setups, series, spec, quality, START, end,
            out / 'books' / book / 'account', config=record['config'],
            minutes=minutes if record['minute_mode'] else None, minute_mode=record['minute_mode'],
            input_binding=binding | dict(source_provenance=record['primary_provenance'],
                integrity_sha256=digest(integrity), prepared_source_sha256=digest(source)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', choices=('xauusd', 'btcusd'))
    parser.add_argument('--mode')
    parser.add_argument('--only', nargs='*')
    parser.add_argument('--stage', choices=('modern', 'old', 'prepare', 'accounts', 'search', 'early'), default='modern')
    parser.add_argument('--partition-index', type=int, default=0)
    parser.add_argument('--partition-count', type=int, default=1)
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    catalog = ROOT / 'historical-origin-catalog.json'
    if not catalog.exists():
        dump(catalog, dict(modern_runners=modern_runners(), old_declarations=historical_origins(),
                           status='SOURCE_PREPARATION_NO_FINANCIAL_RUNS',
                           fixed_tp=2.25, ranking='net profit and monthly consistency'))
    for asset, mode in CASES:
        if args.asset and asset != args.asset or args.mode and mode != args.mode:
            continue
        if args.stage == 'early':
            from cross_asset_early_sources import generate_early_case
            generate_early_case(asset, mode, args.only)
        elif args.stage == 'search':
            from cross_asset_search_sources import generate_search_case
            generate_search_case(asset, mode, args.only)
        elif args.stage == 'accounts':
            accounts_case(asset, mode, args.only, args.partition_index, args.partition_count)
        else:
            {'old': generate_old_case, 'modern': generate_case, 'prepare': prepare_books,
             'accounts': accounts_case}[args.stage](asset, mode, args.only)


if __name__ == '__main__':
    main()

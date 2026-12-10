"""Independent raw-v2 preimages; no generated or historical oracle rewrites."""
import hashlib
import struct

import pytest

from az03_native import service_contracts as c


def text(value):
    data = value.encode()
    return struct.pack('<i', len(data)) + data


def record(payload=b'\x00\xff\x80A'):
    return dict(binding=dict(server='s', login='l', symbol='x', magic='m'),
                sequence=1, lineage_id='lin', kind='quote', previous_digest='',
                payload=payload)


def prefix(payload):
    return (b''.join(text(v) for v in ('s', 'l', 'x', 'm'))
            + struct.pack('<q', 1) + text('lin') + text('quote') + text('')
            + struct.pack('<i', len(payload)) + payload)


def wrapper(fmt, payload):
    return (text(fmt) + struct.pack('<i', len(payload)) + text(payload.hex())
            + text(hashlib.sha256(payload).hexdigest()) + text('COMMITTED'))


def test_proof_record_raw_v2_exact_bytes():
    r = c.encode_proof_record(record())
    expected = prefix(r['payload'])
    assert r['digest'] == hashlib.sha256(expected).hexdigest()
    assert c._record_canonical(r, with_digest=True) == expected + text(r['digest'])
    name, data = c.encode_proof_batch([r], previous_name='', previous_sha='')
    body = (b''.join(text(v) for v in ('s', 'l', 'x', 'm'))
            + struct.pack('<qq', 1, 1) + text('') + text('') + struct.pack('<i', 1)
            + expected + text(r['digest']))
    assert data == wrapper('az03-clock-proof-batch-v2', body)
    expected_sha = hashlib.sha256(wrapper('az03-clock-proof-batch-v2', body)).hexdigest()
    assert name == f"v2-{expected_sha}.bin"


@pytest.mark.parametrize('sequence', [1, 1048576])
def test_batch_locator_fixed_length_and_actual_wrapped_hash(sequence):
    r = c.encode_proof_record(dict(record(), sequence=sequence))
    name, data = c.encode_proof_batch([r], previous_name='', previous_sha='')
    raw_prefix = prefix(b'\x00\xff\x80A')
    raw_prefix = raw_prefix[:20] + struct.pack('<q', sequence) + raw_prefix[28:]
    record_digest = hashlib.sha256(raw_prefix).hexdigest()
    expected_body = (b''.join(text(v) for v in ('s', 'l', 'x', 'm'))
                     + struct.pack('<qq', sequence, sequence) + text('') + text('')
                     + struct.pack('<i', 1) + raw_prefix + text(record_digest))
    expected = wrapper('az03-clock-proof-batch-v2', expected_body)
    expected_sha = {1: 'ea8eadeafcf2f862ca9b75c508a6c0b71d9603375ec56cedfd0d19e5b080260e',
                   1048576: '2c28213c62a3274719b1bc5d2c09ba9f99eb8f536398afb0a5e7fc5c3516239e'}
    assert data == expected
    assert hashlib.sha256(expected).hexdigest() == expected_sha[sequence]
    assert name == f'v2-{expected_sha[sequence]}.bin'
    assert len(name) == 71


def test_direct_proof_path_utf16_budget():
    budget = getattr(c, 'proof_path_capacity', None)
    assert callable(budget), 'missing pure absolute UTF16 proof path guard'
    # Actual build6230 FileMove truncates a canonical 259-unit destination.
    # The full longest destination (including its 86-unit suffix) may be258.
    assert budget('C:/' + 'a' * 168 + '/')
    assert not budget('C:/' + 'a' * 169 + '/')
    # A supplementary Unicode character takes two Windows UTF16 units.
    assert budget('C:/' + 'a' * 166 + '\U0001f600' + '/')
    assert not budget('C:/' + 'a' * 167 + '\U0001f600' + '/')
    assert not budget('relative/')


def linked_stream(previous_name=None, previous_sha=None):
    raw = text('x') + struct.pack('<qqqdd', 1700000000000, 500000, 0, 100., 100.25)
    r1 = c.encode_proof_record(record(raw))
    r2 = c.encode_proof_record(dict(record(raw), sequence=2, previous_digest=r1['digest']))
    n1, b1 = c.encode_proof_batch([r1], previous_name='', previous_sha='')
    h1 = hashlib.sha256(b1).hexdigest()
    n2, b2 = c.encode_proof_batch([r2], previous_name=n1, previous_sha=h1)
    if previous_name is not None or previous_sha is not None:
        pn = n1 if previous_name is None else previous_name
        ps = h1 if previous_sha is None else previous_sha
        body = (b''.join(text(v) for v in ('s', 'l', 'x', 'm'))
                + struct.pack('<qq', 2, 2) + text(pn) + text(ps) + struct.pack('<i', 1)
                + c._record_canonical(r2, with_digest=True))
        b2 = wrapper(c.PROOF_BATCH_WRAPPER, body)
        n2 = f'v2-{hashlib.sha256(b2).hexdigest()}.bin'
    store = c.MemoryProofStore()
    store.put_batch(n1, b1)
    store.put_batch(n2, b2)
    _, head = c.encode_proof_head(dict(binding=r1['binding'], first_sequence=1,
        last_sequence=2, last_digest=r2['digest'], last_batch_name=n2,
        last_batch_sha256=hashlib.sha256(b2).hexdigest(), retained_record_count=2,
        retained_byte_count=len(b1) + len(b2)))
    return store, head, n1


def test_two_linked_batches_replay_and_actual_byte_mutation():
    store, head, _ = linked_stream()
    assert c.replay_proof_head(head, store, lineages=[])['rows'] == []
    name = head['last_batch_name']
    store.batches[name] = store.batches[name][:-1] + b'X'
    with pytest.raises(ValueError, match='operating_batch_sha'):
        c.replay_proof_head(head, store, lineages=[])


@pytest.mark.parametrize('malformed', [
    'v2-1-2-' + 'a' * 64 + '.bin', 'v2-' + 'a' * 63 + '.bin',
    'v2-' + 'A' * 64 + '.bin', 'v2-' + 'a' * 64 + '.bin.extra',
    '../v2-' + 'a' * 64 + '.bin', 'v2-' + 'a' * 64 + '.bin'])
def test_head_malformed_or_hash_mismatched_name_refused(malformed):
    store, head, _ = linked_stream()
    store.batches[malformed] = store.batches[head['last_batch_name']]
    fields = {k: v for k, v in head.items() if k != 'manifest_digest'}
    _, bad = c.encode_proof_head(dict(fields, last_batch_name=malformed))
    with pytest.raises(ValueError, match='operating_batch_name'):
        c.replay_proof_head(bad, store, lineages=[])


@pytest.mark.parametrize('pn,ps', [('wrong', None), ('', 'a' * 64),
                                 ('v2-' + 'a' * 64 + '.bin', 'b' * 64)])
def test_previous_link_canonical_name_hash_relation_refused(pn, ps):
    store, head, _ = linked_stream(pn, ps)
    with pytest.raises(ValueError, match='operating_batch_(name|link)'):
        c.replay_proof_head(head, store, lineages=[])


@pytest.mark.parametrize('fmt,decoder', [
    ('az03-clock-proof-batch-v1', c.decode_proof_batch),
    ('az03-clock-proof-head-v1', c.decode_proof_head)])
def test_prototype_hex_v1_refuses_authority(fmt, decoder):
    with pytest.raises(ValueError, match='^operating_proof_prototype_version$'):
        decoder(wrapper(fmt, b'prototype'))


def test_full_record_size_boundary():
    overhead = len(prefix(b'')) + len(text('a' * 64))
    r = c.encode_proof_record(record(b'a' * (65536 - overhead)))
    assert len(c._record_canonical(r, with_digest=True)) == 65536
    with pytest.raises(ValueError, match='operating_record_size'):
        c.encode_proof_record(record(b'a' * (65537 - overhead)))


def test_complete_wrapper_size_boundary():
    fmt = c.PROOF_BATCH_WRAPPER
    overhead = len(wrapper(fmt, b''))
    n = (1048576 - overhead) // 2
    data = c._wrap_committed(fmt, b'a' * n)
    assert len(data) <= 1048576
    assert c._unwrap_committed(data, fmt) == b'a' * n
    with pytest.raises(ValueError, match='operating_wrapper_size'):
        c._wrap_committed(fmt, b'a' * (n + 1))
    with pytest.raises(ValueError, match='operating_wrapper_size'):
        c._unwrap_committed(wrapper(fmt, b'a' * (n + 1)), fmt)


@pytest.mark.parametrize('alter', [lambda b: b[:-1], lambda b: b + b'\0',
                                  lambda b: b.replace(b'-v2', b'-v9')])
def test_partial_unknown_trailing_wrapper_refused(alter):
    data = wrapper('az03-clock-proof-batch-v2', b'x')
    with pytest.raises(ValueError):
        c.decode_proof_batch(alter(data))


def test_hand_packed_typed_quote_roundtrip_and_record_refusals():
    # Typed quote field order remains symbol, three longs, bid, ask.
    raw = text('x') + struct.pack('<qqqdd', 1700000000000, 500000, 0, 100., 100.25)
    preimage = prefix(raw)
    encoded = preimage + text(hashlib.sha256(preimage).hexdigest())
    decoded = c.decode_proof_record(encoded)
    assert decoded['payload'] == dict(symbol='x', server_msc=1700000000000,
                                     observed_uptime_msc=500000, active_lease_record=0,
                                     bid=100., ask=100.25)
    for bad in (encoded[:-1], encoded + b'\0',
                encoded[:48] + struct.pack('<i', -1) + encoded[52:],
                encoded[:48] + struct.pack('<i', 65537) + encoded[52:],
                encoded[:52] + b'\xff' + encoded[53:]):
        with pytest.raises(ValueError):
            c.decode_proof_record(bad)


def test_full_record_limit_cannot_be_bypassed_by_batch_encoder():
    r = dict(record(b'a' * 65417), digest='a' * 64)
    with pytest.raises(ValueError, match='operating_record_size'):
        c.encode_proof_batch([r], previous_name='', previous_sha='')


def test_full_batch_wrapper_limit_counts_hex_expansion():
    r = c.encode_proof_record(record(b'a' * 65416))
    # Eight full64KiB records plus header expand beyond1MiB outerwrapper.
    with pytest.raises(ValueError, match='operating_wrapper_size'):
        c.encode_proof_batch([r] * 8, previous_name='', previous_sha='')


def test_wrapper_digest_corruption_refused():
    data = wrapper(c.PROOF_BATCH_WRAPPER, b'x')
    digest = hashlib.sha256(b'x').hexdigest().encode()
    with pytest.raises(ValueError, match='operating_wrapper_checksum'):
        c.decode_proof_batch(data.replace(digest, b'0' * 64))


def test_native_contract_registry_includes_codec_assertions():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    base = (root / 'mt5/Tests/AZ03/ContractCases.mqh').read_text()
    codec = (root / 'mt5/Tests/AZ03/RawProofCodecCases.mqh').read_text()
    # Each lexical assertion in the two loops runs once per fixture.
    from az03_native.certificate import MINIMUM_CASES

    suites = json.loads((root / 'mt5/Tests/AZ03/suites.json').read_text())
    count = base.count('AZAssert(') + (49 - 1) + (6 - 1) + 1 + codec.count('AZAssert(')
    assert '#include "RawProofCodecCases.mqh"' in base
    assert suites['contracts']['case_count'] == count
    assert MINIMUM_CASES['contracts'] == count


def test_save_closure_validates_only_reachable_struct_members():
    from az03_native.replay_codec import save_closure

    source = 'struct AZRoot { int count; }; struct AZRaw { uchar payload[]; };'
    assert save_closure(source, roots=('AZRoot',)) == {'AZRoot': [('int', 'count', None)]}
    with pytest.raises(ValueError, match='unsupported codec member declaration'):
        save_closure(source, roots=('AZRaw',))

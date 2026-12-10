"""Reproducible, store-free validation boundary pilot; not a query benchmark."""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import platform
import random
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.services.jsonld_object_ingest_service import OBJECT_JSONLD_CONTEXT, parse_jsonld_object_document


def dataset():
    # This independent specification defines intended edges, not observed API output.
    truth = {'origin': 'synthetic mechanism fixture; no verified aircraft engineering semantics',
             'targets': {'OP01': ['P01', 'P02'], 'OP02': ['P02', 'P03']},
             'objects': ['ROOT', 'SUB1', 'SUB2'] + [f'P{i:02}' for i in range(1, 23)]}
    nodes = [{'@id': 'product:ROOT', '@type': 'Product', 'name': 'CH2 synthetic root', 'rootAssembly': 'assembly:SUB1'},
             {'@id': 'assembly:SUB1', '@type': 'Assembly', 'name': 'Subassembly 1',
              'hasPart': ['assembly:SUB2'] + [f'part:P{i:02}' for i in range(1, 12)]},
             {'@id': 'assembly:SUB2', '@type': 'Assembly', 'name': 'Subassembly 2',
              'hasPart': [f'part:P{i:02}' for i in range(12, 23)]}]
    nodes += [{'@id': f'part:P{i:02}', '@type': 'Part', 'name': f'Synthetic part {i}'} for i in range(1, 23)]
    nodes += [{'@id': 'eq:E01', '@type': 'Equipment', 'name': 'Synthetic equipment'}]
    nodes += [{'@id': f'operation:{op}', '@type': 'ProcessOperation', 'name': op,
               'operationType': 'DRILLING', 'operatesOn': ['part:' + p for p in targets],
               'requiresResource': ['eq:E01']} for op, targets in truth['targets'].items()]
    return {'@context': OBJECT_JSONLD_CONTEXT, '@id': 'submission:CH2-PILOT-001',
            'ontologyVersion': 'DMO-V4', '@graph': nodes}, truth


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=20261123)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    base, truth = dataset()
    def operation(doc):
        return next(n for n in doc['@graph'] if n['@id'] == 'operation:OP01')
    cases = []
    for kind in ['valid', 'missing_reference', 'wrong_endpoint_type', 'cycle', 'semantic_wrong_target']:
        doc = deepcopy(base)
        if kind == 'missing_reference': operation(doc)['operatesOn'][0] = 'part:ABSENT'
        if kind == 'wrong_endpoint_type': operation(doc)['operatesOn'][0] = 'eq:E01'
        if kind == 'cycle':
            next(n for n in doc['@graph'] if n['@id'] == 'assembly:SUB2')['hasPart'].append('assembly:SUB1')
        if kind == 'semantic_wrong_target': operation(doc)['operatesOn'][0] = 'part:P04'
        cases.append((kind, doc))
    def save(name, value):
        (args.output / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    save('ground_truth.json', truth)
    save('inputs.json', dict(cases))
    # Warm parsing only. No network, database, HTTP or file download latency is measured.
    for _ in range(5): parse_jsonld_object_document(base)
    schedule = list(cases) * 30
    random.Random(args.seed).shuffle(schedule)
    raw = []
    for kind, document in schedule:
        start = time.perf_counter_ns()
        accepted, reason, count = True, '', None
        try:
            manifest, _ = parse_jsonld_object_document(document)
            count = len(manifest.records)
        except (ValueError, TypeError) as exc:
            accepted, reason = False, str(exc)
        raw.append({'case': kind, 'accepted': accepted, 'reason': reason, 'normalized_records': count,
                    'parser_ms': (time.perf_counter_ns() - start) / 1e6})
    save('raw.json', raw)
    summary = {}
    for kind, _ in cases:
        rows = [r for r in raw if r['case'] == kind]
        values = sorted(r['parser_ms'] for r in rows)
        summary[kind] = {'n': len(rows), 'accepted': sum(r['accepted'] for r in rows),
                         'rejected': sum(not r['accepted'] for r in rows),
                         'mean_parser_ms': statistics.mean(values), 'median_parser_ms': statistics.median(values),
                         'stdev_parser_ms': statistics.stdev(values), 'p95_parser_ms': values[28],
                         'reasons': sorted(set(r['reason'] for r in rows if r['reason']))}
    summary['metadata'] = {'seed': args.seed, 'python': platform.python_version(), 'platform': platform.platform(),
                           'objects': 25, 'operations': 2, 'equipment': 1, 'storage_requests': 0,
                           'scope': 'parser boundary only; not ABC comparison or Q1-Q5 query benchmark',
                           'fixture_sha256': hashlib.sha256(json.dumps(base, sort_keys=True).encode()).hexdigest()}
    save('summary.json', summary)
    print(json.dumps(summary, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()

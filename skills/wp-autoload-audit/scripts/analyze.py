#!/usr/bin/env python3
"""Summarize private autoload request JSON without third-party dependencies."""
import argparse
import collections
import json
from pathlib import Path


def loader_key(source):
    # All Composer objects may execute the first plugin's ClassLoader.php.
    # Implementation source alone is not the owning vendor directory.
    return tuple(source.get(key) for key in ('file', 'line', 'symbol', 'callback_class', 'vendor_dir'))


def summarize(directory, top=30):
    groups = {}
    errors = []
    for path in sorted(Path(directory).glob('autoload-*.json')):
        try:
            report = json.loads(path.read_text())
            if report.get('schema_version') != 1:
                raise ValueError('Unsupported schema_version')
            if any(not isinstance(report.get(field), list) for field in ('snapshots', 'metrics', 'unresolved')):
                raise ValueError('Missing request arrays')
            label = report['label']
            mode = report['mode']
            version = report.get('collector_version', 'unversioned')
            key = (label, mode, version)
            group = groups.setdefault(key, {
                'label': label, 'mode': mode, 'collector_version': version, 'timing_available': mode == 'wrap', 'requests': 0, 'artifacts': [],
                'coverage': {'dropped_metric_events': 0, 'tail_coverage_gaps': 0, 'truncated_map_snapshots': 0},
                'classes': {}, 'loader_totals': {}, 'unresolved': {}, 'findings': {}, 'queue_sequences': collections.Counter(),
            })
            group['requests'] += 1
            group['artifacts'].append(str(path))
            for field in ('dropped_metric_events', 'tail_coverage_gaps'):
                group['coverage'][field] += report.get(field, 0)
            for m in report.get('loader_totals', []):
                source = m['source']
                stable_loader = loader_key(source)
                target = group['loader_totals'].setdefault(stable_loader, {
                    'loader_source': source, 'calls': 0, 'misses': 0, 'resolved': 0,
                    'inclusive_ns': 0, 'exclusive_ns': 0, 'exceptions': 0,
                })
                for field in ('calls', 'misses', 'resolved', 'inclusive_ns', 'exclusive_ns', 'exceptions'):
                    target[field] += m[field]
            for m in report['metrics']:
                source = m['source']
                stable_loader = loader_key(source)
                metric_key = (stable_loader, m['class'].lower(), m['phase'])
                target = group['classes'].setdefault(metric_key, {
                    'loader_source': source, 'class': m['class'], 'phase': m['phase'],
                    'calls': 0, 'misses': 0, 'resolved': 0, 'inclusive_ns': 0, 'exclusive_ns': 0,
                    'exceptions': 0, 'evidence': str(path),
                })
                for field in ('calls', 'misses', 'resolved', 'inclusive_ns', 'exclusive_ns'):
                    target[field] += m[field]
                target['exceptions'] += sum(m['exceptions'].values())
            for u in report['unresolved']:
                target = group['unresolved'].setdefault(u['class'].lower(), {
                    'class': u['class'], 'count': 0, 'requests': 0, 'trace': u['trace'], 'evidence': str(path),
                })
                target['count'] += u['count']
                target['requests'] += 1
            # Evidence repeated at lifecycle checkpoints is deduplicated per request.
            request_findings = {}
            for snap_index, snap in enumerate(report['snapshots']):
                sequence = tuple(f"{q['source'].get('vendor_dir') or q['source'].get('file')}:{q['source'].get('callback_class', '')}:{q['source'].get('symbol')}" for q in snap['queue'])
                group['queue_sequences'][sequence] += 1
                evidence = f'{path}#/snapshots/{snap_index}'
                for loader in snap['loaders']:
                    if loader.get('truncated'):
                        group['coverage']['truncated_map_snapshots'] += 1
                    for category in ('missing', 'unreadable'):
                        for item in loader.get(category, []):
                            finding_key = (category, item['class'], item['file'])
                            request_findings[finding_key] = {'type': category, **item, 'evidence': evidence}
                    for rules in (loader.get('rules') or {}).values():
                        for rule in rules:
                            if not rule['exists']:
                                finding_key = ('missing_rule_directory', rule['directory'])
                                request_findings[finding_key] = {'type': 'missing_rule_directory', **rule, 'evidence': evidence}
                for category in ('duplicates', 'provider_disagreements'):
                    for item in snap[category]:
                        # One duplicated symbol is one finding, even as provider sets grow
                        # or loaded_kind changes over lifecycle checkpoints.
                        finding_key = (category, item['class']) if category == 'duplicates' else (category, json.dumps(item, sort_keys=True))
                        request_findings[finding_key] = {'type': category, **item, 'evidence': evidence}
            for finding_key, item in request_findings.items():
                # Keep original request evidence; callback object IDs are never cross-request identities.
                target = group['findings'].setdefault(finding_key, {**item, 'requests': 0})
                target['requests'] += 1
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append({'file': str(path), 'error': str(error)})
    result = []
    for group in groups.values():
        group['loader_totals'] = sorted(group['loader_totals'].values(), key=lambda m: m['exclusive_ns'], reverse=True)
        group['classes'] = sorted(group['classes'].values(), key=lambda m: m['exclusive_ns'], reverse=True)
        class_times = collections.Counter()
        for metric in group['classes']:
            class_times[metric['class'].lower()] += metric['exclusive_ns']
        for target in group['unresolved'].values():
            target['observed_class_callback_exclusive_ns'] = class_times.get(target['class'].lower()) if group['timing_available'] else None
            target['timing_scope'] = ('all observed callbacks for this class, including any later successful traversal'
                                      if group['timing_available'] else 'unavailable: callback timing requires wrap mode')
        group['unresolved'] = sorted(group['unresolved'].values(), key=lambda u: u['count'], reverse=True)
        group['findings'] = list(group['findings'].values())
        group['totals'] = ({field: sum(m[field] for m in group['loader_totals'])
                            for field in ('calls', 'misses', 'resolved', 'inclusive_ns', 'exclusive_ns', 'exceptions')}
                           if group['timing_available'] and group['loader_totals'] else None)
        group['metric_pair_count'] = len(group['classes'])
        group['unresolved_symbol_count'] = len(group['unresolved'])
        group['unresolved_attempt_count'] = sum(u['count'] for u in group['unresolved'])
        group['finding_counts'] = dict(collections.Counter(f['type'] for f in group['findings']))
        group['classes'] = group['classes'][:top]
        group['unresolved'] = group['unresolved'][:top]
        group['findings'] = [item for category in group['finding_counts']
                             for item in [f for f in group['findings'] if f['type'] == category][:top]]
        group['queue_sequences'] = [{'sources': list(sequence), 'snapshot_count': count}
                                    for sequence, count in group['queue_sequences'].most_common()]
        result.append(group)
    return {'schema_version': 1, 'groups': result, 'input_errors': errors,
            'timing_note': 'Inclusive time contains nested work. Exclusive time subtracts only measured wrapped children. Inventory does not time lookups.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--top', type=int, default=30, help='Retain this many detailed rows per category; counts remain complete')
    args = parser.parse_args()
    if args.top < 1:
        parser.error('top must be positive')
    result = summarize(args.directory, args.top)
    rendered = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(rendered + '\n')
        print(json.dumps({'output': str(args.output), 'groups': len(result['groups']),
                          'requests': sum(g['requests'] for g in result['groups']), 'input_errors': len(result['input_errors'])}))
    else:
        print(rendered)
    return 1 if result['input_errors'] or not result['groups'] else 0


if __name__ == '__main__':
    raise SystemExit(main())

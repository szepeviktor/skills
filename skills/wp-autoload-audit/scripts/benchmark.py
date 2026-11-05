#!/usr/bin/env python3
"""Time a single public/test route using an installed browser-impersonating curl."""
import argparse
import contextlib
import json
import math
import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    parser.add_argument('--label', required=True)
    parser.add_argument('--count', type=int, default=20)
    parser.add_argument('--warmup', type=int, default=3)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--method', choices=('GET', 'POST'), default='GET')
    parser.add_argument('--curl-config', type=Path, help='Private curl config for diagnostic headers/cookies; contents are never recorded')
    parser.add_argument('--curl', help='Explicit path to an already-installed supported browser curl (for mise runtimes absent from PATH)')
    parser.add_argument('--expect-header', help='Required non-secret response header, e.g. X-Autoload-Express-Benchmark: control')
    args = parser.parse_args()
    if args.count < 1 or args.warmup < 0:
        parser.error('count must be positive and warmup nonnegative')
    if args.expect_header and (':' not in args.expect_header or '\n' in args.expect_header or '\r' in args.expect_header):
        parser.error('expect-header must be a single NAME: VALUE pair')
    supported = ('curl_chrome145', 'curl_firefox147', 'curl_safari260')
    if args.curl and Path(args.curl).name not in supported:
        parser.error('Use a supported browser curl executable')
    curl = shutil.which(args.curl) if args.curl else next((shutil.which(name) for name in supported if shutil.which(name)), None)
    if not curl:
        parser.error('No supported curl available; check mise. Do not install dependencies automatically.')
    samples, errors = [], []
    started_unix_ns = time.time_ns()
    for index in range(args.warmup + args.count):
        command = [curl]
        if args.curl_config:
            command += ['--config', str(args.curl_config)]
        command += ['--silent', '--show-error', '--output', '/dev/null', '--max-time', '60',
                    '--request', args.method, '--write-out', '%{http_code} %{time_starttransfer} %{time_total}', '--url', args.url]
        if args.method == 'POST':
            # -X POST alone does not create a body or Content-Length header.
            # An explicit empty body is accepted by request validators requiring one.
            command += ['--data', '']
        header_ok = True
        header_context = tempfile.NamedTemporaryFile(mode='r+', encoding='utf-8') if args.expect_header else contextlib.nullcontext(None)
        with header_context as header_file:
            if header_file:
                command += ['--dump-header', header_file.name]
            run = subprocess.run(command, capture_output=True, text=True)
            if header_file:
                header_file.seek(0)
                headers = {}
                for line in header_file.read().splitlines():
                    if line.startswith('HTTP/'):
                        headers = {}
                    elif ':' in line:
                        name, value = line.split(':', 1)
                        headers[name.strip().lower()] = value.strip()
                name, expected = args.expect_header.split(':', 1)
                header_ok = headers.get(name.strip().lower()) == expected.strip()
        try:
            code, ttfb, total = run.stdout.strip().split()
            if run.returncode or not 200 <= int(code) < 300:
                raise ValueError(f'curl_exit={run.returncode}, http={code}')
            if not header_ok:
                raise ValueError('expected_response_header_missing_or_mismatched')
            sample = {'ttfb_ms': float(ttfb) * 1000, 'total_ms': float(total) * 1000}
        except ValueError as error:
            errors.append({'index': index, 'curl_exit': run.returncode, 'result': run.stdout.strip()[:200], 'reason': str(error)})
            break
        if index >= args.warmup:
            samples.append(sample)
    result = {'schema_version': 1, 'label': args.label, 'method': args.method, 'expected_response_header': args.expect_header, 'requested_samples': args.count,
              'started_unix_ns': started_unix_ns, 'finished_unix_ns': time.time_ns(),
              'warmup': args.warmup, 'samples': samples, 'errors': errors,
              'note': 'External request times; no URL/credentials stored. Disable probes and match route/cache state across labeled sets.'}
    for field in ('ttfb_ms', 'total_ms'):
        values = sorted(sample[field] for sample in samples)
        result[field] = {'median': statistics.median(values), 'p95': values[math.ceil(len(values) * .95) - 1]} if values else None
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'output': str(args.output), 'samples': len(samples), 'errors': len(errors), 'total_ms': result['total_ms']}))
    return 0 if len(samples) == args.count and not errors else 1


if __name__ == '__main__':
    raise SystemExit(main())

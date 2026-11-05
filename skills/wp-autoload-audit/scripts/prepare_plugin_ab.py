#!/usr/bin/env python3
"""Prepare a temporary request-scoped A/B bootstrap for Viktor's Autoload Express."""
import argparse
import json
from pathlib import Path
import secrets
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='New private local directory')
    parser.add_argument('--ttl', type=int, default=1800)
    args = parser.parse_args()
    if not 1 <= args.ttl <= 3600:
        parser.error('TTL must be 1..3600 seconds')
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    token = secrets.token_hex(32)
    expiry = int(time.time()) + args.ttl
    bootstrap = '''<?php
/** Plugin Name: Viktor's Autoload Express */
declare(strict_types=1);
if (!defined('ABSPATH')) {
    exit;
}
$vaeBenchmark = ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST'
    && time() <= EXPIRY
    && hash_equals('TOKEN', (string) ($_SERVER['HTTP_X_AUTOLOAD_EXPRESS_BENCH_TOKEN'] ?? ''));
if ($vaeBenchmark && ($_SERVER['HTTP_X_AUTOLOAD_EXPRESS_BENCH_MODE'] ?? '') === 'control') {
    header('X-Autoload-Express-Benchmark: control');
    return;
}
require_once __DIR__ . '/viktors-autoload-express/viktors-autoload-express.php';
if ($vaeBenchmark) {
    header('X-Autoload-Express-Benchmark: enabled');
}
unset($vaeBenchmark);
'''.replace('EXPIRY', str(expiry)).replace("'TOKEN'", repr(token))
    path = args.output / 'viktors-autoload-express.php'
    path.write_text(bootstrap)
    path.chmod(0o600)
    smoke = args.output / 'smoke-bootstrap.php'
    smoke.write_text(bootstrap.replace("if ($vaeBenchmark && ($_SERVER['HTTP_X_AUTOLOAD_EXPRESS_BENCH_MODE'] ?? '') === 'control') {",
                                       "if (!$vaeBenchmark) { return; }\nif ($vaeBenchmark && ($_SERVER['HTTP_X_AUTOLOAD_EXPRESS_BENCH_MODE'] ?? '') === 'control') {"))
    smoke.chmod(0o600)
    for mode in ('control', 'enabled'):
        config = args.output / f'{mode}.curl'
        config.write_text(f'header = "X-Autoload-Express-Bench-Token: {token}"\nheader = "X-Autoload-Express-Bench-Mode: {mode}"\n')
        config.chmod(0o600)
    (args.output / 'session.json').write_text(json.dumps({'expires_unix': expiry}, indent=2) + '\n')
    print(json.dumps({'directory': str(args.output), 'expires_unix': expiry, 'bootstrap': path.name}))


if __name__ == '__main__':
    main()

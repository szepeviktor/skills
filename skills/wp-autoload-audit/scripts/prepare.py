#!/usr/bin/env python3
"""Prepare an expiring, authenticated POST-only MU gate and private curl configs."""
import argparse
import json
from pathlib import Path
import secrets
import time


def php_string(value):
    return "'" + value.replace('\\', '\\\\').replace("'", "\\'") + "'"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='New private local directory')
    parser.add_argument('--remote-private-dir', required=True, help='Precreated private directory outside the remote document root')
    parser.add_argument('--ttl', type=int, default=900)
    args = parser.parse_args()
    if not args.remote_private_dir.startswith('/') or args.ttl < 1 or args.ttl > 3600:
        parser.error('Use an absolute remote directory and TTL of 1..3600 seconds')
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    token = secrets.token_hex(32)
    expiry = int(time.time()) + args.ttl
    remote = args.remote_private_dir.rstrip('/')
    bootstrap = '''<?php
/** Plugin Name: Temporary gated autoload audit */
declare(strict_types=1);
if (!defined('ABSPATH') || PHP_SAPI === 'cli' || ($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST'
    || time() > EXPIRY || !hash_equals(TOKEN, (string) ($_SERVER['HTTP_X_AUTOLOAD_AUDIT_TOKEN'] ?? ''))) {
    return;
}
$auditMode = $_SERVER['HTTP_X_AUTOLOAD_AUDIT_MODE'] ?? 'inventory';
if (!in_array($auditMode, ['inventory', 'observe', 'wrap'], true) || defined('AUTOLOAD_AUDIT_OUTPUT')) {
    return;
}
$auditOutput = @realpath(PRIVATE_DIR);
$auditRoot = realpath(ABSPATH);
if ($auditOutput === false || $auditRoot === false || $auditOutput === $auditRoot
    || str_starts_with($auditOutput, $auditRoot . '/') || !is_writable($auditOutput)) {
    header('X-Autoload-Audit-Status: blocked-output');
    return;
}
header('X-Autoload-Audit-Status: active-' . $auditMode);
define('AUTOLOAD_AUDIT_OUTPUT', $auditOutput);
define('AUTOLOAD_AUDIT_MODE', $auditMode);
define('AUTOLOAD_AUDIT_LABEL', preg_replace('/[^a-zA-Z0-9_-]/', '_', substr((string) ($_SERVER['HTTP_X_AUTOLOAD_AUDIT_LABEL'] ?? 'diagnostic'), 0, 80)));
define('AUTOLOAD_AUDIT_METRIC_LIMIT', 50000);
require $auditOutput . '/collector.php';
unset($auditMode, $auditOutput, $auditRoot);
'''.replace('EXPIRY', str(expiry)).replace('TOKEN', php_string(token), 1).replace('PRIVATE_DIR', php_string(remote))
    # Replace only the literal token argument, never the header-name identifier.
    (args.output / '000-autoload-audit.php').write_text(bootstrap)
    (args.output / '000-autoload-audit.php').chmod(0o600)
    for mode in ('inventory', 'observe', 'wrap'):
        config = args.output / f'{mode}.curl'
        config.write_text(f'header = "X-Autoload-Audit-Token: {token}"\nheader = "X-Autoload-Audit-Mode: {mode}"\n')
        config.chmod(0o600)
    (args.output / 'session.json').write_text(json.dumps({'expires_unix': expiry, 'remote_private_dir': remote}, indent=2) + '\n')
    print(json.dumps({'directory': str(args.output), 'expires_unix': expiry, 'bootstrap': '000-autoload-audit.php', 'configs': ['inventory.curl', 'observe.curl', 'wrap.curl']}))


if __name__ == '__main__':
    main()

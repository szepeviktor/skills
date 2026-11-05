#!/usr/bin/env python3
"""Exercise collector behavior in fresh isolated PHP processes, without WordPress."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch
import contextlib
import io

from analyze import summarize
import benchmark


FIXTURE = r'''<?php
declare(strict_types=1);
final class FixtureLoader {
    private static array $registered = [];
    public function __construct(private string $root, private bool $winner) { self::$registered[$root . ($winner ? '/vendor-b' : '/vendor-a')] = $this; }
    public static function getRegisteredLoaders(): array { return self::$registered; }
    public function getClassMap(): array { return ['AuditGhost' => $this->root . '/missing.php', 'AuditGood' => $this->root . ($this->winner ? '/good.php' : '/other.php')]; }
    public function getPrefixesPsr4(): array { return ['Audit\\' => [$this->root . '/missing-directory']]; }
    public function isClassMapAuthoritative(): bool { return false; }
    public function loadClass(string $class): void {
        if ($class === 'AuditThrows') { throw new RuntimeException('not retained'); }
        if ($class === 'AuditGood' && $this->winner) { usleep(1000); require $this->root . '/good.php'; }
        if ($class === 'AuditNested') { class_exists('AuditNestedMissing'); }
    }
}
$root = __DIR__;
final class PrivateStaticLoader {
    public static function register(): void { spl_autoload_register([self::class, 'load']); }
    private static function load(string $class): void { if ($class === 'AuditPrivateStatic') { eval('class AuditPrivateStatic {}'); } }
}
final class PrivateInstanceLoader {
    public function register(): void { spl_autoload_register([$this, 'load']); }
    private function load(string $class): void { if ($class === 'AuditPrivateInstance') { eval('class AuditPrivateInstance {}'); } }
}
PrivateStaticLoader::register();
(new PrivateInstanceLoader())->register();
$first = new FixtureLoader($root, false);
$second = new FixtureLoader($root, true);
spl_autoload_register([$first, 'loadClass']);
spl_autoload_register([$second, 'loadClass']);
$originals = spl_autoload_functions();
require $argv[1];
if (getenv('AUTOLOAD_AUDIT_MODE') === 'inventory' && spl_autoload_functions() !== $originals) { throw new RuntimeException('inventory mutated queue'); }
if (getenv('AUTOLOAD_AUDIT_MODE') === 'observe' && array_slice(spl_autoload_functions(), 0, count($originals)) !== $originals) { throw new RuntimeException('observe mutated original callbacks'); }
class_exists('AuditGhost'); class_exists('AuditGhost'); class_exists('AuditGood');
class_exists('AuditNested');
if (!class_exists('AuditPrivateStatic') || !class_exists('AuditPrivateInstance')) { throw new RuntimeException('private loaders broken'); }
try { class_exists('AuditThrows'); throw new LogicException('exception swallowed'); } catch (RuntimeException $e) {}
$late = static function (string $class): void { if ($class === 'AuditLate') { eval('class AuditLate {}'); } };
spl_autoload_register($late);
class_exists('AuditLate'); // tail is displaced: must not record false unresolved.
$collector->checkpoint('test_late');
register_shutdown_function(static function (): void { class_exists('AuditShutdownMissing'); });
echo "fixture-ok\n";
'''


def main():
    collector = Path(__file__).with_name('collector.php').resolve()
    with tempfile.TemporaryDirectory(prefix='autoload-audit-test-') as temporary:
        root = Path(temporary)
        fixture = root / 'fixture.php'
        fixture.write_text(FIXTURE)
        (root / 'good.php').write_text('<?php class AuditGood {}\n')
        (root / 'other.php').write_text('<?php // alternate provider, deliberately not executed\n')
        for mode in ('inventory', 'wrap', 'observe'):
            env = {**os.environ, 'AUTOLOAD_AUDIT_OUTPUT': str(root), 'AUTOLOAD_AUDIT_MODE': mode, 'AUTOLOAD_AUDIT_LABEL': mode}
            run = subprocess.run(['php8.5', str(fixture), str(collector)], env=env, capture_output=True, text=True)
            assert run.returncode == 0, (run.stdout, run.stderr)
            assert run.stdout == 'fixture-ok\n', run.stdout
        reports = [json.loads(path.read_text()) for path in root.glob('autoload-*.json')]
        assert len(reports) == 3
        for report in reports:
            snap = report['snapshots'][-1]
            assert snap['phase'] == 'php_shutdown_deferred'
            assert snap['duplicate_count'] == 1
            assert snap['provider_disagreement_count'] == 1
            assert all(loader['missing_count'] == 1 for loader in snap['loaders'])
        wrapped = next(report for report in reports if report['mode'] == 'wrap')
        observed = next(report for report in reports if report['mode'] == 'observe')
        assert not observed['metrics']
        assert {u['class']: u['count'] for u in observed['unresolved']} == {u['class']: u['count'] for u in wrapped['unresolved']}
        missing = {entry['class']: entry['count'] for entry in wrapped['unresolved']}
        assert missing['AuditGhost'] == 2
        assert missing['AuditShutdownMissing'] == 1
        assert 'AuditLate' not in missing
        assert wrapped['tail_coverage_gaps'] >= 1
        assert any(m['exceptions'].get('RuntimeException') for m in wrapped['metrics'])
        assert any(m['class'] == 'AuditGood' and m['resolved'] and m['inclusive_ns'] >= 1000000 for m in wrapped['metrics'])
        assert all(0 <= m['exclusive_ns'] <= m['inclusive_ns'] for m in wrapped['metrics'])
        assert any(m['class'] == 'AuditNested' and m['exclusive_ns'] < m['inclusive_ns'] for m in wrapped['metrics'])
        assert not next(report for report in reports if report['mode'] == 'inventory')['metrics']
        result = summarize(root)
        assert len(result['groups']) == 3 and not result['input_errors']
        group = next(g for g in result['groups'] if g['mode'] == 'wrap')
        assert any(f['type'] == 'missing' for f in group['findings'])
        assert group['finding_counts']['duplicates'] == 1
        assert any(u['class'] == 'AuditGhost' and u['count'] == 2 for u in group['unresolved'])
        compact = next(g for g in summarize(root, top=1)['groups'] if g['mode'] == 'wrap')
        assert len(compact['classes']) == 1 and compact['metric_pair_count'] > 1
        assert compact['totals']['calls'] == sum(m['calls'] for m in wrapped['loader_totals'])
        assert len({m['loader_source']['vendor_dir'] for m in group['loader_totals'] if 'vendor_dir' in m['loader_source']}) == 2
        observer_group = next(g for g in result['groups'] if g['mode'] == 'observe')
        assert observer_group['totals'] is None and not observer_group['timing_available']
        assert all(u['observed_class_callback_exclusive_ns'] is None for u in observer_group['unresolved'])
        # Evidence limits must truncate transparently without changing loading.
        env.update(AUTOLOAD_AUDIT_MODE='wrap', AUTOLOAD_AUDIT_LIMIT='1', AUTOLOAD_AUDIT_METRIC_LIMIT='1', AUTOLOAD_AUDIT_MAP_LIMIT='1')
        run = subprocess.run(['php8.5', str(fixture), str(collector)], env=env, capture_output=True, text=True)
        assert run.returncode == 0, run.stderr
        limited = next(json.loads(path.read_text()) for path in root.glob('autoload-*.json')
                       if json.loads(path.read_text())['limits']['evidence'] == 1)
        assert limited['dropped_metric_events'] > 0
        assert sum(m['calls'] for m in limited['loader_totals']) == sum(m['calls'] for m in wrapped['loader_totals'])
        assert sum(m['calls'] for m in wrapped['loader_totals']) == sum(m['calls'] for m in wrapped['metrics'])
        assert len({m['source']['vendor_dir'] for m in wrapped['loader_totals'] if 'vendor_dir' in m['source']}) == 2
        assert any(loader['truncated'] for snap in limited['snapshots'] for loader in snap['loaders'])
        (root / 'declarations.php').write_text(r'''<?php
namespace First { class Thing {} interface Contract {} trait Shared {} enum State { case OK; }
$anonymous = new class {}; $constant = Thing::class;
if (false) { class Conditional {} }
}
namespace { class GlobalThing {} }
namespace Second { class Thing {} }
''')
        (root / 'duplicate.php').write_text('<?php namespace FIRST; class THING {}\n')
        scanner = collector.with_name('scan.php')
        run = subprocess.run(['php8.5', str(scanner), str(root)], capture_output=True, text=True)
        assert run.returncode == 0, run.stderr
        scan = json.loads(run.stdout)
        assert len(scan['declarations']['first\\thing']) == 2
        assert all(key in scan['declarations'] for key in ('first\\contract', 'first\\shared', 'first\\state', 'first\\conditional', 'globalthing', 'second\\thing'))
        assert not any('anonymous' in key for key in scan['declarations'])
        assert any(d['normalized_class'] == 'first\\thing' and all(e['sha256'] for e in d['declarations']) for d in scan['duplicates'])
        # Benchmark mechanics: warmups and HTTP errors excluded, nearest-rank p95.
        output = root / 'benchmark.json'
        responses = [subprocess.CompletedProcess([], 0, text) for text in ('200 .001 .002', '200 .002 .003', '200 .004 .005', '500 .010 .020')]
        with patch('sys.argv', ['benchmark.py', 'http://example.invalid', '--label', 'test', '--method', 'POST', '--warmup', '1', '--count', '3', '--output', str(output)]), \
             patch('benchmark.shutil.which', return_value='/fake/curl_chrome145'), \
             patch('benchmark.subprocess.run', side_effect=responses) as mocked_run, contextlib.redirect_stdout(io.StringIO()):
            assert benchmark.main() == 1
        assert all(call.args[0][call.args[0].index('--request') + 1] == 'POST' for call in mocked_run.call_args_list)
        assert all(call.args[0][call.args[0].index('--data') + 1] == '' for call in mocked_run.call_args_list)
        data = json.loads(output.read_text())
        assert len(data['samples']) == 2 and len(data['errors']) == 1
        assert data['total_ms'] == {'median': 4.0, 'p95': 5.0}
        assert data['started_unix_ns'] <= data['finished_unix_ns']
        # A mislabeled/cache-served A/B response must fail, and stop immediately.
        for actual, expected_exit in [('enabled', 0), ('control', 1)]:
            def transport(command, **kwargs):
                Path(command[command.index('--dump-header') + 1]).write_text(f'HTTP/2 200\r\nX-Autoload-Express-Benchmark: {actual}\r\n\r\n')
                return subprocess.CompletedProcess(command, 0, '200 .002 .003')
            with patch('sys.argv', ['benchmark.py', 'http://example.invalid', '--label', 'header-test', '--warmup', '0', '--count', '2',
                                    '--expect-header', 'X-Autoload-Express-Benchmark: enabled', '--output', str(output)]), \
                 patch('benchmark.shutil.which', return_value='/fake/curl_chrome145'), \
                 patch('benchmark.subprocess.run', side_effect=transport) as mocked_run, contextlib.redirect_stdout(io.StringIO()):
                assert benchmark.main() == expected_exit
            assert mocked_run.call_count == (2 if expected_exit == 0 else 1)
        # Deployment gate: wrong token and GET must not activate collection.
        package = root / 'package'
        site = root / 'site'
        site.mkdir()
        subprocess.run(['python3', str(collector.with_name('prepare.py')), '--output', str(package), '--remote-private-dir', str(root)], check=True, capture_output=True)
        import re
        token = re.search(r'Token: ([a-f0-9]+)', (package / 'inventory.curl').read_text())[1]
        gate_fixture = root / 'gate.php'
        gate_fixture.write_text("<?php define('ABSPATH', __DIR__ . '/site/'); $_SERVER['REQUEST_METHOD'] = getenv('TEST_METHOD'); $_SERVER['HTTP_X_AUTOLOAD_AUDIT_TOKEN'] = getenv('TEST_TOKEN'); require $argv[1];")
        # Gate requires collector.php in the configured private output directory.
        (root / 'collector.php').write_text(collector.read_text())
        count_before = len(list(root.glob('autoload-*.json')))
        for method, supplied in [('GET', token), ('POST', 'wrong'), ('POST', token)]:
            run = subprocess.run(['php8.5', str(gate_fixture), str(package / '000-autoload-audit.php')],
                                 env={**os.environ, 'TEST_METHOD': method, 'TEST_TOKEN': supplied}, capture_output=True, text=True)
            assert run.returncode == 0, run.stderr
        assert len(list(root.glob('autoload-*.json'))) == count_before
        # Simulate a web SAPI for the remaining admission checks; actual CLI must stay disabled.
        simulated = package / 'simulated-web.php'
        simulated.write_text((package / '000-autoload-audit.php').read_text().replace("PHP_SAPI === 'cli'", 'false'))
        for method, supplied in [('GET', token), ('POST', 'wrong'), ('POST', token)]:
            run = subprocess.run(['php8.5', str(gate_fixture), str(simulated)],
                                 env={**os.environ, 'TEST_METHOD': method, 'TEST_TOKEN': supplied}, capture_output=True, text=True)
            assert run.returncode == 0, run.stderr
        assert len(list(root.glob('autoload-*.json'))) == count_before + 1
        # Request-scoped plugin control must not disable optimization for other traffic.
        ab_package = root / 'ab-package'
        subprocess.run(['python3', str(collector.with_name('prepare_plugin_ab.py')), '--output', str(ab_package)], check=True, capture_output=True)
        ab_token = re.search(r'Token: ([a-f0-9]+)', (ab_package / 'control.curl').read_text())[1]
        plugin = ab_package / 'viktors-autoload-express'
        plugin.mkdir()
        (plugin / 'viktors-autoload-express.php').write_text("<?php $GLOBALS['ab_loaded'] = true;")
        ab_fixture = root / 'ab-fixture.php'
        ab_fixture.write_text("<?php define('ABSPATH', __DIR__ . '/site/'); $_SERVER['REQUEST_METHOD'] = 'POST'; $_SERVER['HTTP_X_AUTOLOAD_EXPRESS_BENCH_TOKEN'] = getenv('TEST_TOKEN'); $_SERVER['HTTP_X_AUTOLOAD_EXPRESS_BENCH_MODE'] = getenv('TEST_MODE'); require $argv[1]; echo isset($GLOBALS['ab_loaded']) ? 'loaded' : 'skipped';")
        for bootstrap, supplied, mode, expected in [
            ('viktors-autoload-express.php', ab_token, 'control', 'skipped'),
            ('viktors-autoload-express.php', ab_token, 'enabled', 'loaded'),
            ('viktors-autoload-express.php', 'wrong', 'control', 'loaded'),
            ('smoke-bootstrap.php', 'wrong', 'enabled', 'skipped'),
            ('smoke-bootstrap.php', ab_token, 'enabled', 'loaded'),
        ]:
            run = subprocess.run(['php8.5', str(ab_fixture), str(ab_package / bootstrap)],
                                 env={**os.environ, 'TEST_TOKEN': supplied, 'TEST_MODE': mode}, capture_output=True, text=True)
            assert run.returncode == 0 and run.stdout == expected, (bootstrap, run.stdout, run.stderr)
    print('PASS: inventory, wrapping, nested timing, exceptions, shutdown, late loaders, missing maps, collisions, source scanner, analyzer, caps and benchmark statistics.')


if __name__ == '__main__':
    main()

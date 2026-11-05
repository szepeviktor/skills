<?php
/**
 * Plugin Name: Autoload Audit Collector (temporary)
 * Description: Private request autoload diagnostics. Remove after collection.
 */
declare(strict_types=1);

namespace Viktor\AutoloadAudit;

final class Collector
{
    public const VERSION = '2026-11-04.6';
    private array $wrappers = [];
    private array $snapshots = [];
    private array $metrics = [];
    private array $loaderTotals = [];
    private array $pathCache = [];
    private array $directoryCache = [];
    private array $unresolved = [];
    private array $stack = [];
    private int $dropped = 0;
    private int $coverageGaps = 0;
    private int $collectorNs = 0;
    private string $phase = 'mu_start';
    private \Closure $tail;
    private int $started;
    private string $startedUtc;
    private int $limit;
    private int $mapLimit;
    private int $metricLimit;
    private string $mode;

    public static function setting(string $key, string $default = ''): string
    {
        return (string) (defined($key) ? constant($key) : (getenv($key) ?: $default));
    }

    public function __construct(private string $output)
    {
        $this->started = hrtime(true);
        $this->startedUtc = gmdate('c');
        $this->limit = max(1, (int) self::setting('AUTOLOAD_AUDIT_LIMIT', '2000'));
        $this->mapLimit = max(1, (int) self::setting('AUTOLOAD_AUDIT_MAP_LIMIT', '100000'));
        $this->metricLimit = max(1, (int) self::setting('AUTOLOAD_AUDIT_METRIC_LIMIT', '50000'));
        $this->mode = self::setting('AUTOLOAD_AUDIT_MODE', 'inventory');
        $this->tail = function (string $class): void {
            $queue = spl_autoload_functions() ?: [];
            if (end($queue) !== $this->tail) {
                $this->coverageGaps++;
                return;
            }
            if (!self::exists($class)) {
                $key = strtolower($class);
                if (!isset($this->unresolved[$key])) {
                    if (count($this->unresolved) >= $this->limit) {
                        $this->dropped++;
                        return;
                    }
                    $this->unresolved[$key] = ['class' => $class, 'count' => 0, 'first_phase' => $this->phase, 'trace' => self::trace()];
                }
                $this->unresolved[$key]['count']++;
            }
        };
    }

    private static function exists(string $class): bool
    {
        return class_exists($class, false) || interface_exists($class, false) || trait_exists($class, false);
    }

    private static function trace(): array
    {
        $result = [];
        foreach (debug_backtrace(DEBUG_BACKTRACE_IGNORE_ARGS, 12) as $frame) {
            if (($frame['class'] ?? '') === self::class) {
                continue;
            }
            $result[] = array_intersect_key($frame, array_flip(['file', 'line', 'class', 'function', 'type']));
        }
        return $result;
    }

    private static function identity(mixed $callback): string
    {
        if (is_array($callback)) {
            return (is_object($callback[0]) ? get_class($callback[0]) . '#' . spl_object_id($callback[0]) : $callback[0]) . '::' . $callback[1];
        }
        return is_object($callback) ? get_class($callback) . '#' . spl_object_id($callback) : (string) $callback;
    }

    private function original(mixed $callback): mixed
    {
        return $this->wrappers[self::identity($callback)]['original'] ?? $callback;
    }

    private function pathInfo(string $path): array
    {
        if (!isset($this->pathCache[$path])) {
            $exists = @is_file($path);
            $this->pathCache[$path] = ['exists' => $exists, 'readable' => $exists && @is_readable($path),
                'canonical' => $exists ? (@realpath($path) ?: $path) : $path];
        }
        return $this->pathCache[$path];
    }

    private function source(mixed $callback): array
    {
        try {
            $r = is_array($callback) ? new \ReflectionMethod($callback[0], $callback[1])
                : (is_string($callback) && str_contains($callback, '::') ? new \ReflectionMethod(...explode('::', $callback, 2))
                    : (is_object($callback) && !$callback instanceof \Closure ? new \ReflectionMethod($callback, '__invoke') : new \ReflectionFunction($callback)));
            $source = ['symbol' => $r->getName(), 'file' => $r->getFileName() ?: null, 'line' => $r->getStartLine() ?: null];
            if (is_array($callback) && is_object($callback[0])) {
                $loader = $callback[0];
                $source['callback_class'] = get_class($loader);
                if (is_callable([$loader, 'getRegisteredLoaders'])) {
                    try {
                        foreach ($loader::getRegisteredLoaders() as $vendor => $registered) {
                            if ($registered === $loader) {
                                $source['vendor_dir'] = $vendor;
                                break;
                            }
                        }
                    } catch (\Throwable $error) {
                        $source['registry_error'] = get_class($error);
                    }
                }
            }
            return $source;
        } catch (\Throwable $e) {
            return ['reflection_error' => get_class($e)];
        }
    }

    private function method(mixed $callback): \ReflectionMethod
    {
        if (is_array($callback)) {
            return new \ReflectionMethod($callback[0], $callback[1]);
        }
        if (is_string($callback) && str_contains($callback, '::')) {
            return new \ReflectionMethod(...explode('::', $callback, 2));
        }
        return new \ReflectionMethod($callback, '__invoke');
    }

    private function removeCallback(mixed $callback): void
    {
        if (is_callable($callback)) {
            spl_autoload_unregister($callback);
            return;
        }
        // SPL can contain private/protected methods registered in their declaring scope.
        // PHP rechecks visibility on unregister; operate in that same scope.
        $scope = $this->method($callback)->getDeclaringClass()->getName();
        $remove = \Closure::bind(static fn (): bool => spl_autoload_unregister($callback), null, $scope);
        if ($remove === null || !$remove()) {
            throw new \RuntimeException('Cannot unregister scoped autoloader');
        }
    }

    private function wrap(mixed $original): \Closure
    {
        $id = self::identity($original);
        $source = $this->source($original);
        $invoke = $original;
        if (!is_callable($original)) {
            $object = is_array($original) && is_object($original[0]) ? $original[0] : (is_object($original) ? $original : null);
            $invoke = $this->method($original)->getClosure($object);
        }
        $this->loaderTotals[$id] ??= ['loader' => $id, 'source' => $source, 'calls' => 0, 'misses' => 0, 'resolved' => 0,
            'inclusive_ns' => 0, 'exclusive_ns' => 0, 'exceptions' => 0];
        $wrapper = function (string $class) use ($invoke, $id, $source): mixed {
            $phase = $this->phase;
            $depth = count($this->stack);
            $this->stack[] = 0;
            $start = hrtime(true);
            $exception = null;
            try {
                return $invoke($class);
            } catch (\Throwable $e) {
                $exception = get_class($e);
                throw $e;
            } finally {
                $elapsed = hrtime(true) - $start;
                $children = array_pop($this->stack);
                if ($depth > 0) {
                    $this->stack[$depth - 1] += $elapsed;
                }
                $resolved = self::exists($class);
                $selfNs = max(0, $elapsed - $children);
                $total = &$this->loaderTotals[$id];
                $total['calls']++;
                $total[$resolved ? 'resolved' : 'misses']++;
                $total['inclusive_ns'] += $elapsed;
                $total['exclusive_ns'] += $selfNs;
                $total['exceptions'] += (int) ($exception !== null);
                unset($total);
                $key = $id . ':' . strtolower($class) . ':' . $phase;
                if (!isset($this->metrics[$key]) && count($this->metrics) < $this->metricLimit) {
                    $this->metrics[$key] = ['loader' => $id, 'source' => $source, 'class' => $class, 'phase' => $phase,
                        'calls' => 0, 'misses' => 0, 'resolved' => 0, 'exceptions' => [], 'inclusive_ns' => 0, 'exclusive_ns' => 0, 'max_ns' => 0];
                }
                if (isset($this->metrics[$key])) {
                    $m = &$this->metrics[$key];
                    $m['calls']++;
                    $m[$resolved ? 'resolved' : 'misses']++;
                    $m['inclusive_ns'] += $elapsed;
                    $m['exclusive_ns'] += $selfNs;
                    $m['max_ns'] = max($m['max_ns'], $elapsed);
                    if ($exception !== null) {
                        $m['exceptions'][$exception] = ($m['exceptions'][$exception] ?? 0) + 1;
                    }
                } else {
                    $this->dropped++;
                }
            }
        };
        $this->wrappers[self::identity($wrapper)] = ['original' => $original, 'wrapper' => $wrapper];
        return $wrapper;
    }

    public function checkpoint(string $phase): void
    {
        $start = hrtime(true);
        $this->phase = $phase;
        $queue = spl_autoload_functions() ?: [];
        $detailPhases = explode(',', self::setting('AUTOLOAD_AUDIT_DETAIL_PHASES', 'mu_start,plugins_loaded,wp_loaded,wp_shutdown_start,wp_shutdown_end,php_shutdown_deferred'));
        $detailed = in_array($phase, $detailPhases, true);
        $snapshot = ['phase' => $phase, 'inventory_scope' => $detailed ? 'full' : 'queue_only', 'elapsed_ns' => $start - $this->started, 'queue' => [], 'loaders' => [], 'duplicates' => [], 'provider_disagreements' => []];
        $providers = [];
        foreach ($queue as $position => $callback) {
            if ($callback === $this->tail) {
                continue;
            }
            $original = $this->original($callback);
            $id = self::identity($original);
            $snapshot['queue'][] = ['position' => $position, 'actual' => self::identity($callback), 'original' => $id,
                'wrapped' => $callback !== $original, 'externally_callable' => is_callable($original), 'source' => $this->source($original)];
            if (!$detailed || !is_array($original) || !is_object($original[0]) || $original[1] !== 'loadClass' || !is_callable([$original[0], 'getClassMap'])) {
                continue;
            }
            $loader = $original[0];
            try {
                $map = $loader->getClassMap();
                $info = ['id' => $id, 'map_count' => count($map), 'examined' => 0, 'missing_count' => 0, 'unreadable_count' => 0, 'missing' => [], 'unreadable' => [], 'rules' => []];
                foreach ($map as $class => $path) {
                    if ($info['examined'] >= $this->mapLimit) {
                        break;
                    }
                    $info['examined']++;
                    if (!is_string($path)) {
                        continue;
                    }
                    $pathInfo = $this->pathInfo($path);
                    if (!$pathInfo['exists']) {
                        $info['missing_count']++;
                        if (count($info['missing']) < $this->limit) {
                            $info['missing'][] = ['class' => $class, 'file' => $path];
                        }
                    } elseif (!$pathInfo['readable']) {
                        $info['unreadable_count']++;
                        if (count($info['unreadable']) < $this->limit) {
                            $info['unreadable'][] = ['class' => $class, 'file' => $path];
                        }
                    }
                    $normalized = strtolower($class);
                    $providers[$normalized][$pathInfo['canonical']][] = $id;
                }
                $info['truncated'] = count($map) > $info['examined'];
                foreach (['getPrefixesPsr4', 'getPrefixes', 'getFallbackDirsPsr4', 'getFallbackDirs'] as $method) {
                    if (!is_callable([$loader, $method])) {
                        continue;
                    }
                    $rules = $loader->$method();
                    $total = 0;
                    foreach ($rules as $prefix => $directories) {
                        foreach ((array) $directories as $directory) {
                            $total++;
                            if ($total <= $this->limit) {
                                $this->directoryCache[$directory] ??= @is_dir($directory);
                                $info['rules'][$method][] = ['prefix' => is_int($prefix) ? null : $prefix, 'directory' => $directory, 'exists' => $this->directoryCache[$directory]];
                            }
                        }
                    }
                    $info['rule_counts'][$method] = $total;
                }
                foreach (['isClassMapAuthoritative', 'getUseIncludePath', 'getApcuPrefix'] as $method) {
                    if (is_callable([$loader, $method])) {
                        $info['flags'][$method] = $loader->$method();
                    }
                }
                $snapshot['loaders'][] = $info;
            } catch (\Throwable $e) {
                $snapshot['loaders'][] = ['id' => $id, 'inspection_error' => get_class($e)];
            }
        }
        $snapshot['duplicate_count'] = 0;
        $snapshot['provider_disagreement_count'] = 0;
        foreach ($providers as $class => $paths) {
            if (count($paths) > 1) {
                $snapshot['duplicate_count']++;
                if (count($snapshot['duplicates']) < $this->limit) {
                    $loadedKind = self::exists($class) ? ((new \ReflectionClass($class))->isInternal() ? 'internal' : 'user') : 'not_loaded';
                    $snapshot['duplicates'][] = ['class' => $class, 'loaded_kind' => $loadedKind, 'providers' => $paths];
                }
            }
            if (self::exists($class)) {
                $r = new \ReflectionClass($class);
                $winner = $r->getFileName();
                foreach (array_keys($paths) as $path) {
                    if ($winner && $path !== $this->pathInfo($winner)['canonical']) {
                        $snapshot['provider_disagreement_count']++;
                        if (count($snapshot['provider_disagreements']) < $this->limit) {
                            $snapshot['provider_disagreements'][] = ['class' => $class, 'loaded_file' => $winner, 'mapped_file' => $path];
                        }
                    }
                }
            }
        }
        $this->snapshots[] = $snapshot;
        if ($this->mode === 'wrap') {
            // Rebuild only at explicit checkpoints; preserve current order, including late prepends.
            // Prepare invokers before mutating the queue, including private callbacks.
            $replacement = [];
            foreach ($queue as $callback) {
                if ($callback !== $this->tail) {
                    $replacement[] = isset($this->wrappers[self::identity($callback)]) ? $callback : $this->wrap($callback);
                }
            }
            foreach ($queue as $callback) {
                $this->removeCallback($callback);
            }
            foreach ($replacement as $callback) {
                spl_autoload_register($callback);
            }
            spl_autoload_register($this->tail);
        } elseif ($this->mode === 'observe') {
            // Preserve all application callback identities and their relative order.
            if (in_array($this->tail, $queue, true)) {
                spl_autoload_unregister($this->tail);
            }
            spl_autoload_register($this->tail);
        }
        $this->collectorNs += hrtime(true) - $start;
    }

    public function finish(): void
    {
        $lastError = error_get_last();
        $this->checkpoint('php_shutdown_deferred');
        $report = ['schema_version' => 1, 'collector_version' => self::VERSION, 'request_id' => bin2hex(random_bytes(12)), 'label' => self::setting('AUTOLOAD_AUDIT_LABEL', 'unlabeled'),
            'mode' => $this->mode, 'php' => PHP_VERSION, 'sapi' => PHP_SAPI, 'started_utc' => $this->startedUtc,
            'elapsed_ns' => hrtime(true) - $this->started, 'collector_ns' => $this->collectorNs,
            'limits' => ['evidence' => $this->limit, 'metric_pairs' => $this->metricLimit, 'map_per_loader' => $this->mapLimit],
            'memory' => ['peak_bytes' => memory_get_peak_usage(true), 'limit' => ini_get('memory_limit')],
            'filesystem_sampling' => ['policy' => 'first observation per path per request', 'unique_file_paths' => count($this->pathCache), 'unique_directory_paths' => count($this->directoryCache)],
            'loader_totals' => array_values($this->loaderTotals),
            'dropped_metric_events' => $this->dropped, 'tail_coverage_gaps' => $this->coverageGaps,
            'last_error' => $lastError ? array_intersect_key($lastError, array_flip(['type', 'file', 'line'])) : null,
            'snapshots' => $this->snapshots, 'metrics' => array_map(static function (array $metric): array {
                $metric['exceptions'] = (object) $metric['exceptions'];
                return $metric;
            }, array_values($this->metrics)), 'unresolved' => array_values($this->unresolved)];
        $json = json_encode($report, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE | JSON_THROW_ON_ERROR);
        $path = $this->output . '/autoload-' . $report['request_id'] . '.json';
        $temporary = tempnam($this->output, '.audit-');
        if ($temporary === false) {
            error_log('[autoload-audit] Cannot create report');
            return;
        }
        @chmod($temporary, 0600);
        if (file_put_contents($temporary, $json . "\n") === false || !rename($temporary, $path)) {
            @unlink($temporary);
            error_log('[autoload-audit] Cannot publish report');
        }
    }
}

$output = Collector::setting('AUTOLOAD_AUDIT_OUTPUT');
if ($output !== '' && str_starts_with($output, '/') && is_dir($output) && is_writable($output)) {
    $collector = new Collector(rtrim($output, '/'));
    $collector->checkpoint('mu_start');
    if (function_exists('add_action')) {
        foreach (['muplugins_loaded', 'plugin_loaded', 'network_plugin_loaded', 'plugins_loaded', 'after_setup_theme', 'init', 'wp_loaded', 'wp', 'template_redirect', 'admin_init', 'rest_api_init'] as $hook) {
            add_action($hook, static function () use ($collector, $hook): void { $collector->checkpoint($hook); }, PHP_INT_MAX, 0);
        }
        add_action('shutdown', static function () use ($collector): void { $collector->checkpoint('wp_shutdown_start'); }, PHP_INT_MIN, 0);
        add_action('shutdown', static function () use ($collector): void { $collector->checkpoint('wp_shutdown_end'); }, PHP_INT_MAX, 0);
    }
    register_shutdown_function(static function () use ($collector): void {
        register_shutdown_function([$collector, 'finish']);
    });
}

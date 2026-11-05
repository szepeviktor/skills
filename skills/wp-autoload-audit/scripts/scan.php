<?php
/** Offline declaration scan: tokenize trusted PHP directories without executing files. */
declare(strict_types=1);

if (PHP_SAPI !== 'cli' || $argc < 2) {
    fwrite(STDERR, "Usage: php8.5 scan.php DIRECTORY [DIRECTORY ...] > declarations.json\n");
    exit(2);
}

$declarations = [];
$errors = [];
$seen = [];
$files = 0;
$limit = max(1, (int) (getenv('AUTOLOAD_AUDIT_SCAN_LIMIT') ?: 100000));
$truncated = false;
$types = [T_CLASS => 'class', T_INTERFACE => 'interface', T_TRAIT => 'trait', T_ENUM => 'enum'];
foreach (array_slice($argv, 1) as $root) {
    if (!is_dir($root)) {
        $errors[] = ['directory' => $root, 'error' => 'not_a_directory'];
        continue;
    }
    try {
        $iterator = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($root, FilesystemIterator::SKIP_DOTS));
        foreach ($iterator as $file) {
            if ($file->isLink() || !$file->isFile() || strtolower($file->getExtension()) !== 'php') {
                continue;
            }
            $path = $file->getRealPath();
            if ($path === false || isset($seen[$path])) {
                continue;
            }
            if ($files >= $limit) {
                $truncated = true;
                break 2;
            }
            $seen[$path] = true;
            $files++;
            $source = @file_get_contents($path);
            if ($source === false) {
                $errors[] = ['file' => $path, 'error' => 'unreadable'];
                continue;
            }
            $tokens = token_get_all($source);
            $namespace = '';
            $namespaceLevel = null;
            $level = 0;
            $previous = null;
            for ($i = 0, $count = count($tokens); $i < $count; $i++) {
                $token = $tokens[$i];
                if (is_array($token) && in_array($token[0], [T_WHITESPACE, T_COMMENT, T_DOC_COMMENT], true)) {
                    continue;
                }
                // Interpolation braces also have a closing literal brace.
                if ($token === '{' || (is_array($token) && in_array($token[0], [T_CURLY_OPEN, T_DOLLAR_OPEN_CURLY_BRACES], true))) {
                    $level++;
                } elseif ($token === '}') {
                    if ($namespaceLevel === $level) {
                        $namespace = '';
                        $namespaceLevel = null;
                    }
                    $level--;
                } elseif (is_array($token) && $token[0] === T_NAMESPACE) {
                    $namespace = '';
                    for ($j = $i + 1; $j < $count; $j++) {
                        $part = $tokens[$j];
                        if ($part === ';' || $part === '{') {
                            $namespaceLevel = $part === '{' ? $level + 1 : null;
                            break;
                        }
                        if (is_array($part) && in_array($part[0], [T_STRING, T_NAME_QUALIFIED, T_NS_SEPARATOR], true)) {
                            $namespace .= $part[1];
                        }
                    }
                    // Leave delimiter to be processed so namespace braces retain their depth.
                    $i = $j - 1;
                } elseif (is_array($token) && isset($types[$token[0]]) && $previous !== T_DOUBLE_COLON) {
                    for ($j = $i + 1; $j < $count; $j++) {
                        $next = $tokens[$j];
                        if (is_array($next) && in_array($next[0], [T_WHITESPACE, T_COMMENT, T_DOC_COMMENT], true)) {
                            continue;
                        }
                        if (is_array($next) && $next[0] === T_STRING) {
                            $name = ($namespace !== '' ? $namespace . '\\' : '') . $next[1];
                            $declarations[strtolower($name)][] = ['class' => $name, 'kind' => $types[$token[0]], 'file' => $path, 'line' => $token[2]];
                        }
                        break;
                    }
                }
                $previous = is_array($token) ? $token[0] : $token;
            }
        }
    } catch (Throwable $error) {
        $errors[] = ['directory' => $root, 'error' => get_class($error)];
    }
}
$duplicates = [];
foreach ($declarations as $name => $entries) {
    if (count($entries) < 2) {
        continue;
    }
    foreach ($entries as &$entry) {
        $entry['sha256'] = @hash_file('sha256', $entry['file']) ?: null;
    }
    unset($entry);
    $duplicates[] = ['normalized_class' => $name, 'declarations' => $entries];
}
echo json_encode(['schema_version' => 1, 'files_scanned' => $files, 'truncated' => $truncated, 'errors' => $errors,
    'declarations' => $declarations, 'duplicates' => $duplicates,
    'note' => 'Lexical candidates including conditional declarations; never proof of runtime availability. Symlinks skipped; no PHP files executed. Hashes compare whole files, not class semantics.'],
    JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE | JSON_THROW_ON_ERROR) . "\n";
exit($errors || $truncated ? 1 : 0);

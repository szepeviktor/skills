# Autoloader source review

Use this mode when asked to read, assess or explain loader implementations. Runtime collection and benchmarking are separate tasks: do not deploy a collector merely to review available source.

## Identify the actual callbacks

Start with an existing web-request inventory when available. Record its route, checkpoint, timestamp, enabled optimization plugins and coverage. WP-CLI inventory is a useful fallback but contains CLI-only loaders and can omit web-only registrations; label that limitation. Deduplicate repeated lifecycle snapshots by callback identity without merging distinct loader instances.

Locate each callback's implementation using recorded source metadata or Reflection. Follow helpers that choose paths, select versions, generate code or include files. A thin forwarding callback is not the complete resolver. Preserve source snapshots and line numbers; record plugin/package versions or source hashes when useful.

Describe implementation and resolution rules separately:

- Composer instance, handwritten loader, version-coordinating loader, dynamic class generator, or forwarding wrapper.
- Explicit classmap, PSR-4, PSR-0/underscore convention, custom filename rules, or combinations.

“Custom” does not mean “not PSR-4” or poor quality. Composer callbacks can be classmap-only; non-Composer loaders can implement PSR-4 correctly. Use the vendor-directory registry for Composer ownership, not the file defining its shared ClassLoader implementation. When counting, state whether categories overlap and separate CLI/instrumentation/optimization-plugin additions from original site loaders.

## Inspect behavior

Focus on reachable logic and concrete consequences rather than assigning generic style penalties.

| Area | Useful checks |
| --- | --- |
| Scope | Reject unrelated names before filesystem work. Check namespace or legacy-prefix boundaries, not substring presence. Preserve all intentionally supported class families and dependency exceptions. |
| Path mapping | Strip the leading prefix once; do not replace its occurrences inside later namespace/class segments. Check separators, case conventions, CamelCase/acronym rules, fallback joins and precedence. A non-PSR filename scheme can still be consistent and correct. |
| Loading | Distinguish a file being included from the requested class/interface/trait/enum actually being declared. Inspect aliases, conditional declarations, function-only files and repeated lookups. Plain include/require is not automatically a defect; assess possible repeated execution. |
| Misses | Identify repeated file probes, broad suffix rules, directory walks and cache behavior. Negative caching can be inappropriate when files may appear during the same request, such as an in-place upgrade. Do not infer milliseconds or syscall counts from source. |
| Error handling | Inspect missing/unreadable files, swallowed exceptions, partial execution and retry behavior. Distinguish deliberate fallback behavior from lost diagnostics. |
| Dynamic generation | Check binding validation, accurate class_exists results, filename collisions, output directory errors, checked writes and atomic publication. A class_exists probe can itself generate code; do not probe production casually. |
| Registration | Check duplicate registration, prepend/reorder behavior and callback identity. Distinguish claimed order in comments from actual SPL arguments. |

Do not report class_exists() inside an autoload callback as infinite recursion without reproducing it: PHP guards re-entry for the symbol currently being resolved. Passing false can still make the intent clearer. Likewise, inspect helpers such as wp_normalize_path() before claiming that namespace separators are never converted.

For a suspicious rule, state the triggering class name, selected path and expected declaration. Check whether the triggering class/file exists in the installed package before claiming a current production failure. A synthetic valid name can establish a general mapping defect without establishing that shipped classes are affected.

## Reproduce without changing the application

Use minimal isolated PHP fixtures with copied loader code and the smallest necessary helpers. Keep generated files in private temporary directories; do not bootstrap WordPress, connect to its database or execute arbitrary discovered plugin files. Reset SPL callbacks between independent cases. Preserve exceptions and warning evidence.

Use a normal valid lookup as a control where practical. Examples of useful behavioral checks:

- A foreign namespace is declined without executing a candidate fixture file.
- A namespace token repeated inside a short class name is preserved in the resulting path.
- A class at an existing fallback location actually loads.
- A missing service binding does not create a facade class.
- A scope-mismatched request does not include a file declaring another FQCN.

Use the requested PHP runtime, and verify version-sensitive behavior on the target runtime if available. Record which versions were actually tested. If a concurrency or partial-write failure was only inferred from code, label it as a risk rather than a reproduced race. Read-only review does not authorize production code changes, arbitrary class probes, cache invalidation or plugin toggles.

## Report and upstream follow-up

Cover every requested callback, including well-written ones. Give a short assessment of code quality and logical correctness, evidence paths/lines, owner and proposed correction. Prefer qualitative judgments with reasons over unexplained scores. Separate:

- Reproduced logic defects in isolated fixtures.
- Production failures actually observed on a named route/phase.
- Unmeasured performance candidates or concurrency risks.
- Maintainability concerns and intentional compatibility compromises.

For source-only findings, timing and live invocation count are **not measured**; do not fabricate them to satisfy the runtime report format. Explain whether an optimization map merely bypasses the callback on hits or actually fixes the underlying defect. Never treat bypassing an erroneous loader as repairing it.

When given an upstream link, inspect the current repository and compare the relevant code before attributing the installed defect to upstream. Check composer.json, package source metadata and ignored/generated vendor directories: the maintainable fix may belong to a framework dependency rather than the plugin repository. Distinguish unavailable/private sources from verified public code and link the verified source.

When asked for a copyable issue or support post, save plain text at the requested location. Match the requested language and length. If the user wants three concise sections, use: observed behavior and source location; expected behavior/correction; reproduction and limits. State what was tested and do not turn synthetic failures into production incidents. Preparing a report does not authorize publishing it or contacting maintainers.

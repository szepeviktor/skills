# Skills

My agent skills for Claude Code, OpenAI Codex and other compatible AI agents.

## Available skills

### `karpathy-guidelines`

Guidelines for writing and reviewing code with clear assumptions, simple solutions,
focused changes, and verifiable results.

### `business-owner-review`

Review web apps, SaaS products, ecommerce sites, client portals, admin panels,
internal tools, and business applications from a business owner perspective.

It focuses on:

- revenue and pricing risk
- customer understanding
- trust and compliance exposure
- operational friction
- retention and growth opportunities
- business-facing language and tone

### `auto-anush`

Universal ecommerce checkout checker for state-dependent checkout defects.

Use it for:

- cart and checkout flow audits in the browser
- reproducing price, VAT, shipping, and payment recalculation bugs
- checking whether field changes incorrectly alter totals or methods
- capturing checkout snapshots and diffs across state mutations
- correlating checkout regressions with browser console errors

### `consent-management-audit`

Web consent management and CMP audit for cookie banners, tracking services,
stored preferences, network requests, console errors, multilingual consent text,
and broken consent modals.

Use it for:

- before-consent, accept, reject, revoke, and reload behavior checks
- service-by-service tracking and consent enforcement review
- cookie, localStorage, sessionStorage, IndexedDB, network, and console evidence
- multilingual consent message and policy-link checks
- desktop and mobile consent modal integrity

### `english-article-proofreader`

Proofread English articles for grammar, spelling, punctuation, clarity,
consistency, structure, and citation issues without fact-checking or debating
the author's opinions.

See the [skill workflow](skills/english-article-proofreader/SKILL.md).

### `laravel-principal-engineer`

Front-door Laravel guidance for broad, ambiguous, or cross-cutting work.

Use it for:

- general Laravel development
- vague requests where the Laravel subsystem is not obvious yet
- code review and refactoring
- architecture decisions
- feature planning
- situations where the user does not know Laravel terminology

The skill prioritizes these guardrails:

- prefer official Laravel conventions over generic PHP patterns
- map the request to the correct Laravel subsystem
- choose the simplest Laravel-native solution first
- avoid invented Laravel APIs and assumptions
- use narrower Laravel skills when a specific subsystem becomes clear

### `larastan-preflight-reviewer`

Review Laravel Eloquent model `casts()` methods, `Attribute` accessor/mutator methods,
and relationship methods before Larastan/PHPStan runs.

### `laravel-http-interface`

Laravel HTTP-layer guidance for routes, controllers, requests, responses,
middleware, session, CSRF, URLs, and Blade-facing boundaries.

### `laravel-validation-and-security`

Laravel validation and security guidance for Form Requests, authorization,
authentication, password flows, email verification, hashing, encryption, and
token or session security.

### `laravel-database-and-eloquent`

Laravel database guidance for query builder, migrations, seeding, Eloquent
models, relationships, pagination, serialization, factories, resources, casts,
and N+1 issues.

### `laravel-application-architecture`

Laravel architecture guidance for the service container, service providers,
facades, contracts, configuration, logging, error handling, helpers, lifecycle,
and deciding where code belongs across Laravel layers.

### `laravel-async-and-integrations`

Laravel async and integration guidance for jobs, queues, events, listeners,
broadcasting, mail, notifications, file storage, HTTP client, scheduling,
processes, rate limiting, cache, search, and side-effect-heavy workflows.

### `laravel-testing-and-quality`

Laravel testing guidance for feature tests, unit tests, HTTP tests, database
testing, factories, mocking, fakes, assertions, regression coverage, and test
design.

### `typos-triage`

Context-aware `typos` setup and spelling triage.

Use it for:

- creating or refining `.typos.toml`
- checking hidden dotfiles while excluding generated, vendored, or copied code
- running `typos` through the repository's normal tool environment
- fixing real typos with context instead of blind replacement
- placing false positives in the narrowest suitable `typos` setting

### `wp-autoload-audit`

Review WordPress PHP autoloaders or collect request-level evidence about loader
order, unresolved lookups, stale classmaps, and duplicate class providers.

Use it for:

- source reviews and isolated reproductions of loader defects
- web-request inventories, lifecycle snapshots, and callback timing
- offline declaration scans without executing scanned PHP files
- assessing Viktor's Autoload Express with separate cold and warm measurements

Example requests:

```text
Use $wp-autoload-audit to review this plugin's autoload callbacks and reproduce mapping defects in isolation.
Use $wp-autoload-audit to analyze these existing autoload JSON reports and rank the findings.
Use $wp-autoload-audit to collect a bounded inventory on my test WordPress site.
```

Source review needs no collector deployment. Runtime collection requires PHP
8.1+ and a private writable output directory. Wrapper mode changes callback
identities; use an isolated environment or an explicitly authorized diagnostic
run. Benchmarking also needs an installed supported browser curl. Installation
or activation of the optimization plugin requires explicit authorization.

See the [skill workflow](skills/wp-autoload-audit/SKILL.md),
[source review guidance](skills/wp-autoload-audit/references/code-review.md), and
[measurement limits](skills/wp-autoload-audit/references/measurement.md).

### `wp-incident-response`

Investigate and recover a compromised WordPress or WooCommerce site, including
unauthorized accounts, injected content, webshells, and stolen credentials.

Use it for:

- reconstructing an evidence-backed incident timeline and possible entry point
- investigating persistence in files, configuration, scheduled tasks, and the DB
- reviewing sessions, application passwords, SSO, and WooCommerce API access
- planning authorized containment, cleanup, credential revocation, and recovery
- checking affected integrations and recording remaining evidence gaps

Example requests:

```text
Use $wp-incident-response to investigate this suspected compromise using read-only evidence collection.
Use $wp-incident-response to review these logs and suspicious files and build an incident timeline.
Use $wp-incident-response to prepare a recovery plan that preserves evidence and checks WooCommerce integration dependencies.
```

Investigation begins with read-only collection unless changes are already
authorized. Available host access, logs, backups, and trusted package sources
determine coverage. WordPress bootstrap can execute compromised code, even with
plugins and themes skipped. Cleanup, credential changes, integration calls, and
reopening must stay within the user's authorized scope. This skill is intended
for incident response rather than routine plugin audits or general hardening.

See the [skill workflow](skills/wp-incident-response/SKILL.md),
[investigation checklist](skills/wp-incident-response/references/investigation.md),
and [recovery guidance](skills/wp-incident-response/references/recovery.md).

### `wp-plugin-compatibility-check`

WordPress plugin compatibility auditing across core, PHP, themes, WooCommerce,
multilingual plugins, caching plugins, builders, and other active
dependencies.

It focuses on:

- minimum version requirements
- changelog-based compatibility evidence
- plugin ecosystem-specific compatibility signals
- WooCommerce template overrides in custom themes
- real interoperability risk instead of metadata-only assumptions

### `wp-plugin-woes-audit`

Audit WordPress plugins for intrusive or unnecessary administrator behavior
and operational risk.

It focuses on:

- onboarding wizards, advertisements, promotions, and feedback prompts
- remote tracking, consent, payloads, and retry behavior
- admin menu clutter, notices, and changelog discoverability
- license-validation failures and vendor-service dependencies
- core, Pro, add-on, and integration version conflicts

### `wp-plugin-structure-guardrails`

WordPress plugin structure and bootstrap discipline.

It does **not** design product features.

The skill prioritizes these structural guardrails:

- no global constants for routine runtime state
- no global helper functions
- no namespace-less classes
- no manual require/include sprawl
- no side effects in included files
- no immediate execution outside explicit bootstrap orchestration
- no conditional class/function declarations

## Installation

Point Codex at the skill directory:

```text
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/karpathy-guidelines
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/business-owner-review
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/auto-anush
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/consent-management-audit
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/english-article-proofreader
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/laravel-principal-engineer
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/larastan-preflight-reviewer
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/laravel-http-interface
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/laravel-validation-and-security
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/laravel-database-and-eloquent
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/laravel-application-architecture
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/laravel-async-and-integrations
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/laravel-testing-and-quality
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/typos-triage
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/wp-autoload-audit
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/wp-incident-response
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/wp-plugin-compatibility-check
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/wp-plugin-woes-audit
$skill-installer install https://github.com/szepeviktor/skills/tree/master/skills/wp-plugin-structure-guardrails
```

For Claude Code:

```text
/plugin marketplace add szepeviktor/skills
/plugin install karpathy-guidelines@szepeviktor-skills
/plugin install business-owner-review@szepeviktor-skills
/plugin install auto-anush@szepeviktor-skills
/plugin install consent-management-audit@szepeviktor-skills
/plugin install english-article-proofreader@szepeviktor-skills
/plugin install laravel-principal-engineer@szepeviktor-skills
/plugin install larastan-preflight-reviewer@szepeviktor-skills
/plugin install laravel-http-interface@szepeviktor-skills
/plugin install laravel-validation-and-security@szepeviktor-skills
/plugin install laravel-database-and-eloquent@szepeviktor-skills
/plugin install laravel-application-architecture@szepeviktor-skills
/plugin install laravel-async-and-integrations@szepeviktor-skills
/plugin install laravel-testing-and-quality@szepeviktor-skills
/plugin install typos-triage@szepeviktor-skills
/plugin install wp-plugin-compatibility-check@szepeviktor-skills
/plugin install wp-plugin-woes-audit@szepeviktor-skills
/plugin install wp-plugin-structure-guardrails@szepeviktor-skills
```

## Refactoring

Use this prompt.

```
Use the wp-plugin-structure-guardrails skill and refactor this plugin to conform to it.
Change the code directly, preserve behavior, and summarize the structural violations you fixed.
```

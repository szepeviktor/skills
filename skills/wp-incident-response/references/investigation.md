# Investigation reference

Use only the sections relevant to the current incident, but maintain a coverage record for all surfaces. Suggested fields: surface, evidence/source, finding, confidence, access limitation, next action. Prefer targeted queries and excerpts to whole-file or whole-database dumps.

Bound collection by account, indicator, time window, row count and output size. Prefer counts and selected metadata to complete user lists or raw session records. Redact passwords, tokens, session identifiers and other secrets before tool output is emitted. Narrow or paginate large results so evidence is not silently truncated.

## 1. Establish context and preserve chronology

- Discover actual document root, account home, shared hosting relationships, web server, PHP runtime/SAPI, database/schema prefix, WordPress/WooCommerce versions, multisite status, maintenance mechanism, and relevant backups. Do not assume `wp_`, a PHP version, or a local CLI tool exists remotely.
- Identify access/error logs, rotated archives, PHP errors, SSH/control-panel authentication, WAF/security-plugin events, WooCommerce logs, mail/provider logs, and available audit trails. Record retention gaps and rotation boundaries.
- Normalize UTC, access-log offsets, WordPress timezone, DB date fields, and provider times. Preserve original timestamps alongside conversions. File mtime is mutable; DB table CREATE_TIME can reflect restore/rebuild. Neither independently establishes entry time.
- Correlate login responses/redirects with account session records, authenticated admin requests, plugin upload/activation, nonce use, REST user creation, application-password activity, and subsequent file requests. A 200/302 alone does not prove login or identify the user. Session metadata helps attribution but is attacker-modifiable.
- Work backward from the first confirmed attacker action to earlier authentication requests. Correlate attempts both per IP and across multiple IPs. Separate the first observed attempt from the total observed attempt count; state retention gaps and missing POST-body limits rather than implying complete coverage.
- For installation performed with administrator access, reconstruct the supported sequence: login, nonce acquisition, REST actions, application-password creation/use, plugin upload, activation, file-manager use and webshell access. These are possible stages, not an assumed sequence. A plugin used after administrator access is not automatically a vulnerable entry point.
- User IDs and registration dates do not by themselves prove an account is new or malicious. Distinguish existing accounts, duplicate/lookalike usernames, email changes, and new accounts using historical backups/logs when available. Do not infer identity solely from an email-shaped username.
- Track IP, user agent, account ID, endpoint, status, and time; an IP or user-agent match is corroboration, not identity proof. Redact credentials from query strings and headers before presenting log excerpts.
- Look for order/customer exports, paginated API retrieval, backups/config downloads, content creation, and credential/permission changes. Access logs generally do not show request bodies; explain what cannot be reconstructed.

## 2. Web server and PHP configuration

- Review virtual hosts, includes, aliases, rewrites, handler mappings, `.htaccess`, `.user.ini`, `php.ini`, PHP-FPM pool overrides, and relevant parent directories. Check auto_prepend_file, auto_append_file, PHP configuration scan paths and environment, unexpected code loaders, and altered access rules.
- Check whether uploads, cache, backup, quarantine, temporary, or sibling directories can execute PHP or are publicly served. Apache `.htaccess` rules do not establish equivalent protection under nginx/PHP-FPM. CLI PHP configuration may differ from the serving FPM pool.
- Inspect system/user cron, hosting scheduler, WordPress cron and Action Scheduler, systemd timers if accessible, account startup files, SSH authorized keys, and hosting/deployment hooks within scope. Shared account access may put sibling sites and configuration secrets at risk.
- Determine how maintenance is enforced and whether it covers REST, login, cron, and direct PHP files. WordPress maintenance files can expire; file presence does not prove active maintenance. Requesting a public page executes application code and can have side effects; respect strict read-only constraints.

## 3. Files and code persistence

- Inventory core, plugins, themes, MU plugins, drop-ins, wp-config.php and included files, uploads, cache, temporary folders, webroot/parent bootstrap files, hidden files and symlinks. Review custom snippets and code-execution plugins, including snippets stored in the DB.
- Search focused time windows and known indicators, then broaden when evidence warrants it. Include `.php`, `.phtml`, `.phpN`, extensionless files, misleading image names, and PHP code in unexpected locations. Decode suspicious data only as inert data; do not evaluate it or fetch remote payloads.
- Trace suspicious entry points to how they are reached: auto-prepend, include, plugin activation, MU loading, scheduled task, web request, or DB hook. Static indicators such as eval/base64/hex/XOR are leads; legitimate libraries can match them.
- Compare core to the exact release/locale and repository plugins to the installed version's trusted checksums. Where tools execute WP code or create caches, use an authorized environment or offline trusted package comparison instead. Record skipped/unavailable packages: private, premium, custom plugins and themes require trusted originals. A checksum failure is a difference to explain; a pass does not cover uploads, configuration or DB content.
- Establish plugin provenance from trusted files for the exact version, correlated installation events, and static inspection of added endpoints and embedded payloads. An official-looking name or plugin header does not prove authenticity.
- Do not label a hosting MU plugin, signed remote administration endpoint, SSO bridge, or custom deployment hook malicious from its name alone. Inspect its provenance, authorization/signature validation, key ownership, exposure, and evidence of use. Conversely, a familiar filename is not proof of legitimacy.
- Read malicious code for secondary persistence: recreated users/app passwords, hidden includes, DB inserts, restored plugins, alternate webshell locations, scheduled callbacks, and remote update URLs. Never activate recovered malware to observe behavior.

## 4. Database options, content and structures

- Inspect both per-site options and network options where applicable. Prioritize active_plugins, role definitions, cron, administrator email/URL changes, autoloaded loaders, injected HTML/JS, redirects, remote payload URLs, page-builder templates, custom-code/snippet options, and plugin-specific automation/configuration. Do not print secret-bearing option values indiscriminately.
- Search post_content, excerpts, revisions, postmeta, widgets, navigation, reusable blocks, builder data and relevant custom tables for confirmed indicators, scripts/iframes, SEO spam, hidden links and loaders. Legitimate HTML also matches; compare context/history. A post may have a forged/backdated post_date, so correlate with logs and authorship.
- Inventory tables and compare with schema documentation, installed plugin code and known backups. Unknown names, unexpected prefixes, recently rebuilt tables, or residual plugin tables are not automatically malicious. Table creation times alone cannot prove a new attacker-created table. Include views when unexpected definitions/DEFINERs suggest persistence or data access.
- Inspect the current schema's INFORMATION_SCHEMA.EVENTS, ROUTINES and TRIGGERS, plus SHOW CREATE definitions when accessible. Read-only example, using the established connection/database:

  ```sql
  SELECT EVENT_NAME, STATUS, DEFINER, EVENT_DEFINITION
    FROM information_schema.EVENTS WHERE EVENT_SCHEMA = DATABASE();
  SELECT ROUTINE_NAME, ROUTINE_TYPE, DEFINER, ROUTINE_DEFINITION
    FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA = DATABASE();
  SELECT TRIGGER_NAME, EVENT_OBJECT_TABLE, EVENT_MANIPULATION,
         ACTION_TIMING, DEFINER, ACTION_STATEMENT
    FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA = DATABASE();
  SHOW VARIABLES LIKE 'event_scheduler';
  SHOW GRANTS FOR CURRENT_USER;
  ```

  EVENT is a scheduled DB task. ROUTINE is a stored PROCEDURE or FUNCTION. TRIGGER runs on table INSERT/UPDATE/DELETE. Definitions can contain secrets; inspect without indiscriminate output. Empty metadata results under limited privileges are not proof of absence; note schema/privilege scope. A disabled event scheduler does not show that no events exist. Inspect DB accounts/grants and broader schemas only within authorized access.
- Never repair serialized options with blind SQL string replacement; length fields and plugin invariants matter. Avoid loading serialized objects from untrusted evidence with PHP unserialize.

## 5. Users and independent authentication paths

- Map all applicable entry paths: wp-login.php, WooCommerce /my-account/, custom login pages, XML-RPC, application passwords, SSO and remote administration. For each path, verify the actual coverage of CAPTCHA, two-factor authentication and rate limiting from configuration/code and available evidence. Protection on one login page does not establish protection on other paths.
- Inventory users with ID, login, email, registration date, roles/capabilities, multisite super-admin status, and unexpected per-site capability meta. Validate privileged role definitions and user-specific capabilities; role labels alone are insufficient. Compare against legitimate business accounts without deleting ownership/history prematurely.
- Review password-reset access, reset-key metadata, administrator email and compromised mailboxes. Distinguish login passwords from app passwords, REST consumer keys, SSO tokens and one-time login links.
- Inspect WP_Session_Tokens metadata and actual sessions without exposing token material. A session row may be empty or expired. Preserve useful session attribution before revocation if authorized.
- Inspect WP_Application_Passwords entries through trusted code or safe structural inspection. Count actual credentials rather than `_application_passwords` rows: an empty serialized array is zero credentials. Inventory UUID/name/creation/last-use metadata as available; never dump stored credential hashes. Last-use metadata can be delayed or incomplete.
- Review WordPress salts/keys and their exposure, reset links, one-time-login plugins, hosting login links and WPSimply SSO. Trace who can mint/redeem tokens, expiry/single-use enforcement, signing secrets/public keys, provider account sessions and revocation mechanisms. Salts or password changes do not necessarily invalidate external SSO or existing one-time links.
- Inspect control-panel, SSH/SFTP, deployment and backup access, connected identity providers and mail accounts when in scope. Preserve a working trusted recovery path before proposing broad revocation.

## 6. WooCommerce and outbound integrations

- Inspect `<prefix>woocommerce_api_keys` for key_id, user_id, description, permissions, truncated_key and last_access. Do not retrieve consumer_key/consumer_secret for reports. Join users/capabilities to identify deleted, blocked, roleless, overprivileged or compromised owners. NULL last_access is not proof a key is safe or unnecessary.
- Inspect webhook IDs, status, topic, owner, redacted destination, API version, retry/failure state, and secret presence. A destination query can contain a secret. Trace ownership in installed WooCommerce source: payload construction may run with the webhook owner's permissions. A roleless owner can cause authorization-error payloads.
- Compare outbound delivery attempts with provider responses and subsequent inbound API calls. A provider's HTTP 200 acknowledges a request, not complete business processing; a 403 product/order read can independently block the integration. Distinguish outgoing webhook delivery from incoming API access.
- Interpret last_access using installed implementation and site timezone; it usually signals API use, not successful import of a specific order. Do not treat webhook pending flags or a recent request as proof of order synchronization. A failed response alone does not identify which side caused it.
- Inventory outbound provider credentials stored in options/config/environment: payment, billing, shipping, CRM/email, marketing, storage, backup, SMTP and identity services. Code execution can expose secrets without leaving a credential-read log. Report scope of possible exposure separately from observed use. Include attacker-added webhook destinations or changed provider accounts.

## Evidence pitfalls from real recovery work

- Disabling a password does not revoke existing sessions, application passwords, Woo consumer keys or SSO.
- Removing an administrator role can also break legitimate integrations owned by that user. Check dependencies before changing roles and recheck them afterward.
- A DB row left behind after revocation may be an empty container, not a surviving credential.
- A newly created support/admin account and a previously existing compromised account can use similar email-shaped logins; keep their IDs separate.
- SQL privileges, unavailable logs, unchecked premium packages, and mutable timestamps bound the strength of any conclusion.

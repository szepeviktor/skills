# Recovery reference

Apply only changes the user has authorized. Use installed code/CLI help to confirm available APIs and commands; do not invent WP-CLI subcommands. Keep secrets out of command-line arguments and output where practical. Follow the user's local shell conventions without assuming those tools exist on the remote host.

## Choose containment proportionate to the incident

For ongoing abuse, present the concrete containment action and its business impact. Preserve evidence as permitted before destructive cleanup, but do not delay already-authorized urgent containment merely to complete an exhaustive audit.

Maintenance mode is not a complete access block. Consider hosting/network access control for the actual entry point when authorized. Identify recovery access, affected checkout/payment callbacks, legitimate operators, cron and integration needs before blocking them. Do not automatically bring a maintenance site online after cleanup.

## Revoke each access path deliberately

| Surface | Recovery action to consider | Verification and limits |
| --- | --- | --- |
| Login passwords | Reset privileged/affected accounts or explicitly block password authentication | Preserve one trusted recovery account. Assigning the literal invalid stored hash `!` differs from setting the password to `!`; normal password setters hash it into a usable password. Confirm authentication behavior against installed code/plugins. |
| Password reset | Restrict reset for explicitly selected accounts, using a narrowly scoped MU filter if requested | `allow_password_reset` does not cover every admin/CLI/plugin/SSO change path. Test normal recovery policy and keep an authorized recovery route. |
| Sessions | Revoke WP_Session_Tokens for the requested users or all users | Verify actual remaining tokens, not just meta-row counts; include multisite scope. This logs out legitimate users. |
| Application passwords | Delete affected/all credentials through WP_Application_Passwords APIs or supported CLI | Verify actual credential arrays are empty. Deletion of users/meta rows is not required just to revoke these credentials. |
| Woo REST keys | Revoke exposed keys; change owner only for a valid integration whose credential is retained intentionally | An owner change does not rotate an exposed consumer secret. Verify owner, least privileges, affected consumers and independent API access. |
| Roles/capabilities | Remove unauthorized capabilities; give legitimate staff the least sufficient role | Roleless users still exist. Check custom capabilities, super-admin access and integrations owned by those users. Preserve content/order attribution. |
| WordPress salts | Rotate when indicated and authorized | Invalidates relevant cookie/nonces, but is not a replacement for password, app-password, consumer-key or SSO revocation. |
| One-time login / WPSimply SSO | Invalidate applicable tokens, signing material or provider sessions through supported mechanisms | A WP password reset may leave the hosting identity path working. Distinguish public verification keys from secret signing material; coordinate hosting access. |
| Hosting/SSH/DB/deployment | Revoke affected credentials/keys, remove unauthorized access, rotate exposed secrets | Coordinate config changes and active clients; do not lock out recovery or break the site by updating only one side. |
| Outbound provider APIs | Rotate exposed credentials with the provider and update the authorized integration | Include payment, CRM, SMTP, backups and other reachable secrets. Verify the provider-side old credential is revoked. |

Do not rotate new secrets into code while an active attacker still has access without an explicit containment/recovery rationale. Confirm the scope of potential secret exposure and prioritize accordingly.

## Clean persistence and repair the entry point

- Quarantine identified malware outside served paths, with evidence metadata retained as authorized. Remove its bootstrap hooks, scheduled tasks, recreated accounts/credentials, DB loaders, content injection and additional payloads. Cleaning only the first file allows persistence to return.
- Restore altered code from trusted exact-version sources or a verified clean backup. A backup predating discovery may already be compromised. Fix or remove the demonstrated vulnerable component/access path, then update supported software within the requested scope.
- Preserve legitimate custom/hosting functions after provenance checks. Do not delete every eval match, unknown DB table, MU plugin or SSO bridge.
- Treat a malicious post and its revisions/meta, an injected option, and a file loader as separate artifacts; verify each one. Use serialization-aware APIs in a trusted environment for complex values.
- After bootstrap code is trusted and execution is authorized, use WordPress APIs where hooks/cache consistency matter. Direct DB credential or role changes can leave caches stale; verify from a fresh process and invalidate only the relevant caches as authorized. Do not bootstrap a known-compromised app merely for convenience.
- Preserve the distinction between the user's manual steps and verified server state. Read back rows/files and actual credential contents after “done,” without repeating an already completed mutation.

## Repair integrations without unintended business actions

- Before role/owner changes, identify Woo API keys and webhook owners tied to the account. Choose a legitimate owner with sufficient effective capabilities, usually a dedicated integration account with minimal privileges rather than a blanket administrator grant. A shop_manager role can be sufficient for many Woo tasks, but verify the actual endpoints and custom permissions.
- Change only the requested key/webhooks, read back the new owner, and verify unchanged permissions/destination/secret where relevant without revealing secrets. Do not substitute ownership transfer for rotation when a key may be exposed.
- After trusting code and obtaining execution authorization, inspect payload construction locally when useful. It can execute plugin filters; avoid sending anything as part of a read-only check. Confirm real order data versus REST error payloads.
- Replaying a webhook can create duplicate CRM records, mail, fulfillment or billing actions. Require existing authorization for the exact event/order and destination. Once authorized, send the intended event once, record delivery status and duration, and stop to investigate failures instead of retrying blindly.
- Verify delivery logs, incoming provider API requests/statuses, and provider-side outcome if access permits. Report partial evidence accurately: accepted webhook, failed API read, or confirmed imported order. Redact destination query tokens and signatures.

## Reopen and monitor

Before proposing reopening, make unresolved items explicit: initial-access mitigation, removed persistence, credential revocation, trusted code verification including skipped packages, effective roles, SSO/login recovery, and required commerce integrations. Agree on any accepted limitations instead of declaring certainty that cannot be supported.

Verify maintenance state through its actual mechanism, then perform only authorized functional checks. Avoid real payment, order creation, email delivery and external workflow calls without appropriate scope. Check checkout/payment callbacks, scheduled jobs, outbound mail and integrations where affected.

Offer proportionate ongoing monitoring for new admins/capability changes, recreated app passwords, file changes, suspicious auth/REST activity and outbound destinations. Recommend suitable 2FA for privileged interactive accounts, supported updates and least privilege based on the environment; verify current official documentation when choosing products or version-specific behavior.

The final incident record should identify the supported initial-access sequence, unknowns, affected accounts/data, evidence retained, actions and verification, integration state, and remaining work. If customer/order data was accessed, distinguish confirmed reads from suspected export and flag applicable incident-response obligations for the owner to assess with qualified support; do not invent a legal conclusion.

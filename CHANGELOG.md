# Changelog

## v0.14.0 — 2026-12-07 — SDK 6.18.1 `needs_human` Auth Contract & Panel Redesign

### Added
- **SDK 6.18.1 `needs_human` Auth Contract** (`wp_client.py`, `handlers_connect.py`, `handlers_read.py`, `handlers_publish.py`, `handlers_wp_cli.py`) — mapped HTTP 401 to `AUTH_EXPIRED` and added structured `needs_human` (`kind="means"`) guidance for missing site connections (`WP_SITE_NOT_CONNECTED`, `WP_NO_SITES_CONNECTED`), missing SSH configuration (`WP_SSH_NOT_CONFIGURED`), and WordPress REST HTTP 401/403 auth/permission errors.
- **Test Coverage** (`tests/test_needs_human_and_panels.py`) — unit tests covering structured `needs_human` payloads and redesigned sidebar/center panels.

### Changed
- **Panel Redesign (`panels.py`)** — upgraded sidebar and center panels with 100% deployer-safe DUI components: sticky action bar, empty-state onboarding card, health/updates `ui.Stats`, connection attention `ui.Alert`, auth-mode `ui.Badge` indicators (`REST`, `SSH`, `REST+SSH`), searchable site list, card-wrapped connect form, and enriched site health headers with quick Refresh & SSH controls.
- **Dependencies & Manifest** — bumped version to `0.14.0`, pinned `imperal-sdk>=6.18.1`, and rebuilt `imperal.json`.

## v0.13.1 — 2026-12-07 — SDK 6.18.1 Alignment & Manifest Rebuild

### Changed
- **SDK 6.18.1 compliance** — rebuilt `imperal.json` against `imperal-sdk` 6.18.1 (0 errors, 0 warnings, 0 DUI prop issues) and fixed stale `requirements.txt` pin (`imperal-sdk==6.5.3` → `imperal-sdk>=6.13.0`).
- **Verification** — re-verified full 215-test suite against `imperal-sdk` 6.18.1.

## v0.13.0 — 2026-11-28 — Content Inspection, Comment Moderation, Theme Management & Multi-tab DUI

### Added
- **Content Inspection & Retrieval** (`handlers_read.py`, `models.py`) — `get_post` and `get_page` tools with support for both REST and WP-CLI over SSH execution.
- **Content & Comment Management** (`handlers_read.py`, `handlers_publish.py`, `models.py`) — `delete_post`, `create_page`, `delete_page`, `moderate_comment`, and `delete_comment` with native preview confirmation gates (`confirm=False` previews actions; `confirm=True` commits changes).
- **Theme Management** (`handlers_read.py`, `handlers_wp_cli.py`, `models.py`) — `list_themes` and `manage_theme` for inspecting, activating, updating, and deleting themes via WP-CLI over SSH.
- **WP-CLI Subsystem Enhancements** (`wp_cli.py`, `handlers_wp_cli.py`) — robust parsing, error propagation, and CLI execution wrappers for single post/page fetch, deletion, comment moderation, and theme lifecycle.
- **Comprehensive Test Suite** (`tests/`) — full test coverage for all new read, publish, moderation, and theme management handlers with 215 tests passing.

### Changed
- **Version bump to 0.13.0** — synchronized `app.py`, `imperal.json`, and manifest with platform SDK 6.13.0 standards.
- **Multi-tab DUI Center Panel** (`panels.py`) — structured multi-tab layout with quick-action metrics, connection health diagnostics, and responsive tables.

## v0.12.0 — 2026-11-11 — Compact Metrics, Polished Cards & Connection Alerts

### Added
- **Compact Metrics Dashboard** (`panels.py`) — optimized layout for site health stats, PHP/WP versions, and active statuses.
- **Connection Lost Alerts** (`panels.py`) — high-visibility alert banner when site is unreachable with a one-click "Try again" retry action.
- **Polished Site Cards** (`panels.py`) — enhanced visual hierarchy and status badges for connected WordPress sites.

## v0.11.1 — 2026-11-10 — SDK 6.5.3 & Manifest category

### Changed

- **imperal-sdk 5.15.1 → 6.5.3** — bumped SDK requirement in `requirements.txt` and `imperal.json`.
- **Manifest category** — declared `"category": "cms"` for platform catalog indexing.

## v0.11.0 — 2026-09-07 — SDK 5.15.1, Omnisearch & SWR caching

### Added

- **Semantic Omnisearch (`@ext.search_provider`)** — registered `wp_sites` provider for Cmd+K search across connected sites.
- **Stale-While-Revalidate Caching** — added `stale_while_revalidate=True, cache_ttl=60` to sidebar panel for instant UI rendering.

### Changed

- **imperal-sdk 5.13.1 → 5.15.1** — bumped SDK requirement and regenerated manifest.

## v0.10.3 — 2026-08-31 — SDK 5.13.1

### Changed

- **imperal-sdk 5.9.22 → 5.13.1** — new gateway namespaces, unified
  callable catalog, tray/menu contributions, `tests/`-fixture deploy
  scan fix. No surface changes: none of the hand-rolled patterns the
  new SDK replaces (private-attribute client rebuilds, custom Back
  buttons, manual OAuth refresh) exists in this extension.

## v0.10.2 — 2026-08-16 — SDK 5.9.22

### Changed

- **Bumped `imperal-sdk` 5.9.12 → 5.9.22.** Diffed both wheels directly before
  touching the pin — every change on the way is additive and defaulted, and
  this module touches none of the changed surfaces. Zero behavior change.

## v0.10.1 — 2026-07-27 — Store reads: point lookups instead of scans

### Fixed

- **A site past row 100 was not slow to find — it was unfindable.** `_find_doc`
  read the first 100 rows and compared two possible key names in Python. Every
  per-site lookup goes through it, so beyond that point a site's credentials,
  SSH record and cache effectively ceased to exist while the site itself still
  appeared in listings. Now a `where=` point lookup.
- **`list_sites` and the skeleton reported a page size as a total.** Both used
  `len(<capped list>)`. Now a real server-side `store.count()`, and `list_sites`
  marks a truncated page through `EntityList.has_more` — the field was already
  there for exactly this, and a partial answer no longer reads like a complete
  one.

### Notes

- **The two key spellings are real, not legacy noise.** SITES stores the id
  under `id`; CREDS / CACHE / SSH_CREDS store it under `site_id`. The lookup
  honours both (two `where=` queries, `site_id` first as the majority case), and
  a test pins each — collapsing them to one key would break half the
  collections.
- **Why this is not cursor paging.** `Page` carries `cursor`/`has_more` and
  `StoreProtocol` advertises a `cursor=` argument, but the real client
  (`imperal_sdk/store/client.py`, SDK 5.9.12) accepts only `limit`, so page 2
  cannot be requested at all. Hence: `where=` for point lookups, `count()` for
  totals, and a named ceiling plus `has_more` for the one genuine list.
- 6 new tests, including a site placed past the old 100-row window. 215 total.

## v0.10.0 — 2026-07-27 — Bulk plugin management

### Added

- **`manage_plugins`** — activate / deactivate / update several plugins in one
  call. "Update all my plugins" was N separate calls before this.

### Notes

- **One WP-CLI command, not a fan-out — the opposite choice from the other
  extensions, for a concrete reason.** Every WP-CLI call here opens its own SSH
  session, so N plugins would mean N handshakes against what is often a shared
  host: far more expensive than the work itself, and a good way to look like a
  brute-force attempt to the host's fail2ban. WP-CLI accepts multiple slugs
  natively, so the batch is a single `wp plugin update a b c` over one session.
- **Unknown slugs abort the whole batch** rather than being skipped. Elsewhere
  a bad item fails on its own because each item is its own request; here there
  is exactly one command, and a caller who misspelled one slug in a deactivate
  list is far likelier to have the wrong list than to want the other nine done
  anyway. Every slug is still validated against the site's live plugin list
  first — same rule as `manage_plugin`, applied to the whole set.
- **No per-item rows in the result.** One command means one outcome; inventing
  per-plugin rows would imply a granularity the execution does not have. This
  is why it returns `BulkPluginActionResult` (slug list + single output) rather
  than the per-item shape the fanned-out batches use.
- Same explicit confirm-flow as `manage_plugin` for the destructive
  `deactivate`, with the preview naming every plugin in the list. 50-slug
  ceiling — past that, `run_wp_cli` with a flag is the right tool.

## v0.9.2 — 2026-07-27 — Skeleton freshness

### Changed
- Skeleton `ttl` 300s → 120s. Deliberately not the 60s used by our busier
  sections: the set of connected sites only changes on an explicit
  `connect_site` / `forget_site`, so the staleness risk is far lower than for
  counters that move on their own. What 300s did cost was the moment that
  matters most — right after connecting a site, the assistant could still
  claim none was connected for five minutes.

## v0.9.1 — 2026-07-19 — SDK 5.9.12

### Changed
- Bumped `imperal-sdk` pin `5.9.11` → `5.9.12` (5.9.10 file_sinks manifest
  contract, 5.9.11 `ui.FileUpload` widget, 5.9.12 internal shared-httpx-pool
  refactor for gateway-facing clients — none of this extension's code paths
  are affected; pure pin bump, no source changes needed).

## v0.9.0 — 2026-07-19 — `manage_plugin`, `purge_cache`, `run_wp_cli`: WP-CLI roadmap complete

### Added
- **`manage_plugin(site_id, plugin, action)`** — `activate`/`deactivate`/`update` a
  plugin via `wp plugin <action> <slug>` over SSH. `plugin` is validated against
  the site's **live** `list_plugins` result (never a hardcoded/guessed slug) —
  an unknown plugin gets a clear error instead of a blind command. `deactivate`
  is `action_type="destructive"` and carries **its own explicit two-step
  confirm-flow** (`confirm: bool` param) — the first call previews what would
  happen and changes nothing; only a second call with `confirm=true` executes.
  This does NOT rely on the platform's confirmation gate: confirmed in the SDK
  (`guards.py`/`tool_def.py`) that the gate is account-level, defaults OFF, and
  cannot be forced on by an extension — see `extensions/wp-site-connector.md`.
  `activate`/`update` self-confirm the same way but as `action_type="write"`.
- **`purge_cache(site_id, scope="all"|"front")`** — `action_type="write"`. Detects
  a supported cache plugin (LiteSpeed Cache) from the site's live plugin list
  before purging via `wp litespeed-purge <scope>` — reports clearly when no
  supported cache plugin is active/installed instead of a silent no-op.
- **`run_wp_cli(site_id, namespace, args, confirm)`** — generalized, namespace-
  allowlisted WP-CLI executor for anything not covered by the wrappers above
  (WooCommerce `wp wc`, ACF, Yoast, any third-party plugin's own namespace —
  works without extra code as long as the namespace is allowlisted). Three
  independent security layers, all in the new pure/unit-tested
  `wp_cli_policy.py` module: (1) namespace allowlist/blocklist — unknown
  namespaces are rejected, not just the hardcoded-dangerous ones (`eval`,
  `db`, `config`, `shell`...); (2) subcommand-level destructive classification
  **independent of namespace** — e.g. `user set-role`/`meta update
  wp_capabilities`/`*-delete --force` are forced destructive even though their
  namespace alone would only imply "write"; (3) global WP-CLI/SSH flag
  stripping (`--path=`, `--url=`, `--ssh=`, `--allow-root`, `--skip-plugins`,
  `--skip-themes`, `--skip-packages`) — never taken from user args, always
  set by us, closing a shared-hosting cross-site redirection risk. Own
  explicit confirm-flow identical in shape to `manage_plugin`'s. Rejected
  calls (bad namespace, bad subcommand, missing confirm) are audit-logged via
  `ctx.log` the same as successful ones — a security log that only records
  what succeeded would miss the interesting part.
- New `wp_cli_policy.py` — pure, side-effect-free security-logic module (no
  SSH, no I/O) so the namespace/subcommand/flag rules can be unit-tested in
  complete isolation from the transport layer. New `handlers_wp_cli.py`
  wiring the three new `@chat.function`s on top of the existing SSH
  transport helpers (`_cli_session`/`_run`/`_key_file`, unchanged).
- 47 new tests: 32 pure policy tests (`test_wp_cli_policy.py`) + 15
  handler-level tests (`test_wp_cli_handlers.py`) covering the confirm-flow,
  live-plugin validation, and that policy-rejected calls never reach SSH.
  **209/209 tests passing.** `imperal validate .` → 0 errors, 0 warnings,
  1 pre-existing info (V12, same as before — not new).

### Context
Completes the four-tool WP-CLI roadmap from `extensions/wp-site-connector.md`
(2026-07-18 spec + counter-review): `list_plugins` (v0.8.0) → `manage_plugin`
→ `purge_cache` → `run_wp_cli` (this release, all three). Plugin
install/delete and WordPress core update remain deliberately out of scope —
higher-risk operations to be scoped separately, per that same spec.

## v0.8.0 — 2026-07-19 — `list_plugins`: first step of the WP-CLI plugin-management roadmap

### Added
- `list_plugins(site_id)` — lists installed plugins on an SSH-connected site
  via `wp plugin list --format=json`: name, active/inactive status, version,
  and target version if an update is available. `action_type="read"`, no
  side effects, no confirm-flow needed.
- SSH-only by design: WordPress core's REST API has no plugin-listing
  endpoint without installing a companion REST-exposing plugin, so (unlike
  `list_posts`/`list_comments`/etc) there is no REST fallback path here —
  sites without SSH configured (`add_ssh`) get a clear
  `WP_SSH_NOT_CONFIGURED` error instead of a silent empty list.
- New `Plugin` entity model (`models.py`) and `list_plugins_cli` (`wp_cli.py`),
  following the exact pattern of the existing `list_orders_cli`/
  `list_comments_cli` — reuses the SSH transport (`_cli_session`, `_run`,
  `_key_file` etc.) as-is, no changes to the transport layer.
- 3 new tests in `tests/test_read_ssh.py` (happy path with mixed
  up-to-date/update-available plugins, wp-cli error surfacing, missing-SSH
  error path). 162/162 tests passing.

### Context
First of four planned tools for deeper WP-CLI integration — see
`extensions/wp-site-connector.md` (2026-07-18 spec) for the full plan:
`list_plugins` (this release) → `manage_plugin` (activate/deactivate/update,
with its own explicit confirm-flow — the platform's confirmation gate is
account-level and cannot be forced by an extension) → `purge_cache` →
`run_wp_cli` (generalized namespace-allowlisted executor, last, with
subcommand-level destructive triggers and global-flag stripping built in
from v1, not retrofitted).

imperal validate: 0 errors, 0 warnings, 1 info (pre-existing V12 note about
no `@ext.on_install`, unrelated to this change).

## v0.7.0 — 2026-07-18 — SDK 5.9.11 + structured error codes on every error path

### Changed
- Bumped `imperal-sdk` pin `5.9.9` → `5.9.11` (no breaking changes affect this
  extension — verified full test suite green under the new pin).
- Added missing `.python-version` (`3.11`) and `.nextcloudignore` (matching
  sibling extensions sql-db/notes/tasks).
- Every `ActionResult.error(...)` call site now carries a structured `code=`
  (SDK 5.9.7+, validator rule V32) instead of relying on prose alone:
  platform taxonomy codes (`imperal_sdk.chat.error_codes`) where they fit
  (`VALIDATION_MISSING_FIELD`, `VALIDATION_TYPE_ERROR`, `PERMISSION_DENIED`,
  `RATE_LIMITED`, `BACKEND_5XX`, `INTERNAL`), plus a small new app-declared
  set in `error_codes.py` for WordPress/SSH-specific failures that the
  platform taxonomy doesn't cover (`WP_SITE_NOT_CONNECTED`,
  `WP_SITE_UNREACHABLE`, `WP_SSH_CONNECTION_FAILED`, `WP_SSH_COMMAND_FAILED`,
  `WP_SSH_KEY_INVALID`, `WP_SSH_NOT_CONFIGURED`, `WP_POST_NOT_FOUND`,
  `WP_WOOCOMMERCE_NOT_INSTALLED`, `WP_NO_SITES_CONNECTED`). A new
  `wp_client.wp_error_code()` maps REST HTTP statuses to a code, pairing
  with the existing `wp_error_message()`.
- No behavior change for users — this is diagnosability-only (self-diagnosis
  and honest narration now key off a stable code instead of parsing prose).

159/159 tests passing. imperal validate: 0 errors, 0 warnings (V32 clear).

## v0.6.5 — 2026-07-18 — Fix: SSH media uploads had no URL, so images couldn't be embedded in post content

### Fixed
- `upload_media` on an SSH-only site returned a media id but an empty `url` —
  fine for setting a post's featured image (by id), but unusable for
  embedding the image inside the post body (which needs a real `<img src>`).
- `wp_cli.upload_media_cli` now runs a follow-up `wp post get <id> --field=guid`
  after the import to fetch the file's real public URL (media items are
  WordPress posts under the hood, so `guid` holds it) — SSH uploads now
  return the same usable `url` field REST uploads always did.

## v0.6.4 — 2026-07-18 — Fix: SSH-only sites couldn't read content, only publish to it

### Fixed
- An SSH-only connected site (no Application Password at all) could
  `create_post`/`update_post`/`upload_media` via WP-CLI, but every read
  function (`list_posts`, `list_pages`, `list_media`, `list_comments`,
  `list_scheduled`, `list_users`, `list_orders`, `list_custom_posts`,
  `get_site_health`, `refresh_site`, `refresh_all_sites`) hard-required a
  stored REST credential and failed with "Stored credential is missing —
  reconnect the site" — silently defeating the point of an SSH-only
  connection for anything except publishing.
- All read functions now resolve auth mode the same way the publish
  functions already did (`storage.resolve_site`), and branch to new
  read-only WP-CLI helpers (`wp_cli.list_content_cli`, `list_comments_cli`,
  `list_users_cli`, `list_orders_cli`, `count_posts_cli`) when the site is
  SSH-only — no REST call is attempted for those sites at all.
- Deduplicated `_authed`/`_resolve_site` (previously defined separately in
  both `handlers_publish.py` and `handlers_read.py`) into one shared
  `storage.resolve_site`.

## v0.6.3 — 2026-07-18 — Fix: pasted SSH private key rejected with opaque libcrypto error

### Fixed
- **Pasting a multi-line private key into a form/chat field is the single
  most common way SSH connect breaks**: the real line breaks between
  `-----BEGIN ... KEY-----`, the base64 body, and `-----END ... KEY-----`
  get lost in transit (collapsed into literal `\n` text, or turned into
  CRLF, or padded with trailing whitespace per line) — and `ssh` then fails
  15+ seconds later with an unreadable `Load key "...": error in libcrypto`
  followed by `Permission denied (publickey,...)`, giving zero indication
  the private key itself was the problem.
- New `wp_cli.normalize_ssh_key()` repairs the common cases automatically
  (literal `\n` → real line breaks, CRLF → LF, strips trailing whitespace
  per line, collapses to exactly one trailing newline) and validates the
  result actually has `-----BEGIN ... PRIVATE KEY-----` / `-----END ...
  PRIVATE KEY-----` markers before anything is stored or an SSH connection
  is attempted. `connect_site_ssh` and `add_ssh` now both call it and fail
  **immediately**, with a plain-language message, instead of only finding
  out after a full SSH round-trip.
- If a key still fails at the actual `ssh` layer (encrypted with a
  passphrase, wrong format like a PuTTY `.ppk`, or genuinely corrupted),
  the raw libcrypto stderr is now replaced with a specific, actionable
  message instead of being surfaced verbatim.

### Security
- The repaired/normalized key — never the raw pasted text — is what gets
  encrypted and stored (`storage.set_ssh_cred`), so a credential saved
  through this path is always in the clean form the `ssh` binary expects.

### Tests
- +9 new tests: `tests/test_ssh_key_normalization.py` (valid key passthrough,
  literal-`\n` repair, CRLF repair, trailing-whitespace repair, empty input,
  missing BEGIN/END rejected, whitespace-only rejected) and two new
  `tests/test_connect_ssh.py` cases (mangled key rejected before any SSH
  attempt is made; a repaired key is what's actually used and stored).
  Full suite: **134/134 passing**. `imperal validate .`: 0 errors, 0 warnings.


### Fixed
- **All connect-form field hints are now always-visible captions, not hover tooltips.**
  `_field()` wrapped every help string in a `ui.Tooltip` attached to the label, so
  guidance like "leave empty if using a private key above" for the Private Key /
  SSH Password pair only appeared on mouse hover over the label text — easy to miss
  entirely, and unreachable on touch devices. Replaced with a `ui.Text(variant="caption")`
  line rendered directly under each field, always visible.

## v0.6.1 — 2026-07-17 — Maintenance: rebuild against imperal-sdk==5.9.9

### Changed
- Maintenance release — rebuilt against `imperal-sdk==5.9.9` (picks up upstream
  5.9.7 structured error codes, 5.9.8 provider tool-name length check, 5.9.9
  declared-capabilities check). No functional changes; `imperal validate`
  reports 0 errors / 0 warnings against the new SDK.

## v0.6.0 — 2026-07-17 — Declared capabilities + richer connected-sites context

### Added
- **Declared `capabilities` on the extension** (`read`/`write`) so the platform's
  per-tool access checks have an explicit capability set to enforce against,
  instead of falling back to an unrestricted default.
- **`sites_overview` background context now includes the connected sites
  themselves** (id, title, URL) — not just a count — so the assistant can
  answer site-scoped questions without re-listing sites on every turn.
  Refreshes automatically after a site is connected or disconnected, and
  surfaces a short alert when the site list changes.

## v0.5.2 — 2026-07-17 — Rank Math SEO meta (meta_description, focus_keyword)

### Added
- **`meta_description`** and **`focus_keyword`** fields on `create_post` and
  `update_post` — write directly into Rank Math's own SEO fields
  (`rank_math_description`, `rank_math_focus_keyword`) so the meta
  description actually shows up in Google's search snippet and Rank Math's
  on-page analysis picks up the right focus keyword.
- **SSH-only, by design**: Rank Math does not register these fields for the
  WordPress REST API (`show_in_rest` is off by default), so there is no
  reliable way to set them over REST at all. On SSH-connected sites we write
  them straight into `wp_postmeta` via `wp post meta update <id> <key> -`
  (value piped over STDIN, key always one of a fixed hardcoded pair — never
  attacker-controlled — same injection-safety pattern as every other WP-CLI
  call in this extension).
- On Application-Password/REST sites, passing `meta_description`/
  `focus_keyword` now returns a **clear, honest message** explaining they
  were not saved and why (rather than silently dropping them) — with a
  pointer to connect over SSH instead.

### Tests
- +11 new tests: WP-CLI meta command construction/injection-safety, Rank
  Math key mapping, REST-side honest-rejection message. Full suite:
  **121/121 passing**. `imperal validate .`: 0 errors, 0 warnings.


## v0.5.1 — 2026-07-17 — Custom post slug

### Added
- **`slug`** field on `create_post` and `update_post` — set a custom URL slug
  (e.g. `slug="infinityfree-review-2026"` to publish at
  `https://yoursite.com/infinityfree-review-2026/`) instead of letting
  WordPress auto-derive one from the title. Works on both auth paths: sent
  as the standard WP REST API `slug` field for Application-Password sites,
  and as WP-CLI's `--post_name` flag (shell-quoted, same injection-safety
  guarantees as every other interpolated field) for SSH-only sites.
- Omit `slug` entirely to keep the previous default behaviour (WordPress
  auto-generates one from the title).

### Tests
- +5 new tests covering slug on both REST and WP-CLI create/update paths,
  including quoting safety for slugs containing shell metacharacters. Full
  suite: **110/110 passing**. `imperal validate .`: 0 errors, 0 warnings.


## v0.5.0 — 2026-07-17 — Connect via SSH only (no Application Password)

### Added
- **`connect_site_ssh`** — a second, independent way to connect a site:
  SSH host/port/user/path + a private key or password, and nothing else.
  No WordPress Application Password is required or stored for these sites.
  Validated over WP-CLI (`wp core version`, then `wp option get siteurl` to
  learn the real site URL and give the connected site a proper name/id) —
  no REST call is made anywhere in this path.
- **`Site.auth_mode`** field (`"app_password"` | `"ssh"`) records which way a
  site was connected, so every other handler knows which client to use
  without guessing.
- **`create_post` / `update_post` / `upload_media`** now branch on
  `auth_mode`: Application-Password sites still go through the REST API
  exactly as before; SSH-only sites publish entirely through WP-CLI
  (`wp post create`, `wp post update`, `wp media import`) via new
  `wp_cli.create_post_cli` / `update_post_cli` / `upload_media_cli` /
  `list_posts_cli` helpers. Existing REST-connected sites are completely
  unaffected — this is additive, not a replacement.
- Panel: a new **"Connect via SSH"** button next to "Connect via Password"
  in the sidebar, its own form (no Application Password field at all), and
  a dedicated SSH-only detail view (server health + Posts via WP-CLI)
  instead of the old REST-only detail view falsely reporting "Credential
  missing" for these sites.

### Security
- Post title/excerpt/search terms are always shell-quoted with
  `shlex.quote()` before being interpolated into any remote WP-CLI command.
- Post **content** is never placed on the command line at all — it is piped
  over STDIN to `wp post create -` / `wp post update <id> -` (WP-CLI's own
  documented mechanism for this), which sidesteps shell-escaping edge cases
  entirely rather than trying to escape arbitrarily large/special text.
- Media bytes for `upload_media_cli` are likewise piped over STDIN
  (base64, decoded server-side into a throwaway `mktemp` file that is
  removed after `wp media import` runs) — never a command-line argument.
- `wp_cli.test_connection` / `get_server_info`'s pre-existing `wp_path`
  interpolation is now also `shlex.quote()`-wrapped (was previously
  unquoted — a latent injection surface via a crafted `wp_path`, closed
  as part of this pass since the new CLI helpers share the same command
  -building pattern).

### Tests
- 22 new tests: SSH-only connect (success, missing credential, connection
  failure, site-url failure cleanup), publish/update/upload branching by
  `auth_mode` (`tests/test_publish_ssh.py`), WP-CLI command-construction
  injection safety (`tests/test_wp_cli_publish.py`), and panel rendering
  for the new SSH connect form + SSH-only detail view.
- Full suite: **105/105 passing**.
- `imperal validate .`: **0 errors, 0 warnings**, 1 informational lifecycle
  suggestion (pre-existing, unrelated).

### Not done yet (still open)
- SSH-only sites' detail view only lists Posts via WP-CLI for now — pages,
  media library browsing, comments, users, and WooCommerce orders still
  require the Application Password/REST connection method.
- No page (`create_page`) equivalent on either auth path.

## v0.4.1 — 2026-07-16 — SSH password authentication

### Fixed
- SSH password authentication now works end-to-end in both the initial
  WP-CLI connection test and subsequent server-info commands. Earlier code
  exposed `ssh_password` in the public model but rejected every credential
  that did not contain a private key.
- Passwords are provided to the system `ssh` process through a short-lived
  `SSH_ASKPASS` helper and child-only environment variable. They are never
  placed in command-line arguments or written into the helper file.
- Password mode uses `BatchMode=no` and explicitly requests
  password/keyboard-interactive authentication; key mode retains
  `BatchMode=yes`.
- Strict pinned host-key verification remains unchanged for both auth modes.

### Tests
- Added password-mode command, askpass secrecy, connection, and server-info
  tests. Full suite: **80/80 passing**.
- `imperal validate .`: **0 errors, 0 warnings**, 1 informational lifecycle
  suggestion.

## v0.4.0 — 2026-07-16 — Media upload + cover image (Phase 2)

### Added
- **`upload_media`** — uploads a file (image) to the connected site's Media
  Library via `POST /wp/v2/media`. Accepts a `FileUpload`-style payload
  (`data_base64` + `name` + `content_type`, same shape `notes.upload_attachment`
  already uses) rather than a raw external URL — `ctx.http`'s response body
  is text/JSON-decoded and not a reliable byte-for-byte channel for binary
  downloads, so re-uploading straight from an external link was judged
  unsafe; the caller (user or an upstream tool like article-writer) supplies
  the image bytes directly instead. Returns the new WordPress media id and
  its public `source_url` — feed the id into `create_post`/`update_post`'s
  new `featured_media_id` for a cover image, or splice the returned url into
  `content` as an `<img>` tag to place it anywhere inside the post body.
- **`featured_media_id`** — new optional field on both `create_post` and
  `update_post`. Maps to WordPress's own `featured_media` REST field (the
  cover-image slot, separate from the post body).
- New `wp_client.wp_upload_media()` (raw-bytes POST with
  `Content-Disposition: attachment; filename=...`, not JSON) and
  `guess_image_content_type()` helper.
- New model `UploadMediaParams`; `MediaItem`/media-related response reuses
  existing SDL entity.
- 5 new tests in `tests/test_media.py` (no file provided, invalid base64,
  unknown site, success returns id+url, bad-credentials) — full suite now
  76/76 passing.

### How "picture anywhere" actually works (documented, no new mechanism needed)
`content` on `create_post`/`update_post` is plain HTML — WordPress renders it
top-to-bottom exactly as given. So placing an image at a specific spot inside
the text is just: upload it first (`upload_media` → get `source_url`), then
embed `<img src="...">` at that position in the `content` string you send.
No separate "insert into content" tool was needed; documented this directly
in the two params' field descriptions so the model doesn't have to guess.

### Not done yet (still open)
- No `create_page` equivalent — posts only for now.
- No image resizing/optimization before upload — sends bytes as given.

## v0.3.0 — 2026-07-16 — Publish capability (Phase 1)

### Added
- **`create_post`** — creates a new post on a connected site via
  `POST /wp/v2/posts`. Defaults to `status="draft"`; pass `status="publish"`
  to publish immediately, or `status="future"` + `date` to schedule.
  Validates status against the allowed WordPress values and requires `date`
  when scheduling. Supports optional `excerpt`, `categories`, `tags`.
- **`update_post`** — partially updates an existing post via
  `POST /wp/v2/posts/<id>` (WordPress accepts POST for updates, no PUT/PATCH
  needed). Only fields explicitly passed are changed; rejects a call with no
  fields at all, and surfaces a clear "not found" error on a 404 post id.
- New module `handlers_publish.py` (kept separate from the read-only
  `handlers_read.py` to preserve the connect/read/publish/cli module split).
- New `wp_client.wp_post()` helper (Basic Auth POST, mirrors `wp_get`).
- New Pydantic models `CreatePostParams` / `UpdatePostParams` in `models.py`.
- 9 new tests in `tests/test_publish.py` (invalid status, missing schedule
  date, unknown site, success, bad credentials, no-op update, not-found,
  successful update) — full suite now 70/70 passing.

### Not done yet (still open)
- No media upload endpoint (`create_post` cannot attach a featured image in
  one call yet — would need a separate `/wp/v2/media` POST + attach step).
- No page (`create_page`) equivalent — posts only for now.
- The pre-existing SSH-password bug noted in v0.2.0 is still unfixed (out of
  scope for this pass too).

## v0.2.0 — 2026-07-16 — Security hardening

### Fixed — credentials at rest
- **WordPress Application Passwords and SSH credentials (key/password/host_key)
  are now encrypted at rest** via Fernet, mirroring the pattern already
  proven in the `sql-db` extension (`app.encrypt_password`). Previously these
  were stored as plaintext strings in `ctx.store`.
  - New module `crypto_util.py`: `encrypt_value` / `decrypt_value`.
  - New app-scope secret `wp_encryption_key` (declared via `ext.secret(...)`,
    set once in Developer Portal → Secrets — never in code).
  - `decrypt_value` degrades gracefully for legacy plaintext values written
    before this release (returns them unchanged instead of crashing) — an
    already-connected site keeps working, and gets re-encrypted on its next
    `set_credential`/`set_ssh_cred` write.

### Fixed — SSH host key verification
- Removed `StrictHostKeyChecking=no` / `UserKnownHostsFile=/dev/null`, which
  accepted any server identity silently (MITM risk) on every SSH/WP-CLI call.
- New **TOFU (trust-on-first-use) host key pinning**: `add_ssh` now scans the
  server's SSH host key once via `ssh-keyscan` (`wp_cli.scan_host_key`),
  stores it alongside the (now-encrypted) SSH credential, and every
  subsequent connection verifies strictly against that pinned key
  (`StrictHostKeyChecking=yes` + a single-entry `known_hosts` file).
  - If a server's host key ever changes after pinning, the connection is
    hard-rejected with a message pointing at the two real causes (server
    rebuild vs. possible MITM) instead of silently trusting the new key.
  - Legacy SSH credentials saved before this release (no pinned `host_key`
    yet) fall back to `StrictHostKeyChecking=accept-new` — strictly safer
    than the old disabled-checking behavior, and self-heals to a pinned key
    on the next successful connection.

### Changed
- `imperal-sdk` bumped `5.4.2` → `5.9.6` (matches the SDK version actually
  installed/validated; `requirements.txt` was previously unpinned).
- `requirements.txt`: pinned `imperal-sdk==5.9.6`, added `cryptography>=42.0.0`.
- Manifest (`imperal.json`) regenerated via `imperal build` — now lists the
  `wp_encryption_key` secret and the auto-registered Secrets panel.

### Known limitation (not fixed in this pass — flagging, not silently working
around)
- `wp_cli.test_connection` / `get_server_info` require `cred["key"]`
  (SSH private key) even though `AddSSHParams`/`add_ssh` accept
  `ssh_password` as an alternative auth method — password-based SSH is
  currently always rejected by the client regardless of what the user
  provides. Pre-existing behavior, unrelated to this security pass; left
  as-is to keep this changeset scoped to security hardening.

### Tests
- Added `tests/test_crypto_util.py` (encrypt/decrypt roundtrip, empty-value
  passthrough, legacy-plaintext fallback, missing-key error).
- Added `tests/test_wp_cli_hostkey.py` (pinned vs. accept-new SSH flag
  selection, `scan_host_key` error path).
- Added `tests/conftest.py` patching `MockContext` to seed `ctx.secrets`
  with a test Fernet key — required so the existing 54 tests didn't have to
  be rewritten individually to know about the new secret.
- Full suite: **61/61 passing.**
- `imperal validate .` (SDK 5.9.6): **0 errors, 0 warnings**, 1 info
  (missing `@ext.on_install` — not addressed, out of scope).

## v0.1.0 — initial fork snapshot
- Connect WordPress sites by URL + Application Password (Basic auth).
- Read: posts, pages, media, comments, scheduled posts, users, WooCommerce
  orders, custom post types.
- SSH mode (`add_ssh`/`get_server_info`) for WP-CLI diagnostics: PHP/WP
  version, pending plugin/theme/core updates, cron count, DB size.
- Publishing not implemented.

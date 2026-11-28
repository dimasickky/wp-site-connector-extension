# WordPress Site Connector

[![Imperal SDK](https://img.shields.io/badge/Imperal%20SDK-6.13.0-6c5ce7?logo=python&logoColor=white)](https://imperal.io)
[![License: LGPL v2.1](https://img.shields.io/badge/License-LGPL--2.1-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white)](https://www.python.org/)

> Production-grade WordPress connector for Imperal Cloud — seamlessly connect WordPress sites via Application Passwords or SSH/WP-CLI, manage posts and pages, moderate comments, upload media, control plugins and themes, run secure WP-CLI commands, and inspect site health directly from workspace panels and chat.

**WordPress Site Connector** connects your WordPress sites to [Imperal Cloud](https://imperal.io), the ICNLI AI Cloud OS. It supports dual connection modes: native WordPress REST API with scoped Application Passwords (zero plugins required), and direct SSH/WP-CLI with host key verification (TOFU) for high-performance server administration.

## Capabilities

| Area | Capabilities |
| --- | --- |
| 🔌 **Connect** | Connect one or more WordPress sites via REST (HTTPS + Application Password) or direct SSH without passwords. |
| 📝 **Posts & Pages** | Full CRUD: create, read, update, and delete posts and static pages with preview confirmation gates (`confirm=False` safe mode). |
| 💬 **Comments** | Read and moderate comments (approve, hold, spam, trash) and permanently delete spam comments. |
| 🖼️ **Media Library** | Upload images, set featured post thumbnails, and retrieve media URLs for markdown/HTML insertion. |
| 🧩 **Plugins & Themes** | List, activate, deactivate, and update plugins and themes individually or in bulk batches with live validation. |
| 🩺 **Site Health** | Comprehensive diagnostics: REST connectivity, SSL/HTTPS validity, PHP & WP versions, database size, and cron tasks. |
| ⚡ **WP-CLI Engine** | Secure, policy-enforced WP-CLI execution across allowlisted namespaces (`cron`, `transient`, `cache`, `wc`, etc.) with flag stripping and destructive command safeguards. |
| 🖥️ **DUI Interface** | Rich multi-tab center panel: Overview (Stats, updates, quick actions), Posts, Pages, Plugins & Themes, Comments, and WP-CLI Terminal. |

## Quick start

### 1. Install the extension

Install **WordPress Site Connector** from the Imperal Cloud Marketplace or enable it in your workspace.

### 2. Connect via Application Password (REST)

1. In WordPress admin, navigate to **Users → Profile**.
2. Scroll to **Application Passwords**.
3. Create a new password named `Imperal Cloud` and copy the generated token.
4. In Imperal, use the sidebar panel **Connect via Password** or ask Webbee:
   `connect_site(url="https://example.com", username="admin", app_password="...")`

### 3. Connect via SSH (WP-CLI Mode)

For sites where REST API is restricted or for complete server control:
1. Provide SSH host, port, user, WordPress directory path, and private key or password.
2. In Imperal, use the sidebar panel **Connect via SSH** or run:
   `connect_site_ssh(ssh_host="example.com", ssh_user="ubuntu", wp_path="/var/www/html", ssh_key="...")`
3. The server's SSH host key is automatically captured and pinned (TOFU).

## Tool Suite Reference

The extension registers 28 native chat tools and functions for Webbee:

- **Connection & Setup**: `connect_site`, `connect_site_ssh`, `add_ssh`, `remove_ssh`, `forget_site`
- **Reading & Discovery**: `get_site_health`, `refresh_site`, `refresh_all_sites`, `get_post`, `get_page`, `list_scheduled`, `list_users`, `list_orders`, `list_plugins`, `list_themes`, `list_comments`
- **Publishing & Content CRUD**: `create_post`, `update_post`, `delete_post`, `create_page`, `delete_page`, `upload_media`
- **Moderation**: `moderate_comment`, `delete_comment`
- **Plugin & Theme Management**: `manage_plugin`, `manage_plugins`, `manage_theme`
- **Cache & CLI**: `purge_cache`, `run_wp_cli`

## DUI Center Panel Views

The interactive Center Panel (`panels.py`) features a streamlined navigation bar and specialized views:
- **Overview Tab**: Live site status, quick stats (post count, page count, media count, updates count), connection details, and 1-click cache purge.
- **Posts Tab**: Filterable post listing with status badges (`publish`, `draft`, `future`), dates, links, and direct edit/view links.
- **Pages Tab**: Full listing of static pages with creation dates and status.
- **Plugins & Themes Tab**: Interactive lists of installed plugins and themes with update badges and quick action controls.
- **Comments Tab**: Recent comment stream with author details, content snippets, status tags, and inline moderation buttons (Approve, Spam, Trash).
- **WP-CLI / Server Tab**: Server specs (PHP version, WP version, DB size in MB), active cron count, and command runner.

## Security Architecture

- **Credentials at Rest**: All Application Passwords and SSH keys are encrypted using Fernet symmetric encryption with a developer-managed app secret (`wp_encryption_key`).
- **TOFU Host-Key Pinning**: First-time SSH connections verify and store the server's public key fingerprint. Subsequent connections verify against this pinned identity to prevent MITM attacks.
- **Destructive Operation Gates**: Sensitive actions (`delete_post`, `delete_page`, `delete_comment`, `deactivate` plugin, destructive WP-CLI subcommands) require explicit `confirm=True`. Calls with `confirm=False` return a detailed preview without modifying any data.
- **WP-CLI Policy Enforcement**: Strict allowlist for namespaces (`plugin`, `theme`, `cache`, `litespeed-purge`, `transient`, `cron`, `media`, `user`, `post`, `core`). Dangerous namespaces (`eval`, `db`, `shell`, `config`, `option`) and dangerous global flags (`--path`, `--url`, `--allow-root`, `--ssh`) are strictly blocked or stripped.
- **Audit Logging**: Every action, both authorized and rejected, logs structured entries via `ctx.log`.

## Development & Testing

```bash
# Validate extension and DUI component contracts
imperal validate wp-site-connector

# Run the comprehensive test suite (215+ tests)
pytest wp-site-connector/tests/ -q
```

## License

Licensed under the [GNU Lesser General Public License v2.1](LICENSE).


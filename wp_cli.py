"""SSH + WP-CLI executor using the system ssh binary.

Uses asyncio.create_subprocess_exec to run ssh without any third-party
SSH library — works in any environment that has the ssh binary available.
Private key is written to a temporary file (chmod 600) and deleted immediately
after the connection is established.
"""
import asyncio
import json
import os
import shlex
import stat
import tempfile
import contextlib

_CMD_TIMEOUT = 30  # seconds per command


def normalize_ssh_key(raw: str) -> tuple[str | None, str | None]:
    """Best-effort repair + validation of a pasted SSH private key.

    Pasting a multi-line PEM key into a chat/form field is the single most
    common way this breaks: real line breaks get lost and the key arrives
    as one line with literal backslash-n text, or with CRLF line endings,
    or with stray trailing whitespace on each line — any of which makes
    OpenSSL/libcrypto reject the file with an opaque "error in libcrypto"
    rather than anything actionable.

    Returns (normalized_key, error). ``error`` is a short, friendly message
    when the input clearly isn't a usable PEM private key — meant to be
    surfaced to the user BEFORE attempting an SSH connection, instead of
    letting ssh fail 15+ seconds later with an unreadable libcrypto error.
    """
    if not raw or not raw.strip():
        return None, "SSH private key is empty."
    text = raw.strip()

    # Literal "\n" text instead of real line breaks (classic form-paste bug).
    if "\n" not in text and "\\n" in text:
        text = text.replace("\\r\\n", "\n").replace("\\n", "\n")
    # Normalize real CRLF/CR to LF.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Drop stray trailing whitespace per line, then ensure exactly one trailing newline.
    text = "\n".join(line.rstrip() for line in text.split("\n")).strip() + "\n"

    if "-----BEGIN" not in text or "PRIVATE KEY-----" not in text or "-----END" not in text:
        return None, (
            "That doesn't look like a valid private key — it's missing the "
            "'-----BEGIN ... PRIVATE KEY-----' / '-----END ... PRIVATE KEY-----' lines, "
            "or its line breaks were lost when it was pasted. Copy the exact contents of "
            "your private key file (e.g. `cat ~/.ssh/id_ed25519`) and paste all of it, "
            "including the BEGIN/END lines."
        )
    return text, None


@contextlib.asynccontextmanager
async def _key_file(key_content: str):
    """Write a private key to a secure temp file; delete on exit.

    Defensive normalization here too (not just at the handler entry point)
    so a credential stored before this fix existed still self-heals on its
    next use, instead of failing forever with the old opaque error.
    """
    if not key_content:
        yield None
        return
    normalized, err = normalize_ssh_key(key_content)
    content_to_write = normalized if not err else key_content
    fd, path = tempfile.mkstemp(suffix=".key")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(content_to_write)
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)  # 600 — ssh refuses world-readable keys
        yield path
    finally:
        try:
            os.unlink(path)
        except Exception:
            pass


_KEYSCAN_TIMEOUT = 10  # seconds


async def scan_host_key(host: str, port: int) -> tuple[str | None, str | None]:
    """Fetch the server's SSH host public key via ssh-keyscan (first-connect only).

    Returns (host_key_line, error). The returned line is the raw
    known_hosts-format entry ("host key-type key-base64") to be pinned and
    reused on every subsequent connection (TOFU — trust on first use).
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            "ssh-keyscan", "-p", str(port), "-T", str(_KEYSCAN_TIMEOUT), host,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError:
        return None, "ssh-keyscan binary not found — the server environment does not have it installed"
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=_KEYSCAN_TIMEOUT + 5)
    except asyncio.TimeoutError:
        proc.kill()
        return None, "Host key scan timed out"
    lines = [l for l in stdout.decode().splitlines() if l.strip() and not l.startswith("#")]
    if not lines:
        return None, (stderr.decode().strip()[:300] or "Could not retrieve the server's SSH host key")
    # Prefer an ed25519 entry if present (most common modern default), else first line.
    for line in lines:
        if " ssh-ed25519 " in line:
            return line.strip(), None
    return lines[0].strip(), None


@contextlib.asynccontextmanager
async def _known_hosts_file(host_key_line: str | None):
    """Write a pinned known_hosts file with exactly one trusted host key."""
    if not host_key_line:
        yield None
        return
    fd, path = tempfile.mkstemp(suffix=".known_hosts")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(host_key_line + "\n")
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
        yield path
    finally:
        try:
            os.unlink(path)
        except Exception:
            pass


@contextlib.asynccontextmanager
async def _askpass_file(enabled: bool):
    """Create a password-free SSH_ASKPASS helper for non-interactive auth.

    The helper contains no credential; it prints a value inherited only by
    the child ssh process through ``IMPERAL_SSH_PASSWORD``.
    """
    if not enabled:
        yield None
        return
    fd, path = tempfile.mkstemp(suffix=".askpass")
    try:
        with os.fdopen(fd, "w") as f:
            f.write('#!/bin/sh\nprintf "%s\\n" "$IMPERAL_SSH_PASSWORD"\n')
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)
        yield path
    finally:
        try:
            os.unlink(path)
        except Exception:
            pass


def _ssh_cmd(host: str, port: int, user: str, key_path: str | None, remote_cmd: str,
            known_hosts_path: str | None = None, password_auth: bool = False) -> list[str]:
    batch_mode = "no" if password_auth else "yes"
    cmd = ["ssh", "-p", str(port), "-o", "ConnectTimeout=15", "-o", f"BatchMode={batch_mode}"]
    if known_hosts_path:
        # Host key was pinned on first connect (TOFU) — verify strictly against it.
        cmd += ["-o", "StrictHostKeyChecking=yes", "-o", f"UserKnownHostsFile={known_hosts_path}"]
    else:
        # No pinned key available (legacy credential predating host-key pinning).
        # Accept-new keeps us safe against a *changed* key while allowing first
        # contact — strictly better than disabling checking outright.
        cmd += ["-o", "StrictHostKeyChecking=accept-new", "-o", "UserKnownHostsFile=/dev/null"]
    if key_path:
        cmd += ["-i", key_path]
    if password_auth:
        cmd += ["-o", "PreferredAuthentications=password,keyboard-interactive",
                "-o", "PubkeyAuthentication=no"]
    cmd += [f"{user}@{host}", remote_cmd]
    return cmd


async def _run(host, port, user, key_path, remote_cmd, known_hosts_path=None,
               password: str | None = None, askpass_path: str | None = None,
               timeout=_CMD_TIMEOUT, stdin_data: str | None = None) -> tuple[str | None, str | None]:
    """Run one remote command. Returns (stdout, error_message).

    stdin_data, when given, is piped to the remote command's STDIN (e.g. for
    `wp post create -` / `wp post update <id> -`, which read post content
    from STDIN rather than a command-line argument — safer for large or
    special-character-heavy content than any amount of shell-escaping).
    """
    env = None
    if password:
        env = os.environ.copy()
        env.update({
            "SSH_ASKPASS": askpass_path or "",
            "SSH_ASKPASS_REQUIRE": "force",
            "DISPLAY": env.get("DISPLAY") or ":0",
            "IMPERAL_SSH_PASSWORD": password,
        })
    try:
        proc = await asyncio.create_subprocess_exec(
            *_ssh_cmd(host, port, user, key_path, remote_cmd, known_hosts_path,
                      password_auth=bool(password)),
            stdin=asyncio.subprocess.PIPE if stdin_data is not None else asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )
    except FileNotFoundError:
        return None, "ssh binary not found — the server environment does not have ssh installed"
    except Exception as e:
        return None, f"subprocess error: {e}"
    try:
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(input=stdin_data.encode() if stdin_data is not None else None),
            timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        return None, "Command timed out"
    if proc.returncode == 0:
        return stdout.decode().strip(), None
    err_text = stderr.decode().strip()
    if "REMOTE HOST IDENTIFICATION HAS CHANGED" in err_text.upper():
        return None, ("SSH host key changed since it was first pinned — this can mean the server was "
                      "rebuilt, or it can indicate a man-in-the-middle attack. Verify out-of-band, then "
                      "remove and re-add SSH to re-pin the new key.")
    if "error in libcrypto" in err_text.lower() or "load key" in err_text.lower():
        return None, ("The SSH private key could not be read — it may be corrupted, encrypted with a "
                      "passphrase (not supported), or in a format ssh doesn't recognise (e.g. a PuTTY "
                      ".ppk file instead of OpenSSH/PEM). Re-copy the exact contents of the key file "
                      "(including the BEGIN/END lines) and try again, or use an unencrypted key.")
    return None, err_text[:300]


async def test_connection(cred: dict) -> tuple[bool, str, str | None]:
    """Test SSH + WP-CLI. Returns (ok, message, host_key_line).

    On first connect (cred has no pinned host_key yet) this scans and pins
    the server's host key (TOFU), then verifies strictly against it in the
    same call — never connects with checking disabled.
    """
    key = cred.get("key")
    password = cred.get("password")
    if not key and not password:
        return False, "Provide either an SSH private key or SSH password.", None

    host = cred["host"]
    port = int(cred.get("port", 22))
    user = cred["user"]
    wp_path = shlex.quote(cred.get("wp_path", "/var/www/html"))

    host_key = cred.get("host_key")
    if not host_key:
        host_key, scan_err = await scan_host_key(host, port)
        if not host_key:
            return False, f"Could not verify server identity: {scan_err}", None

    async with (_key_file(key) as kf,
                _known_hosts_file(host_key) as khf,
                _askpass_file(bool(password)) as askpass):
        out, err = await _run(host, port, user, kf,
                              f"wp core version --path={wp_path} --allow-root",
                              known_hosts_path=khf, password=password,
                              askpass_path=askpass)
    if out is None:
        return False, err or "SSH connection failed", None
    return True, f"WordPress {out}", host_key


async def get_site_url(cred: dict) -> tuple[str | None, str | None]:
    """Fetch the WordPress siteurl via WP-CLI over SSH (no REST/Application

    Password needed). Used to validate + name an SSH-only connected site,
    the same way connect_site validates over REST via /users/me.
    Returns (site_url, error_message).
    """
    key = cred.get("key")
    password = cred.get("password")
    if not key and not password:
        return None, "Provide either an SSH private key or SSH password."

    host = cred["host"]
    port = int(cred.get("port", 22))
    user = cred["user"]
    wp_path = shlex.quote(cred.get("wp_path", "/var/www/html"))
    host_key = cred.get("host_key")

    async with (_key_file(key) as kf,
                _known_hosts_file(host_key) as khf,
                _askpass_file(bool(password)) as askpass):
        out, err = await _run(host, port, user, kf,
                              f"wp option get siteurl --path={wp_path} --allow-root",
                              known_hosts_path=khf, password=password,
                              askpass_path=askpass)
    if out is None:
        return None, err or "SSH connection failed"
    return out.strip(), None


async def get_server_info(cred: dict) -> dict:
    """Run WP-CLI diagnostic commands and return results."""
    key = cred.get("key")
    password = cred.get("password")
    if not key and not password:
        return {"error": "SSH private key or password is required."}

    host = cred["host"]
    port = int(cred.get("port", 22))
    user = cred["user"]
    wp_path = shlex.quote(cred.get("wp_path", "/var/www/html"))
    host_key = cred.get("host_key")  # None for legacy creds predating host-key pinning

    commands = [
        f"wp core version --path={wp_path} --allow-root",
        f"wp eval 'echo PHP_VERSION;' --path={wp_path} --allow-root",
        f"wp plugin list --update=available --format=json --fields=name,title,version,update_version --path={wp_path} --allow-root",
        f"wp theme list --update=available --format=json --fields=name,title,version,update_version --path={wp_path} --allow-root",
        f"wp core check-update --format=json --path={wp_path} --allow-root",
        f"wp cron event list --format=count --path={wp_path} --allow-root",
        f"wp db size --size_format=mb --path={wp_path} --allow-root",
    ]

    async with (_key_file(key) as kf,
                _known_hosts_file(host_key) as khf,
                _askpass_file(bool(password)) as askpass):
        results = await asyncio.gather(*[
            _run(host, port, user, kf, cmd, known_hosts_path=khf,
                 password=password, askpass_path=askpass)
            for cmd in commands
        ])

    (wp_r, php_r, plug_r, theme_r, core_r, cron_r, db_r) = results

    def _parse_list(raw) -> list:
        if not raw[0]:
            return []
        try:
            data = json.loads(raw[0])
            return data if isinstance(data, list) else []
        except Exception:
            return []

    plugin_list = _parse_list(plug_r)
    theme_list  = _parse_list(theme_r)

    # Parse core update
    core_update = False
    core_update_ver = ""
    if core_r[0]:
        try:
            updates = json.loads(core_r[0])
            if updates and isinstance(updates, list):
                core_update = True
                core_update_ver = updates[0].get("version", "")
        except Exception:
            pass

    def _int(val):
        v = (val[0] or "").strip()
        return int(v) if v.isdigit() else 0

    return {
        "wp_version":          (wp_r[0] or "").strip(),
        "php_version":         (php_r[0] or "").strip(),
        "plugin_updates":      len(plugin_list),
        "plugin_updates_list": plugin_list,
        "theme_updates":       len(theme_list),
        "theme_updates_list":  theme_list,
        "core_update":         core_update,
        "core_update_version": core_update_ver,
        "cron_count":          _int(cron_r),
        "db_size_mb":          (db_r[0] or "").strip(),
    }


# ── WP-CLI publish/read path (SSH-only sites — no REST/Application Password) ──
#
# post_title/post_content/post_excerpt are NEVER interpolated into the shell
# command string. Title/excerpt go through --post_title=<shlex-quoted>, and
# content is piped over STDIN to `wp post create -`/`wp post update <id> -`
# (WP-CLI's own documented mechanism for reading post_content from STDIN) —
# this avoids both shell-escaping edge cases and WP-CLI's own history of
# mangling multi-line --post_content=<...> arguments.

async def _cli_session(cred: dict):
    """Shared connection setup for the WP-CLI publish/read helpers below."""
    key = cred.get("key")
    password = cred.get("password")
    if not key and not password:
        return None, "Provide either an SSH private key or SSH password."
    return {
        "host": cred["host"], "port": int(cred.get("port", 22)), "user": cred["user"],
        "wp_path": shlex.quote(cred.get("wp_path", "/var/www/html")),
        "host_key": cred.get("host_key"), "key": key, "password": password,
    }, None


async def create_post_cli(cred: dict, title: str, content: str, status: str,
                          excerpt: str = "", date: str | None = None,
                          slug: str | None = None) -> tuple[dict | None, str | None]:
    """Create a post via `wp post create -` (content piped over STDIN). Returns (post, error)."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    flags = [f"--post_title={shlex.quote(title)}", f"--post_status={shlex.quote(status)}", "--porcelain"]
    if excerpt:
        flags.append(f"--post_excerpt={shlex.quote(excerpt)}")
    if date:
        flags.append(f"--post_date={shlex.quote(date)}")
    if slug:
        flags.append(f"--post_name={shlex.quote(slug)}")
    cmd = f"wp post create - --path={sess['wp_path']} --allow-root " + " ".join(flags)

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass, stdin_data=content or "")
    if out is None:
        return None, run_err or "SSH connection failed"
    post_id = out.strip()
    if not post_id.isdigit():
        return None, f"Unexpected wp-cli output: {post_id[:200]}"
    return {"id": post_id, "title": title, "status": status}, None


async def update_post_cli(cred: dict, post_id: str, title: str | None, content: str | None,
                          status: str | None, excerpt: str | None = None,
                          slug: str | None = None) -> tuple[dict | None, str | None]:
    """Update a post via `wp post update <id> -` (content piped over STDIN when given)."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    if not str(post_id).isdigit():
        return None, "post_id must be a numeric WordPress post ID."
    flags = []
    if title is not None:
        flags.append(f"--post_title={shlex.quote(title)}")
    if status is not None:
        flags.append(f"--post_status={shlex.quote(status)}")
    if excerpt is not None:
        flags.append(f"--post_excerpt={shlex.quote(excerpt)}")
    if slug is not None:
        flags.append(f"--post_name={shlex.quote(slug)}")
    stdin_data = None
    content_flag = ""
    if content is not None:
        content_flag = "-"
        stdin_data = content
    cmd = (f"wp post update {shlex.quote(str(post_id))} {content_flag} "
          f"--path={sess['wp_path']} --allow-root " + " ".join(flags)).strip()

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass, stdin_data=stdin_data)
    if out is None:
        return None, run_err or "SSH connection failed"
    return {"id": str(post_id), "title": title, "status": status}, None


async def list_content_cli(cred: dict, post_type: str = "post", limit: int = 20,
                           search: str | None = None, status: str | None = None,
                           orderby: str | None = None, order: str | None = None
                           ) -> tuple[list | None, str | None]:
    """Generic `wp post list --post_type=<type>` reader (read-only, no REST needed).

    Powers list_posts_cli, and directly serves pages/scheduled posts/custom post
    types/media (WordPress attachments ARE post_type='attachment' under the hood,
    so the same command lists them) — one WP-CLI code path for every content type.
    """
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    fields = "ID,post_title,post_status,post_date,guid,post_mime_type"
    flags = [f"--post_type={shlex.quote(post_type)}", f"--posts_per_page={int(limit)}",
             f"--fields={fields}", "--format=json"]
    if search:
        flags.append(f"--s={shlex.quote(search)}")
    if status:
        flags.append(f"--post_status={shlex.quote(status)}")
    if orderby:
        flags.append(f"--orderby={shlex.quote(orderby)}")
    if order:
        flags.append(f"--order={shlex.quote(order)}")
    cmd = f"wp post list --path={sess['wp_path']} --allow-root " + " ".join(flags)

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    try:
        return json.loads(out) if out.strip() else [], None
    except Exception:
        return None, f"Unexpected wp-cli output: {out[:200]}"


async def list_posts_cli(cred: dict, limit: int = 20, search: str | None = None) -> tuple[list | None, str | None]:
    """List posts via `wp post list --format=json` (read-only, no REST needed)."""
    return await list_content_cli(cred, post_type="post", limit=limit, search=search)



_RANK_MATH_META_KEYS = {
    "description": "rank_math_description",
    "focus_keyword": "rank_math_focus_keyword",
}


async def set_post_meta_cli(cred: dict, post_id: str, meta_key: str, meta_value: str) -> tuple[bool, str | None]:
    """Set one WordPress post-meta field via `wp post meta update <id> <key> -`.

    meta_key is never attacker-controlled — callers pass one of a fixed,
    hardcoded set (see set_rank_math_meta_cli), never a value derived from
    user/article text. meta_value goes over STDIN like post content, so it
    is never placed on the command line regardless of its contents.
    """
    sess, err = await _cli_session(cred)
    if err:
        return False, err
    if not str(post_id).isdigit():
        return False, "post_id must be a numeric WordPress post ID."
    cmd = (f"wp post meta update {shlex.quote(str(post_id))} {shlex.quote(meta_key)} - "
          f"--path={sess['wp_path']} --allow-root")

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass, stdin_data=meta_value)
    if out is None:
        return False, run_err or "SSH connection failed"
    return True, None


async def set_rank_math_meta_cli(cred: dict, post_id: str, description: str | None = None,
                                 focus_keyword: str | None = None) -> list[str]:
    """Write Rank Math SEO fields directly to wp_postmeta over SSH — the only reliable

    way to set them, since Rank Math does not register these fields for the
    WordPress REST API (show_in_rest is off by default; see Rank Math's own
    support guidance). Returns a list of human-readable error strings for any
    field that failed to write; empty list means everything succeeded.
    """
    errors = []
    if description is not None:
        ok, err = await set_post_meta_cli(cred, post_id, _RANK_MATH_META_KEYS["description"], description)
        if not ok:
            errors.append(f"meta description: {err}")
    if focus_keyword is not None:
        ok, err = await set_post_meta_cli(cred, post_id, _RANK_MATH_META_KEYS["focus_keyword"], focus_keyword)
        if not ok:
            errors.append(f"focus keyword: {err}")
    return errors


_SAFE_MEDIA_EXT = {"jpg", "jpeg", "png", "gif", "webp", "svg", "bmp"}


async def upload_media_cli(cred: dict, b64_data: str, filename: str, title: str = "") -> tuple[dict | None, str | None]:
    """Upload media via `wp media import` for SSH-only sites (no REST/Application Password).

    The base64 payload is piped over STDIN and decoded server-side into a
    throwaway temp file (`mktemp`), imported with `wp media import`, then
    removed — the payload itself never appears as a shell argument. Only a
    whitelisted, non-attacker-controlled file extension (guessed from
    filename, falling back to a safe default) is used to build the mktemp
    suffix; nothing else derived from filename/title reaches the shell
    unescaped.
    """
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    ext = (filename.rsplit(".", 1)[-1].lower() if "." in filename else "")
    ext = ext if ext in _SAFE_MEDIA_EXT else "img"
    title_flag = f" --title={shlex.quote(title)}" if title else ""
    cmd = (
        f"tmpfile=$(mktemp /tmp/wp_upload_XXXXXX.{ext}) && "
        f"base64 -d > \"$tmpfile\" && "
        f"wp media import \"$tmpfile\" --path={sess['wp_path']} --allow-root --porcelain{title_flag}; "
        f"rc=$?; rm -f \"$tmpfile\"; exit $rc"
    )

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass, stdin_data=b64_data, timeout=60)
    if out is None:
        return None, run_err or "SSH connection failed"
    media_id = out.strip()
    if not media_id.isdigit():
        return None, f"Unexpected wp-cli output: {media_id[:200]}"

    # Media items are WordPress posts under the hood (post_type=attachment),
    # so their public file URL lives in `guid` — fetch it so the caller can
    # embed the image in post content (not just reference it by id).
    url_cmd = f"wp post get {media_id} --field=guid --path={sess['wp_path']} --allow-root"
    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        url_out, _ = await _run(sess["host"], sess["port"], sess["user"], kf, url_cmd,
                                known_hosts_path=khf, password=sess["password"],
                                askpass_path=askpass)
    media_url = url_out.strip() if url_out else ""
    return {"id": media_id, "title": title or filename, "url": media_url}, None


async def list_comments_cli(cred: dict, status: str = "hold", limit: int = 20
                            ) -> tuple[list | None, str | None]:
    """List comments via `wp comment list --format=json` (read-only, no REST needed)."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    fields = "comment_ID,comment_author,comment_content,comment_post_ID,comment_date"
    flags = [f"--number={int(limit)}", f"--fields={fields}", "--format=json"]
    if status and status != "all":
        flags.append(f"--status={shlex.quote(status)}")
    cmd = f"wp comment list --path={sess['wp_path']} --allow-root " + " ".join(flags)

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    try:
        return json.loads(out) if out.strip() else [], None
    except Exception:
        return None, f"Unexpected wp-cli output: {out[:200]}"


async def list_users_cli(cred: dict, limit: int = 20, search: str | None = None
                         ) -> tuple[list | None, str | None]:
    """List users via `wp user list --format=json` (read-only, no REST needed)."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    fields = "ID,user_login,display_name,user_email,roles,user_registered"
    flags = [f"--number={int(limit)}", f"--fields={fields}", "--format=json"]
    if search:
        flags.append(f"--search={shlex.quote('*' + search + '*')}")
    cmd = f"wp user list --path={sess['wp_path']} --allow-root " + " ".join(flags)

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    try:
        return json.loads(out) if out.strip() else [], None
    except Exception:
        return None, f"Unexpected wp-cli output: {out[:200]}"


async def list_orders_cli(cred: dict, limit: int = 20) -> tuple[list | None, str | None]:
    """List WooCommerce orders via `wp wc shop_order list --format=json` (read-only).

    Returns an explicit "WooCommerce is not installed" error (rather than a
    generic wp-cli failure) when the `wc` sub-command itself doesn't exist,
    matching the REST path's dedicated not-installed message.
    """
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    fields = "id,status,total,currency,date_created,customer_id"
    flags = [f"--per_page={int(limit)}", f"--fields={fields}", "--format=json"]
    cmd = f"wp wc shop_order list --user=1 --path={sess['wp_path']} --allow-root " + " ".join(flags)

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        low = (run_err or "").lower()
        if "not a registered wp command" in low or "'wc' is not a registered" in low:
            return None, "WooCommerce is not installed on this site."
        return None, run_err or "SSH connection failed"
    try:
        return json.loads(out) if out.strip() else [], None
    except Exception:
        return None, f"Unexpected wp-cli output: {out[:200]}"


async def count_posts_cli(cred: dict, post_type: str = "post") -> tuple[int | None, str | None]:
    """Count posts of a given type via `wp post list --format=count` (used by site health)."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    cmd = (f"wp post list --post_type={shlex.quote(post_type)} --format=count "
           f"--path={sess['wp_path']} --allow-root")

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    stripped = out.strip()
    if not stripped.isdigit():
        return None, f"Unexpected wp-cli output: {stripped[:200]}"
    return int(stripped), None


async def list_plugins_cli(cred: dict) -> tuple[list | None, str | None]:
    """List installed plugins via `wp plugin list --format=json` (read-only).

    Returns name, status (active/inactive/must-use/dropin), version, and
    update_version (target version if an update is available, else empty).
    `wp plugin` is a WP-CLI core command — always present, no companion
    plugin required (unlike `wp wc`, which needs WooCommerce installed).
    """
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    fields = "name,status,version,update,update_version"
    cmd = (f"wp plugin list --format=json --fields={fields} "
          f"--path={sess['wp_path']} --allow-root")

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    try:
        return json.loads(out) if out.strip() else [], None
    except Exception:
        return None, f"Unexpected wp-cli output: {out[:200]}"


async def manage_plugin_cli(cred: dict, plugin: str, action: str) -> tuple[str | None, str | None]:
    """Run `wp plugin activate|deactivate|update <plugin>`.

    Caller (handlers_wp_cli.py) is responsible for validating `plugin` against
    a live `list_plugins_cli` result and `action` against the allowed set
    before calling this — this function trusts its inputs are already
    checked, it only shlex-quotes them for the shell (defense in depth, not
    the only validation layer).
    """
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    cmd = (f"wp plugin {shlex.quote(action)} {shlex.quote(plugin)} "
          f"--path={sess['wp_path']} --allow-root")

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    return out, None


async def manage_plugins_cli(cred: dict, plugins: list[str], action: str) -> tuple[str | None, str | None]:
    """Run `wp plugin activate|deactivate|update <p1> <p2> ...` — ONE command.

    Deliberately one WP-CLI invocation over one SSH session, not a fan-out of
    N `manage_plugin_cli` calls. Every call here opens its own SSH connection
    (see `_cli_session` + `_run`), so N plugins would mean N handshakes against
    someone's shared host — far more expensive than the work itself, and a good
    way to look like a brute-force attempt to a host's fail2ban. WP-CLI already
    accepts multiple slugs natively, so the batch is a single
    `wp plugin update a b c`.

    Same contract as the single version: the caller validates every slug
    against a live `list_plugins_cli` result and the action against the allowed
    set BEFORE calling. Slugs are shlex-quoted here as defense in depth, never
    as the only validation layer.
    """
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    slugs = " ".join(shlex.quote(p) for p in plugins)
    cmd = (f"wp plugin {shlex.quote(action)} {slugs} "
          f"--path={sess['wp_path']} --allow-root")

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    return out, None


async def run_wp_cli_cli(cred: dict, namespace: str, args: list[str]) -> tuple[str | None, str | None]:
    """Generic WP-CLI runner: `wp <namespace> <arg1> <arg2> ...`.

    SECURITY: this function is the raw executor ONLY — namespace allowlisting,
    subcommand-level destructive classification, and global-flag stripping
    all happen in `wp_cli_policy.py` + the calling handler BEFORE args reach
    here. Command assembly (including per-arg shlex-quoting) is delegated to
    `wp_cli_policy.build_wp_cli_command` — single source of truth for how a
    namespace+args list becomes a shell command, so the quoting logic isn't
    duplicated (and can't drift) between the policy module and the transport.
    Do not call this directly from a handler without going through the
    policy checks first.
    """
    import wp_cli_policy
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    cmd = wp_cli_policy.build_wp_cli_command(sess["wp_path"], namespace, args)

    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    return out, None


async def get_post_cli(cred: dict, post_id: str) -> tuple[dict | None, str | None]:
    """Retrieve post details via `wp post get <id> --format=json`."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    if not str(post_id).isdigit():
        return None, "post_id must be a numeric WordPress post ID."
    cmd = f"wp post get {shlex.quote(str(post_id))} --format=json --path={sess['wp_path']} --allow-root"
    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    try:
        data = json.loads(out)
        return data, None
    except Exception as e:
        return None, f"Failed to parse WP-CLI response: {e}"


async def delete_post_cli(cred: dict, post_id: str, force: bool = False) -> tuple[dict | None, str | None]:
    """Delete or trash a post via `wp post delete <id> [--force]`."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    if not str(post_id).isdigit():
        return None, "post_id must be a numeric WordPress post ID."
    force_flag = "--force" if force else ""
    cmd = f"wp post delete {shlex.quote(str(post_id))} {force_flag} --path={sess['wp_path']} --allow-root"
    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    return {"id": str(post_id), "status": "deleted" if force else "trash"}, None


async def list_themes_cli(cred: dict) -> tuple[list | None, str | None]:
    """List installed themes via `wp theme list --format=json`."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    cmd = f"wp theme list --format=json --path={sess['wp_path']} --allow-root"
    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    try:
        return json.loads(out), None
    except Exception as e:
        return None, f"Failed to parse WP-CLI theme list: {e}"


async def manage_theme_cli(cred: dict, theme: str, action: str) -> tuple[str | None, str | None]:
    """Activate, delete, or update a theme via `wp theme <action> <slug>`."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    cmd = f"wp theme {shlex.quote(action)} {shlex.quote(theme)} --path={sess['wp_path']} --allow-root"
    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    return out, None


async def moderate_comment_cli(cred: dict, comment_id: str, action: str) -> tuple[str | None, str | None]:
    """Moderate a comment (approve, spam, trash, delete) via `wp comment <action> <id>`."""
    sess, err = await _cli_session(cred)
    if err:
        return None, err
    cmd = f"wp comment {shlex.quote(action)} {shlex.quote(str(comment_id))} --path={sess['wp_path']} --allow-root"
    async with (_key_file(sess["key"]) as kf,
                _known_hosts_file(sess["host_key"]) as khf,
                _askpass_file(bool(sess["password"])) as askpass):
        out, run_err = await _run(sess["host"], sess["port"], sess["user"], kf, cmd,
                                  known_hosts_path=khf, password=sess["password"],
                                  askpass_path=askpass)
    if out is None:
        return None, run_err or "SSH connection failed"
    return out, None

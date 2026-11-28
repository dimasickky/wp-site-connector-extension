from pydantic import BaseModel, Field
from imperal_sdk import sdl

VNEXT = "requires companion plugin (vNext)"


class ConnectSiteParams(BaseModel):
    url: str = Field(description="Full https:// URL of the WordPress site, e.g. https://example.com")
    username: str = Field(description="WordPress username that created the Application Password")
    app_password: str = Field(description="WordPress Application Password (from Users → Profile → Application Passwords)")


class SiteIdParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")


class ListContentParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    limit: int = Field(default=20, ge=1, le=100, description="Max items to return, 1-100")
    search: str | None = Field(default=None, description="Optional search term")


class ListMediaParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    limit: int = Field(default=20, ge=1, le=100, description="Max items to return, 1-100")


class _NoParams(BaseModel):
    pass


class AddSSHParams(BaseModel):
    site_id: str = Field(default="", description="Site id — set automatically by the panel form")
    ssh_host: str = Field(description="SSH hostname or IP address of the server")
    ssh_port: int = Field(default=22, description="SSH port (default 22)")
    ssh_user: str = Field(description="SSH username")
    wp_path: str = Field(description="Absolute path to the WordPress installation on the server, e.g. /var/www/html")
    ssh_key: str = Field(default="", description="SSH private key in PEM format. Use this OR ssh_password.")
    ssh_password: str = Field(default="", description="SSH password. Use this OR ssh_key.")


class ConnectSiteSSHParams(BaseModel):
    ssh_host: str = Field(description="SSH hostname or IP address of the server")
    ssh_port: int = Field(default=22, description="SSH port (default 22)")
    ssh_user: str = Field(description="SSH username")
    wp_path: str = Field(description="Absolute path to the WordPress installation on the server, e.g. /var/www/html")
    ssh_key: str = Field(default="", description="SSH private key in PEM format. Use this OR ssh_password.")
    ssh_password: str = Field(default="", description="SSH password. Use this OR ssh_key.")


class ListCommentsParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    status: str = Field(default="hold", description="Comment status: 'hold' (pending moderation), 'approved', 'spam', or 'all'")
    limit: int = Field(default=20, ge=1, le=100, description="Max items to return, 1-100")


class ListCustomPostsParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    post_type: str = Field(description="REST base slug of the custom post type, e.g. 'products', 'events', 'portfolio'")
    limit: int = Field(default=20, ge=1, le=100, description="Max items to return, 1-100")
    search: str | None = Field(default=None, description="Optional search term")


class CreatePostParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    title: str = Field(description="Post title")
    content: str = Field(default="", description="Post body as HTML. To place an image INSIDE the text at a specific spot, embed an <img src=\"...\"> tag (or a <figure class=\"wp-block-image\"><img .../></figure> block) at that exact position — use the url returned by a prior upload_media call. WordPress renders the content top-to-bottom exactly as given.")
    status: str = Field(default="draft", description="'draft', 'publish', 'pending', or 'future' (requires date)")
    excerpt: str = Field(default="", description="Optional short excerpt/summary")
    date: str | None = Field(default=None, description="ISO 8601 datetime for scheduled publication — required when status='future'")
    slug: str | None = Field(default=None, description="Custom URL slug (e.g. 'infinityfree-review-2026' to publish at https://site.com/infinityfree-review-2026/). Omit to let WordPress auto-generate one from the title.")
    categories: list[int] = Field(default_factory=list, description="Optional WordPress category IDs")
    tags: list[int] = Field(default_factory=list, description="Optional WordPress tag IDs")
    featured_media_id: int | None = Field(default=None, description="Media library id to use as the featured image (cover) — get this from a prior upload_media call. This sets the post's cover, separate from any images embedded in content.")
    meta_description: str | None = Field(default=None, description="Rank Math SEO meta description shown in Google search results (aim for ~120-160 characters). Only takes effect on SSH-connected sites — Rank Math does not expose this field to the WordPress REST API, so it is silently ignored on Application-Password sites.")
    focus_keyword: str | None = Field(default=None, description="Rank Math focus keyword for this post's SEO analysis. Only takes effect on SSH-connected sites — same REST limitation as meta_description.")


class UpdatePostParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    post_id: str = Field(description="WordPress post ID from a previous list_posts call — never invent it")
    title: str | None = Field(default=None, description="New title — omit to leave unchanged")
    content: str | None = Field(default=None, description="New body as HTML — omit to leave unchanged. To place an image INSIDE the text, embed <img src=\"...\"> at that exact position using a url from a prior upload_media call.")
    status: str | None = Field(default=None, description="New status: 'draft', 'publish', 'pending', 'future' — omit to leave unchanged")
    excerpt: str | None = Field(default=None, description="New excerpt — omit to leave unchanged")
    date: str | None = Field(default=None, description="New ISO 8601 scheduled datetime — omit to leave unchanged")
    slug: str | None = Field(default=None, description="New custom URL slug — omit to leave unchanged")
    featured_media_id: int | None = Field(default=None, description="New media library id for the featured image (cover) — omit to leave unchanged. Get this from a prior upload_media call.")
    meta_description: str | None = Field(default=None, description="New Rank Math SEO meta description — omit to leave unchanged. Only takes effect on SSH-connected sites (see create_post).")
    focus_keyword: str | None = Field(default=None, description="New Rank Math focus keyword — omit to leave unchanged. Only takes effect on SSH-connected sites (see create_post).")


class UploadMediaParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    files: object = Field(
        default=None,
        description="FileUpload payload (list[dict] with data_base64/name/content_type) — the image file to upload to the WordPress Media Library.",
    )
    alt_text: str = Field(default="", description="Optional alt text for accessibility/SEO")
    title: str = Field(default="", description="Optional media title — defaults to the filename")


# SDL entities. sdl.Entity already provides: id, title, kind, subtitle, description, status, url.
class Site(sdl.Entity):
    username: str = ""
    last_checked: str | None = None
    auth_mode: str = "app_password"  # "app_password" | "ssh" | "both"


class Post(sdl.Entity):
    link: str = ""
    date: str | None = None


class Page(sdl.Entity):
    link: str = ""
    date: str | None = None


class MediaItem(sdl.Entity):
    mime_type: str = ""


class Comment(sdl.Entity):
    author: str = ""
    snippet: str = ""
    post_id: str = ""


class WPUser(sdl.Entity):
    role: str = ""
    registered: str = ""


class Order(sdl.Entity):
    total: str = ""
    currency: str = ""


class Plugin(sdl.Entity):
    version: str = ""
    update_available: str = ""  # target version if an update is available, else ""


class ManagePluginParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    plugin: str = Field(description="Plugin slug exactly as it appears in list_plugins (e.g. 'litespeed-cache') — validated against the site's live plugin list, never a hardcoded name")
    action: str = Field(description="'activate', 'deactivate', or 'update'")
    confirm: bool = Field(default=False, description="Must be explicitly set true to actually perform 'deactivate' (destructive). First call without confirm=true only previews what would happen and does nothing.")


class ManagePluginsParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    plugins: list[str] = Field(description="Plugin slugs exactly as they appear in list_plugins, e.g. ['litespeed-cache', 'wordfence'] — every slug is validated against the site's live plugin list, never guessed")
    action: str = Field(description="'activate', 'deactivate', or 'update' — applied to every plugin in the list")
    confirm: bool = Field(default=False, description="Must be explicitly set true to actually perform 'deactivate' (destructive). First call without confirm=true only previews what would happen and does nothing.")


class PurgeCacheParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    scope: str = Field(default="all", description="'all' (whole site cache) or 'front' (front page only)")


class RunWpCliParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    namespace: str = Field(description="WP-CLI command namespace, e.g. 'plugin', 'transient', 'litespeed-purge'. Must be on the server-side allowlist — arbitrary/unknown namespaces and dangerous ones (eval, db, config, shell) are always rejected.")
    args: list[str] = Field(default_factory=list, description="Remaining WP-CLI arguments after the namespace, e.g. ['list', '--status=active']. Global flags like --path=/--url=/--ssh=/--allow-root are stripped automatically — never include them.")
    confirm: bool = Field(default=False, description="Must be explicitly set true to actually perform a write/destructive call. First call without confirm=true only previews what would happen and does nothing.")


class PluginActionResult(sdl.Entity):
    plugin: str = ""
    action: str = ""
    needs_confirmation: bool = False
    output: str = ""


class BulkPluginActionResult(sdl.Entity):
    """Result of one `wp plugin <action> <slug...>` covering several plugins.

    Carries the slug LIST and a single `output`, not per-plugin rows — because
    it really is one WP-CLI command over one SSH session, so there is one
    outcome to report. Inventing per-item rows here would imply a granularity
    the execution does not have.
    """
    plugins: list[str] = []
    action: str = ""
    needs_confirmation: bool = False
    output: str = ""


class CacheActionResult(sdl.Entity):
    scope: str = ""
    cache_plugin: str = ""
    output: str = ""


class WpCliResult(sdl.Entity):
    namespace: str = ""
    classification: str = ""  # "read" | "write" | "destructive"
    needs_confirmation: bool = False
    output: str = ""


class ServerInfo(sdl.Entity):
    wp_version: str = ""
    php_version: str = ""
    plugin_updates: int = 0
    plugin_updates_list: list = Field(default_factory=list)
    theme_updates: int = 0
    theme_updates_list: list = Field(default_factory=list)
    core_update: bool = False
    core_update_version: str = ""
    cron_count: int = 0
    db_size_mb: str = ""


class RefreshAllResult(sdl.Entity):
    connected: int = 0
    total: int = 0


class SiteHealth(sdl.Entity):
    reachable: bool = False
    auth_ok: bool = False
    ssl_valid: bool = False
    content_counts: dict = Field(default_factory=dict)
    plugin_updates_available: str = VNEXT
    php_version: str = VNEXT


class GetContentParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    content_id: str = Field(description="Numeric post, page, or attachment ID")


class DeleteContentParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    content_id: str = Field(description="Numeric ID of the post, page, or media item to delete")
    force: bool = Field(default=False, description="If true, bypass trash and permanently delete. If false, move to trash.")
    confirm: bool = Field(default=False, description="Set true on a second call to actually delete. First call (default) only previews the deletion.")


class CreatePageParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    title: str = Field(description="Page title")
    content: str = Field(default="", description="Page content as HTML")
    status: str = Field(default="publish", description="'draft', 'publish', or 'pending'")
    slug: str | None = Field(default=None, description="Custom URL slug")
    excerpt: str = Field(default="", description="Optional excerpt")


class UpdatePageParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    page_id: str = Field(description="Page ID from a previous list_pages call")
    title: str | None = Field(default=None, description="New title — omit to leave unchanged")
    content: str | None = Field(default=None, description="New content HTML — omit to leave unchanged")
    status: str | None = Field(default=None, description="New status: 'draft', 'publish', 'pending' — omit to leave unchanged")
    slug: str | None = Field(default=None, description="New URL slug — omit to leave unchanged")
    excerpt: str | None = Field(default=None, description="New excerpt — omit to leave unchanged")


class ModerateCommentParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    comment_id: str = Field(description="Numeric comment ID")
    action: str = Field(description="'approve', 'hold', 'spam', or 'trash'")
    confirm: bool = Field(default=False, description="Set true for destructive actions ('spam', 'trash'). First call (default) only previews.")


class DeleteCommentParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    comment_id: str = Field(description="Numeric comment ID to permanently delete")
    confirm: bool = Field(default=False, description="Set true on a second call to permanently delete. First call (default) only previews.")


class Theme(sdl.Entity):
    version: str = ""
    author: str = ""
    update_available: str = ""


class ManageThemeParams(BaseModel):
    site_id: str = Field(description="Site id from a previous list_sites call — never invent it")
    theme: str = Field(description="Theme stylesheet or folder name (e.g. 'twentytwentyfour')")
    action: str = Field(description="'activate' or 'update'")
    confirm: bool = Field(default=False, description="Set true for switching theme. First call (default) previews.")


class TaxonomyItem(sdl.Entity):
    slug: str = ""
    count: int = 0


class DeleteActionResult(sdl.Entity):
    item_id: str = ""
    item_type: str = ""
    trashed: bool = False
    needs_confirmation: bool = False
    message: str = ""

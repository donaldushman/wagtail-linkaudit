from urllib.parse import urlparse, urlunparse


def is_valid_link(url):
    if not url:
        return False

    url = url.strip().lower()

    # Check for invalid protocols and patterns
    return not (
        url.startswith("mailto:")
        or url.startswith("tel:")
        or url.startswith("javascript:")
        or url.startswith("#")
        or url.endswith("#")  # Catches URLs that are just fragments after urljoin
    )


def normalize_url(url):
    parsed = urlparse(url)

    parsed = parsed._replace(fragment="")
    parsed = parsed._replace(query="")

    path = parsed.path.rstrip("/")
    parsed = parsed._replace(path=path)

    return urlunparse(parsed)


def get_hostname(url):
    """Return a normalized hostname, excluding credentials and ports."""
    hostname = urlparse(url).hostname
    return hostname.lower().rstrip(".") if hostname else None


def is_internal(url, allowed_hosts):
    """Return whether a URL belongs to the explicit crawl scope."""
    return get_hostname(url) in allowed_hosts


SKIP_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif",
    ".zip", ".mp4", ".mp3"
)


def should_skip(url):
    return url.lower().endswith(SKIP_EXTENSIONS)

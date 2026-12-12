"""
Synchronous link scanner - no task queue required.

This module provides a simple synchronous scanner that can be run
from a management command or cron job.
"""

from collections import deque
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from django.db import IntegrityError
from django.utils import timezone

from .models import URL, BrokenLink, Scan, WhitelistedDomain, WhitelistedURL
from .notifications import send_scan_results_email
from .utils import (
    get_hostname,
    is_internal,
    is_valid_link,
    normalize_url,
    should_skip,
)

# Browser-like headers to avoid 403 errors
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

# Domains that commonly block bots with 400/403 errors but are known to be valid
WHITELISTED_BOT_BLOCKING_DOMAINS = {
    "linkedin.com",
    "www.linkedin.com",
    "facebook.com",
    "www.facebook.com",
    "twitter.com",
    "x.com",
    "instagram.com",
    "www.instagram.com",
    "www.w3.org",
    "thenai.org",
    "youradchoices.com",
}


def run_scan(start_urls, max_pages=500, max_depth=3):
    """
    Run a complete link audit scan synchronously.

    Args:
        start_urls: One starting URL, or an iterable of starting URLs
        max_pages: Maximum number of pages to scan
        max_depth: Maximum crawl depth

    Returns:
        Scan object with results
    """
    if isinstance(start_urls, str):
        start_urls = [start_urls]

    start_urls = list(dict.fromkeys(normalize_url(url) for url in start_urls))
    invalid_urls = [
        url
        for url in start_urls
        if urlparse(url).scheme not in {"http", "https"} or not get_hostname(url)
    ]
    if invalid_urls:
        raise ValueError(f"Invalid starting URL(s): {', '.join(invalid_urls)}")
    allowed_hosts = {get_hostname(url) for url in start_urls}
    if not start_urls:
        raise ValueError("At least one valid starting URL is required")

    # Create one scan and report for the entire crawl scope.
    scan = Scan.objects.create(
        max_pages=max_pages,
        max_depth=max_depth,
        status="running",
        started_at=timezone.now(),
        start_urls=start_urls,
    )

    print(f"Starting scan {scan.id} from {', '.join(start_urls)}")

    # Queue of (url, depth, referring page) tuples. Placing every seed in the
    # queue first ensures each configured host gets a chance before child URLs.
    to_crawl = deque((url, 0, None) for url in start_urls)
    visited = set()

    while to_crawl and scan.pages_scanned < max_pages:
        url, depth, source_url = to_crawl.popleft()

        # Skip if already visited
        if url in visited:
            continue

        # Skip if exceeds depth
        if depth > max_depth:
            continue

        visited.add(url)
        url = normalize_url(url)

        # Check if URL was already saved
        if URL.objects.filter(scan=scan, url=url).exists():
            continue

        # Crawl the page
        print(
            f"Scanning [{scan.pages_scanned + 1}/{max_pages}] depth={depth}: {url[:80]}"
        )

        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
            status_code = response.status_code
            content = response.text if status_code == 200 else None
        except requests.RequestException as e:
            print(f"  ✗ Error: {e}")
            status_code = None
            content = None

        # Internal pages used to be marked only in URL, which omitted them from
        # the broken-link report. Record the referring page when one is known.
        if status_code is None or status_code >= 400:
            record_broken_link(scan, source_url or url, url, status_code)

        # Save URL
        try:
            URL.objects.create(
                scan=scan,
                url=url,
                status_code=status_code,
                is_broken=(status_code is None or status_code >= 400),
            )
        except IntegrityError:
            continue

        # Increment counter
        scan.pages_scanned += 1
        scan.save(update_fields=["pages_scanned"])

        # Parse links if successful
        if status_code == 200 and content:
            soup = BeautifulSoup(content, "html.parser")

            for tag in soup.find_all("a", href=True):
                href = tag.get("href", "").strip()

                # Skip empty hrefs
                if not href:
                    continue

                # Skip invalid protocols
                href_lower = href.lower()
                if (
                    href_lower.startswith("mailto:")
                    or href_lower.startswith("tel:")
                    or href_lower.startswith("javascript:")
                    or href_lower.startswith("#")
                ):
                    continue

                # Redirects can change the directory used by relative links.
                absolute_url = normalize_url(urljoin(response.url, href))

                # Skip if invalid
                if not is_valid_link(absolute_url):
                    continue

                if should_skip(absolute_url):
                    continue

                # Internal links: add to crawl queue
                if is_internal(absolute_url, allowed_hosts):
                    if absolute_url not in visited:
                        to_crawl.append((absolute_url, depth + 1, url))
                else:
                    # External link: check it
                    check_external_link(scan, url, absolute_url)

    # Mark scan complete
    scan.status = "completed"
    scan.finished_at = timezone.now()
    scan.save(update_fields=["status", "finished_at"])

    print(f"\nScan complete! Checked {scan.pages_scanned} pages")
    print(f"Critical broken links: {scan.critical_broken_links_count}")
    print(f"Links needing review: {scan.needs_review_count}")

    # Send email notification
    send_scan_results_email(scan)

    return scan


def check_external_link(scan, source_url, target_url):
    """
    Check an external link and record if it's broken.
    """
    target_url = normalize_url(target_url)

    # Check if already checked
    if BrokenLink.objects.filter(scan=scan, target_url=target_url).exists():
        return

    # Check if domain is whitelisted
    domain = urlparse(target_url).netloc
    if WhitelistedDomain.objects.filter(domain=domain).exists():
        return

    # Check if URL is whitelisted
    for whitelisted_url in WhitelistedURL.objects.all():
        if whitelisted_url.matches(target_url):
            return

    # Check the link
    try:
        response = requests.head(
            target_url, headers=HEADERS, timeout=10, allow_redirects=True
        )
        status_code = response.status_code
    except requests.RequestException:
        try:
            response = requests.get(
                target_url, headers=HEADERS, timeout=10, allow_redirects=True
            )
            status_code = response.status_code
        except requests.RequestException:
            status_code = None

    # Record if broken
    is_broken = status_code is None or status_code >= 400

    if is_broken:
        # Skip bot-blocking domains for certain status codes
        if status_code in [400, 403] and domain in WHITELISTED_BOT_BLOCKING_DOMAINS:
            return

        record_broken_link(scan, source_url, target_url, status_code)


def record_broken_link(scan, source_url, target_url, status_code):
    """Record one finding per target URL, preserving compact reports."""
    try:
        BrokenLink.objects.create(
            scan=scan,
            source_url=source_url,
            target_url=target_url,
            status_code=status_code or 0,
            review_status="new",
        )
        print(f"  ✗ Broken link: {target_url} ({status_code or 0})")
    except IntegrityError:
        pass


def cleanup_old_scans(days_to_keep=90):
    """
    Delete scans older than the specified number of days.
    Related URLs and BrokenLinks will be automatically deleted via CASCADE.
    """
    from datetime import timedelta

    cutoff_date = timezone.now() - timedelta(days=days_to_keep)
    old_scans = Scan.objects.filter(started_at__lt=cutoff_date)
    count = old_scans.count()

    if count > 0:
        old_scans.delete()
        print(f"Deleted {count} scan(s) older than {days_to_keep} days")
        return count

    print(f"No scans older than {days_to_keep} days found")
    return 0

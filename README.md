# Wagtail Link Audit

[![PyPI](https://img.shields.io/pypi/v/wagtail-linkaudit)](https://pypi.org/project/wagtail-linkaudit/)
[![Python](https://img.shields.io/pypi/pyversions/wagtail-linkaudit)](https://pypi.org/project/wagtail-linkaudit/)
[![Tests](https://github.com/donaldushman/wagtail-linkaudit/actions/workflows/tests.yml/badge.svg)](https://github.com/donaldushman/wagtail-linkaudit/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A Django/Wagtail app for scanning websites for broken links with an integrated review workflow for content managers.

Wagtail Link Audit uses native Wagtail administration interfaces and requires no additional task queue infrastructure or third-party link checking services.

## Documentation

- [Installation and upgrade instructions](INSTALL.md)
- [User guide for content managers](USER_GUIDE.md)
- [Changelog](CHANGELOG.md)

---

## Features

### Link Scanning

* Crawls website pages by following internal links
* Checks external links for broken or problematic responses
* Configurable crawl depth and page limits
* Support for scanning multiple hostnames in a single report
* Simple synchronous execution (no Celery, Redis, or task queue required)

### Review Workflow

* Native Wagtail administration interfaces
* Severity-based categorization of broken links
* Status tracking (New, Under Review, Fixed, Whitelisted)
* Review notes for team communication
* Automatic reviewer and review date tracking
* Filtering and CSV export
* Protection of scanner-generated records from manual modification or deletion

### Whitelisting

* Exclude specific URLs or URL prefixes
* Exclude entire domains that intentionally block automated requests
* Prevent known false positives from appearing in future scans

### Notifications

* Email summary sent when scans complete
* Includes scan statistics, critical issue counts, and direct links to results
* Configurable recipients through Django settings and Wagtail Admin
* Automatic recipient deduplication

---

## Requirements

* Python 3.10 or later
* Django 5.2 or later
* Wagtail 7.0 or later

Python, Django, and Wagtail versions must be mutually compatible.

Version 2.0 uses native Wagtail administration interfaces and no longer requires `wagtail-modeladmin`.

---

## Installation

### Install from PyPI

```bash
pip install wagtail-linkaudit
```

For reproducible deployments, add a pinned version to your `requirements.txt`:

```text
wagtail-linkaudit==2.0.0
```

### Configure Django

Add the app to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    ...
    "wagtail_linkaudit",
]
```

Configure settings:

```python
BASE_URL = "https://mywebsite.com"
WAGTAIL_SITE_NAME = "My Website"

LINKAUDIT_EMAIL_RECIPIENTS = [
    "admin@example.com",
]

WAGTAILADMIN_NOTIFICATION_FROM_EMAIL = "noreply@example.com"
```

Optionally, configure multiple starting URLs:

```python
LINKAUDIT_URLS = [
    "https://www.example.com",
    "https://docs.example.com",
]
```

Run migrations:

```bash
python manage.py migrate
```

Link Audit will appear under Settings in Wagtail Admin.

For additional installation and configuration information, see [INSTALL.md](INSTALL.md).

---

## Upgrading from Version 1.x

Version 2.0 replaces the legacy `wagtail-modeladmin` implementation with native Wagtail administration interfaces.

Update the package:

```bash
pip install --upgrade wagtail-linkaudit
```

If no other installed application requires `wagtail-modeladmin`, remove it from `INSTALLED_APPS` and your project dependencies.

The `WAGTAIL_ADMIN_URL` setting is no longer needed. Administration links are generated automatically using Django's URL reversing.

Version 2.0 introduces no new database migrations. Existing scan history, broken links, whitelists, email recipients, and review notes are preserved.

Review your Wagtail group permissions after upgrading to ensure content managers have appropriate access to the new administration interfaces.

---

## Running a Scan

Run a scan using the configured starting URL or URLs:

```bash
python manage.py run_link_scan
```

Common options:

```bash
python manage.py run_link_scan --max-pages 1000
python manage.py run_link_scan --max-depth 5
python manage.py run_link_scan --url https://example.com
python manage.py run_link_scan --url https://www.example.com --url https://docs.example.com
```

| Option | Description |
| --- | --- |
| `--url` | Starting URL (repeat for each hostname) |
| `--max-pages` | Maximum pages to crawl (default: 500) |
| `--max-depth` | Maximum crawl depth (default: 3) |

When the scan completes, notification emails are sent automatically.

When multiple URLs are supplied, their exact hostnames form the crawl scope. They share one page limit, scan record, report, and notification. Other subdomains are treated as external unless they are also supplied.

With no `--url`, the command uses `LINKAUDIT_URLS` and then falls back to `BASE_URL`.

---

## Wagtail Administration

Link Audit is available under:

**Wagtail Admin → Settings → Link Audit**

The following administration interfaces are provided:

| Interface | Purpose |
| --- | --- |
| Broken Links | Review and resolve reported link issues |
| Scans | View scan history and access individual scan results |
| Whitelisted URLs | Manage URL exclusions |
| Email Recipients | Manage notification recipients |
| All URLs | Inspect URLs checked during scans |

Access to each interface is controlled through Wagtail's permission system.

Scan history and scanned URLs are read-only. Broken link records allow review-related changes while protecting scanner-generated information.

Scanner-generated records cannot be manually added or deleted through the Wagtail administration interfaces. Historical scan data can be removed using the provided cleanup management command.

---

## Reviewing Results

After a scan completes, results can be reviewed in:

**Wagtail Admin → Settings → Link Audit → Broken Links**

Broken links are categorized by severity:

| Severity | Status Codes |
| --- | --- |
| Critical | 400, 404, 410, connection failures |
| Investigate | 401, 403, 429 |
| Error | Other reported error responses, including 5xx |

Available actions:

* Mark links as Under Review
* Mark links as Fixed
* Add or update review notes
* Whitelist URLs directly from scan results
* Export results to CSV
* Filter by scan, review status, or HTTP status code
* Search reported links

The reviewer and review date are recorded automatically when a link's review status changes.

Individual scan results can also be accessed directly from the Scans interface.

---

## Managing Whitelists

Whitelists prevent known or acceptable issues from appearing in future reports.

### URL Whitelist

Available in:

**Wagtail Admin → Settings → Link Audit → Whitelisted URLs**

Supported match types:

* Exact URL
* URL Prefix

URLs can also be whitelisted directly from the Broken Links interface by users with the appropriate permissions.

### Domain Whitelist

Available in Django Admin for superusers.

Useful for domains that commonly block automated requests, such as:

* LinkedIn
* Facebook
* X / Twitter
* Instagram

---

## Email Notifications

Email notifications include scan statistics, scanned websites, issue counts, and a direct link to the corresponding scan results in Wagtail Admin.

Recipients can be managed in two ways.

### Settings

```python
LINKAUDIT_EMAIL_RECIPIENTS = [
    "developers@example.com",
]
```

These recipients are always included.

### Wagtail Admin

**Settings → Link Audit → Email Recipients**

Users with appropriate permissions can:

* Add and remove recipients
* Associate names with email addresses
* Disable recipients temporarily

Recipients from settings and active database records are combined automatically. Duplicate email addresses are removed before sending notifications.

If no recipients are configured, the notification sender address is used as a fallback.

Notifications use the project's configured Django email backend.

---

## Scheduling Scans

Scans can be scheduled using any scheduler capable of running Django management commands.

Examples include:

* Cron
* Systemd Timers
* Heroku Scheduler
* Windows Task Scheduler

Example:

```bash
python manage.py run_link_scan
```

No worker processes or task queue infrastructure are required.

Scans run synchronously, so the scheduling environment must allow sufficient execution time for the configured crawl limits.

---

## Cleanup

Remove old scan data:

```bash
python manage.py cleanup_old_scans --days 90
```

This command is typically scheduled monthly to prevent unnecessary accumulation of historical scan data.

---

## Management Commands

| Command | Purpose |
| --- | --- |
| `run_link_scan` | Run a link audit scan |
| `cleanup_old_scans --days 90` | Remove old scan data |
| `stop_running_scans` | Stop scans marked as running |
| `stop_running_scans --mark-as=failed` | Mark abandoned scans as failed |

All commands are executed through Django's management command interface:

```bash
python manage.py <command>
```

---

## Settings Reference

| Setting | Description |
| --- | --- |
| `BASE_URL` | Base URL used as the scan starting point |
| `LINKAUDIT_URLS` | Starting URLs combined into one scan; takes precedence over `BASE_URL` |
| `WAGTAIL_SITE_NAME` | Fallback site name used in notifications |
| `LINKAUDIT_EMAIL_RECIPIENTS` | Recipients always included in notifications |
| `WAGTAILADMIN_NOTIFICATION_FROM_EMAIL` | Notification sender address |

Notification site information is obtained from the default Wagtail Site when available, with Django settings providing fallback values.

Administration links are generated automatically and support custom Wagtail administration URL prefixes.

---

## Development and Testing

The repository includes a standalone Wagtail sandbox for local development and testing. The sandbox is not included in the PyPI distribution.

Clone the repository:

```bash
git clone https://github.com/donaldushman/wagtail-linkaudit.git
cd wagtail-linkaudit
```

Create a virtual environment and install development dependencies:

```bash
python -m venv venv
source venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pip install -r sandbox/requirements.txt
```

Initialize the sandbox:

```bash
cd sandbox

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
# Wagtail Link Audit

A Django/Wagtail app for scanning websites for broken links with an integrated review workflow for content managers.

## Features

### Link Scanning

* Crawls website pages by following internal links
* Checks external links for broken or problematic responses
* Configurable crawl depth and page limits
* Simple synchronous execution (no Celery, Redis, or task queue required)

### Review Workflow

* Scan results available directly in Wagtail Admin
* Severity-based categorization of broken links
* Status tracking (New, Under Review, Fixed, Whitelisted)
* Notes for team communication
* CSV export support

### Whitelisting

* Exclude specific URLs or URL patterns
* Exclude entire domains that intentionally block automated requests
* Prevent known false positives from appearing in future scans

### Notifications

* Email summary sent when scans complete
* Includes critical issue counts and direct links to results
* Configurable recipient list

---

## Installation

### Install from GitHub

Add to your `requirements.txt`:

```text
wagtail-linkaudit @ git+https://github.com/donaldushman/wagtail-linkaudit.git@v1.0.0
```

Or install directly:

```bash
pip install git+https://github.com/donaldushman/wagtail-linkaudit.git@v1.0.0
```

Using a tagged release is recommended for reproducible deployments.

### Configure Django

Add the app to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    ...
    'wagtail_modeladmin',
    'wagtail_linkaudit',
]
```

Configure settings:

```python
LINKAUDIT_EMAIL_RECIPIENTS = ['admin@example.com']

WAGTAIL_SITE_NAME = 'My Website'
BASE_URL = 'https://mywebsite.com'

# Optional: scan several explicitly allowed hostnames in one report.
LINKAUDIT_URLS = [
    'https://www.example.com',
    'https://docs.example.com',
]

WAGTAIL_ADMIN_URL = '/admin/'
WAGTAILADMIN_NOTIFICATION_FROM_EMAIL = 'noreply@example.com'
```

Run migrations:

```bash
python manage.py migrate
```

---

## Running a Scan

Run a scan using the configured `BASE_URL`:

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

| Option        | Description                           |
| ------------- | ------------------------------------- |
| `--url`       | Starting URL (repeat for each hostname) |
| `--max-pages` | Maximum pages to crawl (default: 500) |
| `--max-depth` | Maximum crawl depth (default: 3)      |

When the scan completes, notification emails are sent automatically.

When multiple URLs are supplied, their exact hostnames form the crawl scope. They
share one page limit, scan record, report, and notification. Other subdomains are
treated as external unless they are also supplied. With no `--url`, the command
uses `LINKAUDIT_URLS` and then falls back to `BASE_URL` for compatibility.

---

## Reviewing Results

After a scan completes, results can be reviewed in:

**Wagtail Admin → Settings → Link Audit → Broken Links**

Broken links are grouped by severity:

| Severity    | Typical Status Codes               |
| ----------- | ---------------------------------- |
| Critical    | 400, 404, 410, connection failures |
| Investigate | 401, 403, 429, 5xx                 |

Available actions:

* Mark links as Under Review
* Mark links as Fixed
* Add review notes
* Export results to CSV
* Whitelist URLs
* Filter by scan, status, or search term

---

## Managing Whitelists

Whitelists prevent known or acceptable issues from appearing in future reports.

### URL Whitelist

Available in:

**Wagtail Admin → Settings → Link Audit → Whitelisted URLs**

Supported match types:

* Exact URL
* URL Prefix

### Domain Whitelist

Available in Django Admin for superusers.

Useful for domains that commonly block automated requests, such as:

* LinkedIn
* Facebook
* X / Twitter
* Instagram

---

## Email Notifications

Recipients can be managed in two ways.

### Settings

```python
LINKAUDIT_EMAIL_RECIPIENTS = [
    'developers@example.com'
]
```

These recipients are always included.

### Wagtail Admin

**Settings → Link Audit → Email Recipients**

Content managers can:

* Add recipients
* Disable recipients temporarily
* Add notes and descriptions

Recipients from settings and the database are combined automatically.

---

## Scheduling Scans

Scans can be scheduled using any scheduler capable of running management commands.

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

---

## Cleanup

Remove old scan data:

```bash
python manage.py cleanup_old_scans --days 90
```

This command is typically scheduled monthly.

---

## Management Commands

Run a scan:

```bash
python manage.py run_link_scan
```

Clean up old scans:

```bash
python manage.py cleanup_old_scans --days 90
```

Stop scans marked as running:

```bash
python manage.py stop_running_scans
```

Mark abandoned scans as failed:

```bash
python manage.py stop_running_scans --mark-as=failed
```

---

## Settings Reference

| Setting                                | Description                                 |
| -------------------------------------- | ------------------------------------------- |
| `BASE_URL`                             | Base URL used as the scan starting point    |
| `LINKAUDIT_URLS`                       | Starting URLs combined into one scan; takes precedence over `BASE_URL` |
| `WAGTAIL_SITE_NAME`                    | Site name used in notifications             |
| `LINKAUDIT_EMAIL_RECIPIENTS`           | Recipients always included in notifications |
| `WAGTAIL_ADMIN_URL`                    | Custom admin path (default: `/admin/`)      |
| `WAGTAILADMIN_NOTIFICATION_FROM_EMAIL` | Notification sender address                 |

---

## Design Philosophy

Wagtail Link Audit intentionally avoids task queue dependencies such as Celery, Redis, RabbitMQ, or django-q2.

Benefits include:

* Simple deployment
* No additional infrastructure
* No worker processes
* Lower hosting costs
* Easier debugging and maintenance

For most small to medium-sized websites, scheduled synchronous scans are sufficient while keeping the installation and operational footprint minimal.

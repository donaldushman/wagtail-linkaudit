# Quick Installation Guide

## Requirements

* Python 3.10 or later
* Django 5.2 or later
* Wagtail 7.0 or later

Python, Django, and Wagtail versions must be mutually compatible.

## Installation

### Add to requirements.txt (Recommended)

```text
wagtail-linkaudit==2.0.0
```

Then install your project dependencies:

```bash
pip install -r requirements.txt
```

### Direct Installation

```bash
pip install wagtail-linkaudit
```

Pinning a specific version in `requirements.txt` is recommended for reproducible deployments and predictable upgrades.

## Django Setup

Add the application to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    # ... other apps
    "wagtail_linkaudit",
]
```

Configure your website's starting URL:

```python
BASE_URL = "https://mywebsite.com"
```

Optionally, configure multiple starting URLs to combine several hostnames in a single scan:

```python
LINKAUDIT_URLS = [
    "https://www.example.com",
    "https://docs.example.com",
]
```

Configure email notifications:

```python
LINKAUDIT_EMAIL_RECIPIENTS = [
    "admin@example.com",
]

WAGTAILADMIN_NOTIFICATION_FROM_EMAIL = "noreply@example.com"
```

An optional fallback site name can also be configured:

```python
WAGTAIL_SITE_NAME = "My Website"
```

The default Wagtail Site is used for notification site information when available.

Run migrations:

```bash
python manage.py migrate
```

## Verify Installation

Run Django's system checks:

```bash
python manage.py check
```

Log into Wagtail Admin and navigate to:

**Settings → Link Audit**

The following administration interfaces should be available to users with appropriate permissions:

* Broken Links
* Scans
* Whitelisted URLs
* Email Recipients
* All URLs

Run a small initial scan to verify functionality:

```bash
python manage.py run_link_scan --max-pages 10 --max-depth 2
```

Review the scan results in Wagtail Admin and verify that the notification email is received.

## Upgrading from Version 1.x

Version 2.0 replaces the legacy `wagtail-modeladmin` implementation with native Wagtail administration interfaces.

### 1. Update Project Dependencies

Replace the existing GitHub-based requirement:

```text
wagtail-linkaudit @ git+https://github.com/donaldushman/wagtail-linkaudit.git@v1.0.1
```

With the PyPI release:

```text
wagtail-linkaudit==2.0.0
```

Install the updated package:

```bash
pip install -r requirements.txt
```

### 2. Remove the Legacy Dependency

Wagtail Link Audit no longer requires `wagtail-modeladmin`.

If no other application in your project requires it, remove the following entry from `INSTALLED_APPS`:

```text
"wagtail_modeladmin",
```

Remove `wagtail-modeladmin` from your project dependencies, if explicitly listed.

You can also uninstall it from your local environment:

```bash
pip uninstall wagtail-modeladmin
```

### 3. Review Settings

The following setting is no longer required and can be removed:

```python
WAGTAIL_ADMIN_URL = "/admin/"
```

Administration URLs are now generated automatically using Django's URL reversing.

All other existing Link Audit settings remain supported.

### 4. Verify the Upgrade

```bash
pip show wagtail-linkaudit
pip check

python manage.py check
python manage.py migrate
```

Version 2.0 introduces no new database migrations. Existing scan history, broken links, whitelists, email recipients, and review notes are preserved.

Review Wagtail group permissions to ensure users have appropriate access to the new administration interfaces.

Run a test scan and verify that the results and notification links work as expected.

## Future Upgrades

When a new version is released, update the pinned version in `requirements.txt` and install your project dependencies:

```bash
pip install -r requirements.txt
```

Review [CHANGELOG.md](CHANGELOG.md) for release-specific changes and upgrade requirements.

## Installing from GitHub

For development or testing unreleased changes, the package can still be installed directly from GitHub:

```bash
pip install git+https://github.com/donaldushman/wagtail-linkaudit.git
```

For production deployments, installing a pinned PyPI release is recommended.

## Troubleshooting

### Link Audit Does Not Appear in Wagtail Admin

* Confirm that `wagtail_linkaudit` is included in `INSTALLED_APPS`.
* Verify that database migrations have been applied.
* Check that the user has appropriate model permissions.
* Run `python manage.py check`.

### Notification Emails Are Not Received

* Verify the project's Django email configuration.
* Confirm that notification recipients are configured in Django settings or Wagtail Admin.
* Ensure database-configured recipients are active.
* Verify that the notification sender address is permitted by your email provider.
* Review the scan command output for email delivery errors.

### Scans Remain Marked as Running

An interrupted scan may leave its status marked as running.

Use the following command to mark abandoned scans as failed:

```bash
python manage.py stop_running_scans --mark-as=failed
```

Ensure that no active scans are running before executing this command.

## Additional Documentation

* [README.md](README.md) — Features, configuration, scanning, administration, and development
* [CHANGELOG.md](CHANGELOG.md) — Release history
* [GitHub Issues](https://github.com/donaldushman/wagtail-linkaudit/issues) — Bug reports and feature requests
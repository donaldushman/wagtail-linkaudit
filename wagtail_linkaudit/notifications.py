from django.conf import settings
from django.core.mail import send_mail
from wagtail.models import Site as WagtailSite

from .models import URL, EmailRecipient
from .utils import get_scan_results_url


def send_scan_results_email(scan):
    """Send email notification with scan results"""

    # Get site information
    try:
        wagtail_site = WagtailSite.objects.filter(is_default_site=True).first()
        site_name = (
            wagtail_site.site_name
            if wagtail_site
            else getattr(settings, "WAGTAIL_SITE_NAME", "Unknown Site")
        )
        site_url = (
            wagtail_site.root_url
            if wagtail_site
            else getattr(settings, "BASE_URL", "Unknown")
        )
    except Exception:
        site_name = getattr(settings, "WAGTAIL_SITE_NAME", "Unknown Site")
        site_url = getattr(settings, "BASE_URL", "Unknown")

    # Get email recipients from both settings and database
    recipients = list(getattr(settings, "LINKAUDIT_EMAIL_RECIPIENTS", []))

    # Add active recipients from database
    db_recipients = EmailRecipient.objects.filter(is_active=True).values_list(
        "email", flat=True
    )
    recipients.extend(db_recipients)

    # Remove duplicates while preserving order
    recipients = list(dict.fromkeys(recipients))

    # Fallback if no recipients configured
    if not recipients:
        recipients = [
            getattr(
                settings, "WAGTAILADMIN_NOTIFICATION_FROM_EMAIL", "webmaster@localhost"
            )
        ]

    # Get scan statistics
    total_urls = URL.objects.filter(scan=scan).count()
    critical_count = scan.critical_broken_links_count
    needs_review_count = scan.needs_review_count

    # Build admin URL
    broken_links_url = get_scan_results_url(site_url, scan.pk)

    # Calculate duration
    duration = (
        (scan.finished_at - scan.started_at).total_seconds() / 60
        if scan.finished_at
        else 0
    )

    # Check if scan hit the page limit
    hit_limit = scan.pages_scanned >= scan.max_pages
    pages_note = " (limit reached)" if hit_limit else ""

    # Build email body
    scanned_sites = "\n".join(f"• {url}" for url in scan.start_urls)
    body = f"""Link Audit Scan Completed

Site: {site_name}
Sites scanned:
{scanned_sites}
Duration: {duration:.1f} minutes
Pages Scanned: {scan.pages_scanned}{pages_note}
URLs Checked: {total_urls}

RESULTS:
"""

    if critical_count > 0:
        body += f"• {critical_count} CRITICAL issue(s) - Requires immediate attention (404, 400, 410 errors)\n"

    if needs_review_count > critical_count:
        investigate_count = needs_review_count - critical_count
        body += f"• {investigate_count} link(s) to investigate (403, 500, etc. - may be false positives)\n"

    if needs_review_count == 0:
        body += "✓ No broken links found!\n"

    body += f"\nView full details in the admin:\n{broken_links_url}\n"

    if hit_limit:
        body += f"\nNote: Scan stopped after reaching the maximum page limit of {scan.max_pages} pages.\n"

    # Subject line
    if critical_count > 0:
        subject = f"Link Audit: {critical_count} Critical Issue(s) Found - {site_name}"
    elif needs_review_count > 0:
        subject = f"Link Audit: {needs_review_count} Link(s) Need Review - {site_name}"
    else:
        subject = f"Link Audit Complete: No Issues - {site_name}"

    from_email = getattr(
        settings, "WAGTAILADMIN_NOTIFICATION_FROM_EMAIL", "webmaster@localhost"
    )

    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=from_email,
            recipient_list=recipients,
            fail_silently=False,
        )
        print(f"\n✓ Email sent to {', '.join(recipients)}")
    except Exception as e:
        print(f"\n✗ Failed to send email: {e}")

from django.core.exceptions import PermissionDenied
from django.urls import path
from wagtail import hooks
from wagtail.snippets.models import register_snippet

from . import views
from .models import URL, BrokenLink, Scan
from .viewsets import LinkAuditViewSetGroup

# Register the native Wagtail Link Audit administration interface.
register_snippet(LinkAuditViewSetGroup)


@hooks.register("register_admin_urls")
def register_linkaudit_urls():
    """Register custom broken link review actions."""
    return [
        path(
            "linkaudit/brokenlink/<int:pk>/mark-reviewing/",
            views.mark_as_reviewing,
            name="linkaudit_mark_reviewing",
        ),
        path(
            "linkaudit/brokenlink/<int:pk>/mark-fixed/",
            views.mark_as_fixed,
            name="linkaudit_mark_fixed",
        ),
        path(
            "linkaudit/brokenlink/<int:pk>/whitelist-url/",
            views.whitelist_url,
            name="linkaudit_whitelist_url",
        ),
    ]


@hooks.register("before_delete_snippet")
def protect_scanner_generated_records(request, instances):
    """
    Prevent deletion of scanner-generated records through Wagtail.

    Older Wagtail versions check Django model permissions directly
    during bulk deletion, bypassing custom snippet permission policies.
    This hook provides an additional safeguard.
    """
    from django.db.models import Model

    if isinstance(instances, Model):
        instances = [instances]

    protected_models = (BrokenLink, Scan, URL)

    if any(isinstance(instance, protected_models) for instance in instances):
        raise PermissionDenied

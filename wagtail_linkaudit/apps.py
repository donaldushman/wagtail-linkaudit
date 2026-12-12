from django.apps import AppConfig


class WagtailLinkauditConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "wagtail_linkaudit"

    def ready(self):
        # Newer Wagtail versions provide a central permission
        # policy registry. Older versions use the policies
        # defined directly on the snippet viewsets.
        try:
            from wagtail.permissions import register_permission_policy
        except ImportError:
            return

        from .models import URL, BrokenLink, Scan
        from .viewsets import (
            ReadOnlyPermissionPolicy,
            ReviewOnlyPermissionPolicy,
        )

        register_permission_policy(
            URL,
            ReadOnlyPermissionPolicy(URL),
        )

        register_permission_policy(
            Scan,
            ReadOnlyPermissionPolicy(Scan),
        )

        register_permission_policy(
            BrokenLink,
            ReviewOnlyPermissionPolicy(BrokenLink),
        )

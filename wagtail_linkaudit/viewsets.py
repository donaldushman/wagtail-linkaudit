from urllib.parse import urlencode, urlparse

from django.db.models import Count, Q
from django.middleware.csrf import get_token
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from wagtail.admin.panels import FieldPanel
from wagtail.admin.ui.tables import Column
from wagtail.permission_policies import ModelPermissionPolicy
from wagtail.snippets.views.snippets import (
    CreateView,
    EditView,
    IndexView,
    SnippetViewSet,
    SnippetViewSetGroup,
)

from .filters import BrokenLinkFilterSet, URLFilterSet
from .models import URL, BrokenLink, EmailRecipient, Scan, WhitelistedURL


class ReadOnlyPermissionPolicy(ModelPermissionPolicy):
    """Allow viewing scanner-generated records, but not modifying them."""

    def user_has_permission(self, user, action):
        return action == "view" and super().user_has_permission(user, action)

    def user_has_any_permission(self, user, actions):
        return any(self.user_has_permission(user, action) for action in actions)

    def user_has_permission_for_instance(self, user, action, instance):
        return self.user_has_permission(user, action)

    def user_has_any_permission_for_instance(self, user, actions, instance):
        return self.user_has_any_permission(user, actions)


class ReviewOnlyPermissionPolicy(ReadOnlyPermissionPolicy):
    """Allow viewing and reviewing scanner-generated findings."""

    def user_has_permission(self, user, action):
        if action not in ("view", "change"):
            return False

        return ModelPermissionPolicy.user_has_permission(self, user, action)


class AddedByCreateView(CreateView):
    """Record the user who created an entry."""

    def save_instance(self):
        self.form.instance.added_by = self.request.user
        return super().save_instance()


class EmailRecipientViewSet(SnippetViewSet):
    model = EmailRecipient
    icon = "mail"
    menu_label = "Email Recipients"
    menu_name = "linkaudit_email_recipients"
    menu_order = 400

    add_view_class = AddedByCreateView

    list_display = (
        "email",
        "name",
        "is_active",
        "added_by",
        "added_at",
    )

    list_filter = (
        "is_active",
        "added_at",
    )

    search_fields = (
        "email",
        "name",
    )

    ordering = ("email",)

    panels = [
        FieldPanel("email"),
        FieldPanel("name"),
        FieldPanel("is_active"),
    ]


class WhitelistedURLViewSet(SnippetViewSet):
    model = WhitelistedURL
    icon = "tick-inverse"
    menu_label = "Whitelisted URLs"
    menu_name = "linkaudit_whitelisted_urls"
    menu_order = 300

    add_view_class = AddedByCreateView

    list_display = (
        "url",
        "match_type",
        "reason",
        "added_by",
        "added_at",
    )

    list_filter = (
        "match_type",
        "added_at",
    )

    search_fields = (
        "url",
        "reason",
    )

    ordering = ("url",)

    panels = [
        FieldPanel("url"),
        FieldPanel("match_type"),
        FieldPanel("reason"),
    ]


class URLViewSet(SnippetViewSet):
    model = URL

    @property
    def permission_policy(self):
        return ReadOnlyPermissionPolicy(self.model)

    icon = "link"
    menu_label = "All URLs"
    menu_name = "linkaudit_all_urls"
    menu_order = 500
    page_title = "All URLs"

    list_display = (
        Column("url", label="URL"),
        Column(
            "host",
            label="Host",
            accessor=lambda obj: urlparse(obj.url).hostname or "-",
        ),
        "scan",
        "status_code",
        "is_broken",
    )

    filterset_class = URLFilterSet

    search_fields = ("url",)
    list_per_page = 100


class ScanIndexView(IndexView):
    """Include scan statistics without additional queries per row."""

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .annotate(
                _total_urls=Count("url", distinct=True),
                _critical_count=Count(
                    "brokenlink",
                    filter=(
                        Q(brokenlink__status_code__in=[0, 400, 404, 410])
                        & ~Q(brokenlink__review_status="whitelisted")
                    ),
                    distinct=True,
                ),
                _needs_review=Count(
                    "brokenlink",
                    filter=~Q(
                        brokenlink__review_status__in=[
                            "whitelisted",
                            "fixed",
                        ]
                    ),
                    distinct=True,
                ),
            )
        )


class ScanBrokenLinksColumn(Column):
    """Link to broken link findings for a specific scan."""

    def get_value(self, instance):
        url = reverse("wagtailsnippets_wagtail_linkaudit_brokenlink:list")

        query = urlencode({"scan": instance.pk})

        return format_html(
            '<a href="{}?{}">View Broken Links</a>',
            url,
            query,
        )


class ScanViewSet(SnippetViewSet):
    model = Scan

    @property
    def permission_policy(self):
        return ReadOnlyPermissionPolicy(self.model)

    icon = "tasks"
    menu_label = "Scans"
    menu_name = "linkaudit_scans"
    menu_order = 200

    index_view_class = ScanIndexView

    list_display = (
        Column("id", label="ID"),
        "started_at",
        Column(
            "hosts",
            label="Hosts",
            accessor=lambda obj: ", ".join(obj.hosts) or "-",
        ),
        "finished_at",
        "status",
        "pages_scanned",
        Column(
            "total_urls",
            label="Total URLs",
            accessor=lambda obj: obj._total_urls,
        ),
        Column(
            "critical",
            label="Critical",
            accessor=lambda obj: obj._critical_count,
        ),
        Column(
            "needs_review",
            label="Needs Review",
            accessor=lambda obj: obj._needs_review,
        ),
        ScanBrokenLinksColumn(
            "broken_links",
            label="Actions",
        ),
    )

    list_filter = (
        "status",
        "started_at",
    )

    ordering = ("-started_at",)
    list_per_page = 50


class BrokenLinkIndexView(IndexView):
    """Optimize queries for the broken link listing."""

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related(
                "scan",
                "reviewed_by",
            )
        )


class BrokenLinkEditView(EditView):
    """Automatically record reviewer information."""

    def save_instance(self):
        if "review_status" in self.form.changed_data:
            self.form.instance.reviewed_by = self.request.user
            self.form.instance.reviewed_at = timezone.now()

        return super().save_instance()


class ReviewActionsColumn(Column):
    """Render permission-aware review actions."""

    cell_template_name = "wagtail_linkaudit/admin/review_actions.html"

    def get_cell_context_data(self, instance, parent_context):
        context = super().get_cell_context_data(
            instance,
            parent_context,
        )

        request = parent_context["request"]

        context.update(
            {
                "instance": instance,
                "request": request,
                "csrf_token": get_token(request),
                "can_review": request.user.has_perm(
                    "wagtail_linkaudit.change_brokenlink"
                ),
                "can_whitelist": request.user.has_perm(
                    "wagtail_linkaudit.add_whitelistedurl"
                ),
            }
        )

        return context


class SeverityColumn(Column):
    """Display severity and HTTP status together."""

    def get_value(self, instance):
        severity = str(instance.severity).upper()

        color = {
            "CRITICAL": "var(--w-color-text-error)",
            "INVESTIGATE": "var(--w-color-text-warning)",
            "ERROR": "inherit",
        }.get(severity, "inherit")

        return format_html(
            '<strong style="color: {};">{}</strong><br><small>HTTP {}</small>',
            color,
            severity,
            instance.status_code,
        )


class ReviewerColumn(Column):
    """Display reviewer and review timestamp together."""

    def get_value(self, instance):
        if not instance.reviewed_by:
            return "—"

        reviewed_at = instance.reviewed_at

        if reviewed_at:
            reviewed_at = timezone.localtime(reviewed_at).strftime("%b %d, %Y %H:%M")
        else:
            reviewed_at = ""

        return format_html(
            "{}<br><small>{}</small>",
            instance.reviewed_by,
            reviewed_at,
        )


class SourceURLColumn(Column):
    """Link directly to the page containing the broken link."""

    def get_value(self, instance):
        url = instance.source_url

        if not url:
            return "—"

        if urlparse(url).scheme.lower() not in ("http", "https"):
            return url

        return format_html(
            '<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>',
            url,
            url,
        )


class BrokenLinkViewSet(SnippetViewSet):
    model = BrokenLink

    @property
    def permission_policy(self):
        return ReviewOnlyPermissionPolicy(self.model)

    icon = "warning"
    menu_label = "Broken Links"
    menu_name = "linkaudit_broken_links"
    menu_order = 100

    index_view_class = BrokenLinkIndexView
    edit_view_class = BrokenLinkEditView

    list_display = (
        "target_url",
        SeverityColumn(
            "severity",
            label="Severity",
        ),
        "review_status",
        SourceURLColumn(
            "source_url",
            label="Source URL",
            sort_key="source_url",
        ),
        "scan",
        ReviewerColumn(
            "reviewer",
            label="Reviewed",
        ),
        ReviewActionsColumn(
            "review_actions",
            label="Actions",
            accessor=lambda obj: obj,
        ),
    )

    filterset_class = BrokenLinkFilterSet

    list_export = (
        "target_url",
        "source_url",
        "status_code",
        "severity",
        "review_status",
        "notes",
        "scan_id",
        "reviewed_by",
        "reviewed_at",
    )

    export_filename = "broken_links"

    search_fields = (
        "target_url",
        "source_url",
        "notes",
    )

    list_per_page = 100

    panels = [
        FieldPanel("target_url", read_only=True),
        FieldPanel("source_url", read_only=True),
        FieldPanel("status_code", read_only=True),
        FieldPanel("scan", read_only=True),
        FieldPanel("review_status"),
        FieldPanel("notes"),
        FieldPanel("reviewed_by", read_only=True),
        FieldPanel("reviewed_at", read_only=True),
    ]


class LinkAuditViewSetGroup(SnippetViewSetGroup):
    """Group the Link Audit interfaces under a single menu."""

    menu_label = "Link Audit"
    menu_name = "linkaudit"
    menu_icon = "link"
    menu_order = 900

    add_to_admin_menu = False
    add_to_settings_menu = True

    items = (
        BrokenLinkViewSet,
        ScanViewSet,
        WhitelistedURLViewSet,
        EmailRecipientViewSet,
        URLViewSet,
    )

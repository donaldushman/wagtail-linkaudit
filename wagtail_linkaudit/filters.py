import re
from urllib.parse import urlparse

import django_filters
from django.contrib import admin
from wagtail.admin.filters import WagtailFilterSet

from .models import URL, BrokenLink, Scan


def get_url_status_choices():
    """Return status codes present in scanned URLs."""
    codes = (
        URL.objects.exclude(status_code__isnull=True)
        .order_by("status_code")
        .values_list("status_code", flat=True)
        .distinct()
    )

    return [(code, str(code)) for code in codes]


def get_broken_link_status_choices():
    """Return status codes present in broken link findings."""
    codes = (
        BrokenLink.objects.order_by("status_code")
        .values_list("status_code", flat=True)
        .distinct()
    )

    return [
        (code, "Connection Error (0)" if code == 0 else str(code)) for code in codes
    ]


class ScanHostFilter(admin.SimpleListFilter):
    """Filter URL-based report rows by the explicitly configured scan hosts."""

    title = "host"
    parameter_name = "host"
    url_field = "url"

    def lookups(self, request, model_admin):
        hosts = set()
        for start_urls in Scan.objects.values_list("start_urls", flat=True):
            for url in start_urls:
                hostname = urlparse(url).hostname
                if hostname:
                    hosts.add(hostname.lower().rstrip("."))
        return [(host, host) for host in sorted(hosts)]

    def queryset(self, request, queryset):
        if not self.value():
            return queryset

        # Anchor at the URL authority boundary so `example.com.evil.test`
        # cannot match the `example.com` filter.
        host_pattern = re.escape(self.value())
        return queryset.filter(
            **{
                f"{self.url_field}__iregex": rf"^https?://{host_pattern}(?::\d+)?(?:/|$)"
            }
        )


class SourceHostFilter(ScanHostFilter):
    parameter_name = "source_host"
    url_field = "source_url"


def get_scan_host_choices():
    """Return the hostnames configured in existing scans."""
    hosts = set()

    for start_urls in Scan.objects.values_list("start_urls", flat=True):
        for url in start_urls:
            hostname = urlparse(url).hostname

            if hostname:
                hosts.add(hostname.lower().rstrip("."))

    return [(host, host) for host in sorted(hosts)]


class URLFilterSet(WagtailFilterSet):
    host = django_filters.ChoiceFilter(
        label="Host",
        choices=get_scan_host_choices,
        method="filter_host",
    )

    status_code = django_filters.TypedChoiceFilter(
        label="Status Code",
        choices=get_url_status_choices,
        coerce=int,
    )

    def filter_host(self, queryset, name, value):
        if not value:
            return queryset

        host_pattern = re.escape(value)

        return queryset.filter(url__iregex=rf"^https?://{host_pattern}(?::\d+)?(?:/|$)")

    class Meta:
        model = URL
        fields = (
            "host",
            "is_broken",
            "status_code",
            "scan",
        )


class BrokenLinkFilterSet(WagtailFilterSet):
    source_host = django_filters.ChoiceFilter(
        label="Source Host",
        choices=get_scan_host_choices,
        method="filter_source_host",
    )

    status_code = django_filters.TypedChoiceFilter(
        label="Status Code",
        choices=get_broken_link_status_choices,
        coerce=int,
    )

    def filter_source_host(self, queryset, name, value):
        if not value:
            return queryset

        host_pattern = re.escape(value)

        return queryset.filter(
            source_url__iregex=(rf"^https?://{host_pattern}(?::\d+)?(?:/|$)")
        )

    class Meta:
        model = BrokenLink
        fields = (
            "source_host",
            "review_status",
            "status_code",
            "scan",
        )

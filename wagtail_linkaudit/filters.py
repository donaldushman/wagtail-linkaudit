import re
from urllib.parse import urlparse

from django.contrib import admin

from .models import Scan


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
            **{f"{self.url_field}__iregex": rf"^https?://{host_pattern}(?::\d+)?(?:/|$)"}
        )


class SourceHostFilter(ScanHostFilter):
    parameter_name = "source_host"
    url_field = "source_url"

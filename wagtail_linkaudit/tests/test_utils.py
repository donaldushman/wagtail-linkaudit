from django.test import SimpleTestCase
from django.urls import reverse

from wagtail_linkaudit.utils import get_scan_results_url


class ScanResultsURLTests(SimpleTestCase):
    def test_scan_results_url(self):
        path = reverse("wagtailsnippets_wagtail_linkaudit_brokenlink:list")

        self.assertEqual(
            get_scan_results_url("https://example.com", 123),
            f"https://example.com{path}?scan=123",
        )

    def test_site_url_with_trailing_slash(self):
        self.assertEqual(
            get_scan_results_url("https://example.com/", 123),
            get_scan_results_url("https://example.com", 123),
        )

    def test_scan_filter_parameter(self):
        url = get_scan_results_url("https://example.com", 456)

        self.assertTrue(url.endswith("?scan=456"))

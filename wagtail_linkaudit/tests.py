from unittest.mock import Mock, patch

from django.test import SimpleTestCase, TestCase

from .models import BrokenLink
from .scanner import run_scan
from .utils import get_hostname, is_internal


class CrawlScopeTests(SimpleTestCase):
    def test_hostname_normalizes_case_port_and_trailing_dot(self):
        self.assertEqual(get_hostname("https://Docs.Example.com.:8443/path"), "docs.example.com")

    def test_only_explicit_hosts_are_internal(self):
        hosts = {"www.example.com", "docs.example.com"}

        self.assertTrue(is_internal("https://docs.example.com/page", hosts))
        self.assertFalse(is_internal("https://staging.example.com/page", hosts))
        self.assertFalse(is_internal("https://notexample.com/page", hosts))


class MultiSiteScanTests(TestCase):
    @patch("wagtail_linkaudit.scanner.send_scan_results_email")
    @patch("wagtail_linkaudit.scanner.requests.get")
    def test_combines_start_urls_and_records_internal_failure(self, mock_get, mock_email):
        responses = {
            "https://www.example.com": Mock(
                status_code=200,
                text='<a href="https://docs.example.com/missing">Missing</a>',
            ),
            "https://docs.example.com": Mock(status_code=200, text=""),
            "https://docs.example.com/missing": Mock(status_code=404, text=""),
        }
        mock_get.side_effect = lambda url, **kwargs: responses[url]

        scan = run_scan(
            ["https://www.example.com", "https://docs.example.com"],
            max_pages=10,
            max_depth=2,
        )

        self.assertEqual(scan.start_urls, ["https://www.example.com", "https://docs.example.com"])
        self.assertEqual(scan.pages_scanned, 3)
        self.assertEqual(
            BrokenLink.objects.get(scan=scan).target_url,
            "https://docs.example.com/missing",
        )
        mock_email.assert_called_once_with(scan)

# Create your tests here.

from unittest.mock import Mock, patch

from django.test import SimpleTestCase, TestCase

from wagtail_linkaudit.models import BrokenLink
from wagtail_linkaudit.scanner import run_scan
from wagtail_linkaudit.utils import (
    get_hostname,
    is_internal,
    normalize_url,
)


class CrawlScopeTests(SimpleTestCase):
    def test_hostname_normalizes_case_port_and_trailing_dot(self):
        self.assertEqual(
            get_hostname("https://Docs.Example.com.:8443/path"), "docs.example.com"
        )

    def test_only_explicit_hosts_are_internal(self):
        hosts = {"www.example.com", "docs.example.com"}

        self.assertTrue(is_internal("https://docs.example.com/page", hosts))
        self.assertFalse(is_internal("https://staging.example.com/page", hosts))
        self.assertFalse(is_internal("https://notexample.com/page", hosts))


class MultiSiteScanTests(TestCase):
    @patch("wagtail_linkaudit.scanner.send_scan_results_email")
    @patch("wagtail_linkaudit.scanner.requests.get")
    def test_combines_start_urls_and_records_internal_failure(
        self, mock_get, mock_email
    ):
        responses = {
            "https://www.example.com": Mock(
                url="https://www.example.com",
                status_code=200,
                text='<a href="https://docs.example.com/missing">Missing</a>',
            ),
            "https://docs.example.com": Mock(status_code=200, text=""),
            "https://docs.example.com/missing": Mock(status_code=404, text=""),
        }
        mock_get.side_effect = lambda url, responses=responses, **kwargs: responses[url]

        scan = run_scan(
            ["https://www.example.com", "https://docs.example.com"],
            max_pages=10,
            max_depth=2,
        )

        self.assertEqual(
            scan.start_urls, ["https://www.example.com", "https://docs.example.com"]
        )
        self.assertEqual(scan.pages_scanned, 3)
        self.assertEqual(
            BrokenLink.objects.get(scan=scan).target_url,
            "https://docs.example.com/missing",
        )
        mock_email.assert_called_once_with(scan)


class NormalizeURLTests(SimpleTestCase):
    def test_preserves_paths_while_removing_query_and_fragment(self):
        for path in ("", "/", "/docs", "/docs/", "/docs//", "/docs/index.html"):
            with self.subTest(path=path):
                url = f"https://example.com{path}"
                self.assertEqual(normalize_url(url + "?version=1#section"), url)


class RelativeLinkScanTests(TestCase):
    @patch("wagtail_linkaudit.scanner.send_scan_results_email")
    @patch("wagtail_linkaudit.scanner.requests.get")
    def test_resolves_links_from_final_response_url(self, mock_get, mock_email):
        cases = (
            ("/docs/", "/docs/"),
            ("/docs", "/docs/"),
            ("/old-docs/", "/docs/"),
            ("/docs/index.html", "/docs/index.html"),
        )
        for start_path, final_path in cases:
            with self.subTest(start_path=start_path, final_path=final_path):
                start_url = "https://example.com" + start_path
                final_url = "https://example.com" + final_path
                child_url = "https://example.com/docs/guide/"
                target_url = "https://example.com/docs/guide/architecture.html"
                responses = {
                    start_url: Mock(
                        url=final_url,
                        status_code=200,
                        text='<a href="guide/?version=1#intro">Guide</a>',
                    ),
                    child_url: Mock(
                        url=child_url,
                        status_code=200,
                        text='<a href="architecture.html">Architecture</a>',
                    ),
                    target_url: Mock(url=target_url, status_code=200, text=""),
                }
                mock_get.reset_mock()
                mock_get.side_effect = lambda url, responses=responses, **kwargs: (
                    responses[url]
                )

                scan = run_scan(start_url, max_pages=10, max_depth=2)

                self.assertEqual(scan.start_urls, [start_url])
                self.assertEqual(scan.pages_scanned, 3)
                self.assertEqual(
                    [call.args[0] for call in mock_get.call_args_list],
                    [start_url, child_url, target_url],
                )
                self.assertFalse(BrokenLink.objects.filter(scan=scan).exists())

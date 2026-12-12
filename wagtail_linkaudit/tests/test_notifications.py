from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from wagtail.models import Site

from wagtail_linkaudit.models import EmailRecipient, Scan
from wagtail_linkaudit.notifications import send_scan_results_email
from wagtail_linkaudit.utils import get_scan_results_url


@override_settings(
    LINKAUDIT_EMAIL_RECIPIENTS=["settings@example.com"],
    WAGTAILADMIN_NOTIFICATION_FROM_EMAIL="sender@example.com",
)
class ScanNotificationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.scan = Scan.objects.create(
            start_urls=[
                "https://example.com/",
                "https://docs.example.com/",
            ],
            status="completed",
            pages_scanned=10,
            finished_at=timezone.now(),
        )

    @patch("wagtail_linkaudit.notifications.send_mail")
    def test_notification_includes_scan_results_url(self, mock_send):
        send_scan_results_email(self.scan)

        site = Site.objects.get(is_default_site=True)
        expected_url = get_scan_results_url(
            site.root_url,
            self.scan.pk,
        )

        mock_send.assert_called_once()
        self.assertIn(
            expected_url,
            mock_send.call_args.kwargs["message"],
        )

    @patch("wagtail_linkaudit.notifications.send_mail")
    def test_notification_includes_all_scanned_sites(self, mock_send):
        send_scan_results_email(self.scan)

        mock_send.assert_called_once()
        message = mock_send.call_args.kwargs["message"]

        for url in self.scan.start_urls:
            self.assertIn(url, message)

    @patch("wagtail_linkaudit.notifications.send_mail")
    def test_combines_and_deduplicates_recipients(self, mock_send):
        EmailRecipient.objects.create(
            email="database@example.com",
            is_active=True,
        )
        EmailRecipient.objects.create(
            email="settings@example.com",
            is_active=True,
        )

        send_scan_results_email(self.scan)

        mock_send.assert_called_once()
        self.assertEqual(
            mock_send.call_args.kwargs["recipient_list"],
            ["settings@example.com", "database@example.com"],
        )

    @patch("wagtail_linkaudit.notifications.send_mail")
    def test_excludes_inactive_recipients(self, mock_send):
        EmailRecipient.objects.create(
            email="inactive@example.com",
            is_active=False,
        )

        send_scan_results_email(self.scan)

        mock_send.assert_called_once()
        self.assertEqual(
            mock_send.call_args.kwargs["recipient_list"],
            ["settings@example.com"],
        )

    @override_settings(LINKAUDIT_EMAIL_RECIPIENTS=[])
    @patch("wagtail_linkaudit.notifications.send_mail")
    def test_fallback_recipient(self, mock_send):
        send_scan_results_email(self.scan)

        mock_send.assert_called_once()
        self.assertEqual(
            mock_send.call_args.kwargs["recipient_list"],
            ["sender@example.com"],
        )

    @patch("wagtail_linkaudit.notifications.send_mail")
    def test_email_delivery_failure_does_not_raise(self, mock_send):
        mock_send.side_effect = RuntimeError("Email delivery failed")

        send_scan_results_email(self.scan)

        mock_send.assert_called_once()

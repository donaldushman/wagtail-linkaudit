from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from wagtail_linkaudit.models import (
    URL,
    BrokenLink,
    EmailRecipient,
    Scan,
    WhitelistedURL,
)

User = get_user_model()


class AdminPermissionTests(TestCase):
    """Test native Wagtail administration and permission restrictions."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="test-password",
        )

        cls.scan = Scan.objects.create(
            start_urls=["https://example.com/"],
            status="completed",
        )

        cls.url = URL.objects.create(
            scan=cls.scan,
            url="https://example.com/",
            status_code=200,
            is_broken=False,
        )

        cls.link = BrokenLink.objects.create(
            scan=cls.scan,
            source_url="https://example.com/",
            target_url="https://example.com/missing/",
            status_code=404,
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def admin_url(self, model, action, instance=None):
        """Resolve a native Wagtail snippet administration URL."""
        name = model.snippet_viewset.get_url_name(action)
        args = [instance.pk] if instance is not None else []

        return reverse(name, args=args)

    def assert_permission_denied(self, response):
        """Verify that Wagtail rejected an administrative action."""
        self.assertRedirects(
            response,
            reverse("wagtailadmin_home"),
            fetch_redirect_response=False,
        )

    def test_all_admin_listings_are_accessible(self):
        for model in (
            BrokenLink,
            Scan,
            WhitelistedURL,
            EmailRecipient,
            URL,
        ):
            with self.subTest(model=model.__name__):
                response = self.client.get(self.admin_url(model, "list"))

                self.assertEqual(response.status_code, 200)

    def test_read_only_permission_policies(self):
        for model, instance in (
            (Scan, self.scan),
            (URL, self.url),
        ):
            policy = model.snippet_viewset.permission_policy

            with self.subTest(model=model.__name__):
                self.assertTrue(policy.user_has_permission(self.admin, "view"))

                for action in ("add", "change", "delete"):
                    self.assertFalse(policy.user_has_permission(self.admin, action))

                    self.assertFalse(
                        policy.user_has_permission_for_instance(
                            self.admin,
                            action,
                            instance,
                        )
                    )

    def test_broken_link_review_only_permission_policy(self):
        policy = BrokenLink.snippet_viewset.permission_policy

        for action in ("view", "change"):
            self.assertTrue(policy.user_has_permission(self.admin, action))

        for action in ("add", "delete"):
            self.assertFalse(policy.user_has_permission(self.admin, action))

            self.assertFalse(
                policy.user_has_permission_for_instance(
                    self.admin,
                    action,
                    self.link,
                )
            )

    def test_read_only_add_views_are_restricted(self):
        for model in (Scan, URL):
            url = self.admin_url(model, "add")

            with self.subTest(model=model.__name__):
                self.assert_permission_denied(self.client.get(url))
                self.assert_permission_denied(self.client.post(url))

        self.assertEqual(Scan.objects.count(), 1)
        self.assertEqual(URL.objects.count(), 1)

    def test_read_only_edit_views_are_restricted(self):
        for model, instance in (
            (Scan, self.scan),
            (URL, self.url),
        ):
            url = self.admin_url(model, "edit", instance)

            with self.subTest(model=model.__name__):
                self.assert_permission_denied(
                    self.client.post(
                        url,
                        {
                            "status": "failed",
                            "status_code": 500,
                            "is_broken": True,
                        },
                    )
                )

        self.scan.refresh_from_db()
        self.url.refresh_from_db()

        self.assertEqual(self.scan.status, "completed")
        self.assertEqual(self.url.status_code, 200)
        self.assertFalse(self.url.is_broken)

    def test_read_only_delete_views_are_restricted(self):
        for model, instance in (
            (Scan, self.scan),
            (URL, self.url),
        ):
            url = self.admin_url(model, "delete", instance)

            with self.subTest(model=model.__name__):
                self.assert_permission_denied(self.client.get(url))
                self.assert_permission_denied(self.client.post(url))

        self.assertTrue(Scan.objects.filter(pk=self.scan.pk).exists())

        self.assertTrue(URL.objects.filter(pk=self.url.pk).exists())

    def test_broken_link_add_view_is_restricted(self):
        url = self.admin_url(BrokenLink, "add")

        self.assert_permission_denied(self.client.get(url))
        self.assert_permission_denied(self.client.post(url))

        self.assertEqual(BrokenLink.objects.count(), 1)

    def test_broken_link_delete_view_is_restricted(self):
        url = self.admin_url(BrokenLink, "delete", self.link)

        self.assert_permission_denied(self.client.get(url))
        self.assert_permission_denied(self.client.post(url))

        self.assertTrue(BrokenLink.objects.filter(pk=self.link.pk).exists())

    def test_broken_link_edit_view_is_accessible(self):
        response = self.client.get(self.admin_url(BrokenLink, "edit", self.link))

        self.assertEqual(response.status_code, 200)

    def test_managed_models_allow_normal_permissions(self):
        for model in (EmailRecipient, WhitelistedURL):
            policy = model.snippet_viewset.permission_policy

            for action in ("view", "add", "change", "delete"):
                with self.subTest(
                    model=model.__name__,
                    action=action,
                ):
                    self.assertTrue(policy.user_has_permission(self.admin, action))

    def test_email_recipient_creator_is_recorded(self):
        response = self.client.post(
            self.admin_url(EmailRecipient, "add"),
            {
                "email": "notifications@example.com",
                "name": "Notifications",
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 302)

        recipient = EmailRecipient.objects.get(email="notifications@example.com")

        self.assertEqual(recipient.added_by, self.admin)
        self.assertEqual(recipient.name, "Notifications")
        self.assertTrue(recipient.is_active)

    def test_whitelisted_url_creator_is_recorded(self):
        response = self.client.post(
            self.admin_url(WhitelistedURL, "add"),
            {
                "url": "https://example.com/ignored/",
                "match_type": "exact",
                "reason": "Known false positive",
            },
        )

        self.assertEqual(response.status_code, 302)

        entry = WhitelistedURL.objects.get(url="https://example.com/ignored/")

        self.assertEqual(entry.added_by, self.admin)
        self.assertEqual(entry.match_type, "exact")
        self.assertEqual(entry.reason, "Known false positive")

    def test_broken_link_edit_records_reviewer(self):
        response = self.client.post(
            self.admin_url(BrokenLink, "edit", self.link),
            {
                "review_status": "reviewing",
                "notes": "Investigating this broken link.",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.link.refresh_from_db()

        self.assertEqual(self.link.review_status, "reviewing")
        self.assertEqual(
            self.link.notes,
            "Investigating this broken link.",
        )
        self.assertEqual(self.link.reviewed_by, self.admin)
        self.assertIsNotNone(self.link.reviewed_at)

    def test_notes_only_edit_preserves_reviewer(self):
        from django.utils import timezone

        original_reviewer = User.objects.create_user(
            username="original-reviewer",
        )

        original_reviewed_at = timezone.now()

        self.link.review_status = "reviewing"
        self.link.reviewed_by = original_reviewer
        self.link.reviewed_at = original_reviewed_at
        self.link.save()

        response = self.client.post(
            self.admin_url(BrokenLink, "edit", self.link),
            {
                "review_status": "reviewing",
                "notes": "Additional investigation notes.",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.link.refresh_from_db()

        self.assertEqual(
            self.link.notes,
            "Additional investigation notes.",
        )
        self.assertEqual(
            self.link.reviewed_by,
            original_reviewer,
        )
        self.assertEqual(
            self.link.reviewed_at,
            original_reviewed_at,
        )

    def test_scanner_generated_fields_are_protected(self):
        other_scan = Scan.objects.create(
            start_urls=["https://other.example.com/"],
        )

        response = self.client.post(
            self.admin_url(BrokenLink, "edit", self.link),
            {
                "review_status": "fixed",
                "notes": "Link corrected.",
                "target_url": "https://modified.example.com/",
                "source_url": "https://modified.example.com/",
                "status_code": 200,
                "scan": other_scan.pk,
                "reviewed_by": "",
                "reviewed_at": "",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.link.refresh_from_db()

        self.assertEqual(
            self.link.target_url,
            "https://example.com/missing/",
        )
        self.assertEqual(
            self.link.source_url,
            "https://example.com/",
        )
        self.assertEqual(self.link.status_code, 404)
        self.assertEqual(self.link.scan, self.scan)

        self.assertEqual(self.link.review_status, "fixed")
        self.assertEqual(self.link.notes, "Link corrected.")
        self.assertEqual(self.link.reviewed_by, self.admin)
        self.assertIsNotNone(self.link.reviewed_at)

    def test_broken_links_can_be_filtered_by_scan(self):
        other_scan = Scan.objects.create(
            start_urls=["https://other.example.com/"],
        )

        other_link = BrokenLink.objects.create(
            scan=other_scan,
            source_url="https://other.example.com/",
            target_url="https://other.example.com/missing/",
            status_code=404,
        )

        response = self.client.get(
            self.admin_url(BrokenLink, "list"),
            {"scan": self.scan.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.link.target_url)
        self.assertNotContains(response, other_link.target_url)

    def test_broken_links_csv_export(self):
        import csv
        import io

        response = self.client.get(
            self.admin_url(BrokenLink, "list"),
            {"export": "csv"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertIn(
            "broken_links",
            response["Content-Disposition"],
        )

        if response.streaming:
            content = b"".join(response.streaming_content)
        else:
            content = response.content

        rows = list(csv.reader(io.StringIO(content.decode("utf-8-sig"))))

        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[0]), 9)

        self.assertIn(self.link.target_url, rows[1])
        self.assertIn(self.link.source_url, rows[1])
        self.assertIn("404", rows[1])
        self.assertIn("CRITICAL", rows[1])

    def test_bulk_delete_preserves_scanner_generated_records(self):
        """Scanner-generated records cannot be bulk deleted."""
        for model, instance in (
            (URL, self.url),
            (BrokenLink, self.link),
            (Scan, self.scan),
        ):
            with self.subTest(model=model.__name__):
                url = reverse(
                    "wagtail_bulk_action",
                    args=[
                        "wagtail_linkaudit",
                        model._meta.model_name,
                        "delete",
                    ],
                )

                url = f"{url}?id={instance.pk}"

                self.client.get(url)

                self.assertTrue(model.objects.filter(pk=instance.pk).exists())

                self.client.post(url)

                self.assertTrue(model.objects.filter(pk=instance.pk).exists())

    def test_bulk_delete_preserves_related_records(self):
        """Bulk deletion of a scan cannot cascade to its findings."""
        url = reverse(
            "wagtail_bulk_action",
            args=["wagtail_linkaudit", "scan", "delete"],
        )

        self.client.post(f"{url}?id={self.scan.pk}")

        self.assertTrue(Scan.objects.filter(pk=self.scan.pk).exists())
        self.assertTrue(URL.objects.filter(pk=self.url.pk).exists())
        self.assertTrue(BrokenLink.objects.filter(pk=self.link.pk).exists())

    def test_bulk_delete_allows_managed_records(self):
        """Administrators can bulk delete manually managed records."""
        recipient = EmailRecipient.objects.create(
            email="delete@example.com",
            name="Delete Test",
            added_by=self.admin,
        )

        entry = WhitelistedURL.objects.create(
            url="https://example.com/ignored/",
            match_type="exact",
            added_by=self.admin,
        )

        for model, instance in (
            (EmailRecipient, recipient),
            (WhitelistedURL, entry),
        ):
            with self.subTest(model=model.__name__):
                url = reverse(
                    "wagtail_bulk_action",
                    args=[
                        "wagtail_linkaudit",
                        model._meta.model_name,
                        "delete",
                    ],
                )

                self.client.post(f"{url}?id={instance.pk}")

                self.assertFalse(model.objects.filter(pk=instance.pk).exists())

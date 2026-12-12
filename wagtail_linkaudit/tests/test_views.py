from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse

from wagtail_linkaudit.models import (
    BrokenLink,
    Scan,
    WhitelistedURL,
)

User = get_user_model()


class ReviewActionTests(TestCase):
    """Test broken link review actions and permission enforcement."""

    @classmethod
    def setUpTestData(cls):
        cls.reviewer = User.objects.create_user(
            username="reviewer",
            password="test-password",
        )

        cls.unprivileged_user = User.objects.create_user(
            username="unprivileged",
            password="test-password",
        )

        cls.whitelist_user = User.objects.create_user(
            username="whitelist-user",
            password="test-password",
        )

        cls.change_permission = Permission.objects.get(
            content_type__app_label="wagtail_linkaudit",
            codename="change_brokenlink",
        )

        cls.whitelist_permission = Permission.objects.get(
            content_type__app_label="wagtail_linkaudit",
            codename="add_whitelistedurl",
        )

        cls.admin_permission = Permission.objects.get(
            content_type__app_label="wagtailadmin",
            codename="access_admin",
        )

        for user in (
            cls.reviewer,
            cls.unprivileged_user,
            cls.whitelist_user,
        ):
            user.user_permissions.add(cls.admin_permission)

        cls.reviewer.user_permissions.add(
            cls.change_permission,
            cls.whitelist_permission,
        )

        cls.whitelist_user.user_permissions.add(
            cls.whitelist_permission,
        )

        cls.scan = Scan.objects.create(
            start_urls=["https://example.com/"],
            status="completed",
        )

        cls.link = BrokenLink.objects.create(
            scan=cls.scan,
            source_url="https://example.com/",
            target_url="https://example.com/missing/",
            status_code=404,
        )

    def setUp(self):
        self.client.force_login(self.reviewer)

        self.reviewing_url = reverse(
            "linkaudit_mark_reviewing",
            args=[self.link.pk],
        )

        self.fixed_url = reverse(
            "linkaudit_mark_fixed",
            args=[self.link.pk],
        )

        self.whitelist_url = reverse(
            "linkaudit_whitelist_url",
            args=[self.link.pk],
        )

        self.index_url = reverse("wagtailsnippets_wagtail_linkaudit_brokenlink:list")

    def assert_review_status(self, status):
        """Verify status and reviewer attribution."""
        self.link.refresh_from_db()

        self.assertEqual(self.link.review_status, status)
        self.assertEqual(self.link.reviewed_by, self.reviewer)
        self.assertIsNotNone(self.link.reviewed_at)

    def assert_link_unchanged(self):
        """Verify that a rejected action did not modify the link."""
        self.link.refresh_from_db()

        self.assertEqual(self.link.review_status, "new")
        self.assertIsNone(self.link.reviewed_by)
        self.assertIsNone(self.link.reviewed_at)
        self.assertFalse(WhitelistedURL.objects.exists())

    def test_mark_reviewing(self):
        response = self.client.post(self.reviewing_url)

        self.assertRedirects(
            response,
            self.index_url,
            fetch_redirect_response=False,
        )

        self.assert_review_status("reviewing")

    def test_mark_fixed(self):
        response = self.client.post(self.fixed_url)

        self.assertRedirects(
            response,
            self.index_url,
            fetch_redirect_response=False,
        )

        self.assert_review_status("fixed")

    def test_whitelist_url(self):
        response = self.client.post(self.whitelist_url)

        self.assertRedirects(
            response,
            self.index_url,
            fetch_redirect_response=False,
        )

        self.assert_review_status("whitelisted")

        entry = WhitelistedURL.objects.get(
            url=self.link.target_url,
        )

        self.assertEqual(entry.match_type, "exact")
        self.assertEqual(entry.added_by, self.reviewer)

    def test_duplicate_whitelisting(self):
        self.client.post(self.whitelist_url)
        response = self.client.post(self.whitelist_url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(WhitelistedURL.objects.count(), 1)

        self.assert_review_status("whitelisted")

    def test_existing_prefix_whitelist_is_preserved(self):
        entry = WhitelistedURL.objects.create(
            url=self.link.target_url,
            match_type="prefix",
            reason="Existing whitelist entry",
            added_by=self.whitelist_user,
        )

        response = self.client.post(self.whitelist_url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(WhitelistedURL.objects.count(), 1)

        entry.refresh_from_db()

        self.assertEqual(entry.match_type, "prefix")
        self.assertEqual(entry.reason, "Existing whitelist entry")
        self.assertEqual(entry.added_by, self.whitelist_user)

        self.assert_review_status("whitelisted")

    def test_get_requests_are_rejected(self):
        for url in (
            self.reviewing_url,
            self.fixed_url,
            self.whitelist_url,
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 405)

        self.assert_link_unchanged()

    def test_anonymous_requests_are_rejected(self):
        self.client.logout()

        for url in (
            self.reviewing_url,
            self.fixed_url,
            self.whitelist_url,
        ):
            with self.subTest(url=url):
                response = self.client.post(url)
                self.assertEqual(response.status_code, 302)

        self.assert_link_unchanged()

    def test_unprivileged_user_cannot_review_links(self):
        self.client.force_login(self.unprivileged_user)

        for url in (
            self.reviewing_url,
            self.fixed_url,
            self.whitelist_url,
        ):
            with self.subTest(url=url):
                response = self.client.post(url)

                self.assertRedirects(
                    response,
                    reverse("wagtailadmin_home"),
                    fetch_redirect_response=False,
                )

        self.assert_link_unchanged()

    def test_change_permission_alone_cannot_whitelist(self):
        self.reviewer.user_permissions.remove(
            self.whitelist_permission,
        )

        response = self.client.post(self.whitelist_url)

        self.assertRedirects(
            response,
            reverse("wagtailadmin_home"),
            fetch_redirect_response=False,
        )

        self.assert_link_unchanged()

    def test_whitelist_permission_alone_is_insufficient(self):
        self.client.force_login(self.whitelist_user)

        response = self.client.post(self.whitelist_url)

        self.assertRedirects(
            response,
            reverse("wagtailadmin_home"),
            fetch_redirect_response=False,
        )

        self.assert_link_unchanged()

    def test_post_without_csrf_token_is_rejected(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.reviewer)

        for url in (
            self.reviewing_url,
            self.fixed_url,
            self.whitelist_url,
        ):
            with self.subTest(url=url):
                response = csrf_client.post(url)
                self.assertEqual(response.status_code, 403)

        self.assert_link_unchanged()

    def test_missing_broken_link_returns_404(self):
        missing_pk = self.link.pk + 1000

        for name in (
            "linkaudit_mark_reviewing",
            "linkaudit_mark_fixed",
            "linkaudit_whitelist_url",
        ):
            with self.subTest(action=name):
                url = reverse(name, args=[missing_pk])
                response = self.client.post(url)

                self.assertEqual(response.status_code, 404)

        self.assert_link_unchanged()

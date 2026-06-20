from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import PasswordResetToken, User
from apps.audit.models import AuditLog


class AuthSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com",
            password="OldPassword123!",
            full_name="Test User",
        )
        self.client = APIClient()
        AuditLog.objects.all().delete()

    @override_settings(DEBUG=True)
    def test_password_reset_request_and_confirm(self):
        request_response = self.client.post(
            "/api/v1/auth/password/reset/request/",
            {"email": self.user.email},
            format="json",
            HTTP_USER_AGENT="test-agent",
        )

        self.assertEqual(request_response.status_code, 200)
        self.assertIn("reset_token", request_response.data)
        self.assertEqual(PasswordResetToken.objects.filter(user=self.user).count(), 1)
        self.assertTrue(
            AuditLog.objects.filter(
                action_type="password_reset_request",
                entity_type="security.auth",
                user=self.user,
            ).exists()
        )

        confirm_response = self.client.post(
            "/api/v1/auth/password/reset/confirm/",
            {
                "token": request_response.data["reset_token"],
                "new_password": "NewPassword123!",
            },
            format="json",
        )

        self.assertEqual(confirm_response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPassword123!"))
        self.assertTrue(
            PasswordResetToken.objects.filter(user=self.user, used_at__isnull=False).exists()
        )
        self.assertTrue(
            AuditLog.objects.filter(
                action_type="password_reset_confirm",
                entity_type="security.auth",
                user=self.user,
            ).exists()
        )

    def test_login_success_and_failure_are_audited(self):
        bad_response = self.client.post(
            "/api/v1/auth/login/",
            {"email": self.user.email, "password": "wrong-password"},
            format="json",
        )
        good_response = self.client.post(
            "/api/v1/auth/login/",
            {"email": self.user.email, "password": "OldPassword123!"},
            format="json",
        )

        self.assertEqual(bad_response.status_code, 401)
        self.assertEqual(good_response.status_code, 200)
        self.assertTrue(
            AuditLog.objects.filter(action_type="login_failed", user=self.user).exists()
        )
        self.assertTrue(AuditLog.objects.filter(action_type="login", user=self.user).exists())

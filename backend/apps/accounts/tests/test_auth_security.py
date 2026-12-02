from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import AuthAuditLog, CitizenProfile, OTPChallenge
from apps.accounts.providers.mock_provider import pop_last_mock_otp
from apps.accounts.services.encryption_service import (
    compute_identity_lookup_hash,
    decrypt_identity_number,
)

User = get_user_model()


class CitizenAuthSecurityTestSuite(APITestCase):
    """Covers all 22 registration, passwordless login, OTP, JWT, and security checks."""

    def setUp(self) -> None:
        cache.clear()
        self.register_url = "/api/auth/register/"
        self.send_otp_url = "/api/auth/registration/send-otp/"
        self.verify_reg_otp_url = "/api/auth/registration/verify-otp/"
        self.login_url = "/api/auth/login/"
        self.verify_login_otp_url = "/api/auth/login/verify-otp/"
        self.resend_otp_url = "/api/auth/resend-otp/"
        self.status_url = "/api/auth/registration-status/"
        self.refresh_url = "/api/auth/token/refresh/"
        self.logout_url = "/api/auth/logout/"
        self.me_url = "/api/auth/me/"
        self.admin_review_url = "/api/auth/admin/review-identity/"

    def _register_sample(
        self,
        identity_type="NID",
        identity_number="1000000001",
        phone_number="01711111111",
        profession="Student",
        institution_name="Dhaka Example College",
    ):
        return self.client.post(
            self.register_url,
            {
                "full_name": "Test Citizen",
                "identity_type": identity_type,
                "identity_number": identity_number,
                "phone_number": phone_number,
                "profession": profession,
                "institution_name": institution_name,
            },
            format="json",
        )

    def _create_verified_citizen(
        self,
        identity_type="NID",
        identity_number="1000000099",
        phone_number="01722222222",
    ) -> CitizenProfile:
        res = self._register_sample(
            identity_type=identity_type,
            identity_number=identity_number,
            phone_number=phone_number,
        )
        self.assertEqual(res.status_code, 201)
        reg_id = res.data["registration_id"]
        otp = pop_last_mock_otp(f"+88{phone_number}" if phone_number.startswith("01") else phone_number)
        v_res = self.client.post(
            self.verify_reg_otp_url,
            {"registration_id": reg_id, "otp": otp},
            format="json",
        )
        self.assertEqual(v_res.status_code, 200)
        citizen = CitizenProfile.objects.get(registration_reference=reg_id)
        # Phone OTP alone must NOT verify identity
        self.assertEqual(
            citizen.identity_verification_status,
            CitizenProfile.IdentityVerificationStatus.PENDING,
        )
        citizen.identity_verification_status = CitizenProfile.IdentityVerificationStatus.VERIFIED
        citizen.account_status = CitizenProfile.AccountStatus.ACTIVE
        citizen.save(update_fields=["identity_verification_status", "account_status"])
        return citizen

    # 1. Successful citizen registration
    def test_01_successful_citizen_registration(self):
        res = self._register_sample()
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.data["success"])
        self.assertTrue(res.data["verification_required"])
        self.assertIn("registration_id", res.data)
        self.assertEqual(res.data["otp_expires_in"], 300)

    # 2. Missing full name
    def test_02_missing_full_name_rejected(self):
        res = self.client.post(
            self.register_url,
            {
                "identity_type": "NID",
                "identity_number": "1000000002",
                "phone_number": "01711111112",
                "profession": "Teacher",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    # 3. Invalid identity type
    def test_03_invalid_identity_type_rejected(self):
        res = self._register_sample(identity_type="PASSPORT")
        self.assertEqual(res.status_code, 400)

    # 4. Duplicate NID
    def test_04_duplicate_nid_prevented(self):
        first = self._register_sample(identity_number="1000000004", phone_number="01711111114")
        self.assertEqual(first.status_code, 201)
        second = self._register_sample(identity_number="1000000004", phone_number="01711111115")
        self.assertEqual(second.status_code, 409)
        self.assertEqual(second.data["code"], "DUPLICATE_IDENTITY")

    # 5. Duplicate Birth Certificate number
    def test_05_duplicate_birth_certificate_prevented(self):
        first = self._register_sample(
            identity_type="BIRTH_CERTIFICATE",
            identity_number="20012691234567890",
            phone_number="01811111111",
        )
        self.assertEqual(first.status_code, 201)
        second = self._register_sample(
            identity_type="BIRTH_CERTIFICATE",
            identity_number="20012691234567890",
            phone_number="01811111112",
        )
        self.assertEqual(second.status_code, 409)
        self.assertEqual(second.data["code"], "DUPLICATE_IDENTITY")

    # 6. Duplicate phone policy
    def test_06_duplicate_phone_prevented(self):
        first = self._register_sample(identity_number="1000000006", phone_number="01911111116")
        self.assertEqual(first.status_code, 201)
        second = self._register_sample(identity_number="1000000007", phone_number="+8801911111116")
        self.assertEqual(second.status_code, 409)
        self.assertEqual(second.data["code"], "DUPLICATE_PHONE")

    # 7 & 8. Identity encryption & HMAC duplicate detection + no raw ID in audit logs
    def test_07_08_identity_encryption_hmac_and_clean_logs(self):
        raw_nid = "1000000008"
        res = self._register_sample(identity_number=raw_nid, phone_number="01711111118")
        self.assertEqual(res.status_code, 201)
        citizen = CitizenProfile.objects.get(registration_reference=res.data["registration_id"])
        self.assertNotIn(raw_nid, citizen.identity_number_encrypted)
        self.assertEqual(decrypt_identity_number(citizen.identity_number_encrypted), raw_nid)
        self.assertEqual(
            citizen.identity_number_lookup_hash,
            compute_identity_lookup_hash("NID", raw_nid),
        )
        for log in AuthAuditLog.objects.all():
            self.assertNotIn(raw_nid, str(log.metadata))

    # 9. Registration OTP success keeps identity PENDING (separate from phone verification)
    def test_09_registration_otp_success_keeps_identity_pending(self):
        res = self._register_sample(identity_number="1000000009", phone_number="01711111119")
        otp = pop_last_mock_otp("+8801711111119")
        v_res = self.client.post(
            self.verify_reg_otp_url,
            {"registration_id": res.data["registration_id"], "otp": otp},
            format="json",
        )
        self.assertEqual(v_res.status_code, 200)
        self.assertTrue(v_res.data["phone_verified"])
        self.assertEqual(v_res.data["identity_verification_status"], "PENDING")
        self.assertEqual(v_res.data["account_status"], "PENDING")

    # 10. Invalid OTP & brute force lock after 5 attempts
    def test_10_invalid_otp_and_max_attempts(self):
        res = self._register_sample(identity_number="1000000010", phone_number="01711111120")
        reg_id = res.data["registration_id"]
        for i in range(4):
            bad = self.client.post(
                self.verify_reg_otp_url,
                {"registration_id": reg_id, "otp": "000000"},
                format="json",
            )
            self.assertEqual(bad.status_code, 400, f"Attempt {i+1}")
        fifth = self.client.post(
            self.verify_reg_otp_url,
            {"registration_id": reg_id, "otp": "000000"},
            format="json",
        )
        self.assertEqual(fifth.status_code, 429)

    # 11. Expired OTP
    def test_11_expired_otp_rejected(self):
        res = self._register_sample(identity_number="1000000011", phone_number="01711111121")
        reg_id = res.data["registration_id"]
        otp = pop_last_mock_otp("+8801711111121")
        OTPChallenge.objects.filter(citizen__registration_reference=reg_id).update(
            expires_at=timezone.now() - timedelta(seconds=10)
        )
        expired = self.client.post(
            self.verify_reg_otp_url,
            {"registration_id": reg_id, "otp": otp},
            format="json",
        )
        self.assertEqual(expired.status_code, 400)
        self.assertEqual(expired.data["code"], "OTP_EXPIRED")

    # 12. OTP resend cooldown
    def test_12_otp_resend_cooldown_enforced(self):
        res = self._register_sample(identity_number="1000000012", phone_number="01711111122")
        reg_id = res.data["registration_id"]
        resend = self.client.post(self.resend_otp_url, {"reference": reg_id}, format="json")
        self.assertEqual(resend.status_code, 429)
        self.assertEqual(resend.data["code"], "RESEND_COOLDOWN")

    # 13. Pending identity login rejection
    def test_13_pending_identity_login_rejected(self):
        res = self._register_sample(identity_number="1000000013", phone_number="01711111123")
        otp = pop_last_mock_otp("+8801711111123")
        self.client.post(
            self.verify_reg_otp_url,
            {"registration_id": res.data["registration_id"], "otp": otp},
            format="json",
        )
        login_res = self.client.post(
            self.login_url,
            {"identity_type": "NID", "identity_number": "1000000013"},
            format="json",
        )
        self.assertEqual(login_res.status_code, 403)
        self.assertEqual(login_res.data["code"], "ACCOUNT_PENDING")

    # 14. Rejected identity login rejection & admin review permissions
    def test_14_rejected_identity_login_rejected_and_admin_perm(self):
        res = self._register_sample(identity_number="1000000014", phone_number="01711111124")
        reg_id = res.data["registration_id"]
        otp = pop_last_mock_otp("+8801711111124")
        self.client.post(
            self.verify_reg_otp_url,
            {"registration_id": reg_id, "otp": otp},
            format="json",
        )
        # Non-staff user cannot review identity
        normal_user = User.objects.create_user(username="normal_user", password="Password!123")
        self.client.force_authenticate(user=normal_user)
        forbidden = self.client.post(
            self.admin_review_url,
            {"registration_id": reg_id, "decision": "REJECTED", "rejection_reason": "Mismatch"},
            format="json",
        )
        self.assertEqual(forbidden.status_code, 403)

        # Staff user can reject identity
        staff = User.objects.create_user(username="staff_reviewer", password="Password!123", is_staff=True)
        self.assertTrue(staff.password.startswith("argon2$"))
        self.client.force_authenticate(user=staff)
        reviewed = self.client.post(
            self.admin_review_url,
            {"registration_id": reg_id, "decision": "REJECTED", "rejection_reason": "Unclear ID"},
            format="json",
        )
        self.assertEqual(reviewed.status_code, 200)
        self.client.force_authenticate(user=None)

        login_res = self.client.post(
            self.login_url,
            {"identity_type": "NID", "identity_number": "1000000014"},
            format="json",
        )
        self.assertEqual(login_res.status_code, 403)
        self.assertEqual(login_res.data["code"], "ACCOUNT_REJECTED")

    # 15. Unverified phone login rejection
    def test_15_unverified_phone_login_rejected(self):
        self._register_sample(identity_number="1000000015", phone_number="01711111125")
        login_res = self.client.post(
            self.login_url,
            {"identity_type": "NID", "identity_number": "1000000015"},
            format="json",
        )
        self.assertEqual(login_res.status_code, 403)
        self.assertEqual(login_res.data["code"], "IDENTITY_NOT_VERIFIED")

    # 16 & 18. Verified NID login OTP + Login OTP success + /me + no sensitive fields exposed
    def test_16_18_verified_nid_login_and_otp_success(self):
        self._create_verified_citizen(
            identity_type="NID",
            identity_number="1000000016",
            phone_number="01711111126",
        )
        init_res = self.client.post(
            self.login_url,
            {"identity_type": "NID", "identity_number": "1000000016"},
            format="json",
        )
        self.assertEqual(init_res.status_code, 200)
        self.assertNotIn("tokens", init_res.data)
        self.assertEqual(init_res.data["masked_phone"], "******1126")

        otp = pop_last_mock_otp("+8801711111126")
        verify_res = self.client.post(
            self.verify_login_otp_url,
            {"login_reference": init_res.data["login_reference"], "otp": otp},
            format="json",
        )
        self.assertEqual(verify_res.status_code, 200)
        self.assertIn("access", verify_res.data["tokens"])
        self.assertIn("refresh", verify_res.data["tokens"])
        self.assertNotIn("identity_number_encrypted", verify_res.data["user"])
        self.assertNotIn("identity_number_lookup_hash", verify_res.data["user"])

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {verify_res.data['tokens']['access']}")
        me_res = self.client.get(self.me_url)
        self.assertEqual(me_res.status_code, 200)
        self.assertEqual(me_res.data["user"]["verification_status"], "VERIFIED")

    # 17. Verified Birth Certificate login OTP
    def test_17_verified_birth_certificate_login_otp(self):
        self._create_verified_citizen(
            identity_type="BIRTH_CERTIFICATE",
            identity_number="20012690000000017",
            phone_number="01711111127",
        )
        init_res = self.client.post(
            self.login_url,
            {"identity_type": "BIRTH_CERTIFICATE", "identity_number": "20012690000000017"},
            format="json",
        )
        self.assertEqual(init_res.status_code, 200)
        otp = pop_last_mock_otp("+8801711111127")
        verify_res = self.client.post(
            self.verify_login_otp_url,
            {"login_reference": init_res.data["login_reference"], "otp": otp},
            format="json",
        )
        self.assertEqual(verify_res.status_code, 200)

    # 19. Login OTP failure
    def test_19_login_otp_failure(self):
        self._create_verified_citizen(
            identity_type="NID",
            identity_number="1000000019",
            phone_number="01711111129",
        )
        init_res = self.client.post(
            self.login_url,
            {"identity_type": "NID", "identity_number": "1000000019"},
            format="json",
        )
        bad_res = self.client.post(
            self.verify_login_otp_url,
            {"login_reference": init_res.data["login_reference"], "otp": "999999"},
            format="json",
        )
        self.assertEqual(bad_res.status_code, 400)
        self.assertEqual(bad_res.data["code"], "INVALID_OTP")

    # 20. Rate limiting
    @override_settings(OTP_RESEND_COOLDOWN_SECONDS=0)
    def test_20_rate_limiting_login_attempts(self):
        self._create_verified_citizen(
            identity_type="NID",
            identity_number="1000000020",
            phone_number="01711111130",
        )
        # Login limit per identity hash is 10 per 15m
        last_status = None
        for _ in range(11):
            r = self.client.post(
                self.login_url,
                {"identity_type": "NID", "identity_number": "1000000020"},
                format="json",
            )
            last_status = r.status_code
        self.assertEqual(last_status, 429)

    # 21 & 22. JWT refresh rotation + logout token revocation + status endpoint
    def test_21_22_jwt_refresh_logout_revocation_and_status(self):
        citizen = self._create_verified_citizen(
            identity_type="NID",
            identity_number="1000000021",
            phone_number="01711111131",
        )
        status_res = self.client.get(
            f"{self.status_url}?registration_id={citizen.registration_reference}"
        )
        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.data["identity_verification_status"], "VERIFIED")

        init_res = self.client.post(
            self.login_url,
            {"identity_type": "NID", "identity_number": "1000000021"},
            format="json",
        )
        otp = pop_last_mock_otp("+8801711111131")
        login_res = self.client.post(
            self.verify_login_otp_url,
            {"login_reference": init_res.data["login_reference"], "otp": otp},
            format="json",
        )
        access_1 = login_res.data["tokens"]["access"]
        refresh_1 = login_res.data["tokens"]["refresh"]

        # Refresh rotates token and blacklists old refresh token
        refresh_res = self.client.post(
            self.refresh_url,
            {"refresh": refresh_1},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, 200)
        refresh_2 = refresh_res.data["refresh"]
        access_2 = refresh_res.data["access"]

        # Old refresh token is blacklisted
        reused = self.client.post(self.refresh_url, {"refresh": refresh_1}, format="json")
        self.assertEqual(reused.status_code, 401)

        # Logout blacklists active refresh_2 token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_2}")
        logout_res = self.client.post(self.logout_url, {"refresh": refresh_2}, format="json")
        self.assertEqual(logout_res.status_code, 200)

        after_logout = self.client.post(self.refresh_url, {"refresh": refresh_2}, format="json")
        self.assertEqual(after_logout.status_code, 401)
        self.assertTrue(bool(access_1))

    # 23. Suspended account login, /me, and token refresh blocked
    def test_23_suspended_account_restrictions(self):
        citizen = self._create_verified_citizen(
            identity_type="NID",
            identity_number="1000000023",
            phone_number="01711111133",
        )
        init_res = self.client.post(
            self.login_url,
            {"identity_type": "NID", "identity_number": "1000000023"},
            format="json",
        )
        otp = pop_last_mock_otp("+8801711111133")
        login_res = self.client.post(
            self.verify_login_otp_url,
            {"login_reference": init_res.data["login_reference"], "otp": otp},
            format="json",
        )
        access = login_res.data["tokens"]["access"]
        refresh = login_res.data["tokens"]["refresh"]

        citizen.account_status = CitizenProfile.AccountStatus.SUSPENDED
        citizen.save(update_fields=["account_status"])

        blocked_login = self.client.post(
            self.login_url,
            {"identity_type": "NID", "identity_number": "1000000023"},
            format="json",
        )
        self.assertEqual(blocked_login.status_code, 403)
        self.assertEqual(blocked_login.data["code"], "ACCOUNT_SUSPENDED")

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        blocked_me = self.client.get(self.me_url)
        self.assertEqual(blocked_me.status_code, 403)

        blocked_refresh = self.client.post(
            self.refresh_url, {"refresh": refresh}, format="json"
        )
        self.assertEqual(blocked_refresh.status_code, 403)

    # 24. Resend OTP invalidates previous OTP and preserves login reference
    @override_settings(OTP_RESEND_COOLDOWN_SECONDS=0)
    def test_24_resend_otp_invalidates_previous_code(self):
        self._create_verified_citizen(
            identity_type="NID",
            identity_number="1000000024",
            phone_number="01711111134",
        )
        init_res = self.client.post(
            self.login_url,
            {"identity_type": "NID", "identity_number": "1000000024"},
            format="json",
        )
        login_ref = init_res.data["login_reference"]
        old_otp = pop_last_mock_otp("+8801711111134")

        resend_res = self.client.post(
            self.resend_otp_url, {"reference": login_ref}, format="json"
        )
        self.assertEqual(resend_res.status_code, 200)
        new_otp = pop_last_mock_otp("+8801711111134")

        # Old OTP must fail if different from new OTP
        if old_otp != new_otp:
            old_try = self.client.post(
                self.verify_login_otp_url,
                {"login_reference": login_ref, "otp": old_otp},
                format="json",
            )
            self.assertEqual(old_try.status_code, 400)

        new_try = self.client.post(
            self.verify_login_otp_url,
            {"login_reference": login_ref, "otp": new_otp},
            format="json",
        )
        self.assertEqual(new_try.status_code, 200)

    # 25. Update unverified registration phone + send OTP
    def test_25_update_registration_phone_and_send_otp(self):
        reg_res = self._register_sample(
            identity_number="1000000025", phone_number="01711111135"
        )
        reg_id = reg_res.data["registration_id"]
        upd = self.client.patch(
            "/api/auth/registration/update-phone/",
            {"registration_id": reg_id, "phone_number": "01811111135"},
            format="json",
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.data["masked_phone"], "******1135")
        new_otp = pop_last_mock_otp("+8801811111135")
        verify_res = self.client.post(
            self.verify_reg_otp_url,
            {"registration_id": reg_id, "otp": new_otp},
            format="json",
        )
        self.assertEqual(verify_res.status_code, 200)

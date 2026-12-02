from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APITestCase

from apps.accounts.models import CitizenProfile
from apps.accounts.providers.mock_provider import pop_last_mock_otp
from apps.locations.models import LocationPolicy
from apps.reports.models import NewsItem
from apps.reports.services.feed_service import ensure_seed_news_if_empty
from apps.verification.models import NewsVerificationResponse

User = get_user_model()


class LocationVerificationTestSuite(APITestCase):
    """Tests location-based discovery, eligibility, privacy, and anti-abuse controls."""

    def setUp(self) -> None:
        cache.clear()
        ensure_seed_news_if_empty()
        self.mirpur_news = NewsItem.objects.filter(
            event_location_label__icontains="Mirpur"
        ).first()
        self.ctg_news = NewsItem.objects.filter(
            event_location_label__icontains="Agrabad"
        ).first()
        self.assertIsNotNone(self.mirpur_news)
        self.assertIsNotNone(self.ctg_news)

    def _create_verified_citizen_with_token(
        self, nid="1000000701", phone="01777777701"
    ) -> tuple[CitizenProfile, str]:
        reg = self.client.post(
            "/api/auth/register/",
            {
                "full_name": "Local Verifier",
                "identity_type": "NID",
                "identity_number": nid,
                "phone_number": phone,
                "profession": "Teacher",
            },
            format="json",
        )
        self.assertEqual(reg.status_code, 201)
        reg_id = reg.data["registration_id"]
        otp = pop_last_mock_otp(f"+88{phone}")
        self.client.post(
            "/api/auth/registration/verify-otp/",
            {"registration_id": reg_id, "otp": otp},
            format="json",
        )
        citizen = CitizenProfile.objects.get(registration_reference=reg_id)
        citizen.identity_verification_status = (
            CitizenProfile.IdentityVerificationStatus.VERIFIED
        )
        citizen.account_status = CitizenProfile.AccountStatus.ACTIVE
        citizen.save(update_fields=["identity_verification_status", "account_status"])

        login_init = self.client.post(
            "/api/auth/login/",
            {"identity_type": "NID", "identity_number": nid},
            format="json",
        )
        login_otp = pop_last_mock_otp(f"+88{phone}")
        login_done = self.client.post(
            "/api/auth/login/verify-otp/",
            {"login_reference": login_init.data["login_reference"], "otp": login_otp},
            format="json",
        )
        self.assertEqual(login_done.status_code, 200)
        return citizen, login_done.data["tokens"]["access"]

    def test_01_location_areas_and_ephemeral_resolve(self):
        res = self.client.get("/api/locations/areas/")
        self.assertEqual(res.status_code, 200)
        self.assertGreater(len(res.data["areas"]), 5)

        resolve = self.client.get("/api/locations/resolve/?lat=23.8070&lng=90.3690")
        self.assertEqual(resolve.status_code, 200)
        self.assertEqual(resolve.data["area"]["name_en"], "Mirpur")

    def test_02_news_feed_discovery_by_radius_and_manual_area(self):
        # Nearby Mirpur within 5km should include Mirpur news and exclude Chattogram news
        near = self.client.get("/api/news/feed/?lat=23.8070&lng=90.3690&radius_km=5")
        self.assertEqual(near.status_code, 200)
        titles = [item["title"] for item in near.data["results"]]
        self.assertIn(self.mirpur_news.title, titles)
        self.assertNotIn(self.ctg_news.title, titles)

        # Manual exploration across all Bangladesh still allows viewing Chattogram news
        all_bd = self.client.get("/api/news/feed/")
        self.assertEqual(all_bd.status_code, 200)
        all_titles = [item["title"] for item in all_bd.data["results"]]
        self.assertIn(self.ctg_news.title, all_titles)

    def test_03_eligibility_requires_verified_citizen_good_accuracy_and_radius(self):
        # Guest citizen is not eligible for local verification
        guest = self.client.post(
            f"/api/news/{self.mirpur_news.id}/verification-eligibility/",
            {"latitude": 23.8070, "longitude": 90.3690, "accuracy_meters": 25},
            format="json",
        )
        self.assertEqual(guest.status_code, 200)
        self.assertFalse(guest.data["eligible"])
        self.assertEqual(guest.data["reason_code"], "UNVERIFIED_CITIZEN")

        _, token = self._create_verified_citizen_with_token()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        # Low accuracy rejected
        low_acc = self.client.post(
            f"/api/news/{self.mirpur_news.id}/verification-eligibility/",
            {"latitude": 23.8070, "longitude": 90.3690, "accuracy_meters": 450},
            format="json",
        )
        self.assertFalse(low_acc.data["eligible"])
        self.assertEqual(low_acc.data["reason_code"], "LOW_ACCURACY")

        # Outside verification radius (Dhanmondi/Chattogram coords for Mirpur event)
        outside = self.client.post(
            f"/api/news/{self.mirpur_news.id}/verification-eligibility/",
            {"latitude": 22.3257, "longitude": 91.8124, "accuracy_meters": 20},
            format="json",
        )
        self.assertFalse(outside.data["eligible"])
        self.assertEqual(outside.data["reason_code"], "OUTSIDE_RADIUS")

        # Inside Mirpur radius with high accuracy
        eligible = self.client.post(
            f"/api/news/{self.mirpur_news.id}/verification-eligibility/",
            {"latitude": 23.8072, "longitude": 90.3691, "accuracy_meters": 20},
            format="json",
        )
        self.assertTrue(eligible.data["eligible"])
        self.assertEqual(eligible.data["reason_code"], "ELIGIBLE")

    def test_04_backend_enforces_radius_and_prevents_duplicates_and_auto_truth(self):
        # Pick a NEW item so we can prove majority voting never flips official status
        new_item = NewsItem.objects.filter(
            official_verification_status=NewsItem.OfficialStatus.NEW
        ).first()
        self.assertIsNotNone(new_item)

        _, token = self._create_verified_citizen_with_token(
            nid="1000000702", phone="01777777702"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        # Direct submit from outside radius must fail even if client skips eligibility screen
        spoof_outside = self.client.post(
            f"/api/news/{new_item.id}/verify/",
            {
                "latitude": 22.3257,
                "longitude": 91.8124,
                "accuracy_meters": 15,
                "response_type": "WITNESSED",
                "explanation": "Trying from another city",
            },
            format="json",
        )
        self.assertEqual(spoof_outside.status_code, 403)
        self.assertEqual(spoof_outside.data["code"], "OUTSIDE_RADIUS")

        # Misleading without explanation rejected
        no_reason = self.client.post(
            f"/api/news/{new_item.id}/verify/",
            {
                "latitude": new_item.event_latitude,
                "longitude": new_item.event_longitude,
                "accuracy_meters": 15,
                "response_type": "MISLEADING",
                "explanation": "",
            },
            format="json",
        )
        self.assertEqual(no_reason.status_code, 400)
        self.assertEqual(no_reason.data["code"], "EXPLANATION_REQUIRED")

        # Valid submission inside radius
        ok = self.client.post(
            f"/api/news/{new_item.id}/verify/",
            {
                "latitude": new_item.event_latitude,
                "longitude": new_item.event_longitude,
                "accuracy_meters": 18,
                "response_type": "WITNESSED",
                "explanation": "Saw municipal crew clearing the street.",
            },
            format="json",
        )
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(ok.data["verification_summary"]["supporting_responses"], 1)
        # No exact citizen coordinates stored in verification record
        saved = NewsVerificationResponse.objects.get(news=new_item)
        self.assertEqual(saved.distance_bucket, "0-500m")

        # Duplicate submission prevented
        dup = self.client.post(
            f"/api/news/{new_item.id}/verify/",
            {
                "latitude": new_item.event_latitude,
                "longitude": new_item.event_longitude,
                "accuracy_meters": 18,
                "response_type": "ACCURATE",
            },
            format="json",
        )
        self.assertEqual(dup.status_code, 409)
        self.assertEqual(dup.data["code"], "ALREADY_SUBMITTED")

        # Official verification status MUST NOT auto-flip to VERIFIED by citizen vote alone
        new_item.refresh_from_db()
        self.assertEqual(new_item.official_verification_status, NewsItem.OfficialStatus.NEW)

    def test_05_suspicious_rapid_multi_city_teleport_blocked(self):
        LocationPolicy.objects.create(
            name="strict",
            verification_radius_meters=3000,
            max_accuracy_meters=250,
            max_jump_km_per_5m=20,
            is_active=True,
        )
        _, token = self._create_verified_citizen_with_token(
            nid="1000000703", phone="01777777703"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        first = self.client.post(
            f"/api/news/{self.mirpur_news.id}/verify/",
            {
                "latitude": self.mirpur_news.event_latitude,
                "longitude": self.mirpur_news.event_longitude,
                "accuracy_meters": 20,
                "response_type": "ACCURATE",
            },
            format="json",
        )
        self.assertEqual(first.status_code, 201)

        # Immediately trying to verify Chattogram event (>200km away) within 5 minutes
        teleport = self.client.post(
            f"/api/news/{self.ctg_news.id}/verification-eligibility/",
            {
                "latitude": self.ctg_news.event_latitude,
                "longitude": self.ctg_news.event_longitude,
                "accuracy_meters": 20,
            },
            format="json",
        )
        self.assertEqual(teleport.status_code, 200)
        self.assertFalse(teleport.data["eligible"])
        self.assertEqual(teleport.data["reason_code"], "SUSPICIOUS_ACTIVITY")

    def test_06_faridpur_news_and_live_location_endpoints(self):
        # Faridpur areas and news seeded cleanly
        faridpur_feed = self.client.get("/api/news/?lat=23.6070&lng=89.8429&radius_km=15")
        self.assertEqual(faridpur_feed.status_code, 200)
        titles = [item["title"] for item in faridpur_feed.data["results"]]
        self.assertTrue(any("Faridpur" in t for t in titles))

        settings_res = self.client.get("/api/location/settings/")
        self.assertEqual(settings_res.status_code, 200)
        self.assertTrue(settings_res.data["settings"]["foreground_only"])

        _, token = self._create_verified_citizen_with_token(
            nid="1000000704", phone="01777777704"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        # Profile get + update
        prof = self.client.get("/api/auth/profile/")
        self.assertEqual(prof.status_code, 200)
        upd = self.client.put(
            "/api/auth/profile/update/",
            {"full_name": "Faridpur Verifier", "profession": "Business Owner"},
            format="json",
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.data["user"]["full_name"], "Faridpur Verifier")

        # Permission status + location update + current location (no raw GPS exposed)
        perm = self.client.post(
            "/api/location/permission-status/", {"status": "GRANTED"}, format="json"
        )
        self.assertEqual(perm.status_code, 200)

        loc_upd = self.client.post(
            "/api/location/update/",
            {"latitude": 23.6070, "longitude": 89.8429, "accuracy_meters": 25},
            format="json",
        )
        self.assertEqual(loc_upd.status_code, 200)
        self.assertEqual(loc_upd.data["location"]["resolved_area"]["name_en"], "Faridpur Sadar")
        self.assertNotIn("latitude", loc_upd.data["location"])

        cur = self.client.get("/api/location/current/")
        self.assertEqual(cur.status_code, 200)
        self.assertEqual(cur.data["location"]["resolved_area"]["name_en"], "Faridpur Sadar")

        # Submit new Faridpur news + check-eligibility + verify + update verify + upload evidence
        submit = self.client.post(
            "/api/news/submit/",
            {
                "title": "Faridpur Station Road Drainage Cleanup Started",
                "description": "Municipal workers started clearing storm drains along Station Road in Faridpur Sadar.",
                "category": "CIVIC_ISSUE",
                "event_location_label": "Station Road, Faridpur Sadar",
                "event_latitude": 23.6080,
                "event_longitude": 89.8440,
            },
            format="json",
        )
        self.assertEqual(submit.status_code, 201)
        new_id = submit.data["news"]["id"]

        elig = self.client.post(
            f"/api/news/{new_id}/check-eligibility/",
            {"latitude": 23.6081, "longitude": 89.8441, "accuracy_meters": 20},
            format="json",
        )
        self.assertEqual(elig.status_code, 200)
        self.assertTrue(elig.data["eligible"])
        self.assertIn("distance", elig.data)
        self.assertIn("allowed_radius", elig.data)

        loc_elig = self.client.post(
            "/api/location/verification-eligibility/",
            {"news_id": new_id, "latitude": 23.6081, "longitude": 89.8441, "accuracy_meters": 20},
            format="json",
        )
        self.assertEqual(loc_elig.status_code, 200)
        self.assertTrue(loc_elig.data["eligible"])

        v_res = self.client.post(
            f"/api/news/{new_id}/verify/",
            {
                "latitude": 23.6081,
                "longitude": 89.8441,
                "accuracy_meters": 20,
                "response_type": "WITNESSED",
                "explanation": "Observed cleanup crew at Station Road.",
            },
            format="json",
        )
        self.assertEqual(v_res.status_code, 201)

        # Update active verification response via PUT
        v_upd = self.client.put(
            f"/api/news/{new_id}/verify/",
            {
                "latitude": 23.6081,
                "longitude": 89.8441,
                "accuracy_meters": 20,
                "response_type": "ACCURATE",
                "explanation": "Confirmed accurate by on-site observation.",
            },
            format="json",
        )
        self.assertEqual(v_upd.status_code, 200)
        self.assertEqual(v_upd.data["verification"]["response_type"], "ACCURATE")

        # Evidence submission + invalid file type rejection
        from django.core.files.uploadedfile import SimpleUploadedFile

        bad_file = SimpleUploadedFile("exploit.exe", b"MZ...", content_type="application/octet-stream")
        bad_ev = self.client.post(
            f"/api/news/{new_id}/evidence/",
            {"file": bad_file, "note": "Unsupported file"},
            format="multipart",
        )
        self.assertEqual(bad_ev.status_code, 400)
        self.assertEqual(bad_ev.data["code"], "INVALID_FILE_TYPE")

        good_img = SimpleUploadedFile("notice.png", b"\x89PNG\r\n\x1a\n", content_type="image/png")
        ev = self.client.post(
            f"/api/news/{new_id}/evidence/",
            {"file": good_img, "note": "Municipal work order photo."},
            format="multipart",
        )
        self.assertEqual(ev.status_code, 201)
        self.assertGreaterEqual(ev.data["verification_summary"]["evidence_count"], 2)

        # Unified /api/auth/verify-otp/ using phone_number + otp keeps identity PENDING
        reg2 = self.client.post(
            "/api/auth/register/",
            {
                "full_name": "Phone Verify Test",
                "identity_type": "NID",
                "identity_number": "1000000705",
                "phone_number": "01777777705",
                "profession": "Other",
            },
            format="json",
        )
        self.assertEqual(reg2.status_code, 201)
        otp2 = pop_last_mock_otp("+8801777777705")
        self.client.credentials()
        v2 = self.client.post(
            "/api/auth/verify-otp/",
            {"phone_number": "01777777705", "otp": otp2},
            format="json",
        )
        self.assertEqual(v2.status_code, 200)
        self.assertTrue(v2.data["phone_verified"])
        self.assertEqual(v2.data["identity_verification_status"], "PENDING")

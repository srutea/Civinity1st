from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.models import AuthAuditLog, CitizenProfile, OTPChallenge
from apps.accounts.permissions import IsActiveVerifiedCitizen, IsVerificationStaff
from apps.accounts.serializers import (
    AdminIdentityReviewSerializer,
    CitizenProfileSummarySerializer,
    CitizenProfileUpdateSerializer,
    LoginVerifyOtpSerializer,
    LogoutSerializer,
    PasswordlessLoginSerializer,
    RegisterSerializer,
    RegistrationSendOtpSerializer,
    RegistrationVerifyOtpSerializer,
    ResendOtpSerializer,
    UpdateRegistrationPhoneSerializer,
)
from apps.accounts.services.encryption_service import mask_identity, mask_phone
from apps.accounts.services.identity_service import (
    RegistrationDomainError,
    admin_review_citizen_identity,
    normalize_bangladesh_phone,
    register_citizen,
    update_registration_phone,
    verify_registration_phone_otp,
)
from apps.accounts.services.login_service import (
    LoginDomainError,
    initiate_passwordless_login,
    resend_otp_by_reference,
    verify_login_otp,
)
from apps.accounts.services.otp_service import OTPError, issue_otp
from apps.accounts.services.rate_limit_service import (
    RateLimitExceededError,
    enforce_rate_limit,
    get_client_ip,
)


def _error_response(code: str, message: str, status_code: int, field: str | None = None):
    payload = {"success": False, "code": code, "message": message}
    if field:
        payload["field"] = field
    return Response(payload, status=status_code)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid registration fields.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            citizen, _challenge = register_citizen(
                serializer.validated_data,
                ip_address=get_client_ip(request),
            )
        except RegistrationDomainError as exc:
            return _error_response(exc.code, exc.message, exc.status_code, exc.field)
        except RateLimitExceededError as exc:
            return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)
        except OTPError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)

        return Response(
            {
                "success": True,
                "message": "Registration initiated",
                "registration_id": str(citizen.registration_reference),
                "verification_required": True,
                "identity_type": citizen.identity_type,
                "identity_masked": mask_identity(citizen.identity_last4, citizen.identity_length),
                "masked_phone": mask_phone(citizen.phone_number),
                "otp_expires_in": getattr(settings, "OTP_EXPIRY_SECONDS", 300),
                "resend_cooldown": getattr(settings, "OTP_RESEND_COOLDOWN_SECONDS", 60),
            },
            status=status.HTTP_201_CREATED,
        )


class RegistrationSendOtpView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistrationSendOtpSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response("VALIDATION_ERROR", "Invalid registration reference.", 400)

        reg_id = serializer.validated_data["registration_id"]
        citizen = CitizenProfile.objects.filter(registration_reference=reg_id).first()
        if not citizen:
            return _error_response("NOT_FOUND", "Registration reference not found.", 404)

        try:
            issue_otp(
                citizen,
                OTPChallenge.Purpose.REGISTRATION,
                ip_address=get_client_ip(request),
                enforce_cooldown=True,
            )
        except OTPError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)
        except RateLimitExceededError as exc:
            return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)

        return Response(
            {
                "success": True,
                "message": "Verification OTP dispatched.",
                "masked_phone": mask_phone(citizen.phone_number),
                "otp_expires_in": getattr(settings, "OTP_EXPIRY_SECONDS", 300),
                "resend_cooldown": getattr(settings, "OTP_RESEND_COOLDOWN_SECONDS", 60),
            },
            status=status.HTTP_200_OK,
        )


class RegistrationVerifyOtpView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistrationVerifyOtpSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response("VALIDATION_ERROR", "Enter a valid 6-digit OTP.", 400)

        try:
            citizen = verify_registration_phone_otp(
                str(serializer.validated_data["registration_id"]),
                serializer.validated_data["otp"],
                ip_address=get_client_ip(request),
            )
        except RegistrationDomainError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)
        except OTPError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)
        except RateLimitExceededError as exc:
            return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)

        return Response(
            {
                "success": True,
                "message": "Phone number verified. Identity verification workflow started.",
                "phone_verified": citizen.phone_verified,
                "identity_verification_status": citizen.identity_verification_status,
                "account_status": citizen.account_status,
            },
            status=status.HTTP_200_OK,
        )


class UpdateRegistrationPhoneView(APIView):
    permission_classes = [AllowAny]

    def patch(self, request):
        serializer = UpdateRegistrationPhoneSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response("VALIDATION_ERROR", "Invalid phone update request.", 400)

        try:
            citizen, _challenge = update_registration_phone(
                str(serializer.validated_data["registration_id"]),
                serializer.validated_data["phone_number"],
                ip_address=get_client_ip(request),
            )
        except RegistrationDomainError as exc:
            return _error_response(exc.code, exc.message, exc.status_code, exc.field)
        except RateLimitExceededError as exc:
            return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)
        except OTPError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)

        return Response(
            {
                "success": True,
                "message": "Phone number updated and new OTP sent.",
                "masked_phone": mask_phone(citizen.phone_number),
                "otp_expires_in": getattr(settings, "OTP_EXPIRY_SECONDS", 300),
                "resend_cooldown": getattr(settings, "OTP_RESEND_COOLDOWN_SECONDS", 60),
            },
            status=status.HTTP_200_OK,
        )


class PasswordlessLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordlessLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response("VALIDATION_ERROR", "Invalid identity credentials.", 400)

        try:
            challenge, masked_phone = initiate_passwordless_login(
                serializer.validated_data["identity_type"],
                serializer.validated_data["identity_number"],
                ip_address=get_client_ip(request),
            )
        except RegistrationDomainError as exc:
            return _error_response(exc.code, exc.message, exc.status_code, exc.field)
        except LoginDomainError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)
        except RateLimitExceededError as exc:
            return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)
        except OTPError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)

        return Response(
            {
                "success": True,
                "message": "If the account is eligible, a verification code will be sent.",
                "login_reference": str(challenge.reference),
                "masked_phone": masked_phone,
                "otp_expires_in": getattr(settings, "OTP_EXPIRY_SECONDS", 300),
                "resend_cooldown": getattr(settings, "OTP_RESEND_COOLDOWN_SECONDS", 60),
            },
            status=status.HTTP_200_OK,
        )


class LoginVerifyOtpView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginVerifyOtpSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response("VALIDATION_ERROR", "Invalid OTP verification payload.", 400)

        try:
            payload = verify_login_otp(
                str(serializer.validated_data["login_reference"]),
                serializer.validated_data["otp"],
                ip_address=get_client_ip(request),
            )
        except LoginDomainError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)
        except OTPError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)
        except RateLimitExceededError as exc:
            return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)

        return Response(payload, status=status.HTTP_200_OK)


class ResendOtpView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResendOtpSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response("VALIDATION_ERROR", "Valid reference is required.", 400)

        try:
            challenge, masked_phone = resend_otp_by_reference(
                str(serializer.validated_data["reference"]),
                ip_address=get_client_ip(request),
            )
        except LoginDomainError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)
        except OTPError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)
        except RateLimitExceededError as exc:
            return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)

        return Response(
            {
                "success": True,
                "message": "A new verification code has been sent.",
                "reference": str(challenge.reference),
                "masked_phone": masked_phone,
                "otp_expires_in": getattr(settings, "OTP_EXPIRY_SECONDS", 300),
                "resend_cooldown": getattr(settings, "OTP_RESEND_COOLDOWN_SECONDS", 60),
            },
            status=status.HTTP_200_OK,
        )


class RegistrationStatusView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            enforce_rate_limit("status_ip", get_client_ip(request), limit=60, window_seconds=900)
        except RateLimitExceededError as exc:
            return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)

        registration_id = request.query_params.get("registration_id")
        citizen = None

        if request.user and request.user.is_authenticated:
            citizen = getattr(request.user, "citizen_profile", None)
        if citizen is None and registration_id:
            try:
                citizen = CitizenProfile.objects.filter(
                    registration_reference=registration_id
                ).first()
            except ValueError:
                citizen = None

        if not citizen:
            return _error_response("NOT_FOUND", "Registration record not found.", 404)

        latest_review = citizen.verification_reviews.first()
        rejection_reason = ""
        if (
            citizen.identity_verification_status
            == CitizenProfile.IdentityVerificationStatus.REJECTED
            and latest_review
        ):
            rejection_reason = latest_review.rejection_reason

        return Response(
            {
                "success": True,
                "registration_id": str(citizen.registration_reference),
                "phone_verified": citizen.phone_verified,
                "identity_verification_status": citizen.identity_verification_status,
                "account_status": citizen.account_status,
                "identity_type": citizen.identity_type,
                "identity_masked": mask_identity(citizen.identity_last4, citizen.identity_length),
                "rejection_reason": rejection_reason,
                "updated_at": citizen.updated_at.isoformat(),
            },
            status=status.HTTP_200_OK,
        )


class CitizenMeView(APIView):
    permission_classes = [IsActiveVerifiedCitizen]

    def get(self, request):
        profile = getattr(request.user, "citizen_profile", None)
        if not profile:
            return _error_response("NOT_FOUND", "Citizen profile not found.", 404)
        return Response(
            {
                "success": True,
                "user": CitizenProfileSummarySerializer(profile).data,
            },
            status=status.HTTP_200_OK,
        )


class CitizenProfileUpdateView(APIView):
    """Update permitted citizen profile fields (full_name, profession, institution_name)."""

    permission_classes = [IsActiveVerifiedCitizen]

    def put(self, request):
        return self._update(request)

    def patch(self, request):
        return self._update(request)

    def _update(self, request):
        profile = getattr(request.user, "citizen_profile", None)
        if not profile:
            return _error_response("NOT_FOUND", "Citizen profile not found.", 404)

        serializer = CitizenProfileUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid profile update data.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        next_profession = data.get("profession", profile.profession)
        next_institution = data.get("institution_name", profile.institution_name).strip()
        if next_profession == CitizenProfile.Profession.STUDENT and not next_institution:
            return _error_response(
                "VALIDATION_ERROR",
                "Institution name is required for Student profiles.",
                400,
                field="institution_name",
            )

        if "full_name" in data:
            profile.full_name = data["full_name"].strip()
        profile.profession = next_profession
        profile.institution_name = (
            next_institution if next_profession == CitizenProfile.Profession.STUDENT else ""
        )
        profile.save(update_fields=["full_name", "profession", "institution_name", "updated_at"])

        AuthAuditLog.objects.create(
            citizen=profile,
            event_type="PROFILE_UPDATED",
            ip_address=get_client_ip(request),
            success=True,
        )
        return Response(
            {
                "success": True,
                "message": "Profile updated successfully.",
                "user": CitizenProfileSummarySerializer(profile).data,
            },
            status=status.HTTP_200_OK,
        )


class UnifiedVerifyOtpView(APIView):
    """Verify OTP by phone_number + otp (or registration_id / login_reference)."""

    permission_classes = [AllowAny]

    def post(self, request):
        otp = str(request.data.get("otp", "")).strip()
        if not otp or len(otp) != 6 or not otp.isdigit():
            return _error_response("VALIDATION_ERROR", "Enter a valid 6-digit OTP.", 400)

        reg_id = request.data.get("registration_id")
        if reg_id:
            try:
                citizen = verify_registration_phone_otp(
                    str(reg_id), otp, ip_address=get_client_ip(request)
                )
                return Response(
                    {
                        "success": True,
                        "message": "Phone number verified. Identity verification pending.",
                        "phone_verified": citizen.phone_verified,
                        "identity_verification_status": citizen.identity_verification_status,
                        "account_status": citizen.account_status,
                    },
                    status=status.HTTP_200_OK,
                )
            except (RegistrationDomainError, OTPError) as exc:
                return _error_response(exc.code, exc.message, exc.status_code)
            except RateLimitExceededError as exc:
                return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)

        login_ref = request.data.get("login_reference")
        if login_ref:
            try:
                payload = verify_login_otp(
                    str(login_ref), otp, ip_address=get_client_ip(request)
                )
                return Response(payload, status=status.HTTP_200_OK)
            except (LoginDomainError, OTPError) as exc:
                return _error_response(exc.code, exc.message, exc.status_code)
            except RateLimitExceededError as exc:
                return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)

        raw_phone = str(request.data.get("phone_number", "")).strip()
        if not raw_phone:
            return _error_response(
                "VALIDATION_ERROR",
                "phone_number, registration_id, or login_reference is required.",
                400,
            )

        try:
            normalized_phone = normalize_bangladesh_phone(raw_phone)
        except RegistrationDomainError as exc:
            return _error_response(exc.code, exc.message, exc.status_code, exc.field)

        citizen = CitizenProfile.objects.filter(phone_number=normalized_phone).first()
        if not citizen:
            return _error_response("INVALID_OTP", "Invalid verification request.", 400)

        latest_challenge = (
            OTPChallenge.objects.filter(
                citizen=citizen,
                is_used=False,
                is_invalidated=False,
            )
            .order_by("-created_at")
            .first()
        )
        if not latest_challenge:
            return _error_response("OTP_EXPIRED", "No active OTP found. Request a new code.", 400)

        try:
            if latest_challenge.purpose == OTPChallenge.Purpose.LOGIN:
                payload = verify_login_otp(
                    str(latest_challenge.reference),
                    otp,
                    ip_address=get_client_ip(request),
                )
                return Response(payload, status=status.HTTP_200_OK)

            updated = verify_registration_phone_otp(
                str(citizen.registration_reference),
                otp,
                ip_address=get_client_ip(request),
            )
            return Response(
                {
                    "success": True,
                    "message": "Phone number verified. Identity verification workflow started.",
                    "phone_verified": updated.phone_verified,
                    "identity_verification_status": updated.identity_verification_status,
                    "account_status": updated.account_status,
                    "registration_id": str(updated.registration_reference),
                },
                status=status.HTTP_200_OK,
            )
        except (RegistrationDomainError, LoginDomainError, OTPError) as exc:
            return _error_response(exc.code, exc.message, exc.status_code)
        except RateLimitExceededError as exc:
            return _error_response("TOO_MANY_ATTEMPTS", exc.message, 429)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response("VALIDATION_ERROR", "Refresh token is required.", 400)

        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            return _error_response("INVALID_TOKEN", "Refresh token is invalid or expired.", 400)

        profile = getattr(request.user, "citizen_profile", None)
        AuthAuditLog.objects.create(
            citizen=profile,
            event_type="LOGOUT",
            ip_address=get_client_ip(request),
            success=True,
        )
        return Response({"success": True, "message": "Logged out successfully."}, status=200)


class AdminIdentityReviewView(APIView):
    permission_classes = [IsVerificationStaff]

    def post(self, request):
        serializer = AdminIdentityReviewSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response("VALIDATION_ERROR", "Invalid review payload.", 400)

        reg_id = serializer.validated_data["registration_id"]
        citizen = CitizenProfile.objects.filter(registration_reference=reg_id).first()
        if not citizen:
            return _error_response("NOT_FOUND", "Citizen registration not found.", 404)

        updated = admin_review_citizen_identity(
            citizen=citizen,
            reviewer=request.user,
            decision=serializer.validated_data["decision"],
            rejection_reason=serializer.validated_data.get("rejection_reason", ""),
            ip_address=get_client_ip(request),
        )
        return Response(
            {
                "success": True,
                "registration_id": str(updated.registration_reference),
                "identity_verification_status": updated.identity_verification_status,
                "account_status": updated.account_status,
            },
            status=status.HTTP_200_OK,
        )


class CitizenTokenRefreshView(TokenRefreshView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        refresh_str = request.data.get("refresh")
        if refresh_str:
            try:
                token = RefreshToken(refresh_str)
                user_id = token.get("user_id")
                profile = CitizenProfile.objects.filter(user_id=user_id).first()
                if profile and (
                    profile.account_status != CitizenProfile.AccountStatus.ACTIVE
                    or profile.identity_verification_status
                    != CitizenProfile.IdentityVerificationStatus.VERIFIED
                ):
                    return _error_response(
                        "ACCOUNT_SUSPENDED"
                        if profile.account_status == CitizenProfile.AccountStatus.SUSPENDED
                        else "ACCOUNT_NOT_ELIGIBLE",
                        "This account is not eligible to refresh authentication tokens.",
                        403,
                    )
            except TokenError:
                pass
        return super().post(request, *args, **kwargs)

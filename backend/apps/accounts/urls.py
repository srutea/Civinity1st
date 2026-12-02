from django.urls import path

from .views import (
    AdminIdentityReviewView,
    CitizenMeView,
    CitizenProfileUpdateView,
    CitizenTokenRefreshView,
    LoginVerifyOtpView,
    LogoutView,
    PasswordlessLoginView,
    RegisterView,
    RegistrationSendOtpView,
    RegistrationStatusView,
    RegistrationVerifyOtpView,
    ResendOtpView,
    UnifiedVerifyOtpView,
    UpdateRegistrationPhoneView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("verify-otp/", UnifiedVerifyOtpView.as_view(), name="auth-verify-otp"),
    path("registration/send-otp/", RegistrationSendOtpView.as_view(), name="auth-reg-send-otp"),
    path("registration/verify-otp/", RegistrationVerifyOtpView.as_view(), name="auth-reg-verify-otp"),
    path("registration/update-phone/", UpdateRegistrationPhoneView.as_view(), name="auth-reg-update-phone"),
    path("login/", PasswordlessLoginView.as_view(), name="auth-login"),
    path("login/verify-otp/", LoginVerifyOtpView.as_view(), name="auth-login-verify-otp"),
    path("resend-otp/", ResendOtpView.as_view(), name="auth-resend-otp"),
    path("registration-status/", RegistrationStatusView.as_view(), name="auth-registration-status"),
    path("token/refresh/", CitizenTokenRefreshView.as_view(), name="auth-token-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", CitizenMeView.as_view(), name="auth-me"),
    path("profile/", CitizenMeView.as_view(), name="auth-profile"),
    path("profile/update/", CitizenProfileUpdateView.as_view(), name="auth-profile-update"),
    path("admin/review-identity/", AdminIdentityReviewView.as_view(), name="auth-admin-review"),
]

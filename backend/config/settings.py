"""Django settings for CitizenConnect / Civinity backend."""

import glob
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _configure_windows_geodjango_paths() -> None:
    """Populate GDAL/GEOS paths on Windows when OSGeo4W or PostgreSQL PostGIS binaries exist."""
    if os.name != "nt":
        return

    if not os.getenv("GDAL_LIBRARY_PATH"):
        for pattern in (
            r"C:\OSGeo4W\bin\gdal*.dll",
            r"C:\OSGeo4W64\bin\gdal*.dll",
            r"C:\Program Files\PostgreSQL\*\bin\libgdal*.dll",
        ):
            matches = sorted(glob.glob(pattern), reverse=True)
            if matches:
                os.environ["GDAL_LIBRARY_PATH"] = matches[0]
                break

    if not os.getenv("GEOS_LIBRARY_PATH"):
        for pattern in (
            r"C:\OSGeo4W\bin\geos_c.dll",
            r"C:\OSGeo4W64\bin\geos_c.dll",
            r"C:\Program Files\PostgreSQL\*\bin\libgeos_c*.dll",
        ):
            matches = sorted(glob.glob(pattern), reverse=True)
            if matches:
                os.environ["GEOS_LIBRARY_PATH"] = matches[0]
                break


SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-only-citizenconnect-secret-key")
DEBUG = _env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,10.0.2.2,*").split(",")
    if h.strip()
]

USE_POSTGIS = _env_bool("USE_POSTGIS", False)
if USE_POSTGIS:
    _configure_windows_geodjango_paths()
    if os.getenv("GDAL_LIBRARY_PATH"):
        GDAL_LIBRARY_PATH = os.getenv("GDAL_LIBRARY_PATH")
    if os.getenv("GEOS_LIBRARY_PATH"):
        GEOS_LIBRARY_PATH = os.getenv("GEOS_LIBRARY_PATH")

INSTALLED_APPS = [
    "daphne",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    *(["django.contrib.gis", "rest_framework_gis"] if USE_POSTGIS else []),
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "channels",
    "apps.core",
    "apps.accounts",
    "apps.locations",
    "apps.reports",
    "apps.verification",
    "apps.ai_engine",
    "apps.realtime",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

_db_engine = (
    "django.contrib.gis.db.backends.postgis"
    if USE_POSTGIS
    else "django.db.backends.postgresql"
)

DATABASES = {
    "default": {
        "ENGINE": _db_engine,
        "NAME": os.getenv("DB_NAME", "citizenconnect"),
        "USER": os.getenv("DB_USER", "postgres"),
        "PASSWORD": os.getenv("DB_PASSWORD", "postgres"),
        "HOST": os.getenv("DB_HOST", "127.0.0.1"),
        "PORT": os.getenv("DB_PORT", "6600"),
        "OPTIONS": {
            "connect_timeout": 3,
        },
    }
}

REDIS_URL = os.getenv("REDIS_URL", "").strip()
if REDIS_URL:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {"hosts": [REDIS_URL]},
        }
    }
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
else:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        }
    }
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "citizenconnect-rate-limit",
        }
    }

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

CORS_ALLOW_ALL_ORIGINS = DEBUG
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

# Production transport hardening
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

# Identity & OTP security configuration
IDENTITY_ENCRYPTION_KEY = os.getenv(
    "IDENTITY_ENCRYPTION_KEY", "dev-identity-encryption-key-change-me"
)
IDENTITY_HMAC_KEY = os.getenv(
    "IDENTITY_HMAC_KEY", "dev-identity-hmac-key-change-me"
)
OTP_HMAC_KEY = os.getenv("OTP_HMAC_KEY", "dev-otp-hmac-key-change-me")

if not DEBUG:
    from django.core.exceptions import ImproperlyConfigured

    for _secret_name, _secret_val in (
        ("DJANGO_SECRET_KEY", SECRET_KEY),
        ("IDENTITY_ENCRYPTION_KEY", IDENTITY_ENCRYPTION_KEY),
        ("IDENTITY_HMAC_KEY", IDENTITY_HMAC_KEY),
        ("OTP_HMAC_KEY", OTP_HMAC_KEY),
    ):
        if not _secret_val or _secret_val.startswith("dev-") or _secret_val.startswith("change-me"):
            raise ImproperlyConfigured(f"{_secret_name} must be set to a strong secret in production.")
SMS_PROVIDER = os.getenv("SMS_PROVIDER", "mock")
IDENTITY_VERIFICATION_PROVIDER = os.getenv("IDENTITY_VERIFICATION_PROVIDER", "manual")

CITIZEN_IDENTITY_RULES = {
    "NID": {
        "min_length": 10,
        "max_length": 17,
        "allowed_lengths": [10, 13, 17],
        "pattern": r"^[0-9]+$",
    },
    "BIRTH_CERTIFICATE": {
        "min_length": 10,
        "max_length": 20,
        "allowed_lengths": None,
        "pattern": r"^[A-Za-z0-9-]+$",
    },
}

CITIZEN_UNIQUE_PHONE_POLICY = True
OTP_EXPIRY_SECONDS = 300
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_COOLDOWN_SECONDS = 60
OTP_MAX_RESENDS = 5

DEFAULT_DISCOVERY_RADIUS_KM = 15
VERIFICATION_RADIUS_METERS = 3000
MAX_LOCATION_ACCURACY_METERS = 250
MAX_LOCATION_AGE_SECONDS = 300
MAX_UPLOAD_SIZE_BYTES = 10 * 1024 * 1024

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Dhaka"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

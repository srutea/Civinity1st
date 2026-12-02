from django.conf import settings
from django.db import connections
from django.db.utils import OperationalError
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.ai_engine.registry import get_ai_provider


def _check_database() -> dict:
    """Inspect PostgreSQL and PostGIS readiness without failing the health endpoint."""
    try:
        conn = connections["default"]
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1;")
            cursor.execute(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'postgis');"
            )
            postgis_installed = bool(cursor.fetchone()[0])
        return {
            "status": "connected",
            "engine": settings.DATABASES["default"]["ENGINE"],
            "postgis_extension": postgis_installed,
            "geodjango_enabled": settings.USE_POSTGIS,
        }
    except OperationalError as exc:
        return {
            "status": "unreachable",
            "engine": settings.DATABASES["default"]["ENGINE"],
            "postgis_extension": False,
            "geodjango_enabled": settings.USE_POSTGIS,
            "detail": str(exc).strip(),
        }
    except Exception as exc:
        return {
            "status": "error",
            "engine": settings.DATABASES["default"]["ENGINE"],
            "detail": str(exc).strip(),
        }


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Return service, database, PostGIS, and AI provider status for client diagnostics."""
    provider = get_ai_provider()
    db_info = _check_database()
    return Response(
        {
            "service": "CitizenConnect API",
            "status": "ok",
            "version": "0.1.0",
            "database": db_info,
            "ai_provider": {
                "name": provider.name,
                "configured": provider.is_configured(),
            },
            "realtime": {
                "channels_enabled": True,
                "ws_health_path": "/ws/health/",
            },
        },
        status=status.HTTP_200_OK,
    )

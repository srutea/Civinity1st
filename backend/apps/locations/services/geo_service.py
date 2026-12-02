import math
from dataclasses import dataclass
from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.utils import timezone

from apps.locations.models import BangladeshArea, LocationPolicy

EARTH_RADIUS_METERS = 6_371_000.0


@dataclass(frozen=True)
class PolicySnapshot:
    default_discovery_radius_km: int
    verification_radius_meters: int
    max_accuracy_meters: int
    max_location_age_seconds: int
    max_verifications_per_15m: int
    max_jump_km_per_5m: int


def get_active_location_policy() -> PolicySnapshot:
    policy = LocationPolicy.objects.filter(is_active=True).order_by("-updated_at").first()
    max_age = getattr(settings, "MAX_LOCATION_AGE_SECONDS", 300)
    if policy:
        return PolicySnapshot(
            default_discovery_radius_km=policy.default_discovery_radius_km,
            verification_radius_meters=policy.verification_radius_meters,
            max_accuracy_meters=policy.max_accuracy_meters,
            max_location_age_seconds=max_age,
            max_verifications_per_15m=policy.max_verifications_per_15m,
            max_jump_km_per_5m=policy.max_jump_km_per_5m,
        )
    return PolicySnapshot(
        default_discovery_radius_km=getattr(settings, "DEFAULT_DISCOVERY_RADIUS_KM", 15),
        verification_radius_meters=getattr(settings, "VERIFICATION_RADIUS_METERS", 3000),
        max_accuracy_meters=getattr(settings, "MAX_LOCATION_ACCURACY_METERS", 250),
        max_location_age_seconds=max_age,
        max_verifications_per_15m=8,
        max_jump_km_per_5m=50,
    )


def validate_coordinates(latitude: float, longitude: float) -> tuple[float, float]:
    lat = float(latitude)
    lng = float(longitude)
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lng <= 180.0):
        raise ValueError("Coordinates out of valid WGS-84 range.")
    if math.isnan(lat) or math.isnan(lng) or math.isinf(lat) or math.isinf(lng):
        raise ValueError("Invalid numeric coordinates.")
    return lat, lng


def validate_location_freshness(
    timestamp_value: float | int | str | None,
    max_age_seconds: int | None = None,
) -> datetime | None:
    """Validate optional GPS timestamp is not stale or unreasonably in the future."""
    if timestamp_value is None or timestamp_value == "":
        return None

    limit = max_age_seconds or get_active_location_policy().max_location_age_seconds
    parsed: datetime
    if isinstance(timestamp_value, (int, float)):
        raw_num = float(timestamp_value)
        # Convert epoch milliseconds to seconds if > 10^12
        if raw_num > 1_000_000_000_000:
            raw_num /= 1000.0
        parsed = datetime.fromtimestamp(raw_num, tz=dt_timezone.utc)
    else:
        text = str(timestamp_value).strip()
        if text.replace(".", "", 1).isdigit():
            raw_num = float(text)
            if raw_num > 1_000_000_000_000:
                raw_num /= 1000.0
            parsed = datetime.fromtimestamp(raw_num, tz=dt_timezone.utc)
        else:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt_timezone.utc)

    age_seconds = (timezone.now() - parsed).total_seconds()
    if age_seconds > limit:
        raise ValueError(
            f"GPS reading is stale ({int(age_seconds)}s old). Please refresh your foreground GPS."
        )
    if age_seconds < -120:
        raise ValueError("GPS timestamp is invalid (clock skew in future).")
    return parsed


def calculate_distance_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute geodesic distance in meters using Haversine formula (WGS-84)."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(1.0 - a, 0.0)))
    return EARTH_RADIUS_METERS * c


def bucket_distance(distance_meters: float) -> str:
    """Coarse proximity bucket so exact citizen coordinates need not be stored."""
    if distance_meters <= 500:
        return "0-500m"
    if distance_meters <= 1500:
        return "500m-1.5km"
    if distance_meters <= 3000:
        return "1.5km-3km"
    if distance_meters <= 10000:
        return "3km-10km"
    return ">10km"


def bucket_accuracy(accuracy_meters: float) -> str:
    if accuracy_meters <= 25:
        return "<=25m"
    if accuracy_meters <= 100:
        return "<=100m"
    if accuracy_meters <= 250:
        return "<=250m"
    return ">250m"


def find_nearest_area(latitude: float, longitude: float) -> BangladeshArea | None:
    """Resolve nearest Bangladesh Upazila/District from ephemeral coordinates (preferring Upazila on ties)."""
    areas = list(
        BangladeshArea.objects.filter(
            level__in=[BangladeshArea.Level.UPAZILA, BangladeshArea.Level.DISTRICT]
        ).select_related("parent")
    )
    if not areas:
        return None
    return min(
        areas,
        key=lambda area: (
            round(calculate_distance_meters(latitude, longitude, area.center_lat, area.center_lng), 1),
            0 if area.level == BangladeshArea.Level.UPAZILA else 1,
        ),
    )


def ensure_default_bangladesh_areas() -> None:
    """Idempotently ensure representative Bangladesh divisions, districts (incl. Faridpur), and upazilas."""
    divisions_spec = [
        ("Dhaka Division", "ঢাকা বিভাগ", "BD30", 23.8103, 90.4125, 40),
        ("Chattogram Division", "চট্টগ্রাম বিভাগ", "BD20", 22.3569, 91.7832, 40),
        ("Sylhet Division", "সিলেট বিভাগ", "BD60", 24.8949, 91.8687, 35),
        ("Rajshahi Division", "রাজশাহী বিভাগ", "BD50", 24.3745, 88.6042, 35),
        ("Khulna Division", "খুলনা বিভাগ", "BD40", 22.8456, 89.5403, 35),
    ]
    divisions: dict[str, BangladeshArea] = {}
    for name_en, name_bn, pcode, lat, lng, rad in divisions_spec:
        obj, _ = BangladeshArea.objects.get_or_create(
            pcode=pcode,
            defaults={
                "name_en": name_en,
                "name_bn": name_bn,
                "level": BangladeshArea.Level.DIVISION,
                "center_lat": lat,
                "center_lng": lng,
                "default_radius_km": rad,
            },
        )
        divisions[pcode] = obj

    districts_spec = [
        ("Dhaka", "ঢাকা", "BD3026", "BD30", 23.8103, 90.4125, 20),
        ("Faridpur", "ফরিদপুর", "BD3029", "BD30", 23.6070, 89.8429, 25),
        ("Gazipur", "গাজীপুর", "BD3033", "BD30", 23.9999, 90.4203, 20),
        ("Chattogram", "চট্টগ্রাম", "BD2015", "BD20", 22.3569, 91.7832, 20),
        ("Sylhet", "সিলেট", "BD6091", "BD60", 24.8949, 91.8687, 20),
        ("Rajshahi", "রাজশাহী", "BD5081", "BD50", 24.3745, 88.6042, 20),
        ("Khulna", "খুলনা", "BD4047", "BD40", 22.8456, 89.5403, 20),
    ]
    districts: dict[str, BangladeshArea] = {}
    for name_en, name_bn, pcode, div_pcode, lat, lng, rad in districts_spec:
        obj, _ = BangladeshArea.objects.get_or_create(
            pcode=pcode,
            defaults={
                "name_en": name_en,
                "name_bn": name_bn,
                "level": BangladeshArea.Level.DISTRICT,
                "parent": divisions[div_pcode],
                "center_lat": lat,
                "center_lng": lng,
                "default_radius_km": rad,
            },
        )
        districts[pcode] = obj

    upazilas = [
        ("Mirpur", "মিরপুর", "BD302601", "BD3026", 23.8069, 90.3687, 8),
        ("Dhanmondi", "ধানমন্ডি", "BD302602", "BD3026", 23.7461, 90.3742, 8),
        ("Uttara", "উত্তরা", "BD302603", "BD3026", 23.8759, 90.3795, 10),
        ("Gulshan", "গুলশান", "BD302604", "BD3026", 23.7925, 90.4078, 8),
        ("Motijheel", "মতিঝিল", "BD302605", "BD3026", 23.7330, 90.4172, 8),
        ("Savar", "সাভার", "BD302606", "BD3026", 23.8583, 90.2667, 15),
        ("Faridpur Sadar", "ফরিদপুর সদর", "BD302901", "BD3029", 23.6070, 89.8429, 15),
        ("Bhanga", "ভাঙ্গা", "BD302902", "BD3029", 23.3853, 89.9817, 15),
        ("Boalmari", "বোয়ালমারী", "BD302903", "BD3029", 23.3842, 89.6872, 15),
        ("Madhukhali", "মধুখালী", "BD302904", "BD3029", 23.5419, 89.6275, 15),
        ("Tongi", "টঙ্গী", "BD303301", "BD3033", 23.8975, 90.4027, 10),
        ("Agrabad", "আগ্রাবাদ", "BD201501", "BD2015", 22.3257, 91.8124, 10),
        ("Zindabazar", "জিন্দাবাজার", "BD609101", "BD6091", 24.8965, 91.8712, 10),
        ("Boalia", "বোয়ালিয়া", "BD508101", "BD5081", 24.3688, 88.5979, 10),
        ("Sonadanga", "সোনাডাঙ্গা", "BD404701", "BD4047", 22.8205, 89.5453, 10),
    ]
    for name_en, name_bn, pcode, dist_pcode, lat, lng, rad in upazilas:
        BangladeshArea.objects.get_or_create(
            pcode=pcode,
            defaults={
                "name_en": name_en,
                "name_bn": name_bn,
                "level": BangladeshArea.Level.UPAZILA,
                "parent": districts[dist_pcode],
                "center_lat": lat,
                "center_lng": lng,
                "default_radius_km": rad,
            },
        )

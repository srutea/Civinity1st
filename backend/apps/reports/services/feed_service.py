from django.db.models import Q

from apps.locations.models import BangladeshArea
from apps.locations.services.geo_service import (
    calculate_distance_meters,
    ensure_default_bangladesh_areas,
)
from apps.reports.models import NewsItem


def ensure_seed_news_if_empty() -> None:
    """Idempotently ensure Bangladesh & Faridpur local news items exist for discovery."""
    ensure_default_bangladesh_areas()

    def area_by_pcode(pcode: str) -> BangladeshArea | None:
        return BangladeshArea.objects.filter(pcode=pcode).first()

    seeds = [
        {
            "title": "Traffic Congestion Reported Near Faridpur Goalchamot Bus Terminal",
            "summary": "Highway buses and local battery-rickshaws slowed traffic along Goalchamot intersection in Faridpur Sadar.",
            "body": (
                "Commuters passing through Faridpur Goalchamot Bus Terminal reported heavy midday congestion "
                "near the Dhaka-Khulna highway entry point. Local traffic police deployed additional personnel "
                "to clear lane bottlenecks."
            ),
            "category": NewsItem.Category.TRAFFIC,
            "event_latitude": 23.6070,
            "event_longitude": 89.8429,
            "event_location_label": "Goalchamot, Faridpur Sadar",
            "area": area_by_pcode("BD302901"),
            "verification_radius_meters": 3000,
            "official_verification_status": NewsItem.OfficialStatus.VERIFIED,
            "ai_verdict": NewsItem.AIVerdict.LIKELY_ACCURATE,
            "ai_confidence": 0.86,
            "ai_summary": "Specific junction details in Faridpur Sadar align with peak highway transit hours.",
            "source_name": "Faridpur Civic Desk",
            "is_breaking": True,
        },
        {
            "title": "Bhanga Expressway Interchange Maintenance Causes Slow Traffic",
            "summary": "Routine toll-plaza barrier and lighting maintenance reported near Bhanga Gol Chattar, Faridpur.",
            "body": (
                "Drivers traveling through the Bhanga Expressway roundabout in Faridpur reported temporary "
                "single-lane diversions near the northern ramp while maintenance teams serviced overhead lighting."
            ),
            "category": NewsItem.Category.UTILITIES,
            "event_latitude": 23.3853,
            "event_longitude": 89.9817,
            "event_location_label": "Bhanga Interchange, Faridpur",
            "area": area_by_pcode("BD302902"),
            "verification_radius_meters": 3000,
            "official_verification_status": NewsItem.OfficialStatus.NEW,
            "ai_verdict": NewsItem.AIVerdict.NEEDS_CONTEXT,
            "ai_confidence": 0.67,
            "ai_summary": "Location matches Bhanga roundabout; awaiting nearby commuters to confirm lane delay duration.",
            "source_name": "Citizen Report",
            "is_breaking": False,
        },
        {
            "title": "Padma Riverbank Erosion Alert Near Faridpur Riverfront Belt",
            "summary": "Residents along low-lying Padma river ghats in Faridpur Sadar report rapid bank erosion after high flow.",
            "body": (
                "Locals near C&B Ghat and adjoining riverfront wards in Faridpur reported fresh cracks along "
                "earthen embankments and urged Water Development Board inspection teams to place protective geo-bags."
            ),
            "category": NewsItem.Category.WEATHER_FLOOD,
            "event_latitude": 23.6420,
            "event_longitude": 89.9100,
            "event_location_label": "C&B Ghat, Faridpur Sadar",
            "area": area_by_pcode("BD302901"),
            "verification_radius_meters": 3500,
            "official_verification_status": NewsItem.OfficialStatus.PENDING_REVIEW,
            "ai_verdict": NewsItem.AIVerdict.LIKELY_ACCURATE,
            "ai_confidence": 0.79,
            "ai_summary": "Plausible seasonal Padma riverbank report; pending local resident photos and official BWDB confirmation.",
            "source_name": "Citizen Report",
            "is_breaking": True,
        },
        {
            "title": "Unverified Rumor of Faridpur Medical College OPD Shutdown Circulating Online",
            "summary": "Social posts claim all outpatient departments at Faridpur Medical College Hospital are closed without notice.",
            "body": (
                "Several forwarded messages claimed outpatient services at Faridpur Medical College Hospital were "
                "halted unexpectedly. No official hospital circular has confirmed this claim; nearby residents are "
                "encouraged to submit verified on-site updates."
            ),
            "category": NewsItem.Category.RUMOR_ALERT,
            "event_latitude": 23.5955,
            "event_longitude": 89.8325,
            "event_location_label": "Medical College Area, Faridpur",
            "area": area_by_pcode("BD302901"),
            "verification_radius_meters": 3000,
            "official_verification_status": NewsItem.OfficialStatus.NOT_VERIFIED,
            "ai_verdict": NewsItem.AIVerdict.MISLEADING_SIGNALS,
            "ai_confidence": 0.84,
            "ai_summary": "Lacks official hospital notice and matches common rumor forwarding templates.",
            "source_name": "Civinity Rumor Watch",
            "is_breaking": True,
        },
        {
            "title": "Waterlogging Reported Near Mirpur-10 Intersection After Heavy Rain",
            "summary": "Commuters report ankle-to-knee water accumulation around Mirpur-10 Metro station and Rokeya Sarani.",
            "body": (
                "Local residents and commuters near Mirpur-10 Circle reported slow traffic and temporary "
                "waterlogging along parts of Begum Rokeya Sarani following afternoon downpours. City corporation "
                "drainage crews have been spotted clearing storm grates near Block-C."
            ),
            "category": NewsItem.Category.WEATHER_FLOOD,
            "event_latitude": 23.8069,
            "event_longitude": 90.3687,
            "event_location_label": "Mirpur-10 Circle, Dhaka",
            "area": area_by_pcode("BD302601"),
            "verification_radius_meters": 3000,
            "official_verification_status": NewsItem.OfficialStatus.VERIFIED,
            "ai_verdict": NewsItem.AIVerdict.LIKELY_ACCURATE,
            "ai_confidence": 0.87,
            "ai_summary": "Consistent location details and corroborated drainage disruption reports; awaiting local eyewitness evidence for ongoing status.",
            "source_name": "Dhaka Civic Desk",
            "is_breaking": True,
        },
        {
            "title": "Viral Claim of Sudden Metro Rail Closure on Uttara–Motijheel Line",
            "summary": "Social media posts claim all MRT-6 trains are suspended today without an official DMTCL notice.",
            "body": (
                "Several unverified social posts circulated claiming MRT-6 operations stopped across all stations. "
                "Initial cross-checks found no official suspension bulletin from Dhaka Mass Transit Company Limited. "
                "Nearby commuters near Uttara North and Farmgate are asked to share grounded verification."
            ),
            "category": NewsItem.Category.RUMOR_ALERT,
            "event_latitude": 23.8759,
            "event_longitude": 90.3795,
            "event_location_label": "Uttara North Station, Dhaka",
            "area": area_by_pcode("BD302603"),
            "verification_radius_meters": 3000,
            "official_verification_status": NewsItem.OfficialStatus.NOT_VERIFIED,
            "ai_verdict": NewsItem.AIVerdict.MISLEADING_SIGNALS,
            "ai_confidence": 0.82,
            "ai_summary": "Missing official transit authority source and recycled wording from prior maintenance alerts. Treat as unverified until confirmed.",
            "source_name": "Civinity Rumor Watch",
            "is_breaking": True,
        },
        {
            "title": "Scheduled DESCO Feeder Maintenance Affecting Parts of Dhanmondi 27",
            "summary": "Temporary 2-hour power outage reported near Dhanmondi Road 27 and Satmasjid Road.",
            "body": (
                "Residents around Dhanmondi Road 27 reported power interruption starting mid-morning. "
                "Local feeder maintenance notices indicate restoration within two hours, though nearby clinics "
                "switched to backup generators."
            ),
            "category": NewsItem.Category.UTILITIES,
            "event_latitude": 23.7461,
            "event_longitude": 90.3742,
            "event_location_label": "Dhanmondi 27, Dhaka",
            "area": area_by_pcode("BD302602"),
            "verification_radius_meters": 3000,
            "official_verification_status": NewsItem.OfficialStatus.NEW,
            "ai_verdict": NewsItem.AIVerdict.NEEDS_CONTEXT,
            "ai_confidence": 0.64,
            "ai_summary": "Report specifies street-level detail but lacks attached utility notice photo; local citizen verification recommended.",
            "source_name": "Citizen Report",
            "is_breaking": False,
        },
        {
            "title": "Free Community Dengue Awareness & Larvicide Drive in Agrabad",
            "summary": "Chattogram City Corporation ward health volunteers inspecting stagnant water points.",
            "body": (
                "Ward health teams in Agrabad Commercial Area began morning inspections and distributed "
                "awareness leaflets around residential lanes and construction sites."
            ),
            "category": NewsItem.Category.HEALTH,
            "event_latitude": 22.3257,
            "event_longitude": 91.8124,
            "event_location_label": "Agrabad, Chattogram",
            "area": area_by_pcode("BD201501"),
            "verification_radius_meters": 3000,
            "official_verification_status": NewsItem.OfficialStatus.VERIFIED,
            "ai_verdict": NewsItem.AIVerdict.LIKELY_ACCURATE,
            "ai_confidence": 0.89,
            "ai_summary": "Aligns with municipal seasonal health drive schedule in Chattogram.",
            "source_name": "Chattogram Civic Bulletin",
            "is_breaking": False,
        },
        {
            "title": "Streetlight Outage & Broken Footpath Reported Near Zindabazar",
            "summary": "Pedestrians report dark walkway stretch near Zindabazar Point in Sylhet.",
            "body": (
                "Evening shoppers near Zindabazar Point flagged three non-functioning streetlights and "
                "damaged sidewalk slabs creating hazards after dusk."
            ),
            "category": NewsItem.Category.CIVIC_ISSUE,
            "event_latitude": 24.8965,
            "event_longitude": 91.8712,
            "event_location_label": "Zindabazar, Sylhet",
            "area": area_by_pcode("BD609101"),
            "verification_radius_meters": 3000,
            "official_verification_status": NewsItem.OfficialStatus.NEW,
            "ai_verdict": NewsItem.AIVerdict.UNVERIFIABLE,
            "ai_confidence": 0.52,
            "ai_summary": "No attached photo evidence yet; requires verification from citizens physically near Zindabazar.",
            "source_name": "Citizen Report",
            "is_breaking": False,
        },
    ]

    for item in seeds:
        NewsItem.objects.get_or_create(title=item["title"], defaults=item)


def query_location_news_feed(
    *,
    latitude: float | None = None,
    longitude: float | None = None,
    area_id: int | None = None,
    radius_km: float | None = None,
    category: str | None = None,
    status_filter: str | None = None,
    query: str = "",
) -> list[tuple[NewsItem, float | None]]:
    """Return news items filtered by area/radius/category/search with ephemeral distance."""
    ensure_seed_news_if_empty()

    qs = NewsItem.objects.select_related("area", "area__parent").all()

    if category and category.upper() != "ALL":
        qs = qs.filter(category=category.upper())

    if status_filter and status_filter.upper() != "ALL":
        qs = qs.filter(official_verification_status=status_filter.upper())

    if query:
        qs = qs.filter(
            Q(title__icontains=query)
            | Q(summary__icontains=query)
            | Q(event_location_label__icontains=query)
        )

    ref_lat = latitude
    ref_lng = longitude

    if area_id is not None:
        area = BangladeshArea.objects.filter(id=area_id).first()
        if area:
            if area.level == BangladeshArea.Level.DIVISION:
                district_ids = list(area.children.values_list("id", flat=True))
                upazila_ids = list(
                    BangladeshArea.objects.filter(parent_id__in=district_ids).values_list(
                        "id", flat=True
                    )
                )
                qs = qs.filter(
                    Q(area=area) | Q(area_id__in=district_ids) | Q(area_id__in=upazila_ids)
                )
            elif area.level == BangladeshArea.Level.DISTRICT:
                upazila_ids = list(area.children.values_list("id", flat=True))
                qs = qs.filter(Q(area=area) | Q(area_id__in=upazila_ids))
            else:
                if ref_lat is None or ref_lng is None:
                    ref_lat, ref_lng = area.center_lat, area.center_lng
                if not radius_km:
                    qs = qs.filter(area=area)

    items = list(qs)
    results: list[tuple[NewsItem, float | None]] = []

    for item in items:
        dist_m: float | None = None
        if ref_lat is not None and ref_lng is not None:
            dist_m = calculate_distance_meters(
                ref_lat, ref_lng, item.event_latitude, item.event_longitude
            )
            if radius_km and radius_km > 0 and dist_m > radius_km * 1000.0:
                continue
        results.append((item, dist_m))

    if ref_lat is not None and ref_lng is not None:
        results.sort(
            key=lambda pair: (
                pair[1] if pair[1] is not None else 1e12,
                -pair[0].created_at.timestamp(),
            )
        )

    return results

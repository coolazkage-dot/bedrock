"""Fixed lists for BEDROCK Land Intelligence.

Geography here is administrative fact (province and town names, approximate town
centres). It is NOT property boundary, zoning or ownership data.
"""

PROVINCES = [
    "Bulawayo", "Harare", "Manicaland", "Mashonaland Central", "Mashonaland East",
    "Mashonaland West", "Masvingo", "Matabeleland North", "Matabeleland South", "Midlands",
]

# Town -> province and approximate town centre (lat, lng). Town centres are rough
# reference points only, not cadastral or boundary data.
TOWN_META = {
    "Harare": {"province": "Harare", "lat": -17.83, "lng": 31.05},
    "Bulawayo": {"province": "Bulawayo", "lat": -20.15, "lng": 28.58},
    "Mutare": {"province": "Manicaland", "lat": -18.97, "lng": 32.67},
    "Gweru": {"province": "Midlands", "lat": -19.45, "lng": 29.82},
    "Kwekwe": {"province": "Midlands", "lat": -18.93, "lng": 29.82},
    "Masvingo": {"province": "Masvingo", "lat": -20.07, "lng": 30.83},
    "Chinhoyi": {"province": "Mashonaland West", "lat": -17.37, "lng": 30.20},
    "Marondera": {"province": "Mashonaland East", "lat": -18.19, "lng": 31.55},
    "Bindura": {"province": "Mashonaland Central", "lat": -17.30, "lng": 31.33},
    "Victoria Falls": {"province": "Matabeleland North", "lat": -17.93, "lng": 25.84},
    "Kariba": {"province": "Mashonaland West", "lat": -16.52, "lng": 28.80},
    "Gwanda": {"province": "Matabeleland South", "lat": -20.94, "lng": 29.00},
    "Beitbridge": {"province": "Matabeleland South", "lat": -22.22, "lng": 30.00},
}

LAND_CATEGORIES = ("residential", "commercial", "agricultural", "industrial", "mixed-use")
CATEGORY_LABELS = {
    "residential": "Residential", "commercial": "Commercial", "agricultural": "Agricultural",
    "industrial": "Industrial", "mixed-use": "Mixed use",
}

# Verification workflow statuses. Only an administrator moves a listing between these.
VERIFICATION_STATUSES = (
    "unverified", "submitted", "documents_received", "information_checked",
    "professional_review_required", "verified_within_scope", "rejected", "expired",
)
STATUS_LABELS = {
    "unverified": "Unverified",
    "submitted": "Submitted for verification",
    "documents_received": "Documents received (not yet checked)",
    "information_checked": "Information checked",
    "professional_review_required": "Professional review required",
    "verified_within_scope": "Verified within stated scope",
    "rejected": "Rejected",
    "expired": "Expired or outdated",
}

INFRA_STATUS = ("available", "not_available", "nearby", "unknown", "not_applicable")
ROAD_ACCESS = ("tarred", "gravel", "dirt", "track", "unknown")

LAND_TYPES_FOR_KIND = {
    "land": LAND_CATEGORIES,
    "house": ("residential", "commercial", "mixed-use"),
}

NOTE = (
    "BEDROCK does not establish legal ownership, survey boundaries or planning approval. "
    "A listing is shown as verified only when an administrator has recorded what was checked, "
    "by whom, when and against which evidence, and only within that stated scope."
)

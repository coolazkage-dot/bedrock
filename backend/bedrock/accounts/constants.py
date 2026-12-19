"""Fixed lists used by the account system. The frontend loads them from GET /meta/options, so edit them HERE only."""

# key -> label, kind (customer/professional), professional category (matches PRO_CATS in app.py), hint
ACCOUNT_TYPES = {
    "homeowner":            {"label": "Customer / Homeowner",   "kind": "customer",     "category": None, "hint": "I want to build, buy, renovate or maintain a home."},
    "property_owner":       {"label": "Property Owner",         "kind": "customer",     "category": None, "hint": "I own land or buildings."},
    "property_buyer":       {"label": "Property Buyer",         "kind": "customer",     "category": None, "hint": "I am looking to buy land or a house."},
    "property_seller":      {"label": "Property Seller",        "kind": "customer",     "category": None, "hint": "I want to sell land or a house."},
    "architect":            {"label": "Architect",              "kind": "professional", "category": "architect", "hint": "Design, drawings and council submissions."},
    "civil_engineer":       {"label": "Civil Engineer",         "kind": "professional", "category": "engineer", "hint": "Structural and civil engineering."},
    "quantity_surveyor":    {"label": "Quantity Surveyor",      "kind": "professional", "category": "quantity_surveyor", "hint": "Bills of quantities and cost control."},
    "contractor":           {"label": "Contractor / Builder",   "kind": "professional", "category": "builder", "hint": "I build or renovate for clients."},
    "interior_designer":    {"label": "Interior Designer",      "kind": "professional", "category": "interior_designer", "hint": "Interiors, finishes and fit-out."},
    "real_estate_agent":    {"label": "Real Estate Agent",      "kind": "professional", "category": "agent", "hint": "I list and sell property."},
    "construction_supplier": {"label": "Construction Supplier", "kind": "professional", "category": "supplier", "hint": "I supply materials or equipment."},
    "property_developer":   {"label": "Property Developer",     "kind": "professional", "category": "developer", "hint": "I develop residential or commercial projects."},
    "project_manager":      {"label": "Project Manager",        "kind": "professional", "category": "project_manager", "hint": "I manage construction projects."},
    "other_professional":   {"label": "Other Professional",     "kind": "professional", "category": "other_professional", "hint": "Another built-environment profession."},
}
CAT2TYPE = {v["category"]: k for k, v in ACCOUNT_TYPES.items() if v["category"]}
CAT_LABELS = {v["category"]: v["label"] for v in ACCOUNT_TYPES.values() if v["category"]}

PROVINCES = ["Bulawayo", "Harare", "Manicaland", "Mashonaland Central", "Mashonaland East", "Mashonaland West",
             "Masvingo", "Matabeleland North", "Matabeleland South", "Midlands"]
COUNTRIES = ["Zimbabwe", "South Africa", "Botswana", "Zambia", "Mozambique", "Malawi", "Namibia", "Tanzania", "Kenya",
             "Nigeria", "Ghana", "United Kingdom", "United States", "Other"]
TIMEZONES = ["Africa/Harare", "Africa/Johannesburg", "Africa/Gaborone", "Africa/Lusaka", "Africa/Maputo", "Africa/Nairobi",
             "Africa/Lagos", "Europe/London", "UTC", "America/New_York", "Asia/Dubai"]
LANGUAGES = [{"code": "en", "label": "English", "available": True},
             {"code": "sn", "label": "Shona", "available": False},
             {"code": "nd", "label": "Ndebele", "available": False}]
CURRENCIES = ["USD", "ZWG"]
UNITS = ["metric", "imperial"]
THEMES = ["light", "dark", "system"]
ACCENTS = ["turquoise", "gold", "orange", "blue", "violet"]
DENSITIES = ["comfortable", "compact"]
VISIBILITY = ["public", "members", "private"]
COMM_METHODS = ["email", "phone", "whatsapp", "in_app"]
AVAILABILITY = ["accepting", "limited", "not_accepting"]
BUSINESS_TYPES = ["individual", "company", "partnership", "other"]
NOTIFICATION_KEYS = ["project_updates", "new_enquiries", "quotations", "messages", "milestones", "land_updates", "maintenance", "marketing"]
ONBOARDING_KINDS = ["customer", "professional"]
SUPPORT_KINDS = ["contact", "problem", "feedback"]
SERVICES = ["Architectural design", "Building plans and council submissions", "Structural design", "Quantity surveying / BOQ",
            "House construction", "Renovation and extensions", "Interior design", "Project management", "Site supervision",
            "Land sales", "House sales", "Property rentals", "Valuation", "Building materials supply", "Electrical", "Plumbing",
            "Solar installation", "Landscaping", "Property development"]
RESERVED_USERNAMES = {"admin", "administrator", "bedrock", "support", "root", "system", "help", "staff", "moderator"}

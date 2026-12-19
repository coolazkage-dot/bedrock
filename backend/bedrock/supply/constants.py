"""Fixed lists for BEDROCK SUPPLY. Categories are seeded into the database and can be extended there."""

# (slug, name, group, description) — the starting taxonomy. More can be added by an administrator.
CATEGORY_SEED = [
    # Building materials
    ("cement", "Cement", "Building materials", "Bagged cement for concrete, mortar and plaster."),
    ("concrete", "Concrete", "Building materials", "Ready-mix and bagged concrete mixes."),
    ("sand", "Sand", "Building materials", "Building sand, pit sand and river sand."),
    ("quarry-stones", "Quarry stones", "Building materials", "Crushed stone for concrete and drainage."),
    ("bricks", "Bricks", "Building materials", "Clay and face bricks."),
    ("blocks", "Blocks", "Building materials", "Concrete and cement blocks."),
    ("steel-reinforcement", "Steel reinforcement", "Building materials", "Rebar and mesh for reinforced concrete."),
    ("roofing-materials", "Roofing materials", "Building materials", "Roof sheets, tiles and roofing accessories."),
    ("timber", "Timber", "Building materials", "Structural and finishing timber."),
    ("structural-steel", "Structural steel", "Building materials", "Steel sections and beams."),
    ("glass", "Glass", "Building materials", "Window and decorative glass."),
    ("aluminium", "Aluminium", "Building materials", "Aluminium window and door profiles."),
    ("insulation", "Insulation", "Building materials", "Thermal and acoustic insulation."),
    ("waterproofing", "Waterproofing products", "Building materials", "Membranes, coatings and sealants."),
    # Finishes
    ("floor-tiles", "Floor tiles", "Finishes", "Ceramic and porcelain floor tiles."),
    ("wall-tiles", "Wall tiles", "Finishes", "Ceramic and porcelain wall tiles."),
    ("paint", "Paint", "Finishes", "Interior and exterior paints and coatings."),
    ("ceiling-boards", "Ceiling boards", "Finishes", "Plasterboard, PVC and fibre ceiling boards."),
    ("flooring", "Flooring", "Finishes", "Laminate, vinyl and timber flooring."),
    ("doors", "Doors", "Finishes", "Interior and exterior doors."),
    ("windows", "Windows", "Finishes", "Steel, aluminium and timber windows."),
    ("plaster", "Plaster", "Finishes", "Plaster and skimming products."),
    ("decorative-finishes", "Decorative finishes", "Finishes", "Feature finishes and decorative panels."),
    # Electrical
    ("cables", "Cables", "Electrical", "Electrical cables and wires."),
    ("switches", "Switches", "Electrical", "Light switches and dimmers."),
    ("sockets", "Sockets", "Electrical", "Power sockets and outlets."),
    ("distribution-boards", "Distribution boards", "Electrical", "Consumer units and distribution boards."),
    ("circuit-breakers", "Circuit breakers", "Electrical", "MCBs and residual current devices."),
    ("lighting", "Lighting", "Electrical", "Interior and exterior light fittings."),
    ("solar-equipment", "Solar equipment", "Electrical", "Solar panels and mounting equipment."),
    ("batteries", "Batteries", "Electrical", "Solar and backup batteries."),
    ("inverters", "Inverters", "Electrical", "Inverters and solar controllers."),
    # Plumbing
    ("water-pipes", "Water pipes", "Plumbing", "Pipes for water supply."),
    ("drainage-pipes", "Drainage pipes", "Plumbing", "Pipes for waste and drainage."),
    ("toilets", "Toilets", "Plumbing", "Toilet suites and cisterns."),
    ("basins", "Basins", "Plumbing", "Wash basins and pedestals."),
    ("showers", "Showers", "Plumbing", "Shower trays, mixers and heads."),
    ("taps", "Taps", "Plumbing", "Basin, sink and garden taps."),
    ("water-tanks", "Water tanks", "Plumbing", "Water storage tanks."),
    ("pumps", "Pumps", "Plumbing", "Booster and borehole pumps."),
    ("fittings", "Fittings", "Plumbing", "Plumbing connectors, valves and traps."),
    # Structural and construction systems
    ("foundations", "Foundations", "Structural and construction systems", "Foundation systems and materials."),
    ("roofing-systems", "Roofing systems", "Structural and construction systems", "Complete roofing systems and trusses."),
    ("concrete-products", "Concrete products", "Structural and construction systems", "Precast and concrete products."),
    ("steel-structures", "Steel structures", "Structural and construction systems", "Cladding and steel building frames."),
    ("precast-products", "Precast products", "Structural and construction systems", "Precast panels, slabs and lintels."),
    ("scaffolding", "Scaffolding", "Structural and construction systems", "Scaffolding and access systems."),
    ("construction-equipment", "Construction equipment", "Structural and construction systems", "Mixers, compactors and tools."),
    # External works
    ("paving", "Paving", "External works", "Paving bricks, slabs and cobbles."),
    ("fencing", "Fencing", "External works", "Fencing panels, posts and mesh."),
    ("gates", "Gates", "External works", "Driveway and pedestrian gates."),
    ("landscaping", "Landscaping", "External works", "Landscaping materials and turf."),
    ("drainage", "Drainage", "External works", "External drainage channels and pipes."),
    ("driveways", "Driveways", "External works", "Driveway surfaces and materials."),
    ("boundary-walls", "Boundary walls", "External works", "Boundary wall materials and systems."),
]

SUPPLIER_KINDS = (
    "hardware_store", "cement_supplier", "steel_supplier", "roofing_company",
    "electrical_supplier", "plumbing_supplier", "tile_flooring_supplier",
    "timber_merchant", "equipment_supplier", "building_material_wholesaler", "other",
)

# Units of measurement. Different units and package sizes are never treated as directly comparable.
UNITS = (
    "bag", "brick", "block", "sheet", "tonne", "m3", "m2", "m", "unit",
    "litre", "roll", "pack", "length", "set",
)

CURRENCIES = ("USD", "ZWG")

AVAILABILITY = ("in_stock", "low_stock", "out_of_stock", "on_order", "unknown")

# How a price was obtained. Shown to the customer with every price.
PRICE_STATUS = ("supplier_confirmed", "quoted", "indicative", "historical", "user_entered", "demo")

PRICE_STATUS_LABEL = {
    "supplier_confirmed": "Confirmed supplier price",
    "quoted": "Quoted by supplier",
    "indicative": "Indicative price",
    "historical": "Historical price",
    "user_entered": "User-entered price",
    "demo": "Sample demonstration data",
}

TIERS = ("economy", "standard", "premium")

SUPPLIER_VERIFICATION = ("unverified", "pending", "verified", "rejected")

DATA_SOURCE_KINDS = ("supplier_submitted", "supplier_csv", "spreadsheet_import",
                     "supplier_api", "manual_verified", "external_feed", "demo")

# A price older than this many days gets a stale-price warning.
STALE_PRICE_DAYS = 90

# Material requirement keys and the product categories that can fill them.
REQUIREMENT_CATEGORIES = {
    "cement": ["cement"],
    "concrete": ["concrete", "concrete-products"],
    "sand": ["sand"],
    "quarry_stones": ["quarry-stones"],
    "bricks": ["bricks", "blocks"],
    "blocks": ["blocks", "bricks"],
    "steel_reinforcement": ["steel-reinforcement"],
    "roofing": ["roofing-materials", "roofing-systems"],
    "timber": ["timber"],
    "structural_steel": ["structural-steel", "steel-structures"],
    "glass": ["glass"],
    "aluminium": ["aluminium"],
    "insulation": ["insulation"],
    "waterproofing": ["waterproofing"],
    "floor_tiles": ["floor-tiles", "flooring"],
    "wall_tiles": ["wall-tiles"],
    "paint": ["paint"],
    "ceiling_boards": ["ceiling-boards"],
    "flooring": ["flooring"],
    "doors": ["doors"],
    "windows": ["windows"],
    "plaster": ["plaster"],
    "cables": ["cables"],
    "switches": ["switches"],
    "sockets": ["sockets"],
    "distribution_boards": ["distribution-boards"],
    "circuit_breakers": ["circuit-breakers"],
    "lighting": ["lighting"],
    "solar_equipment": ["solar-equipment"],
    "batteries": ["batteries"],
    "inverters": ["inverters"],
    "water_pipes": ["water-pipes"],
    "drainage_pipes": ["drainage-pipes"],
    "toilets": ["toilets"],
    "basins": ["basins"],
    "showers": ["showers"],
    "taps": ["taps"],
    "water_tanks": ["water-tanks"],
    "pumps": ["pumps"],
    "fittings": ["fittings"],
    "paving": ["paving"],
    "fencing": ["fencing"],
    "gates": ["gates"],
    "landscaping": ["landscaping"],
    "drainage": ["drainage", "drainage-pipes"],
    "driveways": ["driveways", "paving"],
    "boundary_walls": ["boundary-walls", "bricks", "blocks"],
}

# Keywords used by the rule-based question reader (DEMO MODE: not a language model).
KEYWORD_CATEGORIES = [
    (r"\bcement\b", "cement"),
    (r"\bready[\s-]?mix\b|\bconcrete\b", "concrete"),
    (r"\bsand\b", "sand"),
    (r"\bquarry\s*stones?\b|\bcrushed\s*stone\b|\bgravel\b", "quarry_stones"),
    (r"\bbricks?\b", "bricks"),
    (r"\bblocks?\b", "blocks"),
    (r"\brebar\b|\breinforcement\b|\bsteel\s+bars?\b|\bmesh\b", "steel_reinforcement"),
    (r"\broof(ing)?\b|\broof\s+sheets?\b|\biron\s+sheets?\b", "roofing"),
    (r"\btimber\b|\btrusses?\b|\brafters?\b", "timber"),
    (r"\bstructural\s+steel\b|\bsteel\s+(sections?|beams?)\b", "structural_steel"),
    (r"\bglass\b|\bglazing\b", "glass"),
    (r"\baluminium\b|\baluminum\b", "aluminium"),
    (r"\binsulation\b", "insulation"),
    (r"\bwaterproof(ing)?\b|\bdampproof\b|\bdamp[\s-]?proof\b", "waterproofing"),
    (r"\bfloor\s+tiles?\b|\btiles?\b", "floor_tiles"),
    (r"\bwall\s+tiles?\b", "wall_tiles"),
    (r"\bpaint\b|\bprimer\b|\bemulsion\b|\bgloss\b", "paint"),
    (r"\bceiling\s+boards?\b|\bceiling\b", "ceiling_boards"),
    (r"\bdoors?\b", "doors"),
    (r"\bwindows?\b", "windows"),
    (r"\bplaster\b|\bskim\b", "plaster"),
    (r"\bcables?\b|\bwires?\b|\bwiring\b", "cables"),
    (r"\bswitches\b", "switches"),
    (r"\bsockets?\b", "sockets"),
    (r"\bdistribution\s+boards?\b", "distribution_boards"),
    (r"\bcircuit\s+breakers?\b|\bmcb\b", "circuit_breakers"),
    (r"\blighting\b|\blights?\b", "lighting"),
    (r"\bsolar\b|\bpanels?\b", "solar_equipment"),
    (r"\bbatter(y|ies)\b", "batteries"),
    (r"\binverters?\b", "inverters"),
    (r"\bwater\s+pipes?\b", "water_pipes"),
    (r"\bdrainage\s+pipes?\b|\bsoil\s+pipes?\b", "drainage_pipes"),
    (r"\btoilets?\b", "toilets"),
    (r"\bbasins?\b", "basins"),
    (r"\bshowers?\b", "showers"),
    (r"\btaps?\b", "taps"),
    (r"\bwater\s+tanks?\b|\btanks?\b", "water_tanks"),
    (r"\bpumps?\b", "pumps"),
    (r"\bpaving\b|\bpaver\b", "paving"),
    (r"\bfencing\b|\bfence\b", "fencing"),
    (r"\bgates?\b", "gates"),
    (r"\blandscaping\b|\bturf\b", "landscaping"),
    (r"\bdriveways?\b", "driveways"),
    (r"\bboundary\s+walls?\b", "boundary_walls"),
]

# A price below this fraction of the category median is not automatically "economy" by quality:
# tier comes from the product record when set, otherwise from relative price inside the same
# category + unit + package size group (documented in products.derive_tier).

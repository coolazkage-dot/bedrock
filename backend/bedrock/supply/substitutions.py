"""Smart material substitution rules with trade-offs.

These are general construction guidance notes, not a structural design. Any
substitution marked structural_review=True must be checked by a qualified
engineer before it is used.
"""
SUBSTITUTIONS = [
    {
        "key": "bricks-vs-blocks",
        "title": "Clay bricks versus concrete blocks",
        "category_slugs": ["bricks", "blocks"],
        "option_a": "Clay / face bricks",
        "option_b": "Concrete blocks",
        "cost": "Blocks are larger, so fewer units and fewer joints are needed per m2. Compare the price per m2, not the price per piece. Brick laying is often more labour than block laying.",
        "performance": "Concrete blocks are usually stronger and more uniform in size. Clay bricks have good fire resistance and a traditional finish when left exposed.",
        "installation": "Bricks need about 55 units per m2 and skilled bricklaying. Blocks need about 12.5 units per m2 and are quicker to lay, but they are heavier to handle.",
        "maintenance": "Both need damp-proofing at the base. Blocks may need rendering or plastering; fair-face brick may not.",
        "suitability": "Blocks suit structural and boundary walls. Bricks suit feature walls, face brick finishes and standard houses.",
        "structural_review": True,
    },
    {
        "key": "concrete-tiles-vs-metal-roof",
        "title": "Concrete roof tiles versus metal roofing sheets",
        "category_slugs": ["roofing-materials", "roofing-systems"],
        "option_a": "Concrete roof tiles",
        "option_b": "Metal roofing sheets",
        "cost": "Metal sheets usually cost less per m2. Concrete tiles are heavier, so the roof timber and supports may cost more too.",
        "performance": "Concrete tiles are quieter in rain and have good thermal mass. Metal sheets are light, and uninsulated sheets transmit more heat and rain noise.",
        "installation": "Tiles need a steeper pitch and stronger battens. Metal sheets need proper sealing at fixings and correct eave detailing.",
        "maintenance": "Tiles can crack and may need replacement. Metal sheets need checking for loose fixings and corrosion, especially at coastal or high-rainfall sites.",
        "suitability": "Tiles suit houses with pitched roofs that want a quiet, traditional look. Metal sheets suit tight budgets, flat or low-pitch roofs, and easy rainwater harvesting.",
        "structural_review": True,
    },
    {
        "key": "ceramic-vs-porcelain-tiles",
        "title": "Ceramic floor tiles versus porcelain tiles",
        "category_slugs": ["floor-tiles", "wall-tiles"],
        "option_a": "Ceramic tiles",
        "option_b": "Porcelain tiles",
        "cost": "Ceramic tiles usually cost less per m2. Porcelain often needs a better adhesive and a skilled tiler, which adds cost.",
        "performance": "Porcelain has lower water absorption and is harder and more wear resistant. Ceramic is fine for dry, light-traffic rooms.",
        "installation": "Porcelain is harder to cut and often needs a flexible adhesive. Ceramic is easier to cut and fix.",
        "maintenance": "Both are easy to clean. Porcelain resists staining and moisture better in wet areas.",
        "suitability": "Ceramic suits bedrooms and interior walls. Porcelain suits bathrooms, kitchens, entrances and high-traffic floors.",
        "structural_review": False,
    },
    {
        "key": "insulation-options",
        "title": "Insulation options: fibreglass, polystyrene and cellulose",
        "category_slugs": ["insulation"],
        "option_a": "Glass-fibre (fibreglass) rolls",
        "option_b": "Rigid polystyrene boards or loose-fill cellulose",
        "cost": "Loose-fill and rolls are often cheaper per m2. Rigid boards can cost more but add less thickness for the same performance.",
        "performance": "All reduce heat gain. Rigid boards give a higher insulation value per millimetre. Loose-fill fills gaps well but can settle over time.",
        "installation": "Rolls and loose-fill suit ceilings and roof spaces. Boards suit walls and flat roofs where thickness matters.",
        "maintenance": "Keep insulation dry. Fibreglass can irritate skin during fitting. Cellulose needs treatment against pests and moisture.",
        "suitability": "Ceilings in Zimbabwe benefit most. Use boards where space is tight and rolls or loose-fill where access is easy.",
        "structural_review": False,
    },
    {
        "key": "window-systems",
        "title": "Window systems: steel, aluminium and timber",
        "category_slugs": ["windows", "aluminium", "glass"],
        "option_a": "Steel or timber windows",
        "option_b": "Aluminium windows",
        "cost": "Steel is often cheapest. Aluminium costs more than steel but less than good hardwood. Aluminium needs less painting.",
        "performance": "Aluminium does not rust and is light. Steel is strong but needs protection from rust. Timber insulates better but needs maintenance.",
        "installation": "Check opening sizes before ordering. Changing window sizes needs the wall opening and lintels checked.",
        "maintenance": "Steel needs painting and rust checks. Aluminium needs cleaning of sliding tracks. Timber needs regular treatment and repainting.",
        "suitability": "Aluminium suits modern houses and low maintenance. Steel suits tight budgets. Timber suits traditional looks.",
        "structural_review": False,
    },
    {
        "key": "concrete-frame-vs-steel-frame",
        "title": "Concrete and masonry structure versus steel frame",
        "category_slugs": ["steel-structures", "structural-steel", "concrete"],
        "option_a": "Concrete and masonry (bricks or blocks)",
        "option_b": "Structural steel frame with cladding",
        "cost": "Steel frames can be faster to erect with fewer site workers. Concrete and masonry usually use more local materials and labour.",
        "performance": "Concrete gives thermal mass and fire resistance. Steel gives long clear spans and light structures.",
        "installation": "Steel needs fabrication, lifting and corrosion protection. Masonry needs curing time and skilled trades.",
        "maintenance": "Steel needs paint or fire protection checks. Masonry needs plaster and damp-proofing checks.",
        "suitability": "Masonry suits houses. Steel suits large spans, commercial halls and fast builds.",
        "structural_review": True,
    },
]


def list_substitutions(category_slug: str = None):
    if not category_slug:
        return SUBSTITUTIONS
    return [s for s in SUBSTITUTIONS if category_slug in s["category_slugs"]]


def substitutions_for_requirements(requirement_keys: list[str], category_slugs: list[str]):
    cats = set(category_slugs)
    keys = set(requirement_keys)
    out = []
    for rule in SUBSTITUTIONS:
        if keys & {"bricks", "blocks"} and rule["key"] == "bricks-vs-blocks":
            out.append(rule)
        elif "roofing" in keys and rule["key"] == "concrete-tiles-vs-metal-roof":
            out.append(rule)
        elif (keys & {"floor_tiles", "wall_tiles"} or cats & {"floor-tiles", "wall-tiles"}) and rule["key"] == "ceramic-vs-porcelain-tiles":
            out.append(rule)
        elif "insulation" in keys and rule["key"] == "insulation-options":
            out.append(rule)
        elif (keys & {"windows"} or cats & {"windows", "aluminium"}) and rule["key"] == "window-systems":
            out.append(rule)
    return out

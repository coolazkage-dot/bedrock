"""Demo listings, always flagged is_demo so they are never mistaken for real properties."""
from sqlalchemy import select

from .models import Listing

# Town centres (lat, lng) used to place the demo records.
TOWN_CENTRES = {
    "Harare": (-17.83, 31.05), "Bulawayo": (-20.15, 28.58), "Mutare": (-18.97, 32.67),
    "Gweru": (-19.45, 29.82), "Victoria Falls": (-17.93, 25.84), "Masvingo": (-20.07, 30.83),
}


def replace_demo_listings(db, owner_id):
    """Delete the old demo records and insert a fresh set. Returns how many were created."""
    for old in db.scalars(select(Listing).where(Listing.is_demo == True)):  # noqa: E712
        db.delete(old)

    created = 0
    for i, (town, (lat, lng)) in enumerate(TOWN_CENTRES.items()):
        samples = (
            ("house", 85000 + i * 9000, 320 + i * 20, 4),
            ("land", 18000 + i * 2500, 1000 + i * 100, None),
        )
        for kind, price, size, bedrooms in samples:
            db.add(Listing(
                owner_id=owner_id,
                title=f"DEMO {kind} near {town} (sample, not a real property)",
                kind=kind, town=town,
                address="Demo record: no real address",
                lat=lat + .01 * (i % 3), lng=lng + .01 * (i % 2),
                price_usd=price, size_m2=size, bedrooms=bedrooms,
                description="Demonstration data only. Do not contact or rely on this record.",
                contact="demo@example.com", is_demo=True,
            ))
            created += 1
    db.commit()
    return created

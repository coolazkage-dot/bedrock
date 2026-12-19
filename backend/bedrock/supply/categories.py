"""Product categories. The starting taxonomy comes from constants.CATEGORY_SEED and is stored in the database."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .constants import CATEGORY_SEED
from .models import ProductCategory


def ensure_categories(db: Session):
    """Insert any missing starting categories. Safe to call often."""
    have = {c.slug for c in db.scalars(select(ProductCategory))}
    added = 0
    for i, (slug, name, group, description) in enumerate(CATEGORY_SEED):
        if slug not in have:
            db.add(ProductCategory(slug=slug, name=name, group=group, description=description, sort=i))
            added += 1
    if added:
        db.commit()
    return added


def category_out(c):
    return {"slug": c.slug, "name": c.name, "group": c.group, "description": c.description}


def list_categories(db: Session):
    return [category_out(c) for c in db.scalars(select(ProductCategory).order_by(ProductCategory.sort, ProductCategory.name))]


def find_category(db: Session, slug: str):
    return db.get(ProductCategory, slug)

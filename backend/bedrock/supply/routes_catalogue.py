"""API routes: product discovery, product details, suppliers, catalogues, inventory, pricing and data sources."""
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..security import current_user, require_role
from . import categories as category_service
from . import ingestion, inventory, pricing, products, seed_demo, suppliers
from .models import (DataSource, ExchangeRate, InventoryRecord, PriceHistory, Product,
                     ProductCategory, SavedProduct, Supplier, now)
from .schemas import (CategoryIn, CsvImportIn, DataSourceIn, ExchangeRateIn, InventoryIn,
                      PriceObservationIn, ProductIn, ProductUpdate, SupplierIn, SupplierUpdate,
                      SupplierVerifyIn)
from .substitutions import list_substitutions

router = APIRouter(prefix="/supply", tags=["supply"])

supplier_user = require_role("supplier", "administrator")
admin_user = require_role("administrator")


def _modify_product(db: Session, product_id: int, user: User) -> Product:
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found.")
    supplier = db.get(Supplier, product.supplier_id)
    if user.role != "administrator" and (not supplier or supplier.owner_user_id != user.id):
        raise HTTPException(403, "This product belongs to another supplier.")
    return product


# ---------------------------------------------------------------- categories
@router.get("/categories")
def get_categories(db: Session = Depends(get_db)):
    category_service.ensure_categories(db)
    return category_service.list_categories(db)


@router.post("/admin/categories", status_code=201)
def add_category(body: CategoryIn, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    if db.get(ProductCategory, body.slug):
        raise HTTPException(409, "That category slug already exists.")
    category = ProductCategory(**body.model_dump())
    db.add(category)
    db.commit()
    return category_service.category_out(category)


# ---------------------------------------------------------------- products (public discovery)
@router.get("/products/compare")
def compare(ids: str = Query(..., description="Comma-separated product ids, e.g. 1,2,3"),
            db: Session = Depends(get_db)):
    try:
        id_list = [int(x) for x in ids.split(",") if x.strip()]
    except ValueError:
        raise HTTPException(422, "ids must be a comma-separated list of numbers.")
    return products.compare_products(db, id_list)


@router.get("/products")
def search_products(q: Optional[str] = None, category: Optional[str] = None, group: Optional[str] = None,
                    brand: Optional[str] = None, supplier_id: Optional[int] = None,
                    town: Optional[str] = None, availability: Optional[str] = None,
                    min_price: Optional[float] = None, max_price: Optional[float] = None,
                    currency: Optional[str] = None, unit: Optional[str] = None,
                    spec: Optional[str] = None, in_stock_only: bool = False,
                    sort: str = Query("relevance", pattern="^(relevance|price_asc|price_desc|newest)$"),
                    limit: int = Query(100, ge=1, le=200), db: Session = Depends(get_db)):
    """Search products. Location matches the supplier's town or service areas."""
    category_service.ensure_categories(db)
    results = products.search_results(db, q=q, category=category, group=group, brand=brand,
                                      supplier_id=supplier_id, town=town, availability=availability,
                                      min_price=min_price, max_price=max_price, currency=currency,
                                      unit=unit, spec=spec, in_stock_only=in_stock_only,
                                      sort=sort, limit=limit)
    return {"count": len(results), "products": results}


@router.get("/products/{product_id}")
def product_detail(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found.")
    out = products.product_out(db, product, include_price_history=True)
    out["inventory"] = inventory.inventory_out(inventory.get_inventory(db, product_id))
    out["alternative_categories"] = list_substitutions(product.category_slug)
    return out


@router.get("/products/{product_id}/alternatives")
def product_alternatives(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found.")
    result = products.alternatives(db, product)
    result["substitutions"] = list_substitutions(product.category_slug)
    return result


@router.get("/products/{product_id}/price-history")
def product_price_history(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found.")
    rows = list(db.scalars(select(PriceHistory).where(PriceHistory.product_id == product_id)
                           .order_by(PriceHistory.observed_at.desc())))
    return {"product_id": product_id, "current": pricing.price_info(product),
            "history": [{"price": h.price, "currency": h.currency, "price_status": h.price_status,
                         "source": h.source, "observed_at": pricing.iso(h.observed_at), "note": h.note}
                        for h in rows]}


# ---------------------------------------------------------------- suppliers (public discovery)
@router.get("/suppliers")
def list_suppliers(kind: Optional[str] = None, town: Optional[str] = None,
                   category: Optional[str] = None, q: Optional[str] = None,
                   verified_only: bool = False, db: Session = Depends(get_db)):
    return suppliers.discover_suppliers(db, kind=kind, town=town, category_slug=category,
                                        q=q, verified_only=verified_only)


@router.get("/suppliers/mine")
def my_supplier(user: User = Depends(supplier_user), db: Session = Depends(get_db)):
    supplier = suppliers.owned_supplier(db, user)
    out = suppliers.supplier_out(supplier, db=db)
    out["catalogue"] = products.search_results(db, supplier_id=supplier.id, limit=200)
    out["enquiries"] = []
    return out


@router.post("/suppliers", status_code=201)
def register_supplier(body: SupplierIn, user: User = Depends(supplier_user), db: Session = Depends(get_db)):
    """Register a supplier business. New profiles always start with verification_status='unverified'."""
    supplier = suppliers.create_supplier(db, user, body)
    return suppliers.supplier_out(supplier, db=db)


@router.patch("/suppliers/mine")
def update_my_supplier(body: SupplierUpdate, user: User = Depends(supplier_user),
                       db: Session = Depends(get_db)):
    supplier = suppliers.owned_supplier(db, user)
    return suppliers.supplier_out(suppliers.update_supplier(db, supplier, body), db=db)


# ---------------------------------------------------------------- supplier catalogue management
@router.get("/suppliers/mine/products")
def my_products(user: User = Depends(supplier_user), db: Session = Depends(get_db)):
    supplier = suppliers.owned_supplier(db, user)
    return products.search_results(db, supplier_id=supplier.id, limit=200)


@router.post("/suppliers/mine/products", status_code=201)
def add_product(body: ProductIn, user: User = Depends(supplier_user), db: Session = Depends(get_db)):
    supplier = suppliers.owned_supplier(db, user)
    category_service.ensure_categories(db)
    product = products.create_product(db, supplier, body.model_dump())
    return products.product_out(db, product)


@router.patch("/products/{product_id}")
def edit_product(product_id: int, body: ProductUpdate, user: User = Depends(supplier_user),
                 db: Session = Depends(get_db)):
    product = _modify_product(db, product_id, user)
    return products.product_out(db, products.update_product(db, product, body))


@router.put("/products/{product_id}/inventory")
def update_inventory(product_id: int, body: InventoryIn, user: User = Depends(supplier_user),
                     db: Session = Depends(get_db)):
    product = _modify_product(db, product_id, user)
    record = inventory.set_inventory(db, product, body)
    return {"product_id": product_id, "availability": product.availability,
            "inventory": inventory.inventory_out(record)}


@router.post("/products/{product_id}/price-history", status_code=201)
def add_price_observation(product_id: int, body: PriceObservationIn,
                          user: User = Depends(supplier_user), db: Session = Depends(get_db)):
    product = _modify_product(db, product_id, user)
    if body.currency not in ("USD", "ZWG"):
        raise HTTPException(422, "Currency must be USD or ZWG.")
    row = PriceHistory(product_id=product.id, price=body.price, currency=body.currency,
                       price_status=body.price_status, source=body.source or "supplier history",
                       observed_at=products.parse_dt(body.observed_at) or now(), note=body.note)
    db.add(row)
    db.commit()
    return {"id": row.id, "observed_at": pricing.iso(row.observed_at)}


@router.post("/suppliers/mine/import-csv")
def import_catalogue(body: CsvImportIn, user: User = Depends(supplier_user),
                     db: Session = Depends(get_db)):
    supplier = suppliers.owned_supplier(db, user)
    category_service.ensure_categories(db)
    return ingestion.import_csv(db, supplier, body)


@router.get("/suppliers/{supplier_id}")
def supplier_profile(supplier_id: int, db: Session = Depends(get_db)):
    supplier = db.get(Supplier, supplier_id)
    if not supplier:
        raise HTTPException(404, "Supplier not found.")
    catalogue = products.search_results(db, supplier_id=supplier_id, limit=200)
    out = suppliers.supplier_out(supplier, len(catalogue), db)
    out["catalogue"] = catalogue
    return out


@router.get("/suppliers/{supplier_id}/verification")
def supplier_verification(supplier_id: int, db: Session = Depends(get_db)):
    """Public verification record: status, what was checked, by whom, when and evidence."""
    supplier = db.get(Supplier, supplier_id)
    if not supplier:
        raise HTTPException(404, "Supplier not found.")
    return {"supplier_id": supplier_id, **suppliers.verification_out(db, supplier)}


@router.get("/suppliers/{supplier_id}/catalogue")
def supplier_catalogue(supplier_id: int, category: Optional[str] = None, db: Session = Depends(get_db)):
    supplier = db.get(Supplier, supplier_id)
    if not supplier:
        raise HTTPException(404, "Supplier not found.")
    return {"supplier": suppliers.supplier_out(supplier),
            "products": products.search_results(db, supplier_id=supplier_id, category=category, limit=200)}


# ---------------------------------------------------------------- saved products (customer)
@router.get("/saved")
def saved_products(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(SavedProduct).where(SavedProduct.user_id == user.id)))
    return [products.product_out(db, db.get(Product, row.product_id)) for row in rows
            if db.get(Product, row.product_id)]


@router.post("/saved/{product_id}", status_code=201)
def save_product(product_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Product, product_id):
        raise HTTPException(404, "Product not found.")
    existing = db.scalar(select(SavedProduct).where(SavedProduct.user_id == user.id,
                                                    SavedProduct.product_id == product_id))
    if not existing:
        db.add(SavedProduct(user_id=user.id, product_id=product_id))
        db.commit()
    return {"saved": True, "product_id": product_id}


@router.delete("/saved/{product_id}")
def unsave_product(product_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    existing = db.scalar(select(SavedProduct).where(SavedProduct.user_id == user.id,
                                                    SavedProduct.product_id == product_id))
    if existing:
        db.delete(existing)
        db.commit()
    return {"saved": False, "product_id": product_id}


# ---------------------------------------------------------------- currency and admin
@router.get("/exchange-rates")
def exchange_rates(db: Session = Depends(get_db)):
    rows = list(db.scalars(select(ExchangeRate).order_by(ExchangeRate.fetched_at.desc()).limit(50)))
    return [{"id": r.id, "base_currency": r.base_currency, "quote_currency": r.quote_currency,
             "rate": r.rate, "source": r.source, "fetched_at": pricing.iso(r.fetched_at)} for r in rows]


@router.post("/admin/exchange-rates", status_code=201)
def add_exchange_rate(body: ExchangeRateIn, user: User = Depends(admin_user),
                      db: Session = Depends(get_db)):
    """Store an explicit conversion rate. The rate must come from a stated source; it is never invented."""
    if body.base_currency == body.quote_currency:
        raise HTTPException(422, "Base and quote currency must be different.")
    row = ExchangeRate(base_currency=body.base_currency, quote_currency=body.quote_currency,
                       rate=body.rate, source=body.source,
                       fetched_at=products.parse_dt(body.fetched_at) or now())
    db.add(row)
    db.commit()
    return {"id": row.id, "base_currency": row.base_currency, "quote_currency": row.quote_currency,
            "rate": row.rate, "source": row.source, "fetched_at": pricing.iso(row.fetched_at)}


@router.post("/admin/suppliers/{supplier_id}/verify")
def verify_supplier(supplier_id: int, body: SupplierVerifyIn, user: User = Depends(admin_user),
                    db: Session = Depends(get_db)):
    supplier = db.get(Supplier, supplier_id)
    if not supplier:
        raise HTTPException(404, "Supplier not found.")
    supplier = suppliers.verify_supplier(db, supplier, body.status, body.note,
                                         what_checked=body.what_checked, evidence=body.evidence, admin=user)
    return suppliers.supplier_out(supplier, db=db)


@router.post("/admin/seed-demo")
def seed_demo_products(user: User = Depends(admin_user), db: Session = Depends(get_db)):
    """Load the clearly labelled demonstration catalogue (all rows is_demo=True, price_status='demo')."""
    return seed_demo.seed_demo_catalogue(db)


# ---------------------------------------------------------------- data sources
@router.get("/data-sources")
def list_data_sources(user: User = Depends(supplier_user), db: Session = Depends(get_db)):
    if user.role == "administrator":
        return ingestion.list_sources(db)
    supplier = suppliers.owned_supplier(db, user)
    return ingestion.list_sources(db, supplier_id=supplier.id)


@router.post("/data-sources", status_code=201)
def register_data_source(body: DataSourceIn, user: User = Depends(supplier_user),
                         db: Session = Depends(get_db)):
    """Register where catalogue data comes from. External APIs and feeds are recorded only, not claimed as connected."""
    data = body.model_dump()
    if body.kind in ("supplier_api", "external_feed"):
        if user.role != "administrator":
            raise HTTPException(403, "Only an administrator can approve an external API or feed. "
                                     "This build does not scrape websites or pretend an API exists.")
        approved = False  # an administrator must review terms before approving
        data["approved"] = False
    else:
        supplier = suppliers.owned_supplier(db, user)
        data["supplier_id"] = supplier.id
        approved = body.kind in ("supplier_submitted", "spreadsheet_import")
    source = ingestion.register_source(db, data, approved=approved)
    return ingestion.data_source_out(source)

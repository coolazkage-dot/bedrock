"""API routes: customer enquiries, supplier replies, completed-order ratings and recommendations."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..security import current_user, optional_user, require_role
from . import engagement, products, recommendations
from .models import Product, Supplier, now
from .schemas import SupplierEnquiryIn, SupplierReplyIn, SupplierReviewIn
from .suppliers import owned_supplier, supplier_out

router = APIRouter(prefix="/supply", tags=["supply-engagement"])

supplier_user = require_role("supplier", "administrator")


# ---------------------------------------------------------------- enquiries
@router.post("/enquiries", status_code=201)
def new_enquiry(body: SupplierEnquiryIn, user: Optional[User] = Depends(optional_user),
                db: Session = Depends(get_db)):
    enquiry = engagement.create_enquiry(db, user, body)
    return engagement.enquiry_out(enquiry, db.get(Supplier, enquiry.supplier_id),
                                  db.get(Product, enquiry.product_id) if enquiry.product_id else None)


@router.get("/enquiries/mine")
def my_enquiries(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return engagement.my_enquiries(db, user)


@router.post("/enquiries/{enquiry_id}/close")
def close_enquiry(enquiry_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    enquiry = engagement.close_enquiry(db, user, enquiry_id)
    return engagement.enquiry_out(enquiry, db.get(Supplier, enquiry.supplier_id),
                                  db.get(Product, enquiry.product_id) if enquiry.product_id else None)


@router.get("/supplier/enquiries")
def supplier_enquiries(user: User = Depends(supplier_user), db: Session = Depends(get_db)):
    return engagement.supplier_enquiries(db, user)


@router.post("/supplier/enquiries/{enquiry_id}/reply")
def reply_enquiry(enquiry_id: int, body: SupplierReplyIn, user: User = Depends(supplier_user),
                  db: Session = Depends(get_db)):
    supplier = owned_supplier(db, user)
    enquiry = engagement.reply_enquiry(db, user, enquiry_id, body.reply)
    return engagement.enquiry_out(enquiry, supplier, db.get(Product, enquiry.product_id) if enquiry.product_id else None)


# ---------------------------------------------------------------- completed orders and ratings
@router.post("/quotations/{request_id}/responses/{response_id}/complete")
def complete_response(request_id: int, response_id: int, user: User = Depends(current_user),
                      db: Session = Depends(get_db)):
    response = engagement.complete_response(db, user, request_id, response_id)
    from .quotations import response_out
    return response_out(db, response)


@router.post("/quotations/{request_id}/responses/{response_id}/review", status_code=201)
def review_response(request_id: int, response_id: int, body: SupplierReviewIn,
                    user: User = Depends(current_user), db: Session = Depends(get_db)):
    review = engagement.add_review(db, user, request_id, response_id, body.rating, body.comment)
    return {"id": review.id, "supplier_id": review.supplier_id, "rating": review.rating,
            "comment": review.comment, "created_at": review.created_at.isoformat() + "Z",
            "supplier_rating": engagement.supplier_rating(db, review.supplier_id)}


@router.get("/suppliers/{supplier_id}/reviews")
def supplier_reviews(supplier_id: int, db: Session = Depends(get_db)):
    if not db.get(Supplier, supplier_id):
        raise HTTPException(404, "Supplier not found.")
    return engagement.supplier_reviews(db, supplier_id)


# ---------------------------------------------------------------- recommendation engine
@router.get("/recommendations")
def get_recommendations(category: Optional[str] = None, requirement_key: Optional[str] = None,
                        unit: Optional[str] = None, town: Optional[str] = None,
                        quality: str = Query("standard", pattern="^(basic|standard|premium)$"),
                        max_price: Optional[float] = None, application: Optional[str] = None,
                        delivery_required: bool = False, in_stock_only: bool = False,
                        limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    return recommendations.recommend(db, category=category, requirement_key=requirement_key, unit=unit,
                                     town=town, quality=quality, max_price=max_price, application=application,
                                     delivery_required=delivery_required, in_stock_only=in_stock_only, limit=limit)


@router.get("/products/{product_id}/recommendations")
def product_recommendations(product_id: int, town: Optional[str] = None,
                            quality: str = Query("standard", pattern="^(basic|standard|premium)$"),
                            application: Optional[str] = None, delivery_required: bool = False,
                            limit: int = Query(6, ge=1, le=20), db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found.")
    result = recommendations.recommend(db, category=product.category_slug, unit=product.unit, town=town,
                                       quality=quality, application=application,
                                       delivery_required=delivery_required, limit=limit)
    result["product_id"] = product_id
    result["basis"] = {"category_slug": product.category_slug, "unit": product.unit,
                       "note": "Recommendations use the same category and unit as the selected product."}
    return result

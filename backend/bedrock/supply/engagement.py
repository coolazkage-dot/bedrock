"""Customer enquiries, completed-transaction supplier ratings and quotation completion."""
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..accounts.models import UserProfile
from ..security import require_role
from ..models import SupplierEnquiry, SupplierReview
from .models import Product, QuotationRequest, QuotationResponse, Supplier, now
from .pricing import iso
from .suppliers import owned_supplier


def enquiry_out(enquiry: SupplierEnquiry, supplier: Optional[Supplier] = None, product: Optional[Product] = None) -> dict:
    return {
        "id": enquiry.id, "supplier_id": enquiry.supplier_id,
        "supplier_name": supplier.business_name if supplier else "",
        "product_id": enquiry.product_id, "product_name": product.name if product else "",
        "name": enquiry.name, "email": enquiry.email, "phone": enquiry.phone,
        "quantity": enquiry.quantity, "message": enquiry.message, "status": enquiry.status,
        "reply": enquiry.reply, "replied_at": iso(enquiry.replied_at), "created_at": iso(enquiry.created_at),
    }


def create_enquiry(db: Session, user, body) -> SupplierEnquiry:
    product = None
    supplier = None
    if body.product_id is not None:
        product = db.get(Product, body.product_id)
        if not product:
            raise HTTPException(404, "Product not found.")
        supplier = db.get(Supplier, product.supplier_id)
    if body.supplier_id is not None:
        supplier_by_id = db.get(Supplier, body.supplier_id)
        if not supplier_by_id:
            raise HTTPException(404, "Supplier not found.")
        if supplier and supplier.id != supplier_by_id.id:
            raise HTTPException(422, "The product does not belong to the chosen supplier.")
        supplier = supplier_by_id
    if supplier is None:
        raise HTTPException(422, "Give a supplier_id or a product_id.")
    if user is not None and supplier.owner_user_id == user.id:
        raise HTTPException(422, "You cannot send an enquiry to your own supplier business.")
    name, email, phone = body.name.strip(), body.email.strip(), body.phone.strip()
    if user is not None:
        profile = db.get(UserProfile, user.id)
        if profile:
            name = name or f"{profile.first_name} {profile.last_name}".strip() or (profile.username or "")
            phone = phone or profile.phone
        email = email or user.email
    if not (email or phone):
        raise HTTPException(422, "Give an email address or phone number so the supplier can reply.")
    if len(body.message.strip()) < 5:
        raise HTTPException(422, "Write a short message for the supplier.")
    enquiry = SupplierEnquiry(supplier_id=supplier.id, product_id=product.id if product else None,
                              customer_id=user.id if user else None, name=name, email=email, phone=phone,
                              quantity=body.quantity.strip(), message=body.message.strip())
    db.add(enquiry)
    db.commit()
    return enquiry


def my_enquiries(db: Session, user) -> list[dict]:
    rows = list(db.scalars(select(SupplierEnquiry).where(SupplierEnquiry.customer_id == user.id)
                           .order_by(SupplierEnquiry.id.desc())))
    return [enquiry_out(e, db.get(Supplier, e.supplier_id), db.get(Product, e.product_id) if e.product_id else None)
            for e in rows]


def supplier_enquiries(db: Session, user) -> list[dict]:
    supplier = owned_supplier(db, user)
    rows = list(db.scalars(select(SupplierEnquiry).where(SupplierEnquiry.supplier_id == supplier.id)
                           .order_by(SupplierEnquiry.id.desc())))
    return [enquiry_out(e, supplier, db.get(Product, e.product_id) if e.product_id else None) for e in rows]


def _enquiry(db: Session, enquiry_id: int) -> SupplierEnquiry:
    enquiry = db.get(SupplierEnquiry, enquiry_id)
    if not enquiry:
        raise HTTPException(404, "Enquiry not found.")
    return enquiry


def reply_enquiry(db: Session, user, enquiry_id: int, reply: str) -> SupplierEnquiry:
    supplier = owned_supplier(db, user)
    enquiry = _enquiry(db, enquiry_id)
    if enquiry.supplier_id != supplier.id:
        raise HTTPException(403, "This enquiry belongs to another supplier.")
    if enquiry.status == "closed":
        raise HTTPException(409, "This enquiry is closed.")
    enquiry.reply = reply.strip()
    enquiry.replied_at = now()
    enquiry.status = "replied"
    db.commit()
    return enquiry


def close_enquiry(db: Session, user, enquiry_id: int) -> SupplierEnquiry:
    enquiry = _enquiry(db, enquiry_id)
    supplier = db.get(Supplier, enquiry.supplier_id)
    is_customer = enquiry.customer_id == user.id
    is_supplier = bool(supplier and supplier.owner_user_id == user.id)
    if not (is_customer or is_supplier or user.role == "administrator"):
        raise HTTPException(404, "Enquiry not found.")
    enquiry.status = "closed"
    db.commit()
    return enquiry


# ---------------------------------------------------------------- completed quotation and genuine ratings
def complete_response(db: Session, user, request_id: int, response_id: int) -> QuotationResponse:
    request = db.get(QuotationRequest, request_id)
    response = db.get(QuotationResponse, response_id)
    if not request or not response or response.request_id != request_id:
        raise HTTPException(404, "Quotation offer not found.")
    supplier = db.get(Supplier, response.supplier_id)
    is_customer = request.customer_id == user.id
    is_supplier = bool(supplier and supplier.owner_user_id == user.id)
    if not (is_customer or is_supplier or user.role == "administrator"):
        raise HTTPException(404, "Quotation offer not found.")
    if request.selected_response_id != response.id or response.status not in ("selected", "completed"):
        raise HTTPException(409, "Only the selected offer can be marked completed.")
    response.status = "completed"
    if response.completed_at is None:
        response.completed_at = now()
    request.status = "closed"
    db.commit()
    return response


def add_review(db: Session, user, request_id: int, response_id: int, rating: int, comment: str = ""):
    """Only the customer of a completed, selected transaction can review the supplier, once."""
    request = db.get(QuotationRequest, request_id)
    response = db.get(QuotationResponse, response_id)
    if not request or not response or response.request_id != request_id or request.customer_id != user.id:
        raise HTTPException(404, "Completed quotation not found.")
    if response.status != "completed":
        raise HTTPException(409, "You can review a supplier only after the selected order is marked completed.")
    existing = db.scalar(select(SupplierReview).where(SupplierReview.quotation_response_id == response.id))
    if existing:
        raise HTTPException(409, "You already reviewed this completed order.")
    review = SupplierReview(supplier_id=response.supplier_id, customer_id=user.id,
                            quotation_response_id=response.id, rating=rating, comment=comment.strip())
    db.add(review)
    db.commit()
    return review


def supplier_rating(db: Session, supplier_id: int) -> dict:
    reviews = list(db.scalars(select(SupplierReview).where(SupplierReview.supplier_id == supplier_id)))
    if not reviews:
        return {"average": None, "count": 0,
                "note": "No completed-transaction reviews yet. A rating is shown only from genuine completed orders."}
    average = round(sum(r.rating for r in reviews) / len(reviews), 2)
    return {"average": average, "count": len(reviews),
            "note": "Average of reviews from customers with a completed selected quotation."}


def supplier_reviews(db: Session, supplier_id: int) -> dict:
    reviews = list(db.scalars(select(SupplierReview).where(SupplierReview.supplier_id == supplier_id)
                              .order_by(SupplierReview.id.desc())))
    return {
        "supplier_id": supplier_id,
        "rating": supplier_rating(db, supplier_id),
        "reviews": [{"rating": r.rating, "comment": r.comment,
                     "created_at": iso(r.created_at)} for r in reviews],
        "note": "Reviews come only from customers whose selected quotation offer was marked completed. Customer identity is not shown.",
    }

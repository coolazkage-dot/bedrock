"""Supplier quotation requests. Only real supplier submissions are stored; nothing is created automatically."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..towns import TOWN_FACTORS
from .models import (Product, QuotationItem, QuotationRequest, QuotationResponse,
                     Supplier, now)
from .pricing import add_amounts, iso
from .suppliers import owned_supplier


def request_items(db: Session, request_id: int):
    items = list(db.scalars(select(QuotationItem).where(QuotationItem.request_id == request_id)))
    out = []
    for item in items:
        product = db.get(Product, item.product_id)
        supplier = db.get(Supplier, product.supplier_id) if product else None
        if product and product.unit != item.unit:
            raise HTTPException(422, "Quotation item unit no longer matches the product.")
        out.append({
            "id": item.id, "product_id": item.product_id, "product_name": product.name if product else "",
            "brand": product.brand if product else "", "quantity": item.quantity, "unit": item.unit,
            "note": item.note, "supplier_id": product.supplier_id if product else None,
            "supplier_name": supplier.business_name if supplier else "",
            "listed_price": product.price if product else None, "currency": product.currency if product else "USD",
            "listed_price_display": ("Price unavailable" if not product or product.price is None
                                     else f"{product.currency} {product.price:,.2f} per {product.unit}"),
        })
    return out


def response_out(db: Session, response: QuotationResponse):
    from .engagement import supplier_rating
    supplier = db.get(Supplier, response.supplier_id)
    return {
        "id": response.id, "supplier_id": response.supplier_id,
        "supplier": {"id": supplier.id, "business_name": supplier.business_name, "town": supplier.town,
                     "verification_status": supplier.verification_status, "contact_email": supplier.contact_email,
                     "contact_phone": supplier.contact_phone, "whatsapp": supplier.whatsapp,
                     "website": supplier.website,
                     "rating": supplier_rating(db, supplier.id)} if supplier else None,
        "total_amount": response.total_amount, "currency": response.currency,
        "delivery_cost": response.delivery_cost,
        "delivery_cost_display": ("Not stated" if response.delivery_cost is None
                                  else f"{response.currency} {response.delivery_cost:,.2f}"),
        "lead_time_days": response.lead_time_days, "valid_until": response.valid_until,
        "notes": response.notes, "status": response.status, "created_at": iso(response.created_at),
        "completed_at": iso(response.completed_at),
    }


def request_out(db: Session, request: QuotationRequest, include_responses: bool = False, supplier_id: int = None):
    items = request_items(db, request.id)
    if supplier_id is not None:
        # A supplier sees the lines that belong to them and never the customer's identity.
        items = [i for i in items if i["supplier_id"] == supplier_id]
    out = {
        "id": request.id, "title": request.title, "project_id": request.project_id,
        "delivery_town": request.delivery_town, "delivery_location": request.delivery_location,
        "notes": request.notes, "needed_by": request.needed_by, "status": request.status,
        "selected_response_id": request.selected_response_id,
        "created_at": iso(request.created_at), "items": items,
    }
    if include_responses:
        responses = [response_out(db, r) for r in db.scalars(
            select(QuotationResponse).where(QuotationResponse.request_id == request.id)
            .order_by(QuotationResponse.total_amount))]
        out["responses"] = responses
        out["response_count"] = len(responses)
        out["offer_comparison"] = add_amounts(
            [{"amount": r["total_amount"], "currency": r["currency"]} for r in responses])
        out["offer_note"] = ("Offers in different currencies are shown separately unless a stored conversion rate exists. "
                             "A lower price is not automatically the best offer: check delivery, lead time and the supplier's terms.")
    return out


def create_request(db: Session, user, body, project=None) -> QuotationRequest:
    if body.delivery_town not in TOWN_FACTORS:
        raise HTTPException(422, f"Unknown delivery town. Choose one of: {', '.join(TOWN_FACTORS)}.")
    products = []
    for item in body.items:
        product = db.get(Product, item.product_id)
        if not product:
            raise HTTPException(404, f"Product {item.product_id} not found.")
        products.append(product)
    request = QuotationRequest(customer_id=user.id, project_id=project.id if project else None,
                               title=body.title, delivery_town=body.delivery_town,
                               delivery_location=body.delivery_location, notes=body.notes,
                               needed_by=body.needed_by)
    db.add(request)
    db.flush()
    for item, product in zip(body.items, products):
        db.add(QuotationItem(request_id=request.id, product_id=product.id, quantity=item.quantity,
                             unit=product.unit, note=item.note))
    db.commit()
    return request


def supplier_requests(db: Session, user):
    supplier = owned_supplier(db, user)
    requests = list(db.scalars(select(QuotationRequest).order_by(QuotationRequest.id.desc())))
    out = []
    for request in requests:
        items = request_items(db, request.id)
        if any(i["supplier_id"] == supplier.id for i in items):
            view = request_out(db, request, include_responses=False, supplier_id=supplier.id)
            existing = db.scalar(select(QuotationResponse).where(
                QuotationResponse.request_id == request.id, QuotationResponse.supplier_id == supplier.id))
            view["my_response_id"] = existing.id if existing else None
            if existing:
                view["my_response"] = response_out(db, existing)
            out.append(view)
    return out


def submit_response(db: Session, user, request_id: int, body):
    supplier = owned_supplier(db, user)
    request = db.get(QuotationRequest, request_id)
    if not request:
        raise HTTPException(404, "Quotation request not found.")
    if request.status != "open":
        raise HTTPException(409, "This quotation request is closed.")
    items = request_items(db, request_id)
    if not any(i["supplier_id"] == supplier.id for i in items):
        raise HTTPException(403, "This request does not include any of your products.")
    existing = db.scalar(select(QuotationResponse).where(
        QuotationResponse.request_id == request_id, QuotationResponse.supplier_id == supplier.id))
    if existing:
        raise HTTPException(409, "You already submitted an offer for this request.")
    response = QuotationResponse(request_id=request_id, supplier_id=supplier.id,
                                 submitted_by_user_id=user.id, **body.model_dump())
    db.add(response)
    db.commit()
    return response


def select_response(db: Session, user, request_id: int, response_id: int):
    request = db.get(QuotationRequest, request_id)
    if not request or request.customer_id != user.id:
        raise HTTPException(404, "Quotation request not found.")
    if request.status != "open":
        raise HTTPException(409, "This request is already closed.")
    chosen = db.get(QuotationResponse, response_id)
    if not chosen or chosen.request_id != request_id:
        raise HTTPException(404, "Supplier offer not found.")
    for response in db.scalars(select(QuotationResponse).where(QuotationResponse.request_id == request_id)):
        response.status = "selected" if response.id == chosen.id else "declined"
    request.status = "selected"
    request.selected_response_id = chosen.id
    db.commit()
    return request

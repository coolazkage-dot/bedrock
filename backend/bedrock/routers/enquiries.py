"""Quotation requests: customers send them, professionals answer without seeing who asked."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Enquiry, ProRole, Quote, User
from ..roles import PRO_CATS
from ..schemas import EnquiryIn, QuoteIn
from ..security import categories_of, require_workspace

router = APIRouter(tags=["enquiries"])


def enquiry_out(enquiry):
    return {"id": enquiry.id, "category": enquiry.category,
            "kind": enquiry.kind, "message": enquiry.message}


def enquiries_visible_to(db, user):
    """Sent directly to this professional, or open to everyone in a category they hold."""
    categories = categories_of(db, user)
    return [e for e in db.scalars(select(Enquiry))
            if e.to_user_id == user.id or (e.to_user_id is None and e.category in categories)]


# ---- customer side
@router.post("/enquiries", status_code=201)
def new_enquiry(body: EnquiryIn, user: User = Depends(require_workspace("customer")),
                db: Session = Depends(get_db)):
    if body.category not in PRO_CATS:
        raise HTTPException(422, "Unknown professional category.")
    if body.to_user_id and db.get(ProRole, (body.to_user_id, body.category)) is None:
        raise HTTPException(422, "That professional does not offer this category.")
    enquiry = Enquiry(customer_id=user.id, **body.model_dump())
    db.add(enquiry)
    db.commit()
    return {"id": enquiry.id}


@router.get("/enquiries/mine")
def my_enquiries(user: User = Depends(require_workspace("customer")), db: Session = Depends(get_db)):
    return [enquiry_out(e) for e in db.scalars(select(Enquiry).where(Enquiry.customer_id == user.id))]


@router.get("/enquiries/{enquiry_id}/quotes")
def see_quotes(enquiry_id: int, user: User = Depends(require_workspace("customer")),
               db: Session = Depends(get_db)):
    enquiry = db.get(Enquiry, enquiry_id)
    if not enquiry or enquiry.customer_id != user.id:
        raise HTTPException(404, "Enquiry not found.")
    result = []
    for quote in db.scalars(select(Quote).where(Quote.enquiry_id == enquiry_id)):
        pro_role = db.get(ProRole, (quote.pro_id, enquiry.category))
        steps = [x for x in (pro_role.verified.split(",") if pro_role else []) if x]
        result.append({
            "id": quote.id, "professional_id": quote.pro_id,
            "amount_usd": quote.amount_usd, "note": quote.note,
            "verification": ["registered account"] + steps,
        })
    return result


# ---- professional side
@router.get("/pro/enquiries")
def pro_enquiries(user: User = Depends(require_workspace("professional")),
                  db: Session = Depends(get_db)):
    # No customer identity or contact details are ever returned here.
    return [enquiry_out(e) for e in enquiries_visible_to(db, user)]


@router.post("/pro/enquiries/{enquiry_id}/quote", status_code=201)
def send_quote(enquiry_id: int, body: QuoteIn,
               user: User = Depends(require_workspace("professional")),
               db: Session = Depends(get_db)):
    if enquiry_id not in [e.id for e in enquiries_visible_to(db, user)]:
        raise HTTPException(404, "Enquiry not found.")
    quote = Quote(enquiry_id=enquiry_id, pro_id=user.id, **body.model_dump())
    db.add(quote)
    db.commit()
    return {"id": quote.id}

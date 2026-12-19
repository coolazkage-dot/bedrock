"""API routes for BEDROCK AI: project-aware answers, conversations, provider status and context."""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..security import current_user, optional_user
from . import context as context_builder, providers, service
from .schemas import AskAiIn

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/ask")
def ask(body: AskAiIn, user: Optional[User] = Depends(optional_user), db: Session = Depends(get_db)):
    """Ask BEDROCK AI. Signed-in users get saved conversation history and optional project context."""
    return service.ask(db, user, body.question, project_id=body.project_id, listing_id=body.listing_id,
                       conversation_id=body.conversation_id, town=body.town, max_price=body.max_price,
                       allow_external_processing=body.allow_external_processing)


@router.get("/providers")
def ai_providers():
    """Show which AI providers are configured. Never returns API keys."""
    return providers.describe()


@router.get("/context")
def ai_context(project_id: Optional[int] = None, listing_id: Optional[int] = None,
               user: Optional[User] = Depends(optional_user), db: Session = Depends(get_db)):
    """The exact context snapshot BEDROCK AI would use for these ids (access-checked)."""
    return context_builder.build_context(db, user, project_id=project_id, listing_id=listing_id)


@router.get("/conversations")
def conversations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return service.list_conversations(db, user)


@router.get("/conversations/{conversation_id}")
def conversation(conversation_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return service.get_conversation(db, user, conversation_id)


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: int, user: User = Depends(current_user),
                        db: Session = Depends(get_db)):
    return service.delete_conversation(db, user, conversation_id)

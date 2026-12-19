"""Request bodies for BEDROCK AI."""
from typing import Optional

from pydantic import BaseModel, Field


class AskAiIn(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    project_id: Optional[int] = None
    listing_id: Optional[int] = None
    conversation_id: Optional[int] = None
    town: Optional[str] = None
    max_price: Optional[float] = Field(default=None, gt=0)
    allow_external_processing: bool = Field(default=False, description="Explicitly allow the question and selected project/listing context to be sent to the configured AI provider.")

"""Request bodies for saved designs and the brief reader."""
from typing import Optional

from pydantic import BaseModel, Field


class BriefIn(BaseModel):
    text: str = Field(min_length=3, max_length=4000)


class DesignIn(BaseModel):
    name: str = Field(min_length=1, max_length=140)
    project_id: Optional[int] = None
    concept_id: str = Field(default="A", max_length=20)
    concept_name: str = Field(default="", max_length=120)
    style: str = Field(default="contemporary", max_length=40)
    roof: str = Field(default="gable", max_length=20)
    brief: dict = Field(default_factory=dict)
    layout: dict = Field(default_factory=dict)
    notes: str = Field(default="", max_length=2000)


class DesignUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=140)
    project_id: Optional[int] = None
    style: Optional[str] = Field(default=None, max_length=40)
    roof: Optional[str] = Field(default=None, max_length=20)
    brief: Optional[dict] = None
    layout: Optional[dict] = None
    notes: Optional[str] = Field(default=None, max_length=2000)
    revision_note: str = Field(default="", max_length=300)


class RevisionIn(BaseModel):
    note: str = Field(default="", max_length=300)

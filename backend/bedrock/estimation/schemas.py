"""Request bodies for the preliminary estimation engine."""
from typing import Literal, Optional

from pydantic import BaseModel, Field


class EstimateRequest(BaseModel):
    name: str = Field(default="Preliminary estimate", max_length=140)
    project_id: Optional[int] = None
    save: bool = False
    town: str = "Harare"
    floor_area_m2: float = Field(gt=0, le=5000)
    bedrooms: int = Field(default=3, ge=1, le=12)
    bathrooms: int = Field(default=2, ge=1, le=10)
    quality: Literal["basic", "standard", "premium"] = "standard"
    roof_type: Literal["flat", "mono", "gable", "hip"] = "gable"
    roof_material: Literal["metal_sheets", "concrete_tiles", "clay_tiles"] = "metal_sheets"
    walls: Literal["bricks", "blocks"] = "bricks"
    pool: bool = False
    solar: bool = False
    garage: int = Field(default=0, ge=0, le=3)
    target_currency: Optional[Literal["USD", "ZWG"]] = None
    budget: Optional[float] = Field(default=None, gt=0, le=1e10)
    budget_currency: Literal["USD", "ZWG"] = "USD"
    use_supply_prices: bool = True
    # User-editable assumptions (overrides). Defaults are documented in engine.ASSUMPTIONS.
    include_labour: bool = True
    include_equipment: bool = True
    include_transport: bool = True
    include_professional_fees: bool = True
    contingency_pct: float = Field(default=10, ge=0, le=30)
    labour_rate_per_m2: Optional[float] = Field(default=None, ge=0, le=1000)
    transport_cost: Optional[float] = Field(default=None, ge=0, le=1e8)
    transport_pct: float = Field(default=3, ge=0, le=25)
    equipment_pct: float = Field(default=4, ge=0, le=25)
    professional_fee_pct: float = Field(default=8, ge=0, le=25)
    waste_pct: Optional[float] = Field(default=None, ge=0, le=30)


class ScenarioRequest(EstimateRequest):
    qualities: list[Literal["basic", "standard", "premium"]] = Field(default_factory=lambda: ["basic", "standard", "premium"])

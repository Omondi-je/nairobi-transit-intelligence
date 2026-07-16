"""
Route definition, segment, and preference models.
"""

from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


class PreferenceEnum(str, Enum):
    fastest = "fastest"
    cheapest = "cheapest"
    balanced = "balanced"
    least_transfers = "least_transfers"


class ModeEnum(str, Enum):
    matatu = "matatu"
    boda_boda = "boda_boda"
    walking = "walking"
    mixed = "mixed"


class RouteSegment(BaseModel):
    """Single leg of a journey."""
    
    segment_id: str = Field(..., description="Unique segment identifier")
    mode: ModeEnum
    origin_stage: Optional[str] = Field(default=None, description="Matatu stage name if applicable")
    destination_stage: Optional[str] = Field(default=None)
    distance_meters: float = Field(..., ge=0)
    estimated_duration_minutes: float = Field(..., ge=0)
    fare_kes: Optional[float] = Field(default=None, ge=0)
    traffic_multiplier: float = Field(default=1.0, ge=0.5, le=5.0)
    geometry: Optional[dict] = Field(default=None, description="GeoJSON LineString")
    data_freshness: str = Field(default="unknown", description="Age of data in hours or 'unknown'")


class RankedRoute(BaseModel):
    """Complete route option with scoring."""
    
    route_id: str = Field(..., description="Unique route identifier")
    rank: int = Field(..., ge=1, le=10)
    preference: PreferenceEnum
    total_duration_minutes: float = Field(..., ge=0)
    total_fare_kes: Optional[float] = Field(default=None, ge=0)
    total_distance_meters: float = Field(..., ge=0)
    transfer_count: int = Field(..., ge=0)
    segments: List[RouteSegment]
    pareto_score: Optional[float] = Field(default=None, ge=0, le=1.0)
    confidence: float = Field(..., ge=0, le=1.0)
    uncertainty_band: dict = Field(default_factory=dict, description="Monte Carlo bounds")
    geometry: Optional[dict] = Field(default=None, description="GeoJSON MultiLineString")
    recovery_notes: Optional[str] = Field(default=None, description="Notes if fallback used")


class RouteRequest(BaseModel):
    """Incoming route query from user."""
    
    origin: str = Field(..., description="Free text or 'lat,lon'")
    destination: str = Field(..., description="Free text or 'lat,lon'")
    preference: PreferenceEnum = Field(default=PreferenceEnum.balanced)
    time_of_day: datetime = Field(default_factory=datetime.now)
    budget_kes: Optional[float] = Field(default=None, ge=0)
    
    @field_validator("budget_kes")
    @classmethod
    def validate_budget_realistic(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v < 10:
            raise ValueError("Budget must be at least 10 KES")
        return v


class RouteResponse(BaseModel):
    """Full system response for route query."""
    
    query: RouteRequest
    resolved_origin: dict
    resolved_destination: dict
    routes: List[RankedRoute]
    data_quality_warnings: List[str] = Field(default_factory=list)
    algorithm_metadata: dict = Field(default_factory=dict)
    validation_passed: bool = Field(default=True)
    recovery_actions: List[str] = Field(default_factory=list)

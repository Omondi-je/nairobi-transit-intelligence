"""
Geocoding and coordinate resolution models.
"""

from typing import Optional
from pydantic import BaseModel, Field, field_validator


class LocationQuery(BaseModel):
    """User-provided location — can be coordinates or free text."""
    
    raw_input: str = Field(..., description="User's original text or 'lat,lon' string")
    query_type: str = Field(default="auto", pattern="^(auto|coordinates|landmark)$")
    
    @field_validator("raw_input")
    @classmethod
    def validate_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Location input cannot be empty")
        return v.strip()


class ResolvedLocation(BaseModel):
    """System-resolved geographic point with confidence."""
    
    latitude: float = Field(..., ge=-1.5, le=1.5, description="Nairobi latitude bounds")
    longitude: float = Field(..., ge=36.5, le=37.5, description="Nairobi longitude bounds")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Geocoding confidence score")
    source: str = Field(..., description="Source of resolution: osm, landmark_db, fallback")
    matched_name: Optional[str] = Field(default=None, description="Resolved landmark name if applicable")
    ambiguity_flag: bool = Field(default=False, description="True if multiple candidates found")
    candidate_count: int = Field(default=1, ge=1, description="Number of candidates considered")
    
    @field_validator("confidence")
    @classmethod
    def validate_confidence_threshold(cls, v: float) -> float:
        if v < 0.5:
            raise ValueError(f"Location confidence {v} below minimum threshold 0.5")
        return v


class GeocodingResult(BaseModel):
    """Complete geocoding response for origin and destination."""
    
    origin: ResolvedLocation
    destination: ResolvedLocation
    query_metadata: dict = Field(default_factory=dict)

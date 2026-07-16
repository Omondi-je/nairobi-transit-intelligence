"""
Validation results, error traces, and recovery behavior models.
"""

from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field


class ValidationStatus(str, Enum):
    passed = "passed"
    failed = "failed"
    recovered = "recovered"
    fatal = "fatal"


class ConstraintFailure(BaseModel):
    """Single constraint that blocked completion."""
    
    constraint_name: str
    constraint_value: str
    failure_reason: str
    recovery_attempted: str
    recovery_result: str
    remaining_limitation: Optional[str] = None


class ValidationReport(BaseModel):
    """Complete validation outcome."""
    
    status: ValidationStatus
    origin_confidence: float = Field(..., ge=0, le=1)
    destination_confidence: float = Field(..., ge=0, le=1)
    geojson_valid: bool
    time_consistent: bool
    fare_consistent: bool
    pareto_correct: bool
    budget_compliant: bool
    route_exists: bool
    failures: List[ConstraintFailure] = Field(default_factory=list)
    fallback_used: bool = Field(default=False)
    fallback_algorithm: Optional[str] = None


class ErrorTrace(BaseModel):
    """Structured error for API responses."""
    
    error_type: str
    error_message: str
    failed_constraint: Optional[str] = None
    why_failed: Optional[str] = None
    recovery_attempted: Optional[str] = None
    remaining_limitation: Optional[str] = None
    suggested_action: Optional[str] = None

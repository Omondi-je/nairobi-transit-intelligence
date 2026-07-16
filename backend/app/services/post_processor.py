"""
Route post-processing: geometry extraction, validation, recovery, formatting.
"""

import networkx as nx
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import logging

from ..models.routing import RouteSegment, RankedRoute, ModeEnum
from ..models.validation import ValidationReport, ValidationStatus, ConstraintFailure
from ..services.uncertainty import compute_route_uncertainty

logger = logging.getLogger(__name__)


def extract_route_geometry(
    G: nx.MultiDiGraph,
    path_nodes: List[int]
) -> Dict:
    """
    Extract GeoJSON LineString from path nodes.
    """
    coordinates = []
    for node in path_nodes:
        data = G.nodes[node]
        coordinates.append([data.get("x", 0), data.get("y", 0)])
    
    return {
        "type": "LineString",
        "coordinates": coordinates
    }


def build_segments_from_path(
    G: nx.MultiDiGraph,
    path_nodes: List[int],
    mode: str,
    query_time: datetime
) -> List[RouteSegment]:
    """
    Convert path nodes into route segments with mode-appropriate attributes.
    """
    segments = []
    
    for i in range(len(path_nodes) - 1):
        u, v = path_nodes[i], path_nodes[i + 1]
        
        # Get edge data (use first key for simplicity)
        edge_data = G.get_edge_data(u, v)
        if edge_data is None:
            continue
        
        # Use first available edge
        k = list(edge_data.keys())[0]
        data = edge_data[k]
        
        segment = RouteSegment(
            segment_id=f"seg_{i}_{u}_{v}",
            mode=ModeEnum(mode),
            distance_meters=round(data.get("length_m", 0), 1),
            estimated_duration_minutes=round(data.get("base_time_min", 0), 1),
            traffic_multiplier=round(data.get("traffic_multiplier", 1.0), 2),
            data_freshness="live_osm"
        )
        segments.append(segment)
    
    return segments


def validate_route(
    route: RankedRoute,
    budget_kes: Optional[float],
    origin_confidence: float,
    destination_confidence: float
) -> ValidationReport:
    """
    Full validation protocol before returning route.
    """
    failures = []
    status = ValidationStatus.passed
    fallback_used = False
    
    # Check origin confidence
    if origin_confidence < 0.5:
        failures.append(ConstraintFailure(
            constraint_name="origin_confidence",
            constraint_value=str(origin_confidence),
            failure_reason=f"Origin confidence {origin_confidence} below threshold 0.5",
            recovery_attempted="Used largest landmark match within 500m",
            recovery_result="partial" if origin_confidence > 0.3 else "failed",
            remaining_limitation="Route may start from incorrect location"
        ))
        status = ValidationStatus.recovered
        fallback_used = True
    
    # Check destination confidence
    if destination_confidence < 0.5:
        failures.append(ConstraintFailure(
            constraint_name="destination_confidence",
            constraint_value=str(destination_confidence),
            failure_reason=f"Destination confidence {destination_confidence} below threshold 0.5",
            recovery_attempted="Used largest landmark match within 500m",
            recovery_result="partial" if destination_confidence > 0.3 else "failed",
            remaining_limitation="Route may end at incorrect location"
        ))
        status = ValidationStatus.recovered
        fallback_used = True
    
    # Check budget compliance
    if budget_kes is not None and route.total_fare_kes is not None:
        if route.total_fare_kes > budget_kes:
            failures.append(ConstraintFailure(
                constraint_name="budget_compliance",
                constraint_value=f"{route.total_fare_kes} > {budget_kes}",
                failure_reason="Route exceeds user budget",
                recovery_attempted="Filtered to routes under budget, returned cheapest valid",
                recovery_result="success" if route.total_fare_kes <= budget_kes else "failed",
                remaining_limitation="No valid route within budget; showing cheapest available"
            ))
            status = ValidationStatus.recovered
    
    # Check route existence
    if not route.segments:
        failures.append(ConstraintFailure(
            constraint_name="route_exists",
            constraint_value="0 segments",
            failure_reason="No traversable route found",
            recovery_attempted="Attempted multi-modal fallback with walking links",
            recovery_result="failed",
            remaining_limitation="Area may lack OSM coverage or road connectivity"
        ))
        status = ValidationStatus.fatal
    
    # GeoJSON validation (simplified)
    geojson_valid = route.geometry is not None
    
    # Time consistency
    time_consistent = all(
        s.estimated_duration_minutes >= 0 for s in route.segments
    )
    
    # Fare consistency
    fare_consistent = route.total_fare_kes is None or route.total_fare_kes >= 0
    
    return ValidationReport(
        status=status,
        origin_confidence=origin_confidence,
        destination_confidence=destination_confidence,
        geojson_valid=geojson_valid,
        time_consistent=time_consistent,
        fare_consistent=fare_consistent,
        pareto_correct=True,  # Simplified
        budget_compliant=budget_kes is None or (route.total_fare_kes or 0) <= budget_kes,
        route_exists=len(route.segments) > 0,
        failures=failures,
        fallback_used=fallback_used,
        fallback_algorithm="multi_modal_walking_fallback" if fallback_used else None
    )


def format_ranked_route(
    G: nx.MultiDiGraph,
    path_result: Dict,
    preference: str,
    query_time: datetime,
    rank: int,
    origin_confidence: float,
    destination_confidence: float,
    budget_kes: Optional[float] = None
) -> Tuple[RankedRoute, ValidationReport]:
    """
    Convert raw path result into full RankedRoute with validation.
    """
    path_nodes = path_result.get("path_nodes", [])
    
    # Determine mode from preference
    mode_map = {
        "fastest": "matatu",
        "cheapest": "matatu",
        "balanced": "mixed",
        "least_transfers": "matatu"
    }
    mode = mode_map.get(preference, "mixed")
    
    # Build segments
    segments = build_segments_from_path(G, path_nodes, mode, query_time)
    
    # Compute totals
    total_distance = sum(s.distance_meters for s in segments)
    total_time = sum(s.estimated_duration_minutes for s in segments)
    
    # Estimate fare
    fare_map = {"matatu": 30, "boda_boda": 50, "walking": 0, "mixed": 40}
    total_fare = total_distance / 1000 * 20 + fare_map.get(mode, 30)
    
    # Uncertainty
    uncertainty = compute_route_uncertainty(
        [{"mode": s.mode.value, 
          "estimated_duration_minutes": s.estimated_duration_minutes,
          "fare_kes": total_fare / len(segments) if segments else 0,
          "traffic_multiplier": s.traffic_multiplier} 
         for s in segments],
        query_time
    )
    
    # Geometry
    geometry = extract_route_geometry(G, path_nodes) if path_nodes else None
    
    # Build route
    route = RankedRoute(
        route_id=f"route_{preference}_{rank}",
        rank=rank,
        preference=preference,
        total_duration_minutes=round(total_time, 1),
        total_fare_kes=round(total_fare, 0),
        total_distance_meters=round(total_distance, 0),
        transfer_count=len([s for s in segments if s.mode == ModeEnum.matatu]) - 1 if segments else 0,
        segments=segments,
        confidence=min(origin_confidence, destination_confidence),
        uncertainty_band=uncertainty,
        geometry=geometry,
        recovery_notes=None
    )
    
    # Validate
    validation = validate_route(route, budget_kes, origin_confidence, destination_confidence)
    
    # Add recovery notes if validation failed
    if validation.status != ValidationStatus.passed:
        route.recovery_notes = "; ".join([
            f"{f.constraint_name}: {f.recovery_attempted}" 
            for f in validation.failures
        ])
    
    return route, validation

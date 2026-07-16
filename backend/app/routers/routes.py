"""
Route optimization API endpoints.
"""

from fastapi import APIRouter, HTTPException, status
from typing import Optional
from datetime import datetime

from ..models.routing import RouteRequest, RouteResponse, PreferenceEnum
from ..models.geocoding import GeocodingResult
from ..models.validation import ValidationReport, ValidationStatus
from ..services.geocoding import geocode_pair
from ..services.pathfinding import (
    find_fastest_route,
    find_cheapest_route,
    find_least_transfers_route,
    find_balanced_routes
)
from ..services.post_processor import format_ranked_route
from ..utils.graph_builder import extract_road_network

import networkx as nx
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/routes", tags=["route-optimization"])


@router.post("/optimize", response_model=RouteResponse)
async def optimize_route(request: RouteRequest):
    """
    Main route optimization endpoint.
    
    Returns ranked routes with uncertainty, validation, and recovery.
    """
    logger.info(f"Route request: {request.origin} -> {request.destination}, preference={request.preference}")
    
    # Phase 1: Geocoding
    try:
        geocoded = geocode_pair(request.origin, request.destination)
    except Exception as e:
        logger.error(f"Geocoding failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "geocoding_failed",
                "message": str(e),
                "recovery": "Try coordinates in 'lat,lon' format"
            }
        )
    
    # Phase 2: Graph construction
    try:
        # Use midpoint for buffer center
        mid_lat = (geocoded.origin.latitude + geocoded.destination.latitude) / 2
        mid_lon = (geocoded.origin.longitude + geocoded.destination.longitude) / 2
        
        G = extract_road_network(
            (mid_lat, mid_lon),
            buffer_km=8.0  # Generous buffer for cross-city routes
        )
    except Exception as e:
        logger.error(f"Graph construction failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "graph_construction_failed",
                "message": "Unable to load road network data",
                "recovery": "OSM data may be unavailable; retry in 30 seconds"
            }
        )
    
    # Phase 3: Pathfinding based on preference
    origin_point = (geocoded.origin.latitude, geocoded.origin.longitude)
    dest_point = (geocoded.destination.latitude, geocoded.destination.longitude)
    
    raw_routes = []
    preference = request.preference.value
    
    try:
        if preference == "fastest":
            result = find_fastest_route(G, origin_point, dest_point, request.time_of_day)
            if "error" not in result:
                raw_routes.append(result)
        
        elif preference == "cheapest":
            result = find_cheapest_route(G, origin_point, dest_point, request.time_of_day)
            if "error" not in result:
                raw_routes.append(result)
        
        elif preference == "least_transfers":
            result = find_least_transfers_route(G, origin_point, dest_point, request.time_of_day)
            if "error" not in result:
                raw_routes.append(result)
        
        elif preference == "balanced":
            results = find_balanced_routes(G, origin_point, dest_point, request.time_of_day, num_routes=3)
            raw_routes.extend([r for r in results if "error" not in r])
        
    except Exception as e:
        logger.error(f"Pathfinding failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "pathfinding_failed",
                "message": str(e),
                "recovery": "Try a different preference or time of day"
            }
        )
    
    # Phase 4: Post-processing and validation
    ranked_routes = []
    validations = []
    data_warnings = []
    
    if not raw_routes:
        data_warnings.append("No direct route found; results may require multi-modal fallback")
        # Attempt recovery: simple straight-line with warning
        raw_routes.append({
            "path_nodes": [],
            "total_weight": 0,
            "algorithm": "fallback",
            "preference": preference
        })
    
    for i, raw in enumerate(raw_routes):
        try:
            route, validation = format_ranked_route(
                G, raw, preference, request.time_of_day,
                rank=i + 1,
                origin_confidence=geocoded.origin.confidence,
                destination_confidence=geocoded.destination.confidence,
                budget_kes=request.budget_kes
            )
            ranked_routes.append(route)
            validations.append(validation)
            
            if validation.status != ValidationStatus.passed:
                data_warnings.append(f"Route {i+1}: {validation.status.value} — check recovery notes")
                
        except Exception as e:
            logger.error(f"Post-processing failed for route {i}: {e}")
            data_warnings.append(f"Route {i+1} post-processing failed: {str(e)}")
    
    # Sort by rank
    ranked_routes.sort(key=lambda r: r.rank)
    
    # Build response
    recovery_actions = []
    for v in validations:
        recovery_actions.extend([
            f"{f.constraint_name}: {f.recovery_attempted}" 
            for f in v.failures
        ])
    
    return RouteResponse(
        query=request,
        resolved_origin=geocoded.origin.model_dump(),
        resolved_destination=geocoded.destination.model_dump(),
        routes=ranked_routes,
        data_quality_warnings=data_warnings,
        algorithm_metadata={
            "graph_nodes": G.number_of_nodes(),
            "graph_edges": G.number_of_edges(),
            "preference": preference,
            "routes_found": len(ranked_routes),
            "validations": [v.status.value for v in validations]
        },
        validation_passed=all(v.status != ValidationStatus.fatal for v in validations),
        recovery_actions=list(set(recovery_actions))
    )


@router.get("/health")
async def health_check():
    """Service health check."""
    return {"status": "healthy", "service": "route-optimization"}

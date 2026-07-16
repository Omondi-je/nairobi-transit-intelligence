"""
Geocoding service: resolve free-text landmarks or coordinates to lat/lon.
"""

from typing import Tuple, Optional
import logging
import re

from ..models.geocoding import LocationQuery, ResolvedLocation, GeocodingResult

logger = logging.getLogger(__name__)

# Known Nairobi landmarks (mock database for MVP)
LANDMARK_DB = {
    "rongai": (-1.3961, 36.7373),
    "kicc": (-1.2887, 36.8233),
    "cbd": (-1.2864, 36.8172),
    "westlands": (-1.2684, 36.8110),
    "eastleigh": (-1.2712, 36.8463),
    "ngong road": (-1.3000, 36.7800),
    "thika road": (-1.2100, 36.8900),
    "mombasa road": (-1.3300, 36.8600),
    "jomo kenyatta airport": (-1.3192, 36.9278),
    "jkia": (-1.3192, 36.9278),
    "karen": (-1.3350, 36.7100),
    "lavington": (-1.2800, 36.7600),
    "kilimani": (-1.2900, 36.7900),
    "parklands": (-1.2600, 36.8200),
    "kasarani": (-1.2200, 36.9000),
    "embakasi": (-1.3100, 36.9100),
    "umoja": (-1.2800, 36.9000),
    "buruburu": (-1.2700, 36.8800),
    "south b": (-1.3000, 36.8300),
    "south c": (-1.3100, 36.8200),
    "langata": (-1.3500, 36.7300),
    "kibera": (-1.3130, 36.7800),
    "mathare": (-1.2600, 36.8600),
    " Pipeline": (-1.2800, 36.8900),
    " Pipeline estate": (-1.2800, 36.8900),
}


def parse_coordinates(raw: str) -> Optional[Tuple[float, float]]:
    """
    Try to parse 'lat,lon' or 'lat lon' format.
    """
    # Pattern: -1.2887, 36.8233 or -1.2887 36.8233
    patterns = [
        r"^(-?\d+\.?\d*)\s*,\s*(-?\d+\.?\d*)$",
        r"^(-?\d+\.?\d*)\s+(-?\d+\.?\d*)$"
    ]
    
    for pattern in patterns:
        match = re.match(pattern, raw.strip())
        if match:
            lat = float(match.group(1))
            lon = float(match.group(2))
            
            # Validate Nairobi bounds
            if -1.5 <= lat <= 1.5 and 36.5 <= lon <= 37.5:
                return (lat, lon)
    
    return None


def resolve_landmark(name: str) -> Optional[Tuple[float, float, float, int]]:
    """
    Resolve landmark name to coordinates with confidence.
    Returns: (lat, lon, confidence, candidate_count)
    """
    name_lower = name.lower().strip()
    
    # Exact match
    if name_lower in LANDMARK_DB:
        lat, lon = LANDMARK_DB[name_lower]
        return (lat, lon, 0.95, 1)
    
    # Partial match
    candidates = []
    for key, coords in LANDMARK_DB.items():
        if name_lower in key or key in name_lower:
            candidates.append((key, coords))
    
    if candidates:
        # Return best partial match
        best_key, (lat, lon) = candidates[0]
        confidence = 0.7 if len(candidates) == 1 else 0.55
        return (lat, lon, confidence, len(candidates))
    
    # No match — use fallback geocoding (center of Nairobi with low confidence)
    logger.warning(f"No landmark match for '{name}', using fallback")
    return (-1.2864, 36.8172, 0.4, 0)


def geocode_location(query: LocationQuery) -> ResolvedLocation:
    """
    Main geocoding entry point.
    """
    raw = query.raw_input
    
    # Try coordinate parsing first
    coords = parse_coordinates(raw)
    if coords:
        return ResolvedLocation(
            latitude=coords[0],
            longitude=coords[1],
            confidence=1.0,
            source="coordinates",
            matched_name=None,
            ambiguity_flag=False,
            candidate_count=1
        )
    
    # Try landmark resolution
    result = resolve_landmark(raw)
    if result:
        lat, lon, conf, candidates = result
        return ResolvedLocation(
            latitude=lat,
            longitude=lon,
            confidence=conf,
            source="landmark_db" if conf >= 0.5 else "fallback",
            matched_name=raw if conf >= 0.5 else None,
            ambiguity_flag=candidates > 1,
            candidate_count=candidates
        )
    
    # Ultimate fallback
    return ResolvedLocation(
        latitude=-1.2864,
        longitude=36.8172,
        confidence=0.3,
        source="fallback",
        matched_name=None,
        ambiguity_flag=True,
        candidate_count=0
    )


def geocode_pair(origin_raw: str, destination_raw: str) -> GeocodingResult:
    """
    Geocode both origin and destination.
    """
    origin = geocode_location(LocationQuery(raw_input=origin_raw))
    destination = geocode_location(LocationQuery(raw_input=destination_raw))
    
    return GeocodingResult(
        origin=origin,
        destination=destination,
        query_metadata={
            "origin_input": origin_raw,
            "destination_input": destination_raw,
            "geocoding_timestamp": datetime.now().isoformat()
        }
    )


from datetime import datetime

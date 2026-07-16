"""
Edge weighting with traffic multipliers, mode penalties, and time-of-day adjustments.
"""

import logging
from datetime import datetime, time
from typing import Dict, Optional

logger = logging.getLogger(__name__)

# Peak hour definitions for Nairobi
MORNING_PEAK = (time(6, 30), time(9, 0))
EVENING_PEAK = (time(16, 30), time(19, 30))
NIGHT_HOURS = (time(22, 0), time(5, 0))


def apply_traffic_multiplier(
    base_time_min: float,
    query_time: datetime,
    highway_type: str,
    traffic_prediction: Optional[float] = None
) -> float:
    """
    Apply time-of-day and predicted traffic multipliers to base travel time.
    
    Args:
        base_time_min: Base travel time in minutes
        query_time: When the user wants to travel
        highway_type: OSM highway classification
        traffic_prediction: Optional external traffic multiplier (0.5-3.0)
    
    Returns:
        Adjusted travel time in minutes
    """
    t = query_time.time()
    
    # Base time-of-day multiplier
    time_multiplier = _time_of_day_multiplier(t, highway_type)
    
    # External traffic prediction override
    if traffic_prediction is not None:
        # Blend: 70% prediction, 30% heuristic
        time_multiplier = 0.7 * traffic_prediction + 0.3 * time_multiplier
        logger.debug(f"Blended traffic multiplier: {time_multiplier:.2f}")
    
    # Night penalty (safety, reduced service)
    if _is_night(t):
        time_multiplier *= 1.3  # 30% slower at night
    
    adjusted_time = base_time_min * time_multiplier
    
    logger.debug(
        f"Time {t}: base={base_time_min:.2f}min, "
        f"multiplier={time_multiplier:.2f}, adjusted={adjusted_time:.2f}min"
    )
    
    return adjusted_time


def _time_of_day_multiplier(t: time, highway_type: str) -> float:
    """
    Heuristic traffic multiplier based on Nairobi patterns.
    """
    if _is_peak_hour(t, MORNING_PEAK) or _is_peak_hour(t, EVENING_PEAK):
        # Peak hour multipliers by road type
        peak_multipliers = {
            "motorway": 1.4,
            "trunk": 1.6,
            "primary": 1.8,
            "secondary": 1.7,
            "tertiary": 1.5,
            "residential": 1.3,
            "unclassified": 1.4
        }
        return peak_multipliers.get(highway_type, 1.5)
    
    elif _is_night(t):
        return 1.0  # Base at night, safety penalty applied separately
    
    else:
        # Off-peak
        return 1.1


def _is_peak_hour(t: time, peak: tuple) -> bool:
    """Check if time falls within peak period."""
    start, end = peak
    if start < end:
        return start <= t <= end
    else:  # Crosses midnight
        return t >= start or t <= end


def _is_night(t: time) -> bool:
    """Check if time is in night hours."""
    start, end = NIGHT_HOURS
    if start < end:
        return start <= t <= end
    else:
        return t >= start or t <= end


def apply_mode_penalty(
    base_time_min: float,
    mode: str,
    distance_m: float
) -> float:
    """
    Apply mode-specific penalties and adjustments.
    
    Args:
        base_time_min: Already traffic-adjusted time
        mode: matatu, boda_boda, or walking
        distance_m: Segment distance in meters
    
    Returns:
        Final segment time in minutes
    """
    if mode == "matatu":
        # Matatu: waiting time + deviation from direct route
        waiting_time = 5.0  # Average wait at stage
        # Matatus don't take direct routes — factor in deviations
        deviation_factor = 1.3
        return (base_time_min * deviation_factor) + waiting_time
    
    elif mode == "boda_boda":
        # Boda-boda: faster, can weave through traffic
        # But has negotiation/helmet time
        speedup_factor = 0.7  # 30% faster than car
        startup_time = 2.0
        return (base_time_min * speedup_factor) + startup_time
    
    elif mode == "walking":
        # Walking: pure distance-based, no traffic
        walking_speed_ms = 1.4  # ~5 km/h
        return distance_m / walking_speed_ms / 60
    
    else:
        logger.warning(f"Unknown mode '{mode}', returning base time")
        return base_time_min


def compute_edge_weight(
    base_time_min: float,
    distance_m: float,
    mode: str,
    query_time: datetime,
    highway_type: str,
    traffic_prediction: Optional[float] = None,
    preference: str = "fastest"
) -> float:
    """
    Compute final edge weight for pathfinding.
    
    For 'cheapest' preference, weight incorporates fare.
    For 'fastest', weight is pure time.
    For 'balanced', weighted combination.
    """
    # Step 1: Traffic-adjusted time
    traffic_time = apply_traffic_multiplier(
        base_time_min, query_time, highway_type, traffic_prediction
    )
    
    # Step 2: Mode-specific adjustments
    mode_time = apply_mode_penalty(traffic_time, mode, distance_m)
    
    # Step 3: Preference-based weighting
    if preference == "fastest":
        return mode_time
    
    elif preference == "cheapest":
        # Estimate fare and convert to time-equivalent
        fare = _estimate_fare(distance_m, mode)
        # Normalize: 1 KES ≈ 0.5 minutes (subjective value of money)
        return mode_time + (fare * 0.5)
    
    elif preference == "balanced":
        fare = _estimate_fare(distance_m, mode)
        # Balanced: 60% time, 40% cost-equivalent
        return (0.6 * mode_time) + (0.4 * fare * 0.5)
    
    elif preference == "least_transfers":
        # Heavily penalize any segment that requires a transfer
        transfer_penalty = 15.0 if mode in ["matatu"] else 0.0
        return mode_time + transfer_penalty
    
    else:
        return mode_time


def _estimate_fare(distance_m: float, mode: str) -> float:
    """
    Rough fare estimation in KES.
    """
    distance_km = distance_m / 1000.0
    
    if mode == "matatu":
        # Nairobi matatu: ~30-50 KES base + ~20 KES/km
        return 30 + (distance_km * 20)
    
    elif mode == "boda_boda":
        # Boda-boda: ~50 KES base + ~30 KES/km
        return 50 + (distance_km * 30)
    
    elif mode == "walking":
        return 0.0
    
    else:
        return 0.0

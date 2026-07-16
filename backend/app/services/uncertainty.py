"""
Monte Carlo uncertainty simulation for route estimates.
"""

import numpy as np
from typing import Dict, List, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def simulate_travel_time_uncertainty(
    base_time_min: float,
    traffic_multiplier_mean: float,
    traffic_multiplier_std: float,
    mode: str,
    n_simulations: int = 1000
) -> Dict:
    """
    Monte Carlo simulation of travel time uncertainty.
    
    Args:
        base_time_min: Base travel time without traffic
        traffic_multiplier_mean: Expected traffic multiplier
        traffic_multiplier_std: Standard deviation of traffic
        mode: Transit mode
        n_simulations: Number of Monte Carlo runs
    
    Returns:
        Dict with mean, std, percentiles, and full band
    """
    # Mode-specific additional variance
    mode_variance = {
        "matatu": 0.25,      # High variance: traffic, waiting, route deviation
        "boda_boda": 0.15,   # Medium: can weave but weather/negotiation
        "walking": 0.05,     # Low: mostly consistent
        "mixed": 0.20
    }
    
    additional_std = mode_variance.get(mode, 0.15)
    
    # Sample traffic multipliers
    multipliers = np.random.normal(
        traffic_multiplier_mean,
        traffic_multiplier_std + additional_std,
        n_simulations
    )
    
    # Clamp realistic bounds
    multipliers = np.clip(multipliers, 0.5, 4.0)
    
    # Compute simulated times
    simulated_times = base_time_min * multipliers
    
    return {
        "mean": float(np.mean(simulated_times)),
        "std": float(np.std(simulated_times)),
        "min": float(np.min(simulated_times)),
        "max": float(np.max(simulated_times)),
        "percentile_5": float(np.percentile(simulated_times, 5)),
        "percentile_25": float(np.percentile(simulated_times, 25)),
        "percentile_50": float(np.percentile(simulated_times, 50)),
        "percentile_75": float(np.percentile(simulated_times, 75)),
        "percentile_95": float(np.percentile(simulated_times, 95)),
        "uncertainty_band": {
            "lower": float(np.percentile(simulated_times, 10)),
            "upper": float(np.percentile(simulated_times, 90))
        },
        "simulation_count": n_simulations
    }


def simulate_fare_uncertainty(
    base_fare: float,
    mode: str,
    n_simulations: int = 500
) -> Dict:
    """
    Monte Carlo for fare uncertainty.
    Matatu fares are relatively stable but can surge.
    Boda-boda fares have high negotiation variance.
    """
    if mode == "matatu":
        # Matatu: small variance, occasional surge
        surge_prob = 0.1
        fares = np.where(
            np.random.random(n_simulations) < surge_prob,
            base_fare * np.random.uniform(1.2, 1.5, n_simulations),
            base_fare * np.random.normal(1.0, 0.05, n_simulations)
        )
    
    elif mode == "boda_boda":
        # Boda-boda: high negotiation variance
        fares = base_fare * np.random.normal(1.0, 0.2, n_simulations)
    
    else:
        fares = np.full(n_simulations, base_fare)
    
    fares = np.clip(fares, 0, base_fare * 3)
    
    return {
        "mean": float(np.mean(fares)),
        "std": float(np.std(fares)),
        "min": float(np.min(fares)),
        "max": float(np.max(fares)),
        "percentile_5": float(np.percentile(fares, 5)),
        "percentile_95": float(np.percentile(fares, 95)),
        "uncertainty_band": {
            "lower": float(np.percentile(fares, 10)),
            "upper": float(np.percentile(fares, 90))
        }
    }


def compute_route_uncertainty(
    segments: List[Dict],
    query_time: datetime,
    n_simulations: int = 1000
) -> Dict:
    """
    Aggregate uncertainty across all segments of a route.
    """
    total_time_mean = 0
    total_time_var = 0
    total_fare_mean = 0
    total_fare_var = 0
    
    for seg in segments:
        mode = seg.get("mode", "matatu")
        base_time = seg.get("estimated_duration_minutes", 10)
        base_fare = seg.get("fare_kes", 0) or 0
        traffic_mult = seg.get("traffic_multiplier", 1.0)
        
        # Time uncertainty
        time_sim = simulate_travel_time_uncertainty(
            base_time, traffic_mult, 0.2, mode, n_simulations
        )
        total_time_mean += time_sim["mean"]
        total_time_var += time_sim["std"] ** 2
        
        # Fare uncertainty
        if base_fare > 0:
            fare_sim = simulate_fare_uncertainty(base_fare, mode, n_simulations)
            total_fare_mean += fare_sim["mean"]
            total_fare_var += fare_sim["std"] ** 2
    
    total_time_std = np.sqrt(total_time_var)
    total_fare_std = np.sqrt(total_fare_var) if total_fare_var > 0 else 0
    
    return {
        "total_time_minutes": {
            "mean": round(total_time_mean, 1),
            "std": round(total_time_std, 1),
            "confidence_interval": [
                round(max(0, total_time_mean - 1.96 * total_time_std), 1),
                round(total_time_mean + 1.96 * total_time_std, 1)
            ]
        },
        "total_fare_kes": {
            "mean": round(total_fare_mean, 0),
            "std": round(total_fare_std, 0),
            "confidence_interval": [
                round(max(0, total_fare_mean - 1.96 * total_fare_std), 0),
                round(total_fare_mean + 1.96 * total_fare_std, 0)
            ]
        } if total_fare_mean > 0 else None,
        "simulation_metadata": {
            "runs": n_simulations,
            "confidence_level": 0.95,
            "method": "monte_carlo"
        }
    }

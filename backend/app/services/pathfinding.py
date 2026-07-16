"""
Multi-objective pathfinding: Dijkstra, BFS for transfers, Pareto optimization.
"""

import networkx as nx
import numpy as np
from typing import List, Dict, Tuple, Optional
from datetime import datetime
import logging

from ..utils.graph_builder import get_nearest_node
from ..utils.traffic_weights import compute_edge_weight

logger = logging.getLogger(__name__)


def find_fastest_route(
    G: nx.MultiDiGraph,
    origin_point: tuple,
    destination_point: tuple,
    query_time: datetime,
    traffic_predictions: Optional[Dict] = None
) -> Dict:
    """
    Dijkstra for minimum travel time.
    """
    try:
        orig_node = get_nearest_node(G, origin_point)
        dest_node = get_nearest_node(G, destination_point)
        
        # Build weight function
        def weight_fn(u, v, d):
            base_time = d.get("base_time_min", 1.0)
            dist = d.get("length_m", 100)
            hwy = d.get("highway_type", "unclassified")
            pred = traffic_predictions.get((u, v), None) if traffic_predictions else None
            
            return compute_edge_weight(
                base_time, dist, "matatu", query_time, hwy, pred, "fastest"
            )
        
        path = nx.shortest_path(G, orig_node, dest_node, weight=weight_fn)
        path_length = nx.shortest_path_length(G, orig_node, dest_node, weight=weight_fn)
        
        return {
            "path_nodes": path,
            "total_weight": path_length,
            "algorithm": "dijkstra",
            "preference": "fastest"
        }
        
    except nx.NetworkXNoPath:
        logger.error("No path found between origin and destination")
        return {"error": "no_path", "recovery": "attempt_multi_modal"}
    except Exception as e:
        logger.error(f"Fastest route error: {e}")
        return {"error": str(e)}


def find_cheapest_route(
    G: nx.MultiDiGraph,
    origin_point: tuple,
    destination_point: tuple,
    query_time: datetime
) -> Dict:
    """
    Dijkstra with cost-weighted edges.
    """
    try:
        orig_node = get_nearest_node(G, origin_point)
        dest_node = get_nearest_node(G, destination_point)
        
        def weight_fn(u, v, d):
            base_time = d.get("base_time_min", 1.0)
            dist = d.get("length_m", 100)
            hwy = d.get("highway_type", "unclassified")
            return compute_edge_weight(
                base_time, dist, "matatu", query_time, hwy, None, "cheapest"
            )
        
        path = nx.shortest_path(G, orig_node, dest_node, weight=weight_fn)
        path_length = nx.shortest_path_length(G, orig_node, dest_node, weight=weight_fn)
        
        return {
            "path_nodes": path,
            "total_weight": path_length,
            "algorithm": "dijkstra",
            "preference": "cheapest"
        }
        
    except nx.NetworkXNoPath:
        return {"error": "no_path", "recovery": "attempt_multi_modal"}
    except Exception as e:
        logger.error(f"Cheapest route error: {e}")
        return {"error": str(e)}


def find_least_transfers_route(
    G: nx.MultiDiGraph,
    origin_point: tuple,
    destination_point: tuple,
    query_time: datetime
) -> Dict:
    """
    BFS-like approach minimizing mode changes.
    Simplified: use Dijkstra with heavy transfer penalty.
    """
    try:
        orig_node = get_nearest_node(G, origin_point)
        dest_node = get_nearest_node(G, destination_point)
        
        def weight_fn(u, v, d):
            base_time = d.get("base_time_min", 1.0)
            dist = d.get("length_m", 100)
            hwy = d.get("highway_type", "unclassified")
            return compute_edge_weight(
                base_time, dist, "matatu", query_time, hwy, None, "least_transfers"
            )
        
        path = nx.shortest_path(G, orig_node, dest_node, weight=weight_fn)
        path_length = nx.shortest_path_length(G, orig_node, dest_node, weight=weight_fn)
        
        return {
            "path_nodes": path,
            "total_weight": path_length,
            "algorithm": "dijkstra_with_transfer_penalty",
            "preference": "least_transfers"
        }
        
    except nx.NetworkXNoPath:
        return {"error": "no_path", "recovery": "attempt_multi_modal"}
    except Exception as e:
        logger.error(f"Least transfers error: {e}")
        return {"error": str(e)}


def find_balanced_routes(
    G: nx.MultiDiGraph,
    origin_point: tuple,
    destination_point: tuple,
    query_time: datetime,
    num_routes: int = 3
) -> List[Dict]:
    """
    Pareto multi-objective: find routes trading off time vs cost.
    Uses k-shortest paths with different weight blends.
    """
    try:
        orig_node = get_nearest_node(G, origin_point)
        dest_node = get_nearest_node(G, destination_point)
        
        routes = []
        weight_blends = [
            (0.8, 0.2),   # Time-heavy
            (0.5, 0.5),   # Balanced
            (0.2, 0.8),   # Cost-heavy
        ]
        
        for i, (time_w, cost_w) in enumerate(weight_blends[:num_routes]):
            def weight_fn(u, v, d):
                base_time = d.get("base_time_min", 1.0)
                dist = d.get("length_m", 100)
                hwy = d.get("highway_type", "unclassified")
                
                # Custom blend
                time_component = compute_edge_weight(
                    base_time, dist, "matatu", query_time, hwy, None, "fastest"
                )
                cost_component = compute_edge_weight(
                    base_time, dist, "matatu", query_time, hwy, None, "cheapest"
                )
                
                return (time_w * time_component) + (cost_w * cost_component)
            
            try:
                path = nx.shortest_path(G, orig_node, dest_node, weight=weight_fn)
                path_length = nx.shortest_path_length(G, orig_node, dest_node, weight=weight_fn)
                
                routes.append({
                    "path_nodes": path,
                    "total_weight": path_length,
                    "algorithm": "pareto_dijkstra",
                    "preference": "balanced",
                    "blend": f"time_{time_w}_cost_{cost_w}",
                    "pareto_rank": i + 1
                })
            except nx.NetworkXNoPath:
                continue
        
        if not routes:
            return [{"error": "no_path", "recovery": "attempt_multi_modal"}]
        
        return routes
        
    except Exception as e:
        logger.error(f"Balanced route error: {e}")
        return [{"error": str(e)}]


def compute_pareto_score(route_time: float, route_cost: float, 
                         best_time: float, best_cost: float,
                         worst_time: float, worst_cost: float) -> float:
    """
    Normalize and compute Pareto dominance score.
    Lower is better for both time and cost.
    """
    if worst_time == best_time:
        time_norm = 0.5
    else:
        time_norm = (route_time - best_time) / (worst_time - best_time)
    
    if worst_cost == best_cost:
        cost_norm = 0.5
    else:
        cost_norm = (route_cost - best_cost) / (worst_cost - best_cost)
    
    # Euclidean distance from ideal (0,0)
    score = np.sqrt(time_norm**2 + cost_norm**2)
    
    # Invert so 1.0 is best, 0.0 is worst
    return 1.0 - min(score, 1.0)

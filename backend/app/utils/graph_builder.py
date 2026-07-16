"""
OSMnx-based road network extraction and graph construction.
"""

import osmnx as ox
import networkx as nx
from shapely.geometry import Point, box
import geopandas as gpd
import logging

logger = logging.getLogger(__name__)

# Nairobi bounding box (approximate)
NAIROBI_BOUNDS = {
    "north": -1.165,
    "south": -1.445,
    "east": 37.095,
    "west": 36.685
}


def extract_road_network(
    center_point: tuple,
    buffer_km: float = 5.0,
    network_type: str = "drive"
) -> nx.MultiDiGraph:
    """
    Extract OSM road network around a center point with buffer.
    
    Args:
        center_point: (lat, lon) tuple
        buffer_km: Radius in kilometers
        network_type: OSMnx network type
    
    Returns:
        networkx MultiDiGraph with edge attributes
    """
    try:
        logger.info(f"Extracting road network around {center_point}, buffer={buffer_km}km")
        
        # Download graph from OSM
        G = ox.graph_from_point(
            center_point,
            dist=buffer_km * 1000,  # Convert to meters
            network_type=network_type,
            simplify=True,
            retain_all=False
        )
        
        # Add edge attributes for routing
        G = _enrich_edge_attributes(G)
        
        logger.info(f"Graph extracted: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
        return G
        
    except Exception as e:
        logger.error(f"Failed to extract road network: {e}")
        raise


def _enrich_edge_attributes(G: nx.MultiDiGraph) -> nx.MultiDiGraph:
    """
    Add routing-relevant attributes to graph edges.
    """
    for u, v, k, data in G.edges(keys=True, data=True):
        # Base length in meters
        length_m = data.get("length", 0)
        
        # Estimate speed limit (fallback hierarchy)
        highway = data.get("highway", "unclassified")
        speed_kmh = _infer_speed_limit(highway)
        
        # Base travel time in minutes
        base_time_min = (length_m / 1000) / speed_kmh * 60 if speed_kmh > 0 else float('inf')
        
        # Store enriched attributes
        data["length_m"] = length_m
        data["speed_kmh"] = speed_kmh
        data["base_time_min"] = base_time_min
        data["highway_type"] = highway
        data["mode_accessible"] = _mode_accessibility(highway)
        
    return G


def _infer_speed_limit(highway_type) -> float:
    """
    Infer speed limit from highway classification.
    """
    if isinstance(highway_type, list):
        highway_type = highway_type[0]
    
    speed_map = {
        "motorway": 80,
        "motorway_link": 60,
        "trunk": 70,
        "trunk_link": 50,
        "primary": 60,
        "primary_link": 40,
        "secondary": 50,
        "secondary_link": 35,
        "tertiary": 40,
        "tertiary_link": 30,
        "residential": 30,
        "unclassified": 30,
        "living_street": 20,
        "service": 20,
        "track": 15
    }
    
    return speed_map.get(highway_type, 30)


def _mode_accessibility(highway_type) -> list:
    """
    Determine which transit modes can use this road.
    """
    if isinstance(highway_type, list):
        highway_type = highway_type[0]
    
    # All modes can use most roads in Nairobi context
    # Boda-boda can go almost anywhere
    # Matatu needs paved/main roads
    # Walking can go everywhere
    
    matatu_ok = highway_type in [
        "motorway", "trunk", "primary", "secondary", 
        "tertiary", "residential", "unclassified"
    ]
    
    return {
        "matatu": matatu_ok,
        "boda_boda": True,
        "walking": True
    }


def project_graph(G: nx.MultiDiGraph, crs: str = "EPSG:32737") -> nx.MultiDiGraph:
    """
    Project graph to local UTM CRS for accurate distance calculations.
    """
    try:
        G_proj = ox.project_graph(G, to_crs=crs)
        logger.info(f"Graph projected to {crs}")
        return G_proj
    except Exception as e:
        logger.warning(f"Projection failed, using original CRS: {e}")
        return G


def get_nearest_node(G: nx.MultiDiGraph, point: tuple) -> int:
    """
    Find nearest graph node to a (lat, lon) point.
    
    Args:
        G: OSMnx graph
        point: (lat, lon) tuple
    
    Returns:
        Node ID
    """
    return ox.nearest_nodes(G, point[1], point[0])


def buffer_bounds(center: tuple, km: float) -> tuple:
    """
    Calculate bounding box around a point.
    
    Returns: (north, south, east, west)
    """
    # Approximate: 1 degree lat ~ 111km, 1 degree lon ~ 111km * cos(lat)
    lat, lon = center
    lat_delta = km / 111.0
    lon_delta = km / (111.0 * abs(__import__('math').cos(__import__('math').radians(lat))))
    
    return (
        lat + lat_delta,   # north
        lat - lat_delta,   # south
        lon + lon_delta,   # east
        lon - lon_delta    # west
    )

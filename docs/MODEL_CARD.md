# Model Card

## Nairobi Transit Intelligence Engine

## Overview

Multi-objective route optimization for public transit in Nairobi, Kenya. Combines graph algorithms with heuristic traffic modeling and Monte Carlo uncertainty quantification.

## Algorithms

| Algorithm | Purpose | Complexity | Fallback |
|---|---|---|---|
| Dijkstra | Fastest / Cheapest single-objective | O(E + V log V) | None |
| Pareto Dijkstra (k-shortest) | Balanced multi-objective | O(k(E + V log V)) | Time-heavy blend |
| BFS-style (transfer penalty) | Least transfers | O(E + V log V) | Walking link fallback |
| Monte Carlo Simulation | Uncertainty quantification | O(n x segments) | Analytical bounds |

## Assumptions

1. Road network fidelity: OSM data accurately represents drivable roads
2. Speed limit inference: Highway type reliably predicts travel speed
3. Time-of-day patterns: Nairobi peak hours are 06:30-09:00 and 16:30-19:30
4. Mode behavior:
   - Matatu: 30% route deviation, 5min average wait
   - Boda-boda: 30% faster than car, 2min startup
   - Walking: 5 km/h consistent speed
5. Fare stability: Base rates + per-km linear, no surge
6. Independence: Traffic multiplier variance is independent across segments

## Validation

### Unit Tests
- Graph extraction: node/edge counts within expected ranges
- Geocoding: coordinate bounds enforcement
- Pathfinding: path existence for known origin-destination pairs
- Uncertainty: Monte Carlo mean converges to analytical mean

### Integration Tests
- End-to-end: Rongai to KICC returns 3 routes
- Budget filtering: routes over budget flagged
- Recovery: low-confidence origin triggers fallback

### Limitations
- No real-time traffic feed (heuristic only)
- No weather adjustment
- Landmark DB is not exhaustive
- No GTFS schedule integration
- Walking segments use road network, not pedestrian paths

## Performance

| Metric | Value | Notes |
|---|---|---|
| Graph extraction | 3-8 seconds | Depends on buffer size |
| Pathfinding | <1 second | For 5-8km networks |
| Monte Carlo (1000 runs) | <2 seconds | Per route |
| Total response time | 5-12 seconds | End-to-end |

## Failure Modes

| Scenario | Behavior | Recovery |
|---|---|---|
| OSM unavailable | 503 error | Retry with cached graph |
| No path found | Empty route + warning | Multi-modal walking fallback |
| Low geocoding confidence | Warning + fallback coords | Expand search radius |
| Budget exceeded | Flag + show cheapest | Suggest budget increase |
| Nighttime query | 30% time penalty | Warn about reduced service |

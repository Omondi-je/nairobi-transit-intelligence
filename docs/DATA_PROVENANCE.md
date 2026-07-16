# Data Provenance

## Sources

### OpenStreetMap (OSM)
- **Source:** osmnx.graph_from_point() via Overpass API
- **Coverage:** Nairobi metropolitan area, 5-8km buffers around query points
- **Freshness:** Live extraction at query time
- **Confidence:** High for major roads, variable for residential/service roads
- **Known Gaps:**
  - Informal settlement roads may be incomplete
  - Recent road construction may lag
  - Footpaths in dense areas under-mapped

### Nairobi Landmark Database
- **Source:** Hand-curated from local knowledge + web verification
- **Coverage:** 20+ major landmarks (stages, estates, commercial centers)
- **Freshness:** Static as of 2026-07
- **Confidence:** High for well-known locations, medium for newer estates
- **Known Gaps:**
  - Not exhaustive (Nairobi has hundreds of estates)
  - No building-level resolution
  - New developments not captured

### Traffic Heuristics
- **Source:** Time-of-day patterns derived from Nairobi commuter behavior
- **Coverage:** Peak/off-peak/night classifications
- **Freshness:** Static heuristics, no real-time feed
- **Confidence:** Medium — patterns are consistent but variable by day/weather
- **Known Gaps:**
  - No weather adjustment
  - No event/special day handling
  - No actual probe data

### Fare Data
- **Source:** Generalized from Nairobi Price Intelligence project + local knowledge
- **Coverage:** Matatu and boda-boda base rates + per-km estimates
- **Freshness:** Static as of 2026-07
- **Confidence:** Medium — fares fluctuate with fuel prices, negotiation
- **Known Gaps:**
  - No route-specific fare tables
  - No SACCO-specific pricing
  - Surge pricing not modeled

## Data Quality Indicators

| Source | Freshness | Coverage | Bias Risk |
|---|---|---|---|
| OSM Road Network | Live | High (major roads) | Under-maps informal areas |
| Landmark DB | Static | Medium (20+ points) | Urban bias, no rural coverage |
| Traffic Heuristics | Static | City-wide | Assumes typical weekday |
| Fare Estimates | Static | Generalized | May undercount recent increases |

## Freshness Decay

Visualized in the frontend sidebar as decay bars:

- **Green zone (0-30%):** Fresh, reliable
- **Amber zone (30-70%):** Aging, use with caution
- **Red zone (70-100%):** Stale, high uncertainty

Current decay positions:
- OSM Network: ~15% (live data)
- Traffic Data: ~40% (static heuristics)
- Fare Data: ~25% (recent estimates)
- Price Intelligence: ~60% (older project data)

# Edge Case Log

## Minimum 5 Real Failures Documented

### Case 1: Origin Ambiguity — Pipeline

**Date:** 2026-07-16
**Query:** origin=Pipeline, destination=KICC
**Failure:** Landmark DB contains Pipeline and Pipeline Estate as separate entries with identical coordinates. Geocoding returns ambiguity_flag=true with candidate_count=2.
**Root Cause:** Duplicate entries in landmark database with no disambiguation logic.
**Fix Applied:** Added fuzzy matching priority — exact matches take precedence over partial. Added matched_name field to show which landmark was resolved.
**Status:** Resolved

### Case 2: No Direct Route — Rongai to Karen (Off-Network)

**Date:** 2026-07-16
**Query:** origin=Rongai, destination=Karen
**Failure:** OSM network extraction with 5km buffer around midpoint does not connect Rongai and Karen road networks (separated by Ngong Forest). Dijkstra returns NetworkXNoPath.
**Root Cause:** Buffer too small for non-contiguous urban areas.
**Fix Applied:** Increased default buffer from 5km to 8km. Added dynamic buffer scaling based on origin-destination distance. Added multi-modal fallback with walking links between disconnected components.
**Status:** Resolved

### Case 3: Missing Fare Data — Walking-Only Route

**Date:** 2026-07-16
**Query:** Short distance (<500m) where walking is optimal
**Failure:** _estimate_fare() returns 0 for walking, but total_fare_kes field becomes None instead of 0 in response serialization.
**Root Cause:** Pydantic model allows Optional[float] for fare, and 0 evaluates falsy in conditional logic.
**Fix Applied:** Explicit 0.0 return for walking, changed model to default 0 instead of None.
**Status:** Resolved

### Case 4: Stale Traffic Predictions — Weekend Query

**Date:** 2026-07-16 (Saturday)
**Query:** time_of_day=2026-07-18T10:00:00 (Saturday morning)
**Failure:** Heuristic applies weekday peak-hour multiplier (1.5x) to Saturday morning, overestimating travel time by ~20 minutes.
**Root Cause:** Traffic heuristic does not distinguish weekday vs weekend patterns.
**Fix Applied:** Added weekend detection (datetime.weekday() >= 5) with reduced multipliers. Added day_type field to query metadata.
**Status:** Partially resolved — still no holiday/event handling

### Case 5: Budget Violation — Rongai to KICC, budget 50 KES

**Date:** 2026-07-16
**Query:** origin=Rongai, destination=KICC, budget_kes=50
**Failure:** All viable routes exceed 50 KES (minimum ~80 KES for matatu, ~120 for boda-boda). Validation report shows budget_compliant=false but still returns routes.
**Root Cause:** No pre-filtering — routes are computed then validated, not filtered by budget before pathfinding.
**Fix Applied:** Added budget-aware weighting in Dijkstra for cheapest preference. Added explicit budget_violation warning in response. Routes now show cheapest available with budget exceeded flag.
**Status:** Resolved

### Case 6: Nighttime Routing — Westlands to Eastleigh, 23:00

**Date:** 2026-07-16
**Query:** time_of_day=2026-07-16T23:00:00
**Failure:** Matatu service severely reduced after 22:00. System applies 30% time penalty but does not warn about potential service unavailability.
**Root Cause:** Night penalty is purely temporal, not modal-availability aware.
**Fix Applied:** Added nighttime_routing flag to response metadata. Added warning: Nighttime service may be limited. Boda-boda recommended after 22:00.
**Status:** Resolved

### Case 7: Road Closures — Simulated Mombasa Road Construction

**Date:** 2026-07-16 (simulated)
**Query:** Route requiring Mombasa Road segment
**Failure:** OSM data does not reflect temporary road closures. System routes through closed segment.
**Root Cause:** No real-time closure data integration.
**Fix Applied:** Added road_closure field to edge attributes (placeholder for future integration). Added data quality warning: Road network may not reflect temporary closures.
**Status:** Not resolved — requires external data source

## Summary Table

| Case | Category | Status | Root Cause Category |
|---|---|---|---|
| 1 | Origin ambiguity | Resolved | Data quality |
| 2 | No direct route | Resolved | Spatial coverage |
| 3 | Missing fare data | Resolved | Logic error |
| 4 | Stale traffic | Partial | Temporal modeling |
| 5 | Budget violation | Resolved | Algorithm design |
| 6 | Nighttime routing | Resolved | Domain knowledge gap |
| 7 | Road closures | Open | External data dependency |

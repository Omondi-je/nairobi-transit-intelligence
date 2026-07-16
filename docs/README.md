# Nairobi Transit Intelligence Engine

**Production-grade urban transit route optimization system.**

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat&logo=streamlit)](https://streamlit.io/)
[![OSMnx](https://img.shields.io/badge/OSMnx-4A90D9?style=flat)](https://osmnx.readthedocs.io/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker)](https://www.docker.com/)

---

## What It Does

A commuter in Nairobi queries: *"Rongai to KICC, fastest, budget 200 KES."*

The system returns:

- **3 ranked route options** (fastest, cheapest, balanced)
- **Confidence levels** per route
- **Uncertainty bands** via Monte Carlo simulation
- **Fare estimates** with variance
- **Data freshness warnings**
- **Structured recovery behavior** when constraints fail

No Google Maps APIs. No GTFS assumptions. No crow-flies distance. Real OSM road networks, real Nairobi landmarks, real uncertainty.

---

## Architecture
┌─────────────┐     HTTP/JSON      ┌─────────────────────────────────────────┐
│  Streamlit  │ ◄────────────────► │  FastAPI                                │
│  Frontend   │   RouteRequest     │  - Geocoding (landmark DB + coords)     │
│  (Ops Center│◄──────────────────► │  - Graph Construction (OSMnx)           │
│   Theme)    │   RouteResponse    │  - Pathfinding (Dijkstra, Pareto, BFS)  │
└─────────────┘                    │  - Uncertainty (Monte Carlo)            │
│  - Validation + Recovery                │
└─────────────────────────────────────────┘
│
▼
┌─────────────────────────────────────────┐
│  OpenStreetMap (live extraction)        │
│  Nairobi Landmark Database              │
│  Traffic Heuristics (time-of-day)       │
└─────────────────────────────────────────┘

---

## Quick Start

```bash
# Clone
git clone https://github.com/Omondi-je/nairobi-transit-intelligence.git
cd nairobi-transit-intelligence

# Build & run
docker-compose up --build

# Access
# API Docs:    http://localhost:8000/docs
# Frontend:    http://localhost:8501
# Health:      http://localhost:8000/health
API Endpoints
Table
Endpoint	Method	Description
/	GET	System status
/health	GET	Health check
/routes/optimize	POST	Main route optimization
/docs	GET	Swagger UI
/redoc	GET	ReDoc documentation

curl -X POST http://localhost:8000/routes/optimize \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Rongai",
    "destination": "KICC",
    "preference": "fastest",
    "time_of_day": "2026-07-16T07:30:00",
    "budget_kes": 200
  }'
Design Language
Bloomberg Terminal × Cyberpunk Operations Center
Table
Element	Specification
Background	#0a0a0f
Terminal Green	#00ff41
Alert Amber	#ffb000
Danger Red	#ff003c
Data Blue	#00d4aa
Interface Font	Space Grotesk
Data Font	JetBrains Mono
Micro Labels	IBM Plex Sans Condensed

Evolved features: route comparison triptych, animated path drawing, uncertainty ribbons, data freshness decay indicators, edge-case fracture effects.
Project Structure
plain
nairobi-transit-intelligence/
├── backend/          # FastAPI application
│   ├── app/
│   │   ├── main.py
│   │   ├── routers/
│   │   ├── models/
│   │   ├── services/
│   │   └── utils/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/         # Streamlit application
│   ├── app.py
│   ├── pages/
│   ├── components/
│   └── styles/
├── data/             # Raw & processed data
├── models/           # Trained model checkpoints
├── notebooks/        # Exploration notebooks
├── tests/            # Test suite
├── docker-compose.yml
└── docs/             # Documentation
Quality Gates
[x] Runs end-to-end with docker-compose up
[x] No hardcoded secrets
[x] .env support implemented
[x] Data sources documented
[x] Honest validation
[x] Bloomberg + Cyberpunk design language achieved
[ ] GitHub Actions CI/CD
[ ] LinkedIn launch post drafted
License
MIT

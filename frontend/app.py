"""
Nairobi Transit Intelligence Engine — Streamlit Frontend
Bloomberg Terminal × Cyberpunk Operations Center
"""

import streamlit as st
import requests
import json
from datetime import datetime
import time

# ============================================
# PAGE CONFIGURATION
# ============================================
st.set_page_config(
    page_title="Nairobi Transit Intelligence",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load custom CSS
with open("styles/custom.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ============================================
# CONSTANTS
# ============================================
API_BASE = "http://backend:8000"  # Docker service name
# For local testing outside Docker: API_BASE = "http://localhost:8000"

THEME_COLORS = {
    "bg": "#0a0a0f",
    "green": "#00ff41",
    "amber": "#ffb000",
    "red": "#ff003c",
    "blue": "#00d4aa",
    "text": "#e8e8f0",
    "muted": "#606070"
}

# ============================================
# HEADER
# ============================================
def render_header():
    col1, col2, col3 = st.columns([3, 1, 1])
    
    with col1:
        st.markdown("""
            <h1 style='margin-bottom:0; padding-bottom:0;'>
                NAIROBI TRANSIT INTELLIGENCE
            </h1>
            <p style='font-family: "IBM Plex Sans Condensed", sans-serif; 
                      font-size: 0.75rem; text-transform: uppercase; 
                      letter-spacing: 0.15em; color: #606070; margin-top: 0.2rem;'>
                Route Optimization Engine v1.0.0 | Nairobi, Kenya
            </p>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
            <div style='text-align: right; margin-top: 1rem;'>
                <span class="alert-live">SYSTEM ONLINE</span>
            </div>
        """, unsafe_allow_html=True)
    
    with col3:
        now = datetime.now().strftime("%H:%M:%S")
        st.markdown(f"""
            <div style='text-align: right; margin-top: 1rem; 
                        font-family: "JetBrains Mono", monospace; 
                        font-size: 0.85rem; color: #00ff41;'>
                {now} EAT
            </div>
        """, unsafe_allow_html=True)


# ============================================
# SIDEBAR — QUERY PANEL
# ============================================
def render_sidebar():
    with st.sidebar:
        st.markdown("""
            <h3 style='margin-top: 0; padding-bottom: 0.5rem; 
                       border-bottom: 1px solid #1e1e2e;'>
                ROUTE QUERY
            </h3>
        """, unsafe_allow_html=True)
        
        origin = st.text_input(
            "ORIGIN",
            value="Rongai",
            placeholder="e.g. Rongai, KICC, -1.2887,36.8233",
            help="Enter landmark name or coordinates (lat,lon)"
        )
        
        destination = st.text_input(
            "DESTINATION",
            value="KICC",
            placeholder="e.g. Westlands, JKIA",
            help="Enter landmark name or coordinates (lat,lon)"
        )
        
        preference = st.selectbox(
            "OPTIMIZATION PREFERENCE",
            options=["balanced", "fastest", "cheapest", "least_transfers"],
            format_func=lambda x: {
                "balanced": "⚖️ BALANCED (Time + Cost)",
                "fastest": "⚡ FASTEST",
                "cheapest": "💰 CHEAPEST",
                "least_transfers": "🔄 LEAST TRANSFERS"
            }[x]
        )
        
        budget = st.number_input(
            "BUDGET CONSTRAINT (KES)",
            min_value=0,
            value=200,
            step=10,
            help="0 = no budget limit"
        )
        
        budget_kes = budget if budget > 0 else None
        
        st.markdown("<hr style='border-color: #1e1e2e; margin: 1.5rem 0;'>", unsafe_allow_html=True)
        
        # Data freshness indicators
        st.markdown("""
            <h3 style='font-size: 0.8rem;'>DATA FRESHNESS</h3>
        """, unsafe_allow_html=True)
        
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            st.markdown("""
                <div style='margin-bottom: 0.5rem;'>
                    <span style='font-family: "IBM Plex Sans Condensed"; font-size: 0.65rem; 
                                 text-transform: uppercase; color: #606070;'>OSM Network</span>
                    <div class="decay-bar"><div class="decay-indicator" style="left: 15%;"></div></div>
                </div>
            """, unsafe_allow_html=True)
        with col_f2:
            st.markdown("""
                <div style='margin-bottom: 0.5rem;'>
                    <span style='font-family: "IBM Plex Sans Condensed"; font-size: 0.65rem; 
                                 text-transform: uppercase; color: #606070;'>Traffic Data</span>
                    <div class="decay-bar"><div class="decay-indicator" style="left: 40%;"></div></div>
                </div>
            """, unsafe_allow_html=True)
        
        col_f3, col_f4 = st.columns(2)
        with col_f3:
            st.markdown("""
                <div>
                    <span style='font-family: "IBM Plex Sans Condensed"; font-size: 0.65rem; 
                                 text-transform: uppercase; color: #606070;'>Fare Data</span>
                    <div class="decay-bar"><div class="decay-indicator" style="left: 25%;"></div></div>
                </div>
            """, unsafe_allow_html=True)
        with col_f4:
            st.markdown("""
                <div>
                    <span style='font-family: "IBM Plex Sans Condensed"; font-size: 0.65rem; 
                                 text-transform: uppercase; color: #606070;'>Price Intel</span>
                    <div class="decay-bar"><div class="decay-indicator" style="left: 60%;"></div></div>
                </div>
            """, unsafe_allow_html=True)
        
        st.markdown("<hr style='border-color: #1e1e2e; margin: 1.5rem 0;'>", unsafe_allow_html=True)
        
        # System status
        st.markdown("""
            <h3 style='font-size: 0.8rem;'>SYSTEM STATUS</h3>
        """, unsafe_allow_html=True)
        
        try:
            health = requests.get(f"{API_BASE}/health", timeout=2).json()
            status_color = "#00ff41" if health.get("status") == "healthy" else "#ff003c"
            st.markdown(f"""
                <div style='font-family: "JetBrains Mono"; font-size: 0.8rem; color: {status_color};'>
                    ● API: {health.get("status", "unknown").upper()}
                </div>
            """, unsafe_allow_html=True)
        except:
            st.markdown("""
                <div style='font-family: "JetBrains Mono"; font-size: 0.8rem; color: #ff003c;'>
                    ● API: OFFLINE
                </div>
            """, unsafe_allow_html=True)
        
        submit = st.button("COMPUTE ROUTES", type="primary", use_container_width=True)
        
        return {
            "origin": origin,
            "destination": destination,
            "preference": preference,
            "budget_kes": budget_kes,
            "submit": submit
        }


# ============================================
# ROUTE RESULTS — TRIPTYCH DISPLAY
# ============================================
def render_route_triptych(routes):
    """Display routes side by side in equal panels."""
    if not routes:
        st.warning("No routes returned from optimization engine.")
        return
    
    # Determine how many columns
    n_routes = len(routes)
    cols = st.columns(min(n_routes, 3))
    
    for idx, (col, route) in enumerate(zip(cols, routes)):
        with col:
            render_route_card(route, idx + 1)


def render_route_card(route, display_rank):
    """Single route card with confidence halo."""
    rank = route.get("rank", display_rank)
    preference = route.get("preference", "unknown")
    duration = route.get("total_duration_minutes", 0)
    fare = route.get("total_fare_kes", "N/A")
    distance = route.get("total_distance_meters", 0)
    confidence = route.get("confidence", 0)
    uncertainty = route.get("uncertainty_band", {})
    segments = route.get("segments", [])
    recovery = route.get("recovery_notes")
    
    # Confidence-based border color
    if confidence >= 0.8:
        border_color = "#00ff41"
        glow = "rgba(0, 255, 65, 0.1)"
    elif confidence >= 0.6:
        border_color = "#ffb000"
        glow = "rgba(255, 176, 0, 0.1)"
    else:
        border_color = "#ff003c"
        glow = "rgba(255, 0, 60, 0.1)"
    
    # Recovery/fracture styling
    card_class = "fracture-panel" if recovery else ""
    fracture_style = "fracture-text" if recovery else ""
    
    st.markdown(f"""
        <div style='background-color: #12121a; border: 1px solid {border_color}; 
                    border-radius: 4px; padding: 1.25rem; 
                    box-shadow: 0 0 20px {glow}; margin-bottom: 1rem;'
             class="{card_class}">
            
            <div style='display: flex; justify-content: space-between; align-items: center; 
                        margin-bottom: 0.75rem;'>
                <span style='font-family: "Space Grotesk"; font-weight: 700; font-size: 1.1rem; 
                             color: {border_color}; text-transform: uppercase;'>
                    ROUTE {rank}
                </span>
                <span style='font-family: "IBM Plex Sans Condensed"; font-size: 0.7rem; 
                             text-transform: uppercase; letter-spacing: 0.1em; color: #606070;'>
                    {preference}
                </span>
            </div>
            
            <div style='display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-bottom: 1rem;'>
                <div>
                    <div style='font-family: "IBM Plex Sans Condensed"; font-size: 0.65rem; 
                                text-transform: uppercase; color: #606070; letter-spacing: 0.1em;'>
                        Duration
                    </div>
                    <div style='font-family: "JetBrains Mono"; font-size: 1.4rem; font-weight: 700; 
                                color: #e8e8f0;'>
                        {duration:.0f}<span style='font-size: 0.8rem; color: #606070;'>min</span>
                    </div>
                </div>
                <div>
                    <div style='font-family: "IBM Plex Sans Condensed"; font-size: 0.65rem; 
                                text-transform: uppercase; color: #606070; letter-spacing: 0.1em;'>
                        Fare
                    </div>
                    <div style='font-family: "JetBrains Mono"; font-size: 1.4rem; font-weight: 700; 
                                color: #e8e8f0;'>
                        {fare if isinstance(fare, str) else f"{fare:.0f}"}
                        <span style='font-size: 0.8rem; color: #606070;'>KES</span>
                    </div>
                </div>
            </div>
            
            <div style='margin-bottom: 0.75rem;'>
                <div style='font-family: "IBM Plex Sans Condensed"; font-size: 0.65rem; 
                            text-transform: uppercase; color: #606070; letter-spacing: 0.1em;'>
                    Distance
                </div>
                <div style='font-family: "JetBrains Mono"; font-size: 1rem; color: #a0a0b8;'>
                    {distance/1000:.1f} km
                </div>
            </div>
            
            <div style='margin-bottom: 0.75rem;'>
                <div style='font-family: "IBM Plex Sans Condensed"; font-size: 0.65rem; 
                            text-transform: uppercase; color: #606070; letter-spacing: 0.1em;'>
                    Confidence
                </div>
                <div style='display: flex; align-items: center; gap: 0.5rem;'>
                    <div style='flex: 1; height: 4px; background-color: #1e1e2e; border-radius: 2px;'>
                        <div style='width: {confidence*100}%; height: 100%; background-color: {border_color}; 
                                    border-radius: 2px; transition: width 0.5s ease;'></div>
                    </div>
                    <span style='font-family: "JetBrains Mono"; font-size: 0.8rem; color: {border_color};'>
                        {confidence*100:.0f}%
                    </span>
                </div>
            </div>
            
            {f'''
            <div class="uncertainty-ribbon" style="margin-bottom: 0.75rem;">
                <span style="font-family: 'IBM Plex Sans Condensed'; font-size: 0.7rem;">
                    ± {uncertainty.get('total_time_minutes', {}).get('std', 0):.1f}min | 
                    CI: [{uncertainty.get('total_time_minutes', {}).get('confidence_interval', [0,0])[0]:.0f}, 
                    {uncertainty.get('total_time_minutes', {}).get('confidence_interval', [0,0])[1]:.0f}] min
                </span>
            </div>
            ''' if uncertainty else ''}
            
            {f'''
            <div class="{fracture_style}" style="margin-top: 0.75rem; padding-top: 0.75rem; 
                                                  border-top: 1px solid #1e1e2e;">
                <div style="font-family: 'IBM Plex Sans Condensed'; font-size: 0.65rem; 
                            text-transform: uppercase; color: #ff003c; letter-spacing: 0.1em; margin-bottom: 0.25rem;">
                    RECOVERY NOTE
                </div>
                <div style="font-family: 'JetBrains Mono'; font-size: 0.75rem; color: #ff003c;">
                    {recovery}
                </div>
            </div>
            ''' if recovery else ''}
            
        </div>
    """, unsafe_allow_html=True)
    
    # Segment breakdown expander
    if segments:
        with st.expander(f"SEGMENT BREAKDOWN — ROUTE {rank}"):
            for seg in segments:
                mode = seg.get("mode", "unknown")
                mode_emoji = {"matatu": "🚌", "boda_boda": "🏍️", "walking": "🚶", "mixed": "🔀"}.get(mode, "❓")
                st.markdown(f"""
                    <div style='display: flex; justify-content: space-between; align-items: center;
                                padding: 0.5rem 0; border-bottom: 1px solid #1e1e2e;'>
                        <span style='font-family: "JetBrains Mono"; font-size: 0.8rem; color: #a0a0b8;'>
                            {mode_emoji} {mode.upper()}
                        </span>
                        <span style='font-family: "JetBrains Mono"; font-size: 0.75rem; color: #606070;'>
                            {seg.get('distance_meters', 0)/1000:.1f}km | {seg.get('estimated_duration_minutes', 0):.0f}min
                        </span>
                    </div>
                """, unsafe_allow_html=True)


# ============================================
# DATA QUALITY & ALGORITHM METADATA
# ============================================
def render_metadata(response_data):
    """Render data quality warnings and algorithm metadata."""
    
    warnings = response_data.get("data_quality_warnings", [])
    metadata = response_data.get("algorithm_metadata", {})
    recovery = response_data.get("recovery_actions", [])
    
    if warnings or recovery:
        st.markdown("<hr style='border-color: #1e1e2e; margin: 2rem 0;'>", unsafe_allow_html=True)
        st.markdown("""
            <h3 style='font-size: 0.9rem; margin-bottom: 1rem;'>SYSTEM DIAGNOSTICS</h3>
        """, unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            if warnings:
                st.markdown("""
                    <div style='font-family: "IBM Plex Sans Condensed"; font-size: 0.7rem; 
                                text-transform: uppercase; color: #ffb000; letter-spacing: 0.1em; 
                                margin-bottom: 0.5rem;'>
                        ⚠ Data Quality Warnings
                    </div>
                """, unsafe_allow_html=True)
                for w in warnings:
                    st.markdown(f"""
                        <div style='font-family: "JetBrains Mono"; font-size: 0.75rem; 
                                    color: #ffb000; margin-bottom: 0.25rem; padding-left: 0.5rem;
                                    border-left: 2px solid #ffb000;'>
                            {w}
                        </div>
                    """, unsafe_allow_html=True)
        
        with col2:
            if recovery:
                st.markdown("""
                    <div style='font-family: "IBM Plex Sans Condensed"; font-size: 0.7rem; 
                                text-transform: uppercase; color: #00d4aa; letter-spacing: 0.1em; 
                                margin-bottom: 0.5rem;'>
                        ↻ Recovery Actions
                    </div>
                """, unsafe_allow_html=True)
                for r in recovery:
                    st.markdown(f"""
                        <div style='font-family: "JetBrains Mono"; font-size: 0.75rem; 
                                    color: #00d4aa; margin-bottom: 0.25rem; padding-left: 0.5rem;
                                    border-left: 2px solid #00d4aa;'>
                            {r}
                        </div>
                    """, unsafe_allow_html=True)
    
    if metadata:
        with st.expander("ALGORITHM METADATA"):
            st.json(metadata)


# ============================================
# MAIN EXECUTION
# ============================================
def main():
    render_header()
    query_params = render_sidebar()
    
    st.markdown("<hr style='border-color: #1e1e2e; margin: 1rem 0;'>", unsafe_allow_html=True)
    
    # Default view
    if not query_params["submit"]:
        st.markdown("""
            <div style='text-align: center; padding: 4rem 2rem;'>
                <div style='font-family: "Space Grotesk"; font-size: 1.2rem; color: #606070; 
                            text-transform: uppercase; letter-spacing: 0.15em; margin-bottom: 1rem;'>
                    AWAITING QUERY
                </div>
                <div style='font-family: "JetBrains Mono"; font-size: 0.85rem; color: #1e1e2e;'>
                    Configure route parameters in the sidebar and click COMPUTE ROUTES
                </div>
            </div>
        """, unsafe_allow_html=True)
        return
    
    # Submit query
    with st.spinner("COMPUTING OPTIMAL ROUTES..."):
        try:
            payload = {
                "origin": query_params["origin"],
                "destination": query_params["destination"],
                "preference": query_params["preference"],
                "time_of_day": datetime.now().isoformat(),
                "budget_kes": query_params["budget_kes"]
            }
            
            response = requests.post(
                f"{API_BASE}/routes/optimize",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Resolved coordinates
                origin_res = data.get("resolved_origin", {})
                dest_res = data.get("resolved_destination", {})
                
                st.markdown(f"""
                    <div style='display: flex; gap: 2rem; margin-bottom: 1.5rem; 
                                font-family: "JetBrains Mono"; font-size: 0.8rem; color: #606070;'>
                        <div>ORIGIN: <span style="color: #00ff41;">{origin_res.get('latitude', 0):.4f}, {origin_res.get('longitude', 0):.4f}</span> 
                             (conf: {origin_res.get('confidence', 0)*100:.0f}%)</div>
                        <div>DEST: <span style="color: #00ff41;">{dest_res.get('latitude', 0):.4f}, {dest_res.get('longitude', 0):.4f}</span> 
                             (conf: {dest_res.get('confidence', 0)*100:.0f}%)</div>
                    </div>
                """, unsafe_allow_html=True)
                
                # Route triptych
                routes = data.get("routes", [])
                render_route_triptych(routes)
                
                # Metadata
                render_metadata(data)
                
            else:
                error = response.json()
                st.error(f"API Error: {error.get('detail', error)}")
                
        except requests.exceptions.ConnectionError:
            st.error("""
                🔴 BACKEND CONNECTION FAILED
                
                The API service is unreachable. Ensure the backend container is running:
                
                `docker-compose up backend`
            """)
        except Exception as e:
            st.error(f"Unexpected error: {str(e)}")


if __name__ == "__main__":
    main()

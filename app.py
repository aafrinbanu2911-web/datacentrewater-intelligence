import json
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st


# ============================================================
# PAGE CONFIGURATION
# ============================================================
st.set_page_config(
    page_title="Data Centre Water Sustainability Intelligence",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "water_app_data"

# 1 hectare-metre (Ham) = 10,000 cubic metres
M3_PER_HAM = 10_000
HOURS_PER_YEAR = 8760

# ============================================================
# SPACE-ATLAS DESIGN SYSTEM
# ============================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --bg: #061321;
        --panel: rgba(8, 24, 39, .94);
        --panel-border: rgba(71, 157, 218, .38);
        --blue: #168cff;
        --muted: #a9bdcf;
        --text: #edf6ff;
    }

    html, body, [data-testid="stAppViewContainer"] {
        background:
          radial-gradient(ellipse at 50% 0%, #102b45 0%, #071827 48%, #04101c 100%);
        color: var(--text);
        font-family: 'Inter', sans-serif;
    }
    [data-testid="stHeader"] { background: rgba(0,0,0,0); }
    [data-testid="stToolbar"] { right: 1rem; }
    .block-container {
        max-width: 1600px;
        padding-top: 1.2rem;
        padding-bottom: 2rem;
    }
    h1, h2, h3, h4, p, label { color: var(--text); }
    .hero {
        display:flex; align-items:center; justify-content:space-between;
        gap:20px; padding: 8px 4px 17px 4px;
        border-bottom: 1px solid rgba(93,158,205,.22);
        margin-bottom: 13px;
    }
    .hero-left { display:flex; align-items:center; gap:14px; }
    .drop {
        width:48px; height:48px; border-radius:16px;
        display:flex; align-items:center; justify-content:center;
        font-size:28px; color:#fff;
        background:linear-gradient(145deg,#37b7ff,#0756c7);
        box-shadow:0 0 28px rgba(22,140,255,.28);
    }
    .hero h1 { font-size: clamp(21px, 2.2vw, 30px); margin:0; font-weight:800; }
    .hero p { color:#b6c8d8; margin:4px 0 0 0; font-size:13px; }
    .hero-meta { color:#b9cddd; font-size:12px; text-align:right; }
    .section-kicker {
        color:#69baff; text-transform:uppercase; letter-spacing:1.5px;
        font-size:10px; font-weight:700; margin-bottom:5px;
    }
    .panel {
        background:linear-gradient(145deg, rgba(12,31,49,.97), rgba(5,18,31,.97));
        border:1px solid var(--panel-border); border-radius:16px;
        padding:16px 17px; box-shadow:0 10px 35px rgba(0,0,0,.20);
        margin-bottom:12px;
    }
    .panel h3 { font-size:16px; margin:0 0 12px 0; }
    .muted { color:var(--muted); font-size:12px; line-height:1.55; }
    .legend-row { display:flex; align-items:center; gap:10px; margin:9px 0; color:#e8f2fa; font-size:13px; }
    .dot { width:13px; height:13px; border-radius:50%; display:inline-block; flex:0 0 13px; border:1px solid rgba(255,255,255,.45); }
    .metric-label { color:#a9bdcf; font-size:12px; }
    .metric-value { color:#f3f8ff; font-size:27px; font-weight:800; line-height:1.2; }
    .insight { display:flex; gap:10px; margin:11px 0; align-items:flex-start; font-size:12px; color:#dceaf6; line-height:1.45; }
    .insight-icon { font-size:19px; }
    div[data-testid="stMetric"] {
        background:linear-gradient(145deg,rgba(12,35,57,.95),rgba(6,21,36,.95));
        border:1px solid rgba(71,157,218,.30); padding:13px 15px;
        border-radius:13px;
    }
    div[data-testid="stMetricLabel"] { color:#a9bdcf; }
    div[data-testid="stMetricValue"] { color:#f3f8ff; }
    .stTabs [data-baseweb="tab-list"] {
        justify-content:center; gap:8px; background:rgba(8,25,41,.88);
        border:1px solid rgba(71,157,218,.35); border-radius:30px;
        padding:6px; width:fit-content; margin:0 auto 18px auto;
    }
    .stTabs [data-baseweb="tab"] {
        background:rgba(18,42,64,.75); border-radius:24px; color:#dceaf6;
        padding:10px 18px; border:1px solid transparent; font-weight:600;
    }
    .stTabs [aria-selected="true"] {
        background:linear-gradient(100deg,#0875ed,#064eaf) !important;
        color:white !important; border:1px solid #3ba8ff !important;
    }
    .stTabs [data-baseweb="tab-highlight"] { background:transparent; }
    .stButton button, .stDownloadButton button {
        background:linear-gradient(100deg,#0875ed,#0754b8);
        color:white; border:1px solid #258de7; border-radius:9px;
    }
    .stSelectbox div[data-baseweb="select"] > div,
    .stTextInput input {
        background:#0b2033; color:#eef7ff; border-color:#315a78;
    }
    div[data-testid="stDataFrame"] { border:1px solid rgba(71,157,218,.25); border-radius:10px; }
    .map-note {
        color:#a9bdcf; font-size:11px; padding:8px 2px 0 2px;
    }
    footer {visibility:hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# DISTRICT NAME MATCHING + COLOUR HELPERS
# ============================================================
ALIASES = {
    "kallakurichchi": "kallakurichi",
    "sivagangai": "sivaganga",
    "tiruvallur": "thiruvallur",
    "thoothukudi": "tuticorin",
    "kancheepuram": "kanchipuram",
    "the nilgiris": "nilgiris",
    "tirupathur": "tirupattur",
    "viluppuram": "villupuram",
    "kanniyakumari": "kanyakumari",
    "tiruchirapalli": "tiruchirappalli",
    "trichy": "tiruchirappalli",
    "thiruvarur": "tiruvarur",
    "tenkasi": "tenkasi",
}


def district_key(value):
    key = " ".join(str(value).strip().lower().split())
    return ALIASES.get(key, key)


def pressure_color(value):
    if pd.isna(value):
        return [130, 145, 160, 150]
    if value > 100:
        return [220, 45, 52, 175]
    if value >= 90:
        return [242, 132, 34, 175]
    if value >= 70:
        return [244, 190, 35, 175]
    return [54, 166, 91, 175]


def priority_color(value):
    value = str(value).upper()
    if value.startswith("P1"):
        return [230, 48, 55, 245]
    if value.startswith("P2"):
        return [245, 132, 30, 245]
    if value.startswith("P3"):
        return [246, 194, 45, 245]
    if value.startswith("P4"):
        return [58, 177, 91, 245]
    return [155, 165, 175, 235]


# ============================================================
# DATA LOADING + PREPARATION (cached, so map clicks stay fast)
# ============================================================
@st.cache_data(show_spinner=False)
def build_dataset():
    facilities_path = DATA_DIR / "facility_screening.csv"
    groundwater_path = DATA_DIR / "groundwater_districts.csv"
    geojson_path = DATA_DIR / "tamil_nadu_districts.geojson"

    missing = [p.name for p in [facilities_path, groundwater_path, geojson_path] if not p.exists()]
    if missing:
        raise FileNotFoundError("Missing files in water_app_data: " + ", ".join(missing))

    facilities = pd.read_csv(facilities_path)
    groundwater = pd.read_csv(groundwater_path)
    with open(geojson_path, "r", encoding="utf-8") as f:
        geojson = json.load(f)

    facilities.columns = facilities.columns.str.strip()
    groundwater.columns = groundwater.columns.str.strip()

    if "district" not in groundwater or "extraction_stage_pct" not in groundwater:
        raise ValueError("groundwater_districts.csv must contain district and extraction_stage_pct columns.")

    # Harmonise expected column names.
    if "latitude" not in facilities and "lat" in facilities:
        facilities["latitude"] = facilities["lat"]
    if "longitude" not in facilities and "lng" in facilities:
        facilities["longitude"] = facilities["lng"]

    for col in ["latitude", "longitude", "it_load_mw", "extraction_stage_pct"]:
        if col in facilities:
            facilities[col] = pd.to_numeric(facilities[col], errors="coerce")

    for col in [
        "extraction_stage_pct", "total_annual_recharge",
        "total_extraction", "net_future_availability",
        "annual_extractable_resource", "industrial_extraction",
        "domestic_extraction", "irrigation_extraction",
    ]:
        if col in groundwater:
            groundwater[col] = pd.to_numeric(groundwater[col], errors="coerce")

    required_defaults = {
        "name": "Unnamed facility",
        "operator": "Not available",
        "district": "Unverified",
        "status": "Not available",
        "investigation_priority": "Unclassified",
        "groundwater_signal": "Not available",
        "district_match_confidence": "Not available",
        "coordinate_note": "Not available",
        "next_action": "Verify location and water-source information",
        "decision_reason": "Insufficient evidence",
    }
    for col, default in required_defaults.items():
        if col not in facilities:
            facilities[col] = default
    for col in ["latitude", "longitude", "it_load_mw"]:
        if col not in facilities:
            facilities[col] = float("nan")

    # District lookups (keyed by normalised district name).
    gw_keyed = groundwater.copy()
    gw_keyed["_key"] = gw_keyed["district"].map(district_key)
    gw_keyed = gw_keyed.drop_duplicates("_key").set_index("_key")
    stage_by_district = gw_keyed["extraction_stage_pct"].to_dict()
    net_by_district = (
        gw_keyed["net_future_availability"].to_dict()
        if "net_future_availability" in gw_keyed else {}
    )

    # Attach district stage + net availability to every facility.
    fac_keys = facilities["district"].map(district_key)
    if "extraction_stage_pct" not in facilities:
        facilities["extraction_stage_pct"] = float("nan")
    facilities["extraction_stage_pct"] = pd.to_numeric(
        facilities["extraction_stage_pct"].fillna(fac_keys.map(stage_by_district)),
        errors="coerce",
    )
    facilities["district_net_availability_ham"] = pd.to_numeric(
        fac_keys.map(net_by_district), errors="coerce"
    )

    # Colour each district polygon and build tooltip text.
    geojson = dict(geojson)
    geojson["features"] = [dict(feature) for feature in geojson.get("features", [])]

    mapped_districts = 0
    geo_names = {}
    for feature in geojson["features"]:
        props = dict(feature.get("properties", {}))
        name = (
            props.get("dtname") or props.get("DISTRICT") or props.get("district")
            or props.get("NAME_2") or "Unknown"
        )
        key = district_key(name)
        geo_names[key] = str(name)
        stage = stage_by_district.get(key)
        try:
            stage = float(stage) if stage is not None and pd.notna(stage) else float("nan")
        except (TypeError, ValueError):
            stage = float("nan")

        props["district_name"] = str(name)
        props["extraction_stage_pct"] = None if pd.isna(stage) else stage
        props["map_color"] = pressure_color(stage)
        props["tooltip_title"] = str(name)
        props["tooltip_body"] = (
            f"District extraction stage: {stage:.1f}%" if pd.notna(stage)
            else "District extraction stage: unavailable"
        )
        if pd.notna(stage):
            mapped_districts += 1
        feature["properties"] = props

    # Districts that could not be matched in either direction.
    unmatched_geo = sorted(v for k, v in geo_names.items() if k not in stage_by_district)
    gw_names = dict(zip(gw_keyed.index, gw_keyed["district"]))
    unmatched_gw = sorted(str(v) for k, v in gw_names.items() if k not in geo_names)

    # Facility map layer data (only columns the map and tooltip need).
    map_facilities = facilities.dropna(subset=["latitude", "longitude"]).copy()
    map_facilities = map_facilities[
        map_facilities["latitude"].between(7.5, 13.8)
        & map_facilities["longitude"].between(76.0, 80.8)
    ].copy()
    map_facilities["priority_color"] = map_facilities["investigation_priority"].apply(priority_color)
    map_facilities["tooltip_title"] = map_facilities["name"].astype(str)
    map_facilities["tooltip_body"] = (
        "Operator: " + map_facilities["operator"].astype(str)
        + "<br/>District: " + map_facilities["district"].astype(str)
        + "<br/>Priority: " + map_facilities["investigation_priority"].astype(str)
        + "<br/>District extraction stage: "
        + map_facilities["extraction_stage_pct"].map(
            lambda v: "unavailable" if pd.isna(v) else f"{v:.1f}%"
        )
    )
    map_cols = [
        "name", "operator", "district", "status", "investigation_priority",
        "extraction_stage_pct", "next_action", "latitude", "longitude",
        "priority_color", "tooltip_title", "tooltip_body",
    ]
    map_facilities = map_facilities[[c for c in map_cols if c in map_facilities.columns]]
    # NaN is not valid JSON in the browser; send nulls instead.
    map_facilities = map_facilities.astype(object).where(map_facilities.notna(), None)

    return {
        "facilities": facilities,
        "groundwater": groundwater,
        "geojson": geojson,
        "map_facilities": map_facilities,
        "mapped_districts": mapped_districts,
        "unmatched_geo": unmatched_geo,
        "unmatched_gw": unmatched_gw,
    }


try:
    data = build_dataset()
except Exception as exc:
    st.error(f"Dataset loading failed: {exc}")
    st.info(
        "Expected structure: app.py, requirements.txt, and "
        "water_app_data/ containing the three CSV/GeoJSON files."
    )
    st.stop()

facilities = data["facilities"]
groundwater = data["groundwater"]
geojson = data["geojson"]
map_facilities = data["map_facilities"]
mapped_districts = data["mapped_districts"]

# ============================================================
# HEADER
# ============================================================
st.markdown(
    """
    <div class="hero">
      <div class="hero-left">
        <div class="drop">💧</div>
        <div>
          <h1>Data Centre Water Sustainability Intelligence</h1>
          <p>Evidence-based decision support for groundwater and data-centre development in Tamil Nadu</p>
        </div>
      </div>
      <div class="hero-meta">TAMIL NADU PROTOTYPE&nbsp; | &nbsp;CGWB 2025</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# NAVIGATION
# ============================================================
tab_map, tab_facility, tab_compare, tab_engine = st.tabs(
    [
        "📍  Interactive Water Risk Map",
        "🏢  Facility Screening",
        "▥  Alternative Site Comparison",
        "💡  Explainable Decision Engine",
    ]
)

# ============================================================
# SHARED HELPERS
# ============================================================
def fmt_pct(value):
    try:
        return "Unavailable" if pd.isna(value) else f"{float(value):.2f}%"
    except (TypeError, ValueError):
        return "Unavailable"


def fmt_num(value, decimals=2):
    try:
        return "Unavailable" if pd.isna(value) else f"{float(value):,.{decimals}f}"
    except (TypeError, ValueError):
        return "Unavailable"


def status_counts(df):
    s = df["status"].astype(str).str.lower().str.replace(" ", "_")
    operational = int(s.eq("operational").sum())
    construction = int(s.eq("under_construction").sum())
    return operational, construction


def est_water_demand_ham(it_load_mw, utilisation, wue_l_per_kwh):
    """Rough annual water demand in Ham (hectare-metres).

    IT load (MW) -> kW -> kWh/yr at the given utilisation -> litres via WUE
    -> m3 -> Ham. Works on scalars or pandas Series.
    """
    kwh_per_year = it_load_mw * 1000 * HOURS_PER_YEAR * utilisation
    litres = kwh_per_year * wue_l_per_kwh
    m3 = litres / 1000
    return m3 / M3_PER_HAM


def demand_share_pct(demand_ham, net_availability_ham):
    """Demand as a % of district net future availability (None if unusable)."""
    try:
        if pd.isna(demand_ham) or pd.isna(net_availability_ham) or net_availability_ham <= 0:
            return float("nan")
        return 100.0 * demand_ham / net_availability_ham
    except TypeError:
        return float("nan")


# ============================================================
# TAB 1: INTERACTIVE WATER RISK MAP
# ============================================================
with tab_map:
    left, centre, right = st.columns([0.78, 2.55, 0.95], gap="medium")

    with left:
        st.markdown(
            """
            <div class="panel">
              <h3>Groundwater Extraction Stage</h3>
              <div class="muted">CGWB 2025 district indicators</div>
              <div class="legend-row"><span class="dot" style="background:#dc2d36"></span> Above 100%</div>
              <div class="legend-row"><span class="dot" style="background:#f28422"></span> 90–100%</div>
              <div class="legend-row"><span class="dot" style="background:#f4be23"></span> 70–90%</div>
              <div class="legend-row"><span class="dot" style="background:#36a65b"></span> Below 70%</div>
              <div class="legend-row"><span class="dot" style="background:#8291a0"></span> Unavailable</div>
              <hr style="border-color:#29465e;margin:15px 0">
              <h3>Data Centre Priority</h3>
              <div class="legend-row"><span class="dot" style="background:#e63037"></span> P1 — High</div>
              <div class="legend-row"><span class="dot" style="background:#f5841e"></span> P2 — Medium-high</div>
              <div class="legend-row"><span class="dot" style="background:#f6c22d"></span> P3 — Medium</div>
              <div class="legend-row"><span class="dot" style="background:#3ab15b"></span> P4 — Lower</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="panel"><div class="section-kicker">Map coverage</div>'
            f'<div class="metric-value">{mapped_districts}/{len(geojson["features"])}</div>'
            f'<div class="muted">District polygons matched to CGWB data</div>'
            f'<hr style="border-color:#29465e">'
            f'<div class="metric-value">{len(map_facilities)}</div>'
            f'<div class="muted">Facilities with mappable coordinates</div></div>',
            unsafe_allow_html=True,
        )
        if data["unmatched_geo"] or data["unmatched_gw"]:
            with st.expander("Unmatched district names"):
                if data["unmatched_geo"]:
                    st.caption("On the map but not in the CGWB table:")
                    st.write(data["unmatched_geo"])
                if data["unmatched_gw"]:
                    st.caption("In the CGWB table but not on the map:")
                    st.write(data["unmatched_gw"])
                st.caption("Add the spelling pairs to ALIASES in app.py to fix them.")

    with centre:
        st.markdown('<div class="section-kicker">Geospatial intelligence / Tamil Nadu</div>', unsafe_allow_html=True)
        st.subheader("Groundwater pressure & data-centre locations")
        st.caption("Hover over a district or facility marker to inspect available evidence. Click a marker to open its record below the map.")

        if not geojson.get("features"):
            st.error("The district GeoJSON contains no features.")
        else:
            district_layer = pdk.Layer(
                "GeoJsonLayer",
                id="District pressure",
                data=geojson,
                pickable=True,
                stroked=True,
                filled=True,
                extruded=False,
                get_fill_color="properties.map_color",
                get_line_color=[180, 210, 230, 170],
                get_line_width=1,
                line_width_min_pixels=1,
                auto_highlight=True,
            )
            layers = [district_layer]

            if not map_facilities.empty:
                facility_layer = pdk.Layer(
                    "ScatterplotLayer",
                    id="Facility locations",
                    data=map_facilities,
                    get_position="[longitude, latitude]",
                    get_radius=2600,
                    radius_min_pixels=5,
                    radius_max_pixels=13,
                    get_fill_color="priority_color",
                    get_line_color=[245, 250, 255, 240],
                    line_width_min_pixels=1,
                    stroked=True,
                    filled=True,
                    pickable=True,
                    auto_highlight=True,
                )
                layers.append(facility_layer)

            # District polygons expose tooltip fields under "properties.*";
            # facility markers expose them at the top level. Both are handled.
            deck = pdk.Deck(
                layers=layers,
                initial_view_state=pdk.ViewState(
                    latitude=10.95,
                    longitude=78.35,
                    zoom=6.1,
                    min_zoom=5,
                    max_zoom=12,
                    pitch=0,
                    bearing=0,
                ),
                map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                tooltip={
                    "html": """
                    <div style="padding:8px;min-width:190px">
                      <b>{tooltip_title}</b><br/>
                      {tooltip_body}
                    </div>
                    """,
                    "style": {
                        "backgroundColor": "#071827",
                        "color": "#eef7ff",
                        "border": "1px solid #3488c4",
                    },
                },
            )
            map_event = st.pydeck_chart(
                deck,
                use_container_width=True,
                height=650,
                key="tn_water_risk_map",
                on_select="rerun",
                selection_mode="single-object",
            )

            # A selected facility marker exposes its full record below the map.
            try:
                selected_facilities = map_event.selection.objects.get("Facility locations", [])
            except Exception:
                selected_facilities = []

            if selected_facilities:
                picked = selected_facilities[0]
                st.markdown("#### Selected facility: " + str(picked.get("name", "Selected facility")))
                st.write(
                    f"**Operator:** {picked.get('operator', 'Not available')}  |  "
                    f"**District:** {picked.get('district', 'Not available')}  |  "
                    f"**Status:** {picked.get('status', 'Not available')}"
                )
                st.write(
                    f"**Investigation priority:** {picked.get('investigation_priority', 'Unclassified')}  |  "
                    f"**Groundwater extraction stage:** {fmt_pct(picked.get('extraction_stage_pct'))}"
                )
                st.info(str(picked.get("next_action", "Verify the site and water-source information.")))

        st.markdown(
            '<div class="map-note">District shading represents district-level groundwater extraction-stage screening bands. '
            'Facility coordinates may be approximate or shared by multiple tracker records.</div>',
            unsafe_allow_html=True,
        )

    with right:
        operational, construction = status_counts(facilities)
        st.markdown(
            f"""
            <div class="panel">
              <h3>Tamil Nadu Overview</h3>
              <div class="insight"><span class="insight-icon">🏢</span><div><div class="metric-value">{len(facilities)}</div>Total tracked facilities</div></div>
              <div class="insight"><span class="insight-icon">🟢</span><div><div class="metric-value">{operational}</div>Operational</div></div>
              <div class="insight"><span class="insight-icon">🟠</span><div><div class="metric-value">{construction}</div>Under construction</div></div>
              <div class="insight"><span class="insight-icon">📍</span><div><div class="metric-value">{groundwater['district'].nunique()}</div>Districts in groundwater dataset</div></div>
              <hr style="border-color:#29465e">
              <h3>Key Insights</h3>
              <div class="insight"><span class="insight-icon">💧</span><div>District extraction stage is a groundwater-pressure indicator, not a measurement of water available to a new facility.</div></div>
              <div class="insight"><span class="insight-icon">▥</span><div>Facility locations and district matches need site-level verification.</div></div>
              <div class="insight"><span class="insight-icon">🛡️</span><div>Facility-level withdrawal and consumption data are not yet available. Demand figures in this app are scenario estimates, not measurements.</div></div>
            </div>
            <div class="panel">
              <h3>How to explore</h3>
              <div class="muted">1. Zoom into a district.<br><br>2. Hover over district boundaries for extraction-stage evidence.<br><br>3. Hover over or click a facility marker for its screening details.<br><br>4. Open Facility Screening for the full record, the water demand scenario and the recommended investigation action.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ============================================================
# TAB 2: FACILITY SCREENING
# ============================================================
with tab_facility:
    st.markdown('<div class="section-kicker">Facility intelligence</div>', unsafe_allow_html=True)
    st.title("Facility Screening")
    st.write("Search the tracked facilities and inspect their groundwater signal, location confidence, investigation priority and a scenario estimate of water demand.")

    # ---- Water demand scenario controls -------------------------------
    st.markdown("#### Water demand scenario")
    s1, s2, s3 = st.columns([1, 1, 1.4])
    wue = s1.slider(
        "Water usage effectiveness (L/kWh)", 0.1, 3.0, 1.8, 0.1,
        help="Litres of water used per kWh of IT energy. Depends heavily on cooling design "
             "(air-cooled sites can be well below 1; evaporative cooling is higher). "
             "Replace the default with a figure you can cite.",
        key="fac_wue",
    )
    util = s2.slider(
        "Average IT utilisation (%)", 20, 100, 80, 5,
        help="Share of rated IT load drawn on average across the year.",
        key="fac_util",
    ) / 100
    s3.caption(
        "Demand (Ham/yr) = IT load (MW) × 1,000 × 8,760 h × utilisation × WUE ÷ 1,000 ÷ 10,000. "
        "This is a scenario estimate from assumed parameters, not measured withdrawal or consumption."
    )

    facilities_view = facilities.copy()
    facilities_view["est_demand_ham"] = est_water_demand_ham(facilities_view["it_load_mw"], util, wue)
    facilities_view["demand_share_pct"] = [
        demand_share_pct(d, n)
        for d, n in zip(facilities_view["est_demand_ham"], facilities_view["district_net_availability_ham"])
    ]

    # ---- Filters -------------------------------------------------------
    f1, f2, f3 = st.columns([1.4, 1, 1])
    search = f1.text_input("Search facility or operator", placeholder="e.g. STT, NTT, Siruseri")
    district_options = ["All districts"] + sorted(facilities_view["district"].dropna().astype(str).unique().tolist())
    district_filter = f2.selectbox("District", district_options)
    priority_options = ["All priorities"] + sorted(facilities_view["investigation_priority"].dropna().astype(str).unique().tolist())
    fac_priority_filter = f3.selectbox("Investigation priority", priority_options)

    filtered = facilities_view.copy()
    if search:
        mask = (
            filtered["name"].astype(str).str.contains(search, case=False, na=False)
            | filtered["operator"].astype(str).str.contains(search, case=False, na=False)
        )
        filtered = filtered[mask]
    if district_filter != "All districts":
        filtered = filtered[filtered["district"].astype(str) == district_filter]
    if fac_priority_filter != "All priorities":
        filtered = filtered[filtered["investigation_priority"].astype(str) == fac_priority_filter]

    st.caption(f"{len(filtered)} matching facilities")
    table_cols = [c for c in [
        "name", "operator", "district", "status", "it_load_mw",
        "extraction_stage_pct", "investigation_priority",
        "est_demand_ham", "demand_share_pct",
        "district_match_confidence", "coordinate_note",
    ] if c in filtered.columns]
    st.dataframe(
        filtered[table_cols],
        use_container_width=True,
        hide_index=True,
        height=300,
        column_config={
            "it_load_mw": st.column_config.NumberColumn("IT load (MW)", format="%.1f"),
            "extraction_stage_pct": st.column_config.NumberColumn("District stage (%)", format="%.1f"),
            "est_demand_ham": st.column_config.NumberColumn("Est. demand (Ham/yr)", format="%.2f"),
            "demand_share_pct": st.column_config.NumberColumn("Share of district net availability (%)", format="%.2f"),
        },
    )

    if not filtered.empty:
        names = filtered["name"].astype(str).tolist()
        chosen = st.selectbox("Inspect a facility", names, key="facility_detail_select")
        record = filtered[filtered["name"].astype(str) == chosen].iloc[0]

        st.markdown("### " + chosen)
        a, b, c, d = st.columns(4)
        a.metric("District", str(record.get("district", "Unknown")))
        b.metric("Extraction stage", fmt_pct(record.get("extraction_stage_pct")))
        c.metric("Priority", str(record.get("investigation_priority", "Unclassified")))
        d.metric("IT load", f"{fmt_num(record.get('it_load_mw'), 1)} MW" if pd.notna(record.get("it_load_mw")) else "Not reported")

        st.markdown("#### Scenario: facility demand vs district headroom")
        e1, e2, e3 = st.columns(3)
        demand = record.get("est_demand_ham")
        net_av = record.get("district_net_availability_ham")
        share = record.get("demand_share_pct")
        e1.metric("Est. annual demand", f"{fmt_num(demand, 2)} Ham" if pd.notna(demand) else "No IT load reported")
        e2.metric("District net future availability", f"{fmt_num(net_av, 0)} Ham" if pd.notna(net_av) else "Unavailable")
        if pd.notna(share):
            e3.metric("Share of district headroom", f"{share:.2f}%")
        elif pd.notna(net_av) and net_av <= 0:
            e3.metric("Share of district headroom", "No headroom")
        else:
            e3.metric("Share of district headroom", "Unavailable")
        if pd.notna(net_av) and net_av <= 0:
            st.error("CGWB reports no net future groundwater availability for this district. Any new groundwater demand would add to an already over-allocated resource.")
        st.caption(
            f"Assumes WUE {wue:.1f} L/kWh and {int(util * 100)}% utilisation. Change both above. "
            "District headroom is shared with all other users; this is not a plot-level water budget."
        )

        x, y = st.columns(2)
        with x:
            st.markdown("#### Screening evidence")
            st.write("**Groundwater signal:**", record.get("groundwater_signal", "Not available"))
            st.write("**District match confidence:**", record.get("district_match_confidence", "Not available"))
            st.write("**Coordinate quality:**", record.get("coordinate_note", "Not available"))
            st.write("**Decision reason:**", record.get("decision_reason", "Not available"))
        with y:
            st.markdown("#### Recommended next action")
            st.info(str(record.get("next_action", "Verify site location and water-source information.")))
            st.caption("This is a preliminary investigation priority, not a finding that the facility caused local water stress.")
    else:
        st.warning("No facilities match the selected filters.")

# ============================================================
# TAB 3: ALTERNATIVE SITE COMPARISON
# ============================================================
with tab_compare:
    st.markdown('<div class="section-kicker">Location intelligence</div>', unsafe_allow_html=True)
    st.title("Alternative Site Comparison")
    st.write("Compare two districts using available CGWB 2025 groundwater indicators. This is a screening comparison, not a site approval.")

    districts = sorted(groundwater["district"].dropna().astype(str).unique().tolist())
    if len(districts) >= 2:
        ca, cb = st.columns(2)
        district_a = ca.selectbox("Potential location A", districts, index=0)
        district_b = cb.selectbox("Potential location B", districts, index=1)

        if district_a == district_b:
            st.warning("Choose two different districts to compare.")
        else:
            row_a = groundwater[groundwater["district"].astype(str) == district_a].iloc[0]
            row_b = groundwater[groundwater["district"].astype(str) == district_b].iloc[0]
            indicator_defs = [
                ("Extraction stage (%)", "extraction_stage_pct", 2),
                ("Annual recharge (Ham)", "total_annual_recharge", 0),
                ("Annual extraction (Ham)", "total_extraction", 0),
                ("Net future availability (Ham)", "net_future_availability", 0),
                ("Annual extractable resource (Ham)", "annual_extractable_resource", 0),
            ]
            rows = []
            for label, col, decimals in indicator_defs:
                rows.append({
                    "Indicator": label,
                    district_a: fmt_num(row_a.get(col, pd.NA), decimals),
                    district_b: fmt_num(row_b.get(col, pd.NA), decimals),
                })
            st.markdown("### Groundwater indicators")
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

            stage_a = pd.to_numeric(pd.Series([row_a.get("extraction_stage_pct")]), errors="coerce").iloc[0]
            stage_b = pd.to_numeric(pd.Series([row_b.get("extraction_stage_pct")]), errors="coerce").iloc[0]
            if pd.notna(stage_a) and pd.notna(stage_b):
                if stage_a == stage_b:
                    st.info("Both districts have the same extraction-stage ratio.")
                else:
                    lower = district_a if stage_a < stage_b else district_b
                    st.info(f"{lower} has the lower district extraction-stage ratio in this dataset ({min(stage_a, stage_b):.2f}%).")
            else:
                st.warning("At least one district extraction-stage value is unavailable.")

            # ---- What-if: a hypothetical facility in each district -------
            st.markdown("### What if a facility were built here?")
            w1, w2, w3 = st.columns(3)
            new_mw = w1.slider("Proposed IT load (MW)", 1, 200, 20, 1, key="cmp_mw")
            cmp_wue = w2.slider("WUE (L/kWh)", 0.1, 3.0, 1.8, 0.1, key="cmp_wue")
            cmp_util = w3.slider("Utilisation (%)", 20, 100, 80, 5, key="cmp_util") / 100
            demand_new = est_water_demand_ham(new_mw, cmp_util, cmp_wue)

            what_if = []
            for dname, row in [(district_a, row_a), (district_b, row_b)]:
                net = pd.to_numeric(pd.Series([row.get("net_future_availability")]), errors="coerce").iloc[0]
                share = demand_share_pct(demand_new, net)
                what_if.append({
                    "District": dname,
                    "Est. facility demand (Ham/yr)": fmt_num(demand_new, 2),
                    "District net availability (Ham)": fmt_num(net, 0),
                    "Share of headroom": (
                        f"{share:.2f}%" if pd.notna(share)
                        else ("No headroom" if pd.notna(net) and net <= 0 else "Unavailable")
                    ),
                })
            st.dataframe(pd.DataFrame(what_if), use_container_width=True, hide_index=True)
            st.caption("Scenario arithmetic using assumed WUE and utilisation. It shows scale, not permission or feasibility.")

            st.warning(
                "A lower district extraction-stage ratio does not prove that water is available at a particular plot. "
                "Local source, water quality, seasonal reliability, competing demand, permissions and proposed facility water requirements must also be assessed."
            )
    else:
        st.error("The groundwater dataset needs at least two districts for comparison.")

# ============================================================
# TAB 4: EXPLAINABLE DECISION ENGINE
# ============================================================
with tab_engine:
    st.markdown('<div class="section-kicker">Transparent screening logic</div>', unsafe_allow_html=True)
    st.title("Explainable Decision Engine")
    st.write("Inspect the evidence and rule-based reasons behind each facility investigation priority. These are screening rules, not machine-learning predictions.")

    engine_cols = [c for c in [
        "name", "district", "extraction_stage_pct", "groundwater_signal",
        "district_match_confidence", "investigation_priority",
        "decision_reason", "coordinate_note", "next_action"
    ] if c in facilities.columns]
    engine_df = facilities[engine_cols].copy()
    engine_priority_filter = st.selectbox(
        "Filter by investigation priority",
        ["All"] + sorted(facilities["investigation_priority"].dropna().astype(str).unique().tolist()),
        key="engine_priority_filter",
    )
    if engine_priority_filter != "All":
        engine_df = engine_df[engine_df["investigation_priority"].astype(str) == engine_priority_filter]
    st.dataframe(
        engine_df, use_container_width=True, hide_index=True, height=360,
        column_config={
            "extraction_stage_pct": st.column_config.NumberColumn("District stage (%)", format="%.1f"),
        },
    )

    st.markdown("### How the screening should be interpreted")
    st.markdown(
        """
        - **P1:** strongest investigation signal in the current rule-based screening, generally associated with a district extraction stage above 100%.
        - **P2:** high extraction-stage signal, generally 90–100%.
        - **P3:** elevated extraction-stage signal, generally 70–90%.
        - **P4:** lower extraction-stage ratio in the available district data; this does not mean water abundance.
        - **Provisional:** location-to-district matching is uncertain and needs verification.
        - **Unclassified:** the required groundwater indicator is unavailable.
        """
    )
    st.markdown("### Water demand scenario (supporting estimate)")
    st.markdown(
        """
        The Facility Screening and Site Comparison tabs also show a **scenario estimate** of annual water demand:
        `IT load × 8,760 h × utilisation × WUE`, converted to hectare-metres (Ham) and compared with the district's CGWB
        net future availability. WUE and utilisation are user-set assumptions. The estimate does **not** change the
        P1–P4 priority; it gives a sense of scale next to the district headroom.
        """
    )
    st.warning(
        "The priority label does not estimate a data centre's water consumption or prove causal impact. "
        "Facility-level water withdrawal, consumption, source mix and WUE data are required for a stronger site assessment."
    )

# ============================================================
# FOOTER AND DATA CAVEATS
# ============================================================
st.divider()
st.caption(
    "Data Centre Water Sustainability Intelligence | Tamil Nadu prototype | "
    "CGWB Dynamic Ground Water Resources 2025 + community-maintained facility tracker. "
    "Not a regulatory clearance or substitute for a site-specific groundwater assessment."
)

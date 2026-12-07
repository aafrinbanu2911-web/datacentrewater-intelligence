
import json
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st


# ==================================================
# 1. APPLICATION CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Data Centre Water Intelligence",
    page_icon="💧",
    layout="wide"
)

# Your actual GitHub folder name
DATA_DIR = Path(__file__).parent / "water_app_data"


# ==================================================
# 2. LOAD DATASETS
# ==================================================

@st.cache_data
def load_data():

    facilities = pd.read_csv(
        DATA_DIR / "facility_screening.csv"
    )

    groundwater = pd.read_csv(
        DATA_DIR / "groundwater_districts.csv"
    )

    with open(
        DATA_DIR / "tamil_nadu_districts.geojson",
        "r",
        encoding="utf-8"
    ) as file:

        geojson = json.load(file)

    return facilities, groundwater, geojson


try:

    facilities, groundwater, geojson = load_data()

except Exception as error:

    st.error(f"Dataset loading failed: {error}")

    st.info(
        "Check that all three files are inside the "
        "water_app_data folder."
    )

    st.stop()


# ==================================================
# 3. DATA PREPARATION
# ==================================================

facilities.columns = facilities.columns.str.strip()
groundwater.columns = groundwater.columns.str.strip()

# Handle coordinate column names
if "latitude" not in facilities.columns and "lat" in facilities.columns:
    facilities["latitude"] = facilities["lat"]

if "longitude" not in facilities.columns and "lng" in facilities.columns:
    facilities["longitude"] = facilities["lng"]


# Convert numeric columns
numeric_columns = [
    "latitude",
    "longitude",
    "it_load_mw",
    "extraction_stage_pct"
]

for column in numeric_columns:

    if column in facilities.columns:

        facilities[column] = pd.to_numeric(
            facilities[column],
            errors="coerce"
        )

for column in [
    "extraction_stage_pct",
    "total_annual_recharge",
    "total_extraction",
    "net_future_availability"
]:

    if column in groundwater.columns:

        groundwater[column] = pd.to_numeric(
            groundwater[column],
            errors="coerce"
        )


# Ensure required facility columns exist
required_text_columns = [
    "name",
    "operator",
    "district",
    "status",
    "investigation_priority",
    "groundwater_signal",
    "district_match_confidence",
    "coordinate_note",
    "next_action",
    "decision_reason"
]

for column in required_text_columns:

    if column not in facilities.columns:

        facilities[column] = "Not available"


# Check essential columns
if "district" not in groundwater.columns:

    st.error("The groundwater dataset has no district column.")
    st.stop()

if "extraction_stage_pct" not in groundwater.columns:

    st.error("The groundwater dataset has no extraction-stage column.")
    st.stop()

if "name" not in facilities.columns:

    st.error("The facility dataset has no name column.")
    st.stop()


# ==================================================
# 4. HELPER FUNCTIONS
# ==================================================

def format_stage(value):

    if pd.isna(value):
        return "Unavailable"

    return f"{value:.2f}%"


def get_pressure_color(value):

    if pd.isna(value):
        return [150, 150, 150, 110]

    if value > 100:
        return [210, 55, 55, 140]

    if value >= 90:
        return [235, 145, 45, 140]

    if value >= 70:
        return [230, 195, 65, 140]

    return [55, 155, 100, 140]


def get_priority_color(priority):

    priority = str(priority).upper()

    if priority.startswith("P1"):
        return [210, 55, 55, 230]

    if priority.startswith("P2"):
        return [235, 145, 45, 230]

    if priority.startswith("P3"):
        return [230, 195, 65, 230]

    if priority.startswith("P4"):
        return [55, 155, 100, 230]

    return [130, 130, 130, 230]


# ==================================================
# 5. PREPARE MAP DATA
# ==================================================

# Add district colours to GeoJSON


# ==================================================
# 5. PREPARE MAP DATA
# ==================================================

# Standardise district names so the GeoJSON and CGWB
# datasets can be matched correctly.

district_aliases = {
    "kallakurichchi": "kallakurichi",
    "sivagangai": "sivaganga",
    "tiruvallur": "thiruvallur",
    "thoothukudi": "tuticorin",
    "kancheepuram": "kanchipuram"
}

def normalise_district(name):
    name = str(name).strip().lower()
    return district_aliases.get(name, name)


# Create a lookup from the CGWB groundwater dataset.
groundwater_lookup = {}

for _, row in groundwater.iterrows():
    key = normalise_district(row["district"])
    groundwater_lookup[key] = row.get("extraction_stage_pct")


# Attach CGWB extraction-stage values to GeoJSON features.
for feature in geojson["features"]:

    properties = feature.get("properties", {})

    district_name = properties.get("dtname", "")

    key = normalise_district(district_name)

    stage = groundwater_lookup.get(key)

    try:
        stage = float(stage) if pd.notna(stage) else float("nan")
    except (TypeError, ValueError):
        stage = float("nan")

    properties["extraction_stage_pct"] = (
        stage if pd.notna(stage) else None
    )

    properties["map_color"] = get_pressure_color(stage)

    feature["properties"] = properties


# Prepare facility map data.
map_facilities = facilities.dropna(
    subset=["latitude", "longitude"]
).copy()

map_facilities["priority_color"] = map_facilities[
    "investigation_priority"
].apply(get_priority_color)


# Report map data availability.
st.sidebar.caption(
    f"Districts mapped: {sum(
        1 for feature in geojson['features']
        if feature['properties'].get('extraction_stage_pct') is not None
    )} / {len(geojson['features'])}"
)

st.sidebar.caption(
    f"Facility coordinates available: {len(map_facilities)} / {len(facilities)}"
)





# ==================================================
# 6. SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("💧 Water Intelligence")

st.sidebar.caption(
    "Data Centre Water Sustainability Intelligence System"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Water Risk Map",
        "Facility Screening",
        "Compare Locations",
        "Methodology"
    ],
    index=1
)

st.sidebar.divider()

st.sidebar.caption(
    "Tamil Nadu Prototype | CGWB 2025"
)


# ==================================================
# 7. OVERVIEW PAGE
# ==================================================

if page == "Overview":

    st.title(
        "Data Centre Water Sustainability Intelligence"
    )

    st.write(
        """
        An evidence-based decision-support system designed
        to evaluate groundwater pressure around data-centre
        locations and compare potential development sites.
        """
    )

    total_facilities = len(facilities)

    operational = (
        facilities["status"]
        .astype(str)
        .str.lower()
        .eq("operational")
        .sum()
    )

    construction = (
        facilities["status"]
        .astype(str)
        .str.lower()
        .isin(["under_construction", "under construction"])
        .sum()
    )

    district_count = groundwater["district"].nunique()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Tracked Facilities",
        total_facilities
    )

    col2.metric(
        "Operational",
        int(operational)
    )

    col3.metric(
        "Under Construction",
        int(construction)
    )

    col4.metric(
        "Districts Covered",
        int(district_count)
    )

    st.divider()

    st.subheader("Project Objective")

    st.write(
        """
        To help evaluate whether available groundwater
        evidence indicates potential water-resource pressure
        around existing or proposed data-centre locations.
        """
    )

    st.subheader("Application Features")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown(
            """
            ### 🗺️ Interactive Water Risk Map

            Visualise district groundwater extraction
            stages and data-centre locations.

            ### 🏢 Facility Screening

            Inspect individual facilities, groundwater
            indicators and investigation priorities.
            """
        )

    with col2:

        st.markdown(
            """
            ### 📊 Alternative Site Comparison

            Compare groundwater indicators between
            potential development districts.

            ### 🔍 Explainable Decision Engine

            Understand why a location receives
            a particular investigation priority.
            """
        )

    st.divider()

    st.subheader("Important Notice")

    st.warning(
        """
        A high groundwater extraction stage does not prove
        that a data centre caused local water scarcity.

        Facility-level water withdrawal, consumption and
        Water Usage Effectiveness (WUE) data are not
        currently available in this prototype.
        """
    )


# ==================================================
# 8. WATER RISK MAP
# ==================================================

elif page == "Water Risk Map":

    st.title("Tamil Nadu Groundwater Pressure Map")

    st.write(
        """
        Explore district-level groundwater extraction
        indicators alongside tracked data-centre locations.
        """
    )

    district_layer = pdk.Layer(
        "GeoJsonLayer",
        data=geojson,
        stroked=True,
        filled=True,
        get_line_color=[70, 70, 70],
        get_line_width=1,
        line_width_min_pixels=1,
        get_fill_color="properties.map_color",
        pickable=True,
        auto_highlight=True
    )

    facility_layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_facilities,
        get_position="[longitude, latitude]",
        get_radius=3000,
        radius_min_pixels=4,
        radius_max_pixels=12,
        get_fill_color="priority_color",
        get_line_color=[255, 255, 255],
        line_width_min_pixels=1,
        pickable=True,
        auto_highlight=True
    )

    view = pdk.ViewState(
        latitude=11.0,
        longitude=78.5,
        zoom=6.2,
        pitch=0
    )

    tooltip = {
        "html": """
        <b>{name}</b><br/>
        Operator: {operator}<br/>
        District: {district}<br/>
        Status: {status}<br/>
        Investigation Priority: {investigation_priority}
        """,
        "style": {
            "backgroundColor": "white",
            "color": "black"
        }
    }

    deck = pdk.Deck(
        layers=[
            district_layer,
            facility_layer
        ],
        initial_view_state=view,
        tooltip=tooltip,
        map_style=None
    )

    st.pydeck_chart(
        deck,
        use_container_width=True
    )

    st.subheader("Map Legend")

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.markdown("🔴 Above 100%")
    col2.markdown("🟠 90–100%")
    col3.markdown("🟡 70–90%")
    col4.markdown("🟢 Below 70%")
    col5.markdown("⚪ Unavailable")

    st.caption(
        """
        District colours represent groundwater extraction-stage
        screening bands. Red facility markers indicate P1,
        orange P2, yellow P3 and green P4 priorities.
        Facility coordinates may be approximate.
        """
    )


# ==================================================
# 9. FACILITY SCREENING
# ==================================================

elif page == "Facility Screening":

    st.title("Facility Investigation Screening")

    search = st.text_input(
        "Search by facility or operator",
        placeholder="Example: STT, NTT, Chennai"
    )

    filtered = facilities.copy()

    if search:

        mask = (
            filtered["name"]
            .astype(str)
            .str.contains(
                search,
                case=False,
                na=False
            )
            |
            filtered["operator"]
            .astype(str)
            .str.contains(
                search,
                case=False,
                na=False
            )
        )

        filtered = filtered[mask]

    st.write(
        f"Facilities found: {len(filtered)}"
    )

    display_columns = [
        "name",
        "operator",
        "district",
        "status",
        "extraction_stage_pct",
        "investigation_priority"
    ]

    display_columns = [
        col for col in display_columns
        if col in filtered.columns
    ]

    st.dataframe(
        filtered[display_columns],
        use_container_width=True,
        hide_index=True
    )

    if not filtered.empty:

        selected = st.selectbox(
            "Select a facility for detailed screening",
            filtered["name"].astype(str).tolist()
        )

        record = filtered[
            filtered["name"].astype(str) == selected
        ].iloc[0]

        st.divider()

        st.subheader(selected)

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "District",
            str(record["district"])
        )

        col2.metric(
            "Groundwater Extraction Stage",
            format_stage(
                record.get("extraction_stage_pct")
            )
        )

        col3.metric(
            "Investigation Priority",
            str(record["investigation_priority"])
        )

        st.divider()

        st.subheader("Screening Evidence")

        st.write(
            "**Groundwater Signal:**",
            record["groundwater_signal"]
        )

        st.write(
            "**District Match Confidence:**",
            record["district_match_confidence"]
        )

        st.write(
            "**Coordinate Quality:**",
            record["coordinate_note"]
        )

        st.write(
            "**Decision Reason:**",
            record["decision_reason"]
        )

        st.info(
            "Recommended Next Action: "
            + str(record["next_action"])
        )

        st.caption(
            "This is a preliminary investigation priority, "
            "not a finding of facility-caused water stress."
        )


# ==================================================
# 10. COMPARE LOCATIONS
# ==================================================

elif page == "Compare Locations":

    st.title("Alternative Site Comparison")

    st.write(
        """
        Compare two potential Tamil Nadu locations
        using available official groundwater indicators.
        """
    )

    districts = sorted(
        groundwater["district"]
        .dropna()
        .unique()
        .tolist()
    )

    if len(districts) >= 2:

        col1, col2 = st.columns(2)

        district_a = col1.selectbox(
            "Proposed Location A",
            districts,
            index=0
        )

        district_b = col2.selectbox(
            "Proposed Location B",
            districts,
            index=1
        )

        if district_a == district_b:

            st.warning(
                "Please select two different districts."
            )

        else:

            row_a = groundwater[
                groundwater["district"] == district_a
            ].iloc[0]

            row_b = groundwater[
                groundwater["district"] == district_b
            ].iloc[0]

            indicators = [
                (
                    "Extraction Stage (%)",
                    "extraction_stage_pct"
                ),
                (
                    "Annual Recharge (Ham)",
                    "total_annual_recharge"
                ),
                (
                    "Annual Extraction (Ham)",
                    "total_extraction"
                ),
                (
                    "Net Future Availability (Ham)",
                    "net_future_availability"
                )
            ]

            comparison_rows = []

            for label, column in indicators:

                comparison_rows.append({
                    "Indicator": label,
                    district_a: row_a.get(column),
                    district_b: row_b.get(column)
                })

            comparison = pd.DataFrame(
                comparison_rows
            )

            st.subheader("Groundwater Comparison")

            st.dataframe(
                comparison,
                use_container_width=True,
                hide_index=True
            )

            stage_a = row_a["extraction_stage_pct"]
            stage_b = row_b["extraction_stage_pct"]

            st.subheader("Preliminary Interpretation")

            if pd.notna(stage_a) and pd.notna(stage_b):

                if stage_a < stage_b:

                    st.success(
                        f"{district_a} has a lower district "
                        "groundwater extraction ratio."
                    )

                elif stage_b < stage_a:

                    st.success(
                        f"{district_b} has a lower district "
                        "groundwater extraction ratio."
                    )

                else:

                    st.info(
                        "Both districts have the same extraction ratio."
                    )

            else:

                st.warning(
                    "One or both extraction-stage values are unavailable."
                )

            st.warning(
                """
                This is not a final site recommendation.

                A lower district extraction ratio does not prove
                water availability or establish site suitability.

                Local water sources, water quality, seasonality,
                competing demand and proposed facility water
                requirements must also be investigated.
                """
            )


# ==================================================
# 11. METHODOLOGY
# ==================================================

elif page == "Methodology":

    st.title("Methodology and Data Sources")

    st.subheader("1. Groundwater Data")

    st.markdown(
        """
        **Central Ground Water Board (CGWB)**

        National Compilation on Dynamic Ground Water
        Resources of India, 2025.

        Tamil Nadu district-wise groundwater assessment.
        """
    )

    st.link_button(
        "Visit Official CGWB Website",
        "https://cgwb.gov.in/en/ground-water-resource-assessment-0"
    )

    st.subheader("2. Data Centre Locations")

    st.markdown(
        """
        India Data Centre Watch community-maintained tracker.

        This dataset is not an official government
        data-centre register.
        """
    )

    st.link_button(
        "View Data Centre Tracker",
        "https://github.com/Ashwask/india-datacenter-watch"
    )

    st.subheader("3. Groundwater Screening Bands")

    st.markdown(
        """
        | Extraction Stage | Interpretation |
        |---|---|
        | Above 100% | Very high extraction signal |
        | 90–100% | High extraction signal |
        | 70–90% | Elevated extraction signal |
        | Below 70% | Lower extraction ratio |
        | Unavailable | Insufficient data |
        """
    )

    st.subheader("4. Limitations")

    st.markdown(
        """
        1. Groundwater indicators are district-level,
           not plot-level measurements.

        2. Facility coordinates may be approximate.

        3. Repeated coordinates require verification.

        4. IT load is not equivalent to water consumption.

        5. Facility-level water withdrawal and consumption
           data are not currently available.

        6. Investigation priorities are rule-based,
           not machine-learning predictions.

        7. A lower extraction stage does not prove
           water abundance.

        8. District-level comparison is preliminary
           and cannot replace a site-specific water assessment.
        """
    )


# ==================================================
# 12. FOOTER
# ==================================================

st.divider()

st.caption(
    """
    Data Centre Water Sustainability Intelligence System

    Tamil Nadu Prototype | Evidence-Based Decision Support

    Not a regulatory clearance or a substitute for
    a site-specific groundwater assessment.
    """
)

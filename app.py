from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

# -----------------------------------------------------------------------------
# Application configuration and portable project paths
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Waste Collection Analytics",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
DB_PATH = BASE_DIR / "database" / "waste_management.db"

# One consistent dark theme. Avoid repeated CSS overrides on individual pages.
st.markdown(
    """
    <style>
    .stApp { background: #101820; color: #F1F5F9; }
    [data-testid="stSidebar"] { background: #17212B; }
    [data-testid="stMetric"] {
        background: #243447;
        border: 1px solid #3B5068;
        padding: 18px 20px;
        border-radius: 12px;
    }
    [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {
        color: #D7E2EE !important;
        font-weight: 600 !important;
    }
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] div {
        color: #FFFFFF !important;
        font-size: 30px !important;
        font-weight: 700 !important;
    }
    .block-container { padding-top: 2rem; padding-bottom: 2rem; }
    h1, h2, h3 { color: #F8FAFC; }
    </style>
    """,
    unsafe_allow_html=True,
)

PLOTLY_TEMPLATE = "plotly_dark"


@st.cache_data

def load_data():
    """Load project CSV data from paths relative to this app.py file."""
    required_files = {
        "integrated_data": DATA_DIR / "integrated_data.csv",
        "routes": DATA_DIR / "routes.csv",
        "schedules": DATA_DIR / "schedules.csv",
        "pickups": DATA_DIR / "pickup_logs.csv",
    }
    missing = [str(path.relative_to(BASE_DIR)) for path in required_files.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing required project data file(s): " + ", ".join(missing))

    frames = {name: pd.read_csv(path) for name, path in required_files.items()}
    return frames["integrated_data"], frames["routes"], frames["schedules"], frames["pickups"]


try:
    integrated, routes, schedules, pickups = load_data()
except Exception as exc:
    st.error(f"Unable to load project data: {exc}")
    st.info("Check that the data folder is included alongside app.py in the deployed repository.")
    st.stop()

# Validate columns used by the application so errors are clear during deployment.
required_columns = {
    "pickup_id", "location", "status", "planned_weight_kg",
    "collected_weight_kg", "route_name",
}
missing_columns = required_columns.difference(integrated.columns)
if missing_columns:
    st.error("integrated_data.csv is missing columns: " + ", ".join(sorted(missing_columns)))
    st.stop()

# -----------------------------------------------------------------------------
# Navigation and shared header
# -----------------------------------------------------------------------------
st.sidebar.title("♻️ Waste Analytics")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Route Analytics", "Pickup Management", "Waste Analysis", "Reports"],
)
st.sidebar.markdown("---")
st.sidebar.caption("Waste Collection Analytics System")

st.title("♻️ Waste Collection Analytics")
st.caption("Smart Waste Monitoring and Route Performance System")

# Shared summary calculations
status = integrated["status"].astype(str).str.strip().str.lower()
total_pickups = len(integrated)
completed = int((status == "completed").sum())
missed = int((status == "missed").sum())
planned = float(pd.to_numeric(integrated["planned_weight_kg"], errors="coerce").fillna(0).sum())
collected = float(pd.to_numeric(integrated["collected_weight_kg"], errors="coerce").fillna(0).sum())
efficiency = (collected / planned * 100) if planned else 0.0

# -----------------------------------------------------------------------------
# DASHBOARD
# -----------------------------------------------------------------------------
if page == "Dashboard":
    st.subheader("Project Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Pickups", f"{total_pickups:,}")
    c2.metric("Completed Pickups", f"{completed:,}")
    c3.metric("Missed Pickups", f"{missed:,}")
    c4.metric("Collection Efficiency", f"{efficiency:.2f}%")

    st.markdown("### Waste Collection Summary")
    c1, c2 = st.columns(2)
    c1.metric("Planned Waste", f"{planned:,.0f} kg")
    c2.metric("Collected Waste", f"{collected:,.0f} kg")
    st.markdown("---")

    left, right = st.columns(2)
    with left:
        status_data = pd.DataFrame({"Status": ["Completed", "Missed"], "Count": [completed, missed]})
        fig = px.pie(status_data, names="Status", values="Count", title="Pickup Status Distribution", hole=0.45, template=PLOTLY_TEMPLATE)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        route_data = integrated.groupby("route_name", as_index=False)[["planned_weight_kg", "collected_weight_kg"]].sum()
        fig = px.bar(route_data, x="route_name", y=["planned_weight_kg", "collected_weight_kg"], barmode="group", title="Planned vs Collected Waste by Route", template=PLOTLY_TEMPLATE)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Recent Pickup Records")
    st.dataframe(integrated.head(10), use_container_width=True, hide_index=True)

# -----------------------------------------------------------------------------
# ROUTE ANALYTICS
# -----------------------------------------------------------------------------
elif page == "Route Analytics":
    st.subheader("Route Performance Analysis")
    route_summary = integrated.groupby("route_name", as_index=False).agg(
        Total_Pickups=("pickup_id", "count"),
        Planned_Waste=("planned_weight_kg", "sum"),
        Collected_Waste=("collected_weight_kg", "sum"),
    )
    route_summary["Efficiency (%)"] = (
        route_summary["Collected_Waste"] / route_summary["Planned_Waste"].replace(0, pd.NA) * 100
    ).fillna(0).round(2)
    st.dataframe(route_summary, use_container_width=True, hide_index=True)

    fig = px.bar(route_summary, x="route_name", y="Efficiency (%)", color="route_name", title="Collection Efficiency by Route", template=PLOTLY_TEMPLATE)
    st.plotly_chart(fig, use_container_width=True)
    fig = px.bar(route_summary, x="route_name", y=["Planned_Waste", "Collected_Waste"], barmode="group", title="Route-wise Waste Comparison", template=PLOTLY_TEMPLATE)
    st.plotly_chart(fig, use_container_width=True)

# -----------------------------------------------------------------------------
# PICKUP MANAGEMENT
# -----------------------------------------------------------------------------
elif page == "Pickup Management":
    st.subheader("Pickup Management")
    status_filter = st.selectbox("Filter by Status", ["All", "Completed", "Missed"])
    filtered = integrated.copy()
    if status_filter != "All":
        filtered = filtered[filtered["status"].astype(str).str.strip().str.lower() == status_filter.lower()]

    search = st.text_input("Search Pickup ID or Location")
    if search.strip():
        mask = (
            filtered["pickup_id"].astype(str).str.contains(search.strip(), case=False, na=False)
            | filtered["location"].astype(str).str.contains(search.strip(), case=False, na=False)
        )
        filtered = filtered[mask]

    st.caption(f"Showing {len(filtered)} of {total_pickups} pickup records")
    st.dataframe(filtered, use_container_width=True, hide_index=True)
    st.download_button(
        "Download Pickup Data",
        filtered.to_csv(index=False).encode("utf-8"),
        "pickup_data.csv",
        "text/csv",
    )

# -----------------------------------------------------------------------------
# WASTE ANALYSIS
# -----------------------------------------------------------------------------
elif page == "Waste Analysis":
    st.subheader("Waste Analysis")
    difference = planned - collected
    c1, c2, c3 = st.columns(3)
    c1.metric("Planned Waste", f"{planned:,.0f} kg")
    c2.metric("Collected Waste", f"{collected:,.0f} kg")
    c3.metric("Waste Shortfall", f"{difference:,.0f} kg")

    fig = px.histogram(integrated, x="collected_weight_kg", title="Distribution of Collected Waste", nbins=15, template=PLOTLY_TEMPLATE)
    st.plotly_chart(fig, use_container_width=True)
    fig = px.scatter(integrated, x="planned_weight_kg", y="collected_weight_kg", color="route_name", hover_data=["pickup_id", "location"], title="Planned vs Actual Waste", template=PLOTLY_TEMPLATE)
    st.plotly_chart(fig, use_container_width=True)

# -----------------------------------------------------------------------------
# REPORTS
# -----------------------------------------------------------------------------
elif page == "Reports":
    st.subheader("Project Reports")
    report_files = ["exceptions.csv", "route_performance.csv"]
    for filename in report_files:
        report_path = REPORTS_DIR / filename
        if report_path.is_file():
            report = pd.read_csv(report_path)
            st.markdown(f"### {filename}")
            st.dataframe(report, use_container_width=True, hide_index=True)
            st.download_button(
                f"Download {filename}",
                report.to_csv(index=False).encode("utf-8"),
                filename,
                "text/csv",
                key=f"download_{filename}",
            )
        else:
            st.warning(f"Report file not found: {filename}")

    st.markdown("### Database Connection")
    if DB_PATH.is_file():
        try:
            with sqlite3.connect(DB_PATH) as connection:
                table_count = connection.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
                ).fetchone()[0]
            st.success(f"SQLite database connected successfully ({table_count} tables found).")
        except sqlite3.Error as exc:
            st.error(f"Database connection error: {exc}")
    else:
        st.warning("SQLite database file was not found in the database folder.")

# -----------------------------------------------------------------------------
# FOOTER
# -----------------------------------------------------------------------------
st.markdown("---")
st.caption("Waste Collection Analytics | Python | Streamlit | Plotly")

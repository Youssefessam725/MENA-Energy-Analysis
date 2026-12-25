"""Dashboard for the MENA electricity dataset.

Run:  streamlit run app.py
It reads the files the pipeline produces (project folder or a zip of it).
"""
import io
import os
import zipfile
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="MENA Electricity 2004–2024", page_icon="⚡", layout="wide")

DEFAULT_ROOT = os.environ.get("PROJECT_ROOT", str(Path(__file__).resolve().parent))

METRICS = {
    "Generation (TWh)": "electricity_generation_twh",
    "Demand (TWh)": "electricity_demand_twh",
    "Demand per person (kWh)": "electricity_demand_per_capita_kwh",
    "Generation per person (kWh)": "electricity_generation_per_capita_kwh",
    "Renewables share (%)": "renewables_share_elec",
    "Fossil share (%)": "fossil_share_elec",
}


def read_csv(name, zip_bytes, root):
    """Return a project CSV as a DataFrame, or None if it is not there."""
    try:
        if zip_bytes:
            with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
                # Zips made on Windows may use backslashes.
                match = next((n for n in z.namelist() if n.replace("\\", "/").endswith(name)), None)
                return pd.read_csv(z.open(match)) if match else None
        path = Path(root) / name
        return pd.read_csv(path) if path.exists() else None
    except (zipfile.BadZipFile, pd.errors.EmptyDataError):
        return None


def line_chart(df, col, title):
    return (alt.Chart(df.dropna(subset=[col])).mark_line(point=True)
            .encode(x=alt.X("year:O", title="Year"), y=alt.Y(f"{col}:Q", title=title),
                    color=alt.Color("country_name:N", title="Country"),
                    tooltip=["country_name", "year", alt.Tooltip(f"{col}:Q", format=",.2f")])
            .properties(height=420))


# ---------------- data source ----------------
st.sidebar.header("Data")
upload = st.sidebar.file_uploader("Project zip (optional)", type="zip")
root = st.sidebar.text_input("Or project folder", DEFAULT_ROOT)
zip_bytes = upload.getvalue() if upload else None

main = read_csv("data/final/mena_electricity_dataset.csv", zip_bytes, root)
st.title("MENA electricity, 2004–2024")
if main is None:
    st.info("No data found. Run: python -m src.pipeline --download")
    st.stop()

mix = read_csv("data/final/electricity_mix_long.csv", zip_bytes, root)
compare = read_csv("data/final/owid_eia_source_comparison.csv", zip_bytes, root)
summary = read_csv("data/final/country_year_summary.csv", zip_bytes, root)
validation = read_csv("reports/validation_report.csv", zip_bytes, root)

countries = sorted(main["country_name"].unique())
first, last = int(main["year"].min()), int(main["year"].max())

tab_over, tab_country, tab_cmp, tab_src, tab_data = st.tabs(
    ["Overview", "Country profile", "Compare countries", "OWID vs EIA", "Data and quality"])

# ---------------- overview ----------------
with tab_over:
    year = st.slider("Year", first, last, last)
    metric = st.selectbox("Indicator", [k for k, v in METRICS.items() if v in main])
    col = METRICS[metric]
    now = main[main["year"] == year]
    a, b, c = st.columns(3)
    a.metric("Total generation (TWh)", f"{now['electricity_generation_twh'].sum(min_count=1):,.0f}")
    a_demand = now["electricity_demand_twh"].sum(min_count=1)
    b.metric("Total demand (TWh)", f"{a_demand:,.0f}")
    c.metric("Countries with data", int(now[col].notna().sum()))
    st.altair_chart(
        alt.Chart(now.dropna(subset=[col])).mark_bar().encode(
            x=alt.X(f"{col}:Q", title=metric), y=alt.Y("country_name:N", sort="-x", title=None),
            tooltip=["country_name", alt.Tooltip(f"{col}:Q", format=",.2f")]).properties(height=480),
        width="stretch")

# ---------------- country profile ----------------
with tab_country:
    country = st.selectbox("Country", countries, index=countries.index("Egypt") if "Egypt" in countries else 0)
    one = main[main["country_name"] == country]
    st.subheader("Generation (TWh)")
    st.altair_chart(line_chart(one, "electricity_generation_twh", "TWh"), width="stretch")
    if mix is not None:
        st.subheader("Energy mix (% of generation)")
        st.altair_chart(
            alt.Chart(mix[mix["country_name"] == country]).mark_area().encode(
                x=alt.X("year:O", title="Year"), y=alt.Y("share_percent:Q", title="%"),
                color=alt.Color("energy_source:N", title="Source"),
                tooltip=["year", "energy_source", "share_percent"]).properties(height=420),
            width="stretch")
    if summary is not None and "tariff_value_sar" in summary:
        tariff = summary[(summary["country_name"] == country)].dropna(subset=["tariff_value_sar"])
        if not tariff.empty:
            st.subheader("Residential tariff, slab 1-1000 (SAR)")
            st.line_chart(tariff, x="year", y="tariff_value_sar")

# ---------------- compare ----------------
with tab_cmp:
    picked = st.multiselect("Countries", countries,
                            [c for c in ["Egypt", "Saudi Arabia", "Turkey"] if c in countries])
    name = st.selectbox("Indicator", [k for k, v in METRICS.items() if v in main], key="cmp_metric")
    if picked:
        st.altair_chart(line_chart(main[main["country_name"].isin(picked)], METRICS[name], name),
                        width="stretch")
    else:
        st.info("Pick at least one country.")

# ---------------- sources ----------------
with tab_src:
    if compare is None:
        st.info("No comparison file. Run the pipeline first.")
    else:
        flagged = compare[compare["pct_diff"] > 5]
        a, b, c = st.columns(3)
        a.metric("Matched country-years", len(compare))
        b.metric("Mean difference", f"{compare['pct_diff'].mean():.2f}%")
        c.metric("Rows over 5%", len(flagged))
        means = compare.groupby("country_name", as_index=False)["pct_diff"].mean()
        st.altair_chart(
            alt.Chart(means).mark_bar().encode(
                x=alt.X("pct_diff:Q", title="Mean difference (%)"),
                y=alt.Y("country_name:N", sort="-x", title=None),
                tooltip=["country_name", alt.Tooltip("pct_diff:Q", format=".2f")]).properties(height=480),
            width="stretch")
        st.subheader("Rows over 5%")
        st.dataframe(flagged.sort_values("pct_diff", ascending=False), hide_index=True)

# ---------------- data and quality ----------------
with tab_data:
    if validation is not None:
        st.subheader("Validation checks")
        st.dataframe(validation, hide_index=True)
    st.subheader("Dataset")
    chosen = st.multiselect("Filter by country", countries)
    years = st.slider("Years", first, last, (first, last))
    view = main[main["year"].between(*years)]
    if chosen:
        view = view[view["country_name"].isin(chosen)]
    st.dataframe(view, hide_index=True)
    st.download_button("Download these rows (CSV)", view.to_csv(index=False).encode("utf-8"),
                       "mena_filtered.csv", "text/csv")

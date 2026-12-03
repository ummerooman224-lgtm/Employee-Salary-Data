from pathlib import Path
from io import BytesIO

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Employee Salary Insights", page_icon="💼", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:#f4f7fb;}
.block-container {max-width:1450px;padding-top:1.5rem;}
.hero {padding:1.45rem 1.8rem;border-radius:18px;background:linear-gradient(115deg,#14243b,#17485d 65%,#147d78);color:white;margin-bottom:1rem;}
.hero h1 {color:white;font-family:Manrope,sans-serif;margin:0;font-size:2rem;}
.hero p {color:#d5e7ec;margin:.35rem 0 0;}
[data-testid="stMetric"] {background:white;border:1px solid #e5ebf2;padding:14px 17px;border-radius:14px;box-shadow:0 3px 14px #10223a0a;}
.note {background:#e9f5f3;border-left:4px solid #18a999;padding:12px 16px;border-radius:8px;color:#234b53;}
h2,h3 {font-family:Manrope,sans-serif;color:#14243b;}
</style>
""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>Employee Salary Insights</h1><p>Explore pay patterns, workforce mix, and salary benchmarks across your employee dataset.</p></div>', unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def load_data(content: bytes) -> pd.DataFrame:
    return pd.read_csv(BytesIO(content))

app_dir = Path(__file__).resolve().parent
local_csv = app_dir / "employee_ml_practice_dataset-v2.csv"
with st.sidebar:
    st.header("Dataset & filters")
    upload = st.file_uploader("Upload employee CSV", type="csv")
    if upload is not None:
        try:
            original = load_data(upload.getvalue())
            source_name = upload.name
        except Exception as exc:
            st.error(f"CSV read nahi ho saki: {exc}")
            st.stop()
    elif local_csv.exists():
        original = load_data(local_csv.read_bytes())
        source_name = local_csv.name
    else:
        original = None

if original is None:
    st.info("Dashboard ke liye CSV upload karein. Local use ke liye `employee_ml_practice_dataset-v2.csv` ko app.py ke paas rakhein.")
    st.markdown("Expected fields: `Employee_ID`, `Age`, `Gender`, `Education_Level`, `City`, `Department`, `Experience_Years`, `Performance_Rating`, `Projects_Completed`, `Monthly_Hours`, `Job_Satisfaction`, `Monthly_Salary`, `Attrition`.")
    st.stop()

# Normalize input and guard optional fields.
df = original.copy()
df.columns = df.columns.astype(str).str.strip()
required = ["Monthly_Salary"]
missing = [name for name in required if name not in df.columns]
if missing:
    st.error("Required column missing: " + ", ".join(missing))
    st.stop()
for col in ["Age", "Experience_Years", "Performance_Rating", "Projects_Completed", "Monthly_Hours", "Job_Satisfaction", "Monthly_Salary"]:
    if col in df:
        df[col] = pd.to_numeric(df[col], errors="coerce")
for col, fallback in [("Department", "Unknown"), ("Education_Level", "Unknown"), ("City", "Unknown"), ("Gender", "Unknown"), ("Attrition", "Unknown")]:
    if col not in df:
        df[col] = fallback
    df[col] = df[col].fillna(fallback).astype(str).str.strip()
df = df.dropna(subset=["Monthly_Salary"]).copy()

with st.sidebar:
    departments = sorted(df.Department.unique())
    education_levels = sorted(df.Education_Level.unique())
    cities = sorted(df.City.unique())
    selected_departments = st.multiselect("Department", departments, default=departments)
    selected_education = st.multiselect("Education", education_levels, default=education_levels)
    selected_cities = st.multiselect("City", cities, default=cities)
    if "Experience_Years" in df and df.Experience_Years.notna().any():
        max_years = int(np.ceil(df.Experience_Years.max()))
        exp_range = st.slider("Experience (years)", 0, max(1, max_years), (0, max(1, max_years)))
    else:
        exp_range = None
    st.caption(f"Source: {source_name} · {len(df):,} valid salary records")

filtered = df[df.Department.isin(selected_departments) & df.Education_Level.isin(selected_education) & df.City.isin(selected_cities)].copy()
if exp_range is not None:
    filtered = filtered[filtered.Experience_Years.between(*exp_range)]
if filtered.empty:
    st.warning("In filters ke liye records nahi mile. Sidebar filters adjust karein.")
    st.stop()

median_salary = filtered.Monthly_Salary.median()
avg_salary = filtered.Monthly_Salary.mean()
headcount = len(filtered)
mean_exp = filtered.Experience_Years.mean() if "Experience_Years" in filtered else np.nan
attrition_rate = filtered.Attrition.astype(str).str.casefold().eq("yes").mean() * 100

cards = st.columns(4)
cards[0].metric("Employees", f"{headcount:,}")
cards[1].metric("Median monthly salary", f"Rs. {median_salary:,.0f}")
cards[2].metric("Average monthly salary", f"Rs. {avg_salary:,.0f}")
cards[3].metric("Average experience", f"{mean_exp:.1f} years" if pd.notna(mean_exp) else "—")

st.subheader("At a glance")
top_dept = filtered.groupby("Department").Monthly_Salary.median().idxmax()
top_city = filtered.groupby("City").Monthly_Salary.median().idxmax()
ins = st.columns(3)
ins[0].markdown(f"**Highest median pay by department**  \n{top_dept}: Rs. {filtered.groupby('Department').Monthly_Salary.median().max():,.0f} per month")
ins[1].markdown(f"**Highest median pay by city**  \n{top_city}: Rs. {filtered.groupby('City').Monthly_Salary.median().max():,.0f} per month")
ins[2].markdown(f"**Attrition in selection**  \n{attrition_rate:.1f}% of filtered records are marked as attrition")

left, right = st.columns(2)
with left:
    st.subheader("Monthly salary by department")
    dept = filtered.groupby("Department", as_index=False).agg(Median_Salary=("Monthly_Salary", "median"), Employees=("Monthly_Salary", "size"))
    chart = alt.Chart(dept).mark_bar(cornerRadiusEnd=5, color="#18a999").encode(
        x=alt.X("Median_Salary:Q", title="Median monthly salary (Rs.)", axis=alt.Axis(format=",.0f")),
        y=alt.Y("Department:N", sort="-x", title=None),
        tooltip=[alt.Tooltip("Department:N"), alt.Tooltip("Median_Salary:Q", format=",.0f"), alt.Tooltip("Employees:Q")],
    ).properties(height=300)
    st.altair_chart(chart, width="stretch")
with right:
    st.subheader("Salary distribution")
    hist = alt.Chart(filtered).mark_bar(color="#547aa5", opacity=.85).encode(
        x=alt.X("Monthly_Salary:Q", bin=alt.Bin(maxbins=24), title="Monthly salary (Rs.)", axis=alt.Axis(format=",.0f")),
        y=alt.Y("count():Q", title="Employees"),
        tooltip=[alt.Tooltip("count():Q", title="Employees")],
    ).properties(height=300)
    st.altair_chart(hist, width="stretch")

st.subheader("Compare employee groups")
tab1, tab2, tab3 = st.tabs(["Education & city", "Experience & performance", "Employee records"])
with tab1:
    a, b = st.columns(2)
    edu = filtered.groupby("Education_Level", as_index=False).agg(Median_Salary=("Monthly_Salary", "median"), Employees=("Monthly_Salary", "size"))
    edu_chart = alt.Chart(edu).mark_bar(color="#4c78a8", cornerRadiusEnd=4).encode(x=alt.X("Median_Salary:Q", title="Median salary (Rs.)", axis=alt.Axis(format=",.0f")), y=alt.Y("Education_Level:N", sort="-x", title=None), tooltip=["Education_Level", alt.Tooltip("Median_Salary:Q", format=",.0f"), "Employees"]).properties(height=250)
    a.altair_chart(edu_chart, width="stretch")
    city = filtered.groupby("City", as_index=False).agg(Median_Salary=("Monthly_Salary", "median"), Employees=("Monthly_Salary", "size"))
    city_chart = alt.Chart(city).mark_bar(color="#f2b84b", cornerRadiusEnd=4).encode(x=alt.X("Median_Salary:Q", title="Median salary (Rs.)", axis=alt.Axis(format=",.0f")), y=alt.Y("City:N", sort="-x", title=None), tooltip=["City", alt.Tooltip("Median_Salary:Q", format=",.0f"), "Employees"]).properties(height=250)
    b.altair_chart(city_chart, width="stretch")
with tab2:
    if {"Experience_Years", "Performance_Rating"}.issubset(filtered.columns):
        scatter = alt.Chart(filtered.dropna(subset=["Experience_Years", "Performance_Rating"])).mark_circle(size=65, opacity=.65).encode(x=alt.X("Experience_Years:Q", title="Experience (years)"), y=alt.Y("Monthly_Salary:Q", title="Monthly salary (Rs.)", axis=alt.Axis(format=",.0f")), color=alt.Color("Department:N"), tooltip=["Department", "Education_Level", alt.Tooltip("Experience_Years:Q", format=".1f"), alt.Tooltip("Performance_Rating:Q", format=".1f"), alt.Tooltip("Monthly_Salary:Q", format=",.0f")]).properties(height=380)
        st.altair_chart(scatter, width="stretch")
        if "Performance_Rating" in filtered:
            rating = filtered.groupby("Performance_Rating", as_index=False).agg(Median_Salary=("Monthly_Salary", "median"), Employees=("Monthly_Salary", "size"))
            st.dataframe(rating.style.format({"Median_Salary": "Rs. {:,.0f}"}), width="stretch", hide_index=True)
    else:
        st.info("Experience aur performance analysis ke liye Experience_Years aur Performance_Rating columns chahiye.")
with tab3:
    st.caption("Sensitive employee-level data is shown only for the filtered session. Review access controls before sharing the dashboard.")
    st.download_button("Download filtered CSV", filtered.to_csv(index=False).encode("utf-8"), "filtered_employee_salary.csv", "text/csv")
    st.dataframe(filtered, width="stretch", hide_index=True)

st.caption("Salary figures are descriptive summaries of the uploaded records; they are not an individual salary prediction.")

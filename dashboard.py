# -*- coding: utf-8 -*-
"""
Created on Mon Nov 30 19:20:45 2026

@author: JAYNA SINHA
"""

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="India Census 2011", layout="wide")
st.title("India Census 2011: District Dashboard")

#Shorten big numbers
def short_number(n):
    if n >= 1e9:
        return f"{n / 1e9:.2f}B"
    if n >= 1e6:
        return f"{n / 1e6:.1f}M"
    if n >= 1e3:
        return f"{n / 1e3:.1f}K"
    return f"{n:,}"

#Load and prepare data
@st.cache_data
def load_data():
    raw = pd.read_csv("india-districts-census-2011.csv")
    df = pd.DataFrame({
        "State": raw["State name"].str.title(),
        "District": raw["District name"],
        "Population": raw["Population"],
        "Literate": raw["Literate"],
        "Households": raw["Households"],
        "Internet HH": raw["Households_with_Internet"],
        "Computer HH": raw["Households_with_Computer"],
        "Male": raw["Male"],
        "Female": raw["Female"],
        "Male Literate": raw["Male_Literate"],
        "Female Literate": raw["Female_Literate"],
        "Urban HH": raw["Urban_Households"],
    })
    df["Literacy rate (%)"] = raw["Literate"] / raw["Population"] * 100
    df["Male literacy (%)"] = raw["Male_Literate"] / raw["Male"] * 100
    df["Female literacy (%)"] = raw["Female_Literate"] / raw["Female"] * 100
    df["Sex ratio (females per 1000 males)"] = raw["Female"] / raw["Male"] * 1000
    df["Internet households (%)"] = raw["Households_with_Internet"] / raw["Households"] * 100
    df["Computer households (%)"] = raw["Households_with_Computer"] / raw["Households"] * 100
    df["Urban households (%)"] = raw["Urban_Households"] / raw["Households"] * 100
    return df


data = load_data()
rates = ["Literacy rate (%)", "Male literacy (%)", "Female literacy (%)",
         "Sex ratio (females per 1000 males)", "Internet households (%)",
         "Computer households (%)", "Urban households (%)"]

#Sidebar filters
st.sidebar.header("Filters")
all_states = sorted(data["State"].unique())

#By Default All States Selected
if "states" not in st.session_state:
    st.session_state["states"] = all_states

#Defining Function of Sidebar Buttons
def select_all():
    st.session_state["states"] = all_states

def deselect_all():
    st.session_state["states"] = []

#Sidebar Buttons
b1, b2 = st.sidebar.columns(2)
b1.button("Select all", on_click=select_all)
b2.button("Deselect all", on_click=deselect_all)

states = st.sidebar.multiselect("States / UTs", all_states, key="states")

#Population presets 
presets = {
    "All districts": (0, 12_000_000),
    "Under 10 lakh": (0, 1_000_000),
    "10 to 20 lakh": (1_000_000, 2_000_000),
    "20 to 30 lakh": (2_000_000, 3_000_000),
    "30 to 50 lakh": (3_000_000, 5_000_000),
    "50 lakh and above": (5_000_000, 12_000_000),
}
choice = st.sidebar.selectbox("Population preset", list(presets))

#Sidebar Slider
pop_min, pop_max = st.sidebar.slider(
    "Fine-tune population range", 0, 12_000_000, value=presets[choice], step=100_000
)
st.sidebar.caption(
    f"Showing districts with {pop_min / 100_000:.0f} to {pop_max / 100_000:.0f} lakh people"
)

#Very Important Indexing 
df = data[
    (data["State"].isin(states))
    & (data["Population"] >= pop_min)
    & (data["Population"] <= pop_max)
]

if df.empty:
    st.warning("No districts match these filters. Please widen them.")
    st.stop()

#Metric cards
c1, c2 = st.columns(2)
c1.metric("Districts shown", df.shape[0])
c2.metric("Total population", short_number(df["Population"].sum()))

#Tabs
tab1, tab2, tab3, tab4 = st.tabs(["📊 Histogram", "🔵 Compare two measures", "🏆 Top / Bottom districts", "🗺️ State summary"])

with tab1:
    col = st.selectbox("Choose a measure", rates)
    bins = st.slider("Number of bins", 5, 60, 25)

    #Dynamic Metric Cards
    highest = df.loc[df[col].idxmax()]
    lowest = df.loc[df[col].idxmin()]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(f"Average {col}", f"{df[col].mean():.1f}")
    m2.metric(f"Median {col}", f"{df[col].median():.1f}")
    m3.metric(f"Highest {col}", f"{highest[col]:.1f}")
    m3.caption(f"{highest['District']}, {highest['State']}")
    m4.metric(f"Lowest {col}", f"{lowest[col]:.1f}")
    m4.caption(f"{lowest['District']}, {lowest['State']}")

    fig = px.histogram(df, x=col, nbins=bins, marginal="box", hover_name="District")
    fig.update_layout(yaxis_title="Number of districts")
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    a, b = st.columns(2)
    x_axis = a.selectbox("X axis", rates, index=0)
    y_axis = b.selectbox("Y axis", rates, index=4)
    fig = px.scatter(df, x=x_axis, y=y_axis, size="Population", color="State",
                     hover_name="District", size_max=30)
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Each bubble is a district; bigger bubble = larger population. Hover to see the district.")

with tab3:
    a, b, c = st.columns(3)
    measure = a.selectbox("Measure", rates, key="rank_measure")
    order = b.radio("Show", ["Highest 10", "Lowest 10"], horizontal=True)
    if order == "Highest 10":
        top = df.nlargest(10, measure)
    else:
        top = df.nsmallest(10, measure)

    #Dynamic Metric Cards
    best = df.loc[df[measure].idxmax()]
    worst = df.loc[df[measure].idxmin()]
    k1, k2, k3 = st.columns(3)
    k1.metric(f"Highest {measure}", f"{best[measure]:.1f}")
    k1.caption(f"{best['District']}, {best['State']}")
    k2.metric(f"Lowest {measure}", f"{worst[measure]:.1f}")
    k2.caption(f"{worst['District']}, {worst['State']}")
    k3.metric(f"Average {measure}", f"{df[measure].mean():.1f}")

    fig = px.bar(top, x=measure, y="District", orientation="h", hover_data=["State"])
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    # Add up the counts per state first, then calculate every rate from the totals
    s = df.groupby("State")[["Population", "Male", "Female", "Literate", "Male Literate",
                             "Female Literate", "Households", "Internet HH", "Computer HH", "Urban HH"]].sum()
    summary = pd.DataFrame({
        "Population": s["Population"],
        "Literacy rate (%)": s["Literate"] / s["Population"] * 100,
        "Male literacy (%)": s["Male Literate"] / s["Male"] * 100,
        "Female literacy (%)": s["Female Literate"] / s["Female"] * 100,
        "Sex ratio (females per 1000 males)": s["Female"] / s["Male"] * 1000,
        "Internet households (%)": s["Internet HH"] / s["Households"] * 100,
        "Computer households (%)": s["Computer HH"] / s["Households"] * 100,
        "Urban households (%)": s["Urban HH"] / s["Households"] * 100,
    })

    # Choose which measures (columns) to show
    summary_cols = ["Population"] + rates

    if "summary_cols" not in st.session_state:
        st.session_state["summary_cols"] = summary_cols

    def select_all_measures():
        st.session_state["summary_cols"] = summary_cols

    def deselect_all_measures():
        st.session_state["summary_cols"] = []

    p1, p2 = st.columns(2)
    p1.button("Select all measures", on_click=select_all_measures, key="measures_all")
    p2.button("Deselect all measures", on_click=deselect_all_measures, key="measures_none")
    chosen = st.multiselect("Measures to show", summary_cols, key="summary_cols")
    decimals = st.radio("Decimal places", [0, 1, 2], horizontal=True)

    if not chosen:
        st.info("Pick at least one measure to see the state summary.")
    else:
        # ort by the first chosen measure, biggest first
        view = summary[chosen].sort_values(chosen[0], ascending=False)
        #Commas and Decimals
        formats = {c: ("{:,}" if c == "Population" else f"{{:.{decimals}f}}") for c in view.columns}
        st.dataframe(view.style.format(formats), use_container_width=True, height=450)
        st.download_button("Download this table (CSV)", view.round(decimals).to_csv(), file_name="state_summary.csv")
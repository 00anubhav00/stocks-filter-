import streamlit as st
import pandas as pd
import numpy as np

# -----------------------------
# Load Data
# -----------------------------
@st.cache_data
def load_data():
    return pd.read_csv("nse_list_with_info_enriched.csv")

df = load_data()

# -----------------------------
# Utility for safe sliders
# -----------------------------
def safe_slider(df, col, label):
    if col not in df.columns:
        return None, None
    series = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    if series.empty:
        return None, None
    min_val, max_val = float(series.min()), float(series.max())
    return st.sidebar.slider(label, min_val, max_val, (min_val, max_val))


# -----------------------------
# Sidebar Filters
# -----------------------------
st.sidebar.header("Filters")

mcap_min, mcap_max = safe_slider(df, "MarketCap", "Market Cap")
pe_min, pe_max = safe_slider(df, "PE_Ratio", "PE Ratio")
days_min, days_max = safe_slider(df, "TotalDays", "Total Days")
cagr_min, cagr_max = safe_slider(df, "CAGR", "CAGR (%)")
chgvol_min, chgvol_max = safe_slider(df, "%ChangeVolume", "% Change Volume")

# Return columns
return_cols = ["Return_5D", "Return_22D", "Return_66D", "Return_126D", "Return_252D"]
return_sliders = {}
for col in return_cols:
    rmin, rmax = safe_slider(df, col, col)
    return_sliders[col] = (rmin, rmax)

sector_filter = st.sidebar.multiselect("Sector", options=df["Sector"].dropna().unique())
industry_filter = st.sidebar.multiselect("Industry", options=df["Industry"].dropna().unique())

indicator_filter = st.sidebar.selectbox(
    "Indicator Condition",
    [
        "None",
        "Close < 50 SMA",
        "Close < 100 SMA",
        "Close < 50 and 100 SMA",
        "Close between 50 and 100 SMA (50 > 100)",
        "Close between 50 and 100 SMA (50 < 100)",
        "Close > 50 SMA",
        "Close > 100 SMA",
        "Close > 50 and 100 SMA",
    ],
)


# -----------------------------
# Apply Filters
# -----------------------------
filtered = df.copy()

if mcap_min is not None:
    filtered = filtered[(filtered["MarketCap"] >= mcap_min) & (filtered["MarketCap"] <= mcap_max)]
if pe_min is not None:
    filtered = filtered[(filtered["PE_Ratio"] >= pe_min) & (filtered["PE_Ratio"] <= pe_max)]
if days_min is not None:
    filtered = filtered[(filtered["TotalDays"] >= days_min) & (filtered["TotalDays"] <= days_max)]
if cagr_min is not None:
    filtered = filtered[(filtered["CAGR"] >= cagr_min) & (filtered["CAGR"] <= cagr_max)]
if chgvol_min is not None:
    filtered = filtered[(filtered["%ChangeVolume"] >= chgvol_min) & (filtered["%ChangeVolume"] <= chgvol_max)]

for col, (rmin, rmax) in return_sliders.items():
    if rmin is not None:
        filtered = filtered[(filtered[col] >= rmin) & (filtered[col] <= rmax)]

if sector_filter:
    filtered = filtered[filtered["Sector"].isin(sector_filter)]
if industry_filter:
    filtered = filtered[filtered["Industry"].isin(industry_filter)]

# Indicator logic
if indicator_filter != "None":
    if indicator_filter == "Close < 50 SMA":
        filtered = filtered[filtered["Close"] < filtered["SMA_50"]]
    elif indicator_filter == "Close < 100 SMA":
        filtered = filtered[filtered["Close"] < filtered["SMA_100"]]
    elif indicator_filter == "Close < 50 and 100 SMA":
        filtered = filtered[(filtered["Close"] < filtered["SMA_50"]) & (filtered["Close"] < filtered["SMA_100"])]
    elif indicator_filter == "Close between 50 and 100 SMA (50 > 100)":
        filtered = filtered[
            (filtered["Close"] > filtered["SMA_50"])
            & (filtered["Close"] < filtered["SMA_100"])
            & (filtered["SMA_50"] > filtered["SMA_100"])
        ]
    elif indicator_filter == "Close between 50 and 100 SMA (50 < 100)":
        filtered = filtered[
            (filtered["Close"] > filtered["SMA_50"])
            & (filtered["Close"] < filtered["SMA_100"])
            & (filtered["SMA_50"] < filtered["SMA_100"])
        ]
    elif indicator_filter == "Close > 50 SMA":
        filtered = filtered[filtered["Close"] > filtered["SMA_50"]]
    elif indicator_filter == "Close > 100 SMA":
        filtered = filtered[filtered["Close"] > filtered["SMA_100"]]
    elif indicator_filter == "Close > 50 and 100 SMA":
        filtered = filtered[(filtered["Close"] > filtered["SMA_50"]) & (filtered["Close"] > filtered["SMA_100"])]

# -----------------------------
# Dashboard
# -----------------------------
st.title("📊 NSE Stock Explorer")

if filtered.empty:
    st.warning("⚠ No data matches the filters.")
else:
    st.subheader("Filtered Stocks")
    cols_to_show = ["Ticker", "MarketCap", "PE_Ratio"] + [c for c in return_cols if c in filtered.columns]
    st.dataframe(filtered[cols_to_show])

    st.subheader("📌 Sector Frequency")
    st.bar_chart(filtered["Sector"].value_counts())

    st.subheader("📌 Industry Frequency")
    st.bar_chart(filtered["Industry"].value_counts())

    # --- Average returns per Sector ---
    valid_return_cols = [c for c in return_cols if c in filtered.columns]
    if valid_return_cols:
        st.subheader("📈 Average Returns by Sector")
        sector_returns = (
            filtered.groupby("Sector")[valid_return_cols]
            .mean(numeric_only=True)
            .fillna(0)
        )
        st.dataframe(sector_returns)

        st.subheader("📈 Average Returns by Industry")
        industry_returns = (
            filtered.groupby("Industry")[valid_return_cols]
            .mean(numeric_only=True)
            .fillna(0)
        )
        st.dataframe(industry_returns)
    else:
        st.info("ℹ No return columns found (Return_5D … Return_252D). Please make sure these exist in your dataset.")

# -----------------------------
# Default view (no filters applied)
# -----------------------------
if not (mcap_min or pe_min or days_min or cagr_min or chgvol_min or sector_filter or industry_filter or indicator_filter != "None"):
    st.header("Default Overview (No Filters Applied)")

    # Market Cap ranges
    st.subheader("Market Cap Distribution")
    bins = [0, 500e7, 1000e7, 10000e7, df["MarketCap"].max()]
    labels = ["<500Cr", "500-1000Cr", "1000-10000Cr", ">10000Cr"]
    df["MarketCapRange"] = pd.cut(df["MarketCap"], bins=bins, labels=labels, include_lowest=True)
    st.bar_chart(df["MarketCapRange"].value_counts())

    st.subheader("Stocks per Industry")
    st.bar_chart(df["Industry"].value_counts())

    st.subheader("Stocks per Sector")
    st.bar_chart(df["Sector"].value_counts())

    # Average returns
    if valid_return_cols:
        st.subheader("📈 Average Returns by Sector")
        st.dataframe(
            df.groupby("Sector")[valid_return_cols].mean(numeric_only=True).fillna(0)
        )

        st.subheader("📈 Average Returns by Industry")
        st.dataframe(
            df.groupby("Industry")[valid_return_cols].mean(numeric_only=True).fillna(0)
        )

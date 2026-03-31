"""
Thai Lottery Interactive Dashboard — Streamlit
-----------------------------------------------
Run:  streamlit run streamlit_dashboard.py

Free tool: https://streamlit.io  (pip install streamlit)
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from pathlib import Path

st.set_page_config(
    page_title="Thai Lottery Analysis",
    page_icon="🎰",
    layout="wide",
)

st.title("🎰 Thai Lottery Analysis Dashboard")
st.markdown("Upload your CSV or use the sample data below.")

# ---------------------------------------------------------------------------
# Sidebar — file upload + column config
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Configuration")
    uploaded = st.file_uploader("Upload CSV", type="csv")
    sample_path = Path(__file__).parent / "thai_lottery_sample.csv"
    use_sample = st.checkbox("Use sample data", value=uploaded is None)

    date_col = st.text_input("Date column name", value="date")
    last2_input = st.text_input("Last-2 digit columns (comma-separated)",
                                value="last2_prize1,last2_prize2")
    last2_cols = [c.strip() for c in last2_input.split(",")]

    st.markdown("---")
    st.markdown("**Free Tools Used**")
    st.markdown("- [Streamlit](https://streamlit.io) — this dashboard")
    st.markdown("- [Plotly](https://plotly.com) — interactive charts")
    st.markdown("- [Pandas](https://pandas.pydata.org) — data analysis")
    st.markdown("- [Google Colab](https://colab.research.google.com) — cloud notebooks")

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
@st.cache_data
def load(source, date_col):
    df = pd.read_csv(source, parse_dates=[date_col])
    return df.sort_values(date_col).reset_index(drop=True)

try:
    source = uploaded if uploaded else sample_path
    df = load(source, date_col)
except Exception as e:
    st.error(f"Could not load data: {e}")
    st.stop()

# Validate columns
missing_cols = [c for c in last2_cols if c not in df.columns]
if missing_cols:
    st.error(f"Columns not found: {missing_cols}. Available: {list(df.columns)}")
    st.stop()

# ---------------------------------------------------------------------------
# Compute metrics
# ---------------------------------------------------------------------------
all_last2 = pd.concat([df[c].dropna() for c in last2_cols])
all_last2 = all_last2.astype(int).apply(lambda x: f"{x:02d}")
freq = all_last2.value_counts().sort_index()

df_2026 = df[df[date_col].dt.year == 2026]
appeared_2026 = set()
for c in last2_cols:
    appeared_2026.update(df_2026[c].dropna().astype(int).apply(lambda x: f"{x:02d}").tolist())
all_nums = {f"{i:02d}" for i in range(100)}
missing_2026 = sorted(all_nums - appeared_2026)

# ---------------------------------------------------------------------------
# KPI row
# ---------------------------------------------------------------------------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Draws", len(df))
k2.metric("Date Range", f"{df[date_col].min().strftime('%Y-%m')} → {df[date_col].max().strftime('%Y-%m')}")
k3.metric("Appeared in 2026", len(appeared_2026))
k4.metric("Missing in 2026", len(missing_2026))

st.divider()

# ---------------------------------------------------------------------------
# Row 1: Frequency bar + heatmap
# ---------------------------------------------------------------------------
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Last-2 Digit Frequency (All Time)")
    top_n = st.slider("Show top N numbers", 10, 100, 30, key="topn")
    top_freq = freq.sort_values(ascending=False).head(top_n).reset_index()
    top_freq.columns = ["number", "count"]
    fig_bar = px.bar(
        top_freq, x="number", y="count",
        color="count", color_continuous_scale="Blues",
        labels={"number": "Last 2 Digits", "count": "Frequency"},
    )
    fig_bar.update_layout(
        plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
        font_color="white", coloraxis_showscale=False,
        margin=dict(t=20, b=30),
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with col2:
    st.subheader("Frequency Heatmap (00–99)")
    heat_nums = [f"{i:02d}" for i in range(100)]
    heat_vals = np.array([freq.get(n, 0) for n in heat_nums]).reshape(10, 10)
    fig_heat = go.Figure(go.Heatmap(
        z=heat_vals,
        x=[str(i) for i in range(10)],
        y=[str(i * 10) for i in range(10)],
        colorscale="YlOrRd",
        text=[[f"{i*10+j:02d}" for j in range(10)] for i in range(10)],
        texttemplate="%{text}",
        showscale=True,
    ))
    fig_heat.update_layout(
        plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
        font_color="white", margin=dict(t=10, b=10),
        height=320,
    )
    st.plotly_chart(fig_heat, use_container_width=True)

# ---------------------------------------------------------------------------
# Row 2: 2026 status grid
# ---------------------------------------------------------------------------
st.subheader(f"2026 Last-2 Status  |  🟢 Appeared ({len(appeared_2026)})  |  🔴 Missing ({len(missing_2026)})")

grid_rows = []
for decade in range(10):
    row = {}
    for unit in range(10):
        num = f"{decade*10 + unit:02d}"
        row[f"_{unit}"] = f"✅ {num}" if num in appeared_2026 else f"❌ {num}"
    grid_rows.append(row)

grid_df = pd.DataFrame(grid_rows, index=[f"{i*10}s" for i in range(10)])
st.dataframe(grid_df, use_container_width=True)

with st.expander("Show missing numbers list"):
    st.write(", ".join(missing_2026) if missing_2026 else "All numbers have appeared!")

# ---------------------------------------------------------------------------
# Row 3: Trend over time
# ---------------------------------------------------------------------------
st.subheader("Trend Over Time")

tab1, tab2 = st.tabs(["Monthly Draw Count", "Cumulative Frequency of Top 5"])

with tab1:
    monthly = df.set_index(date_col).resample("ME").size().reset_index()
    monthly.columns = ["month", "draws"]
    fig_trend = px.area(monthly, x="month", y="draws",
                        labels={"month": "Month", "draws": "Number of Draws"},
                        color_discrete_sequence=["#3a86ff"])
    fig_trend.update_layout(
        plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
        font_color="white", margin=dict(t=10)
    )
    st.plotly_chart(fig_trend, use_container_width=True)

with tab2:
    top5 = freq.sort_values(ascending=False).head(5).index.tolist()
    rows = []
    for _, row in df.iterrows():
        for c in last2_cols:
            val = f"{int(row[c]):02d}" if pd.notna(row[c]) else None
            if val in top5:
                rows.append({"date": row[date_col], "number": val})
    if rows:
        cum_df = pd.DataFrame(rows).sort_values("date")
        cum_df["cumulative"] = cum_df.groupby("number").cumcount() + 1
        fig_cum = px.line(cum_df, x="date", y="cumulative", color="number",
                          labels={"date": "Date", "cumulative": "Cumulative Appearances"})
        fig_cum.update_layout(
            plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
            font_color="white", margin=dict(t=10)
        )
        st.plotly_chart(fig_cum, use_container_width=True)

# ---------------------------------------------------------------------------
# Raw data
# ---------------------------------------------------------------------------
with st.expander("View Raw Data"):
    st.dataframe(df, use_container_width=True)
    csv_bytes = df.to_csv(index=False).encode()
    st.download_button("Download filtered CSV", csv_bytes, "lottery_filtered.csv", "text/csv")

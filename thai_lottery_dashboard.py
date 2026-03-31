import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Thai Lottery Dashboard",
    page_icon="🎰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #0e1117; }
    .metric-card {
        background: linear-gradient(135deg, #1e2130, #252a3a);
        border: 1px solid #3d4460;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
    }
    .metric-number { font-size: 2.5rem; font-weight: 700; color: #f0c040; }
    .metric-label  { font-size: 0.85rem; color: #9aa0b8; margin-top: 4px; }
    .section-title {
        font-size: 1.2rem; font-weight: 600;
        color: #e0e6f0; margin: 1.5rem 0 0.5rem;
        border-left: 4px solid #f0c040;
        padding-left: 10px;
    }
    .missing-badge {
        display: inline-block;
        background: #2b1b1b; border: 1px solid #c0392b;
        color: #e74c3c; border-radius: 6px;
        padding: 3px 10px; margin: 3px; font-size: 0.85rem;
    }
</style>
""", unsafe_allow_html=True)

# ── Load data ─────────────────────────────────────────────────────────────────
@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    # Normalise last-2 columns to zero-padded strings
    for col in ["last2_prize1", "last2_prize2"]:
        df[col] = df[col].astype(str).str.zfill(2)
    return df


CSV_PATH = Path(__file__).parent / "thai_lottery_sample.csv"
df = load_data(str(CSV_PATH))

all_years = sorted(df["year"].unique(), reverse=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🎰 Thai Lottery")
    st.markdown("---")

    selected_years = st.multiselect(
        "Filter by Year",
        options=all_years,
        default=all_years,
        help="Select one or more years to analyse.",
    )
    if not selected_years:
        selected_years = all_years

    st.markdown("---")
    st.markdown("### Analysis scope")
    missing_year = st.selectbox(
        "Show missing numbers for year",
        options=all_years,
        index=0,
    )

    st.markdown("---")
    top_n = st.slider("Top N numbers to highlight", 5, 20, 10)

# ── Filter ────────────────────────────────────────────────────────────────────
filtered = df[df["year"].isin(selected_years)].copy()

# Collect all last-2 values drawn in the filtered range
last2_series = pd.concat([filtered["last2_prize1"], filtered["last2_prize2"]])
freq = (
    last2_series.value_counts()
    .reset_index()
    .rename(columns={"index": "number", "count": "frequency"})
)
# Ensure all 00-99 are present
all_numbers = [f"{i:02d}" for i in range(100)]
freq = freq.set_index("number").reindex(all_numbers, fill_value=0).reset_index()
freq.columns = ["number", "frequency"]
freq = freq.sort_values("frequency", ascending=False).reset_index(drop=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(
    "<h1 style='color:#f0c040;margin-bottom:0'>🎰 Thai Lottery · Last-2 Digits Dashboard</h1>",
    unsafe_allow_html=True,
)
st.markdown(
    f"<p style='color:#9aa0b8'>Analysing <b style='color:#e0e6f0'>{len(filtered)}</b> draws "
    f"across <b style='color:#e0e6f0'>{', '.join(map(str, selected_years))}</b></p>",
    unsafe_allow_html=True,
)
st.markdown("---")

# ── KPI cards ────────────────────────────────────────────────────────────────
total_draws = len(filtered)
unique_appeared = (freq["frequency"] > 0).sum()
most_common = freq.iloc[0]["number"] if not freq.empty else "—"
most_common_count = freq.iloc[0]["frequency"] if not freq.empty else 0
never_appeared = (freq["frequency"] == 0).sum()

c1, c2, c3, c4 = st.columns(4)
for col, num, label in [
    (c1, total_draws, "Total Draws"),
    (c2, unique_appeared, "Unique Numbers Appeared"),
    (c3, f"{most_common} ({most_common_count}×)", "Most Frequent"),
    (c4, never_appeared, "Numbers Never Appeared"),
]:
    col.markdown(
        f"""<div class="metric-card">
              <div class="metric-number">{num}</div>
              <div class="metric-label">{label}</div>
            </div>""",
        unsafe_allow_html=True,
    )

st.markdown("")

# ── Bar chart ─────────────────────────────────────────────────────────────────
st.markdown("<div class='section-title'>Frequency of Last-2 Digits (00–99)</div>", unsafe_allow_html=True)

chart_df = freq.copy().sort_values("number")
chart_df["color"] = chart_df["frequency"].apply(
    lambda x: "#f0c040" if x >= freq["frequency"].quantile(0.75)
    else ("#4a90d9" if x > 0 else "#c0392b")
)

fig = go.Figure(
    go.Bar(
        x=chart_df["number"],
        y=chart_df["frequency"],
        marker_color=chart_df["color"],
        hovertemplate="<b>%{x}</b><br>Frequency: %{y}<extra></extra>",
    )
)
fig.update_layout(
    plot_bgcolor="#0e1117",
    paper_bgcolor="#0e1117",
    font=dict(color="#e0e6f0"),
    xaxis=dict(
        title="Last-2 Digit Number",
        tickfont=dict(size=10),
        gridcolor="#1e2130",
        tickangle=45,
    ),
    yaxis=dict(title="Times Drawn", gridcolor="#1e2130"),
    margin=dict(t=20, b=60, l=40, r=20),
    height=400,
    bargap=0.2,
)
st.plotly_chart(fig, use_container_width=True)

st.markdown(
    "<span style='color:#f0c040'>■</span> Top 25%  "
    "<span style='color:#4a90d9'>■</span> Appeared  "
    "<span style='color:#c0392b'>■</span> Never appeared",
    unsafe_allow_html=True,
)

st.markdown("")

# ── Top N table + heatmap ─────────────────────────────────────────────────────
left, right = st.columns([1, 1])

with left:
    st.markdown(f"<div class='section-title'>Top {top_n} Most Frequent Numbers</div>", unsafe_allow_html=True)
    top_df = freq.head(top_n)[["number", "frequency"]].copy()
    top_df.index = top_df.index + 1
    st.dataframe(
        top_df.style.background_gradient(subset=["frequency"], cmap="YlOrRd"),
        use_container_width=True,
        height=min(40 * top_n + 60, 500),
    )

with right:
    st.markdown("<div class='section-title'>Full Frequency Table (00–99)</div>", unsafe_allow_html=True)
    display_freq = freq[["number", "frequency"]].copy()
    display_freq.index = display_freq.index + 1
    st.dataframe(
        display_freq.style.background_gradient(subset=["frequency"], cmap="Blues"),
        use_container_width=True,
        height=420,
    )

st.markdown("")

# ── Missing numbers for selected year ────────────────────────────────────────
st.markdown(
    f"<div class='section-title'>Numbers NOT Appeared in {missing_year}</div>",
    unsafe_allow_html=True,
)

year_df = df[df["year"] == missing_year]
appeared_in_year = set(
    pd.concat([year_df["last2_prize1"], year_df["last2_prize2"]]).unique()
)
missing_nums = sorted(set(all_numbers) - appeared_in_year)

if missing_nums:
    badges = " ".join(
        f"<span class='missing-badge'>{n}</span>" for n in missing_nums
    )
    st.markdown(badges, unsafe_allow_html=True)
    st.markdown(
        f"<p style='color:#9aa0b8;margin-top:8px'>"
        f"{len(missing_nums)} numbers never drawn in {missing_year}.</p>",
        unsafe_allow_html=True,
    )

    missing_df = pd.DataFrame({"number": missing_nums})
    with st.expander("Download missing numbers as CSV"):
        st.download_button(
            label="Download CSV",
            data=missing_df.to_csv(index=False),
            file_name=f"missing_last2_{missing_year}.csv",
            mime="text/csv",
        )
else:
    st.success(f"All 100 numbers (00–99) appeared at least once in {missing_year}.")

st.markdown("")

# ── Draw history table ────────────────────────────────────────────────────────
st.markdown("<div class='section-title'>Draw History</div>", unsafe_allow_html=True)
history = filtered[["date", "first_prize", "last2_prize1", "last2_prize2"]].copy()
history["date"] = history["date"].dt.strftime("%Y-%m-%d")
history = history.sort_values("date", ascending=False).reset_index(drop=True)
history.index = history.index + 1
st.dataframe(history, use_container_width=True, height=300)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<p style='text-align:center;color:#4a5070;font-size:0.8rem'>"
    "Thai Lottery Dashboard · Data sourced from CSV upload</p>",
    unsafe_allow_html=True,
)

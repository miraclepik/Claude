"""
Thai Lottery Historical Data Analysis
--------------------------------------
Analyzes last-2-digit frequency, missing numbers in 2026,
and trend charts. Outputs both terminal summary and PNG charts.

Usage:
    python lottery_analysis.py                          # uses sample CSV
    python lottery_analysis.py --file your_data.csv    # uses your file
    python lottery_analysis.py --file your_data.csv --date-col date --last2-cols last2_prize1,last2_prize2
"""

import argparse
import sys
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")  # non-interactive backend for servers
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np


# ---------------------------------------------------------------------------
# Config defaults
# ---------------------------------------------------------------------------
DEFAULT_CSV = Path(__file__).parent / "thai_lottery_sample.csv"
DATE_COL = "date"
LAST2_COLS = ["last2_prize1", "last2_prize2"]  # adjust to your columns
OUTPUT_DIR = Path(__file__).parent / "output"


# ---------------------------------------------------------------------------
# Data Loading
# ---------------------------------------------------------------------------

def load_data(filepath: str, date_col: str) -> pd.DataFrame:
    df = pd.read_csv(filepath, parse_dates=[date_col])
    df = df.sort_values(date_col).reset_index(drop=True)
    print(f"Loaded {len(df)} records from {filepath}")
    print(f"Date range: {df[date_col].min().date()} → {df[date_col].max().date()}\n")
    return df


# ---------------------------------------------------------------------------
# 1. Frequency of last 2 digits
# ---------------------------------------------------------------------------

def last2_frequency(df: pd.DataFrame, last2_cols: list[str]) -> pd.Series:
    """Return value_counts Series for last-2-digit combinations (00–99)."""
    all_values = pd.concat([df[c].dropna() for c in last2_cols])
    # Normalise: int → zero-padded 2-char string
    all_values = all_values.astype(int).apply(lambda x: f"{x:02d}")
    freq = all_values.value_counts().sort_index()
    return freq


def print_frequency_table(freq: pd.Series):
    print("=" * 50)
    print("LAST-2-DIGIT FREQUENCY (all-time)")
    print("=" * 50)
    print(f"{'Number':>8} {'Count':>8} {'Bar'}")
    print("-" * 50)
    max_count = freq.max()
    for num, count in freq.sort_values(ascending=False).head(20).items():
        bar = "█" * int(count / max_count * 30)
        print(f"  {num:>4}     {count:>4}   {bar}")
    print()


# ---------------------------------------------------------------------------
# 2. Numbers never appeared in 2026
# ---------------------------------------------------------------------------

def missing_in_2026(df: pd.DataFrame, last2_cols: list[str], date_col: str) -> list[str]:
    df_2026 = df[df[date_col].dt.year == 2026]
    appeared = set()
    for c in last2_cols:
        appeared.update(df_2026[c].dropna().astype(int).apply(lambda x: f"{x:02d}").tolist())

    all_numbers = {f"{i:02d}" for i in range(100)}
    missing = sorted(all_numbers - appeared)
    return missing, appeared


def print_missing(missing: list[str], appeared: set[str]):
    print("=" * 50)
    print("NUMBERS APPEARED IN 2026")
    print("=" * 50)
    print(", ".join(sorted(appeared)) or "None")
    print()
    print("=" * 50)
    print(f"NUMBERS NOT YET APPEARED IN 2026  ({len(missing)}/100)")
    print("=" * 50)
    # Print in a grid
    for i, num in enumerate(missing):
        end = "\n" if (i + 1) % 10 == 0 else "  "
        print(num, end=end)
    print("\n")


# ---------------------------------------------------------------------------
# 3 & 4. Trend charts + Dashboard
# ---------------------------------------------------------------------------

def build_dashboard(df: pd.DataFrame, last2_cols: list[str], date_col: str,
                    freq: pd.Series, missing: list[str], appeared: set[str]):
    OUTPUT_DIR.mkdir(exist_ok=True)

    fig = plt.figure(figsize=(20, 14), facecolor="#0f1117")
    fig.suptitle("Thai Lottery Analysis Dashboard", fontsize=22, color="white",
                 fontweight="bold", y=0.98)

    gs = gridspec.GridSpec(3, 3, figure=fig, hspace=0.45, wspace=0.35)

    text_color = "white"
    accent = "#f0a500"
    bar_color = "#3a86ff"
    missing_color = "#ff006e"
    appeared_color = "#06d6a0"

    # --- Panel 1: Top-20 most frequent numbers (bar chart) ---
    ax1 = fig.add_subplot(gs[0, :2])
    top20 = freq.sort_values(ascending=False).head(20)
    bars = ax1.bar(top20.index, top20.values, color=bar_color, edgecolor="none")
    ax1.set_facecolor("#1e2130")
    ax1.set_title("Top 20 Most Frequent Last-2 Digits (All Time)", color=text_color, fontsize=13)
    ax1.tick_params(colors=text_color)
    ax1.set_xlabel("Number", color=text_color)
    ax1.set_ylabel("Count", color=text_color)
    for spine in ax1.spines.values():
        spine.set_edgecolor("#444")
    # highlight top bar
    bars[0].set_color(accent)

    # --- Panel 2: Heatmap of all 00–99 frequencies ---
    ax2 = fig.add_subplot(gs[0, 2])
    all_nums = [f"{i:02d}" for i in range(100)]
    heat_data = np.array([freq.get(n, 0) for n in all_nums]).reshape(10, 10)
    im = ax2.imshow(heat_data, cmap="YlOrRd", aspect="auto")
    ax2.set_facecolor("#1e2130")
    ax2.set_title("Frequency Heatmap (00–99)", color=text_color, fontsize=13)
    ax2.set_xticks(range(10))
    ax2.set_xticklabels([str(i) for i in range(10)], color=text_color)
    ax2.set_yticks(range(10))
    ax2.set_yticklabels([str(i * 10) for i in range(10)], color=text_color)
    plt.colorbar(im, ax=ax2).ax.yaxis.set_tick_params(color=text_color)

    # --- Panel 3: Missing in 2026 grid ---
    ax3 = fig.add_subplot(gs[1, :])
    ax3.set_facecolor("#1e2130")
    ax3.set_title(
        f"Last-2 Digit Status in 2026  |  Green = Appeared ({len(appeared)})  |  Red = Missing ({len(missing)})",
        color=text_color, fontsize=13
    )
    ax3.set_xlim(-0.5, 9.5)
    ax3.set_ylim(-0.5, 9.5)
    ax3.axis("off")

    for i in range(100):
        row, col = divmod(i, 10)
        num = f"{i:02d}"
        color = appeared_color if num in appeared else missing_color
        rect = plt.Rectangle((col - 0.45, 8.55 - row), 0.9, 0.9,
                              facecolor=color, alpha=0.85)
        ax3.add_patch(rect)
        ax3.text(col, 9 - row, num, ha="center", va="center",
                 fontsize=8.5, color="black", fontweight="bold")

    # --- Panel 4: Monthly draw trend (rolling frequency) ---
    ax4 = fig.add_subplot(gs[2, :2])
    ax4.set_facecolor("#1e2130")
    ax4.set_title("Monthly Draw Count Over Time", color=text_color, fontsize=13)

    df_monthly = df.set_index(date_col).resample("ME").size()
    ax4.fill_between(df_monthly.index, df_monthly.values, alpha=0.4, color=bar_color)
    ax4.plot(df_monthly.index, df_monthly.values, color=bar_color, linewidth=2)
    ax4.tick_params(colors=text_color, axis="both")
    ax4.set_xlabel("Month", color=text_color)
    ax4.set_ylabel("Draws", color=text_color)
    for spine in ax4.spines.values():
        spine.set_edgecolor("#444")

    # --- Panel 5: Top 10 vs Bottom 10 frequency comparison ---
    ax5 = fig.add_subplot(gs[2, 2])
    ax5.set_facecolor("#1e2130")
    ax5.set_title("Top 10 vs Bottom 10", color=text_color, fontsize=13)

    top10 = freq.sort_values(ascending=False).head(10)
    bot10 = freq.sort_values(ascending=True).head(10)

    y_pos = range(10)
    ax5.barh(list(y_pos), top10.values, color=accent, label="Top 10", alpha=0.9)
    ax5.barh(list(y_pos), -bot10.values, color=missing_color, label="Bottom 10", alpha=0.9)
    ax5.set_yticks([])
    ax5.set_title("Top (gold) vs Bottom (red) freq", color=text_color, fontsize=10)
    ax5.axvline(0, color="white", linewidth=0.8)
    ax5.tick_params(colors=text_color)
    for spine in ax5.spines.values():
        spine.set_edgecolor("#444")

    out_path = OUTPUT_DIR / "thai_lottery_dashboard.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close()
    print(f"Dashboard saved → {out_path}")
    return out_path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Thai Lottery Analysis")
    parser.add_argument("--file", default=str(DEFAULT_CSV), help="Path to CSV file")
    parser.add_argument("--date-col", default=DATE_COL, help="Name of date column")
    parser.add_argument("--last2-cols", default=",".join(LAST2_COLS),
                        help="Comma-separated last-2-digit column names")
    args = parser.parse_args()

    last2_cols = [c.strip() for c in args.last2_cols.split(",")]

    df = load_data(args.file, args.date_col)

    freq = last2_frequency(df, last2_cols)
    print_frequency_table(freq)

    missing, appeared = missing_in_2026(df, last2_cols, args.date_col)
    print_missing(missing, appeared)

    out_path = build_dashboard(df, last2_cols, args.date_col, freq, missing, appeared)
    print(f"\nDone! Open {out_path} to view the dashboard.")


if __name__ == "__main__":
    main()

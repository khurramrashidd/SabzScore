"""Shared data loading, Eco Score logic and UI helpers for every page.

The Eco Score is a transparent, rule-based 0-100 rating built from six factors.
Every factor is first turned into a 0-1 sub-score (1 = best for the planet),
then combined with weights. Users can change the weights on the
"Customize & Recommend" page to get their own personal match score.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

# --------------------------------------------------------------------------- #
# Paths & constants
# --------------------------------------------------------------------------- #
APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "eco_friendly_product_recommendation_data_consistent_names.csv"
REAL_DATA_FILE = APP_DIR / "boavizta-data-us.csv"

# Attribution for the real-world dataset (required by its ODbL licence).
REAL_SOURCE_NAME = "Boavizta environmental-footprint-data"
REAL_SOURCE_URL = "https://github.com/Boavizta/environmental-footprint-data"
REAL_SOURCE_LICENSE = "Open Database License (ODbL) v1.0"
# The raw file has a few inconsistent / mistyped category labels.
TYPE_FIXES = {"Iot": "IoT", "Entertainmentt": "Entertainment", "San/Nas": "SAN/NAS"}

APP_NAME = "SabzScore"
APP_TAGLINE = "Sustainable product intelligence"
APP_VERSION = "3.0"
COMPANY = "Ibtidaa Tech"
COMPANY_URL = "https://github.com/khurramrashidd"

# Ibtidaa Tech design system
INK = "#111827"
MUTED = "#6B7280"
BRAND = "#4F46E5"          # indigo
BRAND_DEEP = "#312E81"
ACCENT = "#0D9488"         # teal
SURFACE = "#F5F6FB"
BORDER = "#E6E8F0"
SDG_COLOR = "#BF8B2E"
SDG_LABEL = "UN SDG 12 — Responsible Consumption and Production"

# Fixed scales used to normalise the numeric metrics (values are clipped).
CARBON_RANGE = (0.0, 100.0)  # kg CO2e
WATER_RANGE = (0.0, 200.0)   # litres

SOURCING_SCORE = {"Sustainable": 1.0, "Partially Sustainable": 0.5, "Non-Sustainable": 0.0}
IMPACT_SCORE = {"Low": 1.0, "Medium": 0.5, "High": 0.0}

# key -> (label, default weight, sub-score column, short explanation)
FACTORS = {
    "carbon": ("Carbon footprint", 30, "S_Carbon", "Lower kg CO2e scores higher (0-100 kg scale)."),
    "water": ("Water usage", 20, "S_Water", "Lower litres used scores higher (0-200 L scale)."),
    "sourcing": ("Resource sourcing", 20, "S_Sourcing", "Sustainable = full, Partially = half, Non-Sustainable = zero."),
    "manufacturing": ("Manufacturing impact", 15, "S_Manufacturing", "Low = full, Medium = half, High = zero."),
    "certification": ("Eco certification", 10, "S_Certification", "Full points for FSC, Fair Trade, USDA Organic or Energy Star."),
    "compliance": ("ISO 14001 compliance", 5, "S_Compliance", "Full points when the maker complies with ISO 14001."),
}
DEFAULT_WEIGHTS = {k: v[1] for k, v in FACTORS.items()}

GRADE_BINS = [(75, "A"), (60, "B"), (45, "C"), (0, "D")]
GRADE_LABEL = {
    "A": "Highly sustainable",
    "B": "Sustainable",
    "C": "Moderately sustainable",
    "D": "Low sustainability",
}
GRADE_BADGE = {"A": "green", "B": "blue", "C": "orange", "D": "red"}
GRADE_COLORS = {"A": "#0D9488", "B": "#4F46E5", "C": "#D97706", "D": "#E11D48"}
CHART_COLORS = ["#4F46E5", "#0D9488", "#D97706", "#E11D48", "#0284C7",
                "#7C3AED", "#15803D", "#64748B", "#DB2777", "#CA8A04"]
SEQ_SCALE = ["#EEF0FD", "#C3C9F7", "#8790EC", "#4F46E5", "#322CA0"]
GRADE_ORDER = ["A", "B", "C", "D"]

TEXT_COLS = [
    "Product_Name", "Category", "Attribute", "Resource_Sourcing", "Manufacturing_Impact",
    "Certification", "Compliance_with_Standards", "User_Preference", "Availability", "Brand",
]

# Pages register themselves here from main.py so pages can link to each other.
PAGES: dict = {}

# --------------------------------------------------------------------------- #
# Scoring
# --------------------------------------------------------------------------- #
def compute_score(df: pd.DataFrame, weights: dict) -> pd.Series:
    """Weighted Eco Score (0-100). Falls back to defaults if all weights are 0."""
    total = float(sum(max(0.0, float(w)) for w in weights.values()))
    if total <= 0:
        weights, total = DEFAULT_WEIGHTS, float(sum(DEFAULT_WEIGHTS.values()))
    score = pd.Series(0.0, index=df.index)
    for key, w in weights.items():
        w = max(0.0, float(w))
        if w:
            score = score + df[FACTORS[key][2]] * w
    return (score / total * 100).round(1)


def grade_of(scores: pd.Series) -> pd.Series:
    s = scores.to_numpy()
    conditions = [s >= cut for cut, _ in GRADE_BINS]
    letters = [g for _, g in GRADE_BINS]
    return pd.Series(np.select(conditions, letters, default="D"), index=scores.index)


def grade_letter(score: float) -> str:
    for cut, letter in GRADE_BINS:
        if score >= cut:
            return letter
    return "D"


def contributions(row: pd.Series, weights: dict) -> list:
    """Points each factor contributes to a product's score (sum = score)."""
    total = float(sum(max(0.0, float(w)) for w in weights.values())) or 1.0
    out = []
    for key, w in weights.items():
        label, _, col, _ = FACTORS[key]
        max_pts = max(0.0, float(w)) / total * 100
        out.append((label, round(float(row[col]) * max_pts, 1), round(max_pts, 1)))
    return out


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner="Loading product catalogue…")
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE)

    # Missing certification / compliance means the product simply has none.
    df["Certification"] = df["Certification"].fillna("None")
    df["Compliance_with_Standards"] = df["Compliance_with_Standards"].fillna("None")
    for col in TEXT_COLS:
        df[col] = df[col].astype(str).str.strip()
    df["Manufacturing_Impact"] = df["Manufacturing_Impact"].str.title()

    lo, hi = CARBON_RANGE
    df["S_Carbon"] = (1 - (df["Carbon_Footprint_kgCO2e"] - lo) / (hi - lo)).clip(0, 1)
    lo, hi = WATER_RANGE
    df["S_Water"] = (1 - (df["Water_Usage_Liters"] - lo) / (hi - lo)).clip(0, 1)
    df["S_Sourcing"] = df["Resource_Sourcing"].map(SOURCING_SCORE).fillna(0.0)
    df["S_Manufacturing"] = df["Manufacturing_Impact"].map(IMPACT_SCORE).fillna(0.0)
    df["S_Certification"] = (df["Certification"] != "None").astype(float)
    df["S_Compliance"] = (df["Compliance_with_Standards"] != "None").astype(float)

    df["Eco_Score"] = compute_score(df, DEFAULT_WEIGHTS)
    df["Eco_Grade"] = grade_of(df["Eco_Score"])
    return df


@st.cache_data(show_spinner=False)
def search_blob() -> pd.Series:
    """Lower-cased text of every row, built once so keyword search is instant."""
    df = load_data()
    cols = ["Product_ID"] + TEXT_COLS
    return df[cols].astype(str).agg(" ".join, axis=1).str.lower()


def options(df: pd.DataFrame, col: str) -> list:
    return sorted(df[col].dropna().unique().tolist())


# Columns + formatting used by every product table
TABLE_COLS = [
    "Product_ID", "Product_Name", "Brand", "Category", "Attribute", "Eco_Score", "Eco_Grade",
    "Carbon_Footprint_kgCO2e", "Water_Usage_Liters", "Resource_Sourcing", "Manufacturing_Impact",
    "Certification", "Compliance_with_Standards", "User_Preference", "Price_Range_USD", "Availability",
]


def column_config(score_col: str = "Eco_Score", score_label: str = "Eco Score") -> dict:
    return {
        "Product_ID": st.column_config.NumberColumn("ID", format="%d", width="small"),
        "Product_Name": st.column_config.TextColumn("Product", width="medium"),
        score_col: st.column_config.ProgressColumn(
            score_label, min_value=0, max_value=100, format="%.1f", width="small"
        ),
        "Eco_Score": st.column_config.ProgressColumn(
            "Eco Score", min_value=0, max_value=100, format="%.1f", width="small"
        ),
        "Eco_Grade": st.column_config.TextColumn("Grade", width="small"),
        "Carbon_Footprint_kgCO2e": st.column_config.NumberColumn("Carbon (kg CO₂e)", format="%.2f"),
        "Water_Usage_Liters": st.column_config.NumberColumn("Water (L)", format="%.1f"),
        "Price_Range_USD": st.column_config.NumberColumn("Price (USD)", format="$%.2f"),
        "Resource_Sourcing": "Sourcing",
        "Manufacturing_Impact": "Mfg impact",
        "Compliance_with_Standards": "Compliance",
        "User_Preference": "Tag",
    }


@st.cache_data(show_spinner="Loading real-world footprint data…")
def load_real_data() -> pd.DataFrame:
    """Manufacturer-published product carbon footprints (Boavizta, ODbL).

    Unlike the synthetic catalogue, every row here comes from a real company
    report; `Source` links to the PDF the figure was taken from.
    """
    df = pd.read_csv(REAL_DATA_FILE)
    df = df[df["gwp_total"].notna() & (df["gwp_total"] > 0)].copy()

    df["Manufacturer"] = df["manufacturer"].astype(str).str.strip()
    df["Product"] = df["name"].astype(str).str.strip()
    # The raw file mixes "Thin Client" and "Thin client" etc.
    df["Type"] = (df["subcategory"].astype(str).str.strip().str.title()
                    .replace(TYPE_FIXES))
    df["Segment"] = df["category"].astype(str).str.strip().str.title()
    df["Footprint_kgCO2e"] = df["gwp_total"].astype(float)
    df["Lifetime_Years"] = pd.to_numeric(df["lifetime"], errors="coerce")
    df["Yearly_Energy_kWh"] = pd.to_numeric(df["yearly_tec"], errors="coerce")
    df["Per_Year_kgCO2e"] = (df["Footprint_kgCO2e"] / df["Lifetime_Years"]).round(1)
    df["Reported"] = df["report_date"].astype(str).str.strip().replace("nan", "")
    df["Source"] = df["sources"].astype(str).str.split().str[0].where(
        df["sources"].notna() & df["sources"].astype(str).str.startswith("http"))

    for phase, col in [("Manufacturing", "gwp_manufacturing_ratio"), ("Use", "gwp_use_ratio"),
                       ("Transport", "gwp_transport_ratio"), ("End of life", "gwp_eol_ratio")]:
        df[phase] = pd.to_numeric(df[col], errors="coerce") * 100
    # A handful of rows have ratios that do not add up; exclude them from the split chart.
    total = df[["Manufacturing", "Use", "Transport", "End of life"]].sum(axis=1, min_count=1)
    df["Lifecycle_OK"] = total.between(90, 110)

    return df.sort_values("Footprint_kgCO2e").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# UI helpers
# --------------------------------------------------------------------------- #
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="st-"], button, input, select, textarea {{
    font-family: 'Plus Jakarta Sans', Inter, -apple-system, 'Segoe UI', sans-serif;
}}
h1, h2, h3, h4 {{ letter-spacing: -.018em; }}

/* ---- masthead ---------------------------------------------------------- */
.ib-mast {{
    display: flex; align-items: center; justify-content: space-between; gap: 1rem;
    flex-wrap: wrap; padding: .55rem 0 .9rem 0; margin-bottom: 1.1rem;
    border-bottom: 1px solid {BORDER};
}}
.ib-mast-left {{ display: flex; align-items: center; gap: .7rem; }}
.ib-mark {{
    width: 34px; height: 34px; border-radius: 10px; flex: 0 0 34px;
    background: linear-gradient(145deg, {BRAND} 0%, {ACCENT} 100%);
    color: #fff; font-weight: 800; font-size: 1rem;
    display: flex; align-items: center; justify-content: center; letter-spacing: -.03em;
}}
.ib-name {{ font-size: 1.07rem; font-weight: 800; color: {INK}; line-height: 1.15; }}
.ib-sub {{ font-size: .76rem; color: {MUTED}; font-weight: 500; letter-spacing: .01em; }}
.ib-mast-right {{ display: flex; align-items: center; gap: .45rem; flex-wrap: wrap; }}
.ib-chip {{
    font-size: .71rem; font-weight: 600; letter-spacing: .02em;
    padding: .25rem .6rem; border-radius: 6px; border: 1px solid {BORDER};
    color: {MUTED}; background: #fff; white-space: nowrap;
}}
.ib-chip.brand {{ color: {BRAND}; border-color: #C9CCF7; background: #F3F4FE; }}
.ib-chip.sdg {{ color: #8A6318; border-color: #E8D5A8; background: #FBF5E8; }}

/* ---- landing ----------------------------------------------------------- */
.ib-lede {{
    display: grid; grid-template-columns: 1.35fr 1fr; gap: 1.6rem; align-items: center;
    padding: 1.8rem 1.9rem; border-radius: 16px; margin-bottom: 1.3rem;
    background:
      radial-gradient(900px 300px at 8% -40%, rgba(13,148,136,.26), transparent 60%),
      linear-gradient(118deg, {BRAND_DEEP} 0%, #3C35B8 48%, {BRAND} 100%);
    color: #fff;
}}
.ib-lede h1 {{
    color: #fff; margin: 0; padding: 0; font-size: 2.1rem; font-weight: 800; line-height: 1.12;
}}
.ib-lede p {{ color: #D9DBF7; margin: .6rem 0 0 0; font-size: 1rem; line-height: 1.55; max-width: 46ch; }}
.ib-stat-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: .6rem; }}
.ib-stat {{
    background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.18);
    border-radius: 11px; padding: .7rem .8rem;
}}
.ib-stat .v {{ font-size: 1.32rem; font-weight: 800; color: #fff; line-height: 1.1;
    font-variant-numeric: tabular-nums; }}
.ib-stat .k {{ font-size: .7rem; color: #C3C6F2; font-weight: 600; letter-spacing: .03em;
    text-transform: uppercase; margin-top: .15rem; }}
@media (max-width: 900px) {{
    .ib-lede {{ grid-template-columns: 1fr; }}
    .ib-lede h1 {{ font-size: 1.7rem; }}
}}

/* ---- page headers ------------------------------------------------------ */
.ib-head {{ margin: 0 0 1rem 0; }}
.ib-eyebrow {{
    font-size: .7rem; font-weight: 700; letter-spacing: .13em; text-transform: uppercase;
    color: {BRAND}; margin-bottom: .2rem;
}}
.ib-head h2 {{ margin: 0; padding: 0; font-size: 1.62rem; font-weight: 800; color: {INK}; }}
.ib-head p {{ margin: .3rem 0 0 0; color: {MUTED}; font-size: .95rem; max-width: 78ch; }}
.ib-rule {{ height: 1px; background: {BORDER}; margin: .9rem 0 1.1rem 0; }}

/* ---- misc -------------------------------------------------------------- */
.ib-price {{
    font-size: 1.28rem; font-weight: 800; text-align: right; white-space: nowrap;
    color: {INK}; font-variant-numeric: tabular-nums;
}}
.ib-muted {{ color: {MUTED}; font-size: .86rem; }}
.ib-note {{
    border-left: 3px solid {BORDER}; padding: .1rem 0 .1rem .7rem;
    color: {MUTED}; font-size: .82rem; margin: .1rem 0 .9rem 0;
}}
[data-testid="stMetricValue"] {{ font-variant-numeric: tabular-nums; }}

/* ---- footer ------------------------------------------------------------ */
.ib-footer {{
    margin-top: 2.8rem; padding-top: 1.1rem; border-top: 1px solid {BORDER};
    display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap;
    font-size: .8rem; color: {MUTED};
}}
.ib-footer b {{ color: {INK}; font-weight: 700; }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def masthead() -> None:
    """Brand bar shown above the top navigation on every page."""
    st.markdown(
        f"<div class='ib-mast'>"
        f"<div class='ib-mast-left'>"
        f"<div class='ib-mark'>SS</div>"
        f"<div><div class='ib-name'>{APP_NAME}</div>"
        f"<div class='ib-sub'>{APP_TAGLINE} &nbsp;·&nbsp; by {COMPANY}</div></div>"
        f"</div>"
        f"<div class='ib-mast-right'>"
        f"<span class='ib-chip brand'>{COMPANY}</span>"
        f"<span class='ib-chip'>v{APP_VERSION}</span>"
        f"<span class='ib-chip sdg'>SDG 12</span>"
        f"</div></div>",
        unsafe_allow_html=True,
    )


def lede(title: str, subtitle: str, stats: list) -> None:
    """Landing block: headline plus up to four headline figures."""
    cells = "".join(
        f"<div class='ib-stat'><div class='v'>{value}</div><div class='k'>{label}</div></div>"
        for value, label in stats[:4]
    )
    st.markdown(
        f"<div class='ib-lede'><div><h1>{title}</h1><p>{subtitle}</p></div>"
        f"<div class='ib-stat-grid'>{cells}</div></div>",
        unsafe_allow_html=True,
    )


def page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(
        f"<div class='ib-head'><div class='ib-eyebrow'>{eyebrow}</div>"
        f"<h2>{title}</h2><p>{subtitle}</p></div>",
        unsafe_allow_html=True,
    )


def rule() -> None:
    st.markdown("<div class='ib-rule'></div>", unsafe_allow_html=True)


def footer() -> None:
    st.markdown(
        f"<div class='ib-footer'>"
        f"<div>{APP_NAME} v{APP_VERSION} &nbsp;·&nbsp; built by <b>{COMPANY}</b></div>"
        f"<div>{SDG_LABEL}</div></div>",
        unsafe_allow_html=True,
    )


def synthetic_notice(full: bool = False) -> None:
    """Shown on every page that uses the generated catalogue."""
    if full:
        st.info(
            "**The product catalogue on this site is synthetic.** It was generated for this "
            "project, so the products, brands, prices and environmental figures are illustrative "
            "rather than real measurements. For figures published by manufacturers, open "
            "**Benchmarks**.",
            )
    else:
        st.markdown(
            "<div class='ib-note'>Synthetic catalogue — figures are generated for demonstration, "
            "not real measurements. See Benchmarks for manufacturer-published data.</div>",
            unsafe_allow_html=True,
        )


def money_signed(value: float) -> str:
    """+$12.30 / -$12.30 (avoids the awkward "$-12.30")."""
    return f"{'+' if value >= 0 else '-'}${abs(value):,.2f}"


def grade_badge(letter: str) -> None:
    st.badge(f"Grade {letter} · {GRADE_LABEL[letter]}", color=GRADE_BADGE[letter])


def product_card(row: pd.Series, score: float | None = None, score_label: str = "Eco Score",
                 weights: dict | None = None, extra: str | None = None) -> None:
    """Bordered card showing one product."""
    score = float(row["Eco_Score"] if score is None else score)
    letter = grade_letter(score)
    with st.container(border=True):
        top_l, top_r = st.columns([3, 1], vertical_alignment="center")
        with top_l:
            st.markdown(f"**{row['Product_Name']}**  \n"
                        f"<span class='ib-muted'>{row['Brand']} · {row['Category']} · "
                        f"{row['Attribute']} · ID {int(row['Product_ID'])}</span>",
                        unsafe_allow_html=True)
        with top_r:
            st.markdown(f"<div class='ib-price'>${row['Price_Range_USD']:,.2f}</div>",
                        unsafe_allow_html=True)
        badges = st.container(horizontal=True, gap="small")
        with badges:
            grade_badge(letter)
            in_stock = row["Availability"] == "In Stock"
            st.badge(row["Availability"], color="green" if in_stock else "gray")
            if row["Certification"] != "None":
                st.badge(row["Certification"], color="violet")
        st.progress(min(max(score / 100, 0.0), 1.0), text=f"{score_label}: {score:.1f} / 100")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Carbon", f"{row['Carbon_Footprint_kgCO2e']:.1f} kg")
        m2.metric("Water", f"{row['Water_Usage_Liters']:.0f} L")
        m3.metric("Sourcing", str(row["Resource_Sourcing"]).replace(" Sustainable", ""))
        m4.metric("Mfg impact", row["Manufacturing_Impact"])
        if extra:
            st.markdown(extra, unsafe_allow_html=True)
        if weights is not None:
            with st.expander("Why this score?"):
                for label, pts, max_pts in contributions(row, weights):
                    if max_pts > 0:
                        st.progress(pts / max_pts if max_pts else 0.0,
                                    text=f"{label}: {pts:.1f} of {max_pts:.1f} pts")

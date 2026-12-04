"""Customize & Recommend — personalised, rule-based product recommendations.

Replaces the earlier ML prediction page: on this dataset the RandomForest /
XGBoost / LightGBM models scored ~33% (chance level for three classes), so
recommendations are now driven by the transparent Eco Score instead.
"""

import plotly.express as px
import streamlit as st

import core

PRESETS = {
    "Balanced": {"carbon": 6, "water": 4, "sourcing": 4, "manufacturing": 3, "certification": 2, "compliance": 1},
    "Climate first": {"carbon": 10, "water": 2, "sourcing": 3, "manufacturing": 4, "certification": 1, "compliance": 1},
    "Water saver": {"carbon": 3, "water": 10, "sourcing": 3, "manufacturing": 2, "certification": 1, "compliance": 1},
    "Ethical sourcing": {"carbon": 3, "water": 2, "sourcing": 10, "manufacturing": 3, "certification": 5, "compliance": 3},
}


def _apply_preset():
    preset = st.session_state.get("rec_preset")
    if preset in PRESETS:
        for key, value in PRESETS[preset].items():
            st.session_state[f"w_{key}"] = value


def _clear_preset():
    # A manual slider change means the weights no longer match a preset.
    st.session_state["rec_preset"] = None


def app():
    df = core.load_data()
    core.page_header("Recommend", "Build a score around your priorities",
                     "Set what you need and how much each sustainability factor matters. "
                     "Every product is re-ranked against your weights.")
    core.synthetic_notice()

    for key, value in PRESETS["Balanced"].items():
        st.session_state.setdefault(f"w_{key}", value)

    need, care = st.columns(2, gap="large")
    with need:
        with st.container(border=True):
            st.markdown("#### What do you need")
            category = st.selectbox("Category", ["Any"] + core.options(df, "Category"))
            pmin, pmax = int(df["Price_Range_USD"].min()), int(df["Price_Range_USD"].max()) + 1
            budget = st.slider("Maximum budget (USD)", pmin, pmax, 250, step=5)
            attrs = st.pills("Must have one of these attributes (optional)", core.options(df, "Attribute"),
                             selection_mode="multi")
            t1, t2 = st.columns(2)
            in_stock = t1.toggle("In stock only", value=True)
            certified = t2.toggle("Certified only")
            one_per_line = st.toggle("One result per product line & brand", value=True,
                                     help="Hide near-duplicate listings of the same product from the same brand.")
    with care:
        with st.container(border=True):
            st.markdown("#### What matters to you")
            st.segmented_control("Quick presets", list(PRESETS), key="rec_preset", on_change=_apply_preset)
            weights = {}
            for key, (label, _, _, why) in core.FACTORS.items():
                weights[key] = st.slider(label, 0, 10, key=f"w_{key}", help=why, on_change=_clear_preset)
            if sum(weights.values()) == 0:
                st.warning("All weights are zero — using the default Eco Score weights.")

    # ---- Filter + score -------------------------------------------------- #
    mask = df["Price_Range_USD"] <= budget
    if category != "Any":
        mask &= df["Category"] == category
    if attrs:
        mask &= df["Attribute"].isin(attrs)
    if in_stock:
        mask &= df["Availability"] == "In Stock"
    if certified:
        mask &= df["Certification"] != "None"
    pool = df[mask].copy()

    st.divider()
    if pool.empty:
        st.warning("No products match these needs. Try a higher budget, another category or fewer attributes.")
        return

    effective = weights if sum(weights.values()) > 0 else core.DEFAULT_WEIGHTS
    pool["Match_Score"] = core.compute_score(pool, effective)
    pool = pool.sort_values(["Match_Score", "Price_Range_USD"], ascending=[False, True])
    if one_per_line:
        pool = pool.drop_duplicates(["Product_Name", "Brand"])

    h1, h2 = st.columns([3, 1], vertical_alignment="bottom")
    h1.subheader("Your top recommendations")
    count = h2.segmented_control("Show", [6, 12, 24], default=6, format_func=lambda n: f"Top {n}") or 6
    top = pool.head(count)

    m1, m2, m3 = st.columns(3)
    m1.metric("Products considered", f"{len(pool):,}", border=True)
    m2.metric("Best match score", f"{top['Match_Score'].iloc[0]:.1f}", border=True)
    baseline = df if category == "Any" else df[df["Category"] == category]
    m3.metric("Top pick vs average", f"{top['Match_Score'].iloc[0] - core.compute_score(baseline, effective).mean():+.1f} pts",
              border=True, help="How much higher your #1 pick scores than the average product in this category.")

    cols = st.columns(2)
    for i, (_, row) in enumerate(top.iterrows()):
        with cols[i % 2]:
            core.product_card(row, score=row["Match_Score"], score_label=f"#{i + 1} · Your match score",
                              weights=effective)

    with st.expander("Compare your recommendations"):
        chart = top.assign(Label=top["Product_Name"] + " · " + top["Brand"] + " · #" + top["Product_ID"].astype(str))
        fig = px.bar(chart.iloc[::-1], x="Match_Score", y="Label", orientation="h", color="Match_Score",
                     color_continuous_scale=core.SEQ_SCALE, text_auto=".1f",
                     hover_data={"Price_Range_USD": ":$.2f", "Carbon_Footprint_kgCO2e": True, "Label": False},
                     labels={"Match_Score": "Match score", "Label": ""})
        fig.update_layout(height=max(300, 34 * len(chart)), margin=dict(t=10, b=10), coloraxis_showscale=False)
        fig.update_xaxes(range=[0, 100])
        st.plotly_chart(fig, width="stretch")
        st.download_button("Download recommendations (CSV)",
                           top[["Match_Score"] + core.TABLE_COLS].to_csv(index=False).encode("utf-8"),
                           file_name="my_eco_recommendations.csv", mime="text/csv")

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import core

METRICS = {
    "Eco_Score": "Eco Score",
    "Carbon_Footprint_kgCO2e": "Carbon footprint (kg CO₂e)",
    "Water_Usage_Liters": "Water usage (L)",
    "Price_Range_USD": "Price (USD)",
}
RADAR_AXES = {
    "S_Carbon": "Low carbon",
    "S_Water": "Low water",
    "S_Sourcing": "Sourcing",
    "S_Manufacturing": "Clean manufacturing",
    "S_Certification": "Certified",
    "S_Compliance": "ISO 14001",
}
COMPARE_BY = {"Product line": "Product_Name", "Brand": "Brand", "Category": "Category"}


@st.cache_data(show_spinner=False)
def _sample(n: int = 4000) -> pd.DataFrame:
    df = core.load_data()
    return df.sample(n=min(n, len(df)), random_state=42)


def _overview(df: pd.DataFrame):
    c1, c2 = st.columns([1, 2], vertical_alignment="bottom")
    metric = c1.selectbox("Metric", list(METRICS), format_func=METRICS.get)
    split = c2.segmented_control("Colour by", ["None", "Category", "Brand", "Eco_Grade"], default="None",
                                 format_func=lambda c: c.replace("Eco_", ""))
    color = None if split in (None, "None") else split
    kwargs = {}
    if color == "Eco_Grade":
        kwargs = dict(color_discrete_map=core.GRADE_COLORS, category_orders={"Eco_Grade": core.GRADE_ORDER})

    left, right = st.columns(2)
    with left:
        st.markdown(f"**Distribution of {METRICS[metric].lower()}**")
        fig = px.histogram(df, x=metric, color=color, nbins=40, labels={metric: METRICS[metric]}, **kwargs)
        if color is None:
            fig.update_traces(marker_color=core.BRAND)
        fig.update_layout(bargap=0.05, height=380, margin=dict(t=10, b=10), yaxis_title="Products")
        st.plotly_chart(fig, width="stretch")
    with right:
        st.markdown(f"**{METRICS[metric]} by category**")
        fig = px.box(df, x="Category", y=metric, color="Category", labels={metric: METRICS[metric]},
                     color_discrete_sequence=core.CHART_COLORS)
        fig.update_layout(height=380, margin=dict(t=10, b=10), showlegend=False)
        st.plotly_chart(fig, width="stretch")

    st.markdown("**Carbon vs water footprint** (random sample of 4,000 products, sized by price)")
    sample = _sample()
    fig = px.scatter(
        sample, x="Carbon_Footprint_kgCO2e", y="Water_Usage_Liters", color="Eco_Grade", size="Price_Range_USD",
        size_max=10, opacity=0.65, hover_name="Product_Name",
        hover_data={"Brand": True, "Eco_Score": True, "Price_Range_USD": ":$.2f"},
        color_discrete_map=core.GRADE_COLORS, category_orders={"Eco_Grade": core.GRADE_ORDER},
        labels={"Carbon_Footprint_kgCO2e": "Carbon (kg CO₂e)", "Water_Usage_Liters": "Water (L)",
                "Eco_Grade": "Grade", "Price_Range_USD": "Price"},
    )
    fig.update_layout(height=440, margin=dict(t=10, b=10))
    st.plotly_chart(fig, width="stretch")

    st.markdown("**Share of sustainably sourced products by category and manufacturing impact**")
    pivot = (df.assign(Sustainable=(df["Resource_Sourcing"] == "Sustainable") * 100)
             .pivot_table(index="Category", columns="Manufacturing_Impact", values="Sustainable", aggfunc="mean")
             .reindex(columns=["Low", "Medium", "High"]))
    fig = px.imshow(pivot.round(1), text_auto=".1f", color_continuous_scale=core.SEQ_SCALE, aspect="auto",
                    labels=dict(color="% sustainable", x="Manufacturing impact", y=""))
    fig.update_layout(height=380, margin=dict(t=10, b=10))
    st.plotly_chart(fig, width="stretch")


def _compare(df: pd.DataFrame):
    c1, c2 = st.columns([1, 3], vertical_alignment="bottom")
    by_label = c1.segmented_control("Compare by", list(COMPARE_BY), default="Product line")
    by = COMPARE_BY[by_label or "Product line"]
    choices = core.options(df, by)
    default = choices[:3]
    picked = c2.multiselect("Select up to 5 to compare", choices, default=default, max_selections=5,
                            key=f"cmp_{by}")
    if not picked:
        st.info("Select at least one item to compare.")
        return

    sub = df[df[by].isin(picked)]
    agg = (sub.groupby(by)
              .agg(Products=("Product_ID", "count"),
                   Eco_Score=("Eco_Score", "mean"),
                   Carbon=("Carbon_Footprint_kgCO2e", "mean"),
                   Water=("Water_Usage_Liters", "mean"),
                   Price=("Price_Range_USD", "mean"),
                   **{k: (k, "mean") for k in RADAR_AXES})
              .reindex(picked))

    left, right = st.columns(2)
    with left:
        st.markdown("**Sustainability profile** (average sub-scores, 100 = best)")
        fig = go.Figure()
        axes = list(RADAR_AXES.values())
        for name, row in agg.iterrows():
            values = [round(row[k] * 100, 1) for k in RADAR_AXES]
            fig.add_trace(go.Scatterpolar(r=values + values[:1], theta=axes + axes[:1],
                                          fill="toself", name=str(name), opacity=0.55))
        fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                          height=430, margin=dict(t=30, b=30), legend=dict(orientation="h"))
        st.plotly_chart(fig, width="stretch")
    with right:
        st.markdown("**Average raw metrics** (each on its own scale)")
        long = agg[["Carbon", "Water", "Price"]].reset_index().melt(id_vars=by, var_name="Metric", value_name="Value")
        long["Metric"] = long["Metric"].map({"Carbon": "Carbon (kg CO₂e)", "Water": "Water (L)", "Price": "Price (USD)"})
        fig = px.bar(long, x=by, y="Value", color=by, facet_col="Metric", text_auto=".1f",
                     color_discrete_sequence=core.CHART_COLORS)
        fig.update_yaxes(matches=None, showticklabels=True, title=None)
        fig.update_xaxes(showticklabels=False, title=None)
        fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
        fig.update_layout(height=430, margin=dict(t=40, b=10), legend=dict(orientation="h", title=None))
        st.plotly_chart(fig, width="stretch")

    table = agg[["Products", "Eco_Score", "Carbon", "Water", "Price"]].reset_index()
    st.dataframe(
        table, hide_index=True, width="stretch",
        column_config={
            by: by.replace("_", " "),
            "Eco_Score": st.column_config.ProgressColumn("Avg Eco Score", min_value=0, max_value=100, format="%.1f"),
            "Carbon": st.column_config.NumberColumn("Avg carbon (kg CO₂e)", format="%.2f"),
            "Water": st.column_config.NumberColumn("Avg water (L)", format="%.1f"),
            "Price": st.column_config.NumberColumn("Avg price (USD)", format="$%.2f"),
        },
    )


def _explorer(df: pd.DataFrame):
    c1, c2 = st.columns([1, 2])
    query = c1.text_input("Keyword search (any column)", placeholder="e.g. NaturePro, FSC, Organic…")
    default_cols = [c for c in core.TABLE_COLS if c in df.columns]
    all_cols = default_cols + [c for c in df.columns if c not in default_cols]
    cols = c2.multiselect("Columns to display", all_cols, default=default_cols)
    if not cols:
        st.info("Select at least one column to display.")
        return
    view = df
    if query.strip():
        blob = core.search_blob()
        view = df[blob.str.contains(query.strip().lower(), regex=False)]
    st.caption(f"Showing **{len(view):,}** rows × **{len(cols)}** columns")
    if view.empty:
        st.warning(f"No results found for '{query}'.")
        return
    st.dataframe(view[cols], hide_index=True, width="stretch", height=460, column_config=core.column_config())
    d1, d2 = st.columns(2)
    d1.download_button("Download this view (CSV)", view[cols].to_csv(index=False).encode("utf-8"),
                       file_name="eco_products_view.csv", mime="text/csv")
    if d2.toggle("Show summary statistics"):
        st.dataframe(view[cols].describe(include="all").T, width="stretch")


def app():
    df = core.load_data()
    core.page_header("Insights", "Explore the catalogue",
                     "Distributions, comparisons between product lines, brands or categories, "
                     "and the raw records behind them.")
    core.synthetic_notice()
    tab1, tab2, tab3 = st.tabs(["Overview", "Compare", "Records"])
    with tab1:
        _overview(df)
    with tab2:
        _compare(df)
    with tab3:
        _explorer(df)

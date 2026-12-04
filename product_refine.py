import plotly.express as px
import streamlit as st

import core

SORTS = {
    "Eco Score (high → low)": ("Eco_Score", False),
    "Price (low → high)": ("Price_Range_USD", True),
    "Price (high → low)": ("Price_Range_USD", False),
    "Carbon footprint (low → high)": ("Carbon_Footprint_kgCO2e", True),
    "Water usage (low → high)": ("Water_Usage_Liters", True),
}
FILTER_KEYS = ["f_text", "f_cat", "f_brand", "f_attr", "f_cert", "f_src", "f_imp",
               "f_stock", "f_price", "f_carbon", "f_water", "f_score"]


def _reset_filters():
    for key in FILTER_KEYS:
        st.session_state.pop(key, None)


def app():
    df = core.load_data()
    pmin = float(df["Price_Range_USD"].min())
    pmax = float(df["Price_Range_USD"].max())
    price_lo, price_hi = float(int(pmin)), float(int(pmax) + 1)

    core.page_header("Catalogue", "Search and filter every product",
                     "Narrow down the full catalogue, sort it, and export what you find.")
    core.synthetic_notice()

    # ---- Filters (inline panel, this page only) --------------------------- #
    with st.expander("Filters", expanded=True):
        fa, fb, fc = st.columns(3)
        text = fa.text_input("Product name contains", key="f_text", placeholder="bottle, lamp…")
        cats = fa.multiselect("Category", core.options(df, "Category"), key="f_cat",
                              placeholder="All categories")
        brands = fa.multiselect("Brand", core.options(df, "Brand"), key="f_brand",
                                placeholder="All brands")
        attrs = fa.multiselect("Attribute", core.options(df, "Attribute"), key="f_attr",
                               placeholder="All attributes")
        certs = fb.multiselect("Eco-label / certification", core.options(df, "Certification"),
                               key="f_cert", placeholder="All certifications")
        srcs = fb.multiselect("Resource sourcing", core.options(df, "Resource_Sourcing"),
                              key="f_src", placeholder="All sourcing types")
        imps = fb.multiselect("Manufacturing impact", ["Low", "Medium", "High"], key="f_imp",
                              placeholder="All impact levels")
        in_stock = fb.toggle("In stock only", key="f_stock")
        price = fc.slider("Price range (USD)", price_lo, price_hi, (price_lo, price_hi),
                          step=5.0, key="f_price")
        max_carbon = fc.slider("Max carbon footprint (kg CO₂e)", 0.0, 100.0, 100.0, step=1.0,
                               key="f_carbon")
        max_water = fc.slider("Max water usage (L)", 0.0, 200.0, 200.0, step=5.0, key="f_water")
        min_score = fc.slider("Minimum Eco Score", 0, 100, 0, key="f_score")
        fc.button("Reset filters", on_click=_reset_filters, width="stretch")

    # ---- Apply filters --------------------------------------------------- #
    mask = (
        df["Price_Range_USD"].between(price[0], price[1])
        & (df["Carbon_Footprint_kgCO2e"] <= max_carbon)
        & (df["Water_Usage_Liters"] <= max_water)
        & (df["Eco_Score"] >= min_score)
    )
    if text.strip():
        mask &= df["Product_Name"].str.contains(text.strip(), case=False, regex=False)
    for values, col in [(cats, "Category"), (brands, "Brand"), (attrs, "Attribute"),
                        (certs, "Certification"), (srcs, "Resource_Sourcing"),
                        (imps, "Manufacturing_Impact")]:
        if values:
            mask &= df[col].isin(values)
    if in_stock:
        mask &= df["Availability"] == "In Stock"
    result = df[mask]

    # ---- Summary --------------------------------------------------------- #
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Matching products", f"{len(result):,}", border=True,
              help=f"{len(result) / len(df):.1%} of the {len(df):,}-product catalogue")
    if result.empty:
        st.warning("No products match these filters. Try widening the price range or removing a filter.")
        return
    m2.metric("Average Eco Score", f"{result['Eco_Score'].mean():.1f}", border=True)
    m3.metric("Average price", f"${result['Price_Range_USD'].mean():,.2f}", border=True)
    m4.metric("Average carbon", f"{result['Carbon_Footprint_kgCO2e'].mean():.1f} kg", border=True)

    # ---- Results table --------------------------------------------------- #
    s1, s2 = st.columns([2, 1], vertical_alignment="bottom")
    sort_label = s1.selectbox("Sort by", list(SORTS), key="f_sort")
    sort_col, asc = SORTS[sort_label]
    result = result.sort_values(sort_col, ascending=asc)
    s2.download_button(
        "Download results (CSV)",
        result[core.TABLE_COLS].to_csv(index=False).encode("utf-8"),
        file_name="filtered_eco_products.csv",
        mime="text/csv",
        width="stretch",
    )
    st.dataframe(result[core.TABLE_COLS], hide_index=True, width="stretch", height=420,
                 column_config=core.column_config())

    # ---- Interactive insights ------------------------------------------- #
    core.rule()
    st.subheader("Breakdown")
    left, right = st.columns(2)
    with left:
        n = st.number_input("Number of top low-carbon products to show", 1, 25, 5)
        top = result.nsmallest(int(n), "Carbon_Footprint_kgCO2e")
        st.markdown(f"**Top {len(top)} lowest carbon footprint**")
        st.dataframe(top[["Product_Name", "Brand", "Carbon_Footprint_kgCO2e", "Eco_Score", "Price_Range_USD"]],
                     hide_index=True, width="stretch", column_config=core.column_config())
    with right:
        breakdown = st.segmented_control("Breakdown of results by", ["Category", "Brand", "Eco_Grade"],
                                         default="Category", format_func=lambda c: c.replace("Eco_", ""))
        breakdown = breakdown or "Category"
        counts = result[breakdown].value_counts().reset_index()
        counts.columns = [breakdown, "Products"]
        kwargs = {}
        if breakdown == "Eco_Grade":
            kwargs = dict(color=breakdown, color_discrete_map=core.GRADE_COLORS,
                          category_orders={breakdown: core.GRADE_ORDER})
        fig = px.bar(counts, x=breakdown, y="Products", text_auto=True, **kwargs)
        if not kwargs:
            fig.update_traces(marker_color=core.BRAND)
        fig.update_layout(height=340, margin=dict(t=10, b=10), showlegend=False,
                          xaxis_title=breakdown.replace("Eco_", ""))
        st.plotly_chart(fig, width="stretch")

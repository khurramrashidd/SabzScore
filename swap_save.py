import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import core


def _label(row: pd.Series) -> str:
    return (f"#{int(row['Product_ID'])} · ${row['Price_Range_USD']:,.2f} · "
            f"{row['Carbon_Footprint_kgCO2e']:.1f} kg CO₂e · {row['Water_Usage_Liters']:.0f} L · "
            f"Eco {row['Eco_Score']:.1f}")


def app():
    df = core.load_data()
    core.page_header("Swap", "Trade up to a greener alternative",
                     "Pick something you buy today and see what switching would save over a year.")
    core.synthetic_notice()

    # ---- Step 1: current product ---------------------------------------- #
    with st.container(border=True):
        st.markdown("#### Step 1 — your current product")
        c1, c2, c3 = st.columns(3)
        category = c1.selectbox("Category", core.options(df, "Category"), key="sw_cat")
        in_cat = df[df["Category"] == category]
        name = c2.selectbox("Product", core.options(in_cat, "Product_Name"), key="sw_name")
        in_name = in_cat[in_cat["Product_Name"] == name]
        brand = c3.selectbox("Brand", core.options(in_name, "Brand"), key="sw_brand")
        variants = in_name[in_name["Brand"] == brand].sort_values("Price_Range_USD")
        if variants.empty:
            st.warning("No listings found for this combination.")
            return
        labels = {int(r["Product_ID"]): _label(r) for _, r in variants.iterrows()}
        median_idx = len(variants) // 2
        pid = st.selectbox(f"Listing ({len(variants)} available — sorted by price)", list(labels),
                           index=median_idx, format_func=labels.get, key="sw_pid")
        current = variants[variants["Product_ID"] == pid].iloc[0]

    # ---- Step 2: swap rules --------------------------------------------- #
    with st.container(border=True):
        st.markdown("#### Step 2 — swap rules")
        r1, r2, r3 = st.columns(3)
        tolerance = r1.slider("Max price increase", 0, 100, 20, step=5, format="%d%%",
                              help="How much more you are willing to pay than your current product.")
        per_year = r2.number_input("Units you buy per year", 1, 1000, 12)
        any_product = r3.toggle("Any product in the category", value=True,
                                help="Off = only alternatives of the same product line.")
        in_stock = r3.toggle("In stock only", value=True, key="sw_stock")

    max_price = current["Price_Range_USD"] * (1 + tolerance / 100)
    cand = df[(df["Category"] == category)
              & (df["Product_ID"] != current["Product_ID"])
              & (df["Price_Range_USD"] <= max_price)
              & (df["Carbon_Footprint_kgCO2e"] < current["Carbon_Footprint_kgCO2e"])
              & (df["Water_Usage_Liters"] <= current["Water_Usage_Liters"])
              & (df["Eco_Score"] > current["Eco_Score"])]
    if not any_product:
        cand = cand[cand["Product_Name"] == current["Product_Name"]]
    if in_stock:
        cand = cand[cand["Availability"] == "In Stock"]

    core.rule()
    st.markdown("#### Step 3 — greener alternatives")
    left, right = st.columns([1, 2], gap="large")
    with left:
        st.markdown("**You use today**")
        core.product_card(current)

    if cand.empty:
        with right:
            st.info("No greener alternative within these rules. Try allowing a bigger price increase, "
                    "switching on *Any product in the category*, or including out-of-stock items.")
        return

    cand = cand.assign(
        CO2_Saved=current["Carbon_Footprint_kgCO2e"] - cand["Carbon_Footprint_kgCO2e"],
        Water_Saved=current["Water_Usage_Liters"] - cand["Water_Usage_Liters"],
        Price_Diff=cand["Price_Range_USD"] - current["Price_Range_USD"],
    ).sort_values(["Eco_Score", "CO2_Saved"], ascending=False).drop_duplicates(["Product_Name", "Brand"])
    best = cand.iloc[0]

    with right:
        st.markdown(f"**Best swap** — found {len(cand):,} greener options")
        a1, a2, a3 = st.columns(3)
        a1.metric("CO₂e saved / year", f"{best['CO2_Saved'] * per_year:,.1f} kg", border=True,
                  delta=f"-{best['CO2_Saved'] / current['Carbon_Footprint_kgCO2e']:.0%} per unit",
                  delta_color="inverse")
        a2.metric("Water saved / year", f"{best['Water_Saved'] * per_year:,.0f} L", border=True,
                  delta=f"-{best['Water_Saved'] / current['Water_Usage_Liters']:.0%} per unit"
                  if best["Water_Saved"] > 0 else "same per unit", delta_color="inverse")
        a3.metric("Cost change / year", core.money_signed(best["Price_Diff"] * per_year), border=True,
                  delta=f"{core.money_signed(best['Price_Diff'])} per unit", delta_color="inverse")

        fig = go.Figure()
        metrics = ["Carbon (kg CO₂e)", "Water (L)", "Eco Score"]
        fig.add_bar(name="Current", x=metrics, marker_color="#C7CAD9",
                    y=[current["Carbon_Footprint_kgCO2e"], current["Water_Usage_Liters"], current["Eco_Score"]])
        fig.add_bar(name="Best swap", x=metrics, marker_color=core.BRAND,
                    y=[best["Carbon_Footprint_kgCO2e"], best["Water_Usage_Liters"], best["Eco_Score"]])
        fig.update_layout(barmode="group", height=300, margin=dict(t=10, b=10), legend=dict(orientation="h"))
        st.plotly_chart(fig, width="stretch")

    st.markdown("**Top alternatives** (one per product line & brand)")
    cols = st.columns(3)
    for i, (_, row) in enumerate(cand.head(6).iterrows()):
        with cols[i % 3]:
            core.product_card(
                row,
                extra=(f"<span class='ib-muted'>Saves <b>{row['CO2_Saved']:.1f} kg CO₂e</b> and "
                       f"<b>{row['Water_Saved']:.0f} L</b> per unit · price "
                       f"<b>{core.money_signed(row['Price_Diff'])}</b></span>"),
            )

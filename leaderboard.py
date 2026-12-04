import pandas as pd
import plotly.express as px
import streamlit as st

import core


def _ranking(df: pd.DataFrame, by: str) -> pd.DataFrame:
    out = (df.groupby(by)
             .agg(Products=("Product_ID", "count"),
                  Eco_Score=("Eco_Score", "mean"),
                  Grade_A=("Eco_Grade", lambda s: (s == "A").mean() * 100),
                  Sustainable=("Resource_Sourcing", lambda s: (s == "Sustainable").mean() * 100),
                  Certified=("Certification", lambda s: (s != "None").mean() * 100),
                  Carbon=("Carbon_Footprint_kgCO2e", "mean"),
                  Water=("Water_Usage_Liters", "mean"),
                  Price=("Price_Range_USD", "mean"))
             .sort_values("Eco_Score", ascending=False)
             .reset_index())
    out.insert(0, "Rank", range(1, len(out) + 1))
    out["Rank"] = out["Rank"].astype(str)
    return out


def _ranking_config(by: str) -> dict:
    pct = lambda label: st.column_config.ProgressColumn(label, min_value=0, max_value=100, format="%.1f%%")
    return {
        "Rank": st.column_config.TextColumn("Rank", width="small"),
        by: by.replace("_", " "),
        "Eco_Score": st.column_config.ProgressColumn("Avg Eco Score", min_value=0, max_value=100, format="%.2f"),
        "Grade_A": pct("Grade A share"),
        "Sustainable": pct("Sustainably sourced"),
        "Certified": pct("Certified"),
        "Carbon": st.column_config.NumberColumn("Avg carbon (kg)", format="%.2f"),
        "Water": st.column_config.NumberColumn("Avg water (L)", format="%.1f"),
        "Price": st.column_config.NumberColumn("Avg price", format="$%.2f"),
    }


def app():
    df = core.load_data()
    core.page_header("Rankings", "Who leads on sustainability",
                     "Brands, categories and product lines ordered by mean Eco Score.")
    core.synthetic_notice()

    scope = st.selectbox("Scope", ["All categories"] + core.options(df, "Category"))
    data = df if scope == "All categories" else df[df["Category"] == scope]

    tab1, tab2, tab3 = st.tabs(["Brands", "Categories & lines", "Best products"])

    with tab1:
        brands = _ranking(data, "Brand")
        leader = brands.iloc[0]
        st.success(f"**{leader['Brand']}** leads {scope.lower() if scope != 'All categories' else 'overall'} "
                   f"with an average Eco Score of **{leader['Eco_Score']:.2f}** across {leader['Products']:,} products.")
        st.dataframe(brands, hide_index=True, width="stretch", column_config=_ranking_config("Brand"))

        heat = df.pivot_table(index="Brand", columns="Category", values="Eco_Score", aggfunc="mean").round(1)
        st.markdown("**Average Eco Score: brand × category**")
        st.caption("Colours are stretched to show differences — brand averages sit within about "
                   f"{heat.max().max() - heat.min().min():.1f} points of each other.")
        fig = px.imshow(heat, text_auto=".1f", color_continuous_scale=core.SEQ_SCALE, aspect="auto",
                        labels=dict(color="Avg Eco Score", x="", y=""))
        fig.update_layout(height=380, margin=dict(t=10, b=10))
        st.plotly_chart(fig, width="stretch")

    with tab2:
        if scope == "All categories":
            cats = _ranking(data, "Category")
            st.dataframe(cats, hide_index=True, width="stretch", column_config=_ranking_config("Category"))
        lines = _ranking(data, "Product_Name")
        st.markdown(f"**Product lines ranked** ({len(lines)} lines)")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("Top 10")
            fig = px.bar(lines.head(10).iloc[::-1], x="Eco_Score", y="Product_Name", orientation="h",
                         text_auto=".1f", labels={"Eco_Score": "Avg Eco Score", "Product_Name": ""})
            fig.update_traces(marker_color=core.BRAND)
            fig.update_layout(height=380, margin=dict(t=10, b=10))
            st.plotly_chart(fig, width="stretch")
        with c2:
            st.markdown("Bottom 10")
            fig = px.bar(lines.tail(10), x="Eco_Score", y="Product_Name", orientation="h",
                         text_auto=".1f", labels={"Eco_Score": "Avg Eco Score", "Product_Name": ""})
            fig.update_traces(marker_color=core.GRADE_COLORS["D"])
            fig.update_layout(height=380, margin=dict(t=10, b=10))
            st.plotly_chart(fig, width="stretch")
        st.dataframe(lines, hide_index=True, width="stretch", column_config=_ranking_config("Product_Name"))

    with tab3:
        in_stock = st.toggle("In stock only", value=True, key="lb_stock")
        pool = data[data["Availability"] == "In Stock"] if in_stock else data
        best = (pool.sort_values(["Eco_Score", "Price_Range_USD"], ascending=[False, True])
                    .groupby("Category", sort=False).head(3)
                    .sort_values(["Category", "Eco_Score"], ascending=[True, False]))
        st.caption("Top 3 products by Eco Score in each category.")
        st.dataframe(best[core.TABLE_COLS], hide_index=True, width="stretch", column_config=core.column_config())

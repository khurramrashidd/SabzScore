import pandas as pd
import plotly.express as px
import streamlit as st

import core


def app():
    df = core.load_data()

    core.lede(
        "Know what a product really costs the planet.",
        "SabzScore turns carbon, water, sourcing, manufacturing and certification data into one "
        "transparent 0–100 rating — then lets you re-weight it around what you care about.",
        [
            (f"{len(df):,}", "Products rated"),
            (f"{df['Eco_Score'].mean():.1f}", "Mean Eco Score"),
            (f"{(df['Eco_Grade'] == 'A').mean():.0%}", "Grade A"),
            (f"{(df['Resource_Sourcing'] == 'Sustainable').mean():.0%}", "Sustainably sourced"),
        ],
    )
    core.synthetic_notice(full=True)

    # ---- Entry points ----------------------------------------------------- #
    st.subheader("Start here")
    cols = st.columns(4)
    entries = [
        ("recommend", "Set your budget and priorities, get a ranked shortlist."),
        ("search", "Filter the full catalogue and export what you find."),
        ("swap", "Find a greener alternative and see what it saves per year."),
        ("real", "Check the ratings against manufacturer-published footprints."),
    ]
    for col, (key, text) in zip(cols, entries):
        with col.container(border=True):
            page = core.PAGES.get(key)
            if page is not None:
                st.page_link(page, label=f"**{page.title}**")
            st.caption(text)

    core.rule()

    # ---- Charts ----------------------------------------------------------- #
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**How scores are distributed**")
        fig = px.histogram(
            df, x="Eco_Score", color="Eco_Grade", nbins=40,
            category_orders={"Eco_Grade": core.GRADE_ORDER},
            color_discrete_map=core.GRADE_COLORS,
            labels={"Eco_Score": "Eco Score", "Eco_Grade": "Grade"},
        )
        fig.update_layout(bargap=0.04, height=350, margin=dict(t=10, b=10), yaxis_title="Products")
        st.plotly_chart(fig, width="stretch")
    with c2:
        st.markdown("**Mean score by category**")
        cat = (df.groupby("Category", as_index=False)["Eco_Score"].mean()
               .sort_values("Eco_Score"))
        fig = px.bar(cat, x="Eco_Score", y="Category", orientation="h", text_auto=".1f",
                     labels={"Eco_Score": "Mean Eco Score"})
        fig.update_traces(marker_color=core.BRAND)
        fig.update_layout(height=350, margin=dict(t=10, b=10))
        fig.update_xaxes(range=[0, 100])
        st.plotly_chart(fig, width="stretch")

    core.rule()

    # ---- Top picks -------------------------------------------------------- #
    st.subheader("Highest rated, in stock")
    st.caption("One listing per product line, ranked by Eco Score then price.")
    top = (df[df["Availability"] == "In Stock"]
           .sort_values(["Eco_Score", "Price_Range_USD"], ascending=[False, True])
           .drop_duplicates("Product_Name")
           .head(4))
    cols = st.columns(len(top)) if len(top) else []
    for col, (_, row) in zip(cols, top.iterrows()):
        with col.container(border=True):
            st.markdown(f"**{row['Product_Name']}**")
            st.caption(f"{row['Brand']} · {row['Category']}")
            core.grade_badge(row["Eco_Grade"])
            st.progress(row["Eco_Score"] / 100, text=f"Eco Score {row['Eco_Score']:.1f}")
            st.markdown(f"<span class='ib-muted'>${row['Price_Range_USD']:,.2f} · "
                        f"{row['Carbon_Footprint_kgCO2e']:.1f} kg CO₂e · "
                        f"{row['Water_Usage_Liters']:.0f} L</span>", unsafe_allow_html=True)

    core.rule()

    # ---- Method ----------------------------------------------------------- #
    m1, m2 = st.columns(2)
    with m1.expander("How the Eco Score is calculated"):
        st.markdown(
            "Each product scores **0 to 100**. Every factor below becomes a 0–1 sub-score "
            "(1 = best for the planet) and is multiplied by its weight. On **Recommend** you can "
            "change these weights to build a score around your own priorities."
        )
        method = pd.DataFrame(
            [(label, f"{w}%", why) for label, w, _, why in core.FACTORS.values()],
            columns=["Factor", "Default weight", "How it is scored"],
        )
        st.dataframe(method, hide_index=True, width="stretch")
        st.markdown(" · ".join(f"**{g}** ≥ {cut} — {core.GRADE_LABEL[g]}"
                               for cut, g in core.GRADE_BINS[:-1])
                    + f" · **D** below {core.GRADE_BINS[-2][0]} — {core.GRADE_LABEL['D']}")
    with m2.expander("Where the data comes from"):
        st.markdown(
            f"**Catalogue — synthetic.** The {len(df):,} products, brands, prices and "
            "environmental figures were generated for this project. They are realistic in shape "
            "and fine for demonstrating the scoring, filtering and recommendation logic, but they "
            "are **not real measurements** and must not be used to judge any actual product or "
            "brand.\n\n"
            f"**Benchmarks — real.** 1,226 electronics products with footprints published by their "
            f"manufacturers, from [{core.REAL_SOURCE_NAME}]({core.REAL_SOURCE_URL}), licensed "
            f"under the {core.REAL_SOURCE_LICENSE}."
        )

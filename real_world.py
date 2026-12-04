"""Real World Data — manufacturer-published product carbon footprints.

Everything on this page comes from the Boavizta open dataset, which collects
figures from companies' own Product Carbon Footprint reports. It is here as a
reality check against the synthetic catalogue the rest of the app uses.
"""

import plotly.express as px
import streamlit as st

import core

PHASES = ["Manufacturing", "Use", "Transport", "End of life"]
PHASE_COLORS = {"Manufacturing": "#4F46E5", "Use": "#0D9488",
                "Transport": "#D97706", "End of life": "#7C3AED"}


def _table_config() -> dict:
    return {
        "Product": st.column_config.TextColumn("Product", width="large"),
        "Manufacturer": "Maker",
        "Type": "Type",
        "Footprint_kgCO2e": st.column_config.NumberColumn("Total kg CO₂e", format="%.0f"),
        "Per_Year_kgCO2e": st.column_config.NumberColumn("Per year", format="%.1f"),
        "Lifetime_Years": st.column_config.NumberColumn("Lifetime (yrs)", format="%.1f"),
        "Yearly_Energy_kWh": st.column_config.NumberColumn("Energy (kWh/yr)", format="%.0f"),
        "Reported": "Report date",
        "Source": st.column_config.LinkColumn("Report", display_text="PDF ↗", width="small"),
    }


def app():
    df = core.load_real_data()

    core.page_header(
        "Benchmarks", "Real manufacturer-published footprints",
        "Carbon figures taken from companies' own Product Carbon Footprint reports — "
        "a reality check against the synthetic catalogue.",
    )
    st.info(
        f"**Real, not generated.** {len(df):,} products from "
        f"{df['Manufacturer'].nunique()} manufacturers, each figure taken from that company's own "
        f"Product Carbon Footprint report. Source: [{core.REAL_SOURCE_NAME}]({core.REAL_SOURCE_URL}), "
        f"licensed under the {core.REAL_SOURCE_LICENSE}. Electronics only, and there are no water, "
        f"price or certification figures here — which is exactly why the rest of the app runs on a "
        f"synthetic catalogue.",
        )

    # ---- Filters ---------------------------------------------------------- #
    types = df["Type"].value_counts()
    common = [t for t, n in types.items() if n >= 10]
    f1, f2 = st.columns([2, 2])
    picked_types = f1.multiselect("Product type", list(types.index), default=common[:6],
                                  placeholder="All types")
    picked_makers = f2.multiselect("Manufacturer", core.options(df, "Manufacturer"),
                                   placeholder="All manufacturers")
    view = df
    if picked_types:
        view = view[view["Type"].isin(picked_types)]
    if picked_makers:
        view = view[view["Manufacturer"].isin(picked_makers)]
    if view.empty:
        st.warning("No products match these filters.")
        return

    # ---- KPIs ------------------------------------------------------------- #
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Products shown", f"{len(view):,}", border=True)
    k2.metric("Median footprint", f"{view['Footprint_kgCO2e'].median():,.0f} kg CO₂e", border=True)
    k3.metric("Lowest", f"{view['Footprint_kgCO2e'].min():,.0f} kg", border=True,
              help=view.loc[view["Footprint_kgCO2e"].idxmin(), "Product"])
    k4.metric("Highest", f"{view['Footprint_kgCO2e'].max():,.0f} kg", border=True,
              help=view.loc[view["Footprint_kgCO2e"].idxmax(), "Product"])

    tab1, tab2, tab3 = st.tabs(["Footprints", "Lifecycle", "Records"])

    # ---- Footprints ------------------------------------------------------- #
    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Footprint by product type** (log scale — a server dwarfs a phone)")
            order = (view.groupby("Type")["Footprint_kgCO2e"].median()
                         .sort_values().index.tolist())
            fig = px.box(view, x="Footprint_kgCO2e", y="Type", color="Type", log_x=True,
                         category_orders={"Type": order}, points=False,
                         labels={"Footprint_kgCO2e": "kg CO₂e over full life"},
                         color_discrete_sequence=core.CHART_COLORS)
            fig.update_layout(height=400, margin=dict(t=10, b=10), showlegend=False)
            st.plotly_chart(fig, width="stretch")
        with c2:
            st.markdown("**Median footprint by manufacturer**")
            makers = (view.groupby("Manufacturer")
                          .agg(Median=("Footprint_kgCO2e", "median"), Products=("Product", "count"))
                          .query("Products >= 3").sort_values("Median"))
            if makers.empty:
                st.caption("Not enough products per manufacturer in this selection.")
            else:
                fig = px.bar(makers.reset_index(), x="Median", y="Manufacturer", orientation="h",
                             text_auto=".0f", color="Median", color_continuous_scale=core.SEQ_SCALE[::-1],
                             hover_data={"Products": True},
                             labels={"Median": "Median kg CO₂e"})
                fig.update_layout(height=400, margin=dict(t=10, b=10), coloraxis_showscale=False)
                st.plotly_chart(fig, width="stretch")
            st.caption("Manufacturers with at least 3 products in the current selection. "
                       "Product mix differs between makers, so this is not a like-for-like ranking.")

        st.markdown("**Footprint vs expected lifetime** — further right and lower is better value per year")
        plot = view[view["Lifetime_Years"].notna()]
        if not plot.empty:
            fig = px.scatter(plot, x="Lifetime_Years", y="Footprint_kgCO2e", color="Type",
                             log_y=True, hover_name="Product", opacity=0.7,
                             hover_data={"Manufacturer": True, "Per_Year_kgCO2e": True},
                             color_discrete_sequence=core.CHART_COLORS,
                             labels={"Lifetime_Years": "Declared lifetime (years)",
                                     "Footprint_kgCO2e": "kg CO₂e over full life",
                                     "Per_Year_kgCO2e": "kg CO₂e / year"})
            fig.update_layout(height=420, margin=dict(t=10, b=10))
            st.plotly_chart(fig, width="stretch")

    # ---- Lifecycle -------------------------------------------------------- #
    with tab2:
        ok = view[view["Lifecycle_OK"]]
        st.caption(f"Based on the {len(ok):,} products whose reported lifecycle percentages add up "
                   f"correctly. Reports that omit a phase are left out of this view.")
        if ok.empty:
            st.warning("No products in this selection report a complete lifecycle breakdown.")
        else:
            split = ok.groupby("Type")[PHASES].mean().dropna(how="all")
            counts = ok.groupby("Type").size()
            split = split[counts.reindex(split.index) >= 3]
            if split.empty:
                st.warning("Not enough products per type for a breakdown.")
            else:
                long = (split.reset_index()
                             .melt(id_vars="Type", var_name="Phase", value_name="Share"))
                fig = px.bar(long, x="Share", y="Type", color="Phase", orientation="h",
                             color_discrete_map=PHASE_COLORS, text_auto=".0f",
                             category_orders={"Phase": PHASES},
                             labels={"Share": "% of total footprint"})
                fig.update_layout(height=420, margin=dict(t=10, b=10), barmode="stack",
                                  legend=dict(orientation="h"))
                st.plotly_chart(fig, width="stretch")
                top = split["Manufacturing"].idxmax()
                st.success(
                    f"**Making the device usually costs more carbon than running it.** For "
                    f"{top.lower()}s, manufacturing is {split.loc[top, 'Manufacturing']:.0f}% of the "
                    f"total footprint. That is why keeping a device longer, or buying refurbished, "
                    f"beats replacing it with a more efficient model.",
                    )

    # ---- Browse ----------------------------------------------------------- #
    with tab3:
        search = st.text_input("Search product or manufacturer",
                               placeholder="e.g. MacBook, ThinkPad, Fairphone…")
        table = view
        if search.strip():
            q = search.strip().lower()
            table = table[table["Product"].str.lower().str.contains(q, regex=False)
                          | table["Manufacturer"].str.lower().str.contains(q, regex=False)]
        st.caption(f"{len(table):,} products")
        cols = ["Product", "Manufacturer", "Type", "Footprint_kgCO2e", "Per_Year_kgCO2e",
                "Lifetime_Years", "Yearly_Energy_kWh", "Reported", "Source"]
        if table.empty:
            st.warning(f"Nothing matches '{search}'.")
        else:
            st.dataframe(table[cols].sort_values("Footprint_kgCO2e"), hide_index=True,
                         width="stretch", height=430, column_config=_table_config())
            st.download_button("Download this view (CSV)",
                               table[cols].to_csv(index=False).encode("utf-8"),
                               file_name="real_world_carbon_footprints.csv", mime="text/csv")
        st.caption(f"Data: [{core.REAL_SOURCE_NAME}]({core.REAL_SOURCE_URL}) · "
                   f"{core.REAL_SOURCE_LICENSE}. Figures are as published by each manufacturer; "
                   f"methodologies differ between companies, so cross-brand comparisons are indicative.")

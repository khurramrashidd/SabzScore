import streamlit as st

import core
import data_Visual
import fast
import home
import leaderboard
import product_refine
import real_world
import swap_save

st.set_page_config(
    page_title=f"{core.APP_NAME} — {core.APP_TAGLINE}",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)
core.inject_css()
core.masthead()

core.PAGES.update(
    home=st.Page(home.app, title="Overview", default=True),
    recommend=st.Page(fast.app, title="Recommend", url_path="recommend"),
    search=st.Page(product_refine.app, title="Catalogue", url_path="catalogue"),
    swap=st.Page(swap_save.app, title="Swap", url_path="swap"),
    visualize=st.Page(data_Visual.app, title="Insights", url_path="insights"),
    leaderboard=st.Page(leaderboard.app, title="Rankings", url_path="rankings"),
    real=st.Page(real_world.app, title="Benchmarks", url_path="benchmarks"),
)
P = core.PAGES

navigation = st.navigation(
    [P["home"], P["recommend"], P["search"], P["swap"],
     P["visualize"], P["leaderboard"], P["real"]],
    position="top",
)
navigation.run()
core.footer()

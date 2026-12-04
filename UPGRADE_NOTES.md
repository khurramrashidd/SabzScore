# Changelog

## v3.0 — SabzScore, Ibtidaa Tech design system (current)

First release in the standalone `SabzScore` repository. The code is a direct descendant of the
hackathon-era *Sustainable Products Customization App Engine*, rebuilt and rebranded so the two no
longer resemble each other.

### Identity and layout

| Change | Detail |
|---|---|
| **Navigation** | Moved from the sidebar to a **top bar**. Page filters now live inline on their own pages, so the sidebar is no longer used for navigation. |
| **Page names** | Home → Overview · Customize & Recommend → Recommend · Search & Filter → Catalogue · Swap & Save → Swap · Data Visualization → Insights · Leaderboard → Rankings · Real World Data → Benchmarks. |
| **Masthead** | Monogram mark, product name, tagline and "by Ibtidaa Tech" on every page, with version and SDG 12 chips. |
| **Landing block** | Replaced the green gradient hero with an indigo/teal lede carrying four headline figures. |
| **Design system** | Indigo `#4F46E5` + teal `#0D9488` on white, Plus Jakarta Sans, JetBrains Mono for code, 0.7rem radii. Defined once in `.streamlit/config.toml` (including chart categorical and sequential palettes) plus `core.CSS`, so it is reusable across Ibtidaa products. |
| **Emoji removed** | Every emoji is gone from the interface. Headings use an eyebrow label + title pattern instead of icons. |
| **Grade palette** | Re-mapped from the traffic-light greens/reds to the brand scale: A teal, B indigo, C amber, D rose. |
| **Catalogue filters** | Moved out of the sidebar into an inline three-column panel, which suits the top-nav layout. |

### Fixes found while rebuilding

- `st.Page(..., url_path=...)` on the **default** page caused a "Page not found" dialog when that
  URL was opened directly. The default page now lives at the site root.
- Material Symbol icon names rendered as literal text ("tune", "search") when the icon font failed
  to load. All icon arguments were removed rather than left as a visual risk.

### Unchanged from v2.0

The Eco Score method, all seven pages' analytics, the Boavizta dataset and every data disclaimer
carry over as they were.

---

## v2.0 — Real-world data and disclaimers

| Change | Detail |
|---|---|
| **New page: Real World Data** | 1,226 real electronics products with manufacturer-published carbon footprints. Filters by type and maker; log-scale footprint box plots; median by manufacturer; footprint vs lifetime scatter; lifecycle phase breakdown; searchable table linking each source PDF; CSV export. |
| **New file** | `boavizta-data-us.csv` (367 KB) from [Boavizta](https://github.com/Boavizta/environmental-footprint-data), ODbL v1.0, attributed in the app and README. |
| **Synthetic-data disclaimer** | A notice on every page using the generated catalogue, a full explanation on the landing page, and a section at the top of the README. |

### Finding from the real data

Manufacturing, not electricity, dominates the footprint of personal devices: 80% for laptops,
78% for smartphones, 63% for monitors. Servers are the opposite at 17% manufacturing and 83% use.
That is the argument for keeping a laptop longer rather than replacing it with a more efficient one.

---

## v1.0 — the rebuild

| File | Status | What it does |
|---|---|---|
| `main.py` | rewritten | Navigation, page config, branding, footer. Entry point. |
| `core.py` | new | Shared data loading (cached once), Eco Score logic, product cards, theme. |
| `home.py` | rewritten | Live KPIs, quick links, score distribution, category averages, top picks, method. |
| `fast.py` | rewritten | Weighted recommendations replacing the ML prediction page. |
| `product_refine.py` | rewritten | Twelve filters, sorting, CSV download, low-carbon top N, breakdown chart. |
| `data_Visual.py` | rewritten | Overview charts, comparison with a normalised radar, record explorer. |
| `leaderboard.py` | new | Brand, category and product-line rankings. |
| `swap_save.py` | new | Greener alternatives with yearly CO₂e / water / cost change. |
| `requirements.txt` | updated | Streamlit 1.68.0, pandas 3.1.2, numpy 2.3.5, plotly 7.2.0. ML libraries removed. |

### Bugs fixed in v1.0

1. The filter page rendered on **every** page (`product_refine.py` called `app()` at import).
2. The ML page crashed when the sustainability score went negative (`st.progress` with values down to −20).
3. The radar chart plotted text ("Low/Medium/High") and clipped water and price at 100.
4. Product comparison listed 50,000 duplicate names when only 35 were unique.
5. The home page showed hard-coded products; its sidebar filters did nothing.
6. Three ML models retrained on 50,000 rows on every click; the CSV was re-read on every click.
7. `st.set_option("deprecation.showPyplotGlobalUse")` would crash on any newer Streamlit.
8. Missing certifications were silently filled with "Energy Star" / "ISO 14001"; they are now "None".

### Why the ML models were removed

Cross-validation of the old RandomForest gave ~33% accuracy — chance level for three classes — and
two of its four inputs were random numbers. Resource sourcing is not related to carbon, water,
impact or price in this data, so no model can learn it. Recommendations use a transparent,
rule-based Eco Score instead.

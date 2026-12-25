# SabzScore

**Sustainable product intelligence — by [Ibtidaa Tech](https://ibtidaatech.com)**

*Sabz* (سبز / सब्ज़) means **green**. SabzScore turns a product's carbon, water, sourcing,
manufacturing and certification data into one transparent 0–100 rating, then lets you re-weight that
rating around the things you personally care about.

Aligned with **UN SDG 12 — Responsible Consumption and Production**.

**Live demo:** https://sabzscore.streamlit.app/

---

## Data disclaimer

The main 50,000-product catalogue in this repository
(`eco_friendly_product_recommendation_data_consistent_names.csv`) is **synthetic**. It was generated
for this project. The product names, brands, prices, carbon figures, water figures and
certifications are **illustrative, not real measurements**.

- Valid for: demonstrating the scoring, filtering, recommendation and visualisation logic.
- Not valid for: judging any real product, brand or company, or citing as evidence.

Because synthetic data alone proves little, the app also ships a **Benchmarks** page built on
manufacturer-published figures — see [Data sources](#data-sources).

---

## Pages

| Page | What it does |
|---|---|
| **Overview** | Catalogue headline figures, score distribution, category averages, highest-rated in-stock products, and the full scoring method. |
| **Recommend** | Set category, budget and required attributes, then weight the six sustainability factors with sliders or four presets. Products are re-ranked by *your* score, each with a per-factor breakdown. |
| **Catalogue** | Twelve filters across brand, category, attribute, certification, sourcing, impact, price, carbon, water and Eco Score. Sorting, CSV export and a breakdown chart. |
| **Swap** | Pick a product you buy today and find greener alternatives within your price tolerance. Shows CO₂e, water and cost change per year. |
| **Insights** | Distributions, box plots by category, a carbon-vs-water scatter, a sourcing heatmap, a normalised radar comparison, and a searchable record explorer. |
| **Rankings** | Brand, category and product-line rankings, a brand × category heatmap, and the top three products per category. |
| **Benchmarks** | 1,226 **real** electronics products with manufacturer-published carbon footprints, lifecycle phase breakdowns and links to the original PDF reports. |

---

## The Eco Score

Each product scores **0–100**. Every factor is normalised to a 0–1 sub-score (1 = best for the
planet), then combined using weights:

| Factor | Default weight | How it is scored |
|---|---|---|
| Carbon footprint | 30% | Lower kg CO₂e scores higher (0–100 kg scale) |
| Water usage | 20% | Lower litres scores higher (0–200 L scale) |
| Resource sourcing | 20% | Sustainable = full, Partially = half, Non-Sustainable = zero |
| Manufacturing impact | 15% | Low = full, Medium = half, High = zero |
| Eco certification | 10% | Full points for FSC, Fair Trade, USDA Organic or Energy Star |
| ISO 14001 compliance | 5% | Full points when the maker complies |

**Grades:** A ≥ 75 (Highly sustainable) · B ≥ 60 (Sustainable) · C ≥ 45 (Moderately sustainable) ·
D below 45 (Low sustainability).

On the **Recommend** page these weights are user-adjustable, producing a personal match score rather
than a one-size-fits-all rating.

### Why there is no ML model

An earlier version of this codebase trained Random Forest, XGBoost and LightGBM models to predict a
product's resource sourcing. Cross-validation returns roughly **33% accuracy — chance level for
three classes** — because sourcing is statistically independent of carbon, water, manufacturing
impact and price in the generated data. No model can learn a relationship that is not there, so the
prediction was replaced with the transparent rule-based score above and the ML dependencies were
removed.

---

## Data sources

| File | Rows | Type | Licence |
|---|---|---|---|
| `eco_friendly_product_recommendation_data_consistent_names.csv` | 50,000 | **Synthetic** — generated for this project | Project data |
| `eco_friendly_product5.csv` | 5,000 | **Synthetic** — smaller sample, kept for reference | Project data |
| `boavizta-data-us.csv` | 1,226 | **Real** — manufacturer-published carbon footprints | ODbL v1.0 |

The real dataset comes from
[Boavizta / environmental-footprint-data](https://github.com/Boavizta/environmental-footprint-data),
which compiles figures from companies' own Product Carbon Footprint reports (Dell, Lenovo, HP,
Apple, Google, Microsoft, Samsung, Fairphone and others). It is published under the
[Open Database License (ODbL) v1.0](http://opendatacommons.org/licenses/odbl/1.0/) and is used here
with attribution. It covers electronics only and has no water, price or certification fields, which
is why the rest of the app runs on the synthetic catalogue.

**A finding worth noting:** across this real data, manufacturing dominates the footprint of personal
devices — 80% for laptops, 78% for smartphones, 63% for monitors. Servers invert this at 17%
manufacturing and 83% use. Keeping a laptop longer beats replacing it with a more efficient model.

---

## Tech stack

- **Language:** Python 3.11+ (deployed on 3.14)
- **Framework:** Streamlit 1.68 — top navigation, custom design-system theme
- **Data:** pandas 3.1, numpy 2.3
- **Charts:** Plotly 7.2
- **Deployment:** Streamlit Community Cloud

---

## Getting started

```bash
git clone https://github.com/khurramrashidd/SabzScore.git
cd SabzScore
pip install -r requirements.txt
streamlit run main.py
```

Then open <http://localhost:8501>.

**On Windows**, if several Python versions are installed, pin the launcher:

```cmd
py -3.14 -m pip install -r requirements.txt
py -3.14 -m streamlit run main.py --server.port 8600
```

> If you see `WinError 10013`, the port is reserved by Windows. Pick another with
> `--server.port 9100`, or list reserved ranges with
> `netsh interface ipv4 show excludedportrange protocol=tcp`.

### Deploy

On Streamlit Community Cloud:

- **Main file:** `main.py`
- **Python version:** 3.14 (Advanced settings, or App settings → General)
- **Dependencies:** `requirements.txt`
- No secrets or environment variables required.

Pushing to `main` triggers an automatic redeploy.

---

## Project structure

```
main.py                 Entry point: page config, top navigation, masthead
core.py                 Design system, data loading, Eco Score logic, shared components
home.py                 Overview
fast.py                 Recommend
product_refine.py       Catalogue
swap_save.py            Swap
data_Visual.py          Insights
leaderboard.py          Rankings
real_world.py           Benchmarks
.streamlit/config.toml  Theme tokens: palette, fonts, radii, chart colours
UPGRADE_NOTES.md        Changelog
```

This repository is a clean start: the Heroku-era `Procfile`, `setup.sh` and the stale `req.txt`
from the original project were not carried over. They remain in the
[original repository](https://github.com/khurramrashidd/Sustainable-Products-Customization-App-Engine).

---

## Design system

SabzScore uses the Ibtidaa Tech house style, defined once in `.streamlit/config.toml` and
`core.CSS` so it can be reused across other Ibtidaa products:

| Token | Value |
|---|---|
| Brand | `#4F46E5` indigo |
| Accent | `#0D9488` teal |
| Ink | `#111827` |
| Surface | `#F5F6FB` |
| Border | `#E6E8F0` |
| Type | Plus Jakarta Sans; JetBrains Mono for code |
| Radius | 0.7rem base, 0.55rem buttons |

---

## Roadmap

- Fold in more open datasets alongside Boavizta — Open Food Facts Eco-Scores for groceries, and
  national carbon-label registries.
- Replace the synthetic catalogue with real retail data where licensing allows.
- Saved weight profiles per user.

---

## Author

**Khurram Rashid** — Founder & CEO, Ibtidaa Tech
[GitHub](https://github.com/khurramrashidd) · [LinkedIn](https://linkedin.com/in/khurramrashidd)

---

## Licence and attribution

© 2026 Ibtidaa Tech. All rights reserved. The code is here to read. To use, copy or change it, ask ibtidaatech@gmail.com
first. Parts made by others keep their own licences. See [LICENSE](LICENSE).

The `boavizta-data-us.csv` dataset is © Boavizta contributors and
is redistributed under the Open Database License (ODbL) v1.0; see the link above for terms.

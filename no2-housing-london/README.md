# Renting in London: budget, commute and NO₂ exposure

With the workplace fixed (Canary Wharf) and a rent budget fixed, how much commute time does a
London renter trade for how much air quality? Does the answer depend on the spatial scale at
which exposure is measured, and who ends up with the worse air?

| | Question | Mainly for |
|---|---|---|
| RQ1 | How well can annual NO₂ at homes be predicted from monitoring sites and open geographic data, under spatial (not random) cross-validation, and how does that compare with the LAEI 2022 model? | Environmental data science / ML |
| RQ2 | Under three rent budgets, how many neighbourhoods remain within 30/45/60 minutes of Canary Wharf, and how many once an NO₂ condition is added? | Social and geographic data science |
| RQ3 | At equal commute times, is NO₂ higher where rents are lower, and is that association stable across four spatial scales (20 m, 250 m, LSOA, MSOA)? | Both |

The full plan: https://claude.ai/artifact/CGYdcb1D3jAmjH2aC1YtGw

## Setup

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt -e .
.venv/bin/python -m no2h.fetch all      # week 1 data, ~400 MB download, cached in data/raw/
.venv/bin/jupyter lab notebooks/
```

Rebuild the report (pandoc + xelatex):

```bash
cd report && pandoc report.md -o report.pdf --pdf-engine=xelatex --resource-path=.
```

If `import no2h` fails, macOS may have flagged the editable install's `.pth` file as hidden (Python
skips hidden `.pth` files): run `chflags nohidden .venv/lib/python3.11/site-packages/*.pth`, or prefix
commands with `PYTHONPATH=src`. The notebooks add `../src` to the path themselves.

`data/` is not in git: every file is rebuilt by `no2h.fetch` from the sources below.

## Data

| Data | What | Year | Unit | Source |
|---|---|---|---|---|
| LAEI 2022 concentrations | modelled annual mean NO₂ | 2022 (file V1, Nov 2025) | 20 m grid | London Datastore |
| Monitoring sites | annual mean NO₂, data capture | 2022 | 94 London sites, 80 with ≥ 75% capture (46 roadside, 24 background, 6 industrial, 4 unknown) | DEFRA openair: AURN and locally managed networks (incl. London Air / LAQN) |
| LSOA 2021 boundaries | full resolution, clipped to the coastline | 2021 | 4,994 LSOAs | ONS Open Geography Portal |
| OA → LSOA → MSOA → borough lookup | | 2021 | 1,002 MSOAs, 33 boroughs | ONS Open Geography Portal |
| Census 2021 | population (TS001), tenure (TS054), ethnic group (TS021) | 2021 | LSOA | Nomis |
| Output areas + households | OA 2021 boundaries (generalised), households (TS041) | 2021 | 26,369 OAs, 3.42 m households | ONS, Nomis |
| OS Open UPRN | every addressable location, filtered to London | Nov 2026 release | 5.3 m points | OS Data Hub |
| ONS private rents 2025 | one-bed and studio rents by postcode district and borough (VOA sample) | 2025 | 329 districts | ONS ad hoc 3264 |
| OS Code-Point Open | postcode centroids, to place postcode districts in LSOAs | Oct 2026 | 180,486 London postcodes | OS Data Hub |
| Station commutes | TfL Journey Planner, station → Canary Wharf, arrive 08:40 Thu | Oct 2026 | 602 stations | `inputs/stations_cw_tfl.csv` |
| English Indices of Deprivation 2025 | income domain (rate), LSOA 2021 | 2025 | 4,994 London LSOAs | MHCLG (File 7) |
| Landsat 8/9 C2 L2 surface temperature | two clear heatwave afternoons, 18 Jul and 11 Aug 2022 | 2022 | 30 m | Microsoft Planetary Computer |
| GLA Tree Canopy 2024 | canopy polygons (2 km tiles), rasterised at 10 m | 2024 | 10 m | London Datastore |
| GLA Climate Risk Maps | heat risk class; Arup modelled summer air temperature 2018–22 | 2024 | LSOA | City Hall ArcGIS |
| LAEI 2022 road traffic | annual average daily flow by vehicle type, major-road links; minor-road vkm per 1 km cell | 2022 | 79,437 links | London Datastore |

Notes:

* The London Air API (api.erg.ic.ac.uk) is the primary source for LAQN data but did not respond
  in December 2026; DEFRA republishes the same London Air sites with annual statistics.
* 15 London Air sites have no site type in DEFRA's metadata. 11 are filled from the boroughs' annual
  status reports (`inputs/site_types_manual.csv`, source per site); 4 Westminster sites (GV1, GV2,
  WMB, WMC) remain unknown. London Air's own site pages and API did not respond in December 2026.
* The LAEI 2022 concentration files (V1, last modified 17 Dec 2025) are current: the May 2026
  revision changed emissions (construction, industrial, cooking), not the concentration grids.

## Progress

- [x] Week 1: data, first map (`figures/01_no2_map.png`), LAEI vs monitors (`figures/01_laei_vs_sites.png`)
- [x] Week 2: 5.3 m address points (OS Open UPRN, household-weighted by output area), NO₂ at four scales (`notebooks/02_exposure_scale.ipynb`)
- [x] Week 3: six NO₂ models, random vs spatial cross-validation (`notebooks/03_no2_model.ipynb`)
- [x] Week 4: commute to Canary Wharf, ONS 2025 rents, budget × commute × NO₂ choice sets (`notebooks/04_choice_sets.ipynb`)
- [x] Week 5: spatial regression and scale sensitivity (`notebooks/05_equity_maup.ipynb`)
- [x] Extension 2: summer heat and tree canopy (`notebooks/06_heat_canopy.ipynb`)
- [x] Week 6: report (`report/report.pdf`, 6 pages; source `report/report.md`)

First result (week 1): LAEI's 20 m cell against the 80 monitors, 2022: MAE 5.5 µg/m³,
bias −0.9. Background sites MAE 3.0; roadside sites MAE 7.0 with LAEI 2.7 µg/m³ low on average.
Not an independent test (LAEI was checked against these monitors), but it already shows the
roadside / background gap that RQ1 is about.

Week 2: London-wide, the four scales barely differ (household-weighted mean 21.7 µg/m³ at the
20 m cell, 21.9 as an LSOA mean; Spearman 0.93–0.98). Area means sit slightly above the homes'
own values because they average in the road surface. Inside the LSOAs a main road runs through,
homes differ by 8–15 µg/m³, and 18 LSOAs move 20+ percentile points when ranked by where people
live rather than by the area mean.

Week 3 (RQ1): under spatial cross-validation, methods that only use monitor locations degrade
sharply (nearest site RMSE 11.3 → 14.8 µg/m³; kriging 9.0 → 9.6), while the land-use regression
barely moves (7.8 → 8.3) and matches LAEI's own agreement with the monitors (7.8). R² stays low
(≈ 0.1–0.25): street-scale effects at roadside monitors. LUR residuals show no spatial
autocorrelation (Moran's I ≈ 0), so regression kriging adds nothing. Mapped to homes, the LUR
ranks like LAEI (Spearman 0.70; 0.79 across LSOAs) but puts 34% of households above 25 µg/m³
against LAEI's 15%: 46 of the 80 monitors are roadside (preferential sampling), which
cross-validation on the monitors cannot reveal. RQ2–RQ3 therefore use LAEI for exposure.

Week 4 (RQ2): in 2022 London NO₂ rises with rent (LSOA Spearman 0.83), even at equal commute
times. Within 45 minutes of Canary Wharf, an NO₂ ≤ 25 condition keeps ~100% of what a £1,350
one-bed budget reaches but 75% of what £1,850 reaches; NO₂ ≤ 20 keeps 8–23%. Clean air is bought
with commute time, not rent. Commute is station-based (TfL's keyless quota refused 5,000
door-to-door requests): against direct TfL journeys for a random sample of 200 LSOAs, +2.8 min
bias, MAE 4.0, correlation 0.93, same side of the 30/45/60-minute limits for 90–96%.

Week 5 (RQ3): NO₂ is mostly centrality (ρ = −0.88 with distance from Charing Cross). OLS residuals
are strongly clustered (Moran's I 0.79), so a spatial error model is the main specification. Holding
centrality and spatial dependence constant, areas with more private renters (+0.27 µg/m³ per SD)
and more ethnic-minority residents (+0.17) have higher NO₂; income deprivation is weak and
changes sign between OLS and the spatial model. Rent looks associated only when NO₂ is an area
mean (+0.20), not when measured at the homes (+0.07, n.s.). Aggregated to the 33 boroughs, signs
change (income deprivation −0.9): the modifiable areal unit problem.

Extension 2 (heat): +10 percentage points of canopy within 250 m of homes ≈ 1.1 °C cooler surface on
a heatwave afternoon (Landsat, 18 July and 11 August 2022). Surface heat is unrelated to NO₂ (ρ −0.03),
rent and commute. Within 45 minutes of Canary Wharf, avoiding the hottest quarter of homes keeps 56%
of a £1,350 budget's options but 73% of £1,850's, the mirror image of NO₂. Income-deprived and cheaper
areas are hotter (+0.31 °C per s.d.). Modelled air temperature (Arup) tracks centrality and NO₂
instead; the GLA heat risk class includes social vulnerability and is not used as an outcome.

## Layout

```
src/no2h/        fetch.py (downloads), exposure.py (NO₂ at four scales), features.py (20 m LUR
                 features), models.py (six methods, random and spatial CV), commute.py,
                 rents.py, choice.py (RQ2), equity.py (RQ3), heat.py (extension 2),
                 paths.py
notebooks/       01_data.ipynb, then 02_exposure_scale, 03_no2_model, 04_choice_sets, 05_equity_maup
inputs/          small tracked inputs (station commute times)
figures/         saved figures
report/          the write-up
```

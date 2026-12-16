# Renting in London: budget, commute, NO₂ and heat

With the workplace fixed (Canary Wharf), what does a London renter trade for cleaner air and cooler
streets? Does the answer survive the errors in its inputs, does it depend on how and where exposure is
measured, and who ends up with the worse air?

| | Question | Mainly for |
|---|---|---|
| RQ1 | How well can annual NO₂ at homes be predicted from monitors and open data; how does the validation design change that; does the monitoring network's placement bias exposure at homes? | Environmental data science / ML |
| RQ2 | How do budget, commute, NO₂ and heat trade off, and which neighbourhoods stay good choices when the inputs are uncertain? | Operations research / decision analysis |
| RQ3 | At equal centrality, who lives with more NO₂, and is that stable across four exposure measures and three units of analysis? | Social and geographic data science |

The full plan: https://claude.ai/artifact/CGYdcb1D3jAmjH2aC1YtGw

## Setup

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt -e .
.venv/bin/python -m no2h.fetch all      # week 1 data, ~400 MB download, cached in data/raw/
.venv/bin/jupyter lab notebooks/
```

Every number in the report comes from a notebook run: each notebook ends by writing its results to
`results/results.json`, and the report is built from `report/report.src.md` by filling its
`{{section.key:format}}` placeholders from that file (the build stops if any is missing). Edit
`report.src.md`, never `report.md`:

```bash
.venv/bin/python -m no2h.tubes          # diffusion tubes (P1), from the London Datastore
.venv/bin/python report/build.py         # report/report.md and report/report.pdf (pandoc + xelatex)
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
| Diffusion tubes | bias-adjusted annual mean NO₂, the boroughs' tubes compiled by the GLA; 1,901 kept (> 50 m from a monitor; 85% roadside) | 2022 | points | London Datastore, "Air Quality Monitoring - Diffusion Tube Results" |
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

- [x] Week 1: data, first map, LAEI vs monitors (`notebooks/01_data.ipynb`)
- [x] Week 2: 5.3 m address points, NO₂ at four scales (`02_exposure_scale`)
- [x] Week 3: six NO₂ models, random vs spatial cross-validation (`03_no2_model`)
- [x] Week 4: commute, rents, budget × commute × NO₂ choice sets (`04_choice_sets`)
- [x] Week 5: spatial regression and scale (`05_equity_maup`)
- [x] Extension 2: summer heat and tree canopy (`06_heat_canopy`)
- [x] Week 6: report (`report/report.pdf`)
- [x] P0 (review fixes): report numbers generated from `results/results.json`; why regression kriging equals the
      LUR (residual variograms are pure nugget); "choice" counted as renting households *and* LSOAs; MAUP with
      the same models at every unit, LSOA s.d. units, 95% intervals and leave-one-borough-out
- [x] P1: sampling-bias experiments and an external test on 1,901 diffusion tubes (`07_sampling_bias`);
      trade-off surface, money vs time, Pareto set (`08_tradeoffs`)
- [x] P2: Monte Carlo over measured input errors, robust choice sets and Pareto probability; monitor siting as a
      p-median problem tested on the tubes (`09_uncertainty_placement`)

## Main results (numbers: `results/results.json`; text: `report/report.pdf`)

* **Validation:** under spatial folds, methods that only use monitor locations degrade sharply (nearest site
  11.2 → 14.9 µg/m³ RMSE); the LUR and the forest barely move and tie (8.3). Regression kriging equals the LUR
  because the residual variograms have no usable structure.
* **Sampling sets the level.** Re-weighting only the training monitors moves the LUR's share of households above
  25 µg/m³ from 7% to 34% while CV error at the monitors stays near 8.2–8.7. Against diffusion tubes re-weighted
  to where homes are, the 80-monitor LUR is as accurate as LAEI, and a LUR trained on monitors + tubes is the most
  accurate (home-weighted RMSE 5.4 out of sample vs LAEI 6.3) and puts ~25% above 25 (LAEI 15%). The first reading
  of the LUR's 34% as an error does not survive the independent test.
* **Money vs time:** under NO₂ ≤ 20, +£300 adds nothing to the 45-minute market at £1,550; +15 minutes adds 292%;
  below ~20 µg/m³ every budget needs the same commute.
* **Uncertainty:** about half of a point-estimate choice set is robust (P ≥ 0.8) to the measured errors; strict-cap
  sets and the deterministic Pareto set are not. NO₂ error matters most, the assumed rent error second.
* **MAUP:** with model and units fixed, LSOA and MSOA agree; at borough level income deprivation turns negative
  (−1.7, 95% CI −3.0 to −0.3), in both models and with any one borough left out.
* **Heat:** +10 pp canopy within 250 m ≈ −1.1 °C surface; heat falls on smaller budgets and income-deprived areas.
* **Monitor siting:** greedy p-median sites cut home-weighted error 6.15 → 5.49 with ten sites; random, roadside and
  worst-first siting do not.

## Layout

```
src/no2h/        fetch.py (downloads), exposure.py (NO₂ at four scales), features.py (20 m LUR
                 features), models.py (six methods, random and spatial CV), commute.py,
                 rents.py, choice.py (RQ2), equity.py (RQ3, MAUP), heat.py (extension 2),
                 tubes.py, sampling.py (P1 sampling bias), tradeoff.py (P1 Pareto / surface),
                 uncertainty.py, placement.py (P2), results.py (results file), paths.py
notebooks/       01_data … 06_heat_canopy, 07_sampling_bias, 08_tradeoffs, 09_uncertainty_placement
results/         results.json: every number the report quotes
inputs/          small tracked inputs (station commute times)
figures/         saved figures
report/          report.src.md (text with placeholders), build.py, report.md / report.pdf (generated)
```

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
| LAEI 2022 road traffic | annual average daily flow by vehicle type, major-road links; minor-road vkm a year per 1 km cell | 2022 | 79,437 links | London Datastore |
| OS Open Roads | every road centreline (TQ and TL tiles); minor, local and local-access roads not in LAEI | Oct 2026 | 10,949 km | OS Data Hub |
| ONS Price Index of Private Rents | one-bed index by borough, monthly | Jan 2015 – Aug 2026 | 32 boroughs + London | ONS |
| Rightmove one-bed adverts | one snapshot (11 Oct 2026) from the Housing repository; only the postcode-district summary is kept | Oct 2026 | 6,041 adverts, 4,141 with a district | `inputs/rightmove_onebed_district_2026-10-11.csv` |
| Land Registry Price Paid | standard flat sales in London, for rent variation inside a district | 2023–2025 | 130,887 sales | HM Land Registry |
| Diffusion tubes, monthly | the boroughs' monthly raw tube readings, for the canyon test | 2021–2024 | 868 tubes near busy roads, 29,589 tube-months | London Datastore (same dataset, four yearly files) |
| ERA5 hourly wind | 10 m wind speed and direction at central London | 2021–2024 | one grid point | Open-Meteo archive API |
| ERA5 daily temperature | daily maximum 2 m temperature and precipitation, central London | 1991–2026 | one grid point | Open-Meteo archive API |
| Environment Agency LiDAR | composite 1 m DSM (first return) and DTM, 120 m windows at each tube | latest composite | 1 m | environment.data.gov.uk WCS |
| OpenStreetMap buildings | footprints near the tubes, from the Geofabrik Greater London extract | Oct 2026 | 16,161 footprints | Geofabrik |
| police.uk street-level crime | every record, Metropolitan and City of London Police, anonymised to snap points | Aug 2023 – Jul 2026 | 3.41 m records, 60,150 points | data.police.uk bulk archive |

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
- [x] Rent error measured, not assumed: ONS sampling error, PIPR borough growth, adverts vs ONS, Land Registry
      within-district spread; Monte Carlo rerun (`10_rent_error`)
- [x] NO₂ decay model: distance to every road segment, monotone decay curve fitted to monitors + tubes;
      set-back test, calibration, exposure at homes, RQ2/RQ3 and the Monte Carlo rerun on the new surface (`11_road_decay`)
- [x] P3: random-zoning experiment separating scale from zoning in the MAUP (`12_zoning`)
- [x] Two-page research summary (`report/summary.pdf`)
- [x] Extension: wind direction × street canyons, **pre-registered** (`prereg/13_wind_canyon.md`, committed before the
      run), monthly tubes 2021–2024, LiDAR street geometry, two-way fixed effects (`13_wind_canyon`)
- [x] Extension: does police.uk's location anonymisation move crime hotspots? Monte Carlo relocation to addresses (`14_crime_snap`)
- [x] Extension: hot months and violent crime, **pre-registered** (`prereg/15_heat_violence.md`), monthly London counts, LSOA × month Poisson fixed effects, placebo years (`15_heat_violence`)

## Main results (numbers: `results/results.json`; text: `report/report.pdf`)

* **Validation:** under spatial folds, methods that only use monitor locations degrade sharply (nearest site
  11.2 → 14.9 µg/m³ RMSE); the LUR and the forest barely move and tie (8.3). Regression kriging equals the LUR
  because the residual variograms have no usable structure.
* **Sampling sets the level.** Re-weighting only the training monitors moves the LUR's share of households above
  25 µg/m³ from 7% to 34% while CV error at the monitors stays near 8.2–8.7. Against diffusion tubes re-weighted
  to where homes are, the 80-monitor LUR is as accurate as LAEI, and a LUR trained on monitors + tubes is the most
  accurate of the buffer models (home-weighted RMSE 5.4 out of sample vs LAEI 6.3).
* **Distance to every road.** A model fitted on the distance from every road segment finds a short decay (a busy
  road adds ~6 µg/m³ at 5 m, under 2 at 20 m); it is the most accurate in spatial CV on monitors + 1,901 tubes and its
  spread is calibrated (slope ≈ 1, the buffer LUR's 0.8). It puts 11–18% of households above 25 under alternative
  bias-correction assumptions (a sensitivity range, not a confidence interval; LAEI 15%): the first
  LUR's 34% was the monitor sample plus kerb levels carried to set-back homes.
* **Money vs time:** under NO₂ ≤ 20, +£300 adds nothing to the 45-minute market at £1,550; +15 minutes adds 292%;
  below ~20 µg/m³ every budget needs the same commute.
* **Uncertainty:** with rent error measured (mostly local, ~13%; asking rents ~14% above the ONS lower quartile),
  only ~13% of the £1,550 / 45 min / NO₂ ≤ 25 set is robust (P ≥ 0.8), 34% at £1,850; the assumed 5% + 5% had
  given about half. Rent error now decides most for NO₂ ≤ 25 sets; NO₂ error for strict caps.
* **MAUP:** with model and units fixed, LSOA and MSOA agree; at borough level income deprivation is clearly
  negative in both models, with any one borough left out. In the spatial error model that is a sign change
  (+0.08 LSOA → −1.39 borough); in OLS a weak negative becomes ~14× stronger (−0.12 → −1.66, 95% CI −3.0 to −0.3).
  1,000 random contiguous zonings into 33 regions give a median of −1.2 (negative every time); non-contiguous
  random groups stay near the LSOA value; real boroughs
  sit at the 11th percentile: a scale effect, not a boundary effect.
* **Heat:** +10 pp canopy within 250 m ≈ −1.1 °C surface; heat falls on smaller budgets and income-deprived areas.
* **Monitor siting:** in a retrospective experiment, ten greedy p-median sites cut the home-weighted RMSE on a fixed
  held-out set of tubes by 9.8% on average (4–18% across 20 spatial splits) and beat random, roadside and
  worst-first siting in every split.
* **Street canyons (pre-registered):** with tube-year and year-month fixed effects, 10 pp more hours downwind raise
  NO₂ by 0.3% on open roads (H/W < 0.3) and lower it by 1.4% in canyons (H/W ≥ 0.65): the leeward side reads higher.
  All four hypotheses supported; same sign in each of 2021–2024 and with month × orientation terms. The cross-sectional
  version (annual means vs LAEI) does not reproduce it.
* **Crime anonymisation:** below about 200 m, police.uk's snap points move Gi* hotspots more than two years of real
  change (agreement with relocated records 39% at 50 m, 93% at 400 m) and make crime look about five times more
  concentrated on a 50 m grid; 400 m results are robust.
* **Heat and violence (pre-registered):** a month 1 °C warmer than normal has 2.3% more violence and sexual offences,
  more public order and anti-social behaviour, no more burglary or vehicle crime. The falsification test (next month's
  temperature) failed; placebo years show the time-series s.e. is ~3× too small, but violence still exceeds all 29
  placebo years. Hotter neighbourhoods do not clearly respond more.

## Layout

```
src/no2h/        fetch.py (downloads), exposure.py (NO₂ at four scales), features.py (20 m LUR
                 features), models.py (six methods, random and spatial CV), commute.py,
                 rents.py, choice.py (RQ2), equity.py (RQ3, MAUP), heat.py (extension 2),
                 tubes.py, sampling.py (P1 sampling bias), tradeoff.py (P1 Pareto / surface),
                 uncertainty.py, placement.py (P2), rent_error.py (measured rent error),
                 decay.py (road-distance decay model), zoning.py (random zoning, P3),
                 canyon.py (wind × street canyon test), crime.py (police.uk snap-point Monte Carlo),
                 heatcrime.py (heat × violence test),
                 results.py (results file), paths.py
notebooks/       01_data … 06_heat_canopy, 07_sampling_bias, 08_tradeoffs, 09_uncertainty_placement,
                 10_rent_error, 11_road_decay, 12_zoning, 13_wind_canyon, 14_crime_snap,
                 15_heat_violence
prereg/          pre-registrations of the canyon and heat–violence tests (committed before they were run)
results/         results.json: every number the report quotes
inputs/          small tracked inputs (station commute times, site types, advert summary)
figures/         saved figures
report/          report.src.md and summary.src.md (text with placeholders), build.py;
                 report.md / .pdf and summary.md / .pdf (generated; summary = two-page research summary)
```

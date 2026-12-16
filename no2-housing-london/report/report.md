---
title: "Renting in London: budget, commute and NO~2~ exposure"
subtitle: "How the scale of measurement and the validation design change what we conclude"
date: "December 2026"
geometry: margin=2.2cm
fontsize: 10pt
mainfont: "Helvetica Neue"
linestretch: 1.12
colorlinks: true
header-includes:
  - \usepackage{float}
  - \floatplacement{figure}{H}
  - \usepackage{etoolbox}
  - \AtBeginEnvironment{longtable}{\small}
---

**Summary.** With the workplace fixed at Canary Wharf, I ask what a London renter trades for cleaner
air, whether that answer depends on the spatial scale at which exposure is measured, and who lives
with more nitrogen dioxide. Using only open data (the GLA's LAEI 2022 20 m NO~2~ model, 80 monitoring
sites, 5.3 million address points, ONS 2025 rents, Census 2021 and the 2025 Indices of Deprivation), I
find: (1) a land-use regression trained on the monitors validates as well as the official model, yet
puts more than twice as many households above 25 µg/m³, because most monitors are roadside;
random cross-validation hides a large loss of accuracy for proximity-based methods that spatial
cross-validation reveals; (2) in 2022 London, NO~2~ *rises* with rent, so cleaner air is bought with
commute time, not money; (3) holding centrality and spatial dependence constant, areas with more
private renters and more ethnic-minority residents have modestly higher NO~2~, and these associations
are stable across exposure measures but not across units of analysis; (4) summer surface heat follows tree
canopy rather than centrality and weighs most on the smaller budgets and on income-deprived areas, the
mirror image of NO~2~.

# 1 Questions

* **RQ1 (environmental data science).** How well can annual NO~2~ at unmonitored homes be predicted
  from monitoring sites and open geographic data, and how does the validation design change that answer?
* **RQ2 (housing and accessibility).** For three rent budgets and three commute limits to Canary Wharf,
  how many neighbourhoods remain, and how many once an air-quality condition is added?
* **RQ3 (equity and scale).** At equal centrality, who lives with more NO~2~, and are those associations
  stable across four exposure measures and three units of analysis?

# 2 Data

| Data | Content | Year | Unit |
|---|---|---|---|
| LAEI 2022 (GLA) | modelled annual mean NO~2~ | 2022 | 20 m grid |
| DEFRA AURN and local networks (incl. London Air) | annual mean NO~2~, ≥ 75% data capture | 2022 | 80 sites |
| OS Open UPRN + Census 2021 households | address points, weighted to households by output area | 2021–26 | 5.3 m points |
| LAEI 2022 road traffic | daily flows by vehicle type on 79,437 major-road links | 2022 | links, 1 km cells |
| ONS private rental market (VOA sample) | one-bed and studio rents by postcode district | 2025 | 329 districts |
| TfL Journey Planner | station to Canary Wharf, arriving 08:40 on a weekday | 2026 | 602 stations |
| Census 2021; IoD 2025 | tenure, ethnicity; income deprivation (income domain only) | 2021; 2025 | 4,994 LSOAs |
| Landsat 8/9 Collection 2 (Planetary Computer); GLA canopy | surface temperature, two heatwave afternoons; tree canopy | 2022; 2024 | 30 m; 10 m |

The years differ (2022 air, 2025 rents, 2021 households); each figure is labelled with its own.
The IoD's overall index is not used because its living-environment domain contains air quality.

![LAEI 2022 annual mean NO~2~ (20 m) and the 2022 monitoring sites.](../figures/01_no2_map.png){width=66%}

# 3 Methods

**Exposure at four scales.** Each address point receives the LAEI value of its 20 m cell, the mean
within 250 m (one convolution of the grid with a disc), and the area means of its LSOA and MSOA.
Points carry weights so that, within each output area, they sum to its Census households.

**Prediction (RQ1).** Six methods: nearest monitor, inverse-distance weighting, ordinary kriging,
land-use regression (lasso on 18 log-transformed features: major-road traffic, HGV and bus loads
within 50–500 m, distance to roads carrying ≥ 10,000 vehicles a day, minor-road traffic density,
address density, distance to the centre and to Heathrow; penalty chosen inside each training set),
random forest, and regression kriging. LAEI concentrations are never a feature. Each method is scored
by repeated 5-fold cross-validation with **random** folds and with **spatial** folds (eight k-means
clusters of monitors, each held out in turn, over ten clusterings).

**Choice sets (RQ2).** A budget reaches an LSOA when the lower quartile of one-bed rents in its postcode
districts is within budget; budgets are London's own one-bed quartiles (£1,350, £1,550, £1,850 a month).
Commute is the best of the stations within 2 km (walk at 80 m/min with a 1.3 detour factor, plus
TfL's station time): TfL's keyless quota could not serve 5,000 door-to-door journeys. Against direct TfL
journeys for a random sample of 200 LSOAs it is 2.8 minutes slow on average (MAE 4.0, correlation 0.93)
and puts 90–96% of LSOAs on the same side of the 30, 45 and 60-minute limits; it errs mostly slow,
because buses to stations are not modelled, so the choice sets are slight undercounts.

**Equity (RQ3).** NO~2~ at homes regressed on standardised income deprivation, private and social
renting, ethnic-minority share and log rent, controlling for distance from Charing Cross and its
square. OLS residuals are tested for spatial autocorrelation (Moran's I, robust LM tests), then
spatial error and lag models are fitted (GMM, PySAL). The models are repeated for each exposure
measure and after aggregating to MSOAs and boroughs.

# 4 Results

## 4.1 Scale of exposure

London-wide, the four scales give almost the same distribution: the household-weighted mean is
21.7 µg/m³ at the 20 m cell and 21.9 as an LSOA mean, and the scales correlate at 0.93–0.98. Area means
sit slightly above the homes' own values, because they average in the road surface; the share of
households above 25 µg/m³ is 14.9% at the address and 17.3% by LSOA. Inside the LSOAs a main road runs
through, however, homes differ by 8–15 µg/m³, and 18 LSOAs move by 20 or more percentile points when
ranked by where people live rather than by the area mean (Figure 2).

![One LSOA in Tower Hamlets: area mean 27.6 µg/m³, homes from 25 to 40.](../figures/02_example_lsoa.png){width=46%}

## 4.2 RQ1: prediction, and what validation can and cannot see

| Method | RMSE, random folds | RMSE, spatial folds |
|---|---|---|
| Nearest monitor | 11.3 | **14.8** |
| Ordinary kriging | 9.0 | 9.6 |
| Inverse-distance weighting | 8.9 | 9.3 |
| Random forest | 8.1 | 8.3 |
| Regression kriging | 7.8 | 8.4 |
| **Land-use regression** | **7.8** | **8.3** |
| *LAEI at the monitors (not independent)* | *7.8* | |

: Cross-validated error (µg/m³, mean of ten repeats), 80 monitors.

Methods that use only *where the monitors are* look acceptable under random folds and degrade under
spatial ones; methods that use *what surrounds a place* barely move (Figure 3). The land-use regression
reaches the official model's agreement with the monitors, but with R² of only 0.14–0.23: roadside
monitors (46 of 80) vary at a street scale that open features cannot see, and every method, LAEI
included, errs most there. Its residuals show no spatial autocorrelation (Moran's I ≈ 0), which is
why kriging them adds nothing.

![RMSE under random and spatial cross-validation.](../figures/03_cv_random_vs_spatial.png){width=62%}

Mapped to homes, the regression ranks places much as LAEI does (Spearman 0.70 across homes, 0.79 across
LSOAs) but puts **34% of households above 25 µg/m³ against LAEI's 15%** (Figure 4). The monitoring
network is placed where pollution is expected to be worst; a model fitted to it learns the near-road
gradient and has little information away from roads. Cross-validation on the monitors cannot reveal
this, because the held-out monitors are as unrepresentative as the training ones. Exposure for RQ2 and
RQ3 therefore uses LAEI.

![LAEI, the land-use regression, and their difference (100 m).](../figures/03_lur_vs_laei_map.png){width=100%}

## 4.3 RQ2: what each budget reaches

Across LSOAs, one-bed rent and NO~2~ at homes correlate at **+0.83**, and both fall with commute time;
the positive association holds within every 10-minute commute band. The extra places a larger
budget opens near Canary Wharf are inner and polluted.

| Within 45 min | No condition | NO~2~ ≤ 25 | NO~2~ ≤ 20 |
|---|---|---|---|
| £1,350 | 128,331 | 128,115 (100%) | 28,929 (23%) |
| £1,550 | 185,910 | 179,210 (96%) | 29,845 (16%) |
| £1,850 | 374,215 | 280,274 (75%) | 29,845 (8%) |

: Privately renting households in reachable LSOAs (share kept by the air condition).

An NO~2~ ≤ 25 condition costs the lowest budget nothing and the highest a quarter of its options; at
30 minutes, it removes over a third of the £1,850 set. The WHO interim target of 20 µg/m³ is almost
unreachable within 30–45 minutes at any budget (Figure 5). In 2022 London, the binding trade-off is air
against commute time, not air against rent. Using the median instead of the lower quartile shrinks
every set but leaves this pattern unchanged.

![Within 45 minutes of Canary Wharf: which budget reaches each LSOA, and where NO~2~ at homes exceeds 25.](../figures/04_reach45_map.png){width=62%}

## 4.4 RQ3: who lives with more NO~2~, at which scale

Distance from the centre dominates (Spearman −0.88). OLS explains 84% of the variance, but its residuals
are strongly clustered (Moran's I 0.79; robust LM error 449, lag 141), so the spatial error model
(λ = 0.90) is the main specification. Holding centrality and spatial dependence constant, areas with
more **private renters** (+0.27 µg/m³ per s.d.) and more **ethnic-minority residents** (+0.17) have higher
NO~2~; social renting adds nothing; income deprivation is weak (+0.08) and *negative* in OLS (−0.12).

Changing the exposure measure moves these coefficients little, with one exception: rent appears
associated with NO~2~ when NO~2~ is an area mean (+0.20, significant) but not when measured at the homes
(+0.07, not significant), because area means include the busy roads that dear central areas contain.
Changing the **unit of analysis** moves them a lot: across the 33 boroughs, income deprivation turns to
−0.9 and the renting coefficients grow four-fold (Figure 6), the modifiable areal unit problem.

![Spatial-error coefficients across exposure measures (left) and units of analysis (right).](../figures/05_scale_coefficients.png){width=100%}

## 4.5 Extension: summer heat and tree canopy

The same households and budgets, with a second exposure: Landsat land surface temperature on two clear
heatwave afternoons (18 July 2022, the day before London's first 40 °C, and 11 August 2022), sampled at the
homes, and GLA's 2024 tree canopy. Ten more percentage points of canopy within 250 m of homes go with a
surface about **1.1 °C cooler**, holding centrality constant. Surface heat is nearly unrelated to NO~2~
(ρ = −0.03), rent or commute: it follows land cover, not centrality. The choice is therefore different too.
Within 45 minutes, avoiding the hottest quarter of homes keeps about **56%** of what £1,350 reaches but **73%**
of what £1,850 reaches, the mirror image of NO~2~; asking for both leaves about half of every budget's options.
In the equity model, **income-deprived and cheaper areas have hotter surfaces** (+0.31 °C per s.d. of income
deprivation), where NO~2~'s gradient ran with private renting and ethnicity instead. "Heat" itself is not one
thing: modelled air temperature (Arup) follows the urban heat island and tracks NO~2~ (ρ = 0.43), and the GLA
heat risk class mixes exposure with social vulnerability, so it cannot be an outcome in an equity model.

![Land surface temperature on 18 July 2022 (Landsat 9) and tree canopy 2024.](../figures/06_lst_canopy.png){width=92%}

# 5 Limitations

LAEI is a dispersion model, smoothed at 20 m, and its traffic inputs also feed the land-use regression,
so the two are not independent. Four Westminster monitors have no site type in any source that could be reached; eleven others were typed from borough reports. OS Open UPRN
includes non-residential points; household weights correct totals per output area, not positions
within it. Rents are a sample of lets at postcode-district level, coarser than LSOAs. The commute omits
buses to stations and uses one destination. All equity results are ecological: they describe areas,
not individuals.

# 6 Conclusions

Three methodological points carry beyond London. First, **validation design changes the ranking of
methods**: spatial folds are the honest test for a map. Second, **good cross-validation is not enough
when the sample is not where the people are**: the land-use regression validated as well as LAEI yet
mis-stated how many households breathe more than 25 µg/m³. Third, **the scale question has two
answers**: for city-wide distributions and for who lives in more polluted areas, exposure measured at
the home or over the area hardly matters; for specific neighbourhoods and for rent, it does, and the
unit of analysis matters more than either. Substantively, in 2022 London cleaner air is bought with a
longer commute rather than a higher rent, and private renters and ethnic-minority residents live in
modestly more polluted areas than centrality alone would predict.

Heat completes the picture: a renter trading commute time for clean air near Canary Wharf is not trading
for a cooler home, and the smaller the budget, the more heat narrows the choice.

Next steps: rebalance the monitor sample with borough diffusion tubes; add a second destination and a
bus-aware commute; extend heat to more afternoons, evening overpasses and indoor-temperature proxies.

*Code and data sources: `no2-housing-london` (Python: geopandas, rasterio, scikit-learn, PyKrige, PySAL).*

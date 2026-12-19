# Pre-registration: wind direction, street canyons and roadside NO₂

Written and committed **before** any of the tests below were run. The git commit that adds
this file is the time stamp. Anything not listed here, or changed after this commit, is
reported as exploratory.

## What has already been seen

An exploratory check on the 2022 **annual** means (notebook 11's residuals, 701 tubes 2–30 m
from a road carrying at least 10,000 vehicles a day; ERA5 2022 wind) found:

* on all roads, residuals were slightly higher on the upwind side of the road;
* within 2–10 m, splitting at the median address density within 100 m: in dense streets the
  upwind side was higher by +2.5 µg/m³ (90% block-bootstrap interval +0.7 to +4.5); in open
  streets the downwind side was higher by 0.9 (−2.1 to +0.1).

That split was chosen after looking at the data, so it is a hypothesis, not a result. The
**monthly** values, the years 2021, 2023 and 2024, and the LiDAR building heights below have not
been looked at in relation to NO₂.

## Physical hypothesis

On an open road the plume is carried downwind, so a receptor spends more time in it when the
wind blows from the road towards it. In a street canyon (buildings on both sides, height/width
ratio high enough for skimming flow, H/W ≳ 0.65; Oke 1988) the wind above the roofs drives a
vortex inside the street. Near the ground the vortex flows **against** the roof-level wind, so it
carries traffic exhaust towards the **leeward** side, i.e. the side the wind comes from. The
sign of the downwind effect should therefore **reverse** as enclosure rises.

## Data

* **NO₂**: GLA "Air Quality Monitoring – Diffusion Tube Results" (London Datastore e66gp),
  2021, 2022, 2023, 2024: the boroughs' **monthly raw** tube values.
* **Wind**: ERA5 hourly 10 m wind at central London (51.5074 N, 0.1278 W) via the Open-Meteo
  archive, 2021–2024.
* **Roads**: LAEI 2022 major road links and their annual average daily flows.
* **Buildings**: OpenStreetMap footprints (Geofabrik Greater London extract) for *where* the
  buildings are; Environment Agency LiDAR composite 1 m DSM minus DTM for *how tall* they are.

## Sample (fixed in advance)

A tube enters if:

1. it is 2–30 m from the nearest LAEI major link, and that link carries ≥ 10,000 vehicles/day;
2. it is not within 50 m of an automatic monitor (same rule as notebook 11);
3. a month enters if the tube has a positive raw value for it; a tube-year enters with ≥ 6 months.

Tubes at the same point (triplicates) are averaged. A tube is matched across years by its
coordinates rounded to 1 m.

## Exposure variables (fixed in advance)

* **az**: azimuth from the nearest point on the road centreline to the tube.
* **D(i, m)**: share of the hours of month m in which the wind blows from the road towards tube
  i, i.e. cos(az − wind-to direction) > 0. Hours with wind speed below 0.5 m/s are dropped.
* **H/W(i)**: on 7 transects perpendicular to the road, at −15, −10, …, +15 m along it, find on
  each side the first OSM building footprint within 40 m of the centreline. W = distance between
  the two building lines; H = mean of the two buildings' median LiDAR height (DSM − DTM) inside
  their footprints. A side with no building within 40 m counts as height 0 and puts its line at
  40 m. H/W is the median over the transects, capped at 2.

## Model (fixed in advance)

For tube i, year y, month m:

    log NO2(i,y,m) = a(i,y) + g(y,m) + D(i,y,m) · [b0 + b1 · (H/W(i) − 0.5)] + e

`a(i,y)` absorbs everything fixed about a tube in a year (its distance, traffic, its borough's
bias-adjustment factor); `g(y,m)` absorbs everything common to London in a month (season,
weather, the citywide effect of easterly vs south-westerly air). `b0` is the effect of being
downwind for a whole month at H/W = 0.5; `b1` is how that effect changes per unit of H/W.
Estimated by OLS after removing both sets of fixed effects (alternating projections).

**Inference**: block bootstrap over 40 spatial clusters of tubes (k-means on coordinates,
seed 0), 2,000 resamples, percentile intervals.

## Hypotheses and decision rules

**Primary (H1)**, pooled 2021–2024: `b1 < 0`. Supported if the one-sided 95% bootstrap bound
is below 0 (i.e. the 90% interval excludes 0 from below).

**Secondary**, same model, by Oke's regimes instead of the linear term:

* H2: open roads (H/W < 0.3): downwind effect > 0.
* H3: canyons (H/W ≥ 0.65): downwind effect < 0.
* H4: canyon effect − open effect < 0.

Same decision rule. Tubes with 0.3 ≤ H/W < 0.65 are left out of H2–H4.

**Replication across years**: H1 estimated separately for each of 2021, 2022, 2023, 2024. Not a
separate test; reported to show whether the sign is stable.

## Robustness (reported whatever they show)

* R1: D weighted by cos(az − to) / max(U, 0.5) instead of the 0/1 indicator (line-source scaling).
* R2: add calendar-month × (cos az, sin az) terms, so that any seasonal effect tied to which side
  of the road a tube is on (e.g. sunlight on south-facing sides) is absorbed; `b` is then
  identified only from year-to-year differences in the wind of the same calendar month.
* R3: tubes 2–10 m from the road only.
* R4: annual-mean, cross-sectional version for 2021, 2023, 2024 separately (the 2022
  exploratory split redone with H/W in place of address density): residual = log(annual raw
  mean) − log(LAEI 2022 at the tube), minus its year mean; difference between upwind-side
  (annual D < 0.5) and downwind-side tubes, in canyons vs open roads. LAEI's dispersion model
  already uses the wind, so this asks what it misses.

## What would count against the hypothesis

`b1` ≥ 0 with a 90% interval that includes 0 or lies above it; or H3 failing with the canyon
effect estimated positive. Either is reported as the result.

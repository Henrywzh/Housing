# Pre-registration: hot months and violent crime in London

Written and committed **before** any of the tests below were run; the commit adding this file is the
time stamp. Anything not listed here, or changed after this commit, is reported as exploratory.

## What has already been seen

Notebook 14 used the same police.uk records for a different question (where hotspots are). London's
monthly crime totals have been looked at only as part of the housing map's charts; no crime count has
been set against temperature.

## Hypotheses (from the literature)

Hotter periods see more interpersonal violence (more time outdoors, more contact, irritability). The
effect is usually reported for violence and public disorder, not for property crime. Hotter
neighbourhoods (urban heat island) may feel more of it.

## Data

* **Crime**: data.police.uk street-level records, Metropolitan and City of London Police, August 2023
  to July 2026 (36 months), counted by LSOA 2021 and month.
* **Temperature**: ERA5 daily maximum 2 m temperature and daily precipitation at central London
  (51.5074 N, 0.1278 W), Open-Meteo archive, 1991-01-01 to 2026-07-31.
  **Anomaly(t)** = mean daily maximum in month t minus the 1991–2020 mean for that calendar month.
  **Rain anomaly(t)** = month's precipitation minus the 1991–2020 mean for that calendar month.
* **Neighbourhood heat**: household-weighted Landsat surface-temperature anomaly per LSOA on two 2022
  heatwave afternoons (notebook 06, `lsoa_heat.csv`, column `lst`), standardised.
  Robustness: the GLA/Arup modelled summer air temperature per LSOA (`arup_t2`), standardised.

## Outcomes

* Primary: **Violence and sexual offences**.
* Secondary: Public order; Anti-social behaviour; Robbery.
* Comparison (reported, no hypothesis): Burglary; Vehicle crime; Shoplifting.

## Tests and decision rules

**H1 (time).** London total, 36 months:

    log y(t) = calendar-month effects + linear trend + b · Anomaly(t) + e(t)

OLS; standard error Newey–West with 3 lags. Supported if b > 0 with one-sided p < 0.05.
Effect reported as % per +1 °C = 100·(exp(b) − 1).

**H2 (space × time).** LSOA × month counts, Poisson with LSOA and year-month fixed effects:

    log E y(i,t) = a(i) + g(t) + c · Anomaly(t) · z(LST(i))

The year-month effects absorb everything common to London in a month, including the temperature
itself, so c is identified only from whether hotter neighbourhoods respond more to hot months.
Inference: bootstrap over the 36 year-months (resampled with replacement), 1,000 draws. Supported if
c > 0 with fewer than 5% of draws ≤ 0.

**Secondary outcomes**: H1 and H2 repeated for each secondary outcome; same rule. Comparison outcomes
reported with the same models.

## Robustness (reported whatever they show)

* R1: H1 with the rain anomaly added.
* R2: H1 on warm months only (May–September).
* R3: H1 without June and July 2024 (the men's European football championship, when violence is
  known to rise on match days).
* R4: falsification: next month's anomaly added to H1; its coefficient should be near zero.
* R5: H2 with the Arup modelled air temperature in place of surface temperature.

## What would count against the hypotheses

b ≤ 0, or b > 0 with p ≥ 0.05 (H1 not supported); c ≤ 0 or its bootstrap share ≤ 0 at 5% or more
(H2 not supported). With 36 months, H1 has limited power: a null result is reported as "not detected
at this sample size", together with the interval, not as evidence of no effect.

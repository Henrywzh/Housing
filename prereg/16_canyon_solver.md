# Pre-registration: a 2-D flow and dispersion model of the street-canyon sign reversal

Written and committed **before** the model was run on any street geometry; the commit adding this file
is the time stamp. Benchmark runs (lid-driven cavity, analytic plume) are allowed before and after.
Numerical settings (grid spacing, time step, iteration limits) may change if the solver needs it; any
change to a **physical** setting below is reported as a deviation.

## Why

Notebook 13 found, with monthly tubes 2021–2024, that more hours downwind of the road raise NO₂ on open
roads and lower it in street canyons:

    b(H/W) = b0 + b1 (H/W − 0.5),  b0 = −0.089, b1 = −0.279  (log NO₂ per unit downwind share)

which changes sign at H/W ≈ 0.18; by regime, open (H/W < 0.3) +0.034, canyon (H/W ≥ 0.65) −0.137.
This is a statistical result. The question here is whether the physics, solved from first principles
with no parameter fitted to the tubes, produces the same reversal and at a similar street geometry.

## Model (all settings fixed now)

* **Geometry**: a 2-D cross-section perpendicular to the street, wind perpendicular to it. One street of
  width W between buildings of height H and width B = 15 m; periodic in x (an infinite array of identical
  streets), domain top at H + max(3H, 45 m).
* **Flow**: steady incompressible Reynolds-averaged equations, staggered grid, projection method; driven
  by a uniform body force (pressure gradient) under a free-slip top. Turbulence: mixing length
  l = κd / (1 + κd/λ), κ = 0.41, d = distance to the nearest surface, λ = 0.09 × domain height;
  ν_t = l² |S|. Walls and ground: rough-wall law with z0 = 0.05 m.
* **Dispersion**: steady advection–diffusion on that flow, K = ν_t / 0.7; second-order limited
  (van Leer) advection by deferred correction. Inflow above the upwind building carries no pollutant;
  no flux through walls, ground or top. Results are for the street's own traffic (no background).
* **Traffic source**: uniform over the carriageway, width min(12 m, W − 4 m) centred in the street, in the
  lowest 1 m.
* **Tubes**: 2.5 m above ground, at min(8 m, W/2 − 1.5 m) either side of the street centre (8 m is about
  the median tube distance from the road centreline in notebook 13).
* **Sweeps**, H/W ∈ {0.1, 0.2, 0.3, 0.4, 0.5, 0.65, 0.8, 1.0, 1.25, 1.5, 2.0}:
  A: H = 15 m, W = H/(H/W); B: W = 30 m, H = W × (H/W).

## Output

r(H/W) = ln(C_downwind / C_upwind), where the downwind tube is on the side the wind blows towards.

## Comparisons

* **C1 sign**: model r > 0 at H/W ≤ 0.2 and r < 0 at H/W ≥ 0.65, in both sweeps. Consistent if both hold.
* **C2 crossover**: the H/W where r changes sign. Consistent with the data if it lies in 0.1–0.5.
* **C3 shape**: r(0.8) / r(0.1) (canyon vs open, about the regimes' median H/W), against the data's
  canyon/open ratio −0.137 / 0.034 ≈ −4. Reported, no rule: the model omits background NO₂, oblique
  winds and the share of parallel-wind hours, which scale both regimes but not necessarily equally.
* **Magnitude**: implied factor b_data / r_model per regime, reported and interpreted (background share,
  wind-angle averaging), with no rule.

## Verification (reported whatever it shows)

* V1: lid-driven cavity, Re = 100, against the centreline velocities of Ghia, Ghia & Shin (1982).
* V2: the dispersion solver against the exact 2-D solution for a point source in uniform flow over a
  reflecting ground, at three grid spacings (observed order of convergence).
* V3: the canyon results at half the grid spacing for H/W = 0.3 and 1.0.

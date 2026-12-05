# Kuroshima Channel maritime lab — numerical verification

**Model ID:** `synthetic_kuroshima_channel_tracer_v1`  
**Source:** `src/evostrategy/studio/geo/maritime_lab.py`  
**Status:** Controlled synthetic laboratory model. **Not** a physically validated ocean forecast.

## Governing equations

Passive 2D advection–diffusion of tracer positions \((x,y)\) in a local projected frame:

\[
\mathrm{d}\mathbf{X}_t = \mathbf{u}(\mathbf{X}_t, t)\,\mathrm{d}t + \sqrt{2\kappa}\,\mathrm{d}\mathbf{W}_t
\]

where \(\kappa\) is horizontal eddy diffusivity (`DIFFUSIVITY_M2_S = 12 m²/s`).

Synthetic Eulerian velocity field (documented, not measured):

\[
\begin{aligned}
u(x,y,t) &= U_r\,\mathrm{sech}^2(y/L) + U_t\sin(\omega t) \\
v(x,y,t) &= -0.08\,(x/W)\cos(\omega t)
\end{aligned}
\]

with \(U_r=0.18\,\mathrm{m/s}\), \(U_t=0.42\,\mathrm{m/s}\), \(T=12.42\,\mathrm{h}\), \(\omega=2\pi/T\),
\(L=0.45\times\) study half-height, \(W=\) study half-width.

## Coordinate reference systems

| Role | CRS |
|------|-----|
| Render / GeoJSON | EPSG:4326 (lon/lat) |
| Compute | EPSG:32653 (UTM 53N) with local origin at study center (133.20°E, 34.40°N) |

## Integration method

- Explicit Euler–Maruyama with fixed timestep \(\Delta t = 30\,\mathrm{s}\).
- **Absorbing rectangular clip** at \([-W,W]\times[-H,H]\) (not specular reflection).
- Stochastic increments: \(\mathcal{N}(0,\sigma^2)\) with \(\sigma=\sqrt{2\kappa\Delta t}\) per component.
- RNG: `numpy.random.default_rng(seed + step_index + 17)` per step.
- Recorded evidence: immutable `ParticleObservation` tuples; trails reconstructed for display.

## Units (SI)

| Quantity | Unit |
|----------|------|
| Length / position (compute) | m |
| Velocity | m/s |
| Time | s |
| Diffusivity | m²/s |

## Environmental assumptions

- Depth-averaged 2D; no bathymetry, wind, stratification, or Coriolis.
- Constant eddy diffusivity.
- Cartographic basemap and schematic islands are context only — **SYNTHETIC** currents.

## Boundary conditions

Absorbing clip (`numpy.clip`) at the rectangular study boundary. Overshooting particles are placed on the boundary, not reflected back into the domain. No flux conservation is claimed.

## Diffusion scales (not estimated uncertainty)

| Symbol | Formula | Meaning |
|--------|---------|---------|
| 1-D scale | \(\sqrt{2\kappa t}\) | Component std. of unrestricted homogeneous diffusion |
| 2-D RMS | \(\sqrt{4\kappa t}\) | RMS displacement scale under the same model |

At \(t=\Delta t=30\,\mathrm{s}\), \(\kappa=12\,\mathrm{m}^2/\mathrm{s}\): 1-D ≈ **26.83 m**, 2-D RMS ≈ **37.95 m**. Initial release age is 0 → scales are 0. These are modeled scales, not trajectory-derived positional uncertainty.

## Known numerical limitations

- First-order time integration; local truncation \(O(\Delta t)\).
- Reflecting box is artificial.
- Stochastic paths are not unique without the RNG seed+step schedule.
- Passing unit tests does **not** constitute physical oceanographic validation.

## Predefined acceptance tolerances

| Test | Tolerance |
|------|-----------|
| Projection round-trip | \(< 0.05\,\mathrm{m}\) |
| Zero-flow stationarity via **production** `step()` (\(\kappa=0\), \(\mathbf{u}=0\)) | max displacement \(= 0\) |
| Constant-flow via **production** `step()` | absolute error \(< 10^{-12}\,\mathrm{m}\) |
| Deterministic reproducibility (same seed) | exact coordinate match |
| Nonfinite detection | zero NaN/Inf in positions and speeds |
| Timestep consistency of velocity API | \(u\cdot\Delta t\) identity to \(10^{-12}\) relative |

Statistical dispersion checks (when \(\kappa>0\)): empirical variance of displacements over many trials compared to \(2\kappa\Delta t\) with relative tolerance 0.25 for \(N\ge 2000\) independent draws (Monte Carlo acceptance, not a physical validation claim).

## Measured numerical errors (2026-12-05)

Controlled synthetic checks only — **not** physical validation.

| Check | Measured | Tolerance | Pass |
|-------|----------|-----------|------|
| Projection round-trip @ study center | \(9.33\times10^{-10}\,\mathrm{m}\) | \(< 0.05\,\mathrm{m}\) | yes |
| Projection round-trip @ offset samples | \(\le 4.66\times10^{-10}\,\mathrm{m}\) | \(< 0.05\,\mathrm{m}\) | yes |
| Zero-flow / \(\kappa=0\) stationarity | \(0\) (identity) | \(< 10^{-12}\,\mathrm{m}\) | yes |
| Constant-flow \(u\Delta t\) @ \(u=0.25\) | exact \(7.5\,\mathrm{m}\) | rel \(< 10^{-12}\) | yes |
| Stochastic Var vs \(2\kappa\Delta t\) (\(N=4000\), seed 123) | rel err \(0.0156\) (var \(731.22\) vs \(720\)) | \(< 0.25\) | yes |
| Deterministic seed trajectories | exact coordinate match | exact | yes |
| Nonfinite positions/speeds after 5 steps | 0 nonfinite | 0 | yes |

**Interpretation:** These results confirm internal consistency of the documented laboratory integrator and CRS transforms. They do **not** imply that the synthetic Kuroshima Channel field represents measured ocean currents.

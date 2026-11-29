# sim03: vortex disc MHD generator, FSI regime (run 2026-11-29)

Run: `uv run python sims/c_disc_fsi/run.py` (~3 min) → `results/disc_fsi.png`, `results/disc_fsi.json`

![disc](results/disc_fsi.png)

## Base geometry (for the 3D model)
| | |
|---|---|
| inlet radius r_in | 0.5 m |
| outlet radius r_out | 2.0 m |
| channel height | h(r) = 0.10 m · (r/0.5)^-0.3, that is 10 cm at the inlet and ~6.6 cm at the outlet |
| electrodes | 2 rings: at r_in (cathode) and at r_out (anode) |
| magnetic field | axial, B = 2-4 T (REBCO coils above and below) |
| inlet | Ar + Cs (x_Cs = 1e-5), T0 = 2000 K, p0 = 5 bar, Mach 2, vortex u_θ/u_r = 0.5 |
| flow | ~103 kg/s, ~50 MW electric in the ideal case |

## Results
- **Full seed ionization (FSI) is reached** with x_Cs = 1e-5…1e-4 at static pressures below 1 bar. Cs is 90-100% ionized along the whole radius, so the Velikhov instability is suppressed in the model.
- **The Hall load has to be small (k ≈ 0.05-0.2).** At k ≥ 0.45 the electrons heat up so much that they ionize the argon,
  the conductivity explodes, and the flow brakes down to Mach 1 within a few millimeters (shock).
- **The vortex helps** (Stefan's idea): going from swirl 0 → 0.5 → 1.0, EER rises 41.5% → 46.3% → 53%, and η_s goes 0.89 → 0.91 → 0.93 (ideal case).
  The reason is that the rotation adds the term u_θ·B to the field that drives the radial current, so rotational energy is also extracted electrically.

| scenario | B, k | EER | isentropic η | T0 at outlet |
|---|---|---|---|---|
| ideal 1D (β up to ~40) | 4 T, 0.05 | 46% | 0.91 | 1075 K |
| β ≤ 8 | 2 T, 0.1 | 33% | 0.71 | 1341 K |
| **β ≤ 5 (reproduces the Tokyo Tech experiments: EER 0.2-0.3, η_s ~0.6)** | 2 T, 0.2 | **23%** | **0.65** | 1542 K |

## Back into the A2 cycle (reactor source at 2000 K)
| scenario | disc does the whole expansion | disc 2000→1500 K + turbine |
|---|---|---|
| ideal 1D | 62.7% | 63.6% |
| β ≤ 8 | 55.9% | 58.8% |
| **β ≤ 5 (≈ experiments)** | **57.4%** | **57.4%** |
| no MHD (turbine, T_max 1250 K) | 49.2% | |
| today's water reactor | ~33% | |

## Conclusions of sim03
1. Even in the pessimistic scenario, calibrated on experiments, **a disc MHD on a 2000 K reactor gives ~57%**: **+8 points** over the same cycle without MHD
   and **+24 points** over today's reactors.
2. The best arrangement is **the disc on the hot part only (2000 → 1500 K), where no turbine can go, then the turbine**.
   This is exactly the role of a "top stage".
3. What limits the result is the **effective β**, that is the nonuniformities in the plasma, not the materials. The next research question follows from there.

## What the model leaves out (and could change the numbers)
Boundary layers and wall losses, electrode voltage drops, radiation, ionization kinetics (here Saha is instantaneous),
2D/3D effects, shocks. The cross sections are order-of-magnitude values. **Te ~ 5500-6800 K comes out above the experimental values (~4000-5000 K)**,
because inelastic losses are missing. The "ideal" figures are a ceiling, not a promise.

# Conclusions: From Intuition to Physics and Simulations

This repository started from a rough idea: a bladeless tube using a conductive fluid and an internal vortex to generate electricity (`00-idea/`). We tested four distinct physical architectures with equilibrium chemistry (Cantera), 0D/1D MHD models, thermodynamic cycle balances, and simplified LCOE estimates. Three naive paths failed under real constraints. One survived with clear conditions.

![Unified MHD comparison vs industrial benchmarks](results/compare_all.png)

## 1. Quantitative Summary

| Variant | Heat Source / Regime | T_hot [K] | Net Efficiency | Benchmark | Verdict |
|---|---|---:|---:|---|---|
| Nuclear PWR (today) | Pressurized water | 573 | 33.0% | Reference | Current nuclear baseline |
| Rankine Pb 550 C | ALFRED-class LFR | 823 | 42.0% | Reference | 550 C lead reactor baseline |
| CCGT + CO2 capture | Natural gas + CCS | 1800 | 54.0% | Reference | Fossil + capture baseline |
| CCGT H-class | Natural gas | 1873 | 62.0% | Reference | Fossil baseline |
| B1: LMMHD Pb 550 C + He | Liquid Pb, gas compressor | 823 | 12.1% | 42% Rankine | Fails (compressor + bubble slip) |
| B2: LMMHD Pb 550 C + Steam | Liquid Pb, Etgar condensing | 823 | 26.8% | 42% Rankine | Loses (-15 pp; niche only) |
| B3: LMMHD Li 1000 C (AC) | Ceramic channel, inductive REBCO | 1273 | 42.4% | 55% sCO2 | Zero moving parts, no electrodes |
| A1: Oxy-fuel 40-80 bar | CH4 + pure O2 + steam (CCS) | 3674-3787 | 47.7-49.9% | 54% CCGT+CCS | Loses (dissociation + ASU tax) |
| A2 (gas): Ar + Cs 2000 K | Gas-fired heater | 2000 | 53.8% | 62% CCGT | Loses at any positive CAPEX |
| **A2 (reactor, sim03): 2-electrode Ar+Cs 2000 K** | **2000 K VHTR / fusion (assumed)** | **2000** | **54.8% (2-el. cal.) to 63.6% (ideal)** | **33% PWR / 49.2% turbine** | **Wins (~1.66x PWR, +5.6 pp vs turbine)** |

## 2. What Failed and Why

### Fossil Oxy-Fuel MHD (Branch A1 and Gas-Fired A2)
At 3300 to 3800 K, combustion products (`CO2`, `H2O`) are strongly dissociated. As the gas expands through the MHD channel, molecules recombine and release heat, so the exhaust leaves the MHD stage still at 2700 to 2900 K. Dumping 2800 K heat into a 600 C steam boiler (~45% efficiency) destroys too much exergy. On top of that, the Air Separation Unit (ASU), O2 compression, and CO2 compression consume 11 to 13 percentage points of net efficiency. At 47.7% net efficiency, the entire A1 plant would have to cost under 1124 EUR/kW (including the ASU and superconducting magnet) to match CCGT + CCS at 113 EUR/MWh. On fossil gas, MHD still loses to combined-cycle turbines just as it did in the 1980s.

### Liquid-Metal MHD at 550 C (Branch B, ALFRED Regime)
An MHD channel only converts flow energy (pressure and velocity) into electricity; braking a reactor's primary coolant pumps produces less power than the pumps consume. A thermodynamic cycle is mandatory.

At 550 C with molten lead (`rho = 10,388 kg/m3`, `sigma = 0.95e6 S/m`) and helium gas in an Ericsson-like loop, the gas compressor consumes ~1.33 MJ/kg. Once realistic bubble slip (`S = 1.35`) is included, net efficiency drops to 9.9 to 12.1%, hitting 0% above `S = 1.8`. Switching from helium to condensing steam (pumping liquid water instead of compressing gas) recovers net efficiency to 26.8% realistic (30.8% ideal), which still trails a conventional 42% Rankine turbine (107 to 118 EUR/MWh vs 97 EUR/MWh at 300 MWth).

Two useful results did come out of Branch B. In a separate ceramic channel (`SiC` or `Al2O3`) running at 10 to 15 m/s, an **electrodeless AC inductive LMMHD generator with REBCO windings** reaches 63 to 64% channel efficiency (at 2 m/s steel erosion limits, inductive efficiency is 0%). Raising the operating temperature to 1000 C with molten lithium brings net cycle efficiency to 42.4% with zero rotating parts and zero electrodes.

### Materials and Wall Cooling
Tungsten-copper (W-Cu) composites and electrically conductive ultra-high-temperature ceramics (`ZrB2`, `HfB2`, `Ti3SiC2`) are real, viable electrode candidates. Blowing inert gas through porous walls (transpiration cooling) protects the **insulating walls** well and helps block Hall short-circuiting. On **electrodes**, however, a cold gas film drops local plasma conductivity by orders of magnitude and triggers destructive electric arcs; electrodes must either run hot (~2000 K for diffuse thermionic emission) or transpire alkali-seeded gas.

## 3. Where MHD Wins: Closed-Cycle Disk-Vortex with Full Seed Ionization (`sim03`)

In `sims/c_disc_fsi/run.py`, we modeled a 1D radial disk MHD generator with swirl (`r_in = 0.5 m`, `r_out = 2.0 m`, `h(r) = 0.10 * (r/0.5)^(-0.3)` from 10 cm down to 6.6 cm, `T0 = 2000 K`, `p0 = 5 bar`, Mach 2 inlet, ~103 kg/s argon):

- **Full Seed Ionization (FSI) works:** lowering cesium seed fraction to `x_Cs = 1e-5 to 1e-4` at static pressures below 1 bar ionizes 90 to 100% of the cesium across the entire radius, suppressing the Velikhov ionization instability.
- **Swirl (the original vortex intuition) helps:** raising inlet swirl `u_theta / u_r` from 0 to 1 increases ideal enthalpy extraction from 41.5% to 53.0% because `u_theta * B` drives radial current and extracts rotational energy electrically.
- **Hall loading constraint:** loading factor `k` must stay low (`0.05 to 0.20`). At `k >= 0.45`, electron heating ionizes the argon carrier gas, conductivity spikes, and the supersonic flow chokes within millimeters.

| `sim03` Scenario (2000 K source) | EER | Isentropic Eff. | A2 Net Cycle Efficiency |
|---|---:|---:|---:|
| **Two-electrode (`I = const`, Ar frozen, `beta <= 5`)** | **24.4%** | **0.61** | **54.8%** |
| Two-electrode (`I = const`, Ar frozen, `beta` free) | 35.5% | 0.73 | 59.1% |
| Two-electrode (`I = const`, instant Saha Ar) | 0-3% | <0.14 | Chokes (unusable) |
| Ideal local-load 1D ceiling (`k = const`) | 46.3% | 0.91 | 63.6% |
| Reference: turbine only (`T_max = 1250 K`) | - | - | 49.2% |
| Reference: current water-cooled reactor | - | - | ~33.0% |

Enforcing a single constant load current across the 2 ring electrodes (`I = const`) with argon excitation losses brings the calibrated net efficiency to **54.8%** (matching Tokyo Tech FUJI-1 experimental EER of 20-30% and `eta_s ~ 0.6`): **+5.6 percentage points** over a turbine alone on the same cycle, and **~1.66x** today's water-cooled reactors. Whether a real disk stays in the frozen-argon regime (~1 ms residence time) or chokes via carrier-gas ionization requires a finite-rate argon kinetics model.

## 4. Magnet, Thermal, and Structural Reality Check (`sims/d_field/` and `sims/e_structure/`)

- **REBCO Magnet (`sims/d_field/`):** generating 2 T across `r = 0.5..2.0 m` requires 3.2 MA-turns per coil (`~95 MA*m` of REBCO tape, ~5-19 M USD) and creates **33 MN (~3,365 metric tons)** of axial attraction between top and bottom coils plus 99 MJ of stored quench energy.
- **2D Ceramic Wall Thermal Stress (`sims/e_structure/`):** a monolithic 48 mm SiC wall develops an 804 K through-thickness gradient (**894 MPa**, cracking at SF = 0.39). Thin actively cooled **8 mm SiC/SiC tiles** drop thermal stress to **277 MPa** (SF = 1.27), with 8.5-13 MWth wall heat loss. Cryostat heat leak through 40-layer vacuum MLI to 30 K is only 29 W (~1 kW wall-plug power).
- **Structural Redesign (`sims/e_structure/`):** 6 outer C-frames (`70 x 80 mm`) fail catastrophically in bending under 33 MN (78.8 GPa). Replacing outer cantilevers with **internal axial compression rings** in 316LN steel (`r = 2.15 m`, 35 mm wall + central hub `r = 0.42 m`, 25 mm wall) drops stress to **61 MPa** pure compression (SF = 8.2x). Upgrading the 12 x M28 tie-rods to **24 x M36 Grade 10.9** handles the 5 bar (5.89 MN) gas load at **241 MPa** (SF = 3.9x).

## 5. Honest Limitations and the Biggest Missing Piece

1. **No continuous 2000 K nuclear reactor exists today.** NERVA reached ~2500 K in the 1960s, but only for minutes to hours in rocket propulsion. This architecture depends on a future 2000 K continuous source (pebble-bed VHTR, fusion blanket, or extreme concentrated solar). It is not a retrofit for existing nuclear plants.
2. **Plasma kinetics and 2D/3D effects:** our 1D disk model brackets argon ionization between frozen (54.8%) and instant Saha (chokes). Finite-rate ionization kinetics, boundary layers, electrode voltage drops, and 2D/3D shocks remain to be modeled.
3. **Uncomputed A2-reactor economics:** we did not estimate LCOE for A2-reactor because no commercial CAPEX benchmark exists for a 2000 K continuous nuclear core.

## 6. Reproducing All Simulations and 3D CAD

```bash
uv run python sims/a_topping/run.py
uv run python sims/b_lmmhd/run.py
uv run python sims/c_disc_fsi/run.py
uv run python sims/d_field/run.py
uv run python sims/e_structure/run.py
uv run python sims/compare_all.py
uv run python viz/build_3d_disk.py
uv run --with build123d python viz/build_step_fusion.py
```

See [docs/PRIOR_ART.md](docs/PRIOR_ART.md) for the experimental literature and references behind these numbers.

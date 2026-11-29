# Branch E: 2D Thermal and Structural Verification (`sims/e_structure/`)

Run: `uv run python sims/e_structure/run.py` -> `results/thermal_structural.png`, `results/thermal_structural.json`

![Thermal and structural check](results/thermal_structural.png)

## 1. Purpose

Before running Thermal and Static Stress FEA in Autodesk Fusion on `MHD_Disk_Vortex_Full.step`, we solved the 2D axisymmetric heat-conduction equation in the SiC wall and ran hand-checked stress calculations on the tie-rods and magnet support structure under the exact loads from `sim03` (`c_disc_fsi`) and `sims/d_field`.

## 2. Key Findings (What Fails in the Current CAD and How to Fix It)

| Component / Load | Current CAD (`MHD_Disk_Vortex_Full.step`) | Result | Engineering Fix | Fixed Stress / SF |
|---|---|---|---|---|
| **SiC ceramic wall** (`1820 -> 1420 K` recovery T, cooled jacket `350 K`) | 48 mm monolithic SiC | `dT = 804 K`, **894 MPa** thermal stress vs 350 MPa limit (**SF = 0.39, cracks**) | Thin actively cooled **8 mm SiC/SiC tiles** | **277 MPa** (**SF = 1.27, safe**) |
| **Wall heat loss** (top + bottom disks) | 48 mm wall (`q_peak = 0.63 MW/m2`) | **8.5 MWth** (~8% of plasma enthalpy throughput) | Thermal barrier coating / transpiration cooling on insulator walls | Reduces loss toward 3-5% |
| **REBCO cryostat heat leak** (`350 K -> 30 K`) | 40-layer vacuum MLI (`~1.5 W/m2`) | **29.2 W** at 30 K (**1.05 kW** wall-plug cryo power) | Standard vacuum MLI + cooled radiation shield | Negligible |
| **5 bar internal gas pressure** (`5.89 MN` separating force) | 12 x M28 perimeter tie-rods | **797 MPa** (exceeds Grade 8.8 yield of 640 MPa) | **24 x M36 Grade 10.9** bolts | **241 MPa** (**SF = 3.9x**) |
| **33 MN magnet attraction** (`sims/d_field`, ~3,365 t) | 6 x outer C-frames (`70 x 80 mm` arm, 1.07 m cantilever) | **78,817 MPa** bending (**fails by >150x**) | **Internal axial compression rings** at `r = 2.15 m` (35 mm) + hub `r = 0.42 m` (25 mm) in 316LN steel | **61 MPa** pure compression (**SF = 8.2x**) |

## 3. Exact Input Table for Autodesk Fusion Simulation

When running FEA in Fusion on `MHD_Disk_Vortex_Full.step`, use these boundary conditions so the 3D FEA can be cross-checked directly against the analytical/2D numbers above:

- **Study 1: Thermal (Verified in Autodesk Fusion 3D FEA)**
  - Inner disk plasma faces (`r = 500..2000 mm`): Convection `h = 1200 W/(m2*K)`, `T_fluid = 1550 C` (or split `1550 C` near cathode, `1150 C` near anode).
  - Outer disk cooled jacket faces: Convection `h = 4000 W/(m2*K)`, `T_fluid = 77 C` (`350 K`).
  - Materials: Silicon Carbide (`k = 35 W/(m*K)`) on disks, W-Cu on electrodes, 316LN Stainless Steel on frame and rods.
  - **Fusion 3D FEA cross-check result (2026-11-29):** running the closed ceramic disks in Fusion Thermal (uniform `h = 1200 W/(m2*K)` on plasma faces, `h = 4000 W/(m2*K)` at `77 C` on outer faces, library ceramic) gave **Max = 1230 C, Min = 120 C (`dT = 1110 C`)**, independently confirming the 2D finite-difference conclusion (`dT = 804 C`) that a monolithic 48 mm ceramic disk cracks under thermal stress and requires thin actively cooled SiC/SiC tiles.
- **Study 2: Static Stress**
  - Fixed constraint: bottom flange face of `06_Supersonic_Inlet_Duct_Nosecone`.
  - Internal gas pressure: `0.5 MPa` (`5 bar`) normal to the inner top and bottom disk channel faces.
  - Magnetic attraction load: `33,000,000 N` (`33 MN`) applied on the inner facing surfaces of `09_REBCO_Cryostat_Bottom` (+Z) and `10_REBCO_Cryostat_Top_Full` (-Z).
  - Expected outcome on the current STEP: Fusion will immediately highlight the 6 decorative C-frames in bright red, confirming why real MHD split-pair magnets require internal axial compression rings rather than outer cantilevers.

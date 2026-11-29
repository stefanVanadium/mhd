# Prior Art and Literature Review

Before claiming anything new in magnetohydrodynamic (MHD) power conversion, we mapped what has already been built, tested, and published across our three simulation branches. Most core MHD principles were established between 1960 and 2005. What changed by 2026 is the hardware surrounding the channel: high-temperature superconducting REBCO coils (10 to 40 K instead of 4.2 K liquid helium) and ultra-high-temperature conductive ceramics (ZrB2, HfB2, MAX phases).

## 1. Closed-Cycle Disk MHD and Full Seed Ionization (Branch A2 / C)

The closest experimental precedent to our disk-vortex generator (`sims/c_disc_fsi/`) is the closed-cycle MHD (CCMHD) program at the Tokyo Institute of Technology, centered on the **FUJI-1** blow-down facility and accompanying shock-tunnel rigs.

- **Harada, N., Suekane, T., Tsunoda, K., Yamasaki, H., & Shioda, S. (1996).** *High-Enthalpy Extraction Demonstration With Closed-Cycle Disk MHD Generators.* ASME Journal of Engineering for Gas Turbines and Power, 118(1), 15-21.
  Demonstrated enthalpy extraction ratios (EER) above 18 to 20% in blow-down operation and over 30% (up to ~30.2%) in shock-tunnel disk channels, with electrical outputs past 500 kW and isentropic efficiencies near 60%. These experimental numbers directly anchor the calibrated `beta <= 5` regime in our `sim03` (`EER = 23%`, `eta_s = 0.65`).
- **Harada, N., Suekane, T., Tsunoda, K., & Shioda, S. (1994).** *High Enthalpy Extraction Experiment with Fuji-1 CCMHD Facility: Effect of Channel Shape.* IEEJ Transactions on Power and Energy.
  Showed how radial channel area ratio and divergence control boundary-layer separation and Hall shorting across Disk-F3 and Disk-F4 geometries.
- **Okuno, Y., Murakami, T., & Yamasaki, H. (Tokyo Institute of Technology, 2000s-2010s).**
  Investigated non-equilibrium two-temperature noble-gas plasmas (Ar/He seeded with Cs or K, plus frozen inert plasma He/Xe mixtures). Their key contributions are directly relevant to our model:
  1. **Full Seed Ionization (FSI):** lowering seed fraction (`x_Cs ~ 1e-5 to 1e-4`) so cesium is nearly 100% ionized while the noble carrier gas remains neutral. When `dn_e / dT_e` flattens, the Velikhov electrothermal ionization instability is suppressed.
  2. **RF pre-ionization:** applying a radio-frequency field at the disk inlet forces the plasma into the FSI regime right at `r_in`, avoiding sluggish startup and inlet plasma non-uniformities.
  3. **Inlet swirl:** introducing tangential velocity (`u_theta / u_r > 0`) adds a `u_theta * B` component that boosts radial current and enthalpy extraction, matching the swirl trend we reproduced in `sim03`.
- **Rosa, R. J. (1968 / 1987).** *Magnetohydrodynamic Energy Conversion.* McGraw-Hill / Hemisphere.
  Standard textbook derivation of segmented Faraday, Hall, and disk generators, Hall parameter limits, and two-temperature Saha electron energy balances.

## 2. Open-Cycle Oxy-Fuel MHD Topping and Direct Power Extraction (Branch A1)

Large fossil MHD programs ran in the USSR (U-02, U-25 in Moscow, up to 20 MW electrical) and the US (CDIF in Montana, CFFF in Tennessee) through the 1970s and 1980s. They stalled when combined-cycle gas turbines (CCGT) crossed 55 to 60% net efficiency at lower capital cost and without electrode erosion.

A modern revisit was led by the U.S. Department of Energy's National Energy Technology Laboratory (NETL):

- **Woodside, R. et al. (U.S. DOE / NETL, 2014-2023).** *Direct Power Extraction (DPE) for Oxy-Fuel and Supercritical CO2 Cycles.*
  Evaluated oxy-fuel MHD topping coupled with direct-fired supercritical CO2 cycles (Allam cycle, developed by NET Power). Direct-fired sCO2 already pays the Air Separation Unit (ASU) energy penalty to deliver >98% native CO2 capture at roughly 50 to 53% HHV net efficiency. Pairing MHD with a conventional 45% steam boiler fails economically (as our `sims/a_topping/` independently confirmed: 40 to 50% net after 11 to 13 percentage points of ASU and compression losses). Pairing MHD with sCO2 remains an open pressure-matching problem because the Allam turbine expects ~300 bar at its inlet.

## 3. Two-Phase Liquid Metal MHD (Branch B)

Liquid metal MHD avoids the 2000+ K ionization requirement because molten metals conduct at any temperature above melting (`sigma_Pb ~ 0.95e6 S/m` at 550 C; `sigma_Na ~ 3.45e6 S/m`).

- **Branover, H. (Ben-Gurion University of the Negev, 1980s-2000s).** *ETGAR and OMACON Liquid-Metal MHD Programs.*
  Built gravitational two-phase loops where expanding gas or vapor bubbles lift molten lead-bismuth or lead in a riser; the gas separates at the top and single-phase liquid metal descends through the MHD channel, avoiding two-phase conductivity loss (`sigma_eff(alpha)`).
- **Petrick, M. & Fabris, G. (Argonne National Laboratory, 1970s-1980s).**
  Studied two-phase Ericsson-like cycles (Na or Sn with He/N2) and established empirical two-phase conductivity correlations (`sigma_eff ~ sigma_L * exp(-3.8 * alpha)`) and bubble-slip efficiency penalties.
- **OECD/NEA (2015).** *Handbook on Lead-bismuth Eutectic Alloy and Lead Properties, Materials Compatibility, Thermal-hydraulics and Technologies.*
  Source for our temperature-dependent Pb density, electrical conductivity, viscosity, heat capacity, and the ~2 m/s steel erosion-corrosion velocity limit relevant to lead-cooled fast reactors such as **ALFRED** (planned at Mioveni, Romania, ~550 C).
- **Swift, G. W. (Los Alamos National Laboratory, 1988).** *Thermoacoustic engines with liquid-sodium MHD conversion.*
  Demonstrated that heat-driven acoustic waves can oscillate liquid metal inside a magnetic field without bubble separators or pistons.

## 4. High-Temperature Heat Sources and 2026 Enablers

Our simulations show that MHD only beats modern turbines when coupled to a very high temperature non-fossil heat source (`>= 2000 K`).

| Component | 1980s Status | 2026 Status | Remaining Bottleneck |
|---|---|---|---|
| Magnets | NbTi / Nb3Sn at 4.2 K (liquid He, bulky cryostats) | REBCO coated conductors at 10-40 K, 4-20 T compact coils | Neutron/gamma radiation tolerance near fusion or reactor cores |
| Electrodes & walls | Water-cooled copper / zirconia, burned out in hours | W-Cu transpiration-cooled composites; conductive UHTC ceramics (ZrB2, HfB2, Ti3SiC2) | Long-duration (>8000 h) arc-free operation in alkali-seeded flow |
| 2000 K heat source | NERVA nuclear thermal rocket (~2500 K, minutes to hours) | Pebble-bed VHTR concepts (~1000-1200 K today), fusion blankets, concentrated solar | No commercial continuous 2000 K nuclear reactor exists yet |

## What Is Still Worth Investigating Here

The principle of a disk MHD generator with swirl and full seed ionization is established prior art. The open engineering contribution of this repository is testing the 2026 stack end-to-end with transparent, reproducible code: checking where naive designs fail (fossil A1, 550 C Pb LMMHD), sizing a REBCO split-pair magnet for a 2 m disk, and quantifying the exact plasma-stability (`beta_eff`) and 2000 K heat-source thresholds required to beat turbomachinery.

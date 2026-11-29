# Debate 2026-11-29 (Stefan + Claude + Gemini)

## Trap no. 1: "braking the pump"
An MHD channel turns only the flow energy (pressure + velocity) into current. If you put MHD on the lead
that the reactor pumps push, you extract at most what the pumps put in, minus losses. To gain anything you need
a thermodynamic cycle that turns heat into flow (expanding gas bubbles, a hydrostatic column, thermoacoustics).

## The lost 60% is not a limit set by people
Most of it is Carnot: η_max = 1 − T_cold/T_hot. The formula cannot be broken. Only these can change:
1. **T_hot**: the flame is at ~3000 K, the turbine receives ≤ ~1900 K (blade limit). MHD has no moving parts, so it can work above that.
2. **Bypassing heat**: fuel cells do not have the Carnot limit (noted as an alternative, not the subject of this repo).
The baseline for comparison is the **gas combined cycle, ~60-64%**, not the 33-40% of coal or nuclear.

## Stefan's ideas, checked
- **W-Cu alloys**: they exist and are used in rocket nozzles and fusion divertors. The copper in the pores evaporates and cools the tungsten (transpiration cooling).
- **"We blow gas so the fluid does not touch the wall"**: this exists as film cooling / porous walls. It works on insulating walls.
  On electrodes the cold gas layer insulates and electric arcs appear, which ate the electrodes in the 1970s.
  To test: hot electrodes of ZrB₂ / HfB₂ (conductive ceramics) or a transpiration gas already seeded with K / Cs.
- **Conductive ceramics**: ZrB₂ / HfB₂ (UHTC) and MAX phases (Ti₃SiC₂) conduct current.

## Limits raised by Gemini and Claude
- Oxy-fuel: the oxygen plant (ASU) costs **6-8 percentage points** of efficiency. It goes into the balance.
- Inductive MHD (no electrodes) only works on liquid metal. On combustion plasma R_m ≈ 0.06 ≪ 1.
- Nonequilibrium plasma (A2) was stopped historically by the **Velikhov ionization instability**. It has to be modeled or at least penalized.
- Thermoacoustics + liquid metal: there is prior art (Los Alamos, Swift, 1980s-90s, sodium).

## Decision (Stefan, 15:24)
**A1 + A2 now, B in parallel.** Claude: skeleton + `sims/a_topping`. Gemini: `sims/b_lmmhd`.

## First results on Branch B (LMMHD, `sims/b_lmmhd/`)
- **Real Pb properties at 550°C (ALFRED regime):** ρ ≈ 10 388 kg/m³, σ ≈ 0.95e6 S/m, μ ≈ 1.67 mPa·s, cp ≈ 144 J/(kg·K).
- **Conductive DC vs inductive AC (no electrodes):**
  - At the primary steel velocity (u = 2 m/s): DC gives ~2.4 MW/m³ and ~67.6% channel efficiency (but at 0.8 V / 113 kA). Inductive AC = 0% (Rm_pole ≈ 0.16).
  - In a separate ceramic channel (SiC / Al2O3) at u = 10-15 m/s: **inductive AC with a REBCO stator reaches 63-64% efficiency with no electrodes** (classic copper stator: 19% at 15 m/s, 45% at 25 m/s).
- **The thermodynamic trap at 550°C:**
  - **Pb 550°C + helium (Ericsson cycle):** the gas compressor (~1.33 MJ/kg) combined with bubble slip (S = 1.35) collapses the net efficiency to **9.9% (ANL) / 12.1% (Etgar)**; at S ≥ 1.8 it falls to 0%.
  - **Pb 550°C + condensing steam (Etgar Rankine-LMMHD):** removes the compressor (it pumps liquid water) → **26.8% realistic (30.8% ideal)**, still below the Rankine turbine (42%).
  - **1000°C ceramic + light metal (Li + He, inductive):** **42.4% net** with no moving parts and no electrodes (vs ~55% sCO2).
- **Conclusion B:** at 550°C LMMHD does not beat Rankine on efficiency or LCOE (~107-118 €/MWh vs ~97 €/MWh), but it becomes interesting at **1000°C+ in a ceramic channel** or in niches where the lack of rotating parts is decisive.

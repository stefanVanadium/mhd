# Branch A: MHD as a top stage (run 2026-11-29)

Run: `uv run python sims/a_topping/run.py` → `results/a_topping.png`, `results/a_topping.json`

![a_topping](results/a_topping.png)

## A1: oxy-fuel (CH4 + pure O2, K seed) + steam cycle, CO2 capture included
| combustor p (bar) | 5 | 10 | 20 | 40 | 80 | 150 | 300 |
|---|---|---|---|---|---|---|---|
| O2 at 300 K | 39.7 | 42.0 | 44.3 | 46.4 | 48.4 | 50.1 | 51.8 |
| O2 preheated to 1800 K | 40.2 | 42.8 | 45.3 | 47.7 | 49.9 | 51.9 | 53.9 |

- The flame is at **3240-4000 K**, and at these temperatures the gas is strongly dissociated. It recombines in the channel and releases heat,
  so it reaches atmospheric pressure still at **2700-2900 K**. The gas leaves the MHD stage very hot and the rest of the energy
  goes to steam, at 45%. **This is the weak link.**
- The taxes: ASU 5.9 + O2 compression 1.3-4 + CO2 2.2 + auxiliaries 1.2 ≈ **11-13 points**.
- To match CCGT + capture (54%), the bottoming cycle would have to deliver **55%** from the heat at 2800 K. To match CCGT (62%), **67%**.
  Steam on this heat gives ~45%.
- Above 3000 K Cantera extrapolates (GRI-Mech is validated up to 3000 K). The 150-300 bar points are indicative.

## A2: closed Ar/He + Cs cycle (MHD → turbine → recuperator → steam)
| T_max (K) | 1500 | 1800 | 2000 | 2200 | 2400 | 2600 |
|---|---|---|---|---|---|---|
| gas-fired heater (η 0.90) | 49.9 | 52.5 | 53.8 | 54.8 | 55.5 | 56.1 |
| reactor source (η 1.0) | 55.6 | 58.5 | 59.9 | 61.0 | 61.8 | 62.5 |

- Ar and He give the same efficiency in the 0D model: both are monatomic, with the same γ. The difference shows up in the conductivity and in the number of compressor stages.
- Without MHD (classic turbine, T_max 1150-1400 K, reactor source) the cycle gives **46-53%**. **The MHD gain is +7-10 points**, because it allows a higher T_max.
- **Nonequilibrium (Ar + 0.1% Cs, 2000 K):** the electrons reach 2700-3300 K and σ reaches 90-140 S/m (on paper). The problem is that **Cs is only 7-32% ionized**
  and β = 4.5-6 > 2, which is exactly the regime of the **Velikhov instability**. With β limited to 2, σ drops to 21-36 S/m.
  To work, the seed has to be fully ionized: lower pressure or less Cs. That is the next simulation.
- The main risk is the **heater**, not the channel: no metallic exchanger holds up at 2000 K. The historical answer is cyclic ceramic regenerators.

## Economics (gas 35 €/MWh, CO2 80 €/t, 7%, 25 years, capacity factor 60%)
- Reference LCOE: **CCGT 107 €/MWh**, **CCGT + capture 113 €/MWh**.
- **A1** (47.7%): to match CCGT + capture, the whole plant (MHD + ASU + magnet + steam + CO2) would have to cost **≤ 1124 €/kW**. Unrealistic: the ASU alone is a few hundred €/kW.
- **A2 on gas** (53.8%): **cannot match CCGT** at any positive CAPEX.
- **Electrodes:** below ~3000 h of life, the replacement cost dominates. The minimum target is **> 8000 h** (one year of operation).

## Verdict on branch A, honestly
**On fossil gas, in 2026, MHD does not beat the combined cycle.** The same thing happened in the 1980s, and our numbers confirm it with equilibrium thermodynamics.
MHD wins where:
1. heat is expensive and very hot: a very-high-temperature reactor, a solar concentrator or fusion. There A2 with a reactor makes **60-62%**,
   against 33% for today's water reactors, so the reactor needs half the power for the same electric MW;
2. rotating parts are not allowed (space, marine);
3. the bottoming cycle could use the 2800 K heat better than steam does. This is still an open problem.

## Proposed next steps
- A2: find the pressure and the amount of Cs at which the seed is fully ionized (Velikhov suppressed).
- A2-reactor: which heat source gives 2000+ K. NERVA reached ~2500 K in the 1960s; reactors with particle-bed fuel, fusion.
- A1: MHD at the head of an Allam cycle (oxy-fuel sCO2). Not tested yet.

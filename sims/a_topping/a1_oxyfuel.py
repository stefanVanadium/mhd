"""A1: open-cycle MHD on oxy-fuel (CH4 + pure O2, K seed) on top of a steam cycle.

The thermodynamics is at chemical equilibrium, with Cantera (GRI-Mech 3.0), so dissociation at 3000 K is included.
The seed (K, ~1% by mass) enters the conductivity only, not the thermodynamics.

Layout:
  ASU → O2 → intercooled compressor ─┐
  CH4 from the pipeline (40 bar) ────┴→ combustor (p_in) → MHD channel (p_in → p_out)
  → recovery boiler (T_out → T_stack) → steam cycle → H2O condensation → pure CO2 → compression + storage
"""
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

import cantera as ct
import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.props import conductivity, mean_cross_section  # noqa: E402

LHV_CH4 = 50.03e6  # J/kg


@dataclass
class ParamsA1:
    p_in: float = 8e5            # Pa, combustor pressure
    phi: float = 0.97            # equivalence ratio (slightly lean, no CO left at the exit)
    p_out: float = 1.1e5         # Pa, channel exit (after the diffuser), just above atmospheric
    T_out_min: float = 2300.0    # K, below ~2300 K σ collapses; if the expansion would go lower, the channel stops here
    eta_s_mhd: float = 0.75      # ASSUMPTION, isentropic efficiency of the channel (literature: 0.7-0.8)
    combustor_loss: float = 0.02   # fraction of LHV lost through the combustor walls
    channel_loss: float = 0.03     # fraction of LHV lost through the channel walls (heat + radiation)
    wall_recovery: float = 0.25    # share of the wall heat that becomes power (cooling water, low temperature)
    eta_inverter: float = 0.98
    T_stack: float = 400.0       # K, stack temperature
    eta_steam: float = 0.45      # ASSUMPTION: USC steam cycle (620°C/300 bar) on high-temperature heat
    asu_kwh_kg: float = 0.20     # kWh/kg O2, modern cryogenic ASU (0.16-0.24)
    eta_compression: float = 0.70  # isothermal efficiency, intercooled O2 compressor
    co2_kwh_kg: float = 0.11     # kWh/kg CO2, purification + compression to 110 bar
    aux: float = 0.012           # fraction of LHV: superconducting magnet, seed recovery, pumps
    x_seed_K: float = 0.005      # K mole fraction in the gas (~1% by mass)
    T_o2_preheat: float = 300.0  # K, O2 preheated with the exit gas (ceramic regenerator, ≤ ~1900 K)


def run_a1(P: ParamsA1):
    g = ct.Solution("gri30.yaml")
    # reactants: 1 kg of CH4/O2 mixture at 300 K
    g.TP = 300.0, P.p_in
    g.set_equivalence_ratio(P.phi, "CH4:1", "O2:1")
    Y_ch4 = g.Y[g.species_index("CH4")]
    Y_o2 = g.Y[g.species_index("O2")]
    lhv = Y_ch4 * LHV_CH4  # J per kg of mixture
    h_react0 = g.enthalpy_mass
    # O2 preheat: the heat comes from the exit gas, so it is subtracted from what the boiler receives
    o2 = ct.Solution("gri30.yaml")
    o2.TPX = 300.0, P.p_in, "O2:1"
    h300 = o2.enthalpy_mass
    o2.TPX = P.T_o2_preheat, P.p_in, "O2:1"
    q_pre = Y_o2 * (o2.enthalpy_mass - h300)
    h_react = h_react0 + q_pre
    # adiabatic combustion minus the wall loss
    g.HP = h_react - P.combustor_loss * lhv, P.p_in
    g.equilibrate("HP")
    T_in, h_in, s_in = g.T, g.enthalpy_mass, g.entropy_mass
    X_in = {s: g.X[i] for i, s in enumerate(g.species_names) if g.X[i] > 1e-3}

    def T_after_channel(p_out):
        g.SP = s_in, p_out
        g.equilibrate("SP")
        h_s = g.enthalpy_mass
        h_out = h_in - P.eta_s_mhd * (h_in - h_s) - P.channel_loss * lhv
        g.HP = h_out, p_out
        g.equilibrate("HP")
        return g.T, h_out

    # expand down to p_out; if the temperature would drop below T_out_min, stop the channel earlier
    p_out = P.p_out
    T_out, h_out = T_after_channel(p_out)
    if T_out < P.T_out_min:
        p_out = brentq(lambda p: T_after_channel(p)[0] - P.T_out_min, p_out, P.p_in * 0.999)
        T_out, h_out = T_after_channel(p_out)
    X_out = {s: g.X[i] for i, s in enumerate(g.species_names) if g.X[i] > 1e-3}
    # channel work: the enthalpy drop without the wall loss
    w_mhd = (h_in - h_out - P.channel_loss * lhv) * P.eta_inverter
    # heat from T_out to the stack (equilibrium → composition frozen at low temperature)
    g.TP = P.T_stack, p_out
    g.equilibrate("TP")
    h_stack = g.enthalpy_mass
    q_steam = h_out - h_stack - q_pre
    w_steam = q_steam * P.eta_steam
    w_walls = (P.channel_loss + P.combustor_loss) * lhv * P.wall_recovery
    # own consumers
    w_asu = Y_o2 * P.asu_kwh_kg * 3.6e6
    R_o2 = 8.314462 / 0.032
    w_comp_o2 = Y_o2 * R_o2 * 300 * np.log(P.p_in / 1.2e5) / P.eta_compression
    Y_co2 = Y_ch4 * 44.01 / 16.04
    w_co2 = Y_co2 * P.co2_kwh_kg * 3.6e6
    w_aux = P.aux * lhv
    gross = w_mhd + w_steam + w_walls
    net = gross - w_asu - w_comp_o2 - w_co2 - w_aux
    # conductivity at inlet and outlet (K seed)
    sig_in = conductivity(T_in, P.p_in, P.x_seed_K, "K", mean_cross_section(X_in))[0]
    sig_out = conductivity(T_out, p_out, P.x_seed_K, "K", mean_cross_section(X_out))[0]
    return {
        "T_in": T_in, "p_in_bar": P.p_in / 1e5, "p_out_bar": p_out / 1e5, "T_out": T_out,
        "sigma_in": sig_in, "sigma_out": sig_out,
        "f_mhd": w_mhd / lhv, "f_steam": (w_steam + w_walls) / lhv,
        "f_asu": w_asu / lhv, "f_comp_o2": w_comp_o2 / lhv, "f_co2": w_co2 / lhv, "f_aux": w_aux / lhv,
        "eta_gross": gross / lhv, "eta_net": net / lhv,
    }


if __name__ == "__main__":
    r = run_a1(ParamsA1())
    for k, v in r.items():
        print(f"{k:12s} {v:.4g}" if isinstance(v, float) else f"{k:12s} {v}")

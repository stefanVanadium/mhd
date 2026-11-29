"""A2: closed-cycle MHD with a noble gas (Ar or He) + Cs seed, nonequilibrium plasma.

The noble gas is heated in a heat exchanger (or by a reactor), so there is no combustion in the channel,
no ASU and no slag. The cycle is a closed Brayton cycle: intercooled compressor → recuperator → heater (T_max)
→ MHD channel (T_max → T_mhd_out) → noble-gas turbine (if any pressure drop remains) → recuperator
→ the remaining heat goes to a steam cycle → cooler → compressor.

Ideal monatomic gas, constant cp.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.props import electron_temperature, Q_EN, MASS  # noqa: E402

CP = {"Ar": 520.3, "He": 5193.0}  # J/kg K
GAMMA = 5.0 / 3.0


def eta_steam_from_T(T_hot, T_cold=400.0, T0=300.0, f2=0.6):
    """Efficiency of a steam cycle on a source that cools from T_hot to T_cold.

    ASSUMPTION: 60% of the Carnot efficiency at the logarithmic mean temperature. Gives ~0.43 for 2300→400 K
    (consistent with η_steam = 0.45 in A1) and ~0.32 for 1000→400 K.
    """
    if T_hot <= T_cold + 1:
        return 0.0
    T_lm = (T_hot - T_cold) / np.log(T_hot / T_cold)
    return f2 * (1 - T0 / T_lm)


@dataclass
class ParamsA2:
    gas: str = "Ar"
    T_max: float = 2000.0        # K, heater exit (limit of the exchanger material)
    T_mhd_out: float = 1500.0    # K, below this even nonequilibrium no longer conducts enough
    T1: float = 310.0            # K, compressor inlet
    n_cooling: int = 3           # compression stages with intercooling
    eta_c: float = 0.88          # isentropic efficiency per stage
    eta_s_mhd: float = 0.75      # ASSUMPTION, isentropic efficiency of the channel
    eta_t: float = 0.90          # noble-gas turbine after the channel
    eps_rec: float = 0.90        # recuperator effectiveness
    dp_loss: float = 0.06        # relative pressure losses around the loop
    eta_inverter: float = 0.98
    eta_heater: float = 0.90     # fuel → noble gas (1.0 if the source is a reactor)
    aux: float = 0.012


def cycle_a2(PR, P: ParamsA2):
    cp = CP[P.gas]
    e = (GAMMA - 1) / GAMMA
    # intercooled compression
    pr_t = PR ** (1 / P.n_cooling)
    T2 = P.T1 + P.T1 * (pr_t**e - 1) / P.eta_c
    w_c = P.n_cooling * cp * (T2 - P.T1)
    # expansion: the pressure ratio available after the pressure losses
    PR_exp = PR * (1 - P.dp_loss)
    # MHD channel from T_max down to T_mhd_out (or until the pressure runs out)
    T4s_tot = P.T_max * PR_exp**-e
    T_mhd_end_possible = P.T_max - P.eta_s_mhd * (P.T_max - T4s_tot)
    T_mhd = max(P.T_mhd_out, T_mhd_end_possible)
    w_mhd = cp * (P.T_max - T_mhd)
    # how much of the pressure ratio the channel used
    T_mhd_s = P.T_max - (P.T_max - T_mhd) / P.eta_s_mhd
    pr_mhd = (P.T_max / T_mhd_s) ** (1 / e)
    pr_rest = max(PR_exp / pr_mhd, 1.0)
    # turbine on the remaining ratio
    T4 = T_mhd - P.eta_t * T_mhd * (1 - pr_rest**-e)
    w_t = cp * (T_mhd - T4)
    # recuperator
    T2r = T2 + P.eps_rec * (T4 - T2)
    T5 = T4 - (T2r - T2)
    q_in = cp * (P.T_max - T2r)
    # remaining heat (T5 → 400 K) goes to the steam cycle
    q_b = cp * max(T5 - 400.0, 0.0)
    w_b = q_b * eta_steam_from_T(T5)
    net_cycle = (w_mhd * P.eta_inverter + w_t - w_c + w_b) / q_in
    return {
        "PR": PR, "T2": T2, "T2r": T2r, "T_mhd_out": T_mhd, "T4": T4, "T5": T5,
        "f_mhd": w_mhd * P.eta_inverter / q_in * P.eta_heater,
        "f_turbine": w_t / q_in * P.eta_heater,
        "f_compressor": w_c / q_in * P.eta_heater,
        "f_steam": w_b / q_in * P.eta_heater,
        "eta_cycle": net_cycle,
        "eta_net": net_cycle * P.eta_heater - P.aux,
    }


def optimize_a2(P: ParamsA2):
    r = minimize_scalar(lambda pr: -cycle_a2(pr, P)["eta_net"], bounds=(1.5, 40), method="bounded")
    return cycle_a2(r.x, P)


def nonequilibrium(P: ParamsA2, B, u=None, k=0.8, p=5e5, x_cs=1e-3, beta_max=None):
    """Te, σ, β and the ionized fraction of Cs at the channel inlet."""
    if u is None:
        u = 0.9 * np.sqrt(GAMMA * 8.314462 / (MASS[P.gas] / 1000) * P.T_max)  # Mach 0.9
    return electron_temperature(P.T_max, p, x_cs, "Cs", Q_EN[P.gas], u, B, k, MASS[P.gas],
                                beta_max=beta_max)


if __name__ == "__main__":
    for T in (1600, 1800, 2000, 2200):
        r = optimize_a2(ParamsA2(T_max=T))
        print(T, {k: round(v, 3) for k, v in r.items()})
    for B in (2, 4, 6, 8):
        Te, s, b, x = nonequilibrium(ParamsA2(), B)
        Te2, s2, b2, x2 = nonequilibrium(ParamsA2(), B, beta_max=2.0)
        print(f"B={B} ideal: Te={Te:.0f} σ={s:.1f} β={b:.1f} ion={x:.2f} | Velikhov(β≤2): Te={Te2:.0f} σ={s2:.1f} ion={x2:.2f}")

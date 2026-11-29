"""Disc-type (Hall) MHD generator with inlet vortex, in a closed Ar + Cs cycle. 1D radial model.

The gas enters at the inner radius r_in, supersonic, with a rotation component u_θ (the vortex), and flows
radially toward r_out between two parallel walls. The magnetic field B is axial. There are only 2 ring
electrodes (at r_in and r_out) and the radial (Hall) current is collected. The azimuthal current circulates
in circles, short-circuited by the geometry, so hundreds of segmented electrodes are not needed.

Physics included:
- generalized Ohm's law with the Hall parameter β (radial current j_r and azimuthal current j_θ)
- thermal nonequilibrium: Te from the electron energy balance (Joule heating = elastic losses)
- two-species Saha (Cs and Ar). Ar ionization is what limits Te in reality
- Velikhov instability: unless Cs is almost fully ionized (FSI), the effective β is capped at beta_crit
- Lorentz force in the radial and azimuthal momentum equations, plus energy extraction

What is missing (keep in mind for the conclusions): boundary layers, wall losses, electrode voltage
drops, radiation, 2D/3D effects, shocks.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.props import K_B, E, M_E, H, AMU  # noqa: E402

M_AR = 39.948 * AMU
R_AR = K_B / M_AR
CP = 2.5 * R_AR
G = 5.0 / 3.0
E_CS, E_AR = 3.8939, 15.7596         # eV
Q_AR, Q_CS = 1e-20, 3e-18             # m², ASSUMPTION (Ramsauer minimum for Ar; Cs ~ Frost)


def _S(Te, E_eV, g_ratio):
    return g_ratio * (2 * np.pi * M_E * K_B * Te / H**2) ** 1.5 * np.exp(-E_eV * E / (K_B * Te))


def plasma(T, Te, p, x_cs, argon_ionizes=True):
    """n_e, collision frequency, ionized fractions (Cs, Ar). Two-species Saha at Te.

    argon_ionizes=False freezes argon: the gas crosses the disc in about a millisecond, while argon
    ionization at Te ≈ 6000 K takes longer, so instant Saha equilibrium for argon overstates it.
    The truth lies between the two settings and needs a rate equation.
    """
    n = p / (K_B * T)
    n_cs, n_ar = x_cs * n, (1 - x_cs) * n
    S_cs = _S(Te, E_CS, 1.0)
    S_ar = _S(Te, E_AR, 11.0) if argon_ionizes else 0.0
    f = lambda ne: ne - n_cs * S_cs / (S_cs + ne) - n_ar * S_ar / (S_ar + ne)
    ne = brentq(f, 1e-30, n_cs + n_ar)
    a_cs, a_ar = S_cs / (S_cs + ne), (S_ar / (S_ar + ne) if argon_ionizes else 0.0)
    v = np.sqrt(8 * K_B * Te / (np.pi * M_E))
    T_eV = K_B * Te / E
    lnL = max(2.0, 23.0 - np.log(np.sqrt(ne * 1e-6) * T_eV**-1.5))
    nu = (n_ar * (1 - a_ar) * Q_AR + n_cs * (1 - a_cs) * Q_CS) * v + 2.91e-12 * ne * lnL * T_eV**-1.5
    return ne, nu, a_cs, a_ar


@dataclass
class ParamsDisc:
    T0: float = 2000.0       # K, stagnation temperature at the inlet
    p0: float = 5e5          # Pa, stagnation pressure at the inlet
    M_in: float = 2.0        # inlet Mach number (on the total velocity)
    swirl: float = 0.5       # u_θ / u_r at the inlet (the vortex)
    B: float = 6.0           # T
    k: float = 0.6           # load factor on the Hall field
    x_cs: float = 1e-4       # Cs mole fraction
    r_in: float = 0.5        # m
    r_out: float = 2.0       # m
    h_in: float = 0.10       # m, channel height at the inlet
    h_exp: float = -0.3      # h(r) = h_in (r/r_in)^h_exp (a slightly narrowing channel)
    beta_crit: float = 2.0   # effective β under the Velikhov instability
    fsi_threshold: float = 0.9    # ionized Cs fraction above which Velikhov is considered suppressed
    beta_fsi_max: float = float("inf")  # cap on β even in FSI (experimental β_eff ≈ 4-8, nonuniformities)
    I_load: float | None = None  # A. With two ring electrodes the same radial current crosses every
                                 # radius (∇·j = 0); set it here and E_r follows. None: local load factor k.
    argon_ionizes: bool = True  # False: argon frozen (finite-rate limit), see plasma()
    ring_currents: tuple | None = None  # A per segment, for a disc with several concentric electrode rings
                                        # splitting r_in..r_out into equal segments, each with its own load.


def electrical_state(T, p, ur, ut, P: ParamsDisc, jr_fixed=None, Te_hint=None):
    """Solves Te and the currents locally. Returns a dictionary with everything needed.

    jr_fixed: radial current density imposed by the load (constant-current mode).
    Te_hint: the electron temperature at the previous radius; the root is searched near it first.
    """
    B, k = P.B, P.k

    def currents(Te):
        ne, nu, a_cs, a_ar = plasma(T, Te, p, P.x_cs, P.argon_ionizes)
        sigma = ne * E**2 / (M_E * nu)
        beta = E * B / (M_E * nu)
        stable = a_cs >= P.fsi_threshold or a_ar > 1e-3
        b = min(beta, P.beta_fsi_max) if stable else min(beta, P.beta_crit)
        drive = ut * B + b * ur * B
        if jr_fixed is None:
            jr = sigma * (1 - k) * drive / (1 + b**2)
            Er = -k * drive
        else:
            jr = jr_fixed
            Er = jr * (1 + b**2) / sigma - drive
        jt = -sigma * ur * B + b * jr
        return dict(Te=Te, ne=ne, nu=nu, sigma=sigma, beta=beta, b_eff=b, a_cs=a_cs, a_ar=a_ar,
                    stable=stable, jr=jr, jt=jt, Er=Er)

    n_heavy = p / (K_B * T)

    def residual(Te):
        c = currents(Te)
        heating = (c["jr"] ** 2 + c["jt"] ** 2) / c["sigma"]
        loss = 3 * (M_E / M_AR) * K_B * (Te - T) * c["ne"] * c["nu"]
        # inelastic: electrons exciting argon (11.55 eV), the excited atoms radiate the energy away.
        # Rate fit k = 2.5e-15 T_eV^0.74 exp(-11.56 / T_eV) m³/s (Lieberman & Lichtenberg, ASSUMPTION
        # for order of magnitude). Cs resonance radiation is still missing.
        T_eV = K_B * Te / E
        n_ar = (1 - P.x_cs) * n_heavy * (1 - c["a_ar"])
        loss += c["ne"] * n_ar * 2.5e-15 * T_eV**0.74 * np.exp(-11.56 / T_eV) * 11.55 * E
        return heating - loss

    def first_root(grid):
        vals = [residual(t) for t in grid]
        for i in range(len(grid) - 1):
            if vals[i] > 0 >= vals[i + 1]:
                return brentq(residual, grid[i], grid[i + 1]), vals
        return None, vals

    Te = None
    if Te_hint is not None and Te_hint > T + 50:
        Te, _ = first_root(np.geomspace(max(T + 1, 0.8 * Te_hint), 1.25 * Te_hint, 12))
    if Te is None:
        # first stable root above T (scan, then brentq)
        grid = np.geomspace(T + 1, 15000, 120)
        Te, vals = first_root(grid)
        if Te is None:
            Te = T if vals[0] <= 0 else grid[-1]
    return currents(Te)


def run_disc(P: ParamsDisc, n_points=200):
    T_in = P.T0 / (1 + (G - 1) / 2 * P.M_in**2)
    p_in = P.p0 * (T_in / P.T0) ** (G / (G - 1))
    V = P.M_in * np.sqrt(G * R_AR * T_in)
    ur0 = V / np.sqrt(1 + P.swirl**2)
    ut0 = P.swirl * ur0
    h = lambda r: P.h_in * (r / P.r_in) ** P.h_exp
    dlnA = lambda r: (1 + P.h_exp) / r
    rho_in = p_in / (R_AR * T_in)
    mdot = rho_in * ur0 * 2 * np.pi * P.r_in * h(P.r_in)
    def jr_at(r):
        if P.ring_currents is not None:
            n = len(P.ring_currents)
            i = min(int((r - P.r_in) / (P.r_out - P.r_in) * n), n - 1)
            return P.ring_currents[i] / (2 * np.pi * r * h(r))
        if P.I_load is not None:
            return P.I_load / (2 * np.pi * r * h(r))
        return None
    last = {"Te": None}

    def state(r, T, p, ur, ut):
        c = electrical_state(T, p, ur, ut, P, jr_at(r), last["Te"])
        last["Te"] = c["Te"]
        return c

    def rhs(r, y):
        ur, ut, T, p = y
        rho = p / (R_AR * T)
        c = state(r, T, p, ur, ut)
        jr, jt, Er = c["jr"], c["jt"], c["Er"]
        # linear system in the derivatives (ur', ut', T', p')
        # mass:       p'/p - T'/T + ur'/ur = -dlnA
        # momentum r: rho ur ur' + p' = rho ut²/r + jt B
        # momentum θ: ut' = -jr B/(rho ur) - ut/r
        # energy:     cp T' + ur ur' + ut ut' = jr Er/(rho ur)
        dut = -jr * P.B / (rho * ur) - ut / r
        A = np.array([[1 / ur, 0.0, -1 / T, 1 / p],
                      [rho * ur, 0.0, 0.0, 1.0],
                      [ur, 0.0, CP, 0.0]])
        b = np.array([-dlnA(r), rho * ut**2 / r + jt * P.B, jr * Er / (rho * ur) - ut * dut])
        A3 = A[:, [0, 2, 3]]
        dur, dT, dp = np.linalg.solve(A3, b)
        return [dur, dut, dT, dp]

    def mach_one(r, y):
        ur, ut, T, p = y
        return ur / np.sqrt(G * R_AR * T) - 1.02
    mach_one.terminal = True

    sol = solve_ivp(rhs, (P.r_in, P.r_out), [ur0, ut0, T_in, p_in], method="LSODA",
                    events=mach_one, max_step=(P.r_out - P.r_in) / n_points, rtol=1e-6, atol=1e-9)
    r = sol.t
    ur, ut, T, p = sol.y
    h0 = CP * T + 0.5 * (ur**2 + ut**2)
    T0_loc = h0 / CP
    M = np.sqrt(ur**2 + ut**2) / np.sqrt(G * R_AR * T)
    p0_loc = p * (T0_loc / T) ** (G / (G - 1))
    last["Te"] = None
    el = [state(r[i], T[i], p[i], ur[i], ut[i]) for i in range(len(r))]
    pd = np.array([-e["jr"] * e["Er"] for e in el])
    P_el = mdot * (h0[0] - h0[-1])
    h0s_out = CP * P.T0 * (p0_loc[-1] / P.p0) ** ((G - 1) / G)
    eta_s = (h0[0] - h0[-1]) / (h0[0] - h0s_out) if h0[0] > h0s_out else np.nan
    return {
        "stayed_supersonic": sol.status == 0,
        "r_end": float(r[-1]),
        "mdot": mdot,
        "P_el_MW": P_el / 1e6,
        "EER": (h0[0] - h0[-1]) / h0[0],
        "eta_s": eta_s,
        "T0_out": float(T0_loc[-1]),
        "PR_stagnation": P.p0 / p0_loc[-1],
        "Te_max": max(e["Te"] for e in el),
        "Te_mean": float(np.mean([e["Te"] for e in el])),
        "stable_fraction": float(np.mean([e["stable"] for e in el])),
        "a_cs_min": float(min(e["a_cs"] for e in el)),
        "beta_mean": float(np.mean([e["beta"] for e in el])),
        "voltage_V": float(-np.trapezoid([e["Er"] for e in el], r)),
        "profile": {"r": r, "jr": np.array([e["jr"] for e in el]), "jt": np.array([e["jt"] for e in el]),
                    "h": h(r), "T": T, "Te": np.array([e["Te"] for e in el]), "M": M, "p": p,
                    "sigma": np.array([e["sigma"] for e in el]), "beta": np.array([e["beta"] for e in el]),
                    "a_cs": np.array([e["a_cs"] for e in el]), "power_density": pd, "T0": T0_loc},
    }


if __name__ == "__main__":
    import time
    t = time.time()
    r = run_disc(ParamsDisc())
    print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != "profile"})
    print("time", round(time.time() - t, 1), "s")

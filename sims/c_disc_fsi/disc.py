"""Generator MHD tip disc (Hall), cu vortex la intrare, în ciclu închis Ar + Cs. Model 1D radial.

Gazul intră pe la raza interioară r_in, supersonic, cu o componentă de rotație u_θ (vortex), și curge
radial spre r_out între doi pereți paraleli. Câmpul magnetic B e axial. Sunt doar 2 electrozi inelari
(la r_in și r_out) și se culege curentul radial (Hall). Curentul azimutal circulă în cerc, scurtcircuitat
de geometrie, deci nu mai trebuie sute de electrozi segmentați.

Fizica inclusă:
- legea lui Ohm generalizată, cu parametrul Hall β (curent radial j_r și azimutal j_θ)
- neechilibru termic: Te din bilanțul energiei electronilor (Joule = pierderi elastice)
- Saha cu două specii (Cs și Ar). Ionizarea Ar e ce limitează Te în realitate
- instabilitatea Velikhov: dacă Cs nu e ionizat aproape complet (FSI), β efectiv e limitat la beta_crit
- forța Lorentz în ecuația de impuls radial și azimutal, plus extragerea de energie

Ce lipsește (de ținut minte la concluzii): straturi limită, pierderi la pereți, căderi de tensiune la
electrozi, radiație, efecte 2D/3D, șocuri.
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
Q_AR, Q_CS = 1e-20, 3e-18             # m², PRESUPUNERE (minim Ramsauer pentru Ar; Cs ~ Frost)


def _S(Te, E_eV, g_raport):
    return g_raport * (2 * np.pi * M_E * K_B * Te / H**2) ** 1.5 * np.exp(-E_eV * E / (K_B * Te))


def plasma(T, Te, p, x_cs):
    """n_e, frecvența de coliziuni, fracțiile ionizate (Cs, Ar). Saha cu două specii la Te."""
    n = p / (K_B * T)
    n_cs, n_ar = x_cs * n, (1 - x_cs) * n
    S_cs, S_ar = _S(Te, E_CS, 1.0), _S(Te, E_AR, 11.0)
    f = lambda ne: ne - n_cs * S_cs / (S_cs + ne) - n_ar * S_ar / (S_ar + ne)
    ne = brentq(f, 1e-30, n_cs + n_ar)
    a_cs, a_ar = S_cs / (S_cs + ne), S_ar / (S_ar + ne)
    v = np.sqrt(8 * K_B * Te / (np.pi * M_E))
    T_eV = K_B * Te / E
    lnL = max(2.0, 23.0 - np.log(np.sqrt(ne * 1e-6) * T_eV**-1.5))
    nu = (n_ar * (1 - a_ar) * Q_AR + n_cs * (1 - a_cs) * Q_CS) * v + 2.91e-12 * ne * lnL * T_eV**-1.5
    return ne, nu, a_cs, a_ar


@dataclass
class ParamDisc:
    T0: float = 2000.0       # K, temperatura de stagnare la intrare
    p0: float = 5e5          # Pa, presiunea de stagnare la intrare
    M_in: float = 2.0        # Mach la intrare (pe viteza totală)
    swirl: float = 0.5       # u_θ / u_r la intrare (vortexul)
    B: float = 6.0           # T
    k: float = 0.6           # factor de încărcare pe câmpul Hall
    x_cs: float = 1e-4       # fracția molară de Cs
    r_in: float = 0.5        # m
    r_out: float = 2.0       # m
    h_in: float = 0.10       # m, înălțimea canalului la intrare
    h_exp: float = -0.3      # h(r) = h_in (r/r_in)^h_exp (canal care se îngustează ușor)
    beta_crit: float = 2.0   # β efectiv sub instabilitatea Velikhov
    fsi_prag: float = 0.9    # fracția de Cs ionizată peste care considerăm Velikhov suprimat
    beta_fsi_max: float = float("inf")  # plafon pe β chiar și în FSI (experimental β_eff ≈ 4-8, neuniformități)


def stare_electrica(T, p, ur, ut, P: ParamDisc):
    """Rezolvă Te și curenții local. Întoarce un dicționar cu tot ce trebuie."""
    B, k = P.B, P.k

    def curenti(Te):
        ne, nu, a_cs, a_ar = plasma(T, Te, p, P.x_cs)
        sigma = ne * E**2 / (M_E * nu)
        beta = E * B / (M_E * nu)
        stabil = a_cs >= P.fsi_prag or a_ar > 1e-3
        b = min(beta, P.beta_fsi_max) if stabil else min(beta, P.beta_crit)
        drive = ut * B + b * ur * B
        jr = sigma * (1 - k) * drive / (1 + b**2)
        Er = -k * drive
        jt = -sigma * ur * B + b * jr
        return dict(Te=Te, ne=ne, nu=nu, sigma=sigma, beta=beta, b_eff=b, a_cs=a_cs, a_ar=a_ar,
                    stabil=stabil, jr=jr, jt=jt, Er=Er)

    n_grei = p / (K_B * T)

    def rest(Te):
        c = curenti(Te)
        incalzire = (c["jr"] ** 2 + c["jt"] ** 2) / c["sigma"]
        pierdere = 3 * (M_E / M_AR) * K_B * (Te - T) * c["ne"] * c["nu"]
        return incalzire - pierdere

    # prima rădăcină stabilă deasupra lui T (scanare, apoi brentq)
    grila = np.geomspace(T + 1, 15000, 120)
    vals = [rest(t) for t in grila]
    Te = grila[-1]
    for i in range(len(grila) - 1):
        if vals[i] > 0 >= vals[i + 1]:
            Te = brentq(rest, grila[i], grila[i + 1])
            break
    else:
        if vals[0] <= 0:
            Te = T
    return curenti(Te)


def ruleaza_disc(P: ParamDisc, n_puncte=200):
    T_in = P.T0 / (1 + (G - 1) / 2 * P.M_in**2)
    p_in = P.p0 * (T_in / P.T0) ** (G / (G - 1))
    V = P.M_in * np.sqrt(G * R_AR * T_in)
    ur0 = V / np.sqrt(1 + P.swirl**2)
    ut0 = P.swirl * ur0
    h = lambda r: P.h_in * (r / P.r_in) ** P.h_exp
    dlnA = lambda r: (1 + P.h_exp) / r
    rho_in = p_in / (R_AR * T_in)
    mdot = rho_in * ur0 * 2 * np.pi * P.r_in * h(P.r_in)

    def rhs(r, y):
        ur, ut, T, p = y
        rho = p / (R_AR * T)
        c = stare_electrica(T, p, ur, ut, P)
        jr, jt, Er = c["jr"], c["jt"], c["Er"]
        # sistem liniar în derivatele (ur', ut', T', p')
        # masa:    p'/p - T'/T + ur'/ur = -dlnA
        # impuls r: rho ur ur' + p' = rho ut²/r + jt B
        # impuls θ: ut' = -jr B/(rho ur) - ut/r
        # energie: cp T' + ur ur' + ut ut' = jr Er/(rho ur)
        dut = -jr * P.B / (rho * ur) - ut / r
        A = np.array([[1 / ur, 0.0, -1 / T, 1 / p],
                      [rho * ur, 0.0, 0.0, 1.0],
                      [ur, 0.0, CP, 0.0]])
        b = np.array([-dlnA(r), rho * ut**2 / r + jt * P.B, jr * Er / (rho * ur) - ut * dut])
        A3 = A[:, [0, 2, 3]]
        dur, dT, dp = np.linalg.solve(A3, b)
        return [dur, dut, dT, dp]

    def mach_unu(r, y):
        ur, ut, T, p = y
        return ur / np.sqrt(G * R_AR * T) - 1.02
    mach_unu.terminal = True

    sol = solve_ivp(rhs, (P.r_in, P.r_out), [ur0, ut0, T_in, p_in], method="LSODA",
                    events=mach_unu, max_step=(P.r_out - P.r_in) / n_puncte, rtol=1e-6, atol=1e-9)
    r = sol.t
    ur, ut, T, p = sol.y
    h0 = CP * T + 0.5 * (ur**2 + ut**2)
    T0_loc = h0 / CP
    M = np.sqrt(ur**2 + ut**2) / np.sqrt(G * R_AR * T)
    p0_loc = p * (T0_loc / T) ** (G / (G - 1))
    el = [stare_electrica(T[i], p[i], ur[i], ut[i], P) for i in range(len(r))]
    pd = np.array([-e["jr"] * e["Er"] for e in el])
    P_el = mdot * (h0[0] - h0[-1])
    h0s_out = CP * P.T0 * (p0_loc[-1] / P.p0) ** ((G - 1) / G)
    eta_s = (h0[0] - h0[-1]) / (h0[0] - h0s_out) if h0[0] > h0s_out else np.nan
    return {
        "ok_supersonic": sol.status == 0,
        "r_final": float(r[-1]),
        "mdot": mdot,
        "P_el_MW": P_el / 1e6,
        "EER": (h0[0] - h0[-1]) / h0[0],
        "eta_s": eta_s,
        "T0_out": float(T0_loc[-1]),
        "PR_stagnare": P.p0 / p0_loc[-1],
        "Te_max": max(e["Te"] for e in el),
        "Te_mediu": float(np.mean([e["Te"] for e in el])),
        "fractie_stabila": float(np.mean([e["stabil"] for e in el])),
        "a_cs_min": float(min(e["a_cs"] for e in el)),
        "beta_mediu": float(np.mean([e["beta"] for e in el])),
        "tensiune_V": float(-np.trapezoid([e["Er"] for e in el], r)),
        "profil": {"r": r, "jr": np.array([e["jr"] for e in el]), "jt": np.array([e["jt"] for e in el]),
                   "h": h(r), "T": T, "Te": np.array([e["Te"] for e in el]), "M": M, "p": p,
                   "sigma": np.array([e["sigma"] for e in el]), "beta": np.array([e["beta"] for e in el]),
                   "a_cs": np.array([e["a_cs"] for e in el]), "putere": pd, "T0": T0_loc},
    }


if __name__ == "__main__":
    import time
    t = time.time()
    r = ruleaza_disc(ParamDisc())
    print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != "profil"})
    print("timp", round(time.time() - t, 1), "s")

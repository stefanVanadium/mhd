"""A2: MHD în ciclu închis cu gaz nobil (Ar sau He) + seed de Cs, plasmă în neechilibru.

Gazul nobil e încălzit într-un schimbător (sau de un reactor), deci nu ai ardere în canal, nici ASU, nici zgură.
Ciclul e Brayton închis: compresor răcit intermediar → recuperator → încălzitor (T_max) → canal MHD
(T_max → T_mhd_out) → turbină pe gaz nobil (dacă mai rămâne cădere de presiune) → recuperator
→ căldura rămasă merge la un ciclu cu abur → răcitor → compresor.

Gaz ideal monoatomic, cp constant.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.props import temperatura_electroni, Q_EN, MASA  # noqa: E402

CP = {"Ar": 520.3, "He": 5193.0}  # J/kg K
GAMMA = 5.0 / 3.0


def eta_abur_din_T(T_sus, T_jos=400.0, T0=300.0, f2=0.6):
    """Randamentul ciclului cu abur pe o sursă care se răcește de la T_sus la T_jos.

    PRESUPUNERE: 60% din Carnot-ul pe temperatura medie logaritmică. Dă ~0.43 pentru 2300→400 K
    (coerent cu η_abur = 0.45 din A1) și ~0.32 pentru 1000→400 K.
    """
    if T_sus <= T_jos + 1:
        return 0.0
    T_lm = (T_sus - T_jos) / np.log(T_sus / T_jos)
    return f2 * (1 - T0 / T_lm)


@dataclass
class ParamA2:
    gaz: str = "Ar"
    T_max: float = 2000.0        # K, ieșirea încălzitorului (limita materialului schimbătorului)
    T_mhd_out: float = 1500.0    # K, sub asta nici cu neechilibru nu mai conduce destul
    T1: float = 310.0            # K, intrare compresor
    n_racire: int = 3            # trepte de compresie cu răcire intermediară
    eta_c: float = 0.88          # randament izentropic pe treaptă
    eta_s_mhd: float = 0.75      # PRESUPUNERE, randamentul izentropic al canalului
    eta_t: float = 0.90          # turbina pe gaz nobil de după canal
    eps_rec: float = 0.90        # eficacitatea recuperatorului
    pierderi_p: float = 0.06     # pierderi relative de presiune pe circuit
    eta_invertor: float = 0.98
    eta_incalzitor: float = 0.90  # combustibil → gaz nobil (1.0 dacă sursa e un reactor)
    aux: float = 0.012


def ciclu_a2(PR, P: ParamA2):
    cp = CP[P.gaz]
    e = (GAMMA - 1) / GAMMA
    # compresie cu răcire intermediară
    pr_t = PR ** (1 / P.n_racire)
    T2 = P.T1 + P.T1 * (pr_t**e - 1) / P.eta_c
    w_c = P.n_racire * cp * (T2 - P.T1)
    # destinderea: raportul disponibil după pierderile de presiune
    PR_exp = PR * (1 - P.pierderi_p)
    # canal MHD de la T_max până la T_mhd_out (sau până se termină presiunea)
    T4s_tot = P.T_max * PR_exp**-e
    T_fin_mhd_posibil = P.T_max - P.eta_s_mhd * (P.T_max - T4s_tot)
    T_mhd = max(P.T_mhd_out, T_fin_mhd_posibil)
    w_mhd = cp * (P.T_max - T_mhd)
    # cât raport de presiune a consumat canalul
    T_mhd_s = P.T_max - (P.T_max - T_mhd) / P.eta_s_mhd
    pr_mhd = (P.T_max / T_mhd_s) ** (1 / e)
    pr_rest = max(PR_exp / pr_mhd, 1.0)
    # turbina pe restul raportului
    T4 = T_mhd - P.eta_t * T_mhd * (1 - pr_rest**-e)
    w_t = cp * (T_mhd - T4)
    # recuperator
    T2r = T2 + P.eps_rec * (T4 - T2)
    T5 = T4 - (T2r - T2)
    q_in = cp * (P.T_max - T2r)
    # căldura rămasă (T5 → 400 K) la ciclul cu abur
    q_b = cp * max(T5 - 400.0, 0.0)
    w_b = q_b * eta_abur_din_T(T5)
    net_ciclu = (w_mhd * P.eta_invertor + w_t - w_c + w_b) / q_in
    return {
        "PR": PR, "T2": T2, "T2r": T2r, "T_mhd_out": T_mhd, "T4": T4, "T5": T5,
        "f_mhd": w_mhd * P.eta_invertor / q_in * P.eta_incalzitor,
        "f_turbina": w_t / q_in * P.eta_incalzitor,
        "f_compresor": w_c / q_in * P.eta_incalzitor,
        "f_abur": w_b / q_in * P.eta_incalzitor,
        "eta_ciclu": net_ciclu,
        "eta_net": net_ciclu * P.eta_incalzitor - P.aux,
    }


def optim_a2(P: ParamA2):
    r = minimize_scalar(lambda pr: -ciclu_a2(pr, P)["eta_net"], bounds=(1.5, 40), method="bounded")
    return ciclu_a2(r.x, P)


def neechilibru(P: ParamA2, B, u=None, k=0.8, p=5e5, x_cs=1e-3, beta_max=None):
    """Te, σ, β și fracția ionizată a Cs la intrarea în canal."""
    if u is None:
        u = 0.9 * np.sqrt(GAMMA * 8.314462 / (MASA[P.gaz] / 1000) * P.T_max)  # Mach 0.9
    return temperatura_electroni(P.T_max, p, x_cs, "Cs", Q_EN[P.gaz], u, B, k, MASA[P.gaz],
                                 beta_max=beta_max)


if __name__ == "__main__":
    for T in (1600, 1800, 2000, 2200):
        r = optim_a2(ParamA2(T_max=T))
        print(T, {k: round(v, 3) for k, v in r.items()})
    for B in (2, 4, 6, 8):
        Te, s, b, x = neechilibru(ParamA2(), B)
        Te2, s2, b2, x2 = neechilibru(ParamA2(), B, beta_max=2.0)
        print(f"B={B} ideal: Te={Te:.0f} σ={s:.1f} β={b:.1f} ion={x:.2f} | Velikhov(β≤2): Te={Te2:.0f} σ={s2:.1f} ion={x2:.2f}")

"""A1: MHD deschis pe oxy-fuel (CH4 + O2 pur, seed K) peste un ciclu cu abur.

Termodinamica e la echilibru chimic, cu Cantera (GRI-Mech 3.0), deci disocierea de la 3000 K e inclusă.
Seed-ul (K, ~1% masic) intră doar în conductivitate, nu și în termodinamică.

Schema:
  ASU → O2 → compresor (răcit intermediar) ─┐
  CH4 din conductă (40 bar) ────────────────┴→ cameră de ardere (p_in) → canal MHD (p_in → p_out)
  → cazan recuperator (T_out → T_cos) → ciclu cu abur → condensare H2O → CO2 pur → compresie + stocare
"""
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

import cantera as ct
import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.props import conductivitate, Q_mediu  # noqa: E402

LHV_CH4 = 50.03e6  # J/kg


@dataclass
class ParamA1:
    p_in: float = 8e5            # Pa, presiunea în camera de ardere
    phi: float = 0.97            # bogăția amestecului (ușor sărac, fără CO rămas la ieșire)
    p_out: float = 1.1e5         # Pa, ieșirea canalului (după difuzor), puțin peste atmosferic
    T_out_min: float = 2300.0    # K, sub ~2300 K σ se prăbușește; dacă destinderea ar coborî mai jos, oprim canalul aici
    eta_s_mhd: float = 0.75      # PRESUPUNERE, randament izentropic al canalului (literatura: 0.7-0.8)
    pierdere_ardere: float = 0.02   # fracție din LHV pierdută la pereții camerei de ardere
    pierdere_canal: float = 0.03    # fracție din LHV pierdută la pereții canalului (căldură + radiație)
    recuperare_pereti: float = 0.25  # cât din căldura pereților devine curent (apă de răcire, temperatură joasă)
    eta_invertor: float = 0.98
    T_cos: float = 400.0         # K, temperatura la coș
    eta_abur: float = 0.45       # PRESUPUNERE: ciclu cu abur USC (620°C/300 bar) pe căldură de temperatură înaltă
    asu_kwh_kg: float = 0.20     # kWh/kg O2, ASU criogenic modern (0.16-0.24)
    eta_compresie: float = 0.70  # randament izoterm, compresor O2 răcit intermediar
    co2_kwh_kg: float = 0.11     # kWh/kg CO2, purificare + compresie la 110 bar
    aux: float = 0.012           # fracție din LHV: magnet supraconductor, recuperare seed, pompe
    x_seed_K: float = 0.005      # fracția molară de K în gaz (~1% masic)
    T_O2_pre: float = 300.0      # K, preîncălzirea O2 cu gazele de ieșire (regenerator ceramic, ≤ ~1900 K)


def ruleaza_a1(P: ParamA1):
    g = ct.Solution("gri30.yaml")
    # reactanți: 1 kg amestec CH4/O2 la 300 K
    g.TP = 300.0, P.p_in
    g.set_equivalence_ratio(P.phi, "CH4:1", "O2:1")
    Y_ch4 = g.Y[g.species_index("CH4")]
    Y_o2 = g.Y[g.species_index("O2")]
    lhv = Y_ch4 * LHV_CH4  # J pe kg de amestec
    h_react0 = g.enthalpy_mass
    # preîncălzirea O2: căldura vine din gazele de ieșire, deci o scădem din ce primește cazanul
    o2 = ct.Solution("gri30.yaml")
    o2.TPX = 300.0, P.p_in, "O2:1"
    h300 = o2.enthalpy_mass
    o2.TPX = P.T_O2_pre, P.p_in, "O2:1"
    q_pre = Y_o2 * (o2.enthalpy_mass - h300)
    h_react = h_react0 + q_pre
    # ardere adiabatică minus pierderea la pereți
    g.HP = h_react - P.pierdere_ardere * lhv, P.p_in
    g.equilibrate("HP")
    T_in, h_in, s_in = g.T, g.enthalpy_mass, g.entropy_mass
    X_in = {s: g.X[i] for i, s in enumerate(g.species_names) if g.X[i] > 1e-3}

    def T_dupa_canal(p_out):
        g.SP = s_in, p_out
        g.equilibrate("SP")
        h_s = g.enthalpy_mass
        h_out = h_in - P.eta_s_mhd * (h_in - h_s) - P.pierdere_canal * lhv
        g.HP = h_out, p_out
        g.equilibrate("HP")
        return g.T, h_out

    # destindem până la p_out; dacă temperatura ar coborî sub T_out_min, oprim canalul mai devreme
    p_out = P.p_out
    T_out, h_out = T_dupa_canal(p_out)
    if T_out < P.T_out_min:
        p_out = brentq(lambda p: T_dupa_canal(p)[0] - P.T_out_min, p_out, P.p_in * 0.999)
        T_out, h_out = T_dupa_canal(p_out)
    X_out = {s: g.X[i] for i, s in enumerate(g.species_names) if g.X[i] > 1e-3}
    # lucrul din canal: căderea de entalpie fără pierderea la pereți
    w_mhd = (h_in - h_out - P.pierdere_canal * lhv) * P.eta_invertor
    # căldura de la T_out la coș (echilibru → compoziție înghețată la temperatură joasă)
    g.TP = P.T_cos, p_out
    g.equilibrate("TP")
    h_cos = g.enthalpy_mass
    q_abur = h_out - h_cos - q_pre
    w_abur = q_abur * P.eta_abur
    w_pereti = (P.pierdere_canal + P.pierdere_ardere) * lhv * P.recuperare_pereti
    # consumatori proprii
    w_asu = Y_o2 * P.asu_kwh_kg * 3.6e6
    R_o2 = 8.314462 / 0.032
    w_comp_o2 = Y_o2 * R_o2 * 300 * np.log(P.p_in / 1.2e5) / P.eta_compresie
    Y_co2 = Y_ch4 * 44.01 / 16.04
    w_co2 = Y_co2 * P.co2_kwh_kg * 3.6e6
    w_aux = P.aux * lhv
    brut = w_mhd + w_abur + w_pereti
    net = brut - w_asu - w_comp_o2 - w_co2 - w_aux
    # conductivitate la intrare și ieșire (seed K)
    sig_in = conductivitate(T_in, P.p_in, P.x_seed_K, "K", Q_mediu(X_in))[0]
    sig_out = conductivitate(T_out, p_out, P.x_seed_K, "K", Q_mediu(X_out))[0]
    return {
        "T_in": T_in, "p_in_bar": P.p_in / 1e5, "p_out_bar": p_out / 1e5, "T_out": T_out,
        "sigma_in": sig_in, "sigma_out": sig_out,
        "f_mhd": w_mhd / lhv, "f_abur": (w_abur + w_pereti) / lhv,
        "f_asu": w_asu / lhv, "f_comp_o2": w_comp_o2 / lhv, "f_co2": w_co2 / lhv, "f_aux": w_aux / lhv,
        "eta_brut": brut / lhv, "eta_net": net / lhv,
    }


if __name__ == "__main__":
    r = ruleaza_a1(ParamA1())
    for k, v in r.items():
        print(f"{k:12s} {v:.4g}" if isinstance(v, float) else f"{k:12s} {v}")

"""Ramura A: MHD ca etaj de sus. Rulează A1 + A2 + economia și scrie results/.

uv run python sims/a_topping/run.py
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AICI = Path(__file__).resolve().parent
sys.path.insert(0, str(AICI))
sys.path.insert(0, str(AICI.parents[1]))
from a1_oxyfuel import ParamA1, ruleaza_a1  # noqa: E402
from a2_inchis import ParamA2, optim_a2, neechilibru  # noqa: E402
from common.props import conductivitate, Q_EN  # noqa: E402
from common.economie import Piata, lcoe, capex_maxim  # noqa: E402

OUT = AICI / "results"
OUT.mkdir(exist_ok=True)

# Referințe 2026 (PRESUPUNERI, surse publice de ordin de mărime: IEA, NETL, Siemens/GE clasa H)
REF = {
    "CCGT clasa H": {"eta": 0.62, "capex": 1000.0, "captura": 0.0},
    "CCGT + captură post-ardere": {"eta": 0.54, "capex": 1900.0, "captura": 0.90},
}

rez = {}

# ---------- A1: baleiaj presiune × preîncălzire O2 ----------
presiuni = [5, 10, 20, 40, 80, 150, 300]
preinc = [300, 1200, 1800]
a1 = {pre: [ruleaza_a1(ParamA1(p_in=p * 1e5, T_O2_pre=pre)) for p in presiuni] for pre in preinc}
rez["A1"] = {str(pre): v for pre, v in a1.items()}
a1_best = max((r for v in a1.values() for r in v), key=lambda r: r["eta_net"])

# ce randament ar trebui să aibă ciclul de jos ca A1 să egaleze referințele
def eta_jos_necesar(r, tinta, eta_abur=0.45):
    q_jos = r["f_abur"] / eta_abur
    taxe = r["f_asu"] + r["f_comp_o2"] + r["f_co2"] + r["f_aux"]
    return (tinta + taxe - r["f_mhd"]) / q_jos

r_ref = a1[1800][presiuni.index(40)]
rez["A1_eta_jos_necesar"] = {k: eta_jos_necesar(r_ref, v["eta"]) for k, v in REF.items()}

# ---------- A2: randament vs T_max, Ar și He, încălzitor cu combustibil vs reactor ----------
T_max = np.arange(1500, 2601, 100)
a2 = {}
for gaz in ("Ar", "He"):
    for sursa, eta_h in (("ardere", 0.90), ("reactor", 1.0)):
        a2[f"{gaz}/{sursa}"] = [optim_a2(ParamA2(gaz=gaz, T_max=float(T), eta_incalzitor=eta_h)) for T in T_max]
rez["A2"] = {k: [{kk: float(vv) for kk, vv in r.items()} for r in v] for k, v in a2.items()}

# neechilibru la intrarea canalului A2 (Ar, 2000 K)
ne = []
for p_bar in (1, 5):
    for B in (2, 4, 6, 8):
        Te, s, b, x = neechilibru(ParamA2(), B, p=p_bar * 1e5)
        Te2, s2, b2, x2 = neechilibru(ParamA2(), B, p=p_bar * 1e5, beta_max=2.0)
        ne.append({"p_bar": p_bar, "B": B, "Te": Te, "sigma": s, "beta": b, "ionizare_Cs": x,
                   "Te_velikhov": Te2, "sigma_velikhov": s2})
rez["A2_neechilibru"] = ne

# ---------- economie ----------
piata = Piata()
lc_ref = {k: lcoe(v["eta"], v["capex"], piata, captura=v["captura"]) for k, v in REF.items()}
rez["LCOE_referinte"] = lc_ref

def cost_electrozi(f_mhd, eta_net, ore_viata, cost_kw=50.0):
    """€/MWh net din înlocuirea electrozilor. PRESUPUNERE: 50 €/kW_MHD pe o înlocuire."""
    return cost_kw * 1000 / ore_viata * (f_mhd / eta_net)

ore = [100, 300, 1000, 3000, 8000, 30000]
a2_best = a2["Ar/ardere"][list(T_max).index(2000)]
variante = {
    "A1 (40 bar, O2 la 1800 K, captură 95%)": (r_ref, 0.95),
    "A2 Ar 2000 K, încălzitor pe gaz": (a2_best, 0.0),
}
econ = {}
for nume, (r, capt) in variante.items():
    econ[nume] = {
        "eta_net": r["eta_net"],
        "capex_maxim_vs": {k: capex_maxim(r["eta_net"], piata, lc_ref[k]["total"], captura=capt,
                                          cost_electrozi_mwh=cost_electrozi(r["f_mhd"], r["eta_net"], 8000))
                           for k in REF},
        "lcoe_la_capex_2000": {h: lcoe(r["eta_net"], 2000.0, piata, captura=capt,
                                       cost_electrozi_mwh=cost_electrozi(r["f_mhd"], r["eta_net"], h))["total"]
                               for h in ore},
    }
rez["economie"] = econ

# ---------- grafice ----------
fig, ax = plt.subplots(2, 2, figsize=(13, 10))

# 1) conductivitatea
T = np.linspace(1800, 3400, 200)
for p in (1e5, 10e5):
    s = [conductivitate(t, p, 0.005, "K", 2.5e-19)[0] for t in T]
    ax[0, 0].semilogy(T, s, label=f"ardere + 1% K, {p/1e5:.0f} bar")
s = [conductivitate(t, 5e5, 1e-3, "Cs", Q_EN["Ar"])[0] for t in T]
ax[0, 0].semilogy(T, s, "--", label="Ar + 0.1% Cs, 5 bar, echilibru")
ax[0, 0].axhline(10, color="grey", lw=0.8)
ax[0, 0].text(1820, 11, "~10 S/m: pragul practic pentru MHD", fontsize=8)
ax[0, 0].set(xlabel="T gaz (K)", ylabel="σ (S/m)", title="Conductivitatea gazului însămânțat")
ax[0, 0].legend(fontsize=8)

# 2) A1
for pre, v in a1.items():
    ax[0, 1].plot(presiuni, [r["eta_net"] * 100 for r in v], "o-", label=f"A1, O2 preîncălzit la {pre} K")
for k, v in REF.items():
    ax[0, 1].axhline(v["eta"] * 100, ls=":", color="k" if v["captura"] == 0 else "r", label=k)
ax[0, 1].set_xscale("log")
ax[0, 1].set(xlabel="presiunea în camera de ardere (bar)", ylabel="η net (% LHV)",
             title="A1: oxy-fuel MHD + abur, captura CO2 inclusă")
ax[0, 1].legend(fontsize=8)

# 3) A2
for k, v in a2.items():
    ax[1, 0].plot(T_max, [r["eta_net"] * 100 for r in v], "o-", label=k)
for k, v in REF.items():
    ax[1, 0].axhline(v["eta"] * 100, ls=":", color="k" if v["captura"] == 0 else "r", label=k)
ax[1, 0].set(xlabel="T_max a gazului nobil (K)", ylabel="η net (% LHV)",
             title="A2: ciclu închis MHD + turbină + recuperator")
ax[1, 0].legend(fontsize=8)

# 4) electrozi
for nume, e in econ.items():
    ax[1, 1].semilogx(ore, [e["lcoe_la_capex_2000"][h] for h in ore], "o-", label=f"{nume}, CAPEX 2000 €/kW")
for k, v in lc_ref.items():
    ax[1, 1].axhline(v["total"], ls=":", color="k" if "captură" not in k else "r", label=f"{k}: {v['total']:.0f} €/MWh")
ax[1, 1].set(xlabel="durata de viață a electrozilor (ore)", ylabel="LCOE (€/MWh)",
             title="Cât trebuie să țină electrozii", ylim=(80, 250))
ax[1, 1].legend(fontsize=7)

fig.tight_layout()
fig.savefig(OUT / "a_topping.png", dpi=130)

def curat(o):
    if isinstance(o, dict):
        return {str(k): curat(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [curat(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return float(o)
    return o

(OUT / "a_topping.json").write_text(json.dumps(curat(rez), indent=1, ensure_ascii=False))

# ---------- tabel text ----------
print("A1 (oxy-fuel, η net %, captură inclusă):")
print("  p_in bar  " + "  ".join(f"{p:>6}" for p in presiuni))
for pre, v in a1.items():
    print(f"  O2 {pre:>4} K " + "  ".join(f"{r['eta_net']*100:6.1f}" for r in v))
print(f"  cel mai bun: {a1_best['eta_net']*100:.1f}% la {a1_best['p_in_bar']:.0f} bar, T_in {a1_best['T_in']:.0f} K, "
      f"T_out {a1_best['T_out']:.0f} K, MHD {a1_best['f_mhd']*100:.1f}% din LHV")
print("  ciclu de jos necesar ca A1 (40 bar, O2 1800 K) să egaleze:",
      {k: f"{v*100:.0f}%" for k, v in rez["A1_eta_jos_necesar"].items()})
print("\nA2 (η net %):")
print("  T_max K   " + "  ".join(f"{t:>6}" for t in T_max))
for k, v in a2.items():
    print(f"  {k:12s}" + "  ".join(f"{r['eta_net']*100:6.1f}" for r in v))
print("\nA2 neechilibru (Ar + 0.1% Cs, 2000 K, Mach 0.9, k = 0.8):")
for n in ne:
    print(f"  p={n['p_bar']} bar B={n['B']} T: Te={n['Te']:.0f} K σ={n['sigma']:.0f} S/m β={n['beta']:.1f} "
          f"Cs ionizat {n['ionizare_Cs']*100:.0f}% | cu β≤2: Te={n['Te_velikhov']:.0f} K σ={n['sigma_velikhov']:.0f}")
print("\nLCOE referințe (€/MWh):", {k: round(v["total"], 1) for k, v in lc_ref.items()})
for nume, e in econ.items():
    print(f"{nume}: η {e['eta_net']*100:.1f}%  CAPEX maxim (electrozi 8000 h):",
          {k: f"{v:.0f} €/kW" for k, v in e["capex_maxim_vs"].items()})
    print("   LCOE la CAPEX 2000 €/kW, după durata electrozilor:",
          {h: round(v, 0) for h, v in e["lcoe_la_capex_2000"].items()})

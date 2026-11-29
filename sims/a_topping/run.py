"""Branch A: MHD as a topping stage. Runs A1 + A2 + the economics and writes results/.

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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
from a1_oxyfuel import ParamsA1, run_a1  # noqa: E402
from a2_closed import ParamsA2, optimize_a2, nonequilibrium  # noqa: E402
from common.props import conductivity, Q_EN  # noqa: E402
from common.economics import Market, lcoe, max_capex  # noqa: E402

OUT = HERE / "results"
OUT.mkdir(exist_ok=True)

# 2026 references (ASSUMPTIONS, public order-of-magnitude sources: IEA, NETL, Siemens/GE H-class)
REF = {
    "CCGT H-class": {"eta": 0.62, "capex": 1000.0, "capture": 0.0},
    "CCGT + post-combustion capture": {"eta": 0.54, "capex": 1900.0, "capture": 0.90},
}

res = {}

# ---------- A1: pressure sweep × O2 preheat ----------
pressures = [5, 10, 20, 40, 80, 150, 300]
preheat = [300, 1200, 1800]
a1 = {pre: [run_a1(ParamsA1(p_in=p * 1e5, T_o2_preheat=pre)) for p in pressures] for pre in preheat}
res["A1"] = {str(pre): v for pre, v in a1.items()}
a1_best = max((r for v in a1.values() for r in v), key=lambda r: r["eta_net"])

# what efficiency the bottoming cycle would need for A1 to match the references
def bottom_eta_needed(r, target, eta_steam=0.45):
    q_bottom = r["f_steam"] / eta_steam
    taxes = r["f_asu"] + r["f_comp_o2"] + r["f_co2"] + r["f_aux"]
    return (target + taxes - r["f_mhd"]) / q_bottom

r_ref = a1[1800][pressures.index(40)]
res["A1_bottom_eta_needed"] = {k: bottom_eta_needed(r_ref, v["eta"]) for k, v in REF.items()}

# ---------- A2: efficiency vs T_max, Ar and He, fuel-fired heater vs reactor ----------
T_max = np.arange(1500, 2601, 100)
a2 = {}
for gas in ("Ar", "He"):
    for source, eta_h in (("fired", 0.90), ("reactor", 1.0)):
        a2[f"{gas}/{source}"] = [optimize_a2(ParamsA2(gas=gas, T_max=float(T), eta_heater=eta_h)) for T in T_max]
res["A2"] = {k: [{kk: float(vv) for kk, vv in r.items()} for r in v] for k, v in a2.items()}

# nonequilibrium at the A2 channel inlet (Ar, 2000 K)
ne = []
for p_bar in (1, 5):
    for B in (2, 4, 6, 8):
        Te, s, b, x = nonequilibrium(ParamsA2(), B, p=p_bar * 1e5)
        Te2, s2, b2, x2 = nonequilibrium(ParamsA2(), B, p=p_bar * 1e5, beta_max=2.0)
        ne.append({"p_bar": p_bar, "B": B, "Te": Te, "sigma": s, "beta": b, "cs_ionization": x,
                   "Te_velikhov": Te2, "sigma_velikhov": s2})
res["A2_nonequilibrium"] = ne

# ---------- economics ----------
market = Market()
lc_ref = {k: lcoe(v["eta"], v["capex"], market, capture=v["capture"]) for k, v in REF.items()}
res["LCOE_references"] = lc_ref

def electrode_cost(f_mhd, eta_net, life_hours, cost_kw=50.0):
    """€/MWh net from replacing the electrodes. ASSUMPTION: 50 €/kW_MHD per replacement."""
    return cost_kw * 1000 / life_hours * (f_mhd / eta_net)

hours = [100, 300, 1000, 3000, 8000, 30000]
a2_best = a2["Ar/fired"][list(T_max).index(2000)]
variants = {
    "A1 (40 bar, O2 at 1800 K, 95% capture)": (r_ref, 0.95),
    "A2 Ar 2000 K, gas-fired heater": (a2_best, 0.0),
}
econ = {}
for name, (r, capt) in variants.items():
    econ[name] = {
        "eta_net": r["eta_net"],
        "max_capex_vs": {k: max_capex(r["eta_net"], market, lc_ref[k]["total"], capture=capt,
                                      electrode_cost_mwh=electrode_cost(r["f_mhd"], r["eta_net"], 8000))
                         for k in REF},
        "lcoe_at_capex_2000": {h: lcoe(r["eta_net"], 2000.0, market, capture=capt,
                                       electrode_cost_mwh=electrode_cost(r["f_mhd"], r["eta_net"], h))["total"]
                               for h in hours},
    }
res["economics"] = econ

# ---------- plots ----------
fig, ax = plt.subplots(2, 2, figsize=(13, 10))

# 1) conductivity
T = np.linspace(1800, 3400, 200)
for p in (1e5, 10e5):
    s = [conductivity(t, p, 0.005, "K", 2.5e-19)[0] for t in T]
    ax[0, 0].semilogy(T, s, label=f"combustion + 1% K, {p/1e5:.0f} bar")
s = [conductivity(t, 5e5, 1e-3, "Cs", Q_EN["Ar"])[0] for t in T]
ax[0, 0].semilogy(T, s, "--", label="Ar + 0.1% Cs, 5 bar, equilibrium")
ax[0, 0].axhline(10, color="grey", lw=0.8)
ax[0, 0].text(1820, 11, "~10 S/m: practical threshold for MHD", fontsize=8)
ax[0, 0].set(xlabel="gas T (K)", ylabel="σ (S/m)", title="Conductivity of the seeded gas")
ax[0, 0].legend(fontsize=8)

# 2) A1
for pre, v in a1.items():
    ax[0, 1].plot(pressures, [r["eta_net"] * 100 for r in v], "o-", label=f"A1, O2 preheated to {pre} K")
for k, v in REF.items():
    ax[0, 1].axhline(v["eta"] * 100, ls=":", color="k" if v["capture"] == 0 else "r", label=k)
ax[0, 1].set_xscale("log")
ax[0, 1].set(xlabel="combustor pressure (bar)", ylabel="net η (% LHV)",
             title="A1: oxy-fuel MHD + steam, CO2 capture included")
ax[0, 1].legend(fontsize=8)

# 3) A2
for k, v in a2.items():
    ax[1, 0].plot(T_max, [r["eta_net"] * 100 for r in v], "o-", label=k)
for k, v in REF.items():
    ax[1, 0].axhline(v["eta"] * 100, ls=":", color="k" if v["capture"] == 0 else "r", label=k)
ax[1, 0].set(xlabel="noble-gas T_max (K)", ylabel="net η (% LHV)",
             title="A2: closed-cycle MHD + turbine + recuperator")
ax[1, 0].legend(fontsize=8)

# 4) electrodes
for name, e in econ.items():
    ax[1, 1].semilogx(hours, [e["lcoe_at_capex_2000"][h] for h in hours], "o-", label=f"{name}, CAPEX 2000 €/kW")
for k, v in lc_ref.items():
    ax[1, 1].axhline(v["total"], ls=":", color="k" if "capture" not in k else "r", label=f"{k}: {v['total']:.0f} €/MWh")
ax[1, 1].set(xlabel="electrode lifetime (hours)", ylabel="LCOE (€/MWh)",
             title="How long the electrodes have to last", ylim=(80, 250))
ax[1, 1].legend(fontsize=7)

fig.tight_layout()
fig.savefig(OUT / "a_topping.png", dpi=130)

def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return float(o)
    return o

(OUT / "a_topping.json").write_text(json.dumps(clean(res), indent=1, ensure_ascii=False))

# ---------- text table ----------
print("A1 (oxy-fuel, net η %, capture included):")
print("  p_in bar  " + "  ".join(f"{p:>6}" for p in pressures))
for pre, v in a1.items():
    print(f"  O2 {pre:>4} K " + "  ".join(f"{r['eta_net']*100:6.1f}" for r in v))
print(f"  best: {a1_best['eta_net']*100:.1f}% at {a1_best['p_in_bar']:.0f} bar, T_in {a1_best['T_in']:.0f} K, "
      f"T_out {a1_best['T_out']:.0f} K, MHD {a1_best['f_mhd']*100:.1f}% of LHV")
print("  bottoming cycle needed for A1 (40 bar, O2 1800 K) to match:",
      {k: f"{v*100:.0f}%" for k, v in res["A1_bottom_eta_needed"].items()})
print("\nA2 (net η %):")
print("  T_max K   " + "  ".join(f"{t:>6}" for t in T_max))
for k, v in a2.items():
    print(f"  {k:12s}" + "  ".join(f"{r['eta_net']*100:6.1f}" for r in v))
print("\nA2 nonequilibrium (Ar + 0.1% Cs, 2000 K, Mach 0.9, k = 0.8):")
for n in ne:
    print(f"  p={n['p_bar']} bar B={n['B']} T: Te={n['Te']:.0f} K σ={n['sigma']:.0f} S/m β={n['beta']:.1f} "
          f"Cs ionized {n['cs_ionization']*100:.0f}% | with β≤2: Te={n['Te_velikhov']:.0f} K σ={n['sigma_velikhov']:.0f}")
print("\nLCOE references (€/MWh):", {k: round(v["total"], 1) for k, v in lc_ref.items()})
for name, e in econ.items():
    print(f"{name}: η {e['eta_net']*100:.1f}%  max CAPEX (electrodes 8000 h):",
          {k: f"{v:.0f} €/kW" for k, v in e["max_capex_vs"].items()})
    print("   LCOE at CAPEX 2000 €/kW, by electrode lifetime:",
          {h: round(v, 0) for h, v in e["lcoe_at_capex_2000"].items()})

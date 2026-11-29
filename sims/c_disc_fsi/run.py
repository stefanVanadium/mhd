"""sim03: generator MHD disc cu vortex, regim FSI (Full Seed Ionization), apoi înapoi în ciclul A2.

uv run python sims/c_disc_fsi/run.py
"""
import itertools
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
sys.path.insert(0, str(AICI.parents[0] / "a_topping"))
from disc import ParamDisc, ruleaza_disc  # noqa: E402
from a2_inchis import ParamA2, optim_a2  # noqa: E402

OUT = AICI / "results"
OUT.mkdir(exist_ok=True)


Bs = [1.5, 2.0, 3.0, 4.0]
ks = [0.05, 0.1, 0.15, 0.2, 0.3]
xs = [1e-5, 1e-4]
harta = []
for B, k, x in itertools.product(Bs, ks, xs):
    r = ruleaza_disc(ParamDisc(B=B, k=k, x_cs=x), n_puncte=60)
    r.pop("profil")
    harta.append({"B": B, "k": k, "x_cs": x, **{kk: float(v) for kk, v in r.items()}})
    print(f"B={B} k={k} x_Cs={x:.0e} {'ok  ' if r['ok_supersonic'] else 'șoc@%.2fm' % r['r_final']} "
          f"EER={r['EER']:.3f} η_s={r['eta_s']:.2f} Te={r['Te_mediu']:.0f} K stabil={r['fractie_stabila']:.2f}")

cel_mai_bun = max(harta, key=lambda h: h["EER"] * h["eta_s"])
Pbest = ParamDisc(B=cel_mai_bun["B"], k=cel_mai_bun["k"], x_cs=cel_mai_bun["x_cs"])
best = ruleaza_disc(Pbest, n_puncte=200)
prof = best.pop("profil")

# efectul vortexului: același caz, swirl 0 / 0.5 / 1.0
vortex = {}
for s in (0.0, 0.5, 1.0):
    r = ruleaza_disc(replace(Pbest, swirl=s), n_puncte=60)
    vortex[s] = {"EER": float(r["EER"]), "eta_s": float(r["eta_s"]), "r_final": float(r["r_final"])}

# Scenarii realiste: β efectiv plafonat și în FSI. Experimentele cu disc (Tokyo Tech) au avut β_eff ≈ 4-8,
# EER ≈ 0.2-0.3 și η_s ≈ 0.6. Plafonul β = 5 le reproduce, deci el e „scenariul experimental”.
scenarii = {}
for nume, cap in (("ideal 1D", float("inf")), ("β ≤ 8", 8.0), ("β ≤ 5 (≈ experimente)", 5.0)):
    cand = []
    for B, k, x in itertools.product([2.0, 3.0, 4.0], [0.05, 0.1, 0.2, 0.3], xs):
        r = ruleaza_disc(ParamDisc(B=B, k=k, x_cs=x, beta_fsi_max=cap), n_puncte=50)
        r.pop("profil")
        cand.append(({"B": B, "k": k, "x_cs": x}, r))
    p, r = max(cand, key=lambda c: c[1]["EER"] * c[1]["eta_s"])
    scenarii[nume] = {"param": p, "EER": float(r["EER"]), "eta_s": float(r["eta_s"]),
                      "T0_out": float(r["T0_out"]), "Te_mediu": float(r["Te_mediu"])}

# înapoi în ciclul A2 (T_max 2000 K): (a) discul face toată destinderea până la T0_out, restul turbina;
# (b) discul lucrează doar pe partea fierbinte (2000 → 1500 K), unde turbinele nu au acces, apoi turbina.
a2 = {}
for nume, s in scenarii.items():
    for arh, T_out in (("disc tot", s["T0_out"]), ("disc 2000→1500 + turbină", max(1500.0, s["T0_out"]))):
        r = optim_a2(ParamA2(T_max=2000.0, T_mhd_out=T_out, eta_s_mhd=s["eta_s"], eta_incalzitor=1.0))
        a2[f"{nume} | {arh}"] = {k: float(v) for k, v in r.items()} | {"eta_s_mhd": s["eta_s"]}
a2_fara_mhd = optim_a2(ParamA2(T_max=1250.0, T_mhd_out=1250.0, eta_incalzitor=1.0))["eta_net"]

# ---------- grafice ----------
fig, ax = plt.subplots(2, 2, figsize=(13, 10))
for x, ls in zip(xs, ("-", "--")):
    for B in Bs:
        sel = [h for h in harta if h["B"] == B and h["x_cs"] == x]
        ax[0, 0].plot([h["k"] for h in sel], [h["EER"] * 100 for h in sel], ls, marker="o",
                      label=f"B={B} T, x_Cs={x:.0e}")
ax[0, 0].set(xlabel="factor de încărcare Hall k", ylabel="EER (% din entalpia de intrare)",
             title="Cât extrage discul (1D ideal)")
ax[0, 0].legend(fontsize=7)

for x, ls in zip(xs, ("-", "--")):
    for B in Bs:
        sel = [h for h in harta if h["B"] == B and h["x_cs"] == x]
        ax[0, 1].plot([h["k"] for h in sel], [h["eta_s"] * 100 for h in sel], ls, marker="o")
ax[0, 1].set(xlabel="factor de încărcare Hall k", ylabel="η izentropic (%)", title="Cât de curat extrage")

r = prof["r"]
ax[1, 0].plot(r, prof["T"], label="T gaz")
ax[1, 0].plot(r, prof["Te"], label="T electroni")
ax[1, 0].plot(r, prof["T0"], label="T stagnare")
ax2 = ax[1, 0].twinx()
ax2.plot(r, prof["a_cs"] * 100, "k:", label="Cs ionizat (%)")
ax2.set_ylim(0, 105)
ax[1, 0].set(xlabel="raza (m)", ylabel="K",
             title=f"Profil, cel mai bun caz: B={Pbest.B} T, k={Pbest.k}, x_Cs={Pbest.x_cs:.0e}")
ax[1, 0].legend(fontsize=8, loc="upper right")
ax2.legend(fontsize=8, loc="center right")

ax[1, 1].plot(r, prof["putere"] / 1e6, label="densitate de putere (MW/m³)")
ax[1, 1].plot(r, prof["M"] * 10, label="Mach × 10")
ax[1, 1].plot(r, prof["beta"], label="β (Hall)")
ax[1, 1].set(xlabel="raza (m)", title="Putere, Mach, β de-a lungul razei")
ax[1, 1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "disc_fsi.png", dpi=130)

rez = {"harta": harta, "cel_mai_bun": {k: (float(v) if not isinstance(v, bool) else v) for k, v in best.items()},
       "param_cel_mai_bun": {"B": Pbest.B, "k": Pbest.k, "x_cs": Pbest.x_cs},
       "vortex": vortex, "scenarii": scenarii, "A2_cu_disc_reactor": a2, "A2_fara_mhd_1250K": a2_fara_mhd}
(OUT / "disc_fsi.json").write_text(json.dumps(rez, indent=1, ensure_ascii=False))

print("\ncel mai bun:", rez["param_cel_mai_bun"],
      {k: round(v, 3) if isinstance(v, float) else v for k, v in rez["cel_mai_bun"].items()})
print("vortex (swirl → EER, η_s):", {s: (round(v["EER"], 3), round(v["eta_s"], 2)) for s, v in vortex.items()})
for k, v in scenarii.items():
    print(f"scenariu {k}: {v['param']} EER={v['EER']:.3f} η_s={v['eta_s']:.2f} T0_out={v['T0_out']:.0f} K Te={v['Te_mediu']:.0f} K")
for k, v in a2.items():
    print(f"A2 reactor 2000 K, {k}: η net {v['eta_net']*100:.1f}%  (η_s {v['eta_s_mhd']:.2f}, PR {v['PR']:.1f})")
print(f"referință fără MHD (turbină, T_max 1250 K, reactor): {a2_fara_mhd*100:.1f}%")

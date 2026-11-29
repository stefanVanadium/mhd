"""sim03: vortex disc MHD generator in the FSI (Full Seed Ionization) regime, then back into the A2 cycle.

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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0] / "a_topping"))
from disc import ParamsDisc, run_disc  # noqa: E402
from a2_closed import ParamsA2, optimize_a2  # noqa: E402

OUT = HERE / "results"
OUT.mkdir(exist_ok=True)


Bs = [1.5, 2.0, 3.0, 4.0]
ks = [0.05, 0.1, 0.15, 0.2, 0.3]
xs = [1e-5, 1e-4]
sweep = []
for B, k, x in itertools.product(Bs, ks, xs):
    r = run_disc(ParamsDisc(B=B, k=k, x_cs=x), n_points=60)
    r.pop("profile")
    sweep.append({"B": B, "k": k, "x_cs": x, **{kk: float(v) for kk, v in r.items()}})
    print(f"B={B} k={k} x_Cs={x:.0e} {'ok  ' if r['stayed_supersonic'] else 'shock@%.2fm' % r['r_end']} "
          f"EER={r['EER']:.3f} η_s={r['eta_s']:.2f} Te={r['Te_mean']:.0f} K stable={r['stable_fraction']:.2f}")

best_case = max(sweep, key=lambda h: h["EER"] * h["eta_s"])
Pbest = ParamsDisc(B=best_case["B"], k=best_case["k"], x_cs=best_case["x_cs"])
best = run_disc(Pbest, n_points=200)
prof = best.pop("profile")

# effect of the vortex: the same case, swirl 0 / 0.5 / 1.0
vortex = {}
for s in (0.0, 0.5, 1.0):
    r = run_disc(replace(Pbest, swirl=s), n_points=60)
    vortex[s] = {"EER": float(r["EER"]), "eta_s": float(r["eta_s"]), "r_end": float(r["r_end"])}

# Realistic scenarios: effective β capped even in FSI. The disc experiments (Tokyo Tech) had β_eff ≈ 4-8,
# EER ≈ 0.2-0.3 and η_s ≈ 0.6. A cap of β = 5 reproduces them, so it is the "experimental scenario".
scenarios = {}
for name, cap in (("ideal 1D", float("inf")), ("β ≤ 8", 8.0), ("β ≤ 5 (≈ experiments)", 5.0)):
    cand = []
    for B, k, x in itertools.product([2.0, 3.0, 4.0], [0.05, 0.1, 0.2, 0.3], xs):
        r = run_disc(ParamsDisc(B=B, k=k, x_cs=x, beta_fsi_max=cap), n_points=50)
        r.pop("profile")
        cand.append(({"B": B, "k": k, "x_cs": x}, r))
    p, r = max(cand, key=lambda c: c[1]["EER"] * c[1]["eta_s"])
    scenarios[name] = {"param": p, "EER": float(r["EER"]), "eta_s": float(r["eta_s"]),
                       "T0_out": float(r["T0_out"]), "Te_mean": float(r["Te_mean"])}

# back into the A2 cycle (T_max 2000 K): (a) the disc does the whole expansion down to T0_out, the turbine the rest;
# (b) the disc works only on the hot part (2000 → 1500 K), where turbines cannot go, then the turbine.
a2 = {}
for name, s in scenarios.items():
    for arch, T_out in (("disc only", s["T0_out"]), ("disc 2000→1500 K + turbine", max(1500.0, s["T0_out"]))):
        r = optimize_a2(ParamsA2(T_max=2000.0, T_mhd_out=T_out, eta_s_mhd=s["eta_s"], eta_heater=1.0))
        a2[f"{name} | {arch}"] = {k: float(v) for k, v in r.items()} | {"eta_s_mhd": s["eta_s"]}
a2_no_mhd = optimize_a2(ParamsA2(T_max=1250.0, T_mhd_out=1250.0, eta_heater=1.0))["eta_net"]

# Two ring electrodes: the same radial current crosses every radius, so the load is one current I,
# not a local factor k. Whether argon ionizes at the electron temperature (instant Saha) or stays
# frozen (the gas passes in ~1 ms, faster than argon ionization) decides the answer.
two_electrode = {}
for argon, label in ((False, "argon frozen"), (True, "argon at Saha equilibrium")):
    for cap, cap_label in ((5.0, "β ≤ 5"), (float("inf"), "β free")):
        cand = []
        for B, I in itertools.product([2.0, 3.0, 4.0], [2e3, 5e3, 1e4, 2e4, 4e4]):
            r = run_disc(ParamsDisc(B=B, I_load=I, x_cs=1e-5, beta_fsi_max=cap, argon_ionizes=argon), n_points=50)
            r.pop("profile")
            cand.append(({"B": B, "I_load_A": I}, r))
        p, r = max(cand, key=lambda c: c[1]["EER"] * max(c[1]["eta_s"], 0.0))
        entry = {"param": p, "EER": float(r["EER"]), "eta_s": float(r["eta_s"]), "T0_out": float(r["T0_out"]),
                 "Te_mean": float(r["Te_mean"]), "r_end": float(r["r_end"]), "voltage_V": float(r["voltage_V"])}
        if r["eta_s"] > 0.2:
            T_out = max(1500.0, r["T0_out"])
            entry["A2_reactor_eta_net"] = float(optimize_a2(ParamsA2(T_max=2000.0, T_mhd_out=T_out,
                                                                    eta_s_mhd=r["eta_s"], eta_heater=1.0))["eta_net"])
        two_electrode[f"{label}, {cap_label}"] = entry

# ---------- plots ----------
fig, ax = plt.subplots(2, 2, figsize=(13, 10))
for x, ls in zip(xs, ("-", "--")):
    for B in Bs:
        sel = [h for h in sweep if h["B"] == B and h["x_cs"] == x]
        ax[0, 0].plot([h["k"] for h in sel], [h["EER"] * 100 for h in sel], ls, marker="o",
                      label=f"B={B} T, x_Cs={x:.0e}")
ax[0, 0].set(xlabel="Hall load factor k", ylabel="EER (% of inlet enthalpy)",
             title="How much the disc extracts (ideal 1D)")
ax[0, 0].legend(fontsize=7)

for x, ls in zip(xs, ("-", "--")):
    for B in Bs:
        sel = [h for h in sweep if h["B"] == B and h["x_cs"] == x]
        ax[0, 1].plot([h["k"] for h in sel], [h["eta_s"] * 100 for h in sel], ls, marker="o")
ax[0, 1].set(xlabel="Hall load factor k", ylabel="isentropic η (%)", title="How cleanly it extracts")

r = prof["r"]
ax[1, 0].plot(r, prof["T"], label="gas T")
ax[1, 0].plot(r, prof["Te"], label="electron T")
ax[1, 0].plot(r, prof["T0"], label="stagnation T")
ax2 = ax[1, 0].twinx()
ax2.plot(r, prof["a_cs"] * 100, "k:", label="Cs ionized (%)")
ax2.set_ylim(0, 105)
ax[1, 0].set(xlabel="radius (m)", ylabel="K",
             title=f"Profile, best case: B={Pbest.B} T, k={Pbest.k}, x_Cs={Pbest.x_cs:.0e}")
ax[1, 0].legend(fontsize=8, loc="upper right")
ax2.legend(fontsize=8, loc="center right")

ax[1, 1].plot(r, prof["power_density"] / 1e6, label="power density (MW/m³)")
ax[1, 1].plot(r, prof["M"] * 10, label="Mach × 10")
ax[1, 1].plot(r, prof["beta"], label="β (Hall)")
ax[1, 1].set(xlabel="radius (m)", title="Power, Mach, β along the radius")
ax[1, 1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "disc_fsi.png", dpi=130)

res = {"sweep": sweep, "best": {k: (float(v) if not isinstance(v, bool) else v) for k, v in best.items()},
       "best_params": {"B": Pbest.B, "k": Pbest.k, "x_cs": Pbest.x_cs},
       "vortex": vortex, "scenarios": scenarios, "A2_with_disc_reactor": a2, "A2_no_mhd_1250K": a2_no_mhd,
       "two_electrode": two_electrode}
(OUT / "disc_fsi.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))

print("\nbest:", res["best_params"],
      {k: round(v, 3) if isinstance(v, float) else v for k, v in res["best"].items()})
print("vortex (swirl → EER, η_s):", {s: (round(v["EER"], 3), round(v["eta_s"], 2)) for s, v in vortex.items()})
for k, v in scenarios.items():
    print(f"scenario {k}: {v['param']} EER={v['EER']:.3f} η_s={v['eta_s']:.2f} T0_out={v['T0_out']:.0f} K Te={v['Te_mean']:.0f} K")
for k, v in a2.items():
    print(f"A2 reactor 2000 K, {k}: net η {v['eta_net']*100:.1f}%  (η_s {v['eta_s_mhd']:.2f}, PR {v['PR']:.1f})")
print(f"reference without MHD (turbine, T_max 1250 K, reactor): {a2_no_mhd*100:.1f}%")
for k, v in two_electrode.items():
    a2_txt = f", A2 reactor {v['A2_reactor_eta_net']*100:.1f}%" if "A2_reactor_eta_net" in v else ""
    print(f"two electrodes, {k}: {v['param']} EER={v['EER']:.3f} η_s={v['eta_s']:.2f} Te={v['Te_mean']:.0f} K "
          f"r_end={v['r_end']:.2f} m{a2_txt}")

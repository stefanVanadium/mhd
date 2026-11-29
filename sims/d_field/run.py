"""Magnet sizing and current paths for the disc generator.

uv run python sims/d_field/run.py
Writes results/field.png and results/field.json.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0] / "c_disc_fsi"))
from coils import (SplitPair, field, ampere_turns_for, axial_force, stored_energy, conductor_kAm,  # noqa: E402
                   peak_on_conductor)
from disc import ParamDisc, ruleaza_disc  # noqa: E402

OUT = HERE / "results"
OUT.mkdir(exist_ok=True)

# ASSUMPTION: REBCO tape price at 20 K, in-field. Public 2024-2026 figures span roughly 50-200 $/kA·m;
# the low end assumes fusion-industry volumes. Treat the cost as an order of magnitude.
PRICE_KAM = (50.0, 200.0)

coil = SplitPair()
designs = {}
for B in (2.0, 4.0):
    NI = ampere_turns_for(coil, B)
    r = np.linspace(0.5, 2.0, 80)
    br, bz = field(coil, NI, r, np.zeros_like(r))
    kam = conductor_kAm(coil, NI)
    designs[B] = {
        "NI_per_coil_MA": NI / 1e6,
        "Bz_min_T": float(bz.min()), "Bz_max_T": float(bz.max()),
        "B_peak_on_conductor_T": peak_on_conductor(coil, NI),
        "axial_force_MN": abs(axial_force(coil, NI)) / 1e6,
        "stored_energy_MJ": stored_energy(coil, NI) / 1e6,
        "conductor_kAm": kam,
        "conductor_cost_MUSD": [kam * p / 1e6 for p in PRICE_KAM],
        "Bz_profile": bz.tolist(), "r": r.tolist(),
    }
    d = designs[B]
    print(f"B = {B} T: NI = {d['NI_per_coil_MA']:.1f} MA-turns per coil, Bz on disc {d['Bz_min_T']:.2f}-{d['Bz_max_T']:.2f} T, "
          f"peak on conductor {d['B_peak_on_conductor_T']:.1f} T, coils pull together with {d['axial_force_MN']:.0f} MN, "
          f"stored energy {d['stored_energy_MJ']:.0f} MJ, REBCO {d['conductor_kAm']/1e3:.0f} MA·m "
          f"= {d['conductor_cost_MUSD'][0]:.0f}-{d['conductor_cost_MUSD'][1]:.0f} M$")

# current paths from the calibrated sim03 case (beta <= 5, B = 2 T, k = 0.2)
case = ParamDisc(B=2.0, k=0.2, x_cs=1e-5, beta_fsi_max=5.0)
res = ruleaza_disc(case, n_puncte=200)
pr = res["profil"]
r_p, jr, jt, h = pr["r"], pr["jr"], pr["jt"], pr["h"]
# streamline of the current: d(theta)/dr = j_theta / (r j_r)
dtheta = jt / (r_p * jr)
theta = np.concatenate([[0.0], np.cumsum(0.5 * (dtheta[1:] + dtheta[:-1]) * np.diff(r_p))])
I_r = 2 * np.pi * r_p * h * jr
print(f"current paths: each line turns {abs(theta[-1]) / (2 * np.pi):.2f} times around the axis between "
      f"r = {r_p[0]:.2f} and {r_p[-1]:.2f} m (the calibrated case ends in a shock there)")
print(f"radial current through each circle: {I_r.min()/1e3:.0f}-{I_r.max()/1e3:.0f} kA "
      f"(a real two-electrode disc carries one constant current; see README)")

# ---------- plots ----------
fig, ax = plt.subplots(2, 2, figsize=(13, 11))
B = 2.0
NI = designs[B]["NI_per_coil_MA"] * 1e6
rg = np.linspace(0.01, 3.2, 140)
zg = np.linspace(-1.2, 1.2, 120)
Rg, Zg = np.meshgrid(rg, zg)
br, bz = field(coil, NI, Rg, Zg)
Bm = np.hypot(br, bz)
cs = ax[0, 0].contourf(Rg, Zg, Bm, levels=30, cmap="viridis")
ax[0, 0].streamplot(rg, zg, br, bz, color="w", density=1.0, linewidth=0.5, arrowsize=0.6)
for s in (1, -1):
    ax[0, 0].add_patch(plt.Rectangle((coil.r_in, s * coil.z_lo if s > 0 else -coil.z_lo - coil.thick),
                                     coil.r_out - coil.r_in, coil.thick, fill=False, ec="orange", lw=2))
ax[0, 0].plot([0.5, 2.0], [0, 0], "r-", lw=4, label="disc channel")
fig.colorbar(cs, ax=ax[0, 0], label="|B| (T)")
ax[0, 0].set(xlabel="r (m)", ylabel="z (m)", title="Field of the REBCO split pair, 2 T design (half cross-section)")
ax[0, 0].legend(loc="upper right", fontsize=8)

for Bt, d in designs.items():
    ax[0, 1].plot(d["r"], d["Bz_profile"], label=f"{Bt:.0f} T design")
ax[0, 1].set(xlabel="r (m)", ylabel="Bz on the mid-plane (T)", title="How even the field is across the disc")
ax[0, 1].legend()

ax[1, 0].set_aspect("equal")
for k in range(12):
    th = theta + 2 * np.pi * k / 12
    ax[1, 0].plot(r_p * np.cos(th), r_p * np.sin(th), color="tab:orange", lw=1)
for rr, c, lab in ((0.5, "tab:red", "cathode ring"), (2.0, "goldenrod", "anode ring")):
    t = np.linspace(0, 2 * np.pi, 200)
    ax[1, 0].plot(rr * np.cos(t), rr * np.sin(t), color=c, lw=3, label=lab)
ax[1, 0].set(title="Current paths seen from above (12 lines, calibrated case)", xlabel="x (m)", ylabel="y (m)")
ax[1, 0].legend(fontsize=8, loc="upper right")

ax[1, 1].plot(r_p, jr / 1e3, label="radial j_r (kA/m²), collected")
ax[1, 1].plot(r_p, -jt / 1e3, label="azimuthal -j_θ (kA/m²), circulates")
ax[1, 1].plot(r_p, I_r / 1e3, "--", label="radial current through the circle (kA)")
ax[1, 1].set(xlabel="r (m)", title="Current density along the radius")
ax[1, 1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "field.png", dpi=130)

out = {"coil": coil.__dict__, "designs": {str(k): {kk: vv for kk, vv in v.items() if kk not in ("Bz_profile", "r")}
                                          for k, v in designs.items()},
       "price_assumption_usd_per_kAm": PRICE_KAM,
       "current_paths": {"turns_around_axis": float(abs(theta[-1]) / (2 * np.pi)),
                         "radial_current_kA_min_max": [float(I_r.min() / 1e3), float(I_r.max() / 1e3)]}}
(OUT / "field.json").write_text(json.dumps(out, indent=1))

"""Colour maps of the disc generator seen from above, from the 1D radial model.

The model is axisymmetric, so every quantity depends on the radius only; the maps sweep the radial
profile around the axis and add the gas and current streamlines. They show what the 1D model computes.
They are not a CFD result.

uv run python sims/c_disc_fsi/maps.py  ->  results/disc_maps_ideal.png, results/disc_maps_calibrated.png
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from disc import ParamsDisc, run_disc  # noqa: E402

CASES = {
    "ideal": (ParamsDisc(B=4.0, k=0.05, x_cs=1e-5), "ideal 1D case (B = 4 T, k = 0.05)"),
    "calibrated": (ParamsDisc(B=2.0, k=0.2, x_cs=1e-5, beta_fsi_max=5.0),
                   "calibrated case (B = 2 T, k = 0.2, β ≤ 5)"),
}


def streamline(r, tangential, radial):
    """Angle reached along r when d(theta)/dr = tangential / (r * radial)."""
    d = tangential / (r * radial)
    return np.concatenate([[0.0], np.cumsum(0.5 * (d[1:] + d[:-1]) * np.diff(r))])


def draw(name, P, title):
    res = run_disc(P, n_points=240)
    pr = res["profile"]
    r = pr["r"]
    th = np.linspace(0, 2 * np.pi, 361)
    R, TH = np.meshgrid(r, th)
    X, Y = R * np.cos(TH), R * np.sin(TH)
    fields = [
        (pr["T0"], "stagnation temperature (K)", "inferno"),
        (pr["T"], "gas temperature (K)", "inferno"),
        (pr["Te"], "electron temperature (K)", "plasma"),
        (pr["p"] / 1e5, "static pressure (bar)", "viridis"),
        (pr["M"], "Mach number", "cividis"),
        (pr["power_density"] / 1e6, "electric power density (MW/m³)", "magma"),
    ]
    jr, jt = pr["jr"], pr["jt"]
    cur = streamline(r, jt, jr)
    fig, axes = plt.subplots(2, 3, figsize=(16, 10.5))
    for ax, (vals, label, cmap) in zip(axes.ravel(), fields):
        Z = np.tile(vals, (len(th), 1))
        m = ax.pcolormesh(X, Y, Z, cmap=cmap, shading="auto")
        fig.colorbar(m, ax=ax, shrink=0.8, label=label)
        for k in range(8):
            a = cur + 2 * np.pi * k / 8
            ax.plot(r * np.cos(a), r * np.sin(a), color="w", lw=0.7, alpha=0.8)
        t = np.linspace(0, 2 * np.pi, 200)
        ax.plot(0.5 * np.cos(t), 0.5 * np.sin(t), color="#c0392b", lw=2.5)
        ax.plot(P.r_out * np.cos(t), P.r_out * np.sin(t), color="#d4a017", lw=2.5)
        ax.fill(0.5 * np.cos(t), 0.5 * np.sin(t), color="0.85")
        ax.set_aspect("equal")
        ax.set_xlim(-P.r_out * 1.05, P.r_out * 1.05)
        ax.set_ylim(-P.r_out * 1.05, P.r_out * 1.05)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(label)
    end = f"; the flow ends in a shock at r = {r[-1]:.2f} m" if not res["stayed_supersonic"] else ""
    fig.suptitle(f"Disc generator seen from above, {title}{end}.\n"
                 f"White lines: current paths. Red ring: cathode (r = 0.5 m). Gold ring: anode (r = {P.r_out} m). "
                 f"EER {res['EER']*100:.0f}%, isentropic efficiency {res['eta_s']:.2f}.", fontsize=11)
    fig.tight_layout()
    out = HERE / "results" / f"disc_maps_{name}.png"
    fig.savefig(out, dpi=120)
    print(out.name, f"EER {res['EER']:.3f} eta_s {res['eta_s']:.2f} r_end {r[-1]:.2f}")


if __name__ == "__main__":
    for name, (P, title) in CASES.items():
        draw(name, P, title)

"""
Unified comparison across all simulated MHD branches vs industrial benchmarks:
- Industrial baselines: Nuclear PWR (33%), Rankine 550 C (42%), CCGT+CCS (54%), CCGT H-class (62%)
- Branch A1: Oxy-fuel CH4+O2 + steam (sims/a_topping/results/a_topping.json)
- Branch A2: Closed-cycle Ar+Cs on gas heater or 2000 K reactor (a_topping.json + sim03 calibrated 57.4%)
- Branch B: Liquid-metal MHD Pb 550 C, Li 1000 C (results/b_lmmhd_summary.json)

Run:
    uv run python sims/compare_all.py
"""

from pathlib import Path
import json
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_json_safe(path: Path) -> dict | None:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def main() -> None:
    a_path = REPO_ROOT / "sims" / "a_topping" / "results" / "a_topping.json"
    b_path = REPO_ROOT / "results" / "b_lmmhd_summary.json"
    c_path = REPO_ROOT / "sims" / "c_disc_fsi" / "results" / "disc_fsi.json"
    out_dir = REPO_ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    a_data = load_json_safe(a_path)
    b_data = load_json_safe(b_path)
    c_data = load_json_safe(c_path)

    if a_data is None or b_data is None or c_data is None:
        raise FileNotFoundError(
            f"Missing input JSON files. Run sims/a_topping/run.py, sims/b_lmmhd/run.py, and sims/c_disc_fsi/run.py first.\n"
            f"  A: {a_path.exists()} ({a_path})\n  B: {b_path.exists()} ({b_path})\n  C: {c_path.exists()} ({c_path})"
        )

    a1_40bar_1800 = next(r for r in a_data["A1"]["1800"] if abs(r["p_in_bar"] - 40.0) < 1e-6)
    a1_80bar_1800 = next(r for r in a_data["A1"]["1800"] if abs(r["p_in_bar"] - 80.0) < 1e-6)

    a2_gas_key = "Ar/fired" if "Ar/fired" in a_data["A2"] else next(k for k in a_data["A2"] if k.startswith("Ar/"))
    a2_gas_2000 = a_data["A2"][a2_gas_key][5]

    c_reactor = c_data["A2_with_disc_reactor"]
    c_two_el = c_data["two_electrode"]
    c_two_cal_eta = c_two_el["argon frozen, β ≤ 5"]["A2_reactor_eta_net"]
    c_ideal_eta = c_reactor["ideal 1D | disc 2000→1500 K + turbine"]["eta_net"]

    b_cycles = {c["label"]: c for c in b_data["thermodynamic_cycles"]}
    b_pb_he = b_cycles["Pb 550 C - He Etgar column (DC)"]
    b_pb_stm = b_cycles["Pb 550 C - Steam Etgar (condensing)"]
    b_li_1000 = b_cycles["Li 1000 C - He Ceramic Inductive"]

    rows = [
        {"name": "Nuclear PWR (today, ~300 C)", "group": "Baseline", "T_K": 573, "eta_net": 0.33, "verdict": "Current nuclear"},
        {"name": "Rankine ALFRED (Pb 550 C)", "group": "Baseline", "T_K": 823, "eta_net": 0.42, "verdict": "550 C lead baseline"},
        {"name": "CCGT + CO2 capture", "group": "Baseline", "T_K": 1800, "eta_net": 0.54, "verdict": "Fossil + CCS"},
        {"name": "CCGT H-class (no capture)", "group": "Baseline", "T_K": 1873, "eta_net": 0.62, "verdict": "Fossil baseline"},
        {"name": "B: LMMHD Pb 550 C + He (Etgar)", "group": "B (LMMHD)", "T_K": 823, "eta_net": b_pb_he["eta_net"], "verdict": "Fails (compressor + slip)"},
        {"name": "B: LMMHD Pb 550 C + Steam (Etgar)", "group": "B (LMMHD)", "T_K": 823, "eta_net": b_pb_stm["eta_net"], "verdict": "Below Rankine (-15 pp)"},
        {"name": "B: LMMHD Li 1000 C ceramic (AC)", "group": "B (LMMHD)", "T_K": 1273, "eta_net": b_li_1000["eta_net"], "verdict": "No moving parts"},
        {"name": "A1: Oxy-fuel 40 bar + steam (CCS)", "group": "A1 (Oxy-fuel)", "T_K": a1_40bar_1800["T_in"], "eta_net": a1_40bar_1800["eta_net"], "verdict": "Loses vs CCGT+CCS"},
        {"name": "A1: Oxy-fuel 80 bar + steam (CCS)", "group": "A1 (Oxy-fuel)", "T_K": a1_80bar_1800["T_in"], "eta_net": a1_80bar_1800["eta_net"], "verdict": "Loses vs CCGT+CCS"},
        {"name": "A2: Ar+Cs 2000 K (gas heater)", "group": "A2 (Closed)", "T_K": 2000, "eta_net": a2_gas_2000["eta_net"], "verdict": "Loses vs CCGT 62%"},
        {"name": "A2+C: 2-Electrode Disk (calibrated)", "group": "A2 (Closed)", "T_K": 2000, "eta_net": c_two_cal_eta, "verdict": "WINS (~1.66x PWR, +5.6 pp)"},
        {"name": "A2+C: Disk FSI 2000 K (ideal 1D)", "group": "A2 (Closed)", "T_K": 2000, "eta_net": c_ideal_eta, "verdict": "Upper theoretical ceiling"},
    ]

    print("=" * 94)
    print("UNIFIED COMPARISON - ALL MHD BRANCHES VS INDUSTRIAL BENCHMARKS")
    print("=" * 94)
    print(f"{'Variant':<38} {'Group':<14} {'T_hot[K]':>9} {'eta_net':>8} {'Carnot':>8}  {'Verdict'}")
    print("-" * 94)
    for r in rows:
        eta_c = 1.0 - 303.15 / r["T_K"]
        r["eta_carnot"] = eta_c
        print(
            f"{r['name']:<38} {r['group']:<14} {r['T_K']:>9.0f} "
            f"{r['eta_net']*100:>7.1f}% {eta_c*100:>7.1f}%  {r['verdict']}"
        )

    json_out = out_dir / "compare_all.json"
    json_out.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved JSON: {json_out}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4))

    ax = axes[0]
    colors = {
        "Baseline": "#7f7f7f",
        "B (LMMHD)": "#1f77b4",
        "A1 (Oxy-fuel)": "#ff7f0e",
        "A2 (Closed)": "#2ca02c",
    }
    y_pos = np.arange(len(rows))
    bar_colors = [colors[r["group"]] for r in rows]
    ax.barh(y_pos, [r["eta_net"] * 100 for r in rows], color=bar_colors, alpha=0.9)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([r["name"] for r in rows], fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("Net electrical efficiency [%]")
    ax.set_title("Net Efficiency: MHD (A1, A2, B) vs Baselines")
    ax.set_xlim(0, 74)
    ax.grid(True, axis="x", alpha=0.3)
    for i, r in enumerate(rows):
        ax.text(r["eta_net"] * 100 + 0.8, i, f"{r['eta_net']*100:.1f}%", va="center", fontsize=8)

    ax2 = axes[1]
    T_line = np.linspace(500, 3900, 200)
    carnot_line = (1.0 - 303.15 / T_line) * 100
    ax2.plot(T_line, carnot_line, "k--", lw=1.6, alpha=0.7, label="Carnot limit (T_cold=30 C)")
    ax2.fill_between(T_line, carnot_line, 100, color="#cccccc", alpha=0.25)

    for grp, col in colors.items():
        pts = [r for r in rows if r["group"] == grp]
        ax2.scatter(
            [p["T_K"] for p in pts],
            [p["eta_net"] * 100 for p in pts],
            s=85,
            color=col,
            edgecolors="black",
            linewidths=0.6,
            label=grp,
            zorder=5,
        )

    ax2.annotate(f"A2+C 2-El Disk\n({c_two_cal_eta*100:.1f}% cal. / {c_ideal_eta*100:.1f}% ideal)", xy=(2000, c_two_cal_eta * 100), xytext=(2280, 44),
                 arrowprops=dict(arrowstyle="->", color="#2ca02c"), fontsize=8.5, color="#1b6e1b", fontweight="bold")
    ax2.annotate("A1 Oxy-fuel\n(dissociation + ASU)", xy=(3674, 47.7), xytext=(2800, 28),
                 arrowprops=dict(arrowstyle="->", color="#ff7f0e"), fontsize=8.5, color="#b35900")
    ax2.annotate("CCGT 62%", xy=(1873, 62), xytext=(1200, 68),
                 arrowprops=dict(arrowstyle="->", color="#555555"), fontsize=8.5, color="#333333")
    ax2.annotate("B: Pb 550 C", xy=(823, 26.8), xytext=(960, 14),
                 arrowprops=dict(arrowstyle="->", color="#1f77b4"), fontsize=8.5, color="#104e8b")

    ax2.set_title("Where MHD Wins: Source Temperature vs Net Efficiency")
    ax2.set_xlabel("Hot source temperature T_hot [K]")
    ax2.set_ylabel("Net electrical efficiency [%]")
    ax2.set_xlim(450, 3950)
    ax2.set_ylim(0, 95)
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5, loc="lower right")

    fig.tight_layout()
    png_out = out_dir / "compare_all.png"
    fig.savefig(png_out, dpi=150)
    plt.close(fig)
    print(f"Saved PNG chart: {png_out}")


if __name__ == "__main__":
    main()

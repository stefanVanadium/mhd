"""
Comparatie unificata pentru toate ramurile MHD simulate in repo:
- Referinte industriale: Nuclear PWR (33%), Rankine 550°C (42%), CCGT+CCS (54%), CCGT clasa H (62%)
- Ramura A1: Oxy-fuel CH4+O2 + abur (din sims/a_topping/results/a_topping.json)
- Ramura A2: Ciclu inchis Ar/He + Cs pe gaz sau reactor VHTR/fuziune (din a_topping.json)
- Ramura B: LMMHD pe metal lichid Pb 550°C, Sn/Li 1000°C (din results/b_lmmhd_summary.json)
- Ramura C (optional, daca exista): Disc-vortex A2 in regim FSI (sims/c_disc_fsi/)

Rulare:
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
    out_dir = REPO_ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    a_data = load_json_safe(a_path)
    b_data = load_json_safe(b_path)

    if a_data is None or b_data is None:
        raise FileNotFoundError(
            f"Lipsesc fisiere de intrare. Ruleaza mai intai sims/a_topping/run.py si sims/b_lmmhd/run.py.\n"
            f"  A: {a_path.exists()} ({a_path})\n  B: {b_path.exists()} ({b_path})"
        )

    # Extrage puncte reprezentative din A1 si A2
    a1_40bar_1800 = next(r for r in a_data["A1"]["1800"] if abs(r["p_in_bar"] - 40.0) < 1e-6)
    a1_80bar_1800 = next(r for r in a_data["A1"]["1800"] if abs(r["p_in_bar"] - 80.0) < 1e-6)

    # A2: lista corespunde T_max = 1500..2600 K (pas 100 K); index 5 -> 2000 K, index 9 -> 2400 K
    a2_gas_list = a_data["A2"]["Ar/ardere"]
    a2_rx_list = a_data["A2"]["Ar/reactor"]
    a2_gas_2000 = a2_gas_list[5]
    a2_rx_2000 = a2_rx_list[5]
    a2_rx_2400 = a2_rx_list[9]

    # Extrage puncte reprezentative din B
    b_cycles = {c["label"]: c for c in b_data["thermodynamic_cycles"]}
    b_pb_he = b_cycles["Pb 550°C — He Coloana Etgar (DC)"]
    b_pb_stm = b_cycles["Pb 550°C — Abur Etgar (condensare)"]
    b_li_1000 = b_cycles["Li 1000°C — He Ceramic + Inductiv"]

    rows = [
        # Referinte
        {"name": "Nuclear PWR (azi, abur ~300°C)", "group": "Referinta", "T_K": 573, "eta_net": 0.33, "verdict": "Baza nucleara"},
        {"name": "Rankine ALFRED (Pb 550°C)", "group": "Referinta", "T_K": 823, "eta_net": 0.42, "verdict": "Baza Pb 550°C"},
        {"name": "CCGT + captura CO2", "group": "Referinta", "T_K": 1800, "eta_net": 0.54, "verdict": "Baza gaz + CCS"},
        {"name": "CCGT clasa H (fara captura)", "group": "Referinta", "T_K": 1873, "eta_net": 0.62, "verdict": "Baza gaz fosil"},
        # Ramura B
        {"name": "B: LMMHD Pb 550°C + He (Etgar)", "group": "B (LMMHD)", "T_K": 823, "eta_net": b_pb_he["eta_net"], "verdict": "Pica (compresor + slip)"},
        {"name": "B: LMMHD Pb 550°C + Abur (Etgar)", "group": "B (LMMHD)", "T_K": 823, "eta_net": b_pb_stm["eta_net"], "verdict": "Sub Rankine (-15 pp)"},
        {"name": "B: LMMHD Li 1000°C ceramic (AC)", "group": "B (LMMHD)", "T_K": 1273, "eta_net": b_li_1000["eta_net"], "verdict": "Fara piese rotative"},
        # Ramura A1
        {"name": "A1: Oxy-fuel 40 bar + abur (CCS)", "group": "A1 (Oxy-fuel)", "T_K": a1_40bar_1800["T_in"], "eta_net": a1_40bar_1800["eta_net"], "verdict": "Pierde vs CCGT+CCS"},
        {"name": "A1: Oxy-fuel 80 bar + abur (CCS)", "group": "A1 (Oxy-fuel)", "T_K": a1_80bar_1800["T_in"], "eta_net": a1_80bar_1800["eta_net"], "verdict": "Pierde vs CCGT+CCS"},
        # Ramura A2
        {"name": "A2: Ar+Cs 2000 K (incalzitor gaz)", "group": "A2 (Inchis)", "T_K": 2000, "eta_net": a2_gas_2000["eta_net"], "verdict": "Pierde vs CCGT 62%"},
        {"name": "A2: Ar+Cs 2000 K (reactor VHTR)", "group": "A2 (Inchis)", "T_K": 2000, "eta_net": a2_rx_2000["eta_net"], "verdict": "CASTIGA (~2x PWR!)"},
        {"name": "A2: Ar+Cs 2400 K (reactor/fuziune)", "group": "A2 (Inchis)", "T_K": 2400, "eta_net": a2_rx_2400["eta_net"], "verdict": "CASTIGA (+9 pp vs turbina)"},
    ]

    print("=" * 92)
    print("COMPARATIE UNIFICATA — TOATE RAMURILE MHD VS REFERINTE INDUSTRIALE")
    print("=" * 92)
    print(f"{'Varianta':<38} {'Grup':<14} {'T_cald[K]':>9} {'eta_net':>8} {'Carnot':>8}  {'Verdict'}")
    print("-" * 92)
    for r in rows:
        eta_c = 1.0 - 303.15 / r["T_K"]
        r["eta_carnot"] = eta_c
        print(
            f"{r['name']:<38} {r['group']:<14} {r['T_K']:>9.0f} "
            f"{r['eta_net']*100:>7.1f}% {eta_c*100:>7.1f}%  {r['verdict']}"
        )

    json_out = out_dir / "compare_all.json"
    json_out.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSalvat JSON: {json_out}")

    # Grafic comparativ
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4))

    # Panoul 1: Bare orizontale cu randamentul net
    ax = axes[0]
    colors = {
        "Referinta": "#7f7f7f",
        "B (LMMHD)": "#1f77b4",
        "A1 (Oxy-fuel)": "#ff7f0e",
        "A2 (Inchis)": "#2ca02c",
    }
    y_pos = np.arange(len(rows))
    bar_colors = [colors[r["group"]] for r in rows]
    ax.barh(y_pos, [r["eta_net"] * 100 for r in rows], color=bar_colors, alpha=0.9)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([r["name"] for r in rows], fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("Randament electric net [%]")
    ax.set_title("Randament net: MHD (A1, A2, B) vs Referinte")
    ax.set_xlim(0, 72)
    ax.grid(True, axis="x", alpha=0.3)
    for i, r in enumerate(rows):
        ax.text(r["eta_net"] * 100 + 0.8, i, f"{r['eta_net']*100:.1f}%", va="center", fontsize=8)

    # Panoul 2: T_cald vs Randament net + curba Carnot
    ax2 = axes[1]
    T_line = np.linspace(500, 3800, 200)
    carnot_line = (1.0 - 303.15 / T_line) * 100
    ax2.plot(T_line, carnot_line, "k--", lw=1.6, alpha=0.7, label="Limita Carnot (T_rece=30°C)")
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

    ax2.annotate("A2 Reactor\n(~60-62%)", xy=(2200, 61), xytext=(2350, 48),
                 arrowprops=dict(arrowstyle="->", color="#2ca02c"), fontsize=8.5, color="#1b6e1b", fontweight="bold")
    ax2.annotate("A1 Oxy-fuel\n(disociere + ASU)", xy=(3670, 47.7), xytext=(2850, 32),
                 arrowprops=dict(arrowstyle="->", color="#ff7f0e"), fontsize=8.5, color="#b35900")
    ax2.annotate("CCGT 62%", xy=(1873, 62), xytext=(1250, 67),
                 arrowprops=dict(arrowstyle="->", color="#555555"), fontsize=8.5, color="#333333")
    ax2.annotate("B: Pb 550°C", xy=(823, 26.8), xytext=(950, 15),
                 arrowprops=dict(arrowstyle="->", color="#1f77b4"), fontsize=8.5, color="#104e8b")

    ax2.set_title("Unde castiga MHD: Temperatura vs Randament")
    ax2.set_xlabel("Temperatura sursei calde T_cald [K]")
    ax2.set_ylabel("Randament electric net [%]")
    ax2.set_xlim(450, 3950)
    ax2.set_ylim(0, 95)
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5, loc="lower right")

    fig.tight_layout()
    png_out = out_dir / "compare_all.png"
    fig.savefig(png_out, dpi=150)
    plt.close(fig)
    print(f"Salvat grafic PNG: {png_out}")


if __name__ == "__main__":
    main()

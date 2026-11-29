"""
Branch B Simulation: Liquid-Metal MHD (LMMHD).

Runs:
1. Conductive DC vs electrodeless AC inductive channel sweep on molten Pb at 550 C (ALFRED regime).
2. Thermodynamic cycles (two-phase ANL, Etgar gravitational column, condensing steam Etgar)
   at 550 C (Pb, Na) and 1000 C (Sn, Li) against Rankine (42%) and sCO2 (55%).
3. Bubble-slip sensitivity sweep (S = 1.0..2.2).
4. Simplified LCOE comparison at 300 MWth ALFRED scale.

Run:
    uv run python sims/b_lmmhd/run.py
"""

from pathlib import Path
import json
import sys
import numpy as np

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parent.parent
sys.path.insert(0, str(THIS_DIR))

from physics import (
    get_liquid_metals,
    simulate_dc_channel,
    simulate_inductive_channel,
    simulate_thermodynamic_cycle,
    simulate_steam_lmmhd_cycle,
    lcoe_comparison_300mwth,
)


def main() -> None:
    results_dir = REPO_ROOT / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    metals = get_liquid_metals()
    pb = metals["Pb_550"]

    print("=" * 78)
    print("BRANCH B - LIQUID-METAL MHD (Pb 550 C ALFRED + Na / Sn / Li)")
    print("=" * 78)

    print("\n[1] Reference thermophysical properties:")
    print(f"{'Metal':<24} {'T [C]':>7} {'rho [kg/m3]':>12} {'sigma [MS/m]':>13} {'mu [mPa*s]':>11} {'cp [J/kgK]':>11}")
    for m in metals.values():
        print(
            f"{m.name:<24} {m.T_K - 273.15:>7.0f} {m.rho:>12.0f} "
            f"{m.sigma/1e6:>13.2f} {m.mu*1e3:>11.2f} {m.cp:>11.0f}"
        )

    print("\n[2] Molten Pb 550 C: Conductive DC (B=2 T, k=0.8) vs Electrodeless AC Inductive (B0=1.5 T, slip=0.20):")
    print(
        f"{'u [m/s]':>7} | {'DC V[V]':>7} {'DC I[kA]':>8} {'DC MW/m3':>8} {'DC eta_AC':>9} | "
        f"{'Ind Rm_p':>8} {'Ind Cu eta':>10} {'Ind REBCO eta':>13} {'cos(phi)':>8}"
    )
    print("-" * 92)

    u_grid = [2.0, 4.0, 6.0, 8.0, 10.0, 15.0, 20.0, 25.0]
    sweep_rows = []
    for u in u_grid:
        dc = simulate_dc_channel(pb, u=u, B=2.0, k=0.80, alpha=0.0)
        ind_cu = simulate_inductive_channel(pb, u=u, B0=1.5, slip_g=0.20, stator_type="copper")
        ind_sc = simulate_inductive_channel(pb, u=u, B0=1.5, slip_g=0.20, stator_type="rebco")
        sweep_rows.append({"u": u, "dc": dc, "ind_cu": ind_cu, "ind_rebco": ind_sc})
        print(
            f"{u:>7.1f} | {dc['V_dc']:>7.2f} {dc['I_kA']:>8.1f} {dc['p_density_MW_m3']:>8.2f} "
            f"{dc['eta_ch_ac']*100:>8.1f}% | "
            f"{ind_cu['Rm_pole']:>8.2f} {ind_cu['eta_ind']*100:>9.1f}% "
            f"{ind_sc['eta_ind']*100:>12.1f}% {ind_cu['cos_phi']:>8.2f}"
        )

    print("Note: steel erosion limits primary Pb loops to u <= 2 m/s (inductive = 0%).")
    print("      In a separate ceramic (SiC/Al2O3) channel at 12-15 m/s, REBCO inductive reaches 63-64% without electrodes.")

    print("\n[3] LMMHD thermodynamic cycles vs Rankine (42%) and sCO2 (55%):")
    print(
        f"{'Scenario':<36} {'T_H[C]':>7} {'Carnot':>7} {'eta_net':>8} "
        f"{'%Carnot':>8} {'w_net[MJ/kg]':>12} {'vs Benchmark':>15}"
    )
    print("-" * 98)

    cycle_cases = [
        ("Pb 550 C - He two-phase ANL (DC)", metals["Pb_550"], "two_phase_anl", 1.35, 0.72, 0.42, "Rankine 42%"),
        ("Pb 550 C - He Etgar column (DC)", metals["Pb_550"], "etgar_column", 1.25, 0.76, 0.42, "Rankine 42%"),
        ("Pb 550 C - Steam Etgar (condensing)", metals["Pb_550"], "steam", 1.25, 0.76, 0.42, "Rankine 42%"),
        ("Pb 550 C - Steam Ideal (S=1.0)", metals["Pb_550"], "steam", 1.00, 0.80, 0.42, "Rankine 42%"),
        ("Na 550 C - He two-phase ANL (DC)", metals["Na_550"], "two_phase_anl", 1.25, 0.76, 0.42, "Rankine 42%"),
        ("Sn 1000 C - He Ceramic Inductive", metals["Sn_1000"], "etgar_column", 1.25, 0.72, 0.55, "sCO2 55%"),
        ("Li 1000 C - He Ceramic Inductive", metals["Li_1000"], "two_phase_anl", 1.15, 0.76, 0.55, "sCO2 55%"),
    ]

    cycle_results = []
    for label, metal, arch, slip, eta_mhd, ref_eta, ref_name in cycle_cases:
        if arch == "steam":
            res = simulate_steam_lmmhd_cycle(metal, slip_ratio=slip, eta_mhd=eta_mhd)
        else:
            res = simulate_thermodynamic_cycle(
                metal, r_p=5.0, slip_ratio=slip, eta_mhd=eta_mhd, eps_reg=0.92, architecture=arch
            )
        res["label"] = label
        res["ref_eta"] = ref_eta
        res["ref_name"] = ref_name
        cycle_results.append(res)
        delta_pp = (res["eta_net"] - ref_eta) * 100.0
        print(
            f"{label:<36} {res['T_C']:>7.0f} {res['eta_carnot']*100:>6.1f}% "
            f"{res['eta_net']*100:>7.1f}% {res['carnot_fraction']*100:>7.1f}% "
            f"{res['w_net_MJ_kg']:>12.2f} {delta_pp:>+6.1f} pp vs {ref_name}"
        )

    print("\n[4] Net efficiency sensitivity to bubble slip S (Pb 550 C, He ANL vs He Etgar):")
    slip_values = [1.0, 1.15, 1.30, 1.50, 1.80, 2.20]
    slip_sweep = []
    for s in slip_values:
        r_anl = simulate_thermodynamic_cycle(pb, slip_ratio=s, eta_mhd=0.72, architecture="two_phase_anl")
        r_etg = simulate_thermodynamic_cycle(pb, slip_ratio=s, eta_mhd=0.76, architecture="etgar_column")
        slip_sweep.append({"S": s, "eta_anl": r_anl["eta_net"], "eta_etgar": r_etg["eta_net"]})
        print(f"  S = {s:4.2f} -> ANL two-phase: {r_anl['eta_net']*100:5.1f}% | Etgar column: {r_etg['eta_net']*100:5.1f}%")

    print("\n[5] Simplified LCOE at ALFRED scale (300 MWth nuclear):")
    econ_cases = [
        ("Rankine steam (42% reference)", 0.42, 4800.0, 0.0, 100000.0),
        ("LMMHD Pb 550 C Steam Etgar (realistic)", cycle_results[2]["eta_net"], 4400.0, 250.0, 25000.0),
        ("LMMHD Pb 550 C Steam (-15% CAPEX, no turbines)", cycle_results[2]["eta_net"], 4080.0, 150.0, 40000.0),
        ("LMMHD Li 1000 C He (ceramic inductive)", cycle_results[6]["eta_net"], 5200.0, 200.0, 40000.0),
    ]
    econ_results = []
    print(f"{'Option':<48} {'eta':>6} {'P_e[MW]':>8} {'LCOE[EUR/MWh]':>14}")
    print("-" * 80)
    for name, eta, capex, ch_cost, ch_life in econ_cases:
        ec = lcoe_comparison_300mwth(eta, capex, ch_cost, ch_life)
        ec["name"] = name
        ec["eta"] = eta
        econ_results.append(ec)
        print(f"{name:<48} {eta*100:>5.1f}% {ec['P_e_MW']:>8.1f} {ec['LCOE_eur_MWh']:>14.1f}")

    summary = {
        "branch": "B_LMMHD",
        "velocity_sweep_pb_550": sweep_rows,
        "thermodynamic_cycles": cycle_results,
        "slip_sensitivity_pb_550": slip_sweep,
        "economics_300mwth": econ_results,
    }
    json_path = results_dir / "b_lmmhd_summary.json"
    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved JSON summary: {json_path}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    u_arr = np.linspace(2.0, 25.0, 80)
    eta_dc = [simulate_dc_channel(pb, u=float(u), B=2.0, k=0.80)["eta_ch_ac"] * 100 for u in u_arr]
    eta_ind_cu = [simulate_inductive_channel(pb, u=float(u), B0=1.5, slip_g=0.20, stator_type="copper")["eta_ind"] * 100 for u in u_arr]
    eta_ind_sc = [simulate_inductive_channel(pb, u=float(u), B0=1.5, slip_g=0.20, stator_type="rebco")["eta_ind"] * 100 for u in u_arr]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))

    ax = axes[0]
    ax.plot(u_arr, eta_dc, label="Conductive DC (B=2 T, with inverter)", lw=2.2, color="#1f77b4")
    ax.plot(u_arr, eta_ind_sc, label="Inductive AC REBCO (electrodeless)", lw=2.2, color="#2ca02c")
    ax.plot(u_arr, eta_ind_cu, label="Inductive AC Copper (electrodeless)", lw=2.2, ls="--", color="#ff7f0e")
    ax.axvline(2.0, color="#d62728", ls=":", lw=1.6, label="Steel erosion limit (2 m/s)")
    ax.set_title("Molten Pb 550 C: Conductive DC vs Electrodeless AC")
    ax.set_xlabel("Fluid velocity u [m/s]")
    ax.set_ylabel("Channel electrical efficiency [%]")
    ax.set_ylim(0, 85)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="lower right")

    ax2 = axes[1]
    s_arr = np.linspace(1.0, 2.2, 50)
    anl_pb = [simulate_thermodynamic_cycle(pb, slip_ratio=float(s), eta_mhd=0.72, architecture="two_phase_anl")["eta_net"] * 100 for s in s_arr]
    stm_pb = [simulate_steam_lmmhd_cycle(pb, slip_ratio=float(s), eta_mhd=0.76)["eta_net"] * 100 for s in s_arr]
    anl_li = [simulate_thermodynamic_cycle(metals["Li_1000"], slip_ratio=float(s), eta_mhd=0.76, architecture="two_phase_anl")["eta_net"] * 100 for s in s_arr]
    ax2.plot(s_arr, anl_li, label="Li 1000 C He ceramic (Carnot 76%)", lw=2.2, color="#9467bd")
    ax2.plot(s_arr, stm_pb, label="Pb 550 C Steam Etgar (condensing)", lw=2.2, color="#2ca02c")
    ax2.plot(s_arr, anl_pb, label="Pb 550 C He ANL (gas compressor)", lw=2.2, color="#1f77b4")
    ax2.axhline(42.0, color="#d62728", ls="--", lw=1.5, label="Rankine steam 550 C (~42%)")
    ax2.axhline(55.0, color="#7f7f7f", ls=":", lw=1.5, label="sCO2 / CCGT reference (~55%)")
    ax2.set_title("LMMHD Net Cycle Efficiency vs Bubble Slip S")
    ax2.set_xlabel("Bubble slip ratio S = u_gas / u_metal")
    ax2.set_ylabel("Net thermal efficiency [%]")
    ax2.set_ylim(0, 65)
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5, loc="upper right")

    fig.tight_layout()
    plot_path = results_dir / "b_lmmhd_analysis.png"
    fig.savefig(plot_path, dpi=150)
    plt.close(fig)
    print(f"Saved PNG chart: {plot_path}")


if __name__ == "__main__":
    main()

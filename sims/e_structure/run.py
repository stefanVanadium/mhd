"""
Branch E: 2D Axisymmetric Thermal + Structural Stress Analysis for the Disk-Vortex MHD Generator.

Checks whether the 3D CAD geometry (r_in=0.5 m, r_out=2.0 m, 48 mm SiC wall, 12 tie-rods,
6 C-frames) survives the real operating loads from sim03 and sims/d_field:
  - Plasma recovery temperature: 1800 K (inlet) -> 1400 K (outlet) at Mach 2
  - Internal gas pressure: 5 bar (0.5 MPa)
  - REBCO coil magnetic attraction: 33 MN (from sims/d_field)
  - REBCO cryostat temperature: 30 K

Run:
    uv run python sims/e_thermal_structural/run.py
"""

from pathlib import Path
import json
import math
import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


THIS_DIR = Path(__file__).resolve().parent
OUT_DIR = THIS_DIR / "results"

# Geometry (meters)
R_IN = 0.50
R_OUT = 2.00
WALL_T = 0.048       # 48 mm SiC wall from CAD
P_INT = 5.0e5        # 5 bar internal gas pressure [Pa]
F_MAG = 33.0e6       # 33 MN magnetic attraction between top & bottom REBCO coils [N]

# Material properties
K_SIC = 35.0         # W/(m*K) sintered SiC at ~1000-1400 K
E_SIC = 410.0e9      # Pa
ALPHA_SIC = 4.5e-6   # 1/K
NU_SIC = 0.17
SIGMA_FLEX_SIC = 350.0e6  # Pa (SiC flexural / CMC limit)

SIGMA_Y_316LN = 500.0e6   # Pa (316LN stainless steel yield at room/cryo)
SIGMA_Y_BOLT_88 = 640.0e6 # Pa (Grade 8.8 steel bolt)
SIGMA_Y_BOLT_109 = 940.0e6


def solve_2d_sic_wall(
    wall_thickness: float = WALL_T,
    nr: int = 60,
    nz: int = 24,
    h_gas_in: float = 1200.0,
    h_cool: float = 4000.0,
    T_cool: float = 350.0,
) -> dict:
    """
    Solves 2D axisymmetric steady heat conduction in the ceramic disk wall:
        (1/r) d/dr (r * k * dT/dr) + d/dz (k * dT/dz) = 0
    Boundary conditions:
      - z = 0 (plasma face): convection to Mach-2 argon recovery temperature T_aw(r)
        dropping linearly from 1820 K at r_in to 1420 K at r_out
      - z = wall_thickness (outer cooled jacket): convection to T_cool = 350 K
      - r = r_in, r_out: insulated (adiabatic electrode interfaces)
    """
    r = np.linspace(R_IN, R_OUT, nr)
    z = np.linspace(0.0, wall_thickness, nz)
    dr = r[1] - r[0]
    dz = z[1] - z[0]

    # Recovery temperature T_aw(r) and local gas-side heat transfer coefficient h_gas(r)
    frac = (r - R_IN) / (R_OUT - R_IN)
    T_aw = 1820.0 - 400.0 * frac
    # Mass flux scales as 1/r -> turbulent h_gas ~ (1/r)^0.8
    h_gas = h_gas_in * (R_IN / r) ** 0.8

    n = nr * nz
    A = lil_matrix((n, n), dtype=np.float64)
    b = np.zeros(n, dtype=np.float64)

    def idx(ir: int, iz: int) -> int:
        return ir * nz + iz

    for ir in range(nr):
        ri = r[ir]
        for iz in range(nz):
            p = idx(ir, iz)
            if iz == 0:
                # Plasma-facing convective BC: -k * (T_1 - T_0)/dz = h_gas * (T_aw - T_0)
                A[p, p] = K_SIC / dz + h_gas[ir]
                A[p, idx(ir, 1)] = -K_SIC / dz
                b[p] = h_gas[ir] * T_aw[ir]
            elif iz == nz - 1:
                # Cooled outer jacket BC: -k * (T_end - T_prev)/dz = h_cool * (T_end - T_cool)
                A[p, p] = K_SIC / dz + h_cool
                A[p, idx(ir, nz - 2)] = -K_SIC / dz
                b[p] = h_cool * T_cool
            elif ir == 0:
                A[p, p] = 1.0
                A[p, idx(1, iz)] = -1.0
                b[p] = 0.0
            elif ir == nr - 1:
                A[p, p] = 1.0
                A[p, idx(nr - 2, iz)] = -1.0
                b[p] = 0.0
            else:
                r_plus = (ri + 0.5 * dr) / ri
                r_minus = (ri - 0.5 * dr) / ri
                A[p, p] = -(r_plus + r_minus) / (dr**2) - 2.0 / (dz**2)
                A[p, idx(ir + 1, iz)] = r_plus / (dr**2)
                A[p, idx(ir - 1, iz)] = r_minus / (dr**2)
                A[p, idx(ir, iz + 1)] = 1.0 / (dz**2)
                A[p, idx(ir, iz - 1)] = 1.0 / (dz**2)
                b[p] = 0.0

    T_flat = spsolve(A.tocsr(), b)
    T = T_flat.reshape((nr, nz))

    # Heat flux through both top and bottom ceramic walls
    q_flux = h_gas * (T_aw - T[:, 0])  # W/m^2
    Q_one_wall_W = float(np.trapezoid(q_flux * 2.0 * math.pi * r, r))
    Q_both_walls_MW = 2.0 * Q_one_wall_W / 1e6

    # Peak through-thickness temperature gradient and thermal stress in monolithic SiC
    dT_wall = T[:, 0] - T[:, -1]
    dT_max = float(np.max(dT_wall))
    sigma_th_MPa = (E_SIC * ALPHA_SIC * dT_max / (2.0 * (1.0 - NU_SIC))) / 1e6

    # Radiative heat leak through 40-layer vacuum MLI from 350 K jacket to 30 K REBCO coils
    # Typical space/fusion MLI effective heat flux: ~1.5 W/m^2 across 350 K -> 30 K
    area_coil_face = math.pi * (1.88**2 - 0.66**2)
    Q_cryo_30K_W = 2.0 * area_coil_face * 1.5  # top + bottom coil faces
    # Carnot cryo penalty at 30 K (COP_real ~ 0.25 * 30/(300-30) = 0.028 -> ~36 W_el / W_th)
    P_cryo_wallplug_kW = (Q_cryo_30K_W * 36.0) / 1e3

    return {
        "wall_thickness_mm": wall_thickness * 1e3,
        "r": r,
        "z": z,
        "T": T,
        "T_in_max_K": float(np.max(T[:, 0])),
        "T_in_min_K": float(np.min(T[:, 0])),
        "T_out_max_K": float(np.max(T[:, -1])),
        "dT_wall_max_K": dT_max,
        "q_flux_max_MW_m2": float(np.max(q_flux)) / 1e6,
        "Q_both_walls_MW": Q_both_walls_MW,
        "sigma_th_MPa": sigma_th_MPa,
        "sic_safety_factor": (SIGMA_FLEX_SIC / 1e6) / sigma_th_MPa,
        "Q_cryo_30K_W": Q_cryo_30K_W,
        "P_cryo_wallplug_kW": P_cryo_wallplug_kW,
    }


def analyze_structure() -> dict:
    """Checks tie-rods (5 bar pressure) and magnet support frame (33 MN attraction)."""
    # 1. Internal pressure separating force on disk (r = 0.5..2.0 m)
    area_disk = math.pi * (R_OUT**2 - R_IN**2)
    F_press = P_INT * area_disk  # ~5.89 MN

    # Current CAD: 12 x M28 tie rods (r = 14 mm)
    A_rod_12 = 12 * math.pi * (0.014**2)
    sigma_rods_cad_MPa = (F_press / A_rod_12) / 1e6

    # Redesigned: 24 x M36 Grade 10.9 bolts
    A_rod_24 = 24 * math.pi * (0.018**2)
    sigma_rods_redesign_MPa = (F_press / A_rod_24) / 1e6

    # 2. Magnetic attraction (33 MN between top & bottom REBCO coils, r_mean ~ 1.45 m)
    r_coil_mean = 1.45
    r_col = 2.52
    lever_arm = r_col - r_coil_mean  # 1.07 m cantilever!

    # Current CAD C-frames: 6 ribs, arm 70 mm wide x 80 mm tall, column 110 x 70 mm
    F_per_rib = F_MAG / 6.0
    M_per_rib = F_per_rib * lever_arm
    W_arm_cad = (0.070 * (0.080**2)) / 6.0
    sigma_cframe_cad_MPa = (M_per_rib / W_arm_cad) / 1e6
    sigma_col_cad_MPa = (F_per_rib / (0.110 * 0.070)) / 1e6

    # Redesign A: 12 deep box-section radial spider beams (h=480 mm, b=240 mm, t=35 mm)
    h_b, b_b, t_b = 0.480, 0.240, 0.035
    I_box = (b_b * h_b**3 - (b_b - 2 * t_b) * (h_b - 2 * t_b)**3) / 12.0
    W_box = I_box / (h_b / 2.0)
    M_12 = (F_MAG / 12.0) * lever_arm
    sigma_box_12_MPa = (M_12 / W_box) / 1e6

    # Redesign B (cleanest): Internal axial compression ring at r = 2.15 m (t = 35 mm, 316LN steel)
    # + central hub compression tube at r = 0.42 m (t = 25 mm) -> eliminates the 1.07 m cantilever!
    A_ring_outer = 2.0 * math.pi * 2.15 * 0.035
    A_ring_inner = 2.0 * math.pi * 0.42 * 0.025
    sigma_comp_ring_MPa = (F_MAG / (A_ring_outer + A_ring_inner)) / 1e6

    return {
        "F_pressure_MN": F_press / 1e6,
        "F_magnetic_MN": F_MAG / 1e6,
        "tie_rods_cad_12xM28_MPa": sigma_rods_cad_MPa,
        "tie_rods_redesign_24xM36_MPa": sigma_rods_redesign_MPa,
        "cframe_cad_col_tension_MPa": sigma_col_cad_MPa,
        "cframe_cad_arm_bending_MPa": sigma_cframe_cad_MPa,
        "redesign_12x_box_beam_MPa": sigma_box_12_MPa,
        "redesign_compression_rings_MPa": sigma_comp_ring_MPa,
        "yield_316LN_MPa": SIGMA_Y_316LN / 1e6,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    th_48 = solve_2d_sic_wall(wall_thickness=0.048)
    th_08 = solve_2d_sic_wall(wall_thickness=0.008)
    st = analyze_structure()

    # Sweep SiC wall thickness (5 mm -> 50 mm) to find safe thermal stress window
    t_grid_mm = np.linspace(5.0, 50.0, 19)
    sig_grid = []
    q_grid = []
    for t_mm in t_grid_mm:
        res = solve_2d_sic_wall(wall_thickness=float(t_mm) / 1e3)
        sig_grid.append(res["sigma_th_MPa"])
        q_grid.append(res["Q_both_walls_MW"])

    print("=" * 82)
    print("BRANCH E - 2D THERMAL + STRUCTURAL STRESS CHECK (CAD GEOMETRY VS REAL LOADS)")
    print("=" * 82)
    print("\n[1] 2D Axisymmetric Thermal Analysis (SiC Ceramic Wall, 1820->1420 K recovery T):")
    print(f"  Current CAD wall (48 mm monolithic SiC):")
    print(f"    T_in max = {th_48['T_in_max_K']:.0f} K | T_out max = {th_48['T_out_max_K']:.0f} K | dT = {th_48['dT_wall_max_K']:.0f} K")
    print(f"    Heat loss (both walls) = {th_48['Q_both_walls_MW']:.2f} MW_th | Peak q = {th_48['q_flux_max_MW_m2']:.2f} MW/m2")
    print(f"    Thermal stress = {th_48['sigma_th_MPa']:.0f} MPa vs SiC limit 350 MPa -> SF = {th_48['sic_safety_factor']:.2f} (CRACKS)")
    sf08_tag = "SAFE" if th_08["sic_safety_factor"] >= 1.2 else "MARGINAL/FAIL"
    print(f"  Redesigned thin cooled SiC/SiC tile wall (8 mm):")
    print(f"    T_in max = {th_08['T_in_max_K']:.0f} K | T_out max = {th_08['T_out_max_K']:.0f} K | dT = {th_08['dT_wall_max_K']:.0f} K")
    print(f"    Heat loss (both walls) = {th_08['Q_both_walls_MW']:.2f} MW_th")
    print(f"    Thermal stress = {th_08['sigma_th_MPa']:.0f} MPa vs SiC limit 350 MPa -> SF = {th_08['sic_safety_factor']:.2f} ({sf08_tag})")
    print(f"  Cryostat heat leak (40-layer vacuum MLI, 350 K -> 30 K):")
    print(f"    Q_cryo = {th_48['Q_cryo_30K_W']:.1f} W at 30 K -> wall-plug cryo power = {th_48['P_cryo_wallplug_kW']:.2f} kW (negligible)")

    print("\n[2] Structural Stress Analysis (5 bar gas pressure + 33 MN REBCO coil attraction):")
    print(f"  Gas separating force (5 bar):  {st['F_pressure_MN']:.2f} MN")
    print(f"    CAD 12 x M28 tie rods:       {st['tie_rods_cad_12xM28_MPa']:.0f} MPa (above Grade 8.8 yield 640 MPa)")
    print(f"    Redesign 24 x M36 Gr 10.9:   {st['tie_rods_redesign_24xM36_MPa']:.0f} MPa (SF = {940/st['tie_rods_redesign_24xM36_MPa']:.1f}x, SAFE)")
    print(f"  Magnet attraction (d_field):   {st['F_magnetic_MN']:.1f} MN (~3,365 metric tons)")
    print(f"    CAD 6 x C-frames (70x80 mm): {st['cframe_cad_arm_bending_MPa']:.0f} MPa bending (FAILS)")
    print(f"    Redesign A (12 box beams):   {st['redesign_12x_box_beam_MPa']:.0f} MPa bending (SF = {500/st['redesign_12x_box_beam_MPa']:.1f}x in 316LN)")
    print(f"    Redesign B (comp. rings):    {st['redesign_compression_rings_MPa']:.0f} MPa pure compression (SF = {500/st['redesign_compression_rings_MPa']:.1f}x, SAFE)")

    # Save JSON summary (exclude 2D arrays)
    summary = {
        "thermal_48mm_cad": {k: v for k, v in th_48.items() if k not in ("r", "z", "T")},
        "thermal_8mm_tiles": {k: v for k, v in th_08.items() if k not in ("r", "z", "T")},
        "structural": st,
    }
    json_path = OUT_DIR / "thermal_structural.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))

    # Panel 1: 2D temperature map in the 48 mm SiC wall
    ax = axes[0]
    R_g, Z_g = np.meshgrid(th_48["r"], th_48["z"] * 1e3)
    cf = ax.contourf(R_g, Z_g, th_48["T"].T, levels=24, cmap="inferno")
    cbar = fig.colorbar(cf, ax=ax)
    cbar.set_label("Temperature [K]")
    ax.set_title("2D SiC Wall Temperature (48 mm CAD)")
    ax.set_xlabel("Radius r [m]")
    ax.set_ylabel("Wall thickness z [mm] (0 = plasma)")

    # Panel 2: Thermal stress & wall heat loss vs SiC thickness
    ax2 = axes[1]
    ax2.plot(t_grid_mm, sig_grid, lw=2.3, color="#d62728", label="Thermal stress [MPa]")
    ax2.axhline(350.0, color="#2ca02c", ls="--", lw=1.6, label="SiC flexural limit (350 MPa)")
    ax2.axvline(48.0, color="#7f7f7f", ls=":", lw=1.4, label="CAD thickness (48 mm)")
    ax2.set_title("SiC Thermal Stress vs Wall Thickness")
    ax2.set_xlabel("SiC wall thickness [mm]")
    ax2.set_ylabel("Peak thermal stress [MPa]")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8)

    # Panel 3: Structural stress comparison (log scale to show C-frame failure vs fixes)
    ax3 = axes[2]
    labels = [
        "CAD 6x C-frame\n(bending)",
        "CAD 12x M28\n(5 bar)",
        "Redesign 24x M36\n(5 bar)",
        "Redesign 12x Box\n(33 MN)",
        "Redesign Comp.\nRings (33 MN)",
    ]
    vals = [
        st["cframe_cad_arm_bending_MPa"],
        st["tie_rods_cad_12xM28_MPa"],
        st["tie_rods_redesign_24xM36_MPa"],
        st["redesign_12x_box_beam_MPa"],
        st["redesign_compression_rings_MPa"],
    ]
    cols = ["#d62728", "#ff7f0e", "#2ca02c", "#1f77b4", "#2ca02c"]
    ax3.bar(range(len(labels)), vals, color=cols, alpha=0.9)
    ax3.set_yscale("log")
    ax3.axhline(500.0, color="black", ls="--", lw=1.4, label="316LN yield (500 MPa)")
    ax3.set_xticks(range(len(labels)))
    ax3.set_xticklabels(labels, fontsize=7.5)
    ax3.set_ylabel("Peak stress [MPa] (log scale)")
    ax3.set_title("Structural Check: 33 MN Magnet + 5 bar Gas")
    ax3.grid(True, axis="y", alpha=0.3)
    ax3.legend(fontsize=8)
    for i, v in enumerate(vals):
        ax3.text(i, v * 1.18, f"{v:.0f}", ha="center", va="bottom", fontsize=8, fontweight="bold")

    fig.tight_layout()
    png_path = OUT_DIR / "thermal_structural.png"
    fig.savefig(png_path, dpi=150)
    plt.close(fig)
    print(f"\nSaved: {json_path}")
    print(f"Saved: {png_path}")


if __name__ == "__main__":
    main()

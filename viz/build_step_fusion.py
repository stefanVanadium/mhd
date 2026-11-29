"""
Presentation-grade parametric 3D STEP assembly (AP214, multi-body, colored)
for Autodesk Fusion: Closed-Cycle Disk-Vortex MHD Generator (Branch A2 / sim03).

Scale: 1:1 in millimeters (mm), matching sims/c_disc_fsi/REZULTATE.md:
  - r_in  = 500 mm, r_out = 2000 mm
  - Smooth Spline ceramic channel profile h(r) = 100 * (r / 500)^(-0.3) mm
  - Central supersonic inlet duct + nosecone + 12 curved swirl vanes
  - Inner cathode (W-Cu) & outer anode (W-Cu) ring electrodes + copper power busbars
  - Outer exhaust collector housing (cutaway 270 deg)
  - Split-pair REBCO superconducting magnet cryostats + 6 structural C-frame ribs
  - 12 perimeter tie-rods with hex nuts

Run:
    uv run --with build123d python viz/build_step_fusion.py
"""

from pathlib import Path
import math
import numpy as np
import build123d as bd


REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "viz" / "cad_fusion"

R_IN = 500.0
R_OUT = 2000.0
H_IN = 100.0
WALL_T = 48.0
FLANGE_OUT = 2240.0
BOLT_R = 2145.0
N_BOLTS = 12


def h_mm(r: float) -> float:
    return H_IN * (r / R_IN) ** (-0.3)


def revolve_smooth_ceramic(is_top: bool, angle_deg: float = 360.0) -> bd.Part:
    """Smooth Spline-profiled ceramic insulator disk (SiC / Al2O3) with bolted flange."""
    rs = np.linspace(R_IN + 48.0, R_OUT - 48.0, 14)
    sign = 1.0 if is_top else -1.0

    inner_curve = [(float(r), sign * h_mm(float(r)) / 2.0) for r in rs]
    outer_curve = [(float(r), sign * (h_mm(float(r)) / 2.0 + WALL_T)) for r in reversed(rs)]

    ho = h_mm(R_OUT) / 2.0
    p_in_start = inner_curve[0]
    p_in_end = inner_curve[-1]
    p_out_start = outer_curve[0]
    p_out_end = outer_curve[-1]

    flange_in = (R_OUT + 42.0, sign * ho)
    flange_tip_in = (FLANGE_OUT, sign * ho)
    flange_tip_out = (FLANGE_OUT, sign * (ho + WALL_T + 24.0))
    flange_step = (R_OUT - 48.0, sign * (ho + WALL_T + 24.0))

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Spline(*inner_curve)
                bd.Line(p_in_end, flange_in)
                bd.Line(flange_in, flange_tip_in)
                bd.Line(flange_tip_in, flange_tip_out)
                bd.Line(flange_tip_out, flange_step)
                bd.Line(flange_step, p_out_start)
                bd.Spline(*outer_curve)
                bd.Line(p_out_end, p_in_start)
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z, revolution_arc=angle_deg)

    part = bp.part
    if angle_deg < 360.0:
        part = part.rotate(bd.Axis.Z, 90.0)

    with bd.BuildPart() as holes:
        with bd.PolarLocations(BOLT_R, N_BOLTS):
            bd.Cylinder(radius=16.0, height=600.0)
    return part - holes.part


def revolve_poly(pts_rz: list[tuple[float, float]], angle_deg: float = 360.0, rot_z: float = 0.0) -> bd.Part:
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(*pts_rz, close=True)
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z, revolution_arc=angle_deg)
    part = bp.part
    if abs(rot_z) > 1e-6:
        part = part.rotate(bd.Axis.Z, rot_z)
    return part


def build_electrodes_and_busbars() -> tuple[bd.Part, bd.Part, bd.Part]:
    """Inner W-Cu cathode rings, outer W-Cu anode rings, and copper power busbars."""
    hi = h_mm(R_IN) / 2.0
    ho = h_mm(R_OUT) / 2.0

    cath_top = revolve_poly([(R_IN, hi), (R_IN + 48.0, hi), (R_IN + 48.0, hi + WALL_T + 8.0), (R_IN, hi + WALL_T + 8.0)])
    cath_bot = revolve_poly([(R_IN, -hi - WALL_T - 8.0), (R_IN + 48.0, -hi - WALL_T - 8.0), (R_IN + 48.0, -hi), (R_IN, -hi)])
    cathode = cath_top + cath_bot

    anod_top = revolve_poly([(R_OUT - 48.0, ho), (R_OUT + 42.0, ho), (R_OUT + 42.0, ho + WALL_T + 8.0), (R_OUT - 48.0, ho + WALL_T + 8.0)])
    anod_bot = revolve_poly([(R_OUT - 48.0, -ho - WALL_T - 8.0), (R_OUT + 42.0, -ho - WALL_T - 8.0), (R_OUT + 42.0, -ho), (R_OUT - 48.0, -ho)])
    anode = anod_top + anod_bot

    # Radial copper busbars exiting cleanly on the -X side (cathode) and +Y/-X side (anode)
    with bd.BuildPart() as bp_bus:
        # Anode busbar terminal block (outer edge at 180 deg)
        with bd.Locations((-2180.0, 0.0, ho + WALL_T + 45.0)):
            bd.Box(380.0, 90.0, 45.0)
        with bd.Locations((-2020.0, 0.0, ho + WALL_T + 15.0)):
            bd.Box(70.0, 90.0, 45.0)
        # Cathode busbar riser + radial feedthrough (at 210 deg)
        with bd.Locations((0.0, 0.0, hi + WALL_T + 85.0)):
            with bd.Locations(bd.Rotation(0, 0, 210)):
                with bd.Locations((1420.0, 0.0, 0.0)):
                    bd.Box(1820.0, 75.0, 40.0)
                with bd.Locations((524.0, 0.0, -45.0)):
                    bd.Box(55.0, 75.0, 95.0)

    return cathode, anode, bp_bus.part


def build_inlet_duct_and_swirl_vanes(n_vanes: int = 12) -> tuple[bd.Part, bd.Part]:
    """Central inlet pipe with bottom flange, smooth nosecone, and 12 curved swirl vanes."""
    hi = h_mm(R_IN) / 2.0

    # Bottom inlet duct wall + mounting flange (smooth bellmouth into disk)
    duct_pts = [
        (360.0, -680.0),
        (520.0, -680.0),
        (520.0, -635.0),
        (415.0, -635.0),
        (415.0, -180.0),
        (500.0, -hi - WALL_T),
        (500.0, -hi),
        (395.0, -hi - 25.0),
        (360.0, -165.0),
    ]
    inlet_duct = revolve_poly(duct_pts, 360.0)

    # Central aerodynamic nosecone deflecting axial Mach-2 gas radially outward
    cone_pts = [
        (0.1, -340.0),
        (160.0, -250.0),
        (260.0, -120.0),
        (350.0, hi),
        (500.0, hi),
        (500.0, hi + WALL_T),
        (0.1, hi + WALL_T + 40.0),
    ]
    nosecone = revolve_poly(cone_pts, 360.0)

    # 12 curved swirl vanes (u_theta / u_r ~ 0.7)
    r_pts = np.linspace(350.0, R_IN - 4.0, 10)
    vane_l, vane_r = [], []
    half_t = 5.5
    for r in r_pts:
        th = 0.68 * (r - 350.0) / (R_IN - 350.0)
        dth = half_t / r
        vane_l.append((float(r * math.cos(th - dth)), float(r * math.sin(th - dth))))
        vane_r.append((float(r * math.cos(th + dth)), float(r * math.sin(th + dth))))
    poly_2d = vane_l + list(reversed(vane_r))

    with bd.BuildPart() as bp_v:
        with bd.BuildSketch(bd.Plane.XY.offset(-hi)):
            with bd.BuildLine():
                bd.Polyline(*poly_2d, close=True)
            bd.make_face()
        bd.extrude(amount=H_IN)
    one_vane = bp_v.part
    vanes = bd.Compound(children=[one_vane.rotate(bd.Axis.Z, i * (360.0 / n_vanes)) for i in range(n_vanes)])

    return inlet_duct + nosecone, vanes


def build_exhaust_collector(angle_deg: float = 270.0) -> bd.Part:
    """Outer annular exhaust diffuser / collector casing feeding the downstream turbine."""
    ho = h_mm(R_OUT) / 2.0
    t = 22.0
    pts = [
        (FLANGE_OUT, -ho - WALL_T - 24.0),
        (FLANGE_OUT + 220.0, -ho - WALL_T - 24.0),
        (FLANGE_OUT + 220.0, ho + WALL_T + 24.0),
        (FLANGE_OUT, ho + WALL_T + 24.0),
        (FLANGE_OUT, ho + WALL_T + 24.0 - t),
        (FLANGE_OUT + 220.0 - t, ho + WALL_T + 24.0 - t),
        (FLANGE_OUT + 220.0 - t, -ho - WALL_T - 24.0 + t),
        (FLANGE_OUT, -ho - WALL_T - 24.0 + t),
    ]
    rot = 90.0 if angle_deg < 360.0 else 0.0
    return revolve_poly(pts, angle_deg, rot_z=rot)


def build_rebco_cryostats_and_frame(cutaway_deg: float = 270.0) -> tuple[bd.Part, bd.Part, bd.Part, bd.Part]:
    """REBCO superconducting coil cryostats (chamfered industrial rings) + 6 C-frame tie ribs."""
    c_top = [
        (680.0, 260.0), (1860.0, 260.0), (1880.0, 280.0), (1880.0, 410.0),
        (1860.0, 430.0), (680.0, 430.0), (660.0, 410.0), (660.0, 280.0),
    ]
    c_bot = [(r, -z) for (r, z) in reversed(c_top)]

    coil_bot = revolve_poly(c_bot, 360.0)
    coil_top_full = revolve_poly(c_top, 360.0)
    coil_top_cut = revolve_poly(c_top, cutaway_deg, rot_z=90.0)

    # 6 structural C-frame ribs (kept outside the 0..90 deg cutaway window in cutaway mode)
    rib_angles = [120.0, 165.0, 210.0, 255.0, 300.0, 345.0]
    ribs = []
    with bd.BuildPart() as bp_rib:
        # Vertical outer column + top & bottom radial arms clasping the REBCO cryostats
        with bd.Locations((2520.0, 0.0, 0.0)):
            bd.Box(110.0, 70.0, 960.0)
        with bd.Locations((1880.0, 0.0, 465.0)):
            bd.Box(1390.0, 70.0, 80.0)
        with bd.Locations((1880.0, 0.0, -465.0)):
            bd.Box(1390.0, 70.0, 80.0)
    one_rib = bp_rib.part
    for ang in rib_angles:
        ribs.append(one_rib.rotate(bd.Axis.Z, ang))
    frame = bd.Compound(children=ribs)

    return coil_bot, coil_top_full, coil_top_cut, frame


def build_tie_rods_with_nuts() -> bd.Part:
    """12 perimeter tie-rods with top/bottom hex nuts."""
    ho = h_mm(R_OUT) / 2.0
    z_nut = ho + WALL_T + 24.0 + 18.0
    with bd.BuildPart() as bp_rods:
        with bd.PolarLocations(BOLT_R, N_BOLTS):
            bd.Cylinder(radius=14.0, height=310.0)
    with bd.BuildPart() as bp_nut:
        with bd.BuildSketch(bd.Plane.XY):
            bd.RegularPolygon(radius=28.0, side_count=6)
        bd.extrude(amount=28.0)
    nut = bp_nut.part
    nuts = []
    for i in range(N_BOLTS):
        ang = 2.0 * math.pi * i / N_BOLTS
        x, y = BOLT_R * math.cos(ang), BOLT_R * math.sin(ang)
        nuts.append(nut.translate((x, y, z_nut - 14.0)))
        nuts.append(nut.translate((x, y, -z_nut - 14.0)))
    return bd.Compound(children=[bp_rods.part, *nuts])


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Building presentation-grade smooth BREP STEP assemblies (1:1 mm)...")

    disk_bot = revolve_smooth_ceramic(is_top=False, angle_deg=360.0)
    disk_top_full = revolve_smooth_ceramic(is_top=True, angle_deg=360.0)
    disk_top_cut = revolve_smooth_ceramic(is_top=True, angle_deg=270.0)

    cathode, anode, busbars = build_electrodes_and_busbars()
    inlet_duct, swirl_vanes = build_inlet_duct_and_swirl_vanes(12)
    collector_full = build_exhaust_collector(360.0)
    collector_cut = build_exhaust_collector(270.0)
    coil_bot, coil_top_full, coil_top_cut, c_frame = build_rebco_cryostats_and_frame(270.0)
    tie_rods = build_tie_rods_with_nuts()

    # Clean labels & industrial colors for Autodesk Fusion
    disk_bot.label = "01_Ceramic_Disk_Bottom_SiC"
    disk_bot.color = bd.Color(0.32, 0.35, 0.40)

    disk_top_full.label = "02_Ceramic_Disk_Top_Full_SiC"
    disk_top_full.color = bd.Color(0.42, 0.45, 0.50)

    disk_top_cut.label = "02_Ceramic_Disk_Top_Cutaway_SiC"
    disk_top_cut.color = bd.Color(0.42, 0.45, 0.50)

    cathode.label = "03_Cathode_Ring_Inner_WCu"
    cathode.color = bd.Color(0.78, 0.34, 0.16)

    anode.label = "04_Anode_Ring_Outer_WCu"
    anode.color = bd.Color(0.84, 0.64, 0.14)

    busbars.label = "05_Power_Busbars_Copper"
    busbars.color = bd.Color(0.85, 0.42, 0.20)

    inlet_duct.label = "06_Supersonic_Inlet_Duct_Nosecone"
    inlet_duct.color = bd.Color(0.55, 0.58, 0.62)

    swirl_vanes.label = "07_Swirl_Guide_Vanes_12x"
    swirl_vanes.color = bd.Color(0.72, 0.74, 0.78)

    collector_full.label = "08_Exhaust_Collector_Full"
    collector_full.color = bd.Color(0.28, 0.30, 0.34)

    collector_cut.label = "08_Exhaust_Collector_Cutaway"
    collector_cut.color = bd.Color(0.28, 0.30, 0.34)

    coil_bot.label = "09_REBCO_Cryostat_Bottom"
    coil_bot.color = bd.Color(0.10, 0.38, 0.72)

    coil_top_full.label = "10_REBCO_Cryostat_Top_Full"
    coil_top_full.color = bd.Color(0.10, 0.38, 0.72)

    coil_top_cut.label = "10_REBCO_Cryostat_Top_Cutaway"
    coil_top_cut.color = bd.Color(0.10, 0.38, 0.72)

    c_frame.label = "11_Magnet_Support_CFrame_6x"
    c_frame.color = bd.Color(0.22, 0.24, 0.27)

    tie_rods.label = "12_Perimeter_TieRods_HexNuts_12x"
    tie_rods.color = bd.Color(0.65, 0.67, 0.70)

    asm_full = bd.Compound(
        label="MHD_Disk_Vortex_Full",
        children=[disk_bot, disk_top_full, cathode, anode, busbars, inlet_duct, swirl_vanes, collector_full, coil_bot, coil_top_full, c_frame, tie_rods],
    )
    full_path = OUT_DIR / "MHD_Disk_Vortex_Full.step"
    bd.export_step(asm_full, str(full_path))

    asm_cut = bd.Compound(
        label="MHD_Disk_Vortex_Cutaway",
        children=[disk_bot, disk_top_cut, cathode, anode, busbars, inlet_duct, swirl_vanes, collector_cut, coil_bot, coil_top_cut, c_frame, tie_rods],
    )
    cut_path = OUT_DIR / "MHD_Disk_Vortex_Cutaway.step"
    bd.export_step(asm_cut, str(cut_path))

    print("Exported smooth STEP AP214 assemblies:")
    print(f"  - {full_path} ({full_path.stat().st_size / 1024:.0f} KB)")
    print(f"  - {cut_path} ({cut_path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()

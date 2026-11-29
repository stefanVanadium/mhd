"""
Presentation-grade parametric 3D STEP assembly (AP214, multi-body, colored)
for Autodesk Fusion: Closed-Cycle Disk-Vortex MHD Generator (Branch A2 / sim03 + e_structure).

Scale: 1:1 in millimeters (mm):
  - r_in  = 500 mm, r_out = 2000 mm
  - Smooth Spline ceramic channel profile h(r) = 100 * (r / 500)^(-0.3) mm
  - Central supersonic inlet duct + nosecone + 12 curved swirl vanes
  - Inner cathode (W-Cu) & outer anode (W-Cu) ring electrodes + copper power busbars
  - Outer exhaust collector housing + tangential exhaust outlet pipe
  - Split-pair REBCO superconducting magnet cryostats
  - Structurally verified 316LN axial compression rings (61 MPa at 33 MN, SF = 8.2x)
  - 24 x M36 Grade 10.9 perimeter tie-rods with hex nuts (241 MPa at 5 bar, SF = 3.9x)
  - Laboratory vacuum enclosure shell (`13_Enclosure_*`), curved glass viewport
    (`14_Viewport_Glass`), and circular floor plinth (`15_Plinth_*`)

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
N_BOLTS = 24


def h_mm(r: float) -> float:
    return H_IN * (r / R_IN) ** (-0.3)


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


def revolve_smooth_ceramic(is_top: bool, angle_deg: float = 360.0) -> bd.Part:
    """Smooth Spline-profiled ceramic insulator disk (SiC / Al2O3) with bolted flange."""
    rs = np.linspace(R_IN + 48.0, R_OUT - 48.0, 14)
    sign = 1.0 if is_top else -1.0

    inner_curve = [(float(r), sign * h_mm(float(r)) / 2.0) for r in rs]
    outer_curve = [(float(r), sign * (h_mm(float(r)) / 2.0 + WALL_T)) for r in reversed(rs)]

    ho = h_mm(R_OUT) / 2.0
    flange_in = (R_OUT + 42.0, sign * ho)
    flange_tip_in = (FLANGE_OUT, sign * ho)
    flange_tip_out = (FLANGE_OUT, sign * (ho + WALL_T + 24.0))
    flange_step = (R_OUT - 48.0, sign * (ho + WALL_T + 24.0))

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Spline(*inner_curve)
                bd.Line(inner_curve[-1], flange_in)
                bd.Line(flange_in, flange_tip_in)
                bd.Line(flange_tip_in, flange_tip_out)
                bd.Line(flange_tip_out, flange_step)
                bd.Line(flange_step, outer_curve[0])
                bd.Spline(*outer_curve)
                bd.Line(outer_curve[-1], inner_curve[0])
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z, revolution_arc=angle_deg)

    part = bp.part
    if angle_deg < 360.0:
        part = part.rotate(bd.Axis.Z, 90.0)

    with bd.BuildPart() as holes:
        with bd.PolarLocations(BOLT_R, N_BOLTS):
            bd.Cylinder(radius=19.0, height=600.0)
    return part - holes.part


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

    with bd.BuildPart() as bp_bus:
        # Anode busbar terminal block exiting on -X side
        with bd.Locations((-2320.0, 0.0, ho + WALL_T + 45.0)):
            bd.Box(640.0, 95.0, 45.0)
        with bd.Locations((-2020.0, 0.0, ho + WALL_T + 15.0)):
            bd.Box(70.0, 95.0, 45.0)
        # Cathode busbar riser + radial feedthrough at 210 deg
        with bd.Locations((0.0, 0.0, hi + WALL_T + 85.0)):
            with bd.Locations(bd.Rotation(0, 0, 210)):
                with bd.Locations((1540.0, 0.0, 0.0)):
                    bd.Box(2060.0, 75.0, 40.0)
                with bd.Locations((524.0, 0.0, -45.0)):
                    bd.Box(55.0, 75.0, 95.0)

    return cathode, anode, bp_bus.part


def build_inlet_duct_and_swirl_vanes(n_vanes: int = 12) -> tuple[bd.Part, bd.Part]:
    """Central inlet pipe with bottom flange, aerodynamic nosecone, and 12 curved swirl vanes."""
    hi = h_mm(R_IN) / 2.0

    duct_pts = [
        (360.0, -760.0),
        (520.0, -760.0),
        (520.0, -715.0),
        (415.0, -715.0),
        (415.0, -180.0),
        (500.0, -hi - WALL_T),
        (500.0, -hi),
        (395.0, -hi - 25.0),
        (360.0, -165.0),
    ]
    inlet_duct = revolve_poly(duct_pts, 360.0)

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
    """Outer annular exhaust diffuser casing + tangential outlet nozzle toward downstream turbine."""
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
    ring = revolve_poly(pts, angle_deg, rot_z=rot)

    # Tangential exhaust stub pipe exiting on the -Y side (270 deg)
    with bd.BuildPart() as bp_out:
        with bd.Locations((0.0, -2520.0, 0.0)):
            with bd.Locations(bd.Rotation(90, 0, 0)):
                bd.Cylinder(radius=165.0, height=560.0)
        with bd.Locations((0.0, -2800.0, 0.0)):
            with bd.Locations(bd.Rotation(90, 0, 0)):
                bd.Cylinder(radius=225.0, height=40.0)
        with bd.Locations((0.0, -2540.0, 0.0)):
            with bd.Locations(bd.Rotation(90, 0, 0)):
                bd.Cylinder(radius=135.0, height=620.0, mode=bd.Mode.SUBTRACT)

    return bd.Compound(children=[ring, bp_out.part])


def build_rebco_cryostats(cutaway_deg: float = 270.0) -> tuple[bd.Part, bd.Part, bd.Part]:
    """Chamfered REBCO superconducting coil cryostats (top & bottom)."""
    c_top = [
        (680.0, 260.0), (1860.0, 260.0), (1880.0, 280.0), (1880.0, 410.0),
        (1860.0, 430.0), (680.0, 430.0), (660.0, 410.0), (660.0, 280.0),
    ]
    c_bot = [(r, -z) for (r, z) in reversed(c_top)]

    coil_bot = revolve_poly(c_bot, 360.0)
    coil_top_full = revolve_poly(c_top, 360.0)
    coil_top_cut = revolve_poly(c_top, cutaway_deg, rot_z=90.0)
    return coil_bot, coil_top_full, coil_top_cut


def build_compression_rings(angle_deg: float = 360.0) -> bd.Part:
    """
    Structurally verified 316LN steel axial compression rings from sims/e_structure/:
    - Outer compression cylinder at r = 1900..1940 mm spanning between the two REBCO cryostats
      (holds 33 MN magnetic attraction in pure compression at ~61 MPa, SF = 8.2x)
    - Inner hub compression sleeve at r = 420..445 mm
    """
    outer_ring_pts = [
        (1885.0, -260.0), (1925.0, -260.0), (1925.0, 260.0), (1885.0, 260.0),
    ]
    # Cut slots around the disk height (-125..+125 mm) replaced by 12 vertical compression columns
    # so the disk flange sits cleanly while axial force transfers straight between cryostats
    rot = 90.0 if angle_deg < 360.0 else 0.0
    upper_collar = revolve_poly([(1885.0, 125.0), (1940.0, 125.0), (1940.0, 265.0), (1885.0, 265.0)], angle_deg, rot_z=rot)
    lower_collar = revolve_poly([(1885.0, -265.0), (1940.0, -265.0), (1940.0, -125.0), (1885.0, -125.0)], 360.0)
    inner_sleeve = revolve_poly([(420.0, -265.0), (448.0, -265.0), (448.0, -125.0), (420.0, -125.0)], 360.0)

    # Outer structural compression cylinder just outside the exhaust collector (r = 2465..2500 mm)
    # with top/bottom load-transfer rings bridging to the REBCO cryostats
    shell_pts = [
        (1860.0, 430.0), (2505.0, 430.0), (2505.0, -430.0), (1860.0, -430.0),
        (1860.0, -390.0), (2465.0, -390.0), (2465.0, 390.0), (1860.0, 390.0),
    ]
    outer_comp_shell = revolve_poly(shell_pts, angle_deg, rot_z=rot)

    return bd.Compound(children=[upper_collar, lower_collar, inner_sleeve, outer_comp_shell])


def build_tie_rods_24xM36() -> bd.Part:
    """24 x M36 Grade 10.9 perimeter tie-rods with hex nuts (241 MPa at 5 bar, SF = 3.9x)."""
    ho = h_mm(R_OUT) / 2.0
    z_nut = ho + WALL_T + 24.0 + 20.0
    with bd.BuildPart() as bp_rods:
        with bd.PolarLocations(BOLT_R, N_BOLTS):
            bd.Cylinder(radius=18.0, height=320.0)
    with bd.BuildPart() as bp_nut:
        with bd.BuildSketch(bd.Plane.XY):
            bd.RegularPolygon(radius=34.0, side_count=6)
        bd.extrude(amount=32.0)
    nut = bp_nut.part
    nuts = []
    for i in range(N_BOLTS):
        ang = 2.0 * math.pi * i / N_BOLTS
        x, y = BOLT_R * math.cos(ang), BOLT_R * math.sin(ang)
        nuts.append(nut.translate((x, y, z_nut - 16.0)))
        nuts.append(nut.translate((x, y, -z_nut - 16.0)))
    return bd.Compound(children=[bp_rods.part, *nuts])


def build_enclosure_viewport_plinth(cutaway: bool = True) -> tuple[bd.Part, bd.Part, bd.Part]:
    """
    13_Enclosure_Cryostat_Shell: sleek chamfered laboratory vacuum vessel + 4 cryo turrets + HV box.
    14_Viewport_Glass: curved clear glass panel spanning the viewing window.
    15_Plinth_Base: heavy circular floor pedestal with 8 mounting feet.
    """
    # Enclosure outer shell profile (r = 2580..2650 mm, z = -540..+540 mm, beveled top & bottom caps)
    enc_pts = [
        (560.0, 540.0), (2420.0, 540.0), (2650.0, 420.0), (2650.0, -420.0),
        (2420.0, -540.0), (560.0, -540.0), (560.0, -495.0), (2395.0, -495.0),
        (2595.0, -390.0), (2595.0, 390.0), (2395.0, 495.0), (560.0, 495.0),
    ]
    # Stepped cutaway (250 deg shell -> 110 deg open window from -10 to +100 deg)
    enc_arc = 250.0 if cutaway else 360.0
    enc_rot = 100.0 if cutaway else 0.0
    shell = revolve_poly(enc_pts, enc_arc, rot_z=enc_rot)

    # 4 cryogenic feedthrough turrets on top cap (outside cutaway window)
    turrets = []
    for ang_deg in [135.0, 195.0, 255.0, 315.0]:
        rad = math.radians(ang_deg)
        tx, ty = 1550.0 * math.cos(rad), 1550.0 * math.sin(rad)
        with bd.BuildPart() as bp_t:
            with bd.Locations((tx, ty, 610.0)):
                bd.Cylinder(radius=110.0, height=160.0)
            with bd.Locations((tx, ty, 695.0)):
                bd.Cylinder(radius=145.0, height=30.0)
        turrets.append(bp_t.part)

    # HV power busbar junction box on -X side
    with bd.BuildPart() as bp_hv:
        with bd.Locations((-2720.0, 0.0, 140.0)):
            bd.Box(260.0, 440.0, 360.0)
    enclosure = bd.Compound(children=[shell, *turrets, bp_hv.part])

    # 14_Viewport_Glass: curved clear glass window covering the cutaway opening (108 deg)
    glass_pts = [
        (2610.0, -370.0), (2635.0, -370.0), (2635.0, 370.0), (2610.0, 370.0),
    ]
    viewport_glass = revolve_poly(glass_pts, 106.0, rot_z=-8.0)

    # 15_Plinth_Base: heavy circular pedestal ring + 8 mounting pads sitting on z = -760 mm
    plinth_pts = [
        (1650.0, -760.0), (2620.0, -760.0), (2620.0, -700.0), (2520.0, -680.0),
        (2460.0, -540.0), (1750.0, -540.0), (1700.0, -680.0), (1650.0, -700.0),
    ]
    plinth_ring = revolve_poly(plinth_pts, 360.0)
    feet = []
    with bd.BuildPart() as bp_foot:
        with bd.Locations((2660.0, 0.0, -730.0)):
            bd.Box(240.0, 220.0, 60.0)
    one_foot = bp_foot.part
    for i in range(8):
        feet.append(one_foot.rotate(bd.Axis.Z, i * 45.0 + 22.5))
    plinth = bd.Compound(children=[plinth_ring, *feet])

    return enclosure, viewport_glass, plinth


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Building V3 industrial STEP assemblies (smooth spline + compression rings + enclosure)...")

    disk_bot = revolve_smooth_ceramic(is_top=False, angle_deg=360.0)
    disk_top_full = revolve_smooth_ceramic(is_top=True, angle_deg=360.0)
    disk_top_cut = revolve_smooth_ceramic(is_top=True, angle_deg=270.0)

    cathode, anode, busbars = build_electrodes_and_busbars()
    inlet_duct, swirl_vanes = build_inlet_duct_and_swirl_vanes(12)
    collector_full = build_exhaust_collector(360.0)
    collector_cut = build_exhaust_collector(270.0)
    coil_bot, coil_top_full, coil_top_cut = build_rebco_cryostats(270.0)
    comp_rings_full = build_compression_rings(360.0)
    comp_rings_cut = build_compression_rings(270.0)
    tie_rods = build_tie_rods_24xM36()
    enclosure_cut, viewport_glass, plinth = build_enclosure_viewport_plinth(cutaway=True)
    enclosure_full, _, _ = build_enclosure_viewport_plinth(cutaway=False)

    # Labels & AP214 colors (matching Claude's capture_views.py naming contract)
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

    comp_rings_full.label = "11_Compression_Rings_316LN_Full"
    comp_rings_full.color = bd.Color(0.45, 0.48, 0.52)

    comp_rings_cut.label = "11_Compression_Rings_316LN_Cutaway"
    comp_rings_cut.color = bd.Color(0.45, 0.48, 0.52)

    tie_rods.label = "12_Perimeter_TieRods_24xM36"
    tie_rods.color = bd.Color(0.68, 0.70, 0.74)

    enclosure_cut.label = "13_Enclosure_Cryostat_Shell_Cutaway"
    enclosure_cut.color = bd.Color(0.86, 0.88, 0.90)

    enclosure_full.label = "13_Enclosure_Cryostat_Shell_Full"
    enclosure_full.color = bd.Color(0.86, 0.88, 0.90)

    viewport_glass.label = "14_Viewport_Glass"
    viewport_glass.color = bd.Color(0.65, 0.85, 0.95, 0.35)

    plinth.label = "15_Plinth_Base"
    plinth.color = bd.Color(0.18, 0.20, 0.23)

    # 1. Full assembly (closed core + optional outer enclosure, for Fusion FEA)
    asm_full = bd.Compound(
        label="MHD_Disk_Vortex_Full",
        children=[
            disk_bot, disk_top_full, cathode, anode, busbars, inlet_duct, swirl_vanes,
            collector_full, coil_bot, coil_top_full, comp_rings_full, tie_rods,
            enclosure_full, plinth,
        ],
    )
    full_path = OUT_DIR / "MHD_Disk_Vortex_Full.step"
    bd.export_step(asm_full, str(full_path))

    # 2. Cutaway showcase assembly (stepped cutaway + glass viewport + plinth, for photorealistic Render)
    asm_cut = bd.Compound(
        label="MHD_Disk_Vortex_Cutaway",
        children=[
            disk_bot, disk_top_cut, cathode, anode, busbars, inlet_duct, swirl_vanes,
            collector_cut, coil_bot, coil_top_cut, comp_rings_cut, tie_rods,
            enclosure_cut, viewport_glass, plinth,
        ],
    )
    cut_path = OUT_DIR / "MHD_Disk_Vortex_Cutaway.step"
    bd.export_step(asm_cut, str(cut_path))

    print("Exported V3 STEP AP214 assemblies:")
    print(f"  - {full_path} ({full_path.stat().st_size / 1024:.0f} KB)")
    print(f"  - {cut_path} ({cut_path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()

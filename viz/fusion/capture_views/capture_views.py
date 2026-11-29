"""Fusion script: import the disc generator STEP, give each part a material look, save 4K views.

Run inside Autodesk Fusion: Utilities > Scripts and Add-Ins > "+" > pick this folder > Run.
The STEP file has to sit in this folder (MHD_Disk_Vortex_Cutaway.step, made by viz/build_step_fusion.py).
Images go to ./renders next to the script; if the folder is not writable (network share),
they go to Desktop/mhd_renders. A log of what was applied and saved goes next to the images.
"""
import math
import os
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.realpath(__file__))
STEP_NAME = "MHD_Disk_Vortex_Cutaway.step"
WIDTH, HEIGHT = 3840, 2160

# Part names in the STEP (viz/build_step_fusion.py) -> appearance names to try, first match wins.
LOOKS = [
    (("viewportglass", "glass"), ("Glass - Clear", "Glass - Light", "Glass")),
    (("enclosure", "housing"), ("Paint - Metal Flake (Graphite)", "Paint - Enamel Glossy (Black)", "Aluminum - Anodized Glossy (Black)")),
    (("plinth", "base"), ("Steel - Satin", "Paint - Enamel Matte (Gray)")),
    (("compression",), ("Steel - Polished", "Steel - Satin")),
    (("rebco", "cryostat"), ("Aluminum - Anodized Blue", "Anodized Blue", "Paint - Enamel Glossy (Blue)")),
    (("wcu", "cathode", "anode"), ("Tungsten", "Steel - Satin", "Steel - Brushed")),
    (("busbar", "copper"), ("Copper - Polished", "Copper - Satin", "Copper")),
    (("sic", "ceramic"), ("Ceramic - Matte (Gray)", "Ceramic - Glossy (Gray)", "Plastic - Matte (Gray)")),
    (("swirl", "vane", "inlet", "nosecone"), ("Titanium - Polished", "Titanium - Satin", "Steel - Polished")),
    (("exhaust", "collector"), ("Steel - Satin", "Steel - Brushed")),
    (("cframe", "support"), ("Paint - Enamel Glossy (Yellow)", "Paint - Metal Flake (Yellow)", "Steel - Satin")),
    (("tierod", "nut"), ("Steel - Polished", "Steel - Satin")),
]

log = []


def find_appearance(app, design, names):
    for wanted in names:
        cached = design.appearances.itemByName(wanted)
        if cached:
            return cached
        for lib in app.materialLibraries:
            for i in range(lib.appearances.count):
                a = lib.appearances.item(i)
                if a.name == wanted:
                    return design.appearances.addByCopy(a, a.name)
    # looser pass: first library appearance whose name contains the first wanted word
    key = names[0].split(" ")[0].lower()
    for lib in app.materialLibraries:
        for i in range(lib.appearances.count):
            a = lib.appearances.item(i)
            if key in a.name.lower():
                return design.appearances.addByCopy(a, a.name)
    return None


def all_bodies(root):
    for b in root.bRepBodies:
        yield b, b.name
    for occ in root.allOccurrences:
        # fullPathName carries the parent part name; STEP sub-assemblies import as "COMPOUND"
        for b in occ.bRepBodies:
            yield b, f"{occ.fullPathName} {b.name}"


def apply_looks(app, design):
    cache = {}
    for body, label in all_bodies(design.rootComponent):
        low = label.lower().replace("_", "").replace("-", "")
        for keys, names in LOOKS:
            if any(k in low for k in keys):
                if names not in cache:
                    cache[names] = find_appearance(app, design, names)
                look = cache[names]
                if look:
                    body.appearance = look
                    log.append(f"{label}: {look.name}")
                else:
                    log.append(f"{label}: no appearance found among {names}")
                break
        else:
            log.append(f"{label}: no rule, left as imported")


def box_of(design, words):
    """Bounding box (cm) of the bodies whose name contains one of the words; None if none match."""
    box = None
    for body, label in all_bodies(design.rootComponent):
        low = label.lower().replace("_", "")
        if any(w in low for w in words):
            bb = body.boundingBox
            if box is None:
                box = adsk.core.BoundingBox3D.create(bb.minPoint, bb.maxPoint)
            else:
                box.combine(bb)
    return box


def set_lid(design, visible):
    """Show or hide what covers the disc: enclosure, glass, top cryostat, top plate, frames."""
    # importToTarget nests the STEP parts one level down, so walk every occurrence
    hidden = 0
    for occ in design.rootComponent.allOccurrences:
        low = occ.name.lower().replace("_", "")
        if any(w in low for w in ("top", "cframe", "enclosure", "glass")):
            occ.isLightBulbOn = visible
            hidden += 1
    log.append(f"lid {'shown' if visible else 'hidden'}: {hidden} parts")


def center_size(bb):
    c = adsk.core.Point3D.create((bb.minPoint.x + bb.maxPoint.x) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2,
                                 (bb.minPoint.z + bb.maxPoint.z) / 2)
    s = max(bb.maxPoint.x - bb.minPoint.x, bb.maxPoint.y - bb.minPoint.y, bb.maxPoint.z - bb.minPoint.z)
    return c, s


def shoot(app, out_dir, name, target, direction, extent, up=(0, 0, 1)):
    vp = app.activeViewport
    cam = vp.camera
    cam.isSmoothTransition = False
    n = math.sqrt(sum(d * d for d in direction))
    dist = 4.0 * extent
    cam.target = target
    cam.eye = adsk.core.Point3D.create(target.x + direction[0] / n * dist, target.y + direction[1] / n * dist,
                                       target.z + direction[2] / n * dist)
    cam.upVector = adsk.core.Vector3D.create(*up)
    cam.isFitView = False
    cam.viewExtents = extent
    vp.camera = cam
    vp.refresh()
    adsk.doEvents()
    path = os.path.join(out_dir, f"{name}.png")
    ok = vp.saveAsImageFile(path, WIDTH, HEIGHT)
    log.append(f"view {name}: {'saved ' + path if ok else 'FAILED to save'}")


def part_occurrences(design):
    """The numbered parts of the STEP (01_... to 15_...), wherever the import nested them."""
    return [o for o in design.rootComponent.allOccurrences if o.name[:2].isdigit() and o.name[2] == "_"]


def explode(design, c, s, factor):
    """Move every part away from the mid-plane in proportion to its height. Returns the undo list."""
    undo = []
    for occ in part_occurrences(design):
        bb = occ.boundingBox
        zc = 0.5 * (bb.minPoint.z + bb.maxPoint.z)
        dz = (zc - c.z) * factor
        if abs(dz) < 1e-6:
            continue
        try:
            m = occ.transform2
            undo.append((occ, m.copy()))
            m.translation = adsk.core.Vector3D.create(m.translation.x, m.translation.y, m.translation.z + dz)
            occ.transform2 = m
        except Exception as e:
            log.append(f"explode: could not move {occ.name}: {e}")
    return undo


def turntable(app, out_dir, folder, c, extent, frames, elevation_deg, width=1920, height=1080):
    os.makedirs(os.path.join(out_dir, folder), exist_ok=True)
    el = math.radians(elevation_deg)
    saved = 0
    for i in range(frames):
        az = 2 * math.pi * i / frames
        d = (math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))
        vp = app.activeViewport
        cam = vp.camera
        cam.isSmoothTransition = False
        dist = 4.0 * extent
        cam.target = c
        cam.eye = adsk.core.Point3D.create(c.x + d[0] * dist, c.y + d[1] * dist, c.z + d[2] * dist)
        cam.upVector = adsk.core.Vector3D.create(0, 0, 1)
        cam.isFitView = False
        cam.viewExtents = extent
        vp.camera = cam
        vp.refresh()
        adsk.doEvents()
        if vp.saveAsImageFile(os.path.join(out_dir, folder, f"frame_{i:02d}.png"), width, height):
            saved += 1
    log.append(f"turntable {folder}: {saved}/{frames} frames saved")


def output_dir():
    d = os.path.join(HERE, "renders")
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".write_test")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        return d
    except OSError as e:
        log.append(f"cannot write next to the script ({e}); using the Desktop")
        d = os.path.join(os.path.expanduser("~"), "Desktop", "mhd_renders")
        os.makedirs(d, exist_ok=True)
        return d


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        step = os.path.join(HERE, STEP_NAME)
        if not os.path.exists(step):
            ui.messageBox(f"STEP file not found:\n{step}\n\nCopy {STEP_NAME} into the script folder.")
            return
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        opts = app.importManager.createSTEPImportOptions(step)
        app.importManager.importToTarget(opts, design.rootComponent)
        adsk.doEvents()
        design.rootComponent.isOriginFolderLightBulbOn = False

        apply_looks(app, design)
        app.activeViewport.visualStyle = adsk.core.VisualStyles.ShadedVisualStyle

        out_dir = output_dir()
        c, s = center_size(design.rootComponent.boundingBox)
        shoot(app, out_dir, "01_hero_iso", c, (1.2, -1.6, 0.9), 0.75 * s)
        shoot(app, out_dir, "02_low_angle", c, (1.8, -1.0, 0.35), 0.75 * s)
        shoot(app, out_dir, "03_top", c, (0, 0, 1), 0.65 * s, up=(0, 1, 0))
        shoot(app, out_dir, "04_side_section", c, (0, -1, 0.02), 0.65 * s)

        # lid off: the inside of the disc, the swirl vanes and both electrode rings
        set_lid(design, False)
        shoot(app, out_dir, "05_lid_off_iso", c, (1.2, -1.6, 1.2), 0.7 * s)
        shoot(app, out_dir, "06_lid_off_top", c, (0, 0, 1), 0.6 * s, up=(0, 1, 0))
        ring = box_of(design, ("anode",))
        if ring:
            cr, sr = center_size(ring)
            mid = adsk.core.Point3D.create(cr.x, cr.y, cr.z)
            shoot(app, out_dir, "07_inlet_swirl_vanes", mid, (0.8, -1.0, 1.4), 0.32 * sr)
            # the cutaway removes the +x/+y quadrant; look at its y = 0 cut face near the anode ring,
            # where the disc, both electrodes, the busbars and the cryostats show in section
            R = 0.5 * sr
            edge = adsk.core.Point3D.create(cr.x + 0.9 * R, cr.y, cr.z)
            set_lid(design, True)
            shoot(app, out_dir, "08_section_at_anode", edge, (0.35, 1.0, 0.45), 0.45 * R)
            set_lid(design, False)
        else:
            log.append("views 07-08: skipped, no anode part found to place the camera")
        app.activeViewport.visualStyle = adsk.core.VisualStyles.ShadedWithVisibleEdgesOnlyVisualStyle
        shoot(app, out_dir, "09_lid_off_iso_edges", c, (1.2, -1.6, 1.2), 0.7 * s)
        set_lid(design, True)

        # more angles: orthographic elevations, close-ups of the enclosure, exploded view, turntables
        app.activeViewport.visualStyle = adsk.core.VisualStyles.ShadedVisualStyle
        set_lid(design, True)
        vp = app.activeViewport
        cam = vp.camera
        cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType
        vp.camera = cam
        shoot(app, out_dir, "10_ortho_front", c, (0, -1, 0), 0.6 * s)
        shoot(app, out_dir, "11_ortho_top", c, (0, 0, 1), 0.6 * s, up=(0, 1, 0))
        cam = vp.camera
        cam.cameraType = adsk.core.CameraTypes.PerspectiveCameraType
        vp.camera = cam
        glass = box_of(design, ("viewportglass", "glass"))
        if glass:
            cg, sg = center_size(glass)
            shoot(app, out_dir, "12_viewport_glass", cg, (1.0, -1.4, 0.5), 0.9 * sg)
        shell = box_of(design, ("enclosure",))
        if shell:
            ce, se = center_size(shell)
            top = adsk.core.Point3D.create(ce.x, ce.y, shell.maxPoint.z)
            shoot(app, out_dir, "13_enclosure_top_turrets", top, (0.9, -1.2, 1.3), 0.45 * se)
        shoot(app, out_dir, "14_hero_wide_low", c, (2.2, -0.9, 0.18), 0.9 * s)
        shoot(app, out_dir, "15_hero_back", c, (-1.3, 1.5, 0.8), 0.75 * s)
        undo = explode(design, c, s, 2.2)
        if undo:
            shoot(app, out_dir, "16_exploded_iso", c, (1.2, -1.6, 0.7), 1.1 * s)
            shoot(app, out_dir, "17_exploded_side", c, (0.25, -1, 0.05), 1.1 * s)
            for occ, m in undo:
                occ.transform2 = m
        else:
            log.append("exploded views skipped: no part could be moved")
        turntable(app, out_dir, "turntable", c, 0.75 * s, 24, 25)
        set_lid(design, False)
        turntable(app, out_dir, "turntable_open", c, 0.7 * s, 24, 35)
        set_lid(design, True)

        with open(os.path.join(out_dir, "capture_log.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(log))
        ui.messageBox(f"Done. {sum('saved' in l for l in log)} views plus turntable frames in:\n{out_dir}")
    except Exception:
        ui.messageBox("capture_views failed:\n" + traceback.format_exc() + "\n\nLog so far:\n" + "\n".join(log[-20:]))

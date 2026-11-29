# Rendering and simulating the disc generator in Autodesk Fusion

Written for the Education licence of Fusion on Windows, November 2026. Menu names can move between
Fusion releases; the keyboard shortcuts below have been stable for years.

Files: `viz/cad_fusion/MHD_Disk_Vortex_Cutaway.step` (one quarter cut away, for pictures) and
`viz/cad_fusion/MHD_Disk_Vortex_Full.step` (closed, for simulation).

## 1. Materials and camera views, automatically
Run `viz/fusion/capture_views` first (Shift+S, "+", pick the folder, Run). It opens a new design,
imports the cutaway STEP, gives every part a look by its name and saves nine 4K viewport images. The
design it leaves open already has the appearances, so the render below can start from it.

## 2. Photorealistic render
1. In the design left open by the script, switch the workspace (top left, **DESIGN ▾**) to **RENDER**.
2. **SETUP > Scene Settings**. In the *Environment Library* tab drag *Photo Booth* (studio light) or
   *Dark Sky* onto the canvas. In the *Settings* tab: Background *Solid color* (dark grey), tick
   *Ground plane* and *Reflections*, Camera *Perspective* with a 50-85 mm focal length.
3. Hide the grid: the display settings icon in the bar at the bottom of the canvas > *Layout Grid* off.
4. Orbit to the view you want (Shift + middle mouse button). Save it with *Named Views* in the browser
   if you want to come back to it.
5. **IN-CANVAS RENDER** (the teapot with a play symbol) gives a live preview that clears up over
   30-60 s. For the final image use **RENDER** (the teapot): size 3840 × 2160, *Local* renderer,
   quality *Final*. The image lands in the *Render Gallery* at the bottom; download it from there.
6. Put the images in a zip on the shared folder; they go to `viz/renders/` in the repo.

Glass needs the ray-traced render to look like glass; in the viewport it shows as a flat tint.

## 3. Thermal study
1. Open `MHD_Disk_Vortex_Full.step`, switch the workspace to **SIMULATION**, pick **Thermal** in the
   *New Study* dialog and press *Create Study*.
2. **MATERIALS > Study Materials**: Silicon Carbide (or the closest ceramic) for the two disc plates,
   Tungsten for the electrode rings, Copper for the busbars, Stainless Steel AISI 316 for frames, rods
   and the inlet duct, Aluminum for the cryostats.
3. **LOADS > Convection** on the faces of the channel that touch the gas: h = 1200 W/(m²·K),
   fluid temperature 1550 °C. These numbers come from `sims/e_structure` (recovery temperature of the
   Mach 2 argon).
4. **LOADS > Convection** on the outer faces of the two disc plates (the cooled jacket):
   h = 4000 W/(m²·K), fluid temperature 77 °C.
5. **MESH > Generate Mesh**, then **SOLVE**. Use the cloud; the Education licence includes cloud solves.
6. Results: *Temperature*. Expected from the 2D check: about 800 K across a 48 mm SiC plate, which
   is the drop that cracks it (`sims/e_structure/RESULTS.md`).

## 4. Static stress study
1. In the same file, **STUDY > New Simulation Study > Static Stress**.
2. **CONSTRAINTS > Structural Constraints > Fixed** on the bottom flange of
   `06_Supersonic_Inlet_Duct_Nosecone` (or on the feet of `15_Plinth` if you keep it in).
3. **LOADS > Pressure**: 0.5 MPa on the channel faces of both disc plates (the 5 bar of the gas).
4. **LOADS > Force**: 33,000,000 N on `09_REBCO_Cryostat_Bottom` pointing up (+Z) and the same on
   `10_REBCO_Cryostat_Top_Full` pointing down (-Z). That is the pull between the coils at 2 T from
   `sims/d_field`.
5. **CONTACTS > Automatic Contacts** (bonded), then **MESH** and **SOLVE**.
6. Hide `13_Enclosure`, `14_Viewport_Glass` and `15_Plinth` first (eye icon in the browser);
   they carry no load and only slow the mesh down.
7. Results: *Safety Factor* first, then *Stress* (von Mises) and *Displacement*. The hand check in
   `sims/e_structure` gives 61 MPa in the 316LN compression rings (safety factor about 8) and
   241 MPa in the 24 M36 tie rods (about 3.9). If Fusion lands far from those, check the load
   directions and the contacts before trusting either number.

## 5. Getting images of the results
With a result on screen, use **File > Capture Image** (top left menu), 3840 × 2160, transparent
background off. Name the files after the study and the result, for example
`thermal_temperature.png`, `static_safety_factor.png`.

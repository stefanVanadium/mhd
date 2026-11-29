# d_field: the magnet and the current paths of the disc generator

Run: `uv run python sims/d_field/run.py` (about 15 s) → `results/field.png`, `results/field.json`

![field](results/field.png)

## Method
The geometry is axisymmetric and has no iron, so the field is computed exactly as a sum of circular
current loops (elliptic integrals), not with a mesh. Each coil is split into 48 × 12 filaments.
FEM (Elmer, FEMM) becomes worth it once the cryostat supports, the inlet duct or any iron are added.

Current paths come from the sim03 calibrated case (B = 2 T, Hall load factor k = 0.2, β capped at 5).

## Magnet: a split pair of REBCO pancakes
Coils from r = 0.35 m to 3.0 m, 0.20 m thick, faces 0.15 m above and below the mid-plane. The turn
density grows as r^2.5 so the field stays flat out to the disc edge. With uniform winding, Bz fell
from 3.3 T at r = 0.5 m to 0.9 T at r = 2.0 m.

| | 2 T design | 4 T design |
|---|---|---|
| ampere-turns per coil | 3.2 MA | 6.4 MA |
| Bz across the disc (r = 0.5-2.0 m) | 1.87-2.08 T | 3.75-4.16 T |
| peak field on the winding | 2.2 T | 4.5 T |
| force pulling the coils together | 33 MN (about 3,400 tonnes) | 131 MN |
| stored energy | 99 MJ | 397 MJ |
| REBCO tape | 95 MA·m | 191 MA·m |
| tape cost at 50-200 $/kA·m (assumption) | 5-19 M$ | 10-38 M$ |

What this means:
- The field is low for REBCO, which carries 20 T+ at 20 K. The magnet is not the hard part.
- The hard part is mechanical: 33 MN pulls the coils into the disc. The tie rods in the CAD model have to carry it.
- 99 MJ has to be dumped safely if a coil quenches. That needs a protection circuit in the design.

## Current paths
- In the calibrated case the flow ends in a shock at r = 0.91 m, so only the inner ring (0.5-0.91 m)
  generates power. For that operating point a 2 m disc is oversized. The ideal case uses the whole disc.
- The current runs almost straight out: each path turns about 0.1 revolution around the axis. The
  azimuthal (Hall) current is as large as the radial one, but it closes on itself in circles.

## Known gap
The radial current through each circle varies between 16 and 41 kA along the radius. In a real disc
with two ring electrodes, the same current has to cross every circle (∇·j = 0). sim03 sets the load
with a local factor k, which does not enforce that. A version with one constant load current was tried;
it went numerically unstable and was removed. Fixing it is the next step for sim03, and it may move the
EER and η_s numbers in either direction.

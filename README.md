# mhd: reinventing the turbine, with the physics on the table

Another example of an idea I came up with and developed with the help of AI, without any training in the field.

It started about 3 years ago with an idea for a "turbine" without blades: a tube through which a gas "mineralized" with metal
flows at high speed and gives current directly. On 28 November 2026 I found out that the idea exists and is called
a **MHD generator** (magnetohydrodynamic). This repo checks with numbers whether the idea, redone with 2026
materials, can beat today's power plants and whether it pays for itself.

## Layout
| Folder | What it holds |
|---|---|
| `00-idea/` | the original conversation, unedited (`.ro.txt`), with an English translation (`.en.md`) |
| `01-debate/` | what we discussed, the traps found, the decisions taken |
| `common/` | physical constants, material and fluid properties with the source of every value, and the shared LCOE model |
| `sims/a_topping/` | **branch A**: MHD as the top stage over a combined cycle. A1 = oxy-fuel 3000 K, A2 = closed Ar/He + Cs cycle |
| `sims/b_lmmhd/` | **branch B**: MHD on liquid metal (lead, 550°C, ALFRED regime) |
| `sims/c_disc_fsi/` | **branch C**: disc generator with an inlet vortex in the full seed ionization regime, fed back into the A2 cycle |
| `sims/d_field/` | the REBCO magnet that gives the field for the disc, and the current paths inside it |
| `sims/compare_all.py` | puts all branches next to the industrial baselines in one table and one chart |
| `docs/PRIOR_ART.md` | literature: what was already built and tested, and what changed by 2026 |
| `CONCLUSIONS.md` | what works, what does not and why |
| `viz/` | 3D model of the disc generator, with STL and STEP files for Autodesk Fusion |

## Working rules
- Every number has a source or is marked `# ASSUMPTION`.
- Each simulation runs with `uv run python sims/<x>/run.py` and writes tables and plots to `sims/<x>/results/`.
- The comparison is against what exists today (gas combined cycle ~62%), not against old power plants.
- Besides efficiency, each variant is also judged on money: €/MWh, €/kW, electrode lifetime.

## Running
```
uv sync
uv run python sims/a_topping/run.py
uv run python sims/b_lmmhd/run.py
uv run python sims/c_disc_fsi/run.py      # about 3-4 minutes
uv run python sims/d_field/run.py
uv run python sims/compare_all.py         # needs the results of a_topping and b_lmmhd
```

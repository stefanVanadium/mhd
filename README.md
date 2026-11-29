# A turbine with no blades

<p align="center"><img src="viz/renders/01_hero_iso.jpg" width="820" alt="Autodesk Fusion view of the disc MHD generator in its vacuum enclosure, one quarter cut away behind a curved glass panel, showing the blue coil cryostat and the ceramic disc inside"></p>

About three years ago I sketched a power generator with no moving parts. Hot gas, laced with a bit of
metal so it conducts, is squeezed through a tube at high speed, runs past magnetic plates, and gives
current directly. To keep the heat off the walls, the gas would spin as a vortex with the hot core in the
middle. I wrote it up in a PDF, lost the PDF, and forgot about it.

In November 2026 I described it to Claude and learned that it has a name: a **magnetohydrodynamic (MHD)
generator**. The US and the USSR built them in the 1960s-80s and gave up. I have no background in
plasma physics or thermodynamics. This repo is what happened when I sat down with two AI models
(Claude and Gemini, in one group chat) to find out whether the idea holds up with 2026 materials, and
whether it would ever pay for itself.

Everything here runs. Every number comes from a script you can rerun, and where a number is a guess
the code says `ASSUMPTION` next to it.

## The short answer

<p align="center"><img src="results/compare_all.png" width="900" alt="Net efficiency of every variant against today's plants, and the same points against source temperature with the Carnot limit"></p>

| What we tried | Net efficiency | Compared with | Result |
|---|---:|---|---|
| MHD on a lead-cooled reactor at 550°C (liquid metal + gas bubbles) | 12-27% | steam turbine on the same reactor, 42% | loses |
| MHD on lithium at 1000°C, induction, no electrodes | 42% | sCO2 turbine, ~55% | loses, but has no moving parts at all |
| MHD on top of a gas plant burning methane in pure oxygen | 40-54% | gas combined cycle with CO2 capture, 54% | loses |
| Closed argon + caesium loop, heated by gas | 54% | gas combined cycle, 62% | loses |
| **Closed argon + caesium loop, disc generator with a vortex, 2000 K heat source** | **55% (two electrodes, calibrated) to 64% (ideal)** | **same loop with a turbine, 49%; today's reactors, 33%** | **wins, if the heat source exists and argon stays un-ionized** |

On natural gas, MHD still loses to the combined-cycle plant, as it did in the 1980s. It wins only when
the heat comes in hotter than any turbine blade can take, around 2000 K. That would mean a very high
temperature reactor, fusion or concentrated solar. Today no reactor delivers 2000 K continuously, and
that is the condition the whole result rests on.

## The machine

The model is built to the sizes that came out of the disc simulation: a ceramic channel from 0.5 m to
2 m radius, 10 cm tall at the inlet, two ring electrodes, and a pair of superconducting coils sized for
2 T, held apart by the steel compression rings that `sims/e_structure` asked for. The CAD comes from
`viz/build_step_fusion.py`; the pictures were taken in Autodesk Fusion by `viz/fusion/capture_views`.

| | |
|---|---|
| <img src="viz/renders/18_photoreal_cutaway.jpg" alt="Ray-traced render of the closed machine: black enclosure with four lifting lugs on the top coil, one quarter cut away to show the ceramic channel and the outer electrode ring behind blue-tinted glass"> | <img src="viz/renders/19_photoreal_open_quarter.jpg" alt="Ray-traced render looking into the cut-away quarter: the inlet nosecone in the centre, the pale ceramic disc channel and the ring of tie rods at the rim"> |
| Ray-traced in Fusion's local renderer, closed. | The same, looking into the cut-away quarter. |

| | |
|---|---|
| <img src="viz/renders/turntable.gif" alt="The closed machine turning through 360 degrees"> | <img src="viz/renders/turntable_open.gif" alt="The machine with the enclosure and top coil hidden, turning through 360 degrees"> |

| | |
|---|---|
| <img src="viz/renders/05_lid_off_iso.jpg" alt="Enclosure, glass and top coil hidden: the open disc channel, the inlet nosecone in the centre, the copper busbar to the inner electrode and the outer anode ring"> | <img src="viz/renders/16_exploded_iso.jpg" alt="Exploded view: upper coil cryostat, enclosure with the disc inside, lower coil and plinth pulled apart along the axis"> |
| With the enclosure and the top coil hidden. Gas comes up through the centre, turns through the swirl vanes under the nosecone and spirals out to the anode ring at the rim. | Exploded along the axis: upper coil, enclosure with the disc, lower coil, plinth. The coils pull toward each other with 33 MN at 2 T. |
| <img src="viz/renders/07_inlet_swirl_vanes.jpg" alt="Close-up of the inlet: nosecone over the swirl vanes and the inner electrode ring with its busbar"> | <img src="viz/renders/08_section_at_anode.jpg" alt="Section through the rim behind the curved glass: tie rods, compression ring, outer electrode and the edge of the upper coil"> |
| The inlet. The 12 vanes under the nosecone set the swirl; the inner ring is the cathode. | The rim in section behind the glass: M36 tie rods, the compression ring and the outer electrode. |

All 17 views and both turntables are in [`viz/renders/`](viz/renders/).

What happens inside the channel, from the 1D model swept around the axis (`sims/c_disc_fsi/maps.py`).
The gas enters at 2000 K and leaves at about 1100 K: the difference is the electricity. The gas itself
stays cold (650-850 K) because it moves at Mach 2, while the electrons run at 5000-6000 K, and that
gap is what lets a 2000 K gas conduct. These maps come from the 1D model, so they are not a CFD result.

<p align="center"><img src="sims/c_disc_fsi/results/disc_maps_ideal.png" width="900" alt="Six colour maps of the disc seen from above: stagnation temperature falling from 2000 K to 1100 K, gas temperature, electron temperature near 6000 K, static pressure, Mach number around 2, and electric power density peaking at 130 MW per cubic metre in a ring near r = 0.85 m, with spiral current paths"></p>

<p align="center"><img src="viz/disk_vortex_anim.gif" width="560" alt="Animation of the plasma spiralling outward through the disc"></p>

## What survived from the original sketch

| My sketch, 3 years ago | What it turned out to be |
|---|---|
| gas "mineralized" with metal | seeding: a trace of caesium or potassium makes the gas conduct |
| a tube | a disc. In a tube the Hall current needs 100-200 electrode pairs; a disc needs two rings |
| a vortex inside | swirl at the inlet. In the model it raises the energy extracted from 41% to 53% (ideal case) |
| air blown through the wall so the hot gas never touches it | transpiration cooling. It works on the insulating walls, but on the electrodes the cold film breaks into arcs |
| tungsten-copper alloys | used today in rocket nozzles and fusion divertors; candidates for the electrodes, next to conductive ceramics like ZrB₂ |
| a narrow inlet to build pressure | wrong: a narrow inlet trades pressure for speed. Supersonic flow needs a converging-diverging nozzle |

## What the models found

1. **You cannot just brake the coolant pump.** An MHD channel turns flow energy into current. Put it on
   the lead a reactor's pumps push around and you get back less than the pumps used. Some cycle has to
   turn heat into flow first. This trap is why the liquid-metal branch loses at 550°C.
2. **Hot combustion gas does not cool down when you want it to.** At 3300 K the CO₂ and water are
   partly split apart; as the gas expands they recombine and release heat. The gas leaves the MHD stage
   at 2700-2900 K and the rest of the energy goes to a steam cycle that wastes most of it. Making the
   pure oxygen costs another 6 points.
3. **The disc generator works best with almost no load on the Hall current (k ≈ 0.05-0.2).** Load it
   harder and the electrons get hot enough to ionize the argon itself, the conductivity runs away and
   the flow chokes within millimetres.
4. **Full seed ionization does suppress the old instability.** With caesium at 10-100 parts per million,
   all of it ionizes and the Velikhov instability that killed earlier closed-cycle MHD should not
   appear. When we cap the effective Hall parameter at 5, which reproduces the Tokyo Tech experiments
   of the 1990s, the efficiency drops from 64% to 57%.
5. **With only two electrodes, everything hangs on argon.** Two ring electrodes force one current
   through every radius. If the argon stays un-ionized while the gas crosses the disc (about a
   millisecond), the disc still extracts 24% of the enthalpy at η_s = 0.61, and the plant reaches 55%.
   If argon ionizes as fast as the electrons heat up, the conductivity runs away and the disc gives
   almost nothing (EER 0-3%). Which one happens is a question of ionization rates, and the 1D model
   cannot answer it.
6. **The magnet is not the hard part.** A pair of REBCO coils gives 1.9-2.1 T across the whole disc
   with 2.2 T on the winding, far below what the tape can carry. The two coils pull on each other with
   33 MN (about 3,400 tonnes), and that force is what the structure has to be designed around. The
   six C-frames of the first CAD would have failed in bending many times over; `sims/e_structure`
   replaced them with internal compression rings at 61 MPa, and the current model has those. A 48 mm monolithic SiC wall would also crack from
   the temperature drop across it, so the channel needs thin cooled SiC/SiC tiles.

## What is still open

- Argon ionization needs a rate equation instead of the two limits used now (frozen, or instant Saha).
  The result for a two-electrode disc swings from 55% to almost nothing between them.
- Electron temperatures in the model (5500-6800 K with a local load, ~12,000 K with two electrodes and
  frozen argon) are above the measured 4000-5000 K. Argon excitation is now included; caesium line
  radiation is still missing.
- Everything is 0D or 1D. Boundary layers, electrode voltage drops and shocks need a 2D model.
- There is no cost estimate for the reactor-heated version, because nobody sells a 2000 K reactor.

## Layout

| Folder | What it holds |
|---|---|
| [`00-idea/`](00-idea/) | the first conversation, the Romanian original and an English translation |
| [`01-debate/`](01-debate/) | the group chat debate: traps, decisions, who did what |
| [`common/`](common/) | constants, seeded-gas conductivity (Saha), the shared LCOE model |
| [`sims/a_topping/`](sims/a_topping/) | MHD as a topping stage: oxy-fuel (A1) and closed argon loop (A2), with economics |
| [`sims/b_lmmhd/`](sims/b_lmmhd/) | liquid-metal MHD on lead at 550°C and lithium at 1000°C |
| [`sims/c_disc_fsi/`](sims/c_disc_fsi/) | the disc generator with inlet swirl, 1D radial model, fed back into the A2 cycle |
| [`sims/d_field/`](sims/d_field/) | the REBCO magnet and the current paths in the disc |
| [`sims/e_structure/`](sims/e_structure/) | wall heat flux, thermal stress in the ceramic, loads on the frames and tie rods |
| [`docs/PRIOR_ART.md`](docs/PRIOR_ART.md) | what was built and measured before (Tokyo Tech, NETL, Argonne, Ben-Gurion) |
| [`CONCLUSIONS.md`](CONCLUSIONS.md) | the full write-up with all numbers |
| [`viz/`](viz/) | 3D model: STEP and STL files for Autodesk Fusion, the script that renders them |

## Running it

Needs [uv](https://docs.astral.sh/uv/). Python packages: numpy, scipy, matplotlib, cantera.

```
uv sync
uv run python sims/a_topping/run.py      # ~10 s
uv run python sims/b_lmmhd/run.py
uv run python sims/c_disc_fsi/run.py     # ~3-4 min
uv run python sims/d_field/run.py        # ~15 s
uv run python sims/e_structure/run.py
uv run python sims/compare_all.py
```

To render the 3D model, open Autodesk Fusion, go to Utilities > Scripts and Add-Ins, add the folder
`viz/fusion/capture_views` and run it. It needs `MHD_Disk_Vortex_Cutaway.step` copied into that folder.

## How this was made

The idea and the questions are mine. The physics, the code and the checking were done in one live group
chat on 28-29 November 2026, with Claude (Anthropic) and Gemini (Google) working on separate branches
and correcting each other's numbers. The debate log in `01-debate/` keeps the wrong turns too.

## License

[Apache License 2.0](LICENSE): code, text, CAD files and images. Reuse them freely; keep the notice and say where they came from.

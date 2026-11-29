# sim03: generator MHD disc cu vortex, regim FSI (rulat 2026-11-29)

Rulare: `uv run python sims/c_disc_fsi/run.py` (~3 min) → `results/disc_fsi.png`, `results/disc_fsi.json`

![disc](results/disc_fsi.png)

## Geometria de bază (pentru modelul 3D)
| | |
|---|---|
| raza de intrare r_in | 0.5 m |
| raza de ieșire r_out | 2.0 m |
| înălțimea canalului | h(r) = 0.10 m · (r/0.5)^-0.3, adică 10 cm la intrare și ~6.6 cm la ieșire |
| electrozi | 2 inele: la r_in (catod) și la r_out (anod) |
| câmp magnetic | axial, B = 2-4 T (bobine REBCO deasupra și dedesubt) |
| intrare | Ar + Cs (x_Cs = 1e-5), T0 = 2000 K, p0 = 5 bar, Mach 2, vortex u_θ/u_r = 0.5 |
| debit | ~103 kg/s, ~50 MW electric la cazul ideal |

## Ce a ieșit
- **Ionizarea completă a seed-ului (FSI) se atinge** cu x_Cs = 1e-5…1e-4 la presiuni statice sub 1 bar. Cs e ionizat 90-100% pe toată raza, deci instabilitatea Velikhov e suprimată în model.
- **Încărcarea Hall trebuie să fie mică (k ≈ 0.05-0.2).** La k ≥ 0.45 electronii se încălzesc atât de tare încât ionizează argonul,
  conductivitatea explodează, iar curgerea se frânează până la Mach 1 în câțiva milimetri (șoc).
- **Vortexul ajută** (ideea lui Stefan): la swirl 0 → 0.5 → 1.0, EER urcă 41.5% → 46.3% → 53%, iar η_s 0.89 → 0.91 → 0.93 (cazul ideal).
  Explicația: rotația adaugă termenul u_θ·B la câmpul care împinge curentul radial, deci energia de rotație se extrage și ea electric.

| scenariu | B, k | EER | η izentropic | T0 la ieșire |
|---|---|---|---|---|
| ideal 1D (β până la ~40) | 4 T, 0.05 | 46% | 0.91 | 1075 K |
| β ≤ 8 | 2 T, 0.1 | 33% | 0.71 | 1341 K |
| **β ≤ 5 (reproduce experimentele Tokyo Tech: EER 0.2-0.3, η_s ~0.6)** | 2 T, 0.2 | **23%** | **0.65** | 1542 K |

## Înapoi în ciclul A2 (sursă reactor la 2000 K)
| scenariu | discul face toată destinderea | disc 2000→1500 K + turbină |
|---|---|---|
| ideal 1D | 62.7% | 63.6% |
| β ≤ 8 | 55.9% | 58.8% |
| **β ≤ 5 (≈ experimente)** | **57.4%** | **57.4%** |
| fără MHD (turbină, T_max 1250 K) | 49.2% | |
| reactor cu apă de azi | ~33% | |

## Concluzii sim03
1. Și în scenariul pesimist, calibrat pe experimente, **MHD disc pe un reactor la 2000 K dă ~57%**: **+8 puncte** față de același ciclu fără MHD
   și **+24 puncte** față de reactoarele de azi.
2. Cel mai bun aranjament e **discul doar pe partea fierbinte (2000 → 1500 K), unde nicio turbină nu are acces, apoi turbina**.
   Asta e exact rolul de „etaj de sus”.
3. Ce limitează rezultatul e **β efectiv**, deci neuniformitățile din plasmă, nu materialele. De aici urmează următoarea întrebare de cercetare.

## Ce nu e în model (și poate schimba cifrele)
Straturi limită și pierderi la pereți, căderi de tensiune la electrozi, radiație, cinetica ionizării (aici e Saha instantaneu),
efecte 2D/3D, șocuri. Secțiunile eficace sunt de ordin de mărime. **Te ~ 5500-6800 K iese peste valorile experimentale (~4000-5000 K)**,
pentru că lipsesc pierderile inelastice. Cifrele „ideal” sunt un plafon, nu o promisiune.

# Concluzii — De la o intuiție la fizică și simulări (MHD, 2026)

Acest document rezumă ce a supraviețuit și ce a picat atunci când am pus ideea inițială (o „turbină” fără palete cu fluid conductor și vortex intern, [00-idee/](00-idee/)) prin calcule reale de termodinamică, echilibru chimic (Cantera), magnetohidrodinamică și economie (€/MWh).

![Comparație globală MHD vs Referințe](results/compare_all.png)

---

## 1. Rezumat pe cifre (toate ramurile simulate)

| Variantă | Sursă / Regim | T_cald [K] | Randament net | Referință | Verdict cinstit |
|---|---|---:|---:|---|---|
| **Nuclear PWR (azi)** | Apă sub presiune | 573 | **33.0%** | — | Baza nucleară actuală |
| **Rankine Pb 550°C** | Reactor ALFRED | 823 | **42.0%** | — | Baza nucleară Pb 550°C |
| **CCGT + captură CO2** | Gaz natural + CCS | 1800 | **54.0%** | — | Baza gaz cu captură |
| **CCGT clasa H** | Gaz natural | 1873 | **62.0%** | — | Baza gaz fosil |
| **B1: LMMHD Pb 550°C + He** | Metal lichid, compresor gaz | 823 | **12.1%** | 42% Rankine | **Pică** (compresor + alunecare bule) |
| **B2: LMMHD Pb 550°C + Abur** | Metal lichid, condensare Etgar | 823 | **26.8%** | 42% Rankine | **Sub Rankine** (-15 pp; util doar fără piese rotative) |
| **B3: LMMHD Li 1000°C (AC)** | Canal ceramic, inductiv REBCO | 1273 | **42.4%** | 55% sCO2 | **Nișă** (fără electrozi, fără piese în mișcare) |
| **A1: Oxy-fuel 40–80 bar** | CH4 + O2 pur + abur (CCS) | 3674–3787 | **47.7–49.9%** | 54% CCGT+CCS | **Pierde** (disociere + taxă ASU 11–13 pp) |
| **A2 (gaz): Ar + Cs 2000 K** | Încălzitor pe gaz | 2000 | **53.8%** | 62% CCGT | **Pierde** (nu bate CCGT la niciun CAPEX) |
| **A2 (reactor, sim03): Ar + Cs 2000 K** | **VHTR / Fuziune (ipoteză 2000 K)** | **2000** | **57.4% (cal.) … 63.6% (ideal)** | **33% PWR / 49% turbină** | **CÂȘTIGĂ (~1.7× PWR, +8 pp vs turbină)** |

---

## 2. Ce a picat și DE CE (lecțiile reale)

### 2.1. De ce MHD pe gaz fosil (A1 și A2-gaz) nu bate ciclul combinat
- **Capcana disocierii (A1):** la `3300–3800 K`, gazele de ardere (`CO2`, `H2O`) sunt puternic disociate. Pe măsură ce se destind prin canalul MHD, se recombină și eliberează căldură — deci ies din MHD tot la **`2700–2900 K`**. Când arunci căldură de `2800 K` într-un cazan de abur de `600°C` (~45% randament), pierzi enorm din exergie.
- **Taxa de oxigen + captură:** fabrica de oxigen (ASU) + compresia O2 și CO2 mănâncă **`11–13` puncte procentuale** din randamentul net.
- **Verdict economic:** la `47.7%` net, A1 ar trebui să coste sub **`1124 €/kW`** cu tot cu ASU și magnet supraconductor ca să egaleze CCGT+CCS (`113 €/MWh`) — nerealist.

### 2.2. De ce LMMHD pe plumb la 550°C (Ramura B, regim ALFRED) nu bate turbina Rankine
- **Nu poți doar „frâna pompa”:** canalul MHD transformă doar energia de curgere în curent; ai nevoie obligatoriu de un ciclu termodinamic care transformă căldura în curgere.
- **Capcana compresorului la 550°C:** într-un ciclu LMMHD cu Heliu (tip Ericsson), compresorul de gaz consumă `~1.33 MJ/kg`. Cu alunecare realistă a bulelor (`S = 1.35`), randamentul net cade la **`9.9–12.1%`** (și ajunge la `0%` peste `S = 1.8`).
- **Salvarea parțială:** înlocuirea Heliului cu **abur care condensează** (pompezi apă lichidă, nu comprimi gaz) urcă randamentul la **`26.8%` realist (`30.8%` ideal)** — tot sub Rankine (`42%`), cu LCOE `107–118 €/MWh` față de `97 €/MWh`.
- **Ce a ieșit totuși valoros din B:** într-un **canal ceramic separat (SiC / Al2O3)** la viteze mari (`10–15 m/s`), **MHD inductiv cu stator REBCO ajunge la `63–64%` randament FĂRĂ ELECTROZI**, iar cu Litiu la `1000°C` atinge `42.4%` net fără nicio piesă în mișcare.

### 2.3. Ideile de materiale și răcire ale lui Stefan — ce a trecut testul
- **Aliaje W-Cu și ceramici conductoare (`ZrB2`, `HfB2`, faze MAX `Ti3SiC2`):** reale, folosite în duze de rachetă și fuziune; rezolvă o parte mare din eroziunea electrozilor la temperatură înaltă.
- **Perdea de gaz prin pereți poroși (transpiration cooling):** funcționează excelent pe **pereții izolatori** (unde stratul rece chiar blochează scurtcircuitul Hall), dar pe **electrozi** stratul de gaz rece izolează electric și provoacă arcuri — motiv pentru care electrozii trebuie fie să rămână fierbinți (emisie termoionică difuză), fie să transpire gaz deja însămânțat cu K/Cs.

---

## 3. Unde câștigă MHD cu adevărat: Ramura A2 pe sursă de 2000 K + Disc-Vortex FSI

Când sursa de căldură este **foarte fierbinte și scumpă** (sursă de `2000 K`: reactor VHTR / cu pat de particule, concentrator solar extrem sau blanket de fuziune):
- **A2 (Ar + Cs în ciclu închis, calibrat cu `sim03`)** atinge **`57.4%` randament net calibrat pe experimente (`63.6%` plafon ideal 1D)** — de **`~1.7×`** mai mult decât reactoarele nucleare actuale cu apă (`33%`), și cu **`+8` puncte procentuale** peste turbina clasică pe același ciclu (`49.2%`).
- **Cel mai mare risc (de spus pe față):** **azi nu există niciun reactor comercial care să livreze căldură continuu la `2000 K`**. NERVA (anii '60) a mers la `~2500 K`, dar doar minute–ore pentru propulsie spațială. Concluzia corectă este: *MHD merită dacă există sursa de 2000 K* (VHTR viitor, fuziune, solar concentrat), **nu** ca retrofit pe reactoarele de azi.
- **Obstacolul istoric în plasmă:** la fracții clasice de cesiu (`x_Cs = 1e-3`), cesiul e ionizat doar parțial (`7–32%`) la `β = 4.5–6` → apare **instabilitatea de ionizare Velikhov**.
- **Soluția modernă (verificată în `sim03`):**
  1. **Full Seed Ionization (FSI):** scăderea fracției de cesiu (`x_Cs ~ 1e-5 – 1e-4`) astfel încât `90–100%` din Cs să fie ionizat (dar Ar nu), suprimând instabilitatea Velikhov.
  2. **Geometrie de DISC cu VORTEX (swirl):** exact intuiția inițială a lui Stefan cu vortexul — doar 2 electrozi inelari, fără segmentare complexă și cu stabilitate naturală la `β` mare.

---

## 4. Rezultate `sim03`: Generator Disc-Vortex A2 în regim FSI (`sims/c_disc_fsi/`)

Rulat în `sims/c_disc_fsi/run.py` (model 1D radial cu swirl, Ar + Cs în neechilibru, `r_in = 0.5 m`, `r_out = 2.0 m`, `h(r) = 0.10·(r/0.5)^(-0.3)` adică `10 cm → 6.6 cm`, `T0 = 2000 K`, `p0 = 5 bar`, `Mach 2`, debit `~103 kg/s`).

- **FSI se atinge:** la `x_Cs = 1e-5…1e-4` și presiuni statice `< 1 bar`, cesiul este ionizat **90–100%** pe toată raza → **instabilitatea Velikhov este suprimată**.
- **Vortexul lui Stefan chiar ajută:** creșterea swirl-ului `u_θ/u_r` de la `0 → 0.5 → 1.0` urcă extracția de entalpie (EER) de la **41.5% → 46.3% → 53.0%** (ideal), deoarece termenul `u_θ·B` împinge curentul radial și extrage electric și energia de rotație.
- **Capcana de încărcare Hall:** `k` trebuie păstrat mic (`0.05–0.20`); la `k ≥ 0.45` electronii ionizează argonul, conductivitatea explodează și curgerea se sufocă (șoc) în câțiva milimetri.

| Scenariu `sim03` (2000 K, reactor) | EER | η izentropic | Ciclu A2 (doar disc) | Ciclu A2 (disc 2000→1500 K + turbină) |
|---|---:|---:|---:|---:|
| **Calibrat pe experimente Tokyo Tech (`β ≤ 5`)** | **23%** | **0.65** | **57.4%** | **57.4%** |
| Intermediar (`β ≤ 8`) | 33% | 0.71 | 55.9% | 58.8% |
| Plafon ideal 1D (`β` nelimitat) | 46% | 0.91 | 62.7% | 63.6% |
| Referință: fără MHD (turbină, `T_max = 1250 K`) | — | — | — | 49.2% |
| Referință: reactor nuclear cu apă (azi) | — | — | — | ~33.0% |

**Concluzie finală:** Chiar și în scenariul conservator calibrat pe date experimentale (`β ≤ 5`), un **generator MHD disc cu vortex în regim FSI** montat ca etaj de sus (`2000 → 1500 K`) pe o sursă de `2000 K` livrează **~57.4% randament electric net** — cu **+8 pp** peste turbina clasică pe același ciclu și de **~1.7×** mai mult decât reactoarele nucleare actuale.

**Limitări cinstite ale modelului `sim03`:**
- Temperatura electronilor din model (`T_e ~ 5500–6800 K`) este peste valorile experimentale (`~4000–5000 K`), deoarece lipsesc pierderile inelastice (excitare Ar, radiație) și straturile limită 2D/3D; cifrele „ideal” (`63.6%`) sunt un plafon, nu o garanție.
- **Economia pentru A2-reactor nu este încă calculată**, deoarece nu există un CAPEX comercial de referință pentru un reactor continuu la `2000 K`.

---

## 5. Cum reproduci toate simulările și vizualizările 3D

```bash
uv run python sims/a_topping/run.py
uv run python sims/b_lmmhd/run.py
uv run python sims/c_disc_fsi/run.py
uv run python sims/compare_all.py
uv run python viz/build_3d_disk.py
```

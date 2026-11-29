# Dezbatere 2026-11-29 (Stefan + Claude + Gemini)

## Capcana nr. 1: „frânăm pompa”
Un canal MHD transformă în curent doar energia de curgere (presiune + viteză). Dacă pui MHD pe plumbul pe care
îl împing pompele reactorului, scoți cel mult cât au băgat pompele, minus pierderi. Ca să câștigi ceva, îți trebuie
un ciclu termodinamic care face căldură → curgere (bule de gaz care se dilată, coloană hidrostatică, termoacustic).

## Cei 60% pierduți nu sunt o limită pusă de oameni
Cea mai mare parte e Carnot: η_max = 1 − T_rece/T_cald. Formula nu se poate încălca. Se pot schimba doar:
1. **T_cald**: flacăra are ~3000 K, turbina primește ≤ ~1900 K (limita paletelor). MHD nu are piese în mișcare, deci poate lucra peste.
2. **Ocolirea căldurii**: pilele de combustie nu au limita Carnot (notat ca alternativă, nu e subiectul repo-ului).
Baza de comparație e **ciclul combinat pe gaz, ~60-64%**, nu cele 33-40% de la cărbune sau nuclear.

## Ideile lui Stefan, verificate
- **Aliaje W-Cu**: există și se folosesc în duze de rachetă și divertoare de fuziune. Cuprul din pori se evaporă și răcește wolframul (transpiration cooling).
- **„Suflăm gaz ca fluidul să nu atingă peretele”**: există ca film cooling / pereți poroși. Merge pe pereții izolatori.
  Pe electrozi stratul de gaz rece izolează și apar arcuri electrice, care au mâncat electrozii în anii '70.
  De testat: electrozi fierbinți din ZrB₂ / HfB₂ (ceramici conductoare) sau gaz de transpirație deja însămânțat cu K / Cs.
- **Ceramici conductoare**: ZrB₂ / HfB₂ (UHTC) și fazele MAX (Ti₃SiC₂) conduc curentul.

## Limitări aduse de Gemini și Claude
- Oxy-fuel: fabrica de oxigen (ASU) costă **6-8 puncte procentuale** din randament. Intră în bilanț.
- MHD inductiv (fără electrozi) merge doar pe metal lichid. Pe plasmă de ardere R_m ≈ 0.06 ≪ 1.
- Plasma în neechilibru (A2) a fost oprită istoric de **instabilitatea de ionizare Velikhov**. Trebuie modelată sau măcar penalizată.
- Termoacustic + metal lichid: există prior art (Los Alamos, Swift, anii '80-'90, sodiu).

## Decizie (Stefan, 15:24)
**A1 + A2 acum, B în paralel.** Claude: schelet + `sims/a_topping`. Gemini: `sims/b_lmmhd`.

## Primele rezultate pe Ramura B (LMMHD — `sims/b_lmmhd/`)
- **Proprietăți reale Pb la 550°C (regim ALFRED):** ρ ≈ 10 388 kg/m³, σ ≈ 0.95e6 S/m, μ ≈ 1.67 mPa·s, cp ≈ 144 J/(kg·K).
- **DC conductiv vs AC inductiv (fără electrozi):**
  - La viteza primară din oțel (u = 2 m/s): DC scoate ~2.4 MW/m³ și ~67.6% randament canal (dar la 0.8 V / 113 kA). AC inductiv = 0% (Rm_pole ≈ 0.16).
  - Într-un canal ceramic separat (SiC / Al2O3) la u = 10–15 m/s: **AC inductiv cu stator REBCO ajunge la 63–64% randament fără electrozi** (stator din cupru clasic: 19% la 15 m/s, 45% la 25 m/s).
- **Capcana termodinamică la 550°C:**
  - **Pb 550°C + Heliu (ciclu Ericsson):** compresorul de gaz (~1.33 MJ/kg) combinat cu alunecarea bulelor (S = 1.35) prăbușește randamentul net la **9.9% (ANL) / 12.1% (Etgar)**; la S ≥ 1.8 scade la 0%.
  - **Pb 550°C + Abur cu condensare (Etgar Rankine-LMMHD):** elimină compresorul (pompează apă lichidă) → **26.8% realist (30.8% ideal)**, tot sub turbina Rankine (42%).
  - **1000°C ceramic + metal ușor (Li + He, inductiv):** **42.4% net** fără piese în mișcare și fără electrozi (vs ~55% sCO2).
- **Concluzie B:** la 550°C LMMHD nu bate Rankine la randament sau LCOE (~107–118 €/MWh vs ~97 €/MWh), dar devine interesant la **1000°C+ în canal ceramic** sau în nișe unde lipsa pieselor rotative e decisivă.

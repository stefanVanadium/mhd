# Ramura A: MHD ca etaj de sus (rulat 2026-11-29)

Rulare: `uv run python sims/a_topping/run.py` → `results/a_topping.png`, `results/a_topping.json`

![a_topping](results/a_topping.png)

## A1: oxy-fuel (CH4 + O2 pur, seed K) + ciclu cu abur, captura CO2 inclusă
| p ardere (bar) | 5 | 10 | 20 | 40 | 80 | 150 | 300 |
|---|---|---|---|---|---|---|---|
| O2 la 300 K | 39.7 | 42.0 | 44.3 | 46.4 | 48.4 | 50.1 | 51.8 |
| O2 preîncălzit la 1800 K | 40.2 | 42.8 | 45.3 | 47.7 | 49.9 | 51.9 | 53.9 |

- Flacăra are **3240-4000 K**, iar la temperaturile astea gazul e puternic disociat. În canal se recombină și eliberează căldură,
  deci ajunge la presiune atmosferică tot la **2700-2900 K**. Gazul iese din MHD încă foarte fierbinte și restul energiei
  merge la abur, cu 45%. **Asta e veriga slabă.**
- Taxele: ASU 5.9 + compresie O2 1.3-4 + CO2 2.2 + auxiliare 1.2 ≈ **11-13 puncte**.
- Ca să egaleze CCGT + captură (54%), ciclul de jos ar trebui să scoată **55%** din căldura de la 2800 K. Ca să egaleze CCGT (62%), **67%**.
  Abur pe căldura asta: ~45%.
- Peste 3000 K Cantera extrapolează (GRI-Mech e validat până la 3000 K). Punctele de 150-300 bar sunt orientative.

## A2: ciclu închis Ar/He + Cs (MHD → turbină → recuperator → abur)
| T_max (K) | 1500 | 1800 | 2000 | 2200 | 2400 | 2600 |
|---|---|---|---|---|---|---|
| încălzitor pe gaz (η 0.90) | 49.9 | 52.5 | 53.8 | 54.8 | 55.5 | 56.1 |
| sursă reactor (η 1.0) | 55.6 | 58.5 | 59.9 | 61.0 | 61.8 | 62.5 |

- Ar și He dau același randament în modelul 0D: amândouă sunt monoatomice, cu același γ. Diferența apare la conductivitate și la numărul de trepte ale compresorului.
- Fără MHD (turbină clasică, T_max 1150-1400 K, sursă reactor) ciclul dă **46-53%**. **Câștigul MHD = +7-10 puncte**, pentru că permite T_max mai mare.
- **Neechilibrul (Ar + 0.1% Cs, 2000 K):** electronii ajung la 2700-3300 K, iar σ la 90-140 S/m (pe hârtie). Problema e că **Cs e ionizat doar 7-32%**
  și β = 4.5-6 > 2, adică exact regimul **instabilității Velikhov**. Cu β limitat la 2, σ cade la 21-36 S/m.
  Ca să funcționeze, seed-ul trebuie ionizat complet: presiune mai mică sau mai puțin Cs. Asta e următoarea simulare.
- Riscul principal nu e canalul, e **încălzitorul**: niciun schimbător metalic nu ține la 2000 K. Varianta istorică sunt regeneratoarele ceramice ciclice.

## Economie (gaz 35 €/MWh, CO2 80 €/t, 7%, 25 ani, factor de capacitate 60%)
- LCOE de referință: **CCGT 107 €/MWh**, **CCGT + captură 113 €/MWh**.
- **A1** (47.7%): ca să egaleze CCGT + captură, toată centrala (MHD + ASU + magnet + abur + CO2) ar trebui să coste **≤ 1124 €/kW**. Nerealist: doar ASU-ul e câteva sute de €/kW.
- **A2 pe gaz** (53.8%): **nu poate egala CCGT** la niciun CAPEX pozitiv.
- **Electrozii:** sub ~3000 h de viață, costul înlocuirilor domină. Ținta minimă e **> 8000 h** (un an de funcționare).

## Verdict pe ramura A, cinstit
**Pe gaz fosil, în 2026, MHD nu bate ciclul combinat.** Exact asta s-a întâmplat și în anii '80, iar cifrele noastre o confirmă cu termodinamica la echilibru.
MHD câștigă acolo unde:
1. **căldura e scumpă și foarte fierbinte**: un reactor de temperatură foarte înaltă, concentrator solar sau fuziune. Acolo A2 cu reactor face **60-62%**,
   față de 33% la reactoarele cu apă de azi, deci **reactorul are nevoie de jumătate din putere** pentru același MW electric;
2. **nu ai voie cu piese rotative** (spațiu, marină);
3. ciclul de jos ar putea folosi căldura de 2800 K mai bine decât aburul. **Asta e încă o problemă deschisă.**

## Următorii pași propuși
- A2: căutăm presiunea și cantitatea de Cs la care seed-ul e ionizat complet (Velikhov suprimat).
- A2-reactor: ce sursă de căldură dă 2000+ K. NERVA a mers la ~2500 K în anii '60; reactoare cu combustibil în pat de particule, fuziune.
- A1: MHD în capul unui ciclu Allam (sCO2 oxy-fuel). **Netestat încă.**

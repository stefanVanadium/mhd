# mhd — reinventăm turbina, cu fizica pe masă

Încă un exemplu de idee gândită de mine și dezvoltată cu ajutorul AI-ului, deși nu am pregătire în domeniu.

Pornire: acum ~3 ani am avut ideea unei „turbine” fără palete: un tub prin care gazul „mineralizat” cu metal
trece cu viteză mare și dă curent direct. Pe 28 noiembrie 2026 am aflat că ideea există și se numește
**generator MHD** (magnetohidrodinamic). Repo-ul ăsta verifică pe cifre dacă ideea, reluată cu materialele
din 2026, poate bate centralele de azi și dacă își scoate banii.

## Parcurs
| Folder | Ce e |
|---|---|
| `00-idee/` | conversația originală, needitată |
| `01-dezbatere/` | ce am discutat, capcanele găsite, deciziile luate |
| `common/` | constante fizice, proprietăți de materiale și fluide, cu sursa fiecărei valori |
| `sims/a_topping/` | **ramura A**: MHD ca etaj de sus, peste un ciclu combinat. A1 = oxy-fuel 3000 K, A2 = ciclu închis Ar/He + Cs |
| `sims/b_lmmhd/` | **ramura B**: MHD pe metal lichid (plumb, 550°C, regim ALFRED) |
| `CONCLUZII.md` | ce merge, ce nu și de ce (se scrie la final) |

## Reguli de lucru
- Fiecare cifră are sursă sau e marcată `# PRESUPUNERE`.
- Fiecare simulare se rulează cu `uv run python sims/<x>/run.py` și scrie tabele + grafice în `sims/<x>/results/`.
- Comparația se face cu ce există azi (ciclu combinat pe gaz ~62%), nu cu centralele vechi.
- Pe lângă randament, fiecare variantă e judecată și pe bani: €/MWh, €/kW, durata de viață a electrozilor.

## Rulare
```
uv sync
uv run python sims/a_topping/run.py
```

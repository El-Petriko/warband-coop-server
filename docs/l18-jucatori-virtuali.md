# L18: jucătorii virtuali

Cerut de El-Petriko pe 2026-12-27: doi jucători simulați, ca greșelile să fie găsite fără el. Stare: plan, nimic scris.
Două unelte. Prima e rapidă și verifică regulile; a doua pornește jocul adevărat și verifică ce doar el poate arăta.

## 1. Simulatorul: `tests/sim.py`

**De unde se pornește.** `World` din `tests/logic_pause.py` (peste `WarHost` din `test_coop_phase_ab.py`) rulează scripturile compilate ale serverului în memorie, cu oricâți jucători.
Nu se scriu regulile din nou: simulatorul cheamă scripturile modului. O regulă copiată în Python ar trece testul și ar pica în joc.

**Comenzi**, una pe rând, din fișier sau de la tastatură:

| Comanda | Ce face |
|---|---|
| `1 space`, `2 click X Y`, `1 ctrl jos` / `sus` | tastele de pe hartă |
| `1 fereastra I` / `inchide` | ferestrele C, P, I |
| `2 meniu`, `2 alege N` | arată meniul lui, alege o opțiune |
| `1 lupta`, `1 victorie`, `1 pleaca`, `1 revine` | intră în luptă, o câștigă, se deconectează, se întoarce |
| `trec 5` | trec 5 secunde |
| `stare` | lumea merge sau stă, viteza; pe jucător: loc, trupă, aur, meniu, poate fi atacat |
| `astept lumea=sta`, `astept 2.aur=100` | verificare; dacă nu se potrivește, scenariul pică |

Scenariile stau în `tests/scenarii/*.txt` și rulează din `run_all.sh`.

**Partide la întâmplare.** `sim.py --random N --seed S`: doi jucători aleg comenzi valide la întâmplare. După fiecare pas se verifică:
1. nimic nu se dublează și nu se pierde: oameni, prizonieri, obiecte, aur;
2. cine e într-un meniu sau abia a apărut pe hartă nu poate fi atacat;
3. lumea nu rămâne blocată: din orice stare, un click o pornește;
4. niciun jucător nu rămâne blocat într-un meniu fără ieșire.
La o greșeală se scriu sămânța și cea mai scurtă listă de comenzi găsită care o reproduce; ea devine scenariu.

**Proba uneltei:** pusă pe codul de la `a3ea5ed`, trebuie să găsească singură greșelile știute: Ctrl care pâlpâie, lumea care merge la ieșirea din luptă, obiectele refuzate. Dacă nu le găsește, nu e bună.

**Ce nu poate:** motorul (taste, ferestre, mersul oamenilor în luptă, rețeaua).

## 2. Jocul ascuns: doi clienți reali

**Există deja:** `tools/client-test.sh` (client pe ecran invizibil: click, taste, text citit de pe ecran), `tools/server-test.sh`, `tools/relay.py` (întârziere și pierderi de pachete), testele `tests/e2e_*.sh`, `tests/soak.sh`.
Doi clienți în aceeași luptă au trecut o dată, pe 2026-12-26 (`l5-doi.md`); după aceea testele cu doi clienți nu au mai fost rulate pe codul nou.

**Pasul 1, în ordine, câte unul:** `e2e_map.sh` (~2 minute), `e2e_battle.sh` (~4–6), `e2e_two.sh` (~5), `e2e_battle_two.sh` (~10), `e2e_save.sh` (~10). Se repară întâi testele rămase în urmă față de textele și regulile noi (o lume care stă cere un click sau Space).

**Pasul 2, scenarii noi**, cu funcțiile comune (`go`, `has`, `create`, `sample`) scoase într-un singur fișier:

| # | Scenariu | Dovada în jurnal |
|---|---|---|
| A1 | Ctrl ținut și lovit scurt, în mers | un singur `IZ-ZAMAN 0->2` și un singur `2->0` la fiecare apăsare |
| A2 | click în pauză; Space de la oricare din doi | `IZ-TUS`, apoi `1->0` |
| A3 | ieșire din luptă, 10 secunde fără nicio apăsare | `0->3`, fără `3->0` până la primul gest |
| A4 | F1 ținut, steag, tasta ridicată | `IZ-STEAG`; oamenii merg la steag și rămân acolo |
| A5 | fereastra de prizonieri: ia o parte, închide, deschide iar | `COOP-SPOILS`; tot în meniu după închidere |
| A6 | prada: aruncă un obiect ca să faci loc, ia altul | `COOP-LOOT`, fără „Inventory changes rejected” |
| B1 | amândoi în același meniu, aleg diferit | jurnalul meniurilor, trupele și aurul |
| B2 | unul în luptă, celălalt pe hartă; apoi Ctrl | lumea merge normal, nu repede |
| B3 | unul omorât cu SIGKILL în luptă, pe hartă și în meniu | revine, nimic pierdut |
| B4 | A1–A6 și B1 prin `relay.py`, 80 ms și 1% pierderi | aceleași dovezi |
| B5 | asediu, turneu, un quest, un fief, cu meniul de test | rândurile fiecăruia |
| B6 | `soak.sh`, 120 de minute și 10 lupte | verdictul din `soak_report.py` |

**Reguli de rulare**
- Doar când El-Petriko nu joacă și niciun build sau alt test nu rulează. Steam trebuie să fie pornit; dacă nu e, nu îl pornești tu: spui.
- Un singur test odată. Laptopul ajunge la 88 °C: între teste se citește temperatura și se așteaptă până scade.
- Folderul de test (`~/Games/warband-omerf-test`) e comun tuturor copiilor git: întâi build din copia testată, apoi testul.
- Lumea de test are salvările ei. Salvările din `~/Games/warband-coop` nu se ating.
- Dovada e jurnalul serverului, nu imaginea. Dacă apare ecranul cu cheia serială, testul se oprește și nu păstrează nimic.
- Același test care pică de două ori din aceeași cauză: se oprește și se caută cauza, nu se mai repetă.

**Ce nu poate:** cum se simte jocul, un al doilea calculator real, doi oameni care fac lucruri neașteptate.

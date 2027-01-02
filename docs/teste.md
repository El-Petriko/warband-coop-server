# Testele: ce avem, cum se rulează, ce rămâne de testat

Pregătirea calculatorului: `docs/mediu-de-lucru.md`. Un test greu odată pe calculator; niciunul cât joacă cineva.

## Treptele de dovadă
O treaptă nu ține loc de cea de deasupra ei. Când spui că ceva merge, spui și treapta.

| Treapta | Ce dovedește | Cum se rulează | Durata la noi |
|---|---|---|---|
| 1. În memorie | regulile, pe bucăți de cod | `tools/build-mod.sh`, apoi `tests/run_all.sh --no-e2e` | ~7 min, 48 de grupuri |
| 2. Simulator | doi jucători virtuali, campania fără joc | `python3 -B tests/sim.py tests/scenarii/<nume>.txt` sau `--random 200 --seed N` | ~3 min toate |
| 3. Jocul ascuns | jocul adevărat, cu unul sau doi clienți pe un ecran invizibil | `tests/e2e_<nume>.sh` | 6–14 min fiecare |
| 4. Oameni | dacă se simte bine, internetul adevărat | listele de mai jos | |

Treptele 1 și 2 împreună: `tools/verifica.sh memorie`. Proba în doi din treapta 3: `tools/verifica.sh joc`.

**Beta 1.8 (2 ianuarie 2027):** compilează; testele în memorie trec pe codul unit (975), la fel cele de lansator, meniu și pachet. Simulatorul și jocul nu au rulat.

**Beta 1.7 (29 decembrie 2026):** testele au trecut pe ramurile separate; după unire nu au fost rulate (El-Petriko probează direct în joc).

**Beta 1.6 (29 decembrie 2026):** treptele 1 și 2 au trecut întregi, cu 55 de grupuri; treapta 3 nu a rulat.

**Ultimele rezultate, pe Beta 1.1 (28 decembrie 2026):** treapta 1: 48 din 48. Treapta 2: 14 scenarii și 20 de partide la întâmplare (semințele 5201–5220), toate bune.
Treapta 3: `e2e_spoils` (o rulare) și `e2e_battle_two` (o rulare, două lupte) au trecut. Restul probelor `e2e_*` și `soak.sh` nu au mai rulat din 26 decembrie; `soak.sh` nu a trecut niciodată întreg.

## Un test nou
- Logica: `tests/logic_<temă>.py`. Scenariu în doi: `tests/scenarii/<nume>_j1.txt` și `_j2.txt`, ca să treacă fiecare jucător prin ambele roluri.
- În jocul ascuns: apeși în locuri fixe, verifici din jurnalul serverului. Citirea ecranului greșește des („CGontinue...”).
- Clienții de probă scriu amândoi în același jurnal (`pfx1`), golit la începutul testului.

## De testat acum: un om, 20 de minute
Notezi ora la ce nu merge. În titlul meniului trebuie să scrie „Beta 1.8”.
- [ ] Pauză cu Space și cu un click, din mers: merge din prima.
- [ ] **Ctrl apăsat scurt, de mai multe ori, în mers:** lumea trece de fiecare dată între 1x și 3x, iar butonul de pe hartă arată la fel. *Raportat ca prost pe Alpha 1.1.*
- [ ] **Ordine în luptă, din primele secunde:** F1 ținut, steag, eliberat; apoi un al doilea steag; apoi „Charge” și „Hold”. Oamenii ascultă imediat. *Raportat pe Alpha 1.1: ascultau abia după ~20 de secunde.*
- [ ] După victorie, „Continue...” o dată: prizonierii, prada, apoi harta, singure. La fel și după a doua luptă.
- [ ] La prizonieri: click pe rând, apoi „Take”. Încearcă și cu oameni salvați; pe ei nu i-am văzut în joc.
- [ ] La pradă, cu rucsacul plin: arunci ceva, iei altceva. Ce pui în stânga se pierde, ca în original.
- [ ] Zece secunde fără nicio tastă după luptă: lumea stă și nu te atacă nimeni. Apoi un click: pornește fără Space.
- [ ] Două minute pe pauză lângă un oraș, apoi o luptă: pornește normal.
- [ ] `coop stop`, apoi pornit din nou: personajul, aurul, trupele și locul sunt la fel.

## De testat acum: doi oameni, pe două calculatoare
**Nu s-a făcut niciodată.** Amândoi cu exact același pachet.
- [ ] Conectare prin ZeroTier și mers împreună 15 minute, fără căderi. Aceeași dată și oră la amândoi.
- [ ] Aceeași luptă: fiecare cu pierderile, banii și prada lui.
- [ ] Unul închide jocul în mijlocul luptei și revine.
- [ ] Unul în luptă, celălalt pe hartă: harta merge.
- [ ] Unul asediază, celălalt intră în același asediu. Dacă pleacă unul, asediul rămâne. Apoi cucerirea: un singur stăpân.
- [ ] Unul e prins, celălalt îl scoate din temniță.
- [ ] Unul face pace: asediul prietenului rămas în război continuă.
- [ ] Un fief: venitul și clădirile ajung doar la stăpân, o dată pe săptămână.
- [ ] Același sat cu bandiți, același lord, aceiași mercenari, același sat jefuit: nimic nu se dă de două ori.
- [ ] Un turneu, până la premiu.

## Fără nicio probă în doi, nici în simulator
Bune de luat de un colaborator; fiecare e o lucrare separată:
1. cucerirea unui castel, până la stăpânul nou
2. venitul unui fief, patru săptămâni
3. turneul: runde, pariuri, premiu
4. trei questuri duse la capăt: de la lord, din oraș, din sat
5. comerțul, tavernele, companionii

Apoi: linia slabă cu doi clienți (`tests/e2e_remote.sh` are unul singur), memoria care crește la fiecare luptă, sesiunea de 120 de minute.
Tabelul complet, cu dovada fiecărei părți din joc: `docs/stare-si-drum-1.0.md`.

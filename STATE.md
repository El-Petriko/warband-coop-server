# Starea la zi

Rescris 2026-12-29, la unirea Beta 1.5 în `main`. Se rescrie scurt la fiecare schimbare importantă; la reluare se citește întâi fișierul ăsta.
Istoria versiunilor, capcanele și acordurile de până acum: `jurnal/2026-12-29-stare-de-lucru.md`. Regulile de lucru delegat: `jurnal/2026-12-29-proiect-de-lucru.md`.

- **Versiune:** Beta 1.5, din `l23-timp` (`2beac3a`), pachetul `2026.12.29-2beac3ab`, instalat la El-Petriko. **Ramura de bază:** `main`. Toate ramurile `l<N>-*` cu cod nou sunt unite în ea.
- **GitHub:** `El-Petriko/warband-coop-server`, public, așa rămâne (hotărât 2026-12-29). Înainte de push se caută date sensibile.
- **Jucat:** El-Petriko, singur, după prima probă pe Beta 1.5: „în mare, mai bine”. Fără o listă punct cu punct încă. În doi oameni nu s-a jucat niciodată.
- **Teste:** pe Beta 1.5 au trecut build-ul și testele fără joc ale părților schimbate. **Suita întreagă, simulatorul și jocul ascuns nu au rulat** de la Beta 1.1 încoace (`docs/teste.md`).

## Cum se rulează
- Joc: `warband-coop` (meniul) sau `coop host`; oprire cu salvare: din meniu sau `coop stop`. Steam trebuie pornit.
- Teste și pachet: `CLAUDE.md`, „Comenzi”. Build-ul scrie în `~/Games/warband-omerf-test`, comun copiilor git; un `COOP_TEST_DIR` propriu nu îl atinge.

## Ce e nou de la Beta 1.1
- Butonul de timp pe hartă, 10x doar cu acordul tuturor, Ctrl scurt: `docs/l17-timp.md`. Ține de un petic în motor (`tools/map_button.py`).
- Calul în sat și la poarta orașului; ordinele F ținute de modul; reparațiile din listele cu 7 și 8 puncte (`jurnal/`).

## De făcut acum, în ordine
1. El-Petriko probează după lista din `docs/l17-timp.md`, apoi calul și ordinele F; ce raportează se repară.
2. `tests/run_all.sh` și simulatorul pe `main`; `tests/scenarii/ctrl_pauza.txt` s-a schimbat și nu a fost rulat.
3. Calculatorul colaboratorului: mediul, testele fără joc, apoi instalarea (`docs/mediu-de-lucru.md`). **Neîncercat pe PikaOS.**
4. Proba în doi, în jur de 10 ianuarie 2027, apoi etapele din `docs/stare-si-drum-1.0.md`.

## Probleme cunoscute
- Memoria jocului creștea cu ~50 MB la fiecare luptă (măsurat pe 26 decembrie). Repornirea clientului ar trebui să o elibereze. Cauza nu a fost căutată.
- Un click pe un grup de pe hartă a fost refuzat de 7 ori într-o sesiune; cauza nu e aflată.
- După o deconectare în mijlocul ferestrelor de după luptă, oamenii lăsați de bunăvoie se oferă din nou.
- Cine cade și e eliberat din temniță de prieten citește textul original, despre un schimb de prizonieri.
- Aceeași doamnă curtată de ambii jucători: nerezolvat, după Beta.
- Lipsesc: turnul de asediu, ușile de pe străzi, foamea companionilor.

## De hotărât de El-Petriko
Întrebările și recomandările: `docs/stare-si-drum-1.0.md`, partea 5.

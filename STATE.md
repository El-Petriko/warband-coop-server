# Starea la zi

Rescris 2026-12-29, după reparațiile din lista cu 8 puncte. Se rescrie scurt la fiecare schimbare importantă; la reluare se citește întâi fișierul ăsta.
Istoria versiunilor, capcanele și acordurile de până acum: `jurnal/2026-12-29-stare-de-lucru.md`. Regulile de lucru delegat: `jurnal/2026-12-29-proiect-de-lucru.md`.

- **Versiune instalată la El-Petriko:** Beta 1.5, pachetul `2026.12.29-2beac3ab`.
- **Versiune nouă:** Beta 1.6, pe ramura `l24-reparatii`, neunită în `main` și neîmpinsă pe GitHub. Pachetul: `2026.12.29-8e31725b`, construit și verificat, **neinstalat** (serverele lui erau pornite); e în `build/`.
- **GitHub:** `El-Petriko/warband-coop-server`, public, așa rămâne (hotărât 2026-12-29). Înainte de push se caută date sensibile.
- **Jucat:** El-Petriko, singur, pe Beta 1.5: „în mare, mai bine”. Beta 1.6 nu a fost jucată. În doi oameni nu s-a jucat niciodată.
- **Teste pe Beta 1.6:** build-ul, suita fără joc (54 din 54, plus testul de sunet adăugat după ea), 14 scenarii și 20 de partide la întâmplare în simulator (semințele 5201–5220) au trecut. **Jocul ascuns nu a rulat** de la Beta 1.1 încoace (`docs/teste.md`).

## Cum se rulează
- Joc: `warband-coop` (meniul) sau `coop host`; oprire cu salvare: din meniu sau `coop stop`. Steam trebuie pornit.
- Teste și pachet: `CLAUDE.md`, „Comenzi”. Build-ul scrie în `~/Games/warband-omerf-test`, comun copiilor git; un `COOP_TEST_DIR` propriu nu îl atinge.
- `tools/heavy.sh` așteaptă cât sunt pornite serverele lui El-Petriko, chiar dacă nu joacă nimeni.

## Ce e nou în Beta 1.6
Lista lui El-Petriko din 29 decembrie, 8 puncte: cauzele, regula de salvare, măsurătorile și ce e de probat sunt în `docs/l24-lista.md`.
Pe scurt: salvări doar când nu merge nimeni pe hartă, sunetul de quest, manhunt fără fereastră, călare pe străzi, scene încărcate de la clicul pe așezare,
pauză imediată la ieșirea din oraș, iconița călare, ecranul de încărcare înaintea luptei.

## De făcut acum, în ordine
1. El-Petriko probează după `docs/l24-lista.md`, „De probat”, apoi ce a rămas din `docs/l17-timp.md`; ce raportează se repară.
2. După probă, la cererea lui: unirea `l24-reparatii` în `main`.
3. Calculatorul colaboratorului: mediul, testele fără joc, apoi instalarea (`docs/mediu-de-lucru.md`). **Neîncercat pe PikaOS.**
4. Proba în doi, în jur de 10 ianuarie 2027, apoi etapele din `docs/stare-si-drum-1.0.md`.

## Nesigur în Beta 1.6
- Saltul pe hartă (punctul 8): cele două cauze reparate sunt reale în cod, dar nu e dovedit că ele dădeau saltul văzut.
- Întoarcerea din scenă pe hartă a rămas ~5,5 s. De măsurat pe client, între rezultat și reconectare.
- Sunetele de quest repetate se taie cu `stop_all_sounds`; că taie și un sunet pornit în același cadru se vede doar în joc.
- Clicul pe așezare ca semnal pentru încărcarea din timp, și distanța `coop_warm_near = 4`, nu au fost încercate în joc.
- Cu două servere ținute de rezultate nesalvate și o scenă în încărcare, a doua luptă pornită în aceleași secunde poate fi refuzată o dată.

## Probleme cunoscute
- Memoria jocului creștea cu ~50 MB la fiecare luptă (măsurat pe 26 decembrie). Repornirea clientului ar trebui să o elibereze. Cauza nu a fost căutată.
- Un click pe un grup de pe hartă a fost refuzat de 7 ori într-o sesiune; cauza nu e aflată.
- După o deconectare în mijlocul ferestrelor de după luptă, oamenii lăsați de bunăvoie se oferă din nou.
- Cine cade și e eliberat din temniță de prieten citește textul original, despre un schimb de prizonieri.
- Aceeași doamnă curtată de ambii jucători: nerezolvat, după Beta.
- Lipsesc: turnul de asediu, ușile de pe străzi, foamea companionilor.

## De hotărât de El-Petriko
Întrebările și recomandările: `docs/stare-si-drum-1.0.md`, partea 5.

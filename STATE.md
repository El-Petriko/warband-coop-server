# Starea la zi

Rescris 2026-12-28. Se rescrie scurt la fiecare schimbare importantă; la reluare se citește întâi fișierul ăsta.

- **Versiune:** Beta 1.1. **Ramura de bază:** `main`. Ramurile `l<N>-*` sunt lucrări vechi, deja unite sau depășite.
- **Teste:** toate trec, fără joc; în jocul ascuns au trecut prada cu un jucător și lupta cu doi. Rezultatele: `docs/teste.md`.
- **Nejucată de oameni:** Beta 1.1 nu a fost probată încă de nimeni. În doi oameni nu s-a jucat niciodată.

## De făcut acum, în ordine
1. **Ctrl răspunde prost când e apăsat des.** Raportat de El-Petriko pe 28 decembrie, la o partidă pe Alpha 1.1. Reparat după ea (`docs/l17-timp.md`), dar neconfirmat: se probează pe Beta. Jurnal: `IZ-ZAMAN`, `IZ-TUS`.
2. **Trupele ascultă ordinele abia după ~20 de secunde de luptă.** Aceeași partidă, aceeași situație: `docs/l17-reparatii.md`, `docs/l2-lupta.md`. Testele au trecut și la o reparație mai veche care în joc nu a mers, deci aici contează doar jocul.
3. Celelalte probleme văzute de El-Petriko în partida aceea; lista lui încă nu e scrisă.
4. Calculatorul colaboratorului: mediul, testele fără joc, apoi instalarea (`docs/mediu-de-lucru.md`). **Neîncercat pe PikaOS.**
5. Pregătirea probei în doi (în jur de 10 ianuarie 2027): scenariile lipsă din `docs/teste.md`, linia slabă, memoria, sesiunea lungă.
6. Proba în doi, apoi etapele din `docs/stare-si-drum-1.0.md`.

## Probleme cunoscute
- Memoria jocului creștea cu ~50 MB la fiecare luptă (măsurat pe 26 decembrie). Repornirea clientului ar trebui să o elibereze. Cauza nu a fost căutată.
- Un click pe un grup de pe hartă a fost refuzat de 7 ori într-o sesiune; cauza nu e aflată.
- După o deconectare în mijlocul ferestrelor de după luptă, oamenii lăsați de bunăvoie se oferă din nou.
- Cine cade și e eliberat din temniță de prieten citește textul original, despre un schimb de prizonieri.
- Aceeași doamnă curtată de ambii jucători: nerezolvat, după Beta.
- Lipsesc: turnul de asediu, ușile de pe străzi, foamea companionilor.

## De hotărât de El-Petriko
Întrebările și recomandările: `docs/stare-si-drum-1.0.md`, partea 5.

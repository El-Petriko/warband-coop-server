# Starea la zi

Rescris 2027-01-02, după reparațiile din Beta 1.8. Se rescrie scurt la fiecare schimbare importantă; la reluare se citește întâi fișierul ăsta.
Istoria versiunilor, capcanele și acordurile de până acum: `jurnal/2026-12-29-stare-de-lucru.md`. Regulile de lucru delegat: `jurnal/2026-12-29-proiect-de-lucru.md`.

- **Versiune instalată la El-Petriko:** Beta 1.8, pe 2 ianuarie 2027, din ramura `l27-reparatii` (numărul exact: fișierul `VERSIUNE` din programul instalat).
- **Ramura de lucru:** `l27-reparatii` (pornită din `l24-reparatii`), împinsă pe GitHub, neunită în `main`.
- **GitHub:** `El-Petriko/warband-coop-server`, public, așa rămâne (hotărât 2026-12-29). Înainte de push se caută date sensibile.
- **Jucat:** El-Petriko, singur, puțin pe Beta 1.6. Beta 1.7 a fost probată de agenți, care au găsit 69 de buguri. Beta 1.8 nu a fost jucată. În doi oameni nu s-a jucat niciodată.
- **Teste pe Beta 1.8:** compilează; toate testele în memorie trec pe codul unit. **Simulatorul și jocul nu au rulat.**

## Cum se rulează
- Joc: `warband-coop` (meniul) sau `coop host`; oprire cu salvare: din meniu sau `coop stop`. Steam trebuie pornit.
- Teste și pachet: `CLAUDE.md`, „Comenzi”. Build-ul scrie în `~/Games/warband-omerf-test`, comun copiilor git; un `COOP_TEST_DIR` propriu nu îl atinge.
- `tools/heavy.sh` așteaptă cât sunt pornite serverele lui El-Petriko, chiar dacă nu joacă nimeni.

## Ce e nou în Beta 1.8
Reparațiile celor 69 de buguri, pe zone; starea fiecăruia și ce e de probat sunt în `docs/l27-{trupa,dialoguri,lupta,regat,scene,harta,bani}.md`.
- Grupurile învinse dispar de pe hartă. Viteza de 10x e scoasă: rămân pauză, 1x și 3x, și la odihnă și captivitate.
- Ce dă un meniu (sat jefuit, provizii, vite tăiate) se alege în fereastra de pradă (`docs/l27-bani.md`).
- Aduse din Warband Together: ce era recomandat, fără datele în bucăți și ordinele din v65.
- Clientul nu mai ține un nucleu ocupat (`launcher/calm.c`, se oprește din Setări); neîncercat pe un client real.
- Cine schimbă `docs/ghid.md` schimbă și `launcher/guide.en.md`.

## Nereparate sau neconfirmate
- Țin de motor: 16, 19, 29, 41, 69. Cauza negăsită: 30, 32, 40, 42, 50 (la 40, 42 și 50 există jurnal: `stage=156`, `stage=157`).
- Neconfirmate: 21, 39, 52, 54, 58. Reparate fără cauză dovedită: 9, 10, 17, 18. 47 are doar o plasă de siguranță.

## De făcut acum, în ordine
1. El-Petriko probează Beta 1.8; ce raportează se repară. Întâi fereastra de pradă, imediat după meniul satului.
2. Când spune el: simulatorul și testarea cu agenți în joc, apoi o rundă de reparații pe dovezi; după ea, la cererea lui, unirea în `main`.
3. Calculatorul colaboratorului: mediul, testele fără joc, apoi instalarea (`docs/mediu-de-lucru.md`). **Neîncercat pe PikaOS.**
4. Proba în doi, în jur de 10 ianuarie 2027, apoi etapele din `docs/stare-si-drum-1.0.md`.

## Nesigur din Beta 1.7
- De ce nu s-au putut ridica armele într-o bătălie obișnuită nu e dovedit. Dacă se repetă: rândurile `[COOP-PICK]` din `coop_metrics_client.log`.
- Saltul pe hartă (punctul 8): cele două cauze reparate sunt reale în cod, dar nu e dovedit că ele dădeau saltul văzut.
- Întoarcerea din scenă pe hartă a rămas ~5,5 s. De măsurat pe client, între rezultat și reconectare.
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

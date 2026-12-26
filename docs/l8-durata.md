# L8: sesiunea lungă

Stare la 2026-12-26: scriptul și raportul sunt gata și trec testele fără joc. **`tests/soak.sh` este NERULAT cu jocul.**

## Fișiere
| Fișier | Ce face |
|---|---|
| `tests/soak.sh` | joacă sesiunea: doi clienți, drum, lupte, salvări; ia probe din procese; nu intră în `run_all.sh` |
| `tests/soak_report.py` | citește folderul sesiunii și dă verdictul; merge și separat: `python3 tests/soak_report.py <folder>` |
| `tests/test_soak_report.py` | 24 de teste pe jurnale scurte (~2 s) |
| `tests/test_soak.py` | `soak.sh` întreg, cu servere și clienți falși, fără porturi (~75 s, testele rulează deodată) |

`run_all.sh` ia singur ultimele două, fiindcă rulează orice `tests/test_*.py`.

## Ce face o sesiune
Lume nouă, două personaje, apoi runde: amândoi merg pe hartă, unul (cu rândul) își completează trupa la 30 de oameni din meniul de test și se bate cu tâlharii,
iar celălalt merge mai departe pe hartă. Salvare cerută la 5 minute și la final, pe lângă cele făcute singur de joc.
Se termină după 120 de minute **și** 10 lupte; dacă luptele nu ajung, mai are 60 de minute.

| Cod de ieșire | Înseamnă |
|---|---|
| 0, `RESULT: PASS` | dovadă: cel puțin 120 de minute și 10 lupte, fără defect |
| 1, `RESULT: FAIL` | fiecare motiv are linia lui, `FAULT: …` |
| 3, `RESULT: TRIAL ONLY` | probă scurtă fără defect; nu e dovadă |

**Ghinion** (luptă pierdută, atac pe drum): lumea se abandonează și ceasul pornește de la zero, cel mult 4 lumi. Timpul nu se adună, fiindcă o sesiune lungă
înseamnă aceleași procese fără întrerupere. Defectele din lumile abandonate se numără. Un program căzut e defect, chiar dacă a fost și un atac.

## Ce înseamnă defect
- **Proces căzut:** la 10 s se verifică serverul de campanie, cele două de luptă, ajutorul `wtick` și cei doi clienți (același PID, aceeași oră de pornire).
  Se caută și fișiere `_crash.txt`, „Dumping call stack” și linia `EXIT` din ieșirea programelor.
- **Rezultat aplicat de două ori:** mai mult de o linie `TEST TRUPA … id=#<luptă>` pentru aceeași trupă, sau mai mult de o linie `SAVAS BITTI` pentru aceeași luptă.
  În plus, dacă următorul raport al trupei arată încă o dată pierderile sau câștigul.
- **Pauză peste 1 s**, vezi mai jos.
- Adăugate de mine, fiindcă altfel sesiunea nu ar fi ce spune că este: un jucător ieșit din joc, o trupă care nu s-a mișcat deloc, o salvare neconfirmată, un proces nesupravegheat peste 60 s.

Luptele anulate (`SAVAS IPTAL`) și liniile cu `ERROR` se afișează; singure, în raport, nu pică testul. În `soak.sh`, o luptă anulată oprește sesiunea.

## Cum se măsoară pauzele
Serverul de campanie scrie `DURAKLAMA: sure=<ms> kayit=<0|1> … toplam=<n>` când o tură a buclei jocului ține cel puțin 150 ms. `kayit=1` înseamnă că în tura aceea a și salvat;
atunci raportul scade durata salvării (`KAYIT: … sure=`) și judecă doar restul. Pauzele dinaintea primului jucător (încărcarea lumii, până la 1,7 s) nu se numără.

Din această ramură, `coop_server_stall_look` (`module_coop_v47.py`) scrie **fiecare** pauză de cel puțin 1000 ms, oricât de lungă. Înainte scria cel mult o linie la 5 s și
nimic peste 60 s. Pauzele mai scurte rămân la o linie la 5 s, dar `toplam` le numără pe toate; raportul spune câte au fost doar numărate. Nu se mai deduce nimic.
Pe jurnale făcute cu un modul mai vechi raportul nu poate ști de pauzele lungi nescrise; de aceea `soak.sh` refuză un modul fără schimbarea asta.

Al doilea martor: cu un jucător pe hartă, `TELEMETRI` vine exact la 15 s (340 din 340 de intervale în jurnalele vechi). O tăcere mai lungă, neexplicată de o pauză scrisă, e defect.

**Controlul măsurării:** proba scurtă oprește intenționat serverul de două ori câte 1,5 s (`SIGSTOP`), la mai puțin de 5 s una de alta, și cere ca ambele pauze să apară în jurnal. Dacă lipsește una, proba pică și cifrele despre pauze nu valorează nimic.

**Memoria** nu e în jurnale: `soak.sh` citește `VmRSS` și `VmSwap` din `/proc` la 10 s. Raportul dă prima, cea mai mare, ultima valoare, creșterea pe oră și un șir la 15 minute.
Nu există prag, fiindcă planul nu cere unul.

## Pașii probei
Condiții: principala a dat rândul; L5 și L7 au terminat; Steam pornit; calculatorul la priză; niciun client sau server de probă pornit.
Din rădăcina copiei care conține ramura:

1. Modulul din această ramură, în copia de probă (`BUILD_OK`, 1–2,5 minute):
   ```bash
   tools/build-mod.sh
   ```
2. ```bash
   python3 tests/test_compiled.py
   ```
3. Proba scurtă, 8 minute și 2 lupte. Trebuie să se termine cu `TRIAL ONLY`, cod 3:
   ```bash
   systemd-inhibit --what=idle:sleep bash tests/soak.sh --minutes 8 --battles 2
   ```
4. Sesiunea adevărată, peste 2 ore, în fundal. `systemd-inhibit` ține calculatorul treaz, fără `sudo`:
   ```bash
   systemd-inhibit --what=idle:sleep bash tests/soak.sh
   ```
5. Totul rămâne în `~/Games/warband-omerf-test/logs/soak-<data>/`: `report.txt`, `events.tsv`, `samples.tsv`, `world<N>/` (jurnale; la eșec și ecranele).
   Raportul se poate reface oricând din folder.
6. După primul PASS: șterge blocul „NERULAT” din `soak.sh` și schimbă starea de aici.

## Ce se poate strica la prima rulare
- **Locuri de click noi**, calculate din ordinea butoanelor, neîncercate: „Heal regular troops” (341, 595). „+10000 denars” și „Restore health…” se caută prin citirea ecranului;
  dacă nu se citesc, scriptul spune și merge mai departe, dar fără mâncare trupa poate slăbi în 2 ore.
- Meniul de test cu doi jucători deodată (`--test-world --two` împreună): nefolosit până acum.
- Drumul: direcțiile sunt cele din `e2e_two.sh`; după multe runde trupele pot ajunge lângă un oraș, un râu sau tâlhari.
- Prizonier după o luptă pierdută: lumea se abandonează, nu se încearcă eliberarea.

## Verificat fără joc
- Schimbarea din mod: 3 teste de logică (`StallTests`), dintre care două picau înainte; modulul se compilează într-un folder temporar.
- Raportul, pe patru jurnale adevărate de campanie: găsește luptele (4 și 4), salvările (10 și 10) și nu inventează pauze sau rezultate duble.
- `soak.sh`, cu programe false: sesiune întreagă, luptă pierdută urmată de lume nouă, server de luptă omorât, rezultat dublat, pauză făcută intenționat. Clientul fals
  răspunde „da” la orice întrebare despre ecran, deci textele și locurile de click **nu** sunt dovedite.

## Nedovedit și rămas
- Tot ce ține de joc.
- **`soak.sh` nu se potrivește încă cu modul de acum; nu-l porni până nu e adaptat.** După unirea cu `l5-doi`, „Fight looters here” îl aduce și pe celălalt jucător în luptă
  (lumea și identitatea de test pornite), iar `fight()` presupune că el rămâne pe hartă. Lupta împreună se adaugă după ce trece `e2e_battle_two.sh`; raportul acceptă deja
  două trupe în aceeași luptă.
- Sesiunea folosește `tools/server-test.sh`, nu lansatorul, deci repornirea automată și copiile lansatorului nu sunt puse la încercare aici.

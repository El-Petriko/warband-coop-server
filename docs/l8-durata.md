# L8: sesiunea lungă

Stare la 2026-12-26: **rulată cu jocul 55 de minute fără întrerupere, 7 lupte câștigate din 7, fără niciun defect al jocului.** El-Petriko a decis că ajunge;
pragul din plan era de 120 de minute și 10 lupte, deci `soak.sh` nu a dat niciodată `RESULT: PASS`.

| Rulare | Rezultat |
|---|---|
| probă, 11 minute, 2 lupte | `TRIAL ONLY`, fără defect |
| 26 de minute, 3 lupte | oprită din vina testului: trupa a intrat într-un sat, iar testul știa să iasă doar din orașe. Reparat, încercat de 3 ori în joc |
| 55 de minute, 7 lupte | oprită din vina testului: trupa în colțul dintre mare și munte, la (-78, 64). Reparat cu patru direcții de rezervă |

- În cele 55 de minute: niciun program căzut, 0 linii de eroare, 40 de salvări de cel mult 0,17 s, nicio pauză peste 1 s, toate rezultatele potrivite cu fișierele serverului.
- **Limită cunoscută: memoria clienților crește** cu ~50 MB la fiecare luptă (RAM + swap: 1.730 MB la început, ~2.050–2.100 MB la 55 de minute) și nu s-a oprit. Cauza nu e căutată.
  Serverul de campanie e stabil (187 MB).
- Direcțiile de rezervă nu au fost folosite încă în joc: din același colț, testul a ieșit și pe o direcție veche. Ieșirea din castele nu e încercată.
- Neîncercat: peste 55 de minute, atacurile pe drum pe durată lungă.

## Fișiere
| Fișier | Ce face |
|---|---|
| `tests/soak.sh` | joacă sesiunea: doi clienți, drum, lupte, salvări; ia probe din procese; nu intră în `run_all.sh` |
| `tests/soak_report.py` | citește folderul sesiunii și dă verdictul; merge și separat: `python3 tests/soak_report.py <folder>` |
| `tests/test_soak_report.py` | 27 de teste pe jurnale scurte (~2 s) |
| `tests/test_soak.py` | `soak.sh` întreg, cu servere și clienți falși, fără porturi (~75 s, testele rulează deodată) |

`run_all.sh` ia singur ultimele două, fiindcă rulează orice `tests/test_*.py`.

## Ce face o sesiune
Lume nouă, două personaje, apoi runde: amândoi merg pe hartă, își completează trupele la cel puțin 20 de oameni (ai clientului 2 sunt antrenați, ca trupele să nu se confunde),
apoi se bat **împreună** cu tâlharii. Lupta o cheamă pe rând unul și celălalt. Fiecare își ia prada, cât are loc în rucsac.
Luptele se împart egal pe durată, cam 15 în 120 de minute; între ele, cei doi merg pe hartă. Înainte se lupta în fiecare rundă, adică de vreo 30 de ori, și fiecare luptă poate fi pierdută. Salvare cerută la 5 minute și la final, pe lângă cele făcute singur de joc.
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
- **Rezultat greșit pentru unul dintre jucători:** după fiecare luptă, `tests/battle_check.py` (de la L5) compară trupa fiecăruia cu fișierele serverului de luptă: morți, răniți, aur, partea din pradă.
  Lipsa rezultatului la unul dintre ei e tot defect. După luarea prăzii, încă un raport nu are voie să arate mai multe lucruri, mai mult aur sau alt număr de oameni.
  Sesiunea continuă după o nepotrivire, ca să se vadă dacă se repetă; fișierele luptei rămân în `world<N>/files-battle<luptă>`.
- **Pauză peste 1 s**, vezi mai jos.
- Adăugate de mine, fiindcă altfel sesiunea nu ar fi ce spune că este: un jucător ieșit din joc, o trupă care nu s-a mișcat deloc, o salvare neconfirmată, un proces nesupravegheat peste 60 s.

**Aur mai puțin decât cel câștigat** se afișează, dar nu pică testul: lefurile se plătesc la 168 de ore de joc, adică la ~11 minute, și pot cădea chiar în timpul comparației.
Dacă apare la aproape fiecare luptă, nu mai sunt lefurile.

Luptele anulate (`SAVAS IPTAL`) și liniile cu `ERROR` se afișează; singure, în raport, nu pică testul. În `soak.sh`, o luptă anulată oprește sesiunea.

## Cum se măsoară pauzele
Serverul de campanie scrie `DURAKLAMA: sure=<ms> kayit=<0|1> … toplam=<n>` când o tură a buclei jocului ține cel puțin 150 ms. `kayit=1` înseamnă că în tura aceea a și salvat;
atunci raportul scade durata salvării (`KAYIT: … sure=`) și judecă doar restul. Pauzele dinaintea primului jucător (încărcarea lumii, până la 1,7 s) nu se numără.

Din această ramură, `coop_server_stall_look` (`module_coop_v47.py`) scrie **fiecare** pauză de cel puțin 1000 ms, oricât de lungă. Înainte scria cel mult o linie la 5 s și
nimic peste 60 s. Pauzele mai scurte rămân la o linie la 5 s, dar `toplam` le numără pe toate; raportul spune câte au fost doar numărate. Nu se mai deduce nimic.
Pe jurnale făcute cu un modul mai vechi raportul nu poate ști de pauzele lungi nescrise; de aceea `soak.sh` refuză un modul fără schimbarea asta.

Al doilea martor: cu un jucător pe hartă, `TELEMETRI` vine exact la 15 s (340 din 340 de intervale în jurnalele vechi). O tăcere mai lungă, neexplicată de o pauză scrisă, e defect.
Cât sunt amândoi în luptă, `TELEMETRI` lipsește și rămâne doar linia `DURAKLAMA`.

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

## Drumuri liniștite
În jurnalele de la L5, tâlharii au atacat cam o dată la 9 minute de mers cu o trupă de 11 oameni. Un atac înseamnă lume nouă și ceas de la zero, deci 120 de minute nu ar fi trecut aproape niciodată.
De aceea `soak.sh` pornește serverul cu `tools/server-test.sh start … --quiet-roads` (`test_quiet_roads=1` în `[Coop]`): nimeni nu mai vânează jucătorii pe hartă. Merge doar împreună cu `test_identity=1`,
e oprit implicit și nu schimbă nimic pentru `e2e_battle_two.sh` sau pentru un server obișnuit. **Prețul: sesiunea lungă nu încearcă atacurile pe drum**; raportul scrie asta.
Dacă un jucător dă totuși peste o trupă, regula veche rămâne: `AMBUSHED`, lume nouă, cel mult 4.

## Ce vine din `e2e_battle_two.sh`, dovedit în joc
- `join()`: lupta pornește cu numele de profil și cu `toplam parti=3` (ambele trupe); amândoi sunt pe câmp la două linii `stage=132` cu numărul luptei.
- `spoils()`: textele ecranului de pradă, ale rândului „Claim loot” și locul fix pentru „Return to the map.”, care nu se citește (45 de puncte sub rândul prăzii, altfel y=643).
- `tests/battle_catch.py` copiază fișierele luptei; bucla veche cu `cp` pierdea fișiere și nu lua `coop battle <slot>.ini`, cerut acum de `battle_check.py`.
- Un atac nu scuză nimic între începutul luptei și numărarea ei. Modulul din copia de probă trebuie să fie exact cel din ramură.
- De la L6: clicurile de drum se opresc când jucătorul intră într-un oraș.

Diferențe față de L5: serverele pornesc cu `tools/server-test.sh`, deci două servere de luptă, nu patru; clienții nu se repornesc, fiindcă sesiunea cere aceleași procese.
Înainte de pornire se șterg din copia de probă fișierele `coop battle *.ini` și `coop pb *.ini` ale lumilor vechi: au aceleași numere de luptă.

## Ce a rămas presupunere
- **Celălalt jucător așteaptă în meniul de test, nu pe hartă.** Ieșirea din meniu nu e vizibilă, iar L5 o ocolea repornind clientul. În jurnale, serverul nu mai știe de niciun meniu la ~4 s după deschiderea paginii,
  iar cel care cheamă lupta e luat din aceeași pagină. Că merge și pentru celălalt nu s-a văzut. Dacă pică, mesajul e „battle did not start with both parties” sau „1 of 2 players are in battle”.
- **Clientul 2 cheamă lupta.** L5 a încercat doar cu clientul 1. Dacă nu merge, pune `a=1 b=2` în bucla de la sfârșit.
- **Drumurile liniștite** au doar teste de logică.
- **„Heal regular troops”** (341, 595) e loc de click calculat. „Restore health, food and morale” și „+10000 denars” se caută prin citirea ecranului; dacă nu se citesc, scriptul spune și merge mai departe,
  dar fără mâncare trupa poate slăbi. Aurul se cere doar sub 100 de denari, fiindcă tâlharii caută bogații.
- **Rucsacul:** prada se ia doar cât rămâne loc de mâncare (cel mult 25 de obiecte). Mărimea adevărată a rucsacului nu e măsurată.
- **Doar prizonieri, fără pradă:** locul ieșirii se socotește de la ultimul rând „Claim”; cazul nu a apărut la L5.
- **Drumul:** direcțiile sunt cele din `e2e_two.sh`; după multe runde trupele pot ajunge lângă un oraș sau un râu. După luptă, trupa adusă îl urmează pe cel care a chemat, până la primul ordin propriu.
- Prizonier după o luptă pierdută: lumea se abandonează, nu se încearcă eliberarea.

## Verificat fără joc
- Schimbările din mod: pauzele, 3 teste de logică (`StallTests`), dintre care două picau înainte; drumurile liniștite, un test nou și unul extins. Modulul se compilează într-un folder temporar.
- Raportul, pe patru jurnale adevărate de campanie: găsește luptele (4 și 4), salvările (10 și 10) și nu inventează pauze sau rezultate duble.
- `soak.sh`, cu programe false: sesiune întreagă, luptă pierdută urmată de lume nouă, luptă în care intră doar unul, server de luptă omorât, rezultat dublat la un singur jucător, pauze făcute intenționat. Clientul fals
  răspunde „da” la orice întrebare despre ecran, deci textele și locurile de click **nu** sunt dovedite.

## Nedovedit și rămas
- Vezi „Stare”, sus.
- Sesiunea folosește `tools/server-test.sh`, nu lansatorul, deci repornirea automată și copiile lansatorului nu sunt puse la încercare aici.

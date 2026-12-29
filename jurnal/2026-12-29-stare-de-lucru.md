# warband-coop-server: starea de lucru, copie din 2026-12-29

Înlocuită de `STATE.md` la unirea Beta 1.5 în `main`. Păstrată pentru istoria versiunilor, capcane și acorduri.

Rescris 2026-12-29, după pachetul Beta 1.4. La reluare se citește doar fișierul ăsta; din `PROJECT.md` doar „Mod de lucru”.
Scop: campanie coop aproape identică cu vanilla, ajustată pentru coop. La alegere: ca în vanilla.

## Cum se rulează
- Joc: `warband-coop` (meniul) sau `coop host`; oprire cu salvare: din meniu sau `coop stop`. Steam trebuie pornit.
- Teste fără joc: `tools/build-mod.sh`, apoi `nice -n 19 bash tests/run_all.sh --no-e2e`. Pachet: `tools/package.py build`, dezarhivat într-un folder gol, `./instaleaza`, cu lumea oprită.
- **Build-ul scrie în `~/Games/warband-omerf-test`, comun tuturor copiilor git:** un singur build sau test odată; după unire, build din nou înainte de suită. Un build cu `COOP_TEST_DIR` propriu nu îl atinge (`w7.md`).

## Status
- **Înainte, din 2026-12-28, 19:23: Beta 1.1 = `2026.12.28-4e989750`** (jucată de El-Petriko în aceeași seară). Lista lui El-Petriko cu 11 puncte, `sessions/2026-12-27_03_coop-12-probleme/warband-coop-to-fix.original` (lista de lucru, la zi, cu altă numerotare: `~/Desktop/warband-coop-to-fix`), e jucată pe **Alpha 1.1** (`a3ea5edf`), nu pe Beta: 1, 2, 3, 6, 8 se reprobă întâi pe Beta. Numele din meniu: `VERSION_NAME` în `launcher/menu.py`.
- `main` de pe GitHub = `6ff5248` (ca `l13-decizii`). `main` local a rămas în urmă (`ffd9f73` plus notițele) și e urcat ca ramura `notite`; la unire, conflicte în `PROJECT.md`, `STATE.md` și două documente. GitHub (`El-Petriko/warband-coop-server`, **public**, așa rămâne, hotărât 2026-12-29): toate ramurile, urcate 2026-12-29. Unirea în `main`: se întreabă. Înainte de push se caută date sensibile.

| Ramura | Copia, în `~/Projects/warband-coop-wt/` | Ce are |
|---|---|---|
| `l13-decizii` | `l9-scene` | baza: Ctrl, ieșirea din luptă, pauza comună, obiectele refuzate; documentele |
| `l22-cal-ordine` | `l18-doi` | Beta 1.4, cea mai nouă, din `l21-lista` (Beta 1.3) |
| `l23-timp` | `l23-timp` | **Beta 1.5 = `2026.12.29-2beac3ab`, INSTALATĂ 2026-12-29 peste 1.3 (are și tot ce e în 1.4); El-Petriko, după prima probă: „în mare, mai bine”.** Tot din Beta 1.4 (`c6087fa`) plus timpul: 10x prin acord, Ctrl scurt, butonul de pe hartă cu petic nou în motor (`tools/map_button.py`). `docs/l17-timp.md`; lista: `sessions/2026-12-29_02_coop-timp-buton/lista-beta-1.5.md`. Pe GitHub, neunită |
| `l21-lupta`, `l18-sim` | `l18-joc`, `l18-sim` | unite, libere |

`l17-ordine` și `l17-ecrane` sunt unite în `l13-decizii` (`007a5ce`): build bun, toate testele fără joc trec. Rapoartele vechi: `w7.md`, `w9.md` în
`~/claude-workspace/sessions/2026-12-27_03_coop-12-probleme/`. Tot acolo `heavy.sh`: orice build sau test greu trece prin el (unul singur în total, sub 95 °C, nu cât joacă El-Petriko).

## Pași rămași, în ordine
0. **Beta 1.4 = `2026.12.29-c6087fa4`, pachet în `~/Downloads/`, NEINSTALATĂ (se întreabă), neîncercată în joc.** Calul în sat și la poarta orașului; ordinele F ținute de modul. Raport `w10.md`, listă `lista-beta-1.4.md`, în folderul sesiunii de mai jos. Fără push, neunită.
   - **Beta 1.3 = `2026.12.29-5616faf4`, instalată și jucată 2026-12-29, 09:51-09:59** (jurnale în `logs-1.3/`). Înainte: Beta 1.2 (`a5bae602`), jucată 2026-12-29, 08:41-09:01.
   - Ramura `l21-lista` (copia `l18-doi`), din `l20-lista`; `l21-lupta` (copia `l18-joc`) e unită în ea. Local: fără push, neunite în `l13-decizii` sau `main`.
   - Lista de 8 puncte (`~/Desktop/warband-coop-to-fix`): planul în `PROJECT.md`, „Plan”; rapoarte `w1`-`w9.md` și lista de probat `lista-beta-1.3.md` în `~/claude-workspace/sessions/2026-12-29_01_coop-8-puncte/`.
   - Teste: build bun și testele mici ale schimbărilor (7 grupuri + `test_menu`). Suita întreagă și jocul ascuns NU au rulat, la cererea lui El-Petriko: probează el.
   - Reparate în cod: 4, 7, 2, 3, 5, charge (1). Reparate abia în 1.4: steagul (1), calul în sat (6). Doar jurnal: salturile pe hartă (8, plus Ctrl 300 ms și salvarea amânată).
   - **Următorul pas:** instalarea 1.4, apoi El-Petriko joacă după listă. Jurnale de citit: `TERFI` și `COOP-PARTY` (4), `MANHUNT_START` (7), `IZ-TRUPA` (1), `IZ-PARTI` (5: `sterse_la_start` > 0), `IZ-CAL` (6), `IZ-SALT` (8).
   - Jurnalul clientului cu aceste rânduri: `coop_metrics_client.log`, sub `~/Games/warband-coop/pfx-client/.../WSE/CoopCampaign/`.
   - Capcane: clientul începe un joc nou la fiecare conectare, deci globalele lui se șterg; WSE2 nu inversează `neg|call_script`; un script din fiecare cadru nu are voie să eșueze.
   - Lăsate din Beta 1.2: mersul sătenilor (`coop_walker_pace` = 40; aleargă: 30, se târăsc: 50); negustorii din scene nu deschid magazinul; gărzile și trecătorii pot primi fereastra veche.
1. El-Petriko joacă Beta 1.1 (instalată) și merge pe `~/claude-workspace/sessions/2026-12-27_03_coop-12-probleme/lista-beta.md`; ce raportează se repară.
   - `l13-decizii` `4e98975` (28.12: suita 48/48, simulatorul 34/34, `e2e_spoils` și `e2e_battle_two` PASS). Beta 1.0, `45be057`, pe `717d910` (codul jocului, același): suita 48/48, 14 scenarii în doi, 20 de semințe `--random 200` (5201–5220), `e2e_battle_two` PASS întreg, cu motorul din pachet la client. După el doar numele versiunii: meniul, lansatorul și pachetul retestate.
   - reparate la Beta: recenzia (`w21`, `w24`), evadarea (`w25`: eliberatul trecea printr-un zar), satul salvat (`w23`). Ceasul diferit era al clientului de probă, cu motor vechi; `tools/prepare.sh` îl face acum din `files.go`.
2. Făcut (`ad25260`), în Beta 1.1: punctul C din `docs/roadmap-1.0.md` (ferestrele de după victorie, una după alta).
3. Proba în doi oameni, în jur de 2027-01-10. Apoi mecanicile lăsate după Beta: nunta, ospețele, pretendenții, solii, miniștrii, certurile companionilor.
4. Opțional: text propriu la eliberarea din temniță, acum e cel vanilla („exchange you with another prisoner”); în doi, nejucate în simulator: cucerirea, venitul fiefului, turneul.
   Sesiuni noi pornesc doar pe o tură începută cu un mesaj al lui El-Petriko; altfel, `sonnet-worker`. Suita: `heavy.sh`, pe 4 fire; `test_launcher.py` durează ~3 minute la rând, se poate împărți pe nume de test. Jocul ascuns rulează doar înainte de un pachet.

## Greșeli găsite în doi
Reparate, văzute doar în memorie (`w10.md`): asediul prietenului, jaful repetat, fieful din meniu vechi, răscumpărarea unui prizonier plecat, orice meniu vechi (condiția se verifică la alegere).
Reparate la Beta: asediul comun, pacea, răsplata la satul cu bandiți, evadarea, cele 10 riscuri din `docs/l19-mecanici-doi.md`, în afară de doamna curtată de amândoi (după Beta).

## Așteaptă răspuns
Nimic. Hotărât 2026-12-27: lista scurtă pentru Beta (nunta, ospețele, pretendenții, solii, miniștrii, certurile companionilor după Beta), 200 de partide la întâmplare, o trecere finală, o recenzie; testele în doi le face El-Petriko după o listă, eu doar o probă scurtă înainte de pachet.

## Blocate
Nimic.

## De ținut minte din Alpha 1.2
- Steagul: ține F1 intenționat. Motorul nu anunța modulul, iar modulul retrimitea oamenii la atac la fiecare secundă (`w5.md`, `docs/l17-reparatii.md`). Presupus: `order_flag_is_active` merge pe client; un `hold` pus de motor după 6 s ar opri oamenii.
- Fereastra de prizonieri: dovedită în joc pe 2026-12-28 (`docs/l17-prizonieri.md`).
- Starea 5 a mesajului 251 trebuie păstrată în orice meniu nou: altfel prada neîncăpută se pierde.
- Loviturile: nu se repară nimic fără să i se spună întâi; vechiul „1 din 25” era o măsurătoare greșită (`docs/l17-lovituri.md`).

## Acorduri de la El-Petriko, 2026-12-27
- Lista până la Beta și implementarea ei; jocul ascuns cu doi jucători virtuali, cât timp nu joacă el.
- Pauza comună; planul meniurilor cu răspunsurile implicite.
- Se lucrează în buclă, fără oprire între pași, până la un rezultat finisat, limită sau o decizie care e doar a lui (`prompt-beta.md`).
- Se întreabă în continuare: push, `main`, instalarea, oprirea lumii lui, orice schimbare la lovituri.

## Reguli care se uită ușor
- Întâi cauza dovedită, apoi reparația, cu test care pică înainte.
- Cel mult doi copii care scriu cod deodată, pe copii git diferite; `module_coop_scripts.py` pe rând sau cu unire atentă.
- Fără teste cât joacă el (laptopul ajunge la 88 °C). Testele grele cu `nice`.
- Commituri convenționale în engleză, la trecut, fără `Co-Authored-By`. Fără `sudo`, publicare, cheia serială, ștergeri de salvări, reset, stash. Fără căutări recursive prin `~/Games/warband-coop`.
- **De la telefon, aplicația refuză sesiuni noi în foldere nedeschise la calculator** (`l9-scene`, `l17-*`, 2026-12-27). Copiii pornesc din `~/claude-workspace`, cu căi absolute în brief (neîncercat încă).

## Documente (pe `l13-decizii`, în `docs/`)
`roadmap-1.0`, `l18-jucatori-virtuali`, `l17-timp`, `l17-reparatii`, `l17-meniuri`, `l17-prizonieri` (pe `l17-ecrane`), `l17-lovituri`, `l16-probleme`, `l15-meniu`, `l5-doi` (testul cu doi clienți).
`docs/l13-raport.md` (codurile S1–S12, V5…) e doar pe `main`, în `~/Projects/warband-coop-server/docs/`. Unealta pentru motor: `~/claude-workspace/sessions/2026-12-27_03_coop-12-probleme/dis/`.

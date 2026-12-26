# warband-coop-server: starea la zi

Rescris 2026-12-26, 19:35. La reluare se citește doar fișierul ăsta; din `PROJECT.md` doar „Mod de lucru”.
Scop: harta lumii să se simtă ca în vanilla. Nu 1 la 1, dar același feeling. Restul testelor așteaptă harta.

## Cum se rulează
- Joc: `~/Games/warband-coop/coop host`, oprire cu salvare: `coop stop`. Steam trebuie pornit.
- Teste fără joc: `nice -n 19 tests/run_all.sh --no-e2e`. Pachet: `tools/package.py build`, dezarhivat într-un folder gol, `./instaleaza`, cu jocul oprit.
- Versiunea instalată: `~/Games/warband-coop/program/VERSIUNE`.

## Făcut și încercat de El-Petriko (până la `c34f979a`)
- Mersul lin („în sfârșit smooth”), camera rămâne unde e pusă, răspunsul la direcție, a doua discuție, dialogul de aproape: „e mai bine acum”.
- Ceasul se recuperează treptat. Umbre fixe, de probă (`bMapSunMoves=false`): ziua arată bine, noaptea nu a fost văzută.

## Făcut și instalat, neîncercat în joc (`1d903506`)
- Protecția după captivitate: 15 s în loc de 45. De ea nu îl atacau ostilii.
- Întâlnirea cu jucătorul se deschide la 0,22 unități (era ~0,28; urmăritorii 0,40, acum 0,25). Mai jos de 0,18 nu se poate.

## De făcut, în ordine
1. **Space oprește toată lumea.** Studiat, cu plan, nescris: `docs/l10g-pauza-aggro.md`, secțiunea 3. Decizie: lumea stă când toți jucătorii de pe hartă au cerut pauză; singur, imediat.
2. **Salvările** opresc lumea ~167 ms, uneori în mers: O1 și O3 din `docs/l10h-performanta.md`. Aceleași fișiere ca punctul 1, deci după el.
3. **Comparația cu vanilla:** MangoHud în ambele jocuri, rezultate în `~/warband-perf/`. Neîncercat pe clientul coop.
   De lămurit: coop desenează la 1024x787, deși se cere 1600x900. Întrebat, fără răspuns: cât de mare e fereastra.
4. **De decis de El-Petriko:** celelalte trei locuri care citesc greșit clicul (ciocnirea din mers, clicul pe prietenul cu care mergi, salvarea). Ultimul e chiar O1.
5. `test_soak` a picat de două ori în suita întreagă și a trecut singur de fiecare dată. Fișierele lui nu s-au schimbat. Cauza nu e prinsă.

## Reguli care se uită ușor
- Întâi cauza, apoi reparația. Nicio probă automată în joc fără acordul lui El-Petriko. El decide ce se simte bine.
- Cel mult doi copii deodată, pe fișiere diferite, în copiile `~/Projects/warband-coop-wt/l9-scene` și `l9-harta` (ambele libere). Testele grele cu `nice`: laptopul ajunge la 88 °C.
- Când joacă el ca să judece fluiditatea, nu rulează nicio sesiune teste.
- Commituri fără `Co-Authored-By`. Fără push, publicare, `sudo` sau atingerea cheii seriale.

## Documente
Copii → document: A `l10a-mersul`, B `l10b-timp-intalniri`, C `l10d-intalniri`, D `l10e-directia`, E `l10g-pauza-aggro`, F `l10h-performanta`. Probele lui: `l10c-proba-2`, `l10f-proba-3`.

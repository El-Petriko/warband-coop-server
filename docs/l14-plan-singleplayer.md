# L14: restul mecanicilor din singleplayer (questuri, fiefuri, regat)

Plan din 2026-12-27, din cod, fără probă în joc. Se aprobă pe valuri sau pe ID-uri.
**Pe scurt:** cele mai multe mecanici sunt deja legate la coop. Dialogurile, meniurile și evenimentele personale din Native trec printr-o punte, separat pentru fiecare jucător; din 2.773 de replici, doar 5 sunt scoase.
Munca e deci: (1) reparat ce știm că e rupt, (2) parcurs fiecare lanț cap-coadă, (3) construit puținul care lipsește.

**Dovada:** ✔ verificat de mine la sursă; ○ citit de un worker, cu fișier și linie; ? presupus.

## Ce știm că nu merge
| ID | Ce vede jucătorul | Dovada | Reparația | Mărime |
|---|---|---|---|---|
| **R1** | Niciun regat nu cade; rebeliunea nu se poate câștiga; nu ești eliberat de jurământ când regatul tău dispare | ✔ declanșatorul 76, oprit pe server | repornit, sigur pentru doi jucători; test cu un regat golit | mediu |
| **R2** | Al doilea jucător cu același quest nu îl poate termina: mutat cireada, vite pentru sat sau armată, bârlogul de bandiți, provocarea la război | ✔ cireada, bârlogul, provocarea; ○ restul | verificările mutate în partea care rulează pentru fiecare jucător | mediu |
| **R3** | Questul celui de-al doilea jucător nu expiră niciodată | ✔ `module_simple_triggers.py:3206`, `coop_quest_daily` | zilele scad separat pentru fiecare | mic |
| R4 | Ca rege, nu poți da unui lord al tău cetatea cucerită | ○ dialogul pornește doar din meniul `castle_taken`, sărit | meniul din Native la cucerire | mediu |
| R5 | Unele efecte de stăpân de sat sau oraș merg doar pentru jucătorul din singleplayer | ○ 6 locuri găsite, 71 de rânduri de citit ✔ | un singur audit pe `trp_player` în declanșatoare | mediu |
| R6 | Fără rapoarte de sat/oraș și fără prețuri și producție | ○ | arătate ca text, din calculele Native | mediu |
| R7 | Fără luptă de antrenament la maestrul de arenă | ○ replică scoasă | scena de arenă, pe calea turneului | mediu |
| R8 | Fata răpită: eliberarea prin luptă e scoasă, rămâne răscumpărarea | ○ | grupul ei adăugat pe server | mic |
| R9 | Prologul cu negustorul (4 questuri) lipsește | ○ | îl las la urmă: e introducerea pentru un singur jucător | mare |

## Ce există, dar nu a fost parcurs cap-coadă
| Zona | Ce se verifică |
|---|---|
| **Questuri de lord** | taxe cu revoltă, iobagi fugiți, spion, prins un lord, escortat o doamnă |
| **Questuri de oraș și sat** | caravana, bandiții, antrenat țăranii, satul ocupat de bandiți, pacea între lorzi |
| **Fiefuri** | primire, clădiri și efectele lor, garnizoană, cufăr, temniță, ateliere, sat jefuit sau cetate asediată cât ești departe |
| **Regat** | mercenar → vasal → mareșal → fief; regat propriu, ministru, soli, vasali; un jucător rege și celălalt vasalul lui |
| **Pretendenți** | sprijinit un pretendent, război, încoronare (după R1) |
| **Viață** | curtare, nuntă, ospăț, duel, captivitate, evadare, răscumpărare, misiunile companionilor |

Merg, urmărite în cod de la primire la predare: mesajele, recrutarea de trupe, prizonierii, datoria, chirurgul și companionul împrumutat, fugarul, negustorul, vinul, grânele, taxele săptămânale, jurnalul de questuri. Lupta cu bandiții de noapte din oraș ✔.

## Valurile
| Val | Conține | Gata când |
|---|---|---|
| **1. Reparații sigure** | R1, R2, R3, R8 | teste cu doi jucători pe același quest; un regat golit cade; suita trece |
| **2. Questuri** | toate, pe un test în memorie: primit → îndeplinit → predat, expirat, abandonat, pentru jucătorul 1, apoi 2, apoi amândoi | fiecare quest are testul lui; ce pică se repară pe loc |
| **3. Fiefuri** | R4, R5, R6 și lanțul primire → clădire → venit → apărare | la fel, plus o probă a ta într-o lume cu un sat și un castel |
| **4. Regat și pretendenți** | lanțurile de mai sus, cu doi jucători în același regat, în regate diferite, rege și vasal | la fel, plus o probă a ta |
| **5. Viață și arenă** | R7, curtare, nuntă, ospăț, duel, captivitate, companioni | la fel |
| La cerere | R9 | hotărăști tu dacă merită |

**De ce teste în memorie:** suita rulează deja codul modulului fără joc, deci un quest se parcurge în secunde, nu în ore de campanie. Scenele și luptele rămân pentru proba ta, una la sfârșitul fiecărui val.
**Riscul mare:** R1. Într-o lume veche, un regat deja golit cade în prima zi. Fac întâi o copie a salvării.

## De hotărât
1. Doi jucători pot avea același quest de la același om? Propun da, fiecare cu al lui, ca acum.
2. Prologul (R9): îl sărim? Propun da.
3. Ordinea: propun 1 → 2 → 3 → 4 → 5.

Neacoperit: votul lorzilor pentru fiefuri, companion făcut vasal, comportamentul lorzilor NPC. Detalii: `w6.md`, `w7.md` în folderul de note `2026-12-27_01_warband-l13-analiza`.

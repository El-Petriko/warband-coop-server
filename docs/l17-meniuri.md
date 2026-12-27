# L17: meniurile de după victorie și alegerile în doi

Studiu din 2026-12-27, pe `l13-decizii` la `a3ea5ed`; numerele de linie sunt de atunci.

**Starea:** El-Petriko a aprobat planul pe 2026-12-27, cu răspunsurile implicite la cele patru întrebări. Secțiunea 3 (obiectele refuzate) și pașii 1 și 2 din secțiunea 2 (fereastra de prizonieri și salvați, vezi `l17-prizonieri.md`) sunt făcute și testate fără joc, dar neîncercate în joc. Meniul are deja nume noi la primele opțiuni. Pasul 3 e făcut pe 2026-12-28, testat fără joc (`tests/logic_spoils.py`, `ChainTests`): după rezumat, „Continue...” deschide fereastra de oameni, apoi prada, apoi harta. O fereastră închisă merge mai departe abia când răspunde serverul (mesajul 251: 6 pradă gata, 7 oameni gata; 5 și 8 te țin în meniu, cu „Continue...” și „Leave the rest behind.”). O fereastră fără nimic de arătat se sare fără mesaj, ca în vanilla. Pasul 4 (scosul mesei vechi) nu e făcut. Secțiunea 4 nu e începută.

Fișierele fără cale sunt în `mod/module_system/`. „Dovedit” = citit în cod, în motor sau în jurnal. „Presupus” = încă de probat.

## 1. După victorie

### Ce e azi

Meniul e `coop_post_battle` (`module_game_menus.py:15225`): un text cu partea ta din luptă, aur, experiență și renume, apoi patru opțiuni.

| Opțiunea | Ce face de fapt |
|---|---|
| „Look over the battlefield and choose.” | Deschide masa noastră de ales (`module_coop_table.py:752`). De când prada are fereastra ei, aici au rămas doar oamenii și prizonierii. |
| „Claim prisoners and rescued troops that fit.” | Fără nicio fereastră, serverul îți dă tot ce încape, întâi prizonierii, apoi salvații (`module_coop_scripts.py:15450`). |
| „Claim loot into available backpack slots.” | Deschide fereastra originală de pradă (`module_coop_scripts.py:12218`). Numele e vechi: nu mai „ia ce încape”. |
| „Return to the map.” | Închide. Ce n-ai luat se pierde, fără avertisment (`module_coop_scripts.py:1074`). |

Primele două fac același lucru în două feluri, iar a treia are un nume greșit. De aici confuzia.

### Ce face vanilla

`total_victory` (`module_game_menus.py:4433`) nu arată nicio listă de opțiuni. Deschide ecranele singur, unul după altul:

1. mulțumirile aliatului, discuția cu fiecare lord învins, eroii eliberați;
2. fereastra cu salvați și prizonieri, numai dacă are ce arăta (`:4644`);
3. fereastra de pradă, numai dacă are ce arăta (`:4661`);
4. aurul, experiența, urmările, apoi harta.

### Ce propun

1. Rezumatul de azi, cu o singură opțiune: „Continue...”.
2. Fereastra cu salvați și prizonieri, dacă sunt.
3. Fereastra de pradă, dacă e.
4. Harta, singură.

Dispar toate cele patru opțiuni de azi. Meniul mai apare doar ca plasă de siguranță: dacă o fereastră nu s-a deschis sau serverul tocmai salva, rămâi în el cu „Continue...”, care încearcă din nou, și „Leave the rest behind.”, ca să nu rămâi blocat.

Discuțiile cu lorzii învinși rămân cum sunt; nu fac parte din schimbarea asta. Înfrângerea și retragerea (`coop_battle_over`, `module_game_menus.py:15865`) rămân la fel.

## 2. Prizonierii și salvații în fereastra originală

### Cum ar merge

Aceeași înțelegere ca la pradă: clientul arată, serverul hotărăște.

1. Clientul cere fereastra, cu numărul luptei și al recompensei.
2. Serverul trimite rândurile încă neluate din recompensa ta.
3. Clientul le pune în partida de lucru `p_temp_party` (salvații ca oameni, capturații ca prizonieri) și deschide fereastra.
4. La închidere, clientul trimite doar **ce a rămas** în stânga, pe tip de trupă.
5. Serverul compară cu ce a oferit el. Lipsește ceva: l-ai luat. E ceva în plus: ai lăsat oameni de-ai tăi, iar el scoate cel mult câți ai cu adevărat. Întâi scoate, apoi dă, ca să se facă loc.
6. Ce dă trece prin `coop_claim_reward_rows` (`module_coop_scripts.py:15450`), care verifică iar locul și notează la fiecare rând cât ai luat.

Un client care minte poate cel mult să ia ce i se cuvenea oricum. Eroii sunt ignorați de server în ambele sensuri.

**Limitele.** Serverul le ține deja: prizonieri = 5 × Prisoner Management, oameni = limita partidei (`module_coop_scripts.py:15450`, `:13708`). În fereastră le aplică motorul, dacă partida are semnul `pf_limit_members`; la garnizoană îl punem doar cât e deschisă fereastra (`module_coop_party.py:172`).

**Dacă jocul cade la mijloc.** Până la închiderea ferestrei nu s-a dat nimic. Recompensa e în fișierul ei, iar ce ai luat e notat pe rând, deci la întoarcere se oferă doar restul. Un mesaj repetat nu dă nimic a doua oară. Dacă mesajul se pierde, nu ai luat nimic și poți încerca iar.

### Ce fereastră anume

Motorul are două moduri potrivite:

| | Modul „după luptă” (cel din vanilla) | Modul „schimb de oameni” (cel de la garnizoană) |
|---|---|---|
| Titluri | „Rescued prisoners”, „Captured enemies” | Numele pe care îl dăm noi partidei |
| La închidere | Motorul face din resturi partide pe hartă și **golește** `p_temp_party` (`0x140173d6d`, `0x1400e9d40`) | Nu atinge nimic |

Primul e periculos pe client: resturile ar părea zero, deci serverul ar crede că ai luat tot, și ar apărea partide-fantomă. Un petic de un octet în motor (`0x140173d71`) l-ar opri. **Propun al doilea mod, fără petic:** aceeași fereastră, aceiași pași, alt titlu.

### Dovedit și presupus

Dovedit:
- pradă: întregul drum „cer, aleg, trimit restul” există (`module_coop_scripts.py:12218`, `:12236`, `:12291`) și a mers în joc (23 din 23 luate);
- garnizoană: deschiderea, limitele și citirea la închidere există în cod (`module_coop_scripts.py:12745`, `module_coop_party.py:39`, `module_coop_defense.py:173`);
- golirea din modul „după luptă”, citită în motor.

Presupus:
- că fereastra se deschide peste meniul de după luptă și te întoarce în el. O variantă veche, pe modul „după luptă”, te scotea din meniu (`mod/docs/CHANGELOG.md:140`);
- că fereastra garnizoanei merge în joc: am găsit-o doar în cod, nu și încercată;
- că motorul chiar ajunge pe client la golirea de mai sus (depinde de o valoare pe care n-am putut-o citi).

### Prima probă, cea care ar opri ideea

Doar deschiderea și citirea, înainte de restul. După o luptă cu prizonieri și salvați: iei un prizonier și un salvat, lași restul, închizi. Ideea cade dacă fereastra nu se deschide, dacă la închidere meniul dispare sau dacă jurnalul arată alt rest decât cel lăsat.

### Pașii de cod

| Pas | Fișiere | Test fără joc |
|---|---|---|
| 1. Serverul: trimite rândurile neluate, primește restul, dă diferența | `module_coop_scripts.py`, `module_coop_constants.py` | `tests/logic_spoils.py` (nou, după modelul `tests/logic_loot.py`): ia tot, o parte, nimic; peste limită; mesaj repetat; altă luptă; oameni în plus pe care nu-i are; eroi |
| 2. Clientul: umple, deschide, citește la închidere | `module_coop_scripts.py`, `module_scripts.py:51219`, `module_coop_party.py` | Același fișier: restul trimis e cel din fereastră; o fereastră care nu s-a deschis nu trimite nimic |
| **Proba din joc de mai sus** | | |
| 3. Ferestrele una după alta, meniul cu „Continue...” | `module_game_menus.py:15225`, `module_coop_scripts.py` | Ordinea: ambele, doar una, niciuna, server ocupat |
| 4. Scos ce nu mai e folosit: partea de pradă a mesei | `module_coop_table.py` | `tests/run_all.sh`; adaptat `tests/test_spoils.py` și `tools/spoils.sh`, care caută azi rândurile „Claim …” |

De lămurit la pasul 2: în fereastră se pot și avansa oameni. Garnizoana trimite avansările separat; aici le trimitem la fel.

O diferență față de vanilla rămâne: acolo, ce lași poate umbla apoi pe hartă ca partidă. La noi dispare, ca azi.

## 3. Obiectele refuzate

**Cauza (dovedită).** Cât e deschis meniul de după victorie, serverul ține partida marcată „în ecranul de după luptă” (`module_coop_scripts.py:12075`). Regula „are voie să-și aranjeze lucrurile acum?” cere ca marcajul să lipsească (`module_coop_v43.py:80`). Dar fereastra de pradă se deschide chiar din acel meniu, deci la închidere, în primele 120 de secunde, serverul refuză mereu:

- aranjarea raniței și ce ai echipat: vezi „Inventory changes rejected…” (`module_coop_scripts.py:3320`, `:3338`);
- lucrurile aruncate din raniță: refuzate **fără niciun mesaj** (`module_coop_v43.py:107`).

Pare întâmplător fiindcă apoi marcajul cade singur (`module_coop_constants.py:784`). Jurnalul se potrivește: ambele ferestre de pradă s-au închis cu marcajul pus (15:33:35 și 15:40:00).

**Se poate pierde ceva?** Din ce aveai deja sau ai primit, nu: lucrurile revin cum erau, iar prada primită intră în raniță. Din pradă, **da**: dacă arunci ceva ca să faci loc, aruncatul e refuzat, locul nu se face, iar obiectul dorit rămâne pe câmp. „Return to the map” îl șterge apoi.

**22 oferite, 6 luate.** Serverul a dat 6 și n-a socotit niciunul greșit. Celelalte 16 au rămas pe câmp și s-au pierdut o secundă mai târziu, la „Return to the map”. Jurnalul nu spune dacă le-ai lăsat tu sau n-au încăput, deci nu pot dovedi care din două.

Corectură: `docs/l16-probleme.md`, punctul 7, spune că ce arunci din raniță se aruncă. Azi nu e adevărat, din cauza de mai sus.

**Reparația, făcută:**

1. Regula din `module_coop_v43.py` nu mai cere ca marcajul să lipsească. Are doar doi folositori, cei de mai sus, iar aranjarea mută numai lucruri pe care serverul știe că le ai. Lupta și captivitatea rămân oprite de `cf_coop_player_can_manage`, iar jaful de regula însăși; există test pentru toate trei.
2. Când ranița e plină, serverul încearcă și un loc liber de echipament pe care îl poți folosi (`coop_claim_reward_rows`), doar pentru fereastra de pradă.
3. Dacă tot nu încape ceva, îți spune câte, iar jurnalul scrie separat `left` (lăsate) și `no_room` (fără loc).
4. Găsit pe parcurs: când trăgeai tot, clientul ascundea opțiunea de pradă chiar dacă serverul nu dăduse tot. Acum serverul îi spune (mesajul 251, starea 5) și meniul o arată din nou. Meniul nou din secțiunea 1 trebuie să păstreze asta.

Testele sunt în `tests/logic_loot.py`: cinci noi, dintre care patru picau pe codul vechi. Al cincilea verifică doar că nu apare niciun mesaj când totul încape.

## 4. Amândoi în toate meniurile

**Recomandarea:** fiecare are meniul lui și alege oricând, fără să-l aștepte pe celălalt. Serverul ia alegerile în ordinea sosirii și verifică din nou în clipa aceea dacă se mai poate. Mare parte există deja: meniul și starea lui sunt ținute pe jucător (`module_coop_menus.py:1285`), iar o alegere dintr-un meniu vechi e ignorată (`:1513`).

| Meniuri | Ale cui | Amândoi aleg la fel | Aleg diferit |
|---|---|---|---|
| Tabără, cărți, însoțitori, personaj, echipament, rapoarte, questuri, captivitate, după luptă | Ale fiecăruia | Fiecare pentru el | Fiecare pentru el |
| Întâlnire pe hartă, ajutor la o luptă, asediu | Comun | Intră în aceeași luptă (`module_coop_menus.py:148`, `:1762`) | Cine atacă, luptă; cine pleacă, pleacă doar cu partida lui |
| Voluntari, piață, garnizoană, temniță, jaf la sat | Comun, cu stoc | Primul ia; al doilea primește ce a rămas | Se fac amândouă, dacă încă se poate |
| Turneu | Comun | Începe când sunt gata toți cei înscriși sau la termen (`module_coop_v41.py:97`) | Cine nu se înscrie nu e așteptat |
| Schimb între voi (`module_game_menus.py:15446`) | Comun | Se face când sunteți amândoi de acord | Nu se face |
| Cui dai un fief cucerit | Al regelui | Hotărăște regele; fără răspuns, în trei zile (`module_coop_v41.py:43`) | La fel |

**Ce lipsește.** La voluntari, al doilea primește deja un mesaj (`module_coop_scripts.py:3114`). Regula ar fi aceeași peste tot: dacă alegerea ta nu mai e posibilă, afli de ce și meniul se redesenează. N-am verificat fiecare meniu comun în parte; primul pas de cod e un test care ia pe rând fiecare rând comun din tabel, cu ambii jucători alegând în aceeași clipă.

Dacă timpul stă cât unul e în meniu ține de discuția despre timp, nu de asta.

**Întrebări pentru El-Petriko** (dacă nu răspunzi, rămâne varianta scrisă):

1. Unul atacă, celălalt pleacă: fiecare hotărăște doar pentru partida lui? *Implicit: da.*
2. Când călăriți împreună, poate unul să aleagă pentru amândoi? *Implicit: nu.*
3. Ce lasă unul pe câmp i se oferă celuilalt? *Implicit: nu; fiecare are partea lui, iar restul se pierde.*
4. Fereastra de prizonieri poate avea titlul nostru în locul celui original? *Implicit: da; titlul exact ar cere un petic în motor.*

### Rezultatul probei fără joc (2026-12-27)

„Test” = `tests/logic_menus_two.py`, în ambele ordini. „Explorare” = rulat o dată în memorie, fără test păstrat. Nimic nu e probat în joc.

| Rând | Cum e probat | Rezultat |
|---|---|---|
| Întâlnire pe hartă | test | Ambii atacă: o singură luptă, al doilea intră de aceeași parte. Unul atacă, celălalt pleacă: pleacă doar partida lui. |
| Ajutor la o luptă | neacoperit | |
| Asediu | test | Asalt: al doilea intră în lupta primului. Cine renunță, pleacă, pierde legătura sau e învins lasă asediul prietenului care tabără acolo; se ridică abia când nu mai e niciunul. |
| Voluntari | test | Fiecare are cota lui (nu e un stoc comun, spre deosebire de tabelul de mai sus); același pachet trimis de două ori nu mai dă nimic. |
| Piață | test | Primul cumpără; al doilea e refuzat, află de ce, nu se pierde și nu se dublează nimic. |
| Garnizoană | test | Doar stăpânul are acces. După ce locul trece la celălalt, fostul stăpân e refuzat și află; oamenii rămân la număr. |
| Temniță | test (evadare: eliberarea) | A doua deschidere a celulelor nu mai eliberează pe nimeni. Lupta cu gărzile, dacă o pornesc amândoi, e neacoperită. |
| Jaf la sat | test | Al doilea e refuzat, află și ajunge în meniul satului; jaful primului rămâne neatins. |
| Turneu | explorare, plus testele din `test_coop_phase_ab.py` | Cine își șterge numele nu mai e așteptat. |
| Schimb între voi | test | Două oferte deodată, fiecare acceptată de două ori: fiecare se face o dată, aur și obiecte la număr. |
| Fief | test | După termenul de trei zile, meniul rămas deschis al regelui nu mai hotărăște nimic și se închide. |

**Regula.** La alegere, serverul rulează din nou condiția opțiunii (`coop_mnu_still`); dacă nu mai ține, jucătorul primește un mesaj și meniul redesenat. Excepțiile sunt în `_AS_DRAWN`. O opțiune nouă care schimbă ceva comun (sat, castel, fief) are nevoie de condiție proprie în `_AND` sau în meniu. Asediul jucătorilor are o singură regulă, `coop_siege_pass`.

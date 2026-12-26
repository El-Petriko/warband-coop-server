# warband-coop-server

Început: 2026-12-25

## Descriere
Campanie coop pentru Mount & Blade Warband, cu o singură fereastră pe jucător și campania ținută pe un server.
Se joacă pe Linux (Steam + Proton), cu prietenii, prin ZeroTier.

## Mod de lucru: delegat (doar pentru acest proiect)
Aprobat de El-Petriko pe 2026-12-25, ca test pentru TODO #73 din workspace.
- El-Petriko vorbește cu **o singură sesiune principală**. Ea înțelege cererea, scrie brief-ul, verifică și răspunde scurt, pe înțeles.
- Munca se face în **sesiuni-copil** (`start_session`, `user_asked`, `fresh`): un feature = o sesiune. Corecturile merg la același copil, cu `SendMessage`.
- Sub ~5 apeluri, sesiunea principală rezolvă singură.
- Cel mult doi copii deodată, niciodată pe aceleași fișiere.
- Copilul scrie detaliile în `docs/` sau `jurnal/` și întoarce un raport de cel mult 15 rânduri. Principala nu citește codul și nici transcrierea lui;
  verifică cu o comandă, cu `git diff --stat` sau cu o mostră.
- Întrebările copilului ajung la El-Petriko prin sesiunea principală.
- El-Petriko decide: descărcări, ștergeri, publicare, direcția, amploarea, ce se simte bine în joc. Restul îl decide Claude și îl spune.
- **Contextul copiilor:** la fiecare raport, principala verifică mărimea (`get_usage`, sau transcrierea dacă e oprit). Peste ~150k, următoarea lucrare merge
  la un copil nou, `fresh`, care pornește din fișierul din `docs/`; doar o corectură mică rămâne la cel vechi. În brief: o lucrare de cel mult ~90 de minute,
  starea scrisă în `docs/` după fiecare pas, iar peste ~150k copilul încheie pasul, scrie ce a rămas și raportează.
  Un copil pornește deja cu ~60k ocupați, deci 150k lasă doar ~90k de lucru; pentru L2b limita e 220k (decizia principalei, 2026-12-25).
  Măsurat 2026-12-25: wse2-proba 199k, wt-studiu 207k, omerf-test 257k, apoi o compactare.
- Starea stă aici, nu în conversație, ca sesiunea principală să poată fi schimbată oricând.
- **Acord 2026-12-26 (El-Petriko, la telefon câteva ore):** orice comandă și orice descărcare utilă proiectului, fără să mai fie întrebat, și mai multe lucrări în paralel.
  Nu poate da `sudo`. Rămân oprite: publicarea și push-ul, cheia serială, configurația Steam, ștergerile din afara copiilor de probă.
- **Acord 2026-12-26, al doilea:** „Fa tot ce e necesar sa ajungem la produsul final. Nu prea vreau sa te tot opresti sa mi ceri pareri”. Include unirea locală a ramurilor în `main` după probele în joc și oricâte sesiuni. Nu include publicarea.
- Proba în joc e una singură o dată, în ordinea: L3, L6, L5, L7, L8. Principala anunță fiecare copil când îi vine rândul.
- Din 2026-12-26 sesiunea principală a fost cea din `~/Games`; la reluare se deschide în `~/claude-workspace`. Lucrările paralele stau în copii git separate (`~/Projects/warband-coop-wt/<lucrare>`); principala le unește local.
- **Reguli din `~/claude-workspace`, valabile și când sesiunile pornesc din alt folder:** commiturile din acest repo nu au `Co-Authored-By`, cât timp repo-ul
  nu e în `~/.claude/coauthor-repos.txt`; utilizatorul e El-Petriko; căile se scriu cu `~`.
- **Verificări dese (cerut 2026-12-26):** cât lucrează copiii, principala se uită la fiecare ~15 minute la jurnale, commituri și procese, nu doar la rapoarte.
  Dacă aceeași cauză pică de două ori la rând sau 20 de minute nu aduc nimic nou, schimbă abordarea: întâi partea riscantă, pași mai mici sau alt copil.

## Done înseamnă
- `cmd:` `tests/run_all.sh` iese cu 0: compilare, teste de logică și testele cap-coadă L1–L7 din „Plan”.
- `om:` El-Petriko și prietenul joacă o seară prin ZeroTier și bifează lista „Ce testează El-Petriko la final”.

## Cerință
- O singură fereastră; fără „Host a game” manual la lupte (motivul pentru care a fost închis `warband-coop-linux`).
- Server de campanie adevărat.
- 2 jucători, amândoi pe Linux + Proton, fiecare cu trupa lui pe aceeași hartă (El-Petriko, 2026-12-25).
- Propus, se confirmă odată cu planul: serverul pe PC-ul lui El-Petriko; prima versiune = hartă comună, lupte împreună, salvare.

## Decizii
- Întâi proba: WSE2 merge sub Proton? Dacă nu, direcția cade.
- **Testare fără El-Petriko (cerut 2026-12-25):** nu prea poate sta la calculator. Fiecare feature vine cu teste automate, rulate pe un ecran virtual, nu pe desktopul lui.
  Ce cere om se adună într-o singură listă, pentru o singură sesiune de joc spre final; îl chemăm mai devreme doar dacă blochează o decizie mare.
  El-Petriko și-a asumat riscul (2026-12-25): pot rămâne până la final defecte pe care le vede doar un om.
- Candidat de bază: `OmerF-CS/Warband-Together`, testat întâi (aprobat 2026-12-25). Dacă pică: variantă mică proprie.
- Licențe, verificate 2026-12-25: `zABUz` = MIT pe codul propriu (dar două ferestre); `Night1099/WarbandTogether` = intenționat fără licență, nu construim pe el;
  `OmerF-CS/Warband-Together` = CC BY-NC-SA 4.0, se poate modifica necomercial, cu atribuire și aceeași licență. Ultimele două au nume aproape identice.

## Plan
Scris 2026-12-25. **Stare: aprobat de El-Petriko pe 2026-12-25** („aprob tot”), cu toate cele 5 acorduri de mai jos.
La cererea lui (două lucrări în paralel), L4 a pornit odată cu L1, nu după L2. Risc asumat: dacă baza cade în valul 1, o parte din lansator se pierde.

**Baza:** OmerF-CS la commit `e5e7500` + WSE2 1.1.5.8 pe 64 de biți. Nu urmărim versiunile lor noi până nu e gata prima versiune.
**Unde stă codul:** repo git local în acest folder: `mod/` (sursa OmerF, primul commit neatins, apoi schimbările noastre), `launcher/`, `tools/`, `tests/`.
Jocul de probă rămâne în `~/Games/warband-omerf-test`; instalarea Steam și prefixul ei nu se ating.

### Ce intră în prima versiune
| Intră, cu test automat | Rămâne din mod, fără garanție | Mai târziu |
|---|---|---|
| hartă comună, două trupe; lupte de câmp împreună; întoarcere în aceeași fereastră; salvare și reluare; reconectare; pornire dintr-o comandă; ZeroTier | târg, recrutare, inventar, misiuni, asedii, facțiuni | corecturi la misiuni și asedii, peste 2 jucători, server separat de PC, Windows, interfață grafică la lansator, WSE2 mai nou, publicare |

### Lucrările
O lucrare = un copil `fresh`, cel mult ~90 de minute. **Un singur copil folosește jocul la un moment dat** (aceleași porturi, același Steam);
al doilea poate merge doar pe fișiere, fără joc. Fiecare test nou intră în `tests/run_all.sh`.

| # | Livrează | Fișiere | „Gata” când (`cmd:`) | Depinde de | Paralel |
|---|---|---|---|---|---|
| **Val 1: dovada** | | | | | |
| L1 | Repo-ul; clientul pornit pe ecran virtual, conectat, cu personaj, mișcat pe hartă, ieșit și reintrat | `mod/` (doar import), `tools/`, `tests/e2e_map.sh` | `tests/e2e_map.sh`: jurnalul serverului arată jucătorul intrat, poziția schimbată și același personaj la reintrare | aprobări | nu |
| L2 | O luptă de câmp întreagă și întoarcerea pe hartă, în aceeași fereastră | `tools/`, `tests/e2e_battle.sh`; `mod/` doar dacă o reparație o cere | `tests/e2e_battle.sh`: rezultat scris o singură dată, pierderile se văd în trupă, același proces de client pe hartă, starea rămâne după repornirea serverului | L1 | nu |
| **Val 2: doi jucători** | | | | | |
| L3 | Identitate de test (oprită implicit) și adresa serverului citită din setare, nu fixă | `mod/module_system/`, `tests/e2e_two.sh` | `tests/e2e_two.sh`: doi clienți pe hartă, trupe și identități diferite; cele 571 de teste vechi trec | L2 | cu L4 |
| L4 | Lansator Python: `coop host`, `coop join <adresă>`, `coop stop`; pregătește modulul și WSE2, pornește serverele, trimite `wtick` | `launcher/`, `tests/test_launcher.py` | `tests/test_launcher.py`, cu procese false; proba cu jocul se face în L5 | L2 | cu L3 |
| **Val 3: campania adevărată** | | | | | |
| L5 | Lupta împreună, pornită prin lansator; un jucător pică în luptă și revine | `mod/module_system/`, `tests/e2e_battle_two.sh` | `tests/e2e_battle_two.sh`: amândoi în aceeași luptă, fiecare cu pierderile și prada lui, o singură dată | L3, L4 | cu L6, partea fără joc |
| L6 | Salvare sigură: la oprire, periodic, cu ultimele 5 copii; revenire după un server căzut | `launcher/`, `tests/e2e_save.sh` | `tests/e2e_save.sh`: server oprit forțat, repornit, ambii jucători cu aur, trupă și poziție din ultima salvare | L4; partea cu jocul, după L5 | cu L5, partea fără joc |
| **Val 4: la distanță** | | | | | |
| L7 | Conectare la adresa ZeroTier a gazdei, cu întârziere și pierderi simulate; pachet și ghid pentru prieten | `launcher/`, `docs/ghid.md`, `tests/e2e_remote.sh` | `tests/e2e_remote.sh`: hartă, luptă și întoarcere cu 80 ms întârziere și 1% pierderi; pachetul se instalează într-un folder gol | L5, L6 | nu |
| L8 | Sesiune lungă automată de 2 ore și repararea a ce iese | ce cere defectul, `tests/soak.sh` | `tests/soak.sh`: 2 ore, minimum 10 lupte, fără cădere, fără pauze peste 1 s în afara salvării | L7 | nu |

### Ce facem dacă pică
| Ce pică | Pasul următor | Când ne oprim |
|---|---|---|
| Clientul nu pornește (L1) | bibliotecile pe 64 de biți → pornire cu jurnal de erori → WSE2 1.1.4.5, al cărui client s-a randat deja (se verifică dacă modul îl acceptă) | după doi copii |
| Pornește, dar nu intră pe hartă (L1) | comparăm jurnalele clientului și serverului; reparăm conectarea în `mod/` | după doi copii |
| Lupta sau întoarcerea (L2) | izolăm pasul: intrare, final, rezultat, întoarcere; reparăm doar pasul acela | după doi copii |
| Motorul refuză doi clienți pe același cont (L3) | testăm automat cu un client și un jucător simulat; proba cu doi oameni trece în lista finală | nu oprește planul |

La oprirea în valul 1, baza OmerF cade: El-Petriko primește ce s-a aflat și un plan nou pentru varianta mică proprie pe WSE2. L3–L8 nu pornesc.
Dacă nici un client WSE2 pe 64 sau 32 de biți nu intră pe hartă sub Proton, cade toată direcția, nu doar baza.
După fiecare val: raport scurt către El-Petriko, cu costul măsurat. Valul următor pornește singur doar dacă testele trec.

### Aprobări (date pe 2026-12-25)
1. **Planul și copiii:** pornirea L1–L8, cel mult doi deodată.
2. **Clientul cu Steam:** pornit automat, pe ecran virtual, din copia de probă, pe contul lui El-Petriko, cu Steam deschis. Cutia vede rețeaua, lista de procese
   și legătura locală cu Steam; nu vede configurația Steam, `userdata`, tokenul sau desktopul. În timpul testelor nu se joacă altceva pe cont.
   Verificarea automată a refuzat deja o dată pornirea, deci acordul trebuie dat și acolo: El-Petriko adaugă el o regulă de permisiune doar pentru `tools/client-test.sh`
   sau scrie acordul în copilul care pornește clientul. Claude nu își schimbă singur permisiunile.
3. **Identitatea de test:** doi clienți pe același cont, doar pe serverul local de probă; setarea e oprită în versiunea de joc.
4. **Biblioteca DirectX pe 64 de biți**, scoasă din arhiva aflată deja pe disc și pusă doar în copia de probă.
5. **Firewall, abia la L7:** o regulă ufw pentru UDP 7240–7263, doar pe interfața ZeroTier. Comanda cu `sudo` o rulează El-Petriko.

**Nu cerem:** descărcări noi, Go, al doilea cont Steam, copierea cheii seriale, publicare. Dacă apare totuși fereastra cu cheia serială, copilul se oprește;
cheia o introduce doar El-Petriko. Orice descărcare nouă se cere separat.

### Ce testează El-Petriko la final (o singură sesiune, cu prietenul)
1. Prietenul instalează după `docs/ghid.md`, fără ajutor.
2. Amândoi intră pe hartă prin ZeroTier și se văd mișcându-se fluent.
3. Două-trei lupte împreună: loviturile și blocajele se simt la timp, trupele ascultă, întoarcerea nu încurcă.
4. Unul închide jocul în mijlocul luptei și revine.
5. Opriți serverul, reluați a doua zi: aur, trupe, poziție.
6. O oră de joc normal, cu târg și recrutare: notați ce e urât, neclar sau lipsește.

## Status
2026-12-26. **Prima versiune e în `main` (local, nepublicată) și e instalată pentru gazdă; urmează jocul adevărat.**
- **Dovedite în joc:** L1 harta, L2 lupta, L3 doi clienți, L5 lupta în doi (de două ori la rând), L6 salvarea în doi (de două ori la rând),
  L7 linia proastă (80 ms pe sens, 1% pierderi; și prin adresa ZeroTier a gazdei), L8 sesiunea lungă: 55 de minute, 7 lupte din 7.
- **Pragul L8 a fost scurtat** de la 120 la 55 de minute, prin decizia lui El-Petriko (2026-12-26). `soak.sh` nu a dat niciodată `PASS`. Detalii: `docs/l8-durata.md`.
- **Pe `main`-ul final** au rulat, tot prin decizia lui, doar testele fără joc, `e2e_battle.sh` și `e2e_battle_two.sh`: toate au trecut (16:02). `run_all.sh` nu a rulat până la capăt.
  Celelalte patru probe au trecut pe ramuri, nu și pe `main`-ul final; de atunci s-au schimbat ~15 rânduri în `mod/` (jurnalul pauzelor, drumuri liniștite, oprite implicit).
- **Limită cunoscută:** memoria clienților crește cu ~50 MB la fiecare luptă și nu s-a oprit în 55 de minute. Cauza nu e căutată; repornirea clientului ar trebui să o elibereze.
- **Instalat (18:55):** pachetul din `c34f979a`, în `~/Games/warband-coop`. Prima pornire adevărată (16:09) a picat: jocul și serverele aveau același prefix Wine,
  legat de ecranul invizibil. Acum jocul are `pfx-client` (cheia, profilul), iar serverele `pfx` (lumea). Confirmat în joc la 16:19: profil, cheie, personaj, hartă, arenă, oraș.
- Jocul de probă: `~/Games/warband-omerf-test`. Copiile git ale lucrărilor: `~/Projects/warband-coop-wt/`. Probele și jocul adevărat nu merg deodată.
- Cheia serială din prefixul de probă e scrisă de El-Petriko; nu se citește și nu se copiază.

## Pași rămași
El-Petriko nu are deocamdată un prieten cu care să testeze (2026-12-26): se încearcă tot ce se poate **singur, ca gazdă**.
1. **El-Petriko, singur:** `~/Games/warband-coop/coop host`, cu Steam pornit. De bifat:
   - [ ] mersul pe hartă e fluent; camera și meniurile răspund normal
   - [ ] două-trei lupte: loviturile și blocajele vin la timp, trupele ascultă, prada și întoarcerea pe hartă merg
   - [ ] sat și oraș: intrare, negoț, recrutare, ieșire
   - [ ] închide jocul în mijlocul luptei; `coop stop`, `coop host`: unde revine și ce s-a păstrat
   - [ ] `coop stop`, apoi iar `coop host`: aur, trupă și poziție la fel
   - [ ] o oră de joc normal: ce e urât, neclar sau lipsește; atacuri pe drum; dacă jocul se îngreunează (memoria)
   - **L10, harta lumii: încercat: mersul e lin.** Mersul lin (`docs/l10a-mersul.md`), ceasul și întâlnirile (`docs/l10b-timp-intalniri.md`). **Starea la zi și copiii în lucru: `docs/l10f-proba-3.md`.** A doua probă: `docs/l10c-proba-2.md`. Reparate în `c34f979a`, „mai bine”: camera, dialogurile (`docs/l10d-intalniri.md`), direcția (`docs/l10e-directia.md`). Ostilii care nu atacă: doar jurnal (`DUSMAN YAKIN`). De decis: celelalte locuri care citesc greșit clicul (finalul `l10d`).
     Umbre fixe, de probă: `bMapSunMoves=false` în ambele `rgl_config.ini` ale clientului (cel din modul și cel din Documents); înapoi = `true`. Dacă nu plac: umbre refăcute mai des, din executabil, după ce se măsoară costul. Restul testelor așteaptă harta. Fapte și ce e pus deoparte: `docs/l10-harta-lumii.md`.
2. **Claude:** citește jurnalele din `~/Games/warband-coop/logs/` și `game/Logs/`, repară ce iese, câte un test pentru fiecare defect; pachet nou, reinstalat cu `./instaleaza` (lumea rămâne).
3. **Când apare un prieten:** regula ufw (`docs/ghid.md`, pasul 4), pachetul trimis lui, lista „Ce testează El-Petriko la final”.
   Până atunci partea în doi e dovedită doar automat: doi clienți pe același calculator și linia proastă simulată.
4. **Propus, neaprobat:** interfață grafică mică peste `coop host/join/stop`.

## Jurnal
- `jurnal/2026-12-25-status-vechi.md`: statusul de după L1–L4 și ipoteza de la L1.
- `jurnal/2026-12-26-registrul-copiilor.md`: ce a făcut fiecare sesiune-copil.

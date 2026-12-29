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
- **Timpul în joc (2026-12-29):** buton pe hartă cu Paused / 1x / 10x; 10x doar cu acordul tuturor celor care merg, cel mult 1x cât cineva e în luptă, scenă sau meniu; Ctrl = aprobă / retrage, Space = pauză, de la oricine. Detalii și plan: `jurnal/2026-12-29-timpul-in-joc.md`.
- Întâi proba: WSE2 merge sub Proton? Dacă nu, direcția cade.
- **Testare fără El-Petriko (cerut 2026-12-25):** nu prea poate sta la calculator. Fiecare feature vine cu teste automate, rulate pe un ecran virtual, nu pe desktopul lui.
  Ce cere om se adună într-o singură listă, pentru o singură sesiune de joc spre final; îl chemăm mai devreme doar dacă blochează o decizie mare.
  El-Petriko și-a asumat riscul (2026-12-25): pot rămâne până la final defecte pe care le vede doar un om.
- Candidat de bază: `OmerF-CS/Warband-Together`, testat întâi (aprobat 2026-12-25). Dacă pică: variantă mică proprie.
- Licențe, verificate 2026-12-25: `zABUz` = MIT pe codul propriu (dar două ferestre); `Night1099/WarbandTogether` = intenționat fără licență, nu construim pe el;
  `OmerF-CS/Warband-Together` = CC BY-NC-SA 4.0, se poate modifica necomercial, cu atribuire și aceeași licență. Ultimele două au nume aproape identice.

## Plan
Scris 2026-12-29, pentru cele 8 puncte din `~/Desktop/warband-coop-to-fix` (jucate pe Beta 1.2, lumea `BETA-1-2`, 08:41-09:01). **Stare: aprobat de El-Petriko pe 2026-12-29 („Aprob planul”); scris în Beta 1.3 (`2026.12.29-5616faf4`), neprobat în joc.** Rezultatul pe puncte: `STATE.md`. Planul Beta 1.2: `jurnal/2026-12-28-plan-beta-1.2.md`.
Dovezile, cu fișier și rând: `~/claude-workspace/sessions/2026-12-29_01_coop-8-puncte/` (`w1`: 4 și 2, `w2`: 1, `w3`: 7, 6, 3, `w4`: 5 și 8). D = dovedit în cod sau jurnal, P = presupunere.

| # | Cauza | Reparația | Testul care pică înainte |
|---|---|---|---|
| 4 | D: niciun avans nu a ajuns la server (zero rânduri `TERFI`, în toate jurnalele păstrate); lista serverului suprascrie apoi copia clientului. P: motorul nu anunță fereastra P, iar plasa de siguranță (`coop_client_party_watch`) pornește doar după o fereastră anunțată | Supravegherea pornește după fiecare listă primită; avansurile netrimise pleacă și înainte de conectarea la o scenă; jurnal la fereastră și la refuzul mut din `can_manage` | în memorie: avans fără fereastră anunțată, apoi intrare în scenă: cererea trebuie trimisă |
| 7 | D: `set_party_battle_mode` e în `_EXCLUDE_OPS` (`module_coop_dialogs.py`), deci tot rândul „Die, dog!” e scos și `coop_manhunt_called` nu rulează; `MANHUNT_START` lipsește | Operația trece în `_NOOP_OPS`. Loviturile rămân neschimbate | `logic_village.py`: rândul există și cheamă `coop_manhunt_called` |
| 1 | D: toate ordinele au ajuns și au fost aplicate; D: la charge modulul trimite oamenii spre puncte decalate până la 17,5 m și îi eliberează după media inamicilor (`module_coop_field.py:535-568`). P: de aici oamenii care stau. Nu se știe ce făceau la steag | La charge, oamenii jucătorului merg la cel mai apropiat inamic al lor; jurnal `IZ-TRUPA` pe clase, după fiecare ordin | `logic_battle.py`: două grupuri de inamici, media aproape, fiecare departe |
| 2 | D: mesajul e al nostru și apare la fiecare conectare (`module_coop_scripts.py:1155`). Sursa sunetului: negăsită în cod | Mesajul rămâne doar la prima intrare | condiția din `welcome`, la a doua conectare |
| 3 | D: brokerul e lăsat intenționat în dialog (`_TALK_TRADE`). P: ecranul original de prizonieri merge și din scenă | Ecranul original, cu vânzarea verificată de server; rezervă: fereastra de schimb de la pradă, fără prețuri | vânzarea: prizonieri scăzuți, bani adăugați, o singură dată |
| 5 | Necunoscută: în jurnal nu există niciun contact cu looteri. P: grupuri existente doar la client; adversar de luptă rămas; looterii fug | Întâi jurnal la clic (client și server); adversarul inactiv nu mai blochează întâlnirea | contact cu un grup al cărui adversar e inactiv |
| 6 | D: codul dă calul în orice sat (`module_coop_scripts.py:7012`), fără condiție de misiune. P: la 08:43 calul era vândut (vânzare de 385 la 08:42:39) | Nimic până la răspunsul lui; jurnal cu obiectul din locul calului la intrare | - |
| 8 | D: clientul nu continuă mersul între pachete, doar netezește desenul; D: 119 treceri normal/rapid; D: o singură salvare din 26 a prins mersul. P: salturile vin din trecerile la rapid și din pozițiile rare ale grupurilor | Rapidul ține ~300 ms după Ctrl; salvarea nu mai cade în mers; jurnal cu ritmul și mărimea salturilor pe hartă, apoi netezirea reglată după cifre | Ctrl 1-0-1 în 200 ms: rapidul rămâne |

### Valuri (din `l20-lista`; cel mult doi care scriu cod deodată, fișiere disjuncte)
| Val | Lucrare | Agent | Gata când | Depinde de |
|---|---|---|---|---|
| 1a | 4, 2 | Sonnet | `cmd:` testele noi | aprobare |
| 1b | 7, 1 | Sonnet | `cmd:` `logic_village.py`, `logic_battle.py` | aprobare |
| 2a | 3 | Sonnet | `cmd:` testul vânzării | 1b |
| 2b | 5, 6 (jurnal), 8 | Sonnet | `cmd:` testele noi | 1a |
| 3 | Unire, suita prin `heavy.sh`, pachet Beta 1.3, `STATE.md`, lista de probat | principala | `cmd:` suita | toate |
| 4 | 5 și 8 după cifrele din Beta 1.3; 1, dacă `IZ-TRUPA` arată altceva | Sonnet | `om:` în joc | o partidă pe Beta 1.3 |

## Status
2026-12-26. **Prima versiune e în `main` (local, nepublicată) și e instalată pentru gazdă; urmează jocul adevărat.**
- **Dovedite în joc:** L1 harta, L2 lupta, L3 doi clienți, L5 lupta în doi (de două ori la rând), L6 salvarea în doi (de două ori la rând),
  L7 linia proastă (80 ms pe sens, 1% pierderi; și prin adresa ZeroTier a gazdei), L8 sesiunea lungă: 55 de minute, 7 lupte din 7.
- **Pragul L8 a fost scurtat** de la 120 la 55 de minute, prin decizia lui El-Petriko (2026-12-26). `soak.sh` nu a dat niciodată `PASS`. Detalii: `docs/l8-durata.md`.
- **Pe `main`-ul final** au rulat, tot prin decizia lui, doar testele fără joc, `e2e_battle.sh` și `e2e_battle_two.sh`: toate au trecut (16:02). `run_all.sh` nu a rulat până la capăt.
  Celelalte patru probe au trecut pe ramuri, nu și pe `main`-ul final; de atunci s-au schimbat ~15 rânduri în `mod/` (jurnalul pauzelor, drumuri liniștite, oprite implicit).
- **Limită cunoscută:** memoria clienților crește cu ~50 MB la fiecare luptă și nu s-a oprit în 55 de minute. Cauza nu e căutată; repornirea clientului ar trebui să o elibereze.
- **Instalat (19:32):** pachetul din `1d903506`, în `~/Games/warband-coop`. Prima pornire adevărată (16:09) a picat: jocul și serverele aveau același prefix Wine,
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
   - **L10, harta lumii: încercat: mersul e lin.** Mersul lin (`docs/l10a-mersul.md`), ceasul și întâlnirile (`docs/l10b-timp-intalniri.md`). **Starea la zi: `STATE.md`.** A doua probă: `docs/l10c-proba-2.md`. Reparate în `c34f979a`, „mai bine”: camera, dialogurile (`docs/l10d-intalniri.md`), direcția (`docs/l10e-directia.md`). Ostilii care nu atacă: doar jurnal (`DUSMAN YAKIN`). De decis: celelalte locuri care citesc greșit clicul (finalul `l10d`).
     Umbre fixe, de probă: `bMapSunMoves=false` în ambele `rgl_config.ini` ale clientului (cel din modul și cel din Documents); înapoi = `true`. Dacă nu plac: umbre refăcute mai des, din executabil, după ce se măsoară costul. Restul testelor așteaptă harta. Fapte și ce e pus deoparte: `docs/l10-harta-lumii.md`.
2. **Claude:** citește jurnalele din `~/Games/warband-coop/logs/` și `game/Logs/`, repară ce iese, câte un test pentru fiecare defect; pachet nou, reinstalat cu `./instaleaza` (lumea rămâne).
3. **Când apare un prieten:** regula ufw (`docs/ghid.md`, pasul 4), pachetul trimis lui, lista „Ce testează El-Petriko la final”.
   Până atunci partea în doi e dovedită doar automat: doi clienți pe același calculator și linia proastă simulată.
4. **Propus, neaprobat:** interfață grafică mică peste `coop host/join/stop`.

## Jurnal
- `jurnal/2026-12-25-plan-prima-versiune.md`: planul L1-L8, executat.
- `jurnal/2026-12-25-status-vechi.md`: statusul de după L1–L4 și ipoteza de la L1.
- `jurnal/2026-12-26-registrul-copiilor.md`: ce a făcut fiecare sesiune-copil.
- `jurnal/2026-12-28-plan-beta-1.2.md`: planul celor 7 puncte, executat în Beta 1.2.
- `jurnal/2026-12-29-timpul-in-joc.md`: regulile timpului, butonul de pe hartă și planul de implementare (neînceput).

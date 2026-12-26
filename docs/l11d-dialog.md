# L11d: poate fereastra originală de dialog să arate discuțiile noastre?

Stare 2026-12-26: **proba e scrisă, compilată și testată fără joc; nu a fost pornită în joc.** Oprită implicit; Ctrl+D pe hartă o pornește.
Adresele sunt din `mb_warband_wse2_x64.exe`, baza `0x140000000`, citite cu simbolurile din `.pdb`.
Unealta: `l11d-dis.py`, în folderul comun de note (lângă ea trebuie `sym.txt` = `llvm-pdbutil dump --publics --symbols <pdb>`).

## Răspunsul
Doar cu dialoguri noi, **nu**: fereastra se deschide, dar fără NPC. Motorul nu creează personajele misiunii pe un client de rețea.
Le creăm noi din script, în `conversation_encounter`.

## Dovedit din cod
- **Deschiderea.** `start_map_conversation` doar ridică un steag (`0x1401d3be3`). `mbMapWindow::frameMove` îl citește la `0x14011d702`, cheamă
  `startMapConversation`, apoi `setWindow(12)`. În acest bloc nu există o condiție de multiplayer; ce e înaintea lui în funcție nu a fost citit.
- **NPC-ul e în timp real.** `mbConversationWindow::frameMove` rulează la fiecare cadru o misiune adevărată (`mbMission::frameMove`, `0x1400884ea`).
- **De ce lipsește NPC-ul.** `mbMission::start` sare peste `spawnEntryGroups` când modul de joc e 1 sau 4 (`0x1401321d1`–`0x1401321e3`).
  1 e pus de conectarea la un server, 4 pare clientul de campanie (`0x140117053`). Amândouă sar, deci nu contează care e.
- **Ocolirea posibilă.** `spawn_agent` (`0x1401e067a`) verifică doar trupa, nu și modul de joc. Efectul pe client nu a fost încercat.
- **Rețeaua merge** cât fereastra e deschisă: `mbnetNetworkManager::frameMove` e chemat din `mbCoreGame::frameMove` (`0x14008c715`), nu din hartă.
- **Harta locală stă:** `mbGame::frameMove`, care rulează și `module_triggers`, e chemat doar din fereastra hărții (`0x14011e301`).
  Deci nimic din `module_triggers.py` nu rulează în timpul discuției. Ce face harta cu pozițiile primite între timp nu a fost verificat.
- **Prezentările se șterg** la schimbarea ferestrei (`0x1400f515a`).
- **Opțiunile** (`mbConversationWindow::updateChoice`, `0x140089cf0`):

| Opțiuni valabile | Ce face motorul |
|---|---|
| 0 | la clic recitește replica NPC-ului din starea curentă. Bun pentru așteptare |
| 1 | nu o afișează: arată „click to continue” și o alege la clic |
| 2 sau mai multe | listă. `conversation_screen_auto_update_choice` e ignorat |

- **Închiderea** vine după ce o alegere duce în `close_window` (starea 6). Din așteptare cere două actualizări: una recitește opțiunile, a doua alege.
- **Esc** închide singur fereastra doar în modul de editare (`0x1400886d7`). Altfel trebuie tratat de noi, la fiecare cadru.

## Proba (cum e făcută)
- **Starea `coop_talk`**, ultima din `module_dialogs.py`: replică de închidere, replica NPC-ului (`s54`), rândul de final și 20 de opțiuni.
  `_analyze()` o sare, deci scripturile serverului și indicii lor nu se schimbă. Numărul stării îl calculează `talk_state()`.
- **Scripturile `coop_talk_*`** sunt la coada lui `module_coop_v49.py`: `show` alege fereastra, `spawn` și `frame` rulează din `conversation_encounter`,
  `check` vede închiderea serverului și expirarea (`coop_dlg_reply_ms`), `map_frame` curăță după închidere și ține Ctrl+D.
- **O singură opțiune** nu e afișată de motor, deci textul ei apare sub replica NPC-ului (`^^- text`); clicul o alege.
- **Rânduri vechi:** dacă vine o replică nouă cât sunt afișate opțiuni, clicul nu trimite nimic, doar o arată pe cea nouă.
- **Fereastra veche** rămâne pentru: comutator oprit, trupă necunoscută, peste 20 de opțiuni, discuții între jucători, oraș sau meniu deschis.
  Dacă NPC-ul nu apare sau fereastra nu se deschide în 3 s, comutatorul se oprește singur și aceeași replică apare în fereastra veche.
- **`coop_client_alive`** anunță serverul că discuția e deschisă și în fereastra originală; altfel ar elibera-o.
- **Jurnalul clientului**, `[COOP-LINK] stage=`, valoarea e la `code=`:

| stage | Ce înseamnă |
|---|---|
| 145 | deschidere cerută (trupa) |
| 146 | NPC creat (agentul) sau nu (-2) |
| 147 | alegere trimisă (rândul) |
| 148 | motivul închiderii: 1 server, 2 luptă, 3 Esc, 4 răspuns întârziat, 5 fără NPC, 6 citit până la capăt |
| 149 | fereastra a dispărut (același motiv; 0 = singură, -1 = nu s-a deschis) |
| 150 | Ctrl+D (1 = fereastra originală) |

Teste: `tests/logic_talk.py`, pornit de `tests/run_all.sh`. Modelul ferestrei din test e scris după codul motorului, nu e motorul.

## Închiderea din afară (citit la L11d2)
- **`finish_mission` nu închide fereastra.** Ridică doar un steag în misiune (`0x14014bba0`), citit într-un singur loc: `mbTacticalWindow::frameMove` (`0x140187874`).
- **Nici `change_screen_*`.** Pun o fereastră în coada jocului (`mbGame::enqueueWindow`, `0x1400dff80`). Fereastra de dialog o citește doar în
  `updateChoice` (`0x140089dc5`), iar `selectChoice` o golește înainte.
- **Cu cel mult o opțiune, închiderea din script merge:** `conversation_screen_auto_update_choice` ridică steagul `+0x2270` (`0x1401ed107`), iar
  `frameMove` cheamă atunci `updateChoice(-2)` (`0x14008867a`). Starea 6 (`close_window`) întoarce 1, adică `setWindow` spre harta de dinainte (`0x140088a1e`).
- **Cu 2+ opțiuni nu există cale din script:** `updateChoice` pornește doar din apăsarea unui rând (`0x140088620`). Steagul rămâne însă ridicat.
- **Deci:** la închidere marcăm discuția ca terminată, iar **următorul clic pe orice rând** nu mai trimite nimic și închide fereastra. Blocarea nu e posibilă,
  fiindcă un rând pe care se poate apăsa există mereu. **Limita:** dacă lupta pornește cu 2+ opțiuni pe ecran, jucătorul intră în ea abia după acel clic
  (conectarea pornește din fereastra hărții).

## De aflat în joc
- Dacă triggerele misiunii rulează pe client. Dacă nu: 145 fără 146, fără NPC; fereastra se închide totuși din clicuri.
- Dacă agentul creat local e văzut de cameră și animat. Nu creăm și un agent al jucătorului; camera ar putea avea nevoie de el.
- Dacă `map_free` e adevărat când sosește replica (altfel apare mereu fereastra veche, fără 145) și dacă Ctrl+D e liber în motor.
- Dacă misiunea locală trimite ceva serverului și ce face harta cu pozițiile primite între timp.
- O prezentare pornită de server în timpul discuției (inventar, invitație la luptă) se poate pierde la schimbarea ferestrei.
- Rezervă pentru NPC: petic în client peste salturile de la `0x1401321da` și `0x1401321e3`. Ține de lansator și ar atinge și luptele.

## L11e (toate dialogurile), dacă proba merge
Discuțiile din orașe și meniuri (revenirea la meniu), dintre jucători, din scenele comune (altă fereastră, `coop_btl_*`), ferestrele deschise din dialog
și o cale de închidere fără clic (petic în client sau opțiunile desenate cu `start_conversation_presentation`, neîncercat).

## Planul B: fereastra noastră cu NPC animat
- `cur_tableau_add_troop` primește o animație, dar niciun moment din ea. Textura e cerută la crearea elementului (`0x140212c22`).
  Nu am găsit o redesenare la fiecare cadru, dar nici nu am dovedit că e imposibilă. Pe ce s-a citit, portretul ar rămâne nemișcat.
- Opțiunile care apar treptat nu au fost verificate.

# L11d: poate fereastra originală de dialog să arate discuțiile noastre?

Stare 2026-12-26: **studiul e gata, proba NU e scrisă.** Niciun rând din modul nu s-a schimbat, nimic nu a fost pornit în joc.
Adresele sunt din `mb_warband_wse2_x64.exe`, baza `0x140000000`, citite cu simbolurile din `.pdb`.
Unealta: `l11d-dis.py`, în folderul comun de note (lângă ea trebuie `sym.txt` = `llvm-pdbutil dump --publics --symbols <pdb>`).

## Răspunsul
Doar cu dialoguri noi, **nu**: fereastra se deschide, dar fără NPC. Motorul nu creează personajele misiunii pe un client de rețea.
Pare posibil dacă le creăm noi din script. Pentru asta trebuie atins și `module_mission_templates.py`, care nu era printre fișierele permise la L11d.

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

## Proba propusă (nescrisă)
1. O singură stare, `coop_talk`, la coada lui `module_dialogs.py`: o replică de NPC cu textul din `@l` și 20 de replici de jucător cu `@o0`…`@o19`,
   valabile cât `k < $g_coop_dlg_n` și nu se așteaptă răspuns. Alegerea cheamă `script_coop_client_dlg_pick_any` și pornește așteptarea.
   Plus o replică de final, spre `close_window`, valabilă la `$g_coop_dlg_kill`, `$g_coop_dlg_close` sau `n = 0`.
2. `_analyze()` din `module_coop_dialogs.py` transformă toate dialogurile în scripturi de server. Replicile `coop_talk` se exclud acolo, ca indicii să rămână.
3. În `conversation_encounter` (`module_mission_templates.py`, lista de triggere e goală): la pornire `spawn_agent` pentru `$g_coop_dlg_troop`;
   la fiecare cadru Esc, expirarea așteptării și închiderea. Triggerele rulează doar dacă discuția e a noastră.
   `startMapConversation` rulează trei cadre de misiune înainte să caute vorbitorul, deci NPC-ul ar putea fi găsit singur; altfel `set_conversation_speaker_agent`.
4. În `module_coop_scripts.py`, cele două locuri cu `start_presentation, "prsnt_coop_dialog"` de pe hartă trec printr-un script care alege fereastra.
5. Ctrl+D în `script_coop_client_rest_frame`. În modul nu am găsit altă folosire a tastei; tastele motorului nu au fost verificate.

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

## Nerezolvat
- Dacă triggerele misiunii rulează pe client (`mbMission::start` `0x14012e834`, `frameMove` `0x14013734e`) și dacă agentul creat local e animat.
- Dacă misiunea locală trimite ceva serverului.
- Altă cale pentru NPC: un petic în client peste salturile de la `0x1401321da` și `0x1401321e3`. Ține de lansator și ar atinge și luptele.

## Planul B: fereastra noastră cu NPC animat
- `cur_tableau_add_troop` primește o animație, dar niciun moment din ea. Textura e cerută la crearea elementului (`0x140212c22`).
  Nu am găsit o redesenare la fiecare cadru, dar nici nu am dovedit că e imposibilă. Pe ce s-a citit, portretul ar rămâne nemișcat.
- Opțiunile care apar treptat nu au fost verificate.

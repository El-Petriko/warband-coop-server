# L27, zona trupă și fereastra Party (2027-01-02)

## Stare pe numere

| Nr. | Stare | Cauza într-un rând |
|---|---|---|
| 2 „Disband” | reparat | Dacă harta lua fereastra drept închisă prea devreme, plasa de rezervă trimitea doar avansările. |
| 25 ordinea trupelor | reparat | Aceeași cauză ca 2. |
| 48 garnizoană, răniți | reparat | Serverul muta întâi sănătoșii; acum primește câți răniți arată fereastra. |
| v63 trupă goală | reparat | Lipsea paza la închiderea ferestrei. |
| v53 peste 63 de tipuri | reparat la trimitere | Restul rândurilor era socotit trimis. Lista primită de la server are tot cel mult 64 de tipuri. |
| v60 experiență peste 29.999 | reparat | `add_xp_to_troop` primea totul într-o bucată. |
| 10 lord peste Party | reparat probabil, nedovedit | Fereastra luată drept închisă spune serverului „închisă”, și lordul te poate aborda. Acum se așteaptă 1 s. |
| 28 fișa companionului | reparat | Tableau-ul `game_party_window` citește `trupă×2 + fără arme`; primea numărul trupei, deci desena altă trupă. Și portretul propriu și cel din Party vechi. |
| 45 bust gol la „You meet X” | reparat | Clientul nu avea lucrurile celuilalt jucător; serverul le trimite acum înaintea meniului. |
| 19 portret gol sau negru | nereparat | Ambele sunt în fereastra originală de dialog (hartă: prizonier; tavernă: mercenar). NPC-ul e creat (jurnal, stage=146), dar camera motorului nu îl arată. Presupunere neverificată: camera vrea și un agent al jucătorului (`docs/l11d-dialog.md`). |
| 16 „Weekly cost” vechi | nereparat | Costul îl desenează motorul din `game_get_total_wage` pe `p_main_party`, care e ținută la zi; când îl recalculează motorul nu se poate vedea din cod. Suma plătită mai cuprinde garnizoane, datorii și odihnă. |
| 12 „Recruit some of your prisoners” | alarmă falsă | Rândul e în meniu, sub „Take an action” (captura w2 0305: verde, sub cursor). |
| 39 „Talk” pe trupă obișnuită | neconfirmat | Originalul deschide „Your orders?”; replica există neschimbată, iar la prizonier „Talk” merge. Văzut o dată, cauza negăsită. |
| 69 text peste lordul prizonier | nereparat | Textul e al motorului și apare la capacitate 0 cu prizonieri, stare care vine din comenzile de test sau din 65. |
| Party deschisă ca prizonier | nereparat | Butonul Party e al motorului; din script nu se poate închide fereastra. Prizonierul nu are trupe de pierdut. |
| Notițe lungi sub replică | reparat | Lua dădea doar primii 360 de octeți, mesajul ducea 299; acum pleacă în bucăți, tăiate între cuvinte. |
| 62 „- Never mind.” | reparat | Nu mai scriem replica unică; rămâne „click to continue”, ca în original. |
| WT v65 ordine retrimise | nepreluat | Ca în `docs/l27-lupta.md`: cauza lor nu e dovedită, ordinele noastre sunt altfel, simptomul nu s-a văzut. |
| 29 zece rânduri la un ordin | nereparat | Le scrie motorul de multiplayer (`docs/l27-lupta.md`). |

Despre 2 și 25: că motorul mai desenează cadre de hartă după ce anunță fereastra e din comentariul vechi din cod, nu a fost văzut acum.
Rândurile `[COOP-PARTY]` erau filtrate de `main.lua` și nu ajungeau în jurnal; acum ajung, deci proba poate dovedi cauza.
Reparația datelor (2, 25) nu depinde de ipoteză: harta compară trupa la fiecare 250 ms.

## Protocol
Niciun număr nou. Mesajul 120: fiecare rând de soldați are încă un câmp, răniții (10 biți), și pot veni mai multe mesaje la o închidere.

## Verificat
Compilare: da. În memorie: `logic_spoils` (28), `logic_menus_two` (27), `logic_pause` (71), `DefenceTests` și `PartySweepTests` (47).
Suita întreagă, simulatorul și jocul adevărat: nerulate.

## De probat în joc
1. Party: Disband la un soldat și la un prizonier, mută o trupă, Done; după un minut pe hartă rămân așa.
2. Același lucru urmat de Cancel: nimic nu se schimbă.
3. Garnizoană: dă o trupă cu răniți; după Done răniții sunt unde i-a arătat fereastra.
4. Party deschisă lângă un lord care te urmărește: dialogul nu apare peste ea.
5. `coop_metrics_client.log`: rândurile `[COOP-PARTY] client window opened` / `closed`.

## Partea a doua (aceeași zi)
Mesaje noi în protocol: niciunul.

De probat în joc:
1. Party, Talk la un companion, „your skills?”: fișa îl arată pe el.
2. „You meet X”: celălalt jucător e îmbrăcat.
3. Meniu cu o notiță lungă: textul întreg, pe mai multe rânduri.
4. Replică unică: „click to continue”, clicul merge mai departe.
5. 19: dacă portretul lipsește și la lorzi, nu doar la trupe obișnuite; 16: dacă suma se schimbă după închiderea și redeschiderea ferestrei.

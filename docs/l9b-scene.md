# L9b: ritmul NPC-urilor și intrarea în scenă

Stare 2026-12-26: codul comparat, pregătirea scenei mutată mai devreme, măsurătoarea ritmului adăugată. Nimic încercat în joc.

## NPC-urile: setările sunt ca în original; ritmul real se măsoară la următorul joc

- **Oraș (`tur=1`):** trecătorii au limita de 5 km/h (`module_coop_v48.py:527`). `script_set_town_walker_destination` din `scripts.txt`, Native-ul instalat din Steam,
  are tot `agent_set_speed_limit ... 5`. Aceleași puncte de mers, același control la 3 secunde. Gărzile stau pe loc. Mersul lent al trecătorilor e deci cel original.
- **Arenă (`tur=4`):** la turnir nu se pune nicio limită sau modificator de viteză (`module_coop_tournament.py:785`, `coop_tn_spawn`). Luptătorii sunt aleși cu scriptul Native
  și poartă echipamentul de antrenament; viteza vine din trupă și din greutate.
- **`set_combat_speed 2`** înseamnă „Medium” (`module_strings.py:2483`), adică normal pe scara 0–4 (`header_operations.py:118`).
- **Ceasul:** jurnalele vechi au doar ceasul procesului, nu și pe cel al misiunii. Nu pot dovedi că timpul misiunii curge normal pe server.
  Serverele libere se trezesc de peste 1000 de ori pe secundă, dar asta s-a măsurat fără jucător și nu dă numărul de tururi ale misiunii.
- **Măsurătoarea pregătită:** la 5 secunde de misiune, serverul scenei scrie în `game/WSE/CoopCampaign/coop_metrics_worker_*.log`:
  `[COOP-PACE] mission_ms=… app_ms=… walking=… mean=… top=…` (cei care merg și viteza lor, în cm/s).
  - `mission_ms` crește cât `app_ms`: ceasul e bun. Crește mai puțin: serverul chiar încetinește lumea.
  - În oraș, trecătorii trebuie să aibă în jur de 139 cm/s (5 km/h).
  - Ambele bune, dar pe ecran tot lent: problema e la afișarea din client.

## Intrarea în scenă, pe pași

| Pas | Arenă | Oraș | Ce este |
|---|---|---|---|
| cerere până la comanda trimisă | câteva ms | 2 ms | campania scrie lupta |
| drum dus-întors prin coadă | ~1,6 s | ~1,0 s | în 36 de porniri vechi: 0,25–4,5 s; cauza variației nu e găsită |
| **schimbarea scenei pe server** | **3,09 s** | **3,10 s** | în 43 de porniri: 3,02–3,52 s, mediana 3,12 s, oricare ar fi scena; așteptare a motorului |
| conectarea clientului | ~2,2 s | 2,2 s | mediana 2,35 s în 54 de intrări |

Așteptarea de 3 s vine după `start_multiplayer_mission` + `finish_mission 0` (`module_coop_scripts.py:6473`). E în motor, nu în mod, deci nu se scurtează de aici.

**Schimbat:** modul știa deja să încarce o scenă din timp (`script_coop_warm_scene`), dar doar pentru lupte pe câmp și asedii. Acum o face și `coop_mnu_send`:
meniul unui oraș pregătește străzile, pagina turnirului pregătește arena. Dacă jucătorul stă în meniu peste ~3 s, așteptarea ar trebui să scadă cu ~3,1 s
(de la 4,1–4,7 s la ~1–1,6 s). Dacă intră mai repede, alt server liber face încărcarea ca până acum. Se pregătește doar cât sunt cel puțin 4 servere libere.

## Meniul de servere: nu se poate acoperi ieftin din mod

Citit din codul clientului (`mb_warband_wse2_x64_coop5.exe`, cu simbolurile din `mb_warband_wse2_x64.pdb`); nimic pornit, nimic schimbat.

- **Ce e:** meniul nu e un rest de ecran, ci fereastra motorului prin care se face conectarea (`mbMultiplayerClientWindow`).
  `multiplayer_connect_to_server` (`module_coop_scripts.py:1473` la intrare, `:6126` la întoarcere) doar notează adresa și ridică un steag (`0x1401f0b94`).
  Fereastra citește steagul în `frameMove` (`0x14015cae4`), caută serverul, apoi cheamă `connectToServer` (`0x14015dd0c`). Fără ea nu există conectare.
- **De ce nu ține un ecran al nostru:** la schimbarea ferestrei, `mbGameScreen::setWindow` șterge toate prezentările (`0x1400f515a`), deci și `prsnt_coop_loading`
  (`module_coop_presentations.py:619`). Cât e deschisă, `frameMove` al ferestrei nu cheamă codul de prezentări.
- **De ce nu o putem înlocui:** `script_wse_window_opened` (`module_scripts.py`) poate pune o prezentare în locul unei ferestre, dar motorul îl cheamă
  doar pentru inventar, grup și personaj (`0x1400f51f8`–`0x1400f5211`).

Ce ar merge, cu costul fiecăreia:

1. **Doar date, sub 30 de rânduri, neîncercat:** `mod/module_files/game_variables.txt:1105-1188` așază lista, butoanele și textele ferestrei. Se pot muta în afara ecranului,
   păstrând ieșirea și textul de stare. Fundalul `mp_ui_bg` rămâne. Dar poziția e fixă, nu doar la trecere: lista de servere dispare și pentru cine vrea să intre de mână,
   iar după o conectare picată jucătorul rămâne, după mesajul de eroare, cu un ecran aproape gol. De aceea nu a fost făcută.
2. **În executabil:** fereastra să nu-și deseneze conținutul cât timp se conectează singură. Steagul se stinge chiar la conectare (`0x14015dd36`), deci trebuie
   urmărită și starea de după, iar la eroare conținutul trebuie să reapară. Înseamnă o versiune nouă de client și o probă în joc, inclusiv cu o conectare picată.

Recomandare: rămâne așa. El-Petriko a spus că e acceptabil.

## Rămas

1. Citirea rândurilor `COOP-PACE` după primul joc cu pachetul nou.
2. Drumul prin coadă (0,25–4,5 s): de văzut cât de des citesc serverele libere coada.
3. Satele și taverna nu se pregătesc din timp.

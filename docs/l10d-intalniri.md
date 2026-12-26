# L10d: camera, dialogul la contact, a doua discuție, ostilii

Stare 2026-12-26: reparat în modul pe `l10-intalniri`, compilat, testat fără joc. **Nimic nu a fost încercat în joc.**
Adresele sunt din `mb_warband_wse2_dedicated_campaign_x64_coop.exe`, citite cu simbolurile din `.pdb`; baza e `0x140000000`.

## Cauza comună pentru 3 și 4: serverul nu vedea niciun clic

Dovedit din codul motorului:

- Clicul pe un grup ajunge pe server în `mbnetNetworkServer::receiveEvent` (`c5fc2`–`c5fd6`) și se scrie în comportamentul **curent** al partidei (câmpurile `0x200`, `0x204`).
- `get_party_ai_behavior` și `get_party_ai_object` citesc **ordinul** (`0x1c4`, `0x1c8`), pe care îl scriu doar scripturile. Pentru un jucător el nu arată niciodată clicul.
- Clicul se citește cu `get_party_ai_current_behavior` / `get_party_ai_current_object` (`f4711`, `f4758`).
- La atingere motorul cheamă o dată `game_event_party_encounter`, apoi oprește ambele grupuri (`d8cde`–`d8cf1`, `d8f67`–`d8f73`). Nu mai încearcă până la un clic nou.
- Clicul rămâne scris și după sosire; nicio operație din modul nu îl șterge și niciuna nu poate reda jucătorului mersul oprit.

De aceea `tik=-1` la toate întâlnirile, de aceea nu a apărut `INTALNIRE OPRITA`, iar verificările de mai jos nu au mers niciodată în joc.

## Ce s-a reparat

| # | Cauza | Reparația |
|---|---|---|
| 1 Camera | `set_camera_follow_party` era chemat la fiecare mesaj cu datele trupei (`coop_client_on_message`). Prizonierul nu are altă cale: e purtat cu poziția celui care l-a prins, iar apelurile din `module_game_menus.py` sunt scoase de puntea de meniuri | `coop_camera_bind` leagă camera o singură dată, când e cerut: la intrarea pe hartă și la revenirea din scenă (ambele trec prin mesajul de bun venit) și când se schimbă prizonieratul. Serverul anunță schimbarea cu mesajul de chat de tip 7 (`coop_camera_watch`) |
| 2 Distanța | `coop_def_hunt_tick` compara distanța întreagă, deci deschidea de la sub 200 cm | Pragul e `coop_hunt_catch_cm` = 40 cm; contactul motorului e la 28–29. Verificarea vine la cel mult ~126 ms, deci pragul ține până la ~6 unități pe secundă la apropiere (jucătorul face ~1,2). Dacă scapă, rămâne contactul motorului |
| 2 Calea de clic | Blocul din `coop_server_enforce_party_locks` citea ordinul, deci nu deschidea nimic | Șters. Clicul deschide la contactul motorului, adică la 28–29 cm, cum se vede și în jurnal |
| 4 Măsurătoarea | Vezi mai sus | `coop_rides_at` și `coop_meet_watch` citesc comportamentul curent. `tik` se numără de când jucătorul pornește, nu de la clicul rămas scris |
| 3 A doua discuție | Contactul cădea în pauza de 3 s; `cf_coop_may_meet` lăsa să treacă doar clicul, pe care nu îl vedea. Motorul oprise deja grupul | Un clic trece peste pauzele de după discuție, luptă și prizonierat. Pauzele rămân pentru grupurile care vin singure |

Jurnalul din 26 decembrie se potrivește la numărul 3: discuția cu Jarl Faarn's Party s-a închis la 18:26:19, contactul de la 18:26:22 a fost refuzat; închisă iar la 18:26:32, refuzat la 18:26:34.

**Ce oprește bucla:** clicul vechi nu trece dacă grupul vânează jucătorul și jucătorul stă pe loc (`slot_party_coop_rides`), nici la prima atingere după ce a fost prins
înainte să ajungă el (`slot_party_coop_caught`). Consecință acceptată: un clic pe un ostil care tocmai te vânează, dat stând lipit de el în primele 3 s, poate fi refuzat o dată.

Celelalte suspecte de la numărul 3 nu erau cauza: `ai_bhvr_hold` din `nr_encounter_unlock` schimbă doar ordinul, iar `coop_map_bump` nu rulează deloc pentru un jucător.

## Ostilii care nu atacă

**Cauza nu e dovedită; nu s-a reparat nimic.** Din cod, un ostil aflat aproape nu vine dacă:

- jucătorul e ascuns motorului de `game_check_party_sees_party` → `cf_coop_def_prey`: 3 s după o discuție, 15 s după luptă sau ieșirea din meniul de întâlnire, 45 s după prizonierat, în meniu sau discuție, în așezare. Pauzele sunt voite;
- a fost plătit sau lăsat în pace (`coop_ignore_player`): inițiativa lui devine 0;
- e în luptă sau atașat altui grup;
- nu vrea motorul: `mbParty::aiSelectBehavior` cheamă puterea grupurilor, curajul, relația și `getBanditness`. Modulul îi dă și cât de atrăgător e jucătorul pentru bandiți, după bani și marfă (`coop_war_player_parties`, ca în Native).
  Formula nu a fost descifrată. **Ipoteză:** la mulți ostili asta e explicația, adică regula normală a jocului.

Rând nou, când un ostil ajunge la cel mult 4 unități și la fiecare schimbare, cel mult unul pe secundă pentru fiecare jucător (`coop_foe_watch`):
`DUSMAN YAKIN: oyuncu=.. #.. nume mesafe=.. guc=<a lui>/<a jucătorului> su_an=<comportament>/<țintă> girisim=<inițiativă> sebep=..`

`sebep` e o sumă: 1 vine, 2 fuge, 4 jucătorul e protejat, 8 plătit, 16 fără inițiativă, 32 ocupat. **0 = nimic de la noi, nu vrea motorul.**

## De încercat în joc

1. Zoom și mutat camera pe hartă, 10 s, liber și prizonier: rămâne unde a fost pusă. La prindere, la eliberare și la ieșirea din scenă revine o dată.
2. Lăsat un ostil să te prindă: dialogul se deschide când grupurile aproape se ating. În jurnal, `mesafe` cel mult 40.
3. Discuție cu un lord, închisă, apoi clic imediat pe el, de 3 ori: se deschide de fiecare dată. În jurnal, `tik` nu mai e -1.
4. Discuție cu bandiți care te urmăresc, terminată fără luptă (de exemplu plătiți): nu se redeschide singură.
5. Trecut pe lângă câțiva ostili, apoi citite rândurile `DUSMAN YAKIN`.

## Rămas

- Aceeași greșeală de citire e și în alte locuri, **neatinse**, fiindcă pornirea lor schimbă jocul și cere probă separată:
  `coop_map_bump` (`module_coop_v41.py`), `coop_ride_together` (`v46`: clicul pe prietenul cu care mergi), salvarea care așteaptă ca nimeni să nu meargă (`v47`), odihna întreruptă de mers
  și cireada (`module_coop_menus.py`), `coop_move_refused` / `coop_move_watch` (`module_coop_release.py`), munca la poartă (`module_coop_scripts.py`, `coop_server_center_enter`).
- La un alt jucător, `coop_peer_open` ține în continuare pauza de 3 s.
- Dacă un ostil atinge jucătorul în timpul unei pauze, motorul îi oprește mersul, iar modulul nu i-l poate reda. Ar cere schimbare în executabil.

## Verificat

- Teste noi în `mod/tools/test_coop_phase_ab.py`: `MeetingTests` (4) și `test_the_camera_is_bound_once_and_then_left_alone`. Cu reparația scoasă pică fiecare: pragul (196 în loc de 40), clicul și a doua discuție,
  camera (legată de 5 ori în loc de o dată).
- Modulul compilat într-un folder de probă separat (`COOP_TEST_DIR`), apoi `tests/run_all.sh --no-e2e`: ieșire 0.

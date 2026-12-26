# L11b: Space oprește toată lumea

Stare 2026-12-26: **pasul 1 (peticul serverului) e scris și comis. Pașii 2–5 nu sunt începuți**: a doua sesiune a atins și ea limita de context,
dar i-a proiectat până la nume, sloturi și locuri în cod (mai jos). Fără pasul 2 peticul nu schimbă nimic: modulul nu cheamă încă `stop_time`.
Adresele: serverul `mb_warband_wse2_dedicated_campaign_x64_coop.exe` (suma `9cdcc5eb…`), clientul `mb_warband_wse2_x64_coop5.exe`.

## Mecanismul ales: varianta A (octetul de pauză și pasul 0)

**De ce nu B (factorul de la `0x14035ec40`).** E setarea `fTimeMultiplier`, secțiunea `Campaign`, implicit 0,25: citită din configurare la `0x13927c` și scrisă înapoi la `0x14bf16`.
Un 0 pus din mers ar putea rămâne în fișier și serverul ar porni data viitoare cu lumea oprită. Nici nu am găsit altă scriere în cod decât citirea configurării, deci ar cere un petic în plus.

**Peticul:** `tools/world_pause.py` tipărește rândul din `serverPatches`; suma nouă a serverului e `b9d703ff…`. `tests/test_pause.py` pornește de la executabilul original
(doar citit), aplică toată lista prin `launcher/coop` și verifică suma. **Testele Go nu au rulat: pe calculator nu există Go** (`docs/test-omerf.md`, linia 148).
Lista `want` din `files_test.go` era deja în urmă cu cinci rânduri față de `files.go`; acum e completă, dar neîncercată.

## Dovedit din codul executabilelor

- `stop_time` (`0xff20e`–`0xff21b`) scrie 0 sau 1 în `mbGame+0x40c`, fără verificări. Octetul e citit doar în `mbGame::frameMove`; constructorul îl pune pe 0.
- Cu peticul, pasul devine 0 și funcția continuă. `xmm1` se înmulțește imediat cu factorul, deci ceasul adună 0, iar grupurile primesc pasul 0.
- Declanșatoarele simple cu interval 0 rulează la fiecare tur și cu ceasul oprit: condiția e „timp trecut >= interval” (`0x11a501`). Cele cu interval peste 0 stau.
- **Motorul clientului face deja ceva la Space** (`mbMapWindow::frameMove`, `0x11e205`–`0x11e2d6`; acțiunea 0x49, legată implicit de Space): pune ordinul propriu pe 0 (stai)
  și îl trimite serverului. Cu Ctrl apăsat sare peste asta. Clicurile de mers trimit prin aceeași funcție ordine diferite de 0 (4, 6, 9, 10).
- Iconițele: desenul merge spre poziția primită (`tools/map_smoothing.py`), deci se opresc în ~0,3 s după ce serverul nu mai mută grupurile.

## Presupus

- Valoarea trimisă la Space e 0: registrul e pus pe 0 la începutul funcției, dar nu am urmărit toate ramurile dintre.
- Animația de mers a iconiței se oprește odată cu poziția.
- `set_campaign_time` la fiecare cadru, cu aceeași valoare, nu se vede ca tremur al ceasului sau al umbrelor.

## Ce declanșatoare trebuie să meargă în pauză

- **`coop_server_center_poll_tick` (0,05 ore): da.** Din el merg meniurile, masa de schimb, întâlnirile, sosirile din lupte (`coop_release_tick`), listele de turnir și trimiterea ceasului.
  Fără el, un jucător din oraș ar rămâne cu meniul mort cât prietenul de pe hartă ține pauza. Se cheamă din `coop_server_realtime_tick`, **doar în pauză**: are propria limită de 250 ms,
  iar chemat mereu ar schimba ritmul de azi (~400 ms).
- **Salvarea: nu cere nimic.** Odată cerută, o fac `wtick` din consolă și `coop_server_realtime_tick`, în timp real. Cererea periodică (24 de ore de campanie) stă, corect: lumea nu se schimbă.
- **Odihna, mâncarea, cititul, plățile:** sunt pe ore de campanie, deci stau odată cu lumea.

## Ce rămâne: proiect gata de scris (citit în cod, neîncercat)

**Constante** (`module_coop_constants.py`): `slot_player_coop_pause = 7632` (0 nu cere, 1 a cerut acum, 2 cerere anunțată), `slot_player_coop_pause_told = 7633`
(0 nu știe, 1 merge, 2 stă). 7632–7639 nu apar altundeva. Scripturile și textele noi se adaugă **la coada** listelor din `module_coop_v49.py` (ordinea nu se schimbă).

**Pasul 2, serverul**
- `coop_on_map` (jucător → `reg0`): activ, `slot_player_coop_state` ≥ `coop_state_hello_ok`, grup activ, `slot_party_coop_char_created` 1, `slot_party_coop_battle` 0,
  `slot_party_coop_captive` 0, `slot_party_coop_mnu_rest_on` 0, `slot_player_coop_table` 0, `coop_lock_windows` întoarce 0.
- `coop_pause_ask` (jucător): `cf_coop_player_owns_party` și `coop_on_map`; slot > 0 → 0; altfel 1, `ai_bhvr_hold` și `slot_party_coop_follow` 0.
  Chemat din `coop_server_camp_action` (`module_coop_scripts.py`): acțiunea **10** (1–9 și 13–15 sunt luate), ca `else_try` **înaintea** celui care începe cu `cf_coop_player_can_manage`.
- `coop_pause_tick`, din `coop_server_realtime_tick`, după `coop_foe_watch`: nu e pe hartă sau ordinul nu e `ai_bhvr_hold` → slot 0; apoi numără pe hartă și cereri;
  `stop_time` la fiecare tur, `$g_coop_paused` ținut la zi. Slot 1 → 2; dacă lumea nu stă, pleacă „X vrea pauză”. În pauză cheamă `coop_server_center_poll_tick` (are limita ei de 250 ms).
- Starea pleacă la fiecare jucător al cărui `slot_player_coop_pause_told` diferă, deci o află și cine intră mai târziu sau revine din luptă, chiar dacă lumea merge.
- Ambele sloturi se pun pe 0 lângă `slot_player_coop_rest_told` (la intrare, ~713) și în `coop_server_player_left` (~818).

**Mesajele** (`coop_ev_s2c_chat`, ramurile din `module_coop_scripts.py` ~1392): tip **8** = stare(1), ore(20), rest(17); tip **9** = numele (str), „X vrea pauză”.

**Pasul 3, clientul:** în `coop_client_rest_frame`, un bloc pus **înaintea** celui de odihnă și cu `$g_coop_resting` 0, ca Space care încheie odihna să nu ceară și pauză.
Condițiile: cele din `coop_client_chat_key` (`module_coop_v39.py`), `key_space`, fără Ctrl. Trimite acțiunea 10, ca blocul Ctrl+U.
În `module_triggers.py`, declanșatorul lui are nevoie de `(this_or_next|key_clicked, key_space),`.

**Pasul 4, ceasul** (`module_coop_v49.py`): la tipul 8, `$g_coop_paused`, `$g_coop_pause_time` = ora primită, `set_campaign_time`, `$g_coop_clock_off` 0.
`coop_clock_ease`: în pauză scrie ora ținută. `coop_clock_recv`: în pauză doar înnoiește ora ținută, dar cheamă mai departe `coop_client_party_ask`.
Textul apare doar când `$g_coop_paused` se schimbă, deci intrarea într-o lume care merge e tăcută.

**Pasul 5, testele:** clasă în fișier nou, cu `WarHost` și `ClockTests.host` din `test_coop_phase_ab.py` ca model; `run_all.sh` ia clasele doar din fișierul acela, deci trebuie un `job` în plus.
Compilarea și ID-urile stau în `~/Games/warband-omerf-test`, comun cu L11a: se folosește `COOP_TEST_DIR` cu un folder propriu. Textele noi apar în engleză până la traduceri (`module_files/languages`).

**De ținut minte:** protecția de 15 s după captivitate și `coop_def_hunt_tick` merg pe timp real, deci și în pauză: un urmăritor aflat lipit poate deschide lupta cât lumea stă.
Cine are deschisă fereastra C, P sau I se numără pe hartă: serverul nu o vede.

## Pentru L11f (Ctrl+Space), neimplementat

Aceiași 24 de octeți ajung și pentru viteză: `movzx eax, byte [rdi+0x40c]; dec eax; cvtsi2ss xmm0, eax; mulss xmm1, xmm0` are 17. Atunci 1 = pauză, 2 = normal, 3 = de două ori.
Mai trebuie ca `stop_time` să scrie numărul primit: la `0xff20e`, `cmp`+`setne` (6 octeți) devin `mov ecx, [r9]` și 3 × `90`. Neîncercat.
Clientul are nevoie de același factor pentru ceasul lui.

## De încercat în joc (după scriere)

Singur: Space oprește tot, Space sau un clic de mers pornește, ora nu sare. În doi: o singură cerere nu oprește lumea; cine e în oraș își poate folosi meniul cât lumea stă.

## Cum se dă înapoi

`git revert`; lansatorul reface executabilul după sumă.

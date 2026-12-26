# L11b: Space oprește toată lumea

Stare 2026-12-26: **pasul 1 (dovada mecanismului) e încheiat. Nu e scris niciun cod**: sesiunea a atins limita de context. Restul e la „Ce rămâne”, cu valorile exacte.
Adresele: serverul `mb_warband_wse2_dedicated_campaign_x64_coop.exe` (suma `9cdcc5eb…`), clientul `mb_warband_wse2_x64_coop5.exe`.

## Mecanismul ales: varianta A (octetul de pauză și pasul 0)

**De ce nu B (factorul de la `0x14035ec40`).** E setarea `fTimeMultiplier`, secțiunea `Campaign`, implicit 0,25: citită din configurare la `0x13927c` și scrisă înapoi la `0x14bf16`.
Un 0 pus din mers ar putea rămâne în fișier și serverul ar porni data viitoare cu lumea oprită. Nici nu am găsit altă scriere în cod decât citirea configurării, deci ar cere un petic în plus.

**Peticul (un rând în `serverPatches`, `mod/golauncher/files.go`), încercat pe o copie:**

    patch{0x7f717, "833daa042f0004740f33db899f8c5e01004883c4385f5bc3", "0f57c9" + 21 × "90"}

- Suma nouă a serverului: `b9d703ff14ce61e3d602b7903d91bc5cc0a84f27fad9a8309b95015fc58c1dbe`. Octeții vechi apar o singură dată în fișier.
- Lista din `files_test.go` (`want`, pe la linia 310) trebuie completată și ea.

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

## Ce rămâne, în ordine

1. **Peticul:** rândul de mai sus, generat dintr-un fișier mic în `tools/` (model: `contact_distance.py`), `serverPatchedSHA`, `files_test.go`.
2. **Serverul** (`module_coop_scripts.py`, `module_coop_release.py`, `module_coop_constants.py`):
   - Slot nou pe jucător, „cere pauză”, și o valoare nouă pentru `coop_server_menu_pick`. Acela e în `module_coop_menus.py`, fișierul lui L11a, deci cererea merge pe alt drum:
     `coop_ev_c2s_camp_action` (folosit de Ctrl+U în `coop_client_rest_frame`) sau un patch dat sesiunii principale.
   - La cerere: comută slotul, pune grupul pe `ai_bhvr_hold` (mesajul poate ajunge înaintea ordinului de stat) și șterge `slot_party_coop_follow`, altfel `coop_follow_tick` pornește iar grupul și anulează cererea.
   - `coop_pause_tick`, din `coop_server_realtime_tick`: un jucător e „pe hartă” dacă e activ, are grup activ, `slot_party_coop_battle` 0, `slot_party_coop_captive` 0,
     `slot_party_coop_mnu_rest_on` 0, `slot_player_coop_table` 0 și `coop_lock_windows` întoarce 0. Cine nu e pe hartă își pierde cererea, ca lumea să nu înghețe când iese din oraș.
     Cerere + ordin diferit de `ai_bhvr_hold` = clic de mers, deci cererea se anulează. Cel puțin unul pe hartă și toți cer → `stop_time 1`, altfel `stop_time 0`.
   - `coop_server_player_left` șterge slotul. Mesajele pleacă doar la schimbare.
3. **Clientul:** Space în `coop_client_rest_frame`, cu aceleași verificări de ferestre plus `map_free`; Space care încheie odihna nu cere și pauză. Declanșatorul din `module_triggers.py`
   (chemarea lui `coop_client_rest_frame`) **nu lasă Space să treacă** pe harta obișnuită, iar fișierul nu e pe lista permisă. Alternativa fără el: `coop_client_stall_look`
   (`module_coop_v47.py`) rulează deja la fiecare cadru al hărții; la fel `coop_clock_ease` (`module_coop_v49.py`), care e permis.
4. **Ceasul:** la anunțul de pauză clientul ține ora serverului și o scrie în `coop_clock_ease` la fiecare cadru; `coop_clock_recv` pune ora ținută și nu corectează. La repornire
   pleacă de la ora serverului, cu `$g_coop_clock_off` pus pe 0. Anunțul poate folosi un tip nou din `coop_ev_s2c_chat` (4 biți; 8–15 sunt libere în `module_coop_scripts.py`).
5. **Testele** (fișier nou): singur; doi, o cerere; amândoi cer; unul iese; unul intră în luptă; anularea prin clic; al doilea Space; ceasul fără salt; octeții peticului.
   Apoi compilarea, `tests/run_all.sh --no-e2e` și commiturile.

## Pentru L11f (Ctrl+Space), neimplementat

Aceiași 24 de octeți ajung și pentru viteză: `movzx eax, byte [rdi+0x40c]; dec eax; cvtsi2ss xmm0, eax; mulss xmm1, xmm0` are 17. Atunci 1 = pauză, 2 = normal, 3 = de două ori.
Mai trebuie ca `stop_time` să scrie numărul primit: la `0xff20e`, `cmp`+`setne` (6 octeți) devin `mov ecx, [r9]` și 3 × `90`. Neîncercat.
Clientul are nevoie de același factor pentru ceasul lui.

## De încercat în joc (după scriere)

Singur: Space oprește tot, Space sau un clic de mers pornește, ora nu sare. În doi: o singură cerere nu oprește lumea; cine e în oraș își poate folosi meniul cât lumea stă.

## Cum se dă înapoi

Acum nu e nimic de dat înapoi. După scriere: `git revert`; lansatorul reface executabilul după sumă.

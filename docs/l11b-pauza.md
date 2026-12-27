# L11b: Space oprește toată lumea

**Regulile de acum (cine oprește, cine pornește, Ctrl, ferestrele C, P, I) sunt în `l17-timp.md`.** Aici rămâne cum lucrează motorul.

Stare 2026-12-26: pauza (L11b) e confirmată de El-Petriko. **L11f (Ctrl+Space) și L11g (clicul în pauză) sunt scrise și testate fără joc, neîncercate în joc**; descrierea lor e la sfârșit.
Regulile din „Ce s-a schimbat” despre clicul care anulează pauza și despre oprirea grupului la Space **nu mai sunt valabile**.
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

## Ce s-a schimbat

**Serverul** (`module_coop_v49.py`, lista `_pause`)
- `coop_on_map`: jucătorul e pe hartă, fără luptă, captivitate, odihnă, masă de schimb, meniu, discuție sau pradă deschise.
- `coop_pause_ask`: acțiunea **10** din `coop_server_camp_action`. Prima cerere îl oprește și îi anulează urmărirea unui prieten; a doua o retrage.
- `coop_pause_tick`, la fiecare tur din `coop_server_realtime_tick`: scoate cererile celor care nu mai stau sau nu mai sunt pe hartă, numără, cheamă `stop_time`, ține `$g_coop_paused`.
  În pauză cheamă și `coop_server_center_poll_tick`, ca meniul celui din oraș să meargă.
- `coop_def_hunt_tick` nu mai e chemat în pauză: un urmăritor lipit de jucător nu deschide lupta cât lumea stă.
- Sloturi: `slot_player_coop_pause` 7632 (0 nu cere, 1 a cerut acum, 2 cerere anunțată), `slot_player_coop_pause_told` 7633 (0 nu știe, 1 merge, 2 stă). Se pun pe 0 la intrare și la plecare.

**Mesajele** (`coop_ev_s2c_chat`): tip **8** = stare(1), ore(20), rest(17), trimis fiecărui jucător care nu știe starea de acum; tip **9** = numele celui care cere, când lumea încă merge.

**Clientul:** Space fără Ctrl, pe harta liberă, în `coop_client_rest_frame` (`module_coop_release.py`), înaintea blocului de odihnă: Space care încheie odihna nu cere și pauză.
Declanșatorul din `module_triggers.py` pornește acum și la Space.

**Ceasul:** la tipul 8 clientul trece la ora serverului; `coop_clock_ease` o ține la fiecare cadru al hărții, `coop_clock_recv` doar o înnoiește. La repornire pleacă de la aceeași oră.

**Testele:** `tests/logic_pause.py`, rulat de `run_all.sh` ca `pause`. Nu se cheamă `test_*.py`, pentru că are nevoie de cutia și de ID-urile de acolo.
În `test_coop_phase_ab.py`, trei teste vechi înlocuiesc acum și `coop_pause_tick`, ca pe celelalte scripturi din același tur.

**De ținut minte:** protecția de 15 s după captivitate merge pe timp real, deci și în pauză.
Cine are deschisă fereastra C, P sau I se numără pe hartă: serverul nu o vede. Textele noi apar în engleză până la traduceri (`module_files/languages`).

## L11g: clicul în pauză

**Cauza (dovedită din cod):** la Space, clientul însuși punea ordinul „stai” și îl trimitea serverului (`0x11e205`–`0x11e2e6`). Orice clic dat în pauză era deci șters de Space-ul care pornea lumea,
iar un drum început înainte se pierdea la primul Space. Serverul nu poate reda un mers oprit (`docs/l10d-intalniri.md`), deci nu se putea repara de acolo.
**Reparația:** un salt în client (`0x11e1f2`, `jne` devine `jmp`): Space face ce făcea deja Ctrl+Space, adică nimic. Ordinul rămâne scris pe server, lumea stă, iar la pornire grupul merge spre ultimul clic.
Serverul nu mai atinge ordinul și nici urmărirea unui prieten; cererea de pauză o încheie doar Space sau plecarea de pe hartă.

**Urmare:** în doi, cine cere primul pauza merge mai departe până o cere și celălalt.

## L11f: Ctrl+Space

- **Octeții** (`tools/world_pause.py`): pasul se înmulțește cu (numărul − 1), iar `stop_time` scrie numărul primit, nu 0 sau 1. 0 = normal, 1 = stă, 11 = de zece ori mai repede.
  Factorul e `coop_fast_times`; executabilul acceptă orice număr, deci se schimbă doar constanta.
- **Serverul:** acțiunea 11 (`coop_fast_ask`), slotul `slot_player_coop_fast` 7634. `$g_coop_paused`: 0 normal, 1 stă, 2 repede. Pornește când toți de pe hartă cer și niciun jucător nu e în luptă.
  Ctrl+Space de la oricine o oprește, Space de la oricine de pe hartă la fel. O discuție, un meniu sau o luptă o încheie și nu revine singură.
- **Mesajele:** tipul 8 are acum 2 biți pentru stare; tipul 10 = cine cere viteză. Clientul și serverul trebuie să fie din același pachet.
- **Ceasul clientului** adaugă la fiecare cadru de (factor − 1) ori cât a numărat motorul; diferențele rămase le prinde din urmă ca înainte.

**De ce 10 (L12):** `mbGame::frameMove` înmulțește pasul cu 10 la Ctrl+Space (`0x1400dca0e`), la o viteză de bază de 0,25 ore pe secundă, ca serverul.

**Presupus:** mersul rămâne lin (iconița urmărește poziția primită, pașii sunt de zece ori mai lungi); un clic în pauză pe un grup lipit de tine poate deschide discuția imediat, ceea ce încheie pauza.

## De încercat în joc

Singur: Space din mers, apoi Space: drumul continuă. Space, două clicuri în locuri diferite, Space: pleacă spre ultimul. Ctrl+Space: repede, încă o dată: normal; din viteză, Space oprește lumea.
În doi: o singură cerere nu schimbă lumea; cine e în oraș își poate folosi meniul cât lumea stă.

## Cum se dă înapoi

`git revert`; lansatorul reface executabilul după sumă.

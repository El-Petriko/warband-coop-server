# Timpul pe hartă: pauza, 1x și 3x

Regulile de pauză sunt din 2026-12-27; cele de 10x, aprobate de El-Petriko pe 2026-12-29, înlocuiesc Ctrl ținut de unul singur.
Stare (ramura `l23-timp`): scris și testat fără joc (`tests/logic_pause.py`); neîncercat în joc, nici regulile, nici butonul.

Din 2027-01-02, la cererea lui El-Petriko: 3x în loc de 10x (`coop_fast_times`). Odihna și captivitatea tuturor rămân la 10x; vanilla așteaptă la 5x.

## Regulile
1. **Space oprește și pornește lumea pentru toți**, oricine l-ar apăsa de pe hartă. La fel, un clic de mers o pornește.
2. **Ctrl, apăsat scurt și singur, aprobă 3x; încă un Ctrl retrage.** Lumea merge de trei ori mai repede doar când aprobă toți cei care merg sau așteaptă.
   Odihna și captivitatea aprobă singure. Cine doar stă pe loc nu contează, dar poate aproba dinainte.
3. **3x nu pornește niciodată singur:** cere un Ctrl sau începutul unei odihne. Când toți se odihnesc sau sunt prizonieri, merge la 10x (`coop_rest_times`; butonul e ascuns atunci).
4. **Cineva în luptă, scenă sau meniu:** lumea merge pentru ceilalți, cel mult la 1x, iar Ctrl e refuzat, cu motivul scris.
5. O retragere oprește 3x imediat, iar aprobările celorlalți rămân. Cine pornește la drum fără să fi aprobat readuce lumea la 1x.
6. Aprobările se șterg când lumea se oprește sau când cineva intră în luptă, scenă ori meniu.
7. Cine se încarcă sau a ieșit din joc nu contează. Pauza lui rămâne și o ridică oricine; cu nimeni pe hartă, se șterge.
8. Cine are un meniu deschis nu poate fi atacat. Cine apare pe hartă după o luptă nu pornește lumea și nu poate fi atacat până nu face ceva.

## Cum e făcut
- **Regula** e în `coop_pause_tick` (`module_coop_v49.py`), la fiecare tură a serverului. `$g_coop_fast_on` = 3x pornit; `slot_player_coop_fast` = aprobarea lui (2 = tocmai a apăsat).
- **Cine e în luptă sau în scenă nu mai e conectat la hartă.** Partida lui are `slot_party_coop_battle`, iar serverul luptei spune la 10 secunde că el chiar e acolo
  (`cf_coop_peer_scene_session`). Cât se încarcă lupta, e socotit ocupat cel mult 2 minute. Cine iese din joc din mijlocul luptei nu mai contează după cel mult ~30 de secunde.
- **Clientul trimite ce vrea**, nu „schimbă”: Space 1 („mergi”) sau 2 („stai”), Ctrl 1 („aprob”) sau 0 („retrag”). Două apăsări deodată nu se anulează.
- **Ctrl** se ia în seamă la ridicare. Orice altă tastă sau clic apăsat cu el îl anulează (Ctrl+D, Ctrl+U, AltGr), la fel o fereastră deschisă între timp.
- **Mesajul către clienți:** felul 10 din `coop_ev_s2c_chat`: starea, cine a oprit sau a pornit, apoi pentru fiecare din cele `coop_max_players` locuri ce face (`coop_ts_*`) și dacă aprobă.
  Pleacă doar la schimbare, înaintea celui cu viteza (felul 8). Clientul și serverul trebuie să fie din același pachet.
- **Textele** (`coop_tm_*`) stau pe rândul de deasupra butonului, traduse în toate limbile modului. În jurnalul din colț rămân doar mesajele vechi ale pauzei.

## Butonul
Peste dată, în panoul hărții: `Paused`, `1x` sau `3x`. **Clic pe el = Space.** Cu mouse-ul pe el se vede ce face fiecare.
Deasupra lui e un rând cu motivul; ce tocmai s-a întâmplat stă 3,5 secunde peste ce durează. Bifele din stânga arată voturile, cât se cere 3x sau cât e pornit.
Pulsează cald la 3x și gri când ți se cere 3x; se scutură când Ctrl e refuzat. Dispare cât te odihnești.

- **O prezentare obișnuită închide harta**, deci e nevoie de un petic în motor (`tools/map_button.py`, trei linii în `files.go`, 146 de octeți): fereastra hărții
  deschide singură **ultima prezentare din modul** și îi dă rândul la fiecare cadru, și în pauză. Doar în clientul unui server.
- **De aici trei reguli pentru modul:** nimic după `coop_time_presentations` în `module_presentations.py`; în ea, nicio operație care pornește, închide sau întreabă de o prezentare;
  operațiile `overlay_*` ale ei doar din declanșatoarele ei. Din altă parte, `$g_coop_tm_dirty`, `coop_time_say` și `coop_time_move`; altfel jocul cade.
- Desenul e în `coop_time_draw`, locul și mișcarea în `coop_time_place`; pozițiile sunt constantele `coop_tm_*`, în miimi din lățimea ecranului.
- Testele: `tests/test_map_button.py` (octeții, rulați pe procesor, și ordinea prezentărilor) și `ClientTests` din `tests/logic_pause.py` (ce se vede și ce face clicul).

## În jurnal
- `IZ-TUS … space=1` („mergi”) sau `space=2` („stai”); `… tik` = clic în lumea oprită; `… ctrl=1` (aprobă) sau `ctrl=0` (retrage).
- `IZ-ZAMAN`: vechi->nou, `oy` = câți votează, `hayir` = câți n-au aprobat, `gider` = câți merg, `savasta` = în luptă sau scenă, `pencerede` = în meniu, `durak=1` = pauză.

## De probat, singur (10 minute)
Întâi butonul, pentru că ține de peticul din motor. Dacă harta cade sau nu mai merge, revii la Beta 1.4 și scrii ce făceai.
1. Butonul se vede peste dată, cu scrisul la mijloc. Harta merge ca înainte: clic de mers, cameră, zoom, C, P, I, Esc.
2. Clic pe buton: `Paused` și „Paused by …”. Încă unul: `1x`. Partida nu pleacă spre locul de sub buton. Space face la fel.
3. Mouse-ul pe buton: apare lista cu ce face fiecare; când îl iei, dispare.
4. Butonul e la loc după o luptă, un oraș, C / P / I, meniul de la Esc și o odihnă.
5. Din mers, un Ctrl scurt: `3x`, fără să-l ții. Încă unul: `1x`.
6. La 3x, Space: totul stă. Ctrl acum: butonul se scutură și scrie „Paused: press Space first”. Space: pornește la 1x.
7. Stai pe loc: Ctrl scrie „Nobody is moving”. Space, apoi Ctrl: aștepți la 3x.
8. La 3x, deschide C sau I și închide: merge la 1x, nu la 3x.
9. Ctrl+D și Ctrl+U fac ce făceau și nu schimbă viteza. La fel Ctrl ținut și un clic.
10. „Wait here” într-un oraș: 10x singur; la trezire, lumea stă.

## De probat, în doi
1. Unul apasă Ctrl: celălalt citește „… wants 3x (Ctrl)”, butonul lui pulsează și apar două bife. Apasă și el: 3x la amândoi. Oricare retrage: 1x imediat.
2. Amândoi apasă Space deodată, de câteva ori: rămâne pauză, respectiv pornește o singură dată.
3. **La 3x, unul intră în luptă:** 1x imediat și motivul scris. Ctrl de la celălalt e refuzat cât ține lupta. La fel când unul intră în tavernă sau pe străzile unui oraș.
4. După luptă 3x nu revine singur; cât cel întors stă pe loc, ajunge Ctrl de la celălalt.
5. Unul închide jocul din mijlocul luptei: după cel mult ~30 de secunde celălalt poate cere din nou 3x.
6. Unul pune pauză și iese din joc: celălalt o ridică.
7. Unul se odihnește, celălalt merge: ajunge Ctrl de la cel care merge.

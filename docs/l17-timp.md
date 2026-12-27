# L17: timpul pe hartă, pauza comună

Model ales de El-Petriko pe 2026-12-27. Înlocuiește regulile despre cine cere pauza și cine cere viteza din `l11b-pauza.md`, `l13-decizii.md` (D1) și `l14-singleplayer.md`.
Stare: scris și testat fără joc (`tests/logic_pause.py`); neîncercat în joc.

## Regulile alese
1. **Space oprește lumea pentru amândoi**, oricine l-ar apăsa de pe hartă. Nu mai trebuie să ceară și celălalt.
2. **Un click de mers sau Space, de la oricare, o pornește.** Clickul din pauză pornește timpul singur, fără Space. Fiecare merge mai departe spre ultimul lui click.
3. **Ctrl ținut de unul singur** dă repede (de zece ori) pentru amândoi, cât niciun jucător nu e în luptă. La ridicarea tastei, viteza revine imediat la normal.
4. **Unul în luptă, unul pe hartă:** lumea merge pentru cel de pe hartă, la viteză normală.
5. **Unul în meniu sau în oraș:** nu oprește lumea celuilalt și nu poate fi atacat cât are meniul deschis.

## Rămâne ca acum
- Fără pauză cerută, lumea stă când nimeni nu merge, nu așteaptă (Space stând pe loc) și nu se odihnește.
- Când toți se odihnesc sau sunt prizonieri, lumea merge repede.
- Cine apare pe hartă după o luptă nu pornește lumea și nu poate fi atacat până nu face ceva (problema 1, `l17-reparatii.md`). Dacă prietenul merge, lumea merge.

## Precizări de implementare (alese de sesiunea principală, nu de El-Petriko)
- Pauza e o singură stare a lumii, nu câte o cerere pe jucător.
- Clientul trimite ce vrea („stai” sau „mergi”), după starea pe care o vede, nu „schimbă”. Altfel două apăsări simultane pe Space se anulează.
- Ctrl nu pornește o lume oprită, doar o grăbește pe una care merge.
- Dacă nu mai e niciun jucător pe hartă, pauza se șterge, ca odihna sau asediul celuilalt să nu rămână blocate.
- Ferestrele C, P și I sunt tot meniuri: ca în vanilla, cel singur are lumea oprită cât sunt deschise. Clientul îi spune serverului când se deschid și când se închid.
- Un rând scurt pe ecran spune cine a pus pauza.

## Cum e făcut
- `$g_coop_pause_on` (server) e pauza; o pun și o scot `coop_pause_ask` (Space) și `coop_go_ask` (clic), o citește `coop_pause_tick` (`module_coop_v49.py`).
- Space trimite 1 („mergi”) dacă jucătorul vede lumea oprită, altfel 2 („stai”).
- Clientul trimite acțiunea 12 cu 2 când se deschide C, P sau I și cu 1 când harta revine (0 = clic) (`coop_client_window_say`); serverul o ține în `slot_player_coop_window`.
  Dacă vestea închiderii se pierde, primul clic sau Space pe hartă o înlocuiește.
- Nu poate fi atacat: `cf_coop_def_prey` (cine îl vede și îl vânează) și `cf_coop_may_meet` (ce se deschide la atingere).
  Înainte, cu meniul deschis în tabăra lui de asediu sau de jaf putea fi atacat; acum nu. Cât doar așteaptă acolo, fără meniu, poate fi atacat ca înainte.

## De știut
- Space stând pe loc, cât timpul trece, pune acum pauză (înainte doar înceta așteptarea). Încă un Space continuă așteptarea.
- Dacă cel care mergea pleacă în timpul pauzei și celălalt stă, primul lui Space ridică pauza, dar lumea se oprește după o secundă; al doilea o lasă să curgă.
- Cel care merge și deschide o fereastră, cu prietenul în mers, își continuă drumul cu fereastra deschisă.

## În jurnal
- `IZ-TUS … space=1` („mergi”) sau `space=2` („stai”); `IZ-TUS … tik` la clicul în lumea oprită.
- `IZ-ZAMAN`: `durak=1` = pauză pusă; `hizli` = câți țin Ctrl. După `space=2` urmează `->1`, iar după `space=1` sau `tik`, `1->0`.

## De probat
1. Singur: Space din mers, apoi clic în altă parte: pleacă imediat, fără Space. La fel cu Space în loc de clic.
2. Singur: C, P și I din mers: lumea stă cât sunt deschise.
3. În doi: unul apasă Space, lumea stă la amândoi, iar celălalt citește cine a oprit-o; pornește oricare, cu clic sau Space.
4. În doi: unul ține Ctrl cât celălalt stă, e în oraș sau are o fereastră deschisă: merge repede; la ridicare, imediat normal.
5. În doi: unul în luptă, celălalt pe hartă: lumea merge normal, iar Ctrl nu o grăbește.
6. În doi: unul cu fereastra C lângă dușmani, celălalt merge: nu îl atacă nimeni până nu o închide.

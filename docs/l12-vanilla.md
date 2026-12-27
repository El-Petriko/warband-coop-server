# L12: lupta fără sosiri târzii și textul din stânga jos, ca în vanilla

Cerut de El-Petriko pe 2026-12-27, după proba versiunii `e3091818`. Neîncercat în joc.

## Cei „100 de bandiți”
**Cauza (din jurnal, lupta #12, 08:43:29–08:46:50):** nu erau bandiți. Jucătorul a atacat niște țărani; la 08:44:09 doi lorzi aflați la 10–11 unități,
Jarl Reamald și Jarl Marayirr, au primit ordinul să vină (`LORD SAVASA GIDIYOR`), iar la 08:45:24 au intrat de partea inamicului (`SAVAS DESTEK`), cu ~100 de oameni.
**Harta stă cât se luptă toți jucătorii** (ora campaniei a rămas 489), dar modul îi aducea pe lorzi după ceas, în primele 90 s.
**Schimbat:** la `lord_help=3` (cel implicit) fereastra e 0. Rămâne regula din Native: cine e la mai puțin de 5 unități ziua sau 3 noaptea când începe lupta intră de la început, de ambele părți.
La recitire s-a găsit a doua cale: un lord care atingea pe hartă un jucător aflat în luptă (harta merge cât celălalt jucător e pe ea) mai putea intra 120 s,
fiindcă `coop_server_battle_reinforce` adăuga timpul de drum și la fereastra 0. Acum la 0 nu intră niciun lord după început (`test_no_lord_comes_late_when_the_window_is_shut`).
Valorile 1 și 2 păstrează sosirile târzii. Prietenul (jucătorul) poate intra oricând, ca înainte.

## Textul din luptă
- **Damage:** motorul scrie „Delivered … damage” doar în singleplayer (`mbAgent::updateBlow`, `0x1400457a5`). Acum serverul de luptă trimite numărul (`coop_btl_tell_blow`, mesajul 145, tipul 15).
- **Rândul cu iconița armei** vine din `mbAgent::die` și ascultă de `iMultiplayerKills` din `[Messages]`; lansatorul îl pune pe 0.
- **Căderile** au textele și culorile din Native. Apar și în arenă.
- Fereastra de mesaje nu mai e închisă în luptă, deci se văd și ordinele și „no more arrows”.
- Traducerile sunt cele din `ui.csv` al jocului; la rusă, fără `ui.csv`, sunt scrise de noi.

## Veștile lumii
Codul Native rulează pe serverul campaniei și scria doar în fereastra lui. `tell_news` (`module_coop_life.py`) pune după fiecare dintre cele 12 rânduri un mesaj către toți jucătorii de pe hartă
(`coop_ev_s2c_chat`, tipul 11): război, pace, asediu, asediu ridicat, cetate cucerită, sat jefuit, lord învins, prins, eliberat (două rânduri), trecut la alt regat, câștigător de turnir.

## Ctrl+Space
De zece ori, ca în motor. Vezi `l11b-pauza.md`.

**Netezirea iconițelor la ×10:** iconița rămâne în urmă cu viteza × 0,1 s. La ×10, un grup de peste ~2 unități pe secundă trecea de pragul de teleportare (2 unități) și sărea:
la 20 de unități pe secundă, 10% din cadre stăteau pe loc și cel mai mare pas era de 9,7 ori cel normal. Pragul e acum 6 (`LIMIT` în `tools/map_smoothing.py`, octeții și suma clientului în `files.go`):
0% și 1,3 până la 38 de unități pe secundă. Măsurat pe procesor, cu codul din client, nu în joc. O teleportare sub 6 unități se vede ca o alunecare scurtă.

## Lipsește încă față de vanilla, și de ce
Niciunul nu e simplu și sigur fără probă în joc, deci nu au fost adăugate.
- **„Shot difficulty”:** motorul o calculează și o scrie numai în singleplayer; modulul nu primește numărul, iar o formulă a noastră ar arăta altceva.
- **„Delivered/Received couched lance damage”:** `ti_on_agent_hit` dă arma, nu și dacă lancea era fixată. Damage-ul în sine se vede, ca rând obișnuit.
- **Măiestria la arme:** crește pe serverul campaniei, după luptă, din damage-ul adunat (`coop_btl_practice`). În timpul luptei nu există un nivel nou de anunțat.
- **Scutul crăpat sau rupt:** ar cere `ti_on_shield_hit` pe toate scuturile. Nu știm dacă pornește înainte sau după ce scade scutul și nici pragul pentru „cracked”.

Cine e într-o luptă sau scenă nu primește veștile de pe hartă din acel timp.

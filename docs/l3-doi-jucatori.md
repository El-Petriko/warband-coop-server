# L3: doi jucători, partea fără joc

Data: 2026-12-26. Ramura `l3-identitate`. **Stare: codul și testele de logică sunt gata; nimic din L3 nu a rulat încă în joc.**
`tests/e2e_two.sh` e scris și **nerulat**.

## Ce s-a schimbat

### Adresa serverului
- Clientul citește `server_address` din `[Coop]`, `Modules/CoopCampaign/client/rgl_config.ini`, exact ce scrie `address_for_client()` din lansator.
- E folosită la trimiterea în luptă (`<adresă>:<port>`) și la întoarcerea pe hartă (`<adresă>:7240`). Dacă lipsește sau e goală: `127.0.0.1`, ca înainte.
- Prima conectare nu trece prin modul: o face `--address`, dat de lansator.

### Identitatea de test
- Codul e în `mod/module_system/module_coop_identity.py`. Se pornește doar cu `test_identity=1` la `[Coop]`, în configurația **serverului** (campanie și fiecare server de luptă).
- Când e pornită, jucătorul care vine de la `127.0.0.2` primește numărul fix `2000000002` în locul celui de cont. Toți ceilalți îl păstrează pe al lor.
- **De ce adresa și nu numele sau o setare a clientului:** clientul nu poate cere nimic. Adresa `127.0.0.2` o poate avea doar un program de pe calculatorul serverului,
  deci cineva din afară nu o poate folosi nici dacă setarea rămâne pornită din greșeală. În plus, serverul o știe din prima clipă, și pe hartă, și în luptă.
- Setarea se recitește la lume nouă, la încărcarea unei salvări și la pornirea luptei, deci o salvare făcută la probă nu o duce pe un server normal.
- Lansatorul rescrie configurațiile din șabloane, care nu conțin setarea: acolo rămâne oprită.
- Verificarea e pusă de compilator (`process_operations.py`) după fiecare `player_get_unique_id`, ca să nu poată fi uitat vreun loc.
- Efect secundar, doar cu setarea pornită: se folosește registrul de text `s67`, pe care îl folosesc și dialogurile („My Lord” / „My Lady”); textul acela poate ieși greșit.
- Variabila nouă e la sfârșitul listei; cele 1630 vechi își păstrează ordinea, deci salvările vechi rămân valabile.

### Al doilea client, fără a doua cheie serială
Nu există `pfx2`. Clientul 2 intră în **aceeași sesiune Wine și același prefix, `pfx1`**, deci cheia nu e nici copiată, nici citită de noi.
- `COOP_CLIENT=2 tools/client-test.sh start`, după clientul 1; se oprește înaintea lui (unealta refuză altă ordine, fiindcă sesiunea Wine e a clientului 1).
- Are ecranul lui `gamescope` și un „desktop” Wine propriu, ca fiecare click să ajungă la clientul potrivit (`COOP_DESKTOP` în `tools/inp.cs`).
- `tools/second_ip.c`, încărcat doar în clientul 2, face ca pachetele lui UDP spre 127.x.x.x să plece de la `127.0.0.2`.
- `tools/server-test.sh start --two` pornește identitatea de test; o pornire simplă o șterge din toate configurațiile.
- `coop_pids` caută acum după folderul de probă și numele cutiei (`COOP_ID`), nu doar după nume: două copii de probă nu își mai opresc una alteia procesele.
  Procesele pornite cu uneltele vechi nu sunt văzute de cele noi: opriți-le cu uneltele cu care au fost pornite.

## Verificat fără joc
- Modulul se compilează într-un folder temporar (`COOP_TEST_DIR`), cu `tools/build-mod.sh` neschimbat.
- `tests/run_all.sh --no-e2e` (opțiune nouă): cele 571 de teste vechi, 6 teste noi (`IdentityTests`), 2 pe modulul compilat (`tests/test_compiled.py`) și cele 11 ale lansatorului.
- Cinci defecte puse intenționat (fără verificarea adresei, fără setare, fără resetare, cont lipsă acceptat, fără adresa implicită) pică testele.
- Uneltele de client, sub Proton, cu **o fereastră de înlocuire** în locul jocului: două ferestre deodată într-un prefix temporar, adresele `127.0.0.1` și `127.0.0.2`
  văzute de un server mic, clickuri, taste și capturi separate, clientul 2 oprit și repornit fără să-l atingă pe primul.
- `e2e_two.sh`: sintaxa și citirea liniilor din jurnal, pe linii de forma celor adevărate.

## Proba în joc, pași exacți
Condiții: L2c a terminat, Steam e pornit, nu rulează niciun client sau server de probă. Din rădăcina copiei care conține această ramură:

1. `tools/build-mod.sh` (~1–2 minute; scrie în `~/Games/warband-omerf-test`). Trebuie să apară `BUILD_OK`.
2. `python3 tests/test_compiled.py`: confirmă că în copia de probă e modulul nou.
3. `bash tests/e2e_map.sh`: drumul cu un singur client trebuie să meargă ca înainte (s-au schimbat `box.sh`, `inside.sh`, `inp.cs`).
4. `bash tests/e2e_two.sh` (~5 minute, estimat). Trebuie să se termine cu `PASS`. La eșec: `logs/e2e_two-fail1.txt`, `-fail2.txt` și `logs/client2.log`.
5. Dacă trece, încă o dată, apoi `tests/run_all.sh` întreg.

### Dacă pică
| Ce se vede | Ce înseamnă | Ce urmează |
|---|---|---|
| clientul 2 nu deschide fereastra | jocul sau `steam.exe` din Proton refuză a doua pornire în aceeași sesiune | `COOP_CLIENT=2 tools/client-test.sh start debug`, apoi `logs/client2.log` |
| fereastra cu cheia serială la clientul 2 | nu ar trebui, prefixul e același | stop; e nevoie de El-Petriko |
| clientul 2 e la meniu, fără `KATILDI` și fără `cikariliyor` | motorul refuză al doilea client cu același cont, înainte de modul | varianta din plan: un client și un jucător simulat; proba cu doi oameni la final |
| `sebep=4` cu `--two` | serverul nu vede `127.0.0.2` | linia `[ip=…]` din jurnal; `logs/client2.log` pentru `LD_PRELOAD` |
| se mișcă personajul greșit | jocul citește tastele altfel decât fereastra de înlocuire | de verificat `COOP_DESKTOP` |

## Nedovedit
- Dacă motorul WSE2 acceptă doi clienți cu același cont, chiar dacă modulul îi acceptă.
- Dacă jocul (și `steam.exe` din Proton) pornește de două ori în aceeași sesiune Wine și primește clickuri în al doilea desktop.
- Dacă `str_store_player_ip` mai întoarce adresa la **ieșirea** jucătorului. Dacă nu, plecarea clientului 2 spre luptă ar fi tratată ca o ieșire obișnuită; de urmărit la L5.
- Dacă memoria (13 GB, din care jocul ia partea lui) ajunge pentru doi clienți și trei servere.
- `server_address` cu o adresă adevărată, alta decât 127.0.0.1: se vede abia la L7.

## Pentru sesiunea principală
- `launcher/coop:244` și `docs/l4-lansator.md` spun încă „modulul nu o citește”: de corectat la unire (nu am atins `launcher/`).
- Porniți `tests/run_all.sh` în prim-plan, nu cu `&`: altfel bash ignoră SIGINT și pică un test al lansatorului (văzut o dată; în prim-plan trec toate).
- `tests/run_all.sh` ia singur orice `e2e_*.sh`, deci după unire va rula și `e2e_two.sh`.
- Adresa `127.0.0.1:7240` fix, mai apare doar în `mod/tools/pack_step1_client.py`, unealta veche a autorului, nefolosită.

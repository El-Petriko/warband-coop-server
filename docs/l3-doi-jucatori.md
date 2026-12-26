# L3: doi jucători

Data: 2026-12-26. Ramura `l3-identitate`. **Stare: gata. `tests/e2e_two.sh` a trecut în joc de două ori la rând (~4,5 minute fiecare).**

## Aflat în joc
- **Motorul acceptă doi clienți pe același cont**, pe `127.0.0.1`. Refuză altceva, cu mesaj pe ecranul clientului și nimic în jurnalul serverului:
  - `Your profile name is used by another player.`: două profiluri cu același nume. De aceea clientul 2 are profilul `CoopTest2`. **Valabil și pentru oameni: prietenul trebuie să aibă alt nume de profil.**
  - `Incorrect authorization key.`: un client cu adresa falsă `127.0.0.2`. Prima variantă a identității de test (după adresă) a căzut aici și a fost înlocuită.
- Un client normal, venit de la adresa de rețea a calculatorului (192.168.x.x), intră: prima conectare prin altă adresă decât `127.0.0.1` merge. De la alt calculator e neîncercat.
- Jocul pornește o singură dată pe sesiune Wine (caută numele „WSE2 Mutex”). Clientul 2 e o copie a executabilului de probă, cu un octet schimbat în acel nume.
- `server_add_message_to_log` nu se vede în jurnalul campaniei; `script_coop_server_log` da.
- `sStoragePath` din WSE2 nu mută fișierul de profil.

## Ce s-a schimbat

### Adresa serverului
- Clientul citește `server_address` din `[Coop]`, `Modules/CoopCampaign/client/rgl_config.ini`, exact ce scrie `address_for_client()` din lansator.
- E folosită la trimiterea în luptă (`<adresă>:<port>`) și la întoarcerea pe hartă (`<adresă>:7240`). Dacă lipsește sau e goală: `127.0.0.1`, ca înainte.
- Prima conectare nu trece prin modul: o face `--address`, dat de lansator.

### Identitatea de test
- Codul e în `mod/module_system/module_coop_identity.py`. Se pornește doar cu `test_identity=1` la `[Coop]`, în configurația **serverului** (campanie și fiecare server de luptă).
- Când e pornită, jucătorul care vine de la `127.0.0.1` **și** are numele de profil `CoopTest2` primește numărul fix `2000000002` în locul celui de cont. Ceilalți îl păstrează pe al lor.
- Adresa `127.0.0.1` o are doar un program de pe calculatorul serverului, deci cineva din afară nu o poate folosi nici dacă setarea rămâne pornită din greșeală. Numele singur nu dă nimic.
- Cât e pornită, modulul nu mai redenumește jucătorii după personaj (`coop_player_named`): motorul ține un singur nume pe cont, deci al doilea ar apărea cu numele primului.
- Setarea se recitește la lume nouă, la încărcarea unei salvări și la pornirea luptei, deci o salvare făcută la probă nu o duce pe un server normal.
- Lansatorul rescrie configurațiile din șabloane, care nu conțin setarea: acolo rămâne oprită.
- Verificarea e pusă de compilator (`process_operations.py`) după fiecare `player_get_unique_id`, ca să nu poată fi uitat vreun loc.
- Efect secundar, doar cu setarea pornită: se folosește registrul de text `s67`, pe care îl folosesc și dialogurile („My Lord” / „My Lady”); textul acela poate ieși greșit.
- Variabila nouă e la sfârșitul listei; cele 1630 vechi își păstrează ordinea, deci salvările vechi rămân valabile.

### Al doilea client, fără a doua cheie serială
Nu există `pfx2`. Clientul 2 intră în **aceeași sesiune Wine și același prefix, `pfx1`**, deci cheia nu e nici copiată, nici citită de noi.
- `COOP_CLIENT=2 tools/client-test.sh start`, după clientul 1; se oprește înaintea lui (unealta refuză altă ordine, fiindcă sesiunea Wine e a clientului 1).
- Are ecranul lui `gamescope` și un „desktop” Wine propriu, ca fiecare click să ajungă la clientul potrivit (`COOP_DESKTOP` în `tools/inp.cs`).
- La fiecare pornire, unealta pune în `pfx1` fișierul de profil al clientului respectiv (`client-profiles/1.dat` și `2.dat` în folderul de probă); jocul îl citește doar la pornire.
- `tools/server-test.sh start --two` pornește identitatea de test; o pornire simplă o șterge din toate configurațiile.
- `coop_pids` caută acum după folderul de probă și numele cutiei (`COOP_ID`), nu doar după nume: două copii de probă nu își mai opresc una alteia procesele.
  Procesele pornite cu uneltele vechi nu sunt văzute de cele noi: opriți-le cu uneltele cu care au fost pornite.

## Dovedit în joc
- `tests/e2e_map.sh`: trece, pe lumea a doua. Pe prima au atacat tâlharii, iar reluarea automată a mers (prima ei folosire).
- `tests/e2e_two.sh`, două treceri la rând: doi clienți deodată, două personaje, trupele #240 și #241; se mișcă doar cel comandat; al doilea iese și revine la trupa lui, primul rămâne conectat.
- Același test, pe un server pornit normal: al doilea client e dat afară cu `sebep=4` (cont dublu). Deci identitatea de test e oprită implicit.

## Verificat fără joc
- `tests/run_all.sh --no-e2e` iese cu 0: cele 571 de teste vechi, 7 noi (`IdentityTests`), 2 pe modulul compilat (`tests/test_compiled.py`), 11 ale lansatorului.
- Înainte de proba în joc, cinci defecte puse intenționat în prima variantă au picat testele; pe varianta după nume nu am repetat proba.

## Cum se rulează
`tools/build-mod.sh`, apoi `bash tests/e2e_two.sh`, cu Steam pornit. La eșec: `logs/e2e_two-fail1.*`, `-fail2.*` și `logs/client2.log`.

## Nedovedit
- Doi jucători în aceeași luptă și identitatea de test pe serverul de luptă (L5). De urmărit: serverul mai știe numele și adresa clientului când acesta **iese** spre luptă?
- În luptă, `coop_btl_players_named` încă leagă numele de cont, deci cu identitatea de test al doilea poate apărea cu numele primului. Doar afișare, din cod.
- `server_address` folosit de modul la plecarea în luptă și la întoarcere, cu altă adresă decât `127.0.0.1`: doar teste de logică.
- Conectarea de la alt calculator, cu alt cont: abia la L7.

## Pentru sesiunea principală
- La unire: opriți întâi ce a fost pornit cu uneltele vechi; `coop_pids` caută acum după `COOP_ID`.
- Pentru ghid (L7): cei doi jucători au nevoie de nume de profil diferite, altfel al doilea e refuzat de motor.
- `launcher/coop:244` și `docs/l4-lansator.md` spun încă „modulul nu o citește”: de corectat la unire (nu am atins `launcher/`).
- Porniți `tests/run_all.sh` în prim-plan, nu cu `&`: altfel bash ignoră SIGINT și pică un test al lansatorului (văzut o dată; în prim-plan trec toate).
- `tests/run_all.sh` ia singur orice `e2e_*.sh`, deci după unire va rula și `e2e_two.sh`.
- Adresa `127.0.0.1:7240` fix, mai apare doar în `mod/tools/pack_step1_client.py`, unealta veche a autorului, nefolosită.

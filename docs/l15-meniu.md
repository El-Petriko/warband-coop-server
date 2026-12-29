# L15: meniul din terminal

**Ferestrele, aspectul, numele ecranelor și limba sunt schimbate din L25: `docs/l25-meniu.md`.** Aici rămân regulile din spatele lor.

Comanda `warband-coop` (legătură în `~/.local/bin`, pusă de `instaleaza`) sau `coop` fără argumente, într-un terminal. Codul: `launcher/menu.py`; comenzile de dinainte merg la fel. **Neîncercat în joc.**

## Ecranele
Titlul: `WARBAND COOP · Beta 1.1 (2026.12.28-4e989750)`: `VERSION_NAME` din `menu.py` și numărul pachetului din fișierul `VERSIUNE` („din sursă” când lipsește).
- **Lumea oprită** (`<lumea> · ziua N · oprită`): Joacă, Joc nou, Încarcă un joc (cu „Salvări mai vechi”), Intră la un prieten, Personaje, Setări și unelte.
  Dacă ultima dată ai intrat la un prieten, cursorul pornește pe rândul lui; în listă, ultimul prieten e primul.
- **Lumea pornită** (`Lumea e pornită · jocul tău e închis · în joc: ...`): Intră în joc (mereu primul), Salvează acum, Salvează și oprește lumea, Personaje, Setări și unelte.
- **La un prieten:** Intră în joc, Închide jocul, Setări și unelte.
- **Setări și unelte:** Setări, regulile lumii, cine e în joc, salvări mai vechi, verificări, conexiune, pachet, actualizare, jurnale, ghid, oprirea forțată.
- `q` pe primul ecran iese din meniu; lumea merge mai departe.

## Jocul deschis sau închis
`start.exe` și `steam.exe` rămân vii după ce jocul s-a închis, deci nu se urmăresc ele. `game_pids` (în `coop`) ia procesele sesiunii a căror linie de comandă
începe cu calea `..._coop5.exe` (`Z:\...` sau `/...`). Până apare, jocul e socotit deschis cel mult `GAME_WAIT` (90 s). Când dispare, se închid procesele sesiunii din
`pfx-client`; dacă nu a apărut deloc, nu se închide nimic până la următoarea deschidere. Invitatul nu are supraveghetor: resturile le curăță meniul sau următorul `coop join`.
Repornirea după cădere rămâne legată de căderea serverului campaniei; închiderea jocului nu repornește nimic.

## Bara de progres
`progress` în `coop`: la copierea jocului, compilare, copierea modulului, prefixurile Proton și pornirea serverelor. În terminal se redesenează pe loc; în `host.log` sunt rânduri.

## Cum merge
- **Lumea nu depinde de meniu.** „Joacă” pornește un `coop host` obișnuit în fundal, cu mesajele în `logs/host.log`.
- **Lumi:** la prima lume în plus, cea de până acum se copiază în `worlds/Lumea principală`. Folderul `Savegames` din prefix devine o legătură spre lumea aleasă;
  copiile și `rules.json` stau lângă ea. Schimbarea lumii e o singură înlocuire de legătură. Fișierele de la început rămân (`Savegames.vechi-*`, `backups`).
- **Ștergerea unei lumi** o mută în `worlds-scoase/`; dacă e cea aleasă, întâi alegi alta, iar singura lume nu se șterge. „Lumi șterse” (în „Încarcă un joc”, doar când există)
  o aduce înapoi sau o șterge definitiv (`erase`: doar ce stă direct în folderul acela, fără legături simbolice). Totul doar cu lumea oprită.
- **Personaje:** `slot_party_coop_owner_uid` spune al cui e un personaj. Unul pus deoparte ține `coop_uid_parked` + numărul jucătorului, deci nu intră nimeni cu el,
  iar lumea îl vede ca pe un jucător plecat. Meniul scrie în consola campaniei `wchars` (lista), `wchar<nr>` (joacă cu el), `wnew<nr>` (pune-l deoparte) și citește
  răspunsul din jurnal (`coop_char_list`, `coop_char_use` în `module_coop_profiles.py`). Refuză cât jucătorul e în joc sau într-o luptă. După schimbare, lumea se salvează.
- **Redeschiderea jocului:** meniul creează fișierul `open-game`; gazda îl vede și pornește clientul, pe care îl supraveghează ca pe primul.

- **Cine e în joc:** comanda `wwho` (`coop_who`). Gazda o trimite când apare în jurnal o intrare sau o ieșire și ține răspunsul în `state.json`; meniul învață de aici
  și numele jucătorilor (`menu.json`).
- **Oprirea automată** (implicit oprită): jocul gazdei e închis și timp de un minut nu e nimeni pe hartă și niciun personaj în luptă. Salvează; dacă salvarea nu reușește, nu oprește.
- **Puncte de revenire:** `puncte/` în folderul lumii; lansatorul nu le șterge singur. Se redenumesc și se șterg din meniu. Copiile automate: ultimele 5 și ultima din fiecare dintre ultimele 7 zile jucate;
  se pot șterge și cu mâna din meniu, mai puțin copia salvării de acum. `pusa-deoparte-*.sav` apar în aceeași listă. Ștergerea și redenumirea merg doar cu lumea oprită și iau și `.json`-ul.
- **Detaliile unei salvări:** ziua se citește din antetul `.sav` (după trei numere și două texte: un număr, apoi orele de campanie). Personajele le scrie lansatorul,
  după fiecare copie, într-un `.json` cu același nume (`describe_save`, din răspunsul la `wchars`). Fără el salvarea e la fel de bună; fișierul merge cu copia, punctul sau exportul.
- **Setările** stau în `~/.config/warband-coop.ini`: `[client]` `vsync`, `fps`, `mangohud`; `[host]` `save_minutes`, `notify`, `autostop`.
- **Pachetul pentru prieten** e folderul `program/` împachetat din nou, fără proprietar. La actualizare se acceptă doar un pachet întreg și se face întâi un punct de revenire.

## Limite
- Un jucător apare ca „jucătorul 2” până când meniul îl vede o dată în joc: numele profilului nu e în salvare.
- Pachetele nu sunt semnate: se actualizează doar din fișiere primite de la cineva de încredere.
- Timpul jucat se numără doar la gazdă, cu precizie de un minut.
- Un personaj pus deoparte ocupă un loc din 16; „Șterge personajul” îl eliberează (`coop_char_delete` / `coop_char_wipe`, comanda `wdel<k>`,
  redenumirea e `wname<k> <nume>`). Experiența nu se poate lua înapoi din modul: la intrare se preferă un loc fără experiență, deci nivelul
  vechi se moștenește abia când nu mai e niciunul. Prietenul conectat mai vede notițele celui șters până la următoarea intrare.
- Prietenul nu își schimbă singur personajul; o face gazda.
- Fișierul de ajutor ascunde numele de utilizator și adresele, dar numele din joc rămân.

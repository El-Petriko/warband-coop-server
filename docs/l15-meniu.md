# L15: meniul din terminal

Comanda `warband-coop` (legătură în `~/.local/bin`, pusă de `instaleaza`) sau `coop` fără argumente, într-un terminal. Codul: `launcher/menu.py`; comenzile de dinainte merg la fel. **Neîncercat în joc.**

## Cum merge
- **Lumea nu depinde de meniu.** „Joacă” pornește un `coop host` obișnuit în fundal, cu mesajele în `logs/host.log`.
- **Lumi:** la prima lume în plus, cea de până acum se copiază în `worlds/Lumea principală`. Folderul `Savegames` din prefix devine o legătură spre lumea aleasă;
  copiile și `rules.json` stau lângă ea. Schimbarea lumii e o singură înlocuire de legătură. Fișierele de la început rămân (`Savegames.vechi-*`, `backups`).
- **Personaje:** `slot_party_coop_owner_uid` spune al cui e un personaj. Unul pus deoparte ține `coop_uid_parked` + numărul jucătorului, deci nu intră nimeni cu el,
  iar lumea îl vede ca pe un jucător plecat. Meniul scrie în consola campaniei `wchars` (lista), `wchar<nr>` (joacă cu el), `wnew<nr>` (pune-l deoparte) și citește
  răspunsul din jurnal (`coop_char_list`, `coop_char_use` în `module_coop_profiles.py`). Refuză cât jucătorul e în joc sau într-o luptă. După schimbare, lumea se salvează.
- **Redeschiderea jocului:** meniul creează fișierul `open-game`; gazda îl vede și pornește clientul, pe care îl supraveghează ca pe primul.

- **Cine e în joc:** comanda `wwho` (`coop_who`). Gazda o trimite când apare în jurnal o intrare sau o ieșire și ține răspunsul în `state.json`; meniul învață de aici
  și numele jucătorilor (`menu.json`).
- **Oprirea automată** (implicit oprită): jocul gazdei e închis și timp de un minut nu e nimeni pe hartă și niciun personaj în luptă. Salvează; dacă salvarea nu reușește, nu oprește.
- **Puncte de revenire:** `puncte/` în folderul lumii; lansatorul nu le șterge. Copiile automate: ultimele 5 și ultima din fiecare dintre ultimele 7 zile jucate.
- **Detaliile unei salvări:** ziua se citește din antetul `.sav` (după trei numere și două texte: un număr, apoi orele de campanie). Personajele le scrie lansatorul,
  după fiecare copie, într-un `.json` cu același nume (`describe_save`, din răspunsul la `wchars`). Fără el salvarea e la fel de bună; fișierul merge cu copia, punctul sau exportul.
- **Setările** stau în `~/.config/warband-coop.ini`: `[client]` `vsync`, `fps`, `mangohud`; `[host]` `save_minutes`, `notify`, `autostop`.
- **Pachetul pentru prieten** e folderul `program/` împachetat din nou, fără proprietar. La actualizare se acceptă doar un pachet întreg și se face întâi un punct de revenire.

## Limite
- Un jucător apare ca „jucătorul 2” până când meniul îl vede o dată în joc: numele profilului nu e în salvare.
- Pachetele nu sunt semnate: se actualizează doar din fișiere primite de la cineva de încredere.
- Timpul jucat se numără doar la gazdă, cu precizie de un minut.
- Un personaj pus deoparte ocupă un loc din 16 și nu se poate șterge.
- Prietenul nu își schimbă singur personajul; o face gazda.
- Fișierul de ajutor ascunde numele de utilizator și adresele, dar numele din joc rămân.

# L15: meniul din terminal

`coop` fără argumente, într-un terminal. Codul: `launcher/menu.py`; comenzile de dinainte merg la fel. **Neîncercat în joc.**

## Cum merge
- **Lumea nu depinde de meniu.** „Joacă” pornește un `coop host` obișnuit în fundal, cu mesajele în `logs/host.log`.
- **Lumi:** la prima lume în plus, cea de până acum se copiază în `worlds/Lumea principală`. Folderul `Savegames` din prefix devine o legătură spre lumea aleasă;
  copiile și `rules.json` stau lângă ea. Schimbarea lumii e o singură înlocuire de legătură. Fișierele de la început rămân (`Savegames.vechi-*`, `backups`).
- **Personaje:** `slot_party_coop_owner_uid` spune al cui e un personaj. Unul pus deoparte ține `coop_uid_parked` + numărul jucătorului, deci nu intră nimeni cu el,
  iar lumea îl vede ca pe un jucător plecat. Meniul scrie în consola campaniei `wchars` (lista), `wchar<nr>` (joacă cu el), `wnew<nr>` (pune-l deoparte) și citește
  răspunsul din jurnal (`coop_char_list`, `coop_char_use` în `module_coop_profiles.py`). Refuză cât jucătorul e în joc sau într-o luptă. După schimbare, lumea se salvează.
- **Redeschiderea jocului:** meniul creează fișierul `open-game`; gazda îl vede și pornește clientul, pe care îl supraveghează ca pe primul.

## Limite
- Jucătorii apar ca „jucătorul 1, 2”: numele profilului nu e în salvare.
- Un personaj pus deoparte ocupă un loc din 16 și nu se poate șterge.
- Prietenul nu își schimbă singur personajul; o face gazda.
- Fișierul de ajutor ascunde numele de utilizator și adresele, dar numele din joc rămân.

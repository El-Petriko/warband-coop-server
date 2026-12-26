# L10f: a treia probă pe hartă și ce urmează

Scris 2026-12-26, din jocul de la 19:08–19:15, cu pachetul `c34f979a`. El-Petriko: „e mai bine acum”. Mai cere patru lucruri.

## 1. Ostilii care nu atacă după captivitate: cauza e dovedită
- Eliberat la 19:10:56. Ostilii aflați lângă el au `sebep=4` (jucător protejat) până la 19:11:00, iar la 19:11:42 au `sebep=0`; la 19:11:44 îl atacă dezertorii.
  Se potrivește cu `coop_menu_capture_grace_ms` = 45000: 45 s în care niciun grup nu îl vede (`cf_coop_def_prey`).
- Nu contează dacă grupul e vechi sau nou: #328 era lângă el la eliberare (19:10:59) și l-a atacat după expirare (19:11:53, prins la 19:11:57).
- În jocul original (`module_game_menus.py:12211`): doar grupurile aflate la sub 8 unități îl ignoră, 12 ore (~48 s); înainte fusese 2 unități și 4 ore (~16 s). Celelalte îl atacă.
- Decizia sesiunii principale: 15 s, ca după luptă, pentru toți. Se reglează după gustul lui El-Petriko.

## 2. Distanța la care intră în luptă
- La acest joc: 27 cm (contactul motorului) și 33 cm (urmăritor, prag 40). El-Petriko vrea mai aproape.
- Sub ~28 cm nu se poate din modul: acolo se ating în motorul serverului. Pe ecran se adaugă netezirea: iconița ostilului e cu T = 0,1 s în urmă, a jucătorului cu 0,06 s.

## 3. Space să oprească toată lumea
- Azi oprește doar grupul jucătorului. Decizia sesiunii principale: lumea stă când toți jucătorii aflați pe hartă au cerut pauză; singur, stă imediat.

## 4. Performanța
- El-Petriko simte că se poate mai bine; nu a spus unde. De studiat, cu măsurători.
- Știm: tur de server de cel mult 6 ms, dar fiecare salvare îl oprește 140–230 ms. La 19:15:08–19:15:16 au fost trei salvări în 8 secunde. Clientul crește cu ~50 MB la fiecare luptă.
  Placa folosită e RTX 3050 Laptop; limita e 90 de cadre pe secundă, cu VSync.

## Rămase de dinainte
- Ciocnirea din mers, clicul pe prietenul cu care mergi și salvarea care așteaptă să stai pe loc citesc tot ordinul, nu clicul (`l10d-intalniri.md`). Neaprobate încă.
- Umbre fixe: `bMapSunMoves=false`; de văzut noaptea.

## Copii în lucru
- E: `~/Projects/warband-coop-wt/l9-scene`, ramura `l10-aggro`: punctele 1–3, document `docs/l10g-pauza-aggro.md`.
- F: `~/Projects/warband-coop-wt/l9-harta`, ramura `l10-performanta`: punctul 4, doar studiu, document `docs/l10h-performanta.md`.

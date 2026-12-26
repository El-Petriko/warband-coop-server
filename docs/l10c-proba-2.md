# L10c: ce a ieșit la a doua probă pe hartă

Scris 2026-12-26, din jocul de la 18:19–18:30, cu pachetul `65f777b0`. Jurnalul serverului scrie numele fără `_` (`HARITA ETKILESIM`, `INTALNIRE OPRITA`).
El-Petriko: mersul e în sfârșit lin. Despre umbre nu a spus nimic încă.

| # | Ce vede | Ce știm | Ce nu știm |
|---|---|---|---|
| 1 | Camera se recentrează singură pe grupul lui, și ca prizonier | Din cod: la primirea datelor trupei, clientul cheamă `set_camera_follow_party` (`module_coop_scripts.py:1363`). Clientul cere datele odată cu ora, la ~1,3 s (`script_coop_clock_recv`) | Dacă răspunsul vine la fiecare cerere sau doar la o schimbare |
| 2 | Grupul răspunde greu la schimbări rapide de direcție | Poziția vine de la server la 33–50 ms (dedus), iar netezirea adaugă ~89 ms (simulat) | Timpul real de la clic la prima mișcare |
| 3 | Unii ostili nu îl atacă, deși trece pe lângă ei | Nimic dovedit. De verificat: decizia motorului după puterea trupelor, pauzele de 3, 8 și 15 s, `script_coop_ignores`, `script_cf_coop_def_prey` | Cauza |
| 4 | A doua discuție cu același grup nu se deschide; rămâne pe loc | Din cod: după orice discuție urmează 3 s în care contactul e refuzat (`coop_map_interact_cd_ms`), iar la despărțire grupul jucătorului primește `ai_bhvr_hold` (`nr_encounter_unlock`) | Dacă și `coop_map_bump` (cere depărtare de 2,5 unități) îl blochează |
| 5 | Inamicii deschid dialogul de la distanță | Măsurat: Deserters 99 cm, Sea Raiders 140 cm, amândoi pe calea „grupul vine după jucător” (prag sub 200 cm). Contactele motorului: 28–29 cm | Cât adaugă netezirea; estimat 10–20 cm |

- Toate cele 7 întâlniri au `tik=-1`, deși au fost clicuri: urmărirea clicului pe grup (`coop_meet_watch`) nu a prins nimic și nu există niciun rând `INTALNIRE OPRITA`. De aflat de ce.
- Ceasul: 145 de salturi, 132 de ~32450 (1,3 s), aproape toate la 18:22–18:25, cât jucătorul era în Sargoth: acolo ceasul clientului stă. Pe hartă, la 18:26:37–18:27:55,
  cea mai mare diferență a fost 4008, apoi 1573, fără salturi.

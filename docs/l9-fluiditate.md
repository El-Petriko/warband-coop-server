# L9: fluiditatea, după primul joc adevărat

Observațiile lui El-Petriko din 2026-12-26, 16:19–16:24, singur, ca gazdă, pachetul `c82dec20`. Nimic de aici nu e încă reparat.

## Ce a văzut

1. **Harta:** personajul merge constant dintr-un punct în altul, dar cu microlag, „ca și când între frame-uri nu se face interpolare”.
2. **Arenă și oraș:** intră normal, dar NPC-urile se mișcă încet, ca încetinite. Jucătorul pare normal. Nu știe dacă așa trebuie să fie.
3. **Intrarea într-o scenă:** apare o clipă meniul multiplayer de ales serverul, apoi ecranul de încărcare. E acceptabil; de îmbunătățit doar dacă se poate cu schimbări mici.

## Măsurat în sesiunea aceea

- Clientul a desenat 25549 de cadre în ~286 s, deci ~89 pe secundă în medie. Lipsa cadrelor nu explică microlagul; media nu arată însă cadrele inegale.
- Limita clientului e 90 de cadre (`iMaxFrameRate=90`), ecranul are 60 Hz, `bForceVSync=false`, iar DXVK a prezentat cu `IMMEDIATE`.
- Rețeaua: ping 1–2 ms. Serverul de campanie: 4 pauze de 159–169 ms, toate la salvare (`kayit=1`).
- Serverele au `iMaxFrameRate=60`; `battle_0.txt` are `set_combat_speed 2`.
- Intrarea în arenă (tur=4): cerere 16:22:15, serverul de luptă gata 16:22:19 (4685 ms), clientul începe harta 16:22:21. În oraș (tur=1): 4058 ms, apoi ~2 s.
  Deci două treimi din așteptare sunt pregătirea serverului, înainte ca jocul să schimbe conexiunea.

## Ipoteze, neverificate

- **1a.** 90 de cadre pe un ecran de 60 Hz, fără sincronizare, dau mișcare inegală. Cel mai ieftin de încercat: limita la 60 sau VSync, doar din configurație.
- **1b.** Poziția partidelor vine de la server în pași, iar clientul nu o netezește. De măsurat: cât de des se schimbă poziția la client față de cadre.
- **2a.** NPC-urile din oraș merg la pas și în jocul original, iar în arenă viteza depinde de trupă. De comparat întâi cu Warband-ul normal, în aceeași scenă.
- **2b.** Serverul de luptă rulează sub 60 de tururi pe secundă sau timpul misiunii curge mai încet. De măsurat: timp de misiune față de timp real.
- **2c.** Viteza ori animația NPC-urilor e setată greșit de modul (limită de viteză, mers în loc de alergare).
- **3a.** Pregătirea de ~4–4,7 s are așteptări fixe care se pot scurta. **3b.** Meniul de servere se poate acoperi cu un ecran neutru.

## Din videoul lui El-Petriko, 2026-12-26, 16:50–16:55 (pachetul `2b3b737b`)

Videoul e la 60 Hz și pierde cam o treime din cadre; mișcarea a fost măsurată din deplasarea imaginii între cadre.

- **Harta, 90 de cadre pe 60 Hz: confirmat (1a).** Pașii camerei se repetă 1, 3, 2, 3. O simulare cu 90 de cadre se abate cu 4–7% de la măsurat, una cu 60 cu 11–15%.
  Pe ecran, camera înaintează când cu un cadru de joc, când cu două. Ecranul nu are rată variabilă.
- **Harta, a doua cauză:** pe ultima porțiune (secundele 304–306) rămâne o eroare de 30%, cu salturi la ~19 pe secundă. Se potrivește cu poziția primită de 20–30 de ori
  pe secundă (`l9a-harta.md`), dar nu e dovedit că ea e de vină.
- **Schimbat, de încercat:** `bForceVSync=true` în `pfx-client/.../Mount&Blade Warband WSE2/rgl_config.ini`, copia veche lângă el (`.inainte-vsync`).
  E doar la gazda asta, nu și în pachet. După următorul joc, `logs/client.log` ar trebui să arate `FIFO` în loc de `IMMEDIATE`.
  Netezirea din executabil se decide abia după proba asta.
- **NPC-urile nu sunt încetinite (2b infirmat):** 5032 ms de misiune la 5034 ms reali, în arenă și în luptă. El-Petriko: încetineala venea de la lance; cu sabia e bine.
- **Lupta, 2–3 cadre greoaie, rar:** cât timp jucătorul lupta, videoul nu are cadre înghețate, deci desenarea nu s-a oprit. Bănuială: serverul corectează poziția jucătorului. Nemăsurat.
- **Încărcarea arenei din timp nu a mers:** pregătirea a durat 4619 ms. `campaign_warm` (`battle_ipc.lua`) cere 4 servere libere, iar meniul orașului ocupase deja unul
  cu străzile; cererea pentru arenă nu se reia. În plus, străzile au început să se încarce la 7 s după cerere, deci și cu 4 libere câștigul cere mai mult timp în meniu.
  Lupta cu țăranii: 5118 ms, fără încărcare din timp.

## Al doilea video, 2026-12-26, 17:02–17:04

- **VSync pornise:** ultima linie din `logs/client.log` e `Changing present mode: VK_PRESENT_MODE_FIFO_KHR` (o notă anterioară de aici spunea greșit că nu).
  În video, în mișcare constantă (secunda 79), pașii camerei sunt proporționali cu timpul: 2,0 la 17 ms, 4,1 la 33 ms. Deci 1a e rezolvată.
- **Microlagul a rămas, deci a doua cauză contează:** în majoritatea ferestrelor măsurate din urmărire, vârful e la 19–23 Hz, cel mai des ~19,5.
  Se potrivește cu poziția primită de 20–30 de ori pe secundă și nenetezită (`l9a-harta.md`). Dovada e indirectă. Reparația: netezirea din executabil.
- **Nu îi putea ajunge pe țărani:** nu e viteza, ci pauza de după prizonierat. Eliberat la 17:03:50, `coop_menu_capture_grace_ms = 45000` (`module_coop_constants.py:807`)
  blochează întâlnirile până la 17:04:35. Contactul cu grupul 611 a fost anulat la 17:04:15, iar până la 17:04:29 s-au mai adunat câteva anulări (contorul: 8, apoi 13).
  Verificarea e în `module_coop_scripts.py:1766` și `:10503`. La fiecare anulare grupurile sunt despărțite, deci țăranii pleacă mai departe.
- Primele ~52 s din video sunt din prizonierat: iconița urmărită e a țăranilor.

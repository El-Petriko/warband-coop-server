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

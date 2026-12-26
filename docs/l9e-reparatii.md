# L9e: trei reparații după jocul din 2026-12-26

Stare 2026-12-26: toate trei reparate, cu teste. Nimic încercat în joc.

## 1. VSync: jocul desena 90 de cadre pe un ecran de 60 Hz

- **Schimbat:** `start_client` din `launcher/coop` pune `DXVK_CONFIG="d3d9.presentInterval = 1"`, doar pentru client. Ce era deja în `DXVK_CONFIG` rămâne;
  dacă jucătorul și-a ales singur `presentInterval`, alegerea lui câștigă.
- **Cine pune `customVendorId`:** chiar executabilul WSE2, la pornire. Citit din codul lui: dacă `DXVK_CONFIG` există, scrie „valoarea veche; opțiunea lui”. Nu se suprascriu.
- **Oprire:** în `~/.config/warband-coop.ini`, secțiunea `[client]`, `vsync = nu`.
- **Corectură la `l9-fluiditate.md`:** în al doilea video VSync a pornit totuși. Ultima linie din `logs/client.log`, scrisă la 17:02:52 (9 s după pornire), este
  `Presenter: Changing present mode: VK_PRESENT_MODE_FIFO_KHR`; pornirile de dinainte de `bForceVSync=true` nu o au. Începutul cu `IMMEDIATE` pare să fie doar al ferestrei
  de încărcare. Deci al doilea video poate spune ceva despre 1a. Setarea aceea e însă doar în profilul gazdei; lansatorul o dă acum oricui.
- **Confirmă:** în `logs/client.log`, `Effective configuration` are și `d3d9.presentInterval = 1`, lângă `d3d9.customVendorId = 1002`, iar `Present mode` e `FIFO`.

## 2. Întâlnirile după prizonierat

- **Serverul știe ținta:** comportamentul și obiectul AI ale partidei jucătorului, citite deja de `coop_rides_at` când hotărăște cine a atacat.
- **Schimbat:** cele două verificări trec printr-un singur loc, `cf_coop_may_meet` (`module_coop_menus.py`). Timp de 45 s după eliberare, doar grupul pe care jucătorul
  a dat clic deschide o întâlnire. Momentul se ține în `slot_party_coop_free_ms`, separat de pauza obișnuită.
- **Pauzele de după luptă și de după discuție** folosesc tot `slot_party_coop_interact_cd` și opresc pe toată lumea, ca înainte. Suprascriu pauza de prizonierat,
  dar protecția rămâne, fiind în alt câmp. Aceeași întâlnire nu se redeschide: pauza ține, iar după discuție partida stă pe loc până la un clic nou.
- **Neschimbat:** discuția cu celălalt jucător rămâne blocată în cele 45 s (`module_coop_peer.py` are verificarea lui).
- **Confirmă:** în `coop_campaign_server.log`, `HARITA_ETKILESIM: ... (sabitlendi)` la mai puțin de 45 s după `ESARET bitti`.

## 3. Arena încărcată din timp

- **Schimbat:** `campaign_warm` lasă libere 2 servere (`SPARE_SLOTS`), nu 3. Cu 4 servere: străzile pe unul, arena pe altul, două pentru jucători.
- Cu pragul vechi, meniul redeschis nu putea cere aceeași scenă de două ori. Acum scena cerută se notează imediat, deci nu se încarcă de două ori.
- **Întârzierea de 7 s, nereparată:** ~3 s sunt în motor (`l9b-scene.md`). A doua oară au fost 4 s (17:04:05 → 17:04:09), deci restul variază.
  Jurnalul serverului de scenă din prima sesiune e suprascris, așa că pentru cele 3–4 s în plus nu există dovezi.
- **Limită:** în joc, de la pagina turnirului la luptă au trecut ~3 s. Cine apasă atât de repede așteaptă ca înainte; câștigă cine stă câteva secunde în meniu.
- **Confirmă:** `SAHNE_ONCEDEN` de două ori în oraș (străzile, apoi arena la pagina turnirului), apoi `hazirlik` sub ~2000 ms la `SAVAS HAZIR`.

## Verificat

Modulul se compilează, `tests/run_all.sh --no-e2e` trece tot (2026-12-26), pe o copie de test separată. Jocul și serverele nu au fost pornite.

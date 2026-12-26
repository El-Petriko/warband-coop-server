# L11h: căderea ultimului jucător și încălzirea scenei

Stare 2026-12-26: cod și teste fără joc trecute, `BUILD_OK`. Nimic încercat în joc.

## B1. Lupta se încheia în clipa morții

**Cauza (din cod):** `coop_btl_check_end` (`~/Projects/warband-coop-wt/l9-harta/mod/module_system/module_coop_scripts.py`) rulează la 0,4 s.
Când nu mai e nimeni viu pe partea jucătorului și nu are rezerve, scrie rezultatul și trimite mesajul de întoarcere; clientul pleacă imediat.

**Lupta #11 nu dovedește asta.** La 21:24:58 jurnalul are `taraf0=1+0 oyuncu=0 sonucsuz=1`: un om încă viu și niciun jucător conectat,
iar jurnalul clientului (`~/Games/warband-coop/game/rgl_log.txt`) are în aceeași secundă `Exiting game`. Acolo jocul a fost închis; nu se vede o moarte.

**Schimbat:** `coop_btl_on_agent_killed` notează când și pe ce parte a căzut un om condus de jucător. Sfârșitul așteaptă
`coop_fall_view_ms` (4000) dacă partea celui căzut pierde, niciun jucător nu mai e viu și mai e cineva conectat.
Nu așteaptă: victoria asupra ultimului dușman, duelul câștigat, ieșirea sau deconectarea ultimului jucător.

**De încercat:** mori ultimul, pe jos și călare: ~4 s cu căderea, apoi ecranul de după luptă. Tab în cele 4 s: ieșire imediată, rezultat de înfrângere.

## B2. Scena pregătită din timp

**Ce arată datele** (vezi `l11c-ecran.md`): o scenă încălzită stă în picioare după 6–8 s, o luptă pornită direct după ~3,8 s.
**Cauza diferenței nu e dovedită:** serverul de scenă nu nota nimic la încălzire.

**Schimbat:**
- `battle_ipc.lua`: un server cerut de prea puțin timp (mai are de așteptat peste ~3,8 s din 8) e ales ultimul: lupta ia alt server liber, cu pornire directă.
  Dacă nu există altul, îl așteaptă ca până acum. Cum ceasul din Lua are secunde întregi, pragul real e la 5 s de la cerere.
- Jurnal nou în `coop_metrics_worker_*.log`: `[COOP-WARM] slot=… scene=… asked app_ms=…`, apoi `stands app_ms=… took=…`.

**Presupus:** 8000 ms pentru încălzire și 3800 ms pentru pornirea directă (`WARM_MS`, `DIRECT_MS`), din patru lupte.
Câștigul din L11a rămâne numai dacă jucătorul stă în dialog sau meniu cel puțin ~5 s.

**De încercat:** atac imediat din dialog (alt slot decât `SAHNE_ONCEDEN`, `hazirlik` ~3,5 s); atac după peste 5 s (același slot, `hazirlik` mic);
apoi `took=` din rândul `COOP-WARM`, pentru a potrivi constantele și a căuta cele ~4 s în plus.

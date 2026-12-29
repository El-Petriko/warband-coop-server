# L13: deciziile D1–D6, ca în vanilla

Aprobate de El-Petriko pe 2026-12-27 (raportul `l13-raport.md`). Neîncercat în joc.

| # | Regula | Unde |
|---|---|---|
| D1 | Lumea stă cât nimeni nu călărește, nu așteaptă și nu se odihnește | `coop_pause_tick`, `coop_pause_ask`, `coop_go_ask` (`module_coop_v49.py`) |
| D2 | Când cazi continui ca soldat; `soldier=2` = doar privești | `coop host --fallen soldat\|privesc` |
| D3 | Locurile de pe teren se împart după efectivele cu care au venit taberele | `coop_btl_side_share` (`module_coop_war.py`) |
| D4 | Damage și mărimea bătăliei, alese de gazdă | `coop host --damage`, `--battle-size`; păstrate în `rules.json` |
| D5 | Orele din săptămână în care jucătorul lipsește nu aduc nici venituri, nici cheltuieli | `coop_away_hour`, `coop_server_weekly_budget_tick` |
| D6 | Nivelul lumii = cel mai bun personaj dintre cei conectați | `$g_coop_level`, `coop_world_level` |

În plus, din raport: relația sau moralul în fereastra de dialog (V2, `coop_talk_info`) și odihna rapidă (V4).

## D1, cum merge
**Pauza și viteza în doi: valabil e `l17-timp.md`** (pauză comună; un clic o pornește).
- `$g_coop_paused`: 0 merge, 1 pauză cerută, 2 repede la cerere, 3 stă fiindcă nu se mișcă nimeni, 4 repede fiindcă toți se odihnesc sau sunt prizonieri. 3 și 4 nu scriu nimic pe ecran.
- **Clicul nu se vede pe server** cât lumea stă. Clientul trimite acțiunea 12 la clic, iar lumea merge o secundă (`coop_go_ms`); dacă jucătorul pornește, merge mai departe.
- **Secunda de după oprire** e voită: o întâlnire s-a deschis și după 800 ms de la contact. Costă ~0,3 ore de joc la fiecare oprire.
- Cât lumea stă, serverul rulează singur ticul meniurilor (250 ms) și pe cel care închide dialogurile uitate (2 s): amândouă atârnau de ora campaniei.
- Dacă nu e nimeni conectat, regula de dinainte rămâne.

## Limite
- Însoțești un lord și el se oprește: după o secundă stă și lumea, deci nu mai pleacă până nu apeși Space.
- D6: în joc experiența nu se poate lua înapoi. Scad doar cele trei locuri care citesc `$g_coop_level`: mărimea grupurilor lorzilor, limitele grupurilor noi, bandiții.
- D3: tabăra slabă are cel puțin o zecime din locuri, ca să nu lupte unul câte unul.
- Testele `e2e_*` pornesc jocul și nu au fost rulate; cele care stau pe loc și așteaptă ora campaniei trebuie să apese Space.

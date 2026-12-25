# L2: lupta de câmp și întoarcerea pe hartă

Data: 2026-12-25. **Stare: neterminată.** Pasul 1 din 6 e dovedit; pașii 2–5 nu au fost încercați, iar din pasul 6 e probată doar partea de server.
Oprit la limita de context a sesiunii, nu din cauza unui defect. `tests/e2e_battle.sh` nu există încă. `mod/` e neschimbat.

## Dovedit
- **Serverele de luptă lângă campanie:** `tools/server-test.sh battles`, după `start`. UDP 7241 și 7243 se deschid, iar în
  `game/WSE/CoopCampaign/coop_battle_ipc.db`, tabela `slots`, ambele sunt libere și încălzite (`state=0`, `idle=1`).
- **Salvarea și reîncărcarea, fără jucători:** `save` scrie `KAYIT: dunya kaydedildi` și `KAYIT ODA: verified`; după `stop` și `start --load-game`
  jurnalul arată `kayit yuklendi` și aceeași oră a campaniei (6h). Personajul, trupa și aurul nu au fost verificate.
- `stop` oprește și serverele de luptă; nu rămân procese sau porturi.
- `start --test-world` scrie `test_world=1` și `test_uids=all` în secțiunea `[Coop]` din `server_config.ini`; un `start` simplu le șterge.

## Cum se face lupta repetabilă (din cod, neîncercat în joc)
Modul are deja un meniu de test, oprit implicit, deci nu trebuie o setare nouă. Cu `--test-world`, clientul ar trebui să vadă în tabără „CHEAT MENU!”:
- „Troops and prisoners” → „Add 10 Swadian recruits”: până la 10 recruți, în limita trupei (`coop_server_test_action`, acțiunea 5);
- „Settlements, diplomacy and battles” → „Fight looters here”: naște un grup de tâlhari și cheamă `coop_server_battle_start` (acțiunea 18).
  Lupta trece apoi prin serverul de luptă, ca oricare alta; rezultatul nu e falsificat.

Modul de test se fixează la crearea lumii: `--test-world` la `--load-game` are efect doar dacă lumea a fost creată tot cu el.

## Semne de căutat în jurnale (din cod, nevăzute încă)
| Moment | Linia | Jurnal |
|---|---|---|
| luptă pornită | `SAVAS_BASLADI: id=#… slot=… port=…` | campanie |
| scena gata, clientul e trimis | `SAVAS_HAZIR: id=#…` | campanie |
| jucătorul apare în scenă | `T3 istemci_spawn: bid=#…` | serverul de luptă |
| lupta s-a terminat | `SAVAS_SONU: id=#… kazanan=… taraf0=… taraf1=…` | serverul de luptă |
| rezultat aplicat (de numărat: exact 1 per id) | `SAVAS_BITTI: id=#… kazanan_taraf=…` | campanie |
| luptă anulată (eșec) | `SAVAS_IPTAL` sau `SAVAS_BASLAMADI: … neden=…` | campanie |

Jurnalul scrie uneori spațiu în loc de `_` (văzut: `KAYIT ODA`, `save no`), deci căutați cu `SAVAS.BITTI`, nu cu `_` fix.

## Rămas
1. Client nou pe o lume `--test-world`: personaj (pașii din `tests/e2e_map.sh`), tabără, recruți, luptă.
2. Intrarea în scenă și finalul luptei. Clientul poate doar să stea sau să apese F1, F3 (atac); trupa poate duce lupta.
3. Ecranele de după luptă (prizonieri, pradă), apoi harta, cu același pid de client.
4. Dovada trupei și a aurului. Jurnalul campaniei nu scrie azi nici trupa, nici aurul. De văzut întâi fișierele de sesiune și de rezultat ale luptei
   din `game/WSE/CoopCampaign` (`p0_s*_t`, `_dead`, `_wnd`); dacă nu ajung, o linie în telemetrie, doar când `$g_coop_test_world_enabled` e 1.
5. Salvare, repornire, reintrare cu personajul real; apoi `tests/e2e_battle.sh` de două ori și `tests/run_all.sh`.

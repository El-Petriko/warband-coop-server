# L2: lupta de câmp și întoarcerea pe hartă

Data: 2026-12-25. **Stare: neterminată, oprită la cererea lui El-Petriko (bateria laptopului).**
Lanțul complet e văzut în joc, condus manual. `tests/e2e_battle.sh` e scris, dar **nu a trecut încă niciodată**: prima rulare a fost întreruptă înainte de prima luptă.

## Pasul următor, exact
1. `bash tests/e2e_battle.sh` (~5 minute, Steam pornit). Modulul e deja compilat cu linia `TEST TRUPA`; altă compilare nu trebuie. Se repară ce pică în test.
2. Încă o rulare la rând cu ieșire 0, apoi `tests/run_all.sh`, în prim-plan.
3. De verificat atunci `tests/test_launcher.py`: a picat o dată (1 din 11, „host” neoprit în 20 s) când suita rula în fundal, cu serverul de probă pornit.
   Cauză presupusă, neverificată: în fundal bash ignoră SIGINT, iar testul oprește gazda cu SIGINT.

## Dovedit în joc, cu un client real
- **Intrarea în luptă:** tabără, „CHEAT MENU!”, recruți, „Fight looters here”. Serverul de luptă pregătește scena în 3–7 s, iar clientul se mută singur pe el.
- **Finalul:** trupa duce lupta după F1, F3 (atac), jucătorul poate sta pe loc. O luptă ține 65–130 s. Rezultatul îl scrie serverul de luptă, nu testul.
- **Întoarcerea:** clientul revine singur pe serverul de campanie, cu același proces. După victorie apare ecranul cu prada; „Return to the map” duce pe hartă.
- **Rezultat aplicat o dată, trei lupte jucate:**

| Lupta | Rezultat | Oameni (cu jucătorul) | Aur |
|---|---|---|---|
| 10 recruți neantrenați contra 14 tâlhari | pierdută; jucătorul e luat prizonier și revine pe hartă ca prizonier | nemăsurat | nemăsurat |
| 10 oameni antrenați contra 4 tâlhari | câștigată, fără pierderi | 11, apoi 11 | 130, apoi 316 |
| 10 antrenați și 10 recruți contra 10 tâlhari | câștigată, 1 mort | 21, apoi 20 | 316, apoi 514 |

- **Salvare și repornire:** după `save`, `stop`, `start --load-game`, clientul reintră cu `yeni=0`: același personaj, aceeași trupă (20) și același aur (514).

## Semnele din jurnale, văzute
| Moment | Linia | Jurnal |
|---|---|---|
| luptă pornită | `SAVAS BASLADI: id=#1 slot=1 port=7243 oyuncu=<nume> vs Looters` | campanie |
| scena gata | `SAVAS HAZIR: id=#1 slot=1 …` | campanie |
| lupta s-a terminat | `SAVAS SONU: id=#1 kazanan=0 taraf0=11+0 taraf1=0+0 oyuncu=1 sonucsuz=0` | `coop_battle_<slot>.log` |
| trupa după rezultat | `TEST TRUPA: parti=#240 id=#1 olu=<morți> yarali=<răniți> altin=<aur> toplam=<oameni> birlik= <trupă>:<oameni>/<răniți> …` | campanie |
| rezultat aplicat | `SAVAS BITTI: id=#1 slot=1 kazanan taraf=0 yenilen dusman=4` | campanie |
| clientul revine | `KATILDI: … yeni=0`, `HELLO OK` | campanie |

`kazanan=0` înseamnă că a câștigat partea jucătorului, `1` tâlharii. `id=#0` la `TEST TRUPA` e starea obișnuită, scrisă la fiecare 15 s.

Fișierele luptei sunt în `game/WSE/CoopCampaign`, cu spații în nume: `coop battle <slot>.ini` (intrarea, rămâne) și `coop battle <slot> g<generație> res.ini`
(rezultatul: `p0 s<i> t/dead/wnd`, `winner`), pe care campania îl șterge după folosire. Testul îl copiază cât există.

## Schimbarea din mod
`coop_test_party_trace` (`module_coop_v49.py`), chemat din două locuri din `module_coop_scripts.py`: după aplicarea rezultatului și la telemetria de 15 s.
Scrie linia `TEST TRUPA`, doar în lumea de test; nu schimbă nimic în joc. Fără ea, jurnalul nu arată trupa și aurul.
După ea, cele 571 de teste vechi trec. `tools/build-mod.sh` compilează `mod/` în copia de probă (~2,5 minute).

## Unelte
- `tools/server-test.sh battles` pornește serverele de luptă (UDP 7241 și 7243), după `start`; `stop` le oprește pe toate.
- `start --test-world` pornește meniul de test al modului. Se fixează la crearea lumii: la `--load-game` are efect doar dacă lumea a fost creată tot cu el.

## Testul `tests/e2e_battle.sh`
Lume nouă, personaj, 10 oameni antrenați și 10 recruți, apoi lupte (cel mult 4) până când una costă oameni. Compară fiecare grup de soldați cu fișierul de rezultat
al serverului de luptă, verifică o singură aplicare per luptă, același proces de client, apoi salvare, repornire și aceeași trupă și același aur.
O luptă pierdută sau un atac pe drum înseamnă ghinion, nu defect: scrie `LOST` sau `AMBUSHED` și reia pe o lume nouă, cel mult 4 lumi.
La eșec lasă textul ecranului în `logs/e2e_battle-fail.txt`.

## Nedovedit
- Doi jucători în aceeași luptă, asedii, lupte contra lorzilor: neîncercate.
- „Claim prisoners” și „Claim loot” din ecranul de după luptă: testul nu le folosește.
- Eliberarea din prizonierat: neurmărită.

# L2: lupta de câmp și întoarcerea pe hartă

Data: 2026-12-25, terminat pe 2026-12-26. **Stare: gata.** `tests/e2e_battle.sh` a trecut de două ori la rând, iar restul suitei trece.

## Rulările din 2026-12-26
| Rulare | Rezultat | Durată | Ce s-a văzut |
|---|---|---|---|
| `e2e_battle.sh`, prima | ieșire 0 | 243 s | o luptă, 21 de oameni, apoi 19; aur 130, apoi 294 |
| `e2e_battle.sh`, a doua | **ieșire 1** | 539 s | trei lupte fără morți, apoi diferență la răniți după a patra |
| `e2e_battle.sh`, după reparație | ieșire 0 | 303 s | o luptă, 21, apoi 17; aur 130, apoi 333 |
| `e2e_battle.sh`, la rând | ieșire 0 | 242 s | o luptă, 21, apoi 20; aur 130, apoi 318 |
| `e2e_map.sh` | ieșire 0 | 160 s | personaj, drum, reintrare |
| partea fără joc din `run_all.sh` | ieșire 0 | 45 s | `test_launcher.py` 11/11, 544 de teste de logică, `ipc` 20, `metrics` 2, `strings`, `compiled` 5/5 |
| variantă temporară a testului, forțată la patru lupte | ieșire 0 | 678 s | patru lupte câștigate, fiecare aplicată o dată: 21, 20, 19, 19, apoi 16 oameni; aur 130, apoi 811; la fel după repornire |

**`run_all.sh` a rulat pe bucăți**, nu dintr-o singură comandă: partea fără joc (copie a scriptului, fără bucla `e2e`, în prim-plan) în paralel cu o luptă, apoi harta.
Testele cu jocul nu pot merge în paralel: folosesc aceleași porturi și același client. O rulare întreagă ar ține ~8 minute.
Eșecul mai vechi al lui `test_launcher.py` nu s-a repetat în prim-plan; cauza presupusă (SIGINT ignorat în fundal) rămâne neverificată.

**Defectul reparat era în test, nu în mod.** Un rănit se vindecase în cele 6 secunde dintre eșantionul trupei și începutul luptei:
eșantionul arăta 2 răniți din 10, fișierul de intrare al luptei 9 oameni sănătoși. În timpul luptei ora campaniei stă pe loc.
Testul așteaptă acum, înaintea fiecărei lupte de după prima, până nu mai e niciun rănit (cel mult ~5 minute); comparația a rămas exactă.
Așteptarea a fost încercată doar separat, cu eșantioane ca în rularea picată: după reparație nicio luptă urmată de alta nu a lăsat răniți.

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

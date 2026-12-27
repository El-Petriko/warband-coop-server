# L17: de ce par să treacă loviturile prin inamic (doar analiză)

Jurnale: `~/Projects/warband-coop-server/jurnale-test/2026-12-27-alpha-1.1/` (`coop_battle_1.log:309-352`, `coop_battle_3.log:310-317`). Codul nu s-a schimbat.

**Pe scurt:** „1 din 25 atinge” este fals. Coloana `lovit` e scrisă de obicei înainte ca serverul să aplice lovitura. După `stare`, motorul a oprit arma în ceva la 14 din cele 23 de lovituri de aproape (cu arma în mână). Dacă vreuna chiar „a trecut prin om” nu se poate dovedi fără rândurile clientului.

## 1. Ce măsoară `lovit`
- `COOP-SWING faza=1` se scrie când brațul pornește (`stare=2`), `faza=2` la prima verificare la care `stare` nu mai e 2 (`module_coop_battle.py:120-153`).
- `lovit` se pune doar din `ti_on_agent_hit` (`module_coop_mission_templates.py:226` → `module_coop_battle.py:156-162`) și se șterge la lovitura următoare. O atingere aflată după `faza=2` nu mai apare nicăieri.

**Dovedit în dezasamblarea clientului WSE2** (presupus la fel pe serverul dedicat, care e alt executabil):
- `mbAgent::updateMeleeAttackAction` schimbă starea în 3 sau 4 pe loc (`0x14004e7e8`), dar lovitura doar o pune deoparte la victimă (`mbAgent::deliverBlow`, `0x14005bbb0`).
- Victima o aplică abia în `mbAgent::updateBlow`, la rândul ei în `frameMove` (`0x14002aad6`).
- `mbMission::frameMove` rulează întâi declanșatoarele (`0x14013734e`), apoi agenții în ordinea numerelor (`0x140137916`, `0x1401379c6`).

Deci, dacă victima are număr mai mic decât cel care lovește, rândul `faza=2` se scrie cu `lovit=0`, iar lovitura se aplică imediat după. Aici jucătorul a fost agentul 9, 10, 12, 31 și 59, iar cei mai apropiați inamici 0–8 (o dată 30): aproape mereu mai mici. (Presupus: declanșatorul de la `0x14013734e` e cel al modulului.)

**Ce arată `stare` la `faza=2`** (`header_operations.py:837`): 3 = „încheie după atingere”, 4 = parată, 0 = liber, 6 = după tras.
- La `stare=3` mișcarea a durat 301–467 ms, la `stare=0` 451–733 ms: arma oprită scurtează lovitura.
- `stare=3` nu spune **pe cine** a atins. `coop_battle_3.log:316-317` are `stare=3` fără niciun inamic găsit (`inamic=-1`): poate un aliat, un cal, un inamic care fuge (nu e numărat) sau altceva.

**Comparația cu damage-ul și morții: nu se poate face pe lovitură.** Serverul nu scrie în jurnal damage-ul sau cine a omorât (mesajul „Delivered” merge doar pe ecran, `module_coop_v49.py:1512-1534`).
- Totaluri: 13 inamici învinși în lupta #1 și 9 în #2 (`coop_campaign_server.log:824`, `:1066`), dar au lovit și soldații.
- Indiciu: la `coop_battle_1.log:313-314` inamicul 3, aflat la 162 cm, dispare după o lovitură cu `stare=3`, iar rândul zice `lovit=0`. Poate fi mort de la jucător, de la altcineva, sau fugit.
- Singurul `lovit` nenul (`coop_battle_3.log:311`, `lovit=8` = agentul 7) arată că legătura merge. Are `stare=0`; de ce, nu știu (posibil o lovitură care nu a oprit brațul).

## 2. Inamic aproape și în față, sau în gol?
25 de perechi, plus 2 rânduri `faza=1` fără pereche (`coop_battle_1.log:345-346`, omul nu mai apare după ele: probabil a căzut). 2 perechi sunt trageri (`:347-350`, `stare=6`, 10–12 m) și nu se judecă așa: săgeata ajunge după `faza=2`.

„Aproape și în față” = cel mult 200 cm și cel mult 45° de privire, la început **sau** la sfârșit. Pragul e ales de mine; lungimea armei nu e în jurnal.

| 23 de lovituri de aproape | a atins ceva (`stare=3`) | nu a atins (`stare=0`) | total |
|---|---|---|---|
| inamic aproape și în față | 12 | 5 | 17 |
| fără (departe, lateral sau nimeni) | 2 | 4 | 6 |

- În gol, clar: 4 (`coop_battle_1.log:323-324`, `:327-328`, `:339-340`, `coop_battle_3.log:314-315`).
- „Nu a atins” cu inamic aproape: 5, din care una are `lovit=8`. Rămân **4 suspecte**: `coop_battle_1.log:315-316`, `:329-330`, `:333-334`, `:343-344`.
- La cele 4, inamicul era la 144–223 cm la sfârșit. Atingerile cu `stare=3` s-au terminat mai ales sub 150 cm (una la 169). Pot fi pur și simplu prea departe pentru armă.
- Parate sau blocate (`stare=4`): niciuna.

## 3. Cauze
| Cauză | Verdict |
|---|---|
| Măsurătoarea (`lovit` scris prea devreme) | **Susținută de cod.** Explică șirul de `lovit=0`. Nu explică ce a văzut jucătorul. |
| Serverul nu dă niciodată lovituri jucătorului | **Exclusă**: `lovit=8` și 14 opriri ale armei. |
| Inamicul a parat și pare că a trecut | **Nesusținută** în aceste 25 (`stare=4` de zero ori). |
| Distanță sau unghi (în gol, ca în vanilla) | Susținută pentru 4 lovituri; posibilă pentru cele 4 suspecte. |
| Poziții diferite client/server | **Nu se poate spune.** Lipsesc rândurile clientului. Partida era locală (ping 1 ms pe campanie), dar și așa clientul desenează cu puțină întârziere. |
| Tastă pierdută | **Nu se poate spune.** Nu știm câte lovituri a dat clientul. Local, e puțin probabil (presupunere). |
| Coliziunea motorului | **Nu se poate spune.** Cel mult 4 cazuri posibile, fără dovadă. |

Rândurile clientului lipsesc fiindcă `coop_metric_write` acceptă doar `KEY`, `LINK`, `PERF` și `PACE` (`main.lua:411-425`).

## 4. Proba următoare
Întâi trebuie făcute reparațiile A și B de mai jos; fără ele proba nu spune nimic.
1. Luptă contra Looters, pe jos, cu o sabie; dă soldaților „stai” (F1) și mergi în față. Pornește o filmare a ecranului.
2. Dă 20 de lovituri în inamici de lângă tine, pe rând, cu o mică pauză între ele.
3. Când vezi arma trecând prin om, spune cu voce tare „acum” (sau notează ora).
4. La sfârșit păstrează `coop_battle_*.log`, `coop_metrics_client.log` și filmarea.

Cum se citește, pe fiecare „acum” (perechile client/server se potrivesc în ordine, după `agent`):
| Ce apare | Înseamnă |
|---|---|
| lovitură pe client, niciuna pe server | tastă pierdută |
| aproape pe client, departe pe server | poziții diferite |
| aproape pe ambele, `stare=0`, fără `COOP-HIT` | coliziunea motorului sau arma prea scurtă (se vede în filmare) |
| `COOP-HIT` există, dar pe ecran a părut că trece | doar desen: lovitura a contat |
| server `stare=4` | parată |

## 5. Reparații propuse (nimic aplicat)
| Pentru | Propunere | Risc |
|---|---|---|
| A. măsurătoare | În `coop_swing_hit` un rând separat `[COOP-HIT] ms agent victimă` (plus damage, dacă se trimite ca parametru). Nu depinde de ordinea agenților. | Foarte mic, doar jurnal. |
| B. rândurile clientului | Model pentru `COOP-SWING` în `coop_metric_write` (`main.lua`). | Mic: o scriere pe disc de două ori pe lovitură. |
| Poziții diferite | După dovadă: petic de ritm sau netezire pe client. | Mare: petic de motor, poate strica mișcarea. |
| Poziții diferite | Serverul judecă după pozițiile văzute de client (compensare de întârziere). | Foarte mare; nu aș face. |
| Tastă pierdută | După dovadă: de urmărit cum ajunge atacul în pachetul de mișcare. | Necunoscut, probabil mare. |
| Coliziune sau distanță | Întâi aceeași probă în vanilla singleplayer. Dacă e la fel, nu se atinge. | Fără risc; o schimbare a coliziunii ar îndepărta jocul de vanilla. |

Tot în `docs/l16-probleme.md`, „Cum se citesc jurnalele”: regula „fără `lovit` și fără parare = coliziunea motorului” e greșită până la reparația A.

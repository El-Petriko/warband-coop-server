# L10b: timpul și întâlnirile de pe hartă

Stare 2026-12-26: măsurat din cod și jurnale; două reparații, cu teste. **Nimic încercat în joc.** Umbrele nu se pot repara din modul: decizie mai jos.

Adresele sunt din `mb_warband_wse2_x64.exe` (client) și `mb_warband_wse2_dedicated_campaign_x64.exe` (server), baza `0x140000000`, citite cu simbolurile din `.pdb`.

## 1. Umbrele care sar „odată la câteva secunde”

**Dovedit din cod:** motorul redesenează harta de umbre o singură dată pe oră de campanie. O oră = 4 s reale (`time_multiplier = 0.25`; în jurnale serverul merge cu 0,24–0,27 ore/s).
- `mbGame::updateSunDirection` (`d3e50`): direcția luminii se schimbă la fiecare cadru, dar umbrele se recalculează doar când se schimbă ora întreagă
  (`d3faf`–`d3fc3`), cu soarele de la jumătatea orei (`d3fe5`), prin `rglScene::reshadeForLight` (`d402c`).
- Deci umbrele stau pe loc 4 s, apoi sar. Se întâmplă și cu ceasul perfect potrivit.
- Comutatorul: `[Campaign] bMapSunMoves` în `rgl_config.ini` (citit la `281224`–`281267`), acum `true` la El-Petriko. Cu `false`, soarele hărții stă fix (`d3e6c`–`d3f0e`).

**Presupus:** că exact asta vede El-Petriko. Intervalul se potrivește, dar filmarea de la 16:50 nu a putut confirma: camera se mișcă aproape tot timpul.

**Ce se poate face** (în afara fișierelor permise aici):
- `bMapSunMoves=false`: umbrele nu mai sar, dar nici nu se mai rotesc cu ora. Restul efectelor (culoarea luminii ziua și noaptea) nu au fost verificate.
- Recalculare mai deasă, ca umbrele să meargă cu pași mici: cere executabilul. Costul unei recalculări nu e măsurat.

## 2. Ceasul

- Clientul (`dcbcb`–`dcc08`) și serverul (`80359`–`803a0`) adună la fiecare cadru partea întreagă din `timp cadru * 0,25 * 100000`. La 60 de cadre se pierde ~0,2%, la 90 ~0,3%.
  Doar din asta, o diferență de 5000 (0,2 s) se adună în peste un minut, nu în câteva secunde.
- O salvare oprește serverul 159–234 ms, adică 4000–5900 de unități: aproape de pragul vechi de 5000 sau peste el. O salvare poate deci da un salt înapoi, dar nu la fiecare câteva secunde.
- **Dovedit:** codul vechi corecta orice diferență de cel puțin 5000 dintr-odată, și înapoi. **Nemăsurat:** cât de des se întâmpla; jurnalele vechi nu îl notau.
- **Reparat** (`coop_clock_recv`, `coop_clock_ease` în `module_coop_v49.py`): o diferență între 1000 și 25000 se recuperează cu cel mult 50 de unități pe cadru
  (un cadru normal are 277–416), deci ceasul nu mai dă înapoi. 6000 se recuperează în ~2 s. Saltul rămâne de la 25000 în sus (1 s real): intrare în joc, revenire din scenă.
  Sub ferestre recuperarea stă pe loc și continuă pe hartă.
- Asta nu oprește saltul umbrelor de la punctul 1.

## 3. Întâlnirile

### Cine deschide dialogul
| Cale | Condiție | Cât de des se verifică |
|---|---|---|
| Clic pe grup (`coop_server_enforce_party_locks`) | distanța întreagă ≤ 1, adică sub 2 unități | la fiecare tur al buclei reale, ~26 ms (11525 de tururi în 300 s) |
| Grupul vine după jucător (`coop_def_hunt_tick`) | la fel, sub 2 unități | înainte: până la ~800 ms; acum: ~100 ms |
| Atingere din mers (`coop_map_bump`) | sub 0,6 unități | înainte: ~400 ms; acum: ~200 ms |
| Contactul motorului (`coop_party_encounter`) | motorul | imediat |

**De ce 800 ms (din cod):** vânătorii se verificau dintr-un sondaj cu prag de 250 ms, chemat de un declanșator care vine la 0,05 ore = 200 ms. Rula deci la fiecare al doilea
declanșator, la 400 ms. Pragul propriu de 500 ms îi dubla iar perioada, la 800 ms.

### Dezertorii de la 17:30:07
- **Dovedit din jurnal:** dialogul l-a deschis calea „grupul vine după jucător”: există `LORD_SALDIRDI: lord=#335`, scris doar acolo, iar contorul contactelor din motor a rămas 13.
- **Presupus:** secunda de așteptare e mersul grupului plus verificarea rară (până la 0,8 s). Nu știm când a ajuns clicul la server.
- **Presupus:** „nu s-a văzut nimeni apropiindu-se” vine din pragul de sub 2 unități. Jucătorul face ~1,2 unități pe secundă, deci dialogul se poate deschide cu ~1,5 s de mers înainte de atingere.
  Pragul nu a fost schimbat. Cu verificarea mai deasă, dialogul se deschide mai repede, dar poate și puțin mai de departe. Distanța apare acum în jurnal.

### Restul drumului
- Dialogul se calculează pe server în același tur, apoi pleacă mesajul; ping-ul e 1 ms. Clientul deschide fereastra la primirea ultimei linii. Nu există altă pauză voită pe drum.
- Pauzele care opresc și un clic: 3 s după o discuție, 15 s după luptă sau după ieșirea din meniul de întâlnire (`coop_battle_escape_ms`). După prizonierat, clicul trece. **Neschimbate.**
- În timpul dialogului, ambele grupuri stau pe loc (`nr_encounter_lock`).

**Reparat:** vânătorii și atingerea se verifică din bucla reală (`coop_server_realtime_tick`). Condițiile și protecțiile sunt aceleași.

## Rânduri noi în jurnal

`coop_campaign_server.log`:
- `HARITA_ETKILESIM ... mesafe=..cm tik=..ms temas=..ms`: distanța la deschidere, timpul de când clicul a ajuns la server, timpul de la apropiere. `-1` = nu a dat clic pe acel grup.
- `INTALNIRE_OPRITA ... sebep=.. kalan=..ms`: de ce nu se deschide dialogul cu grupul pe care a dat clic și cât mai ține pauza. Un rând la fiecare schimbare.

`coop_metrics_client.log`, rânduri `[COOP-LINK]` cu `t_ms`:
- `stage=143` clic pe hartă, `stage=144` dialogul a sosit: diferența e așteptarea reală, pe același ceas.
- `stage=141` salt de ceas (`code` = cât; negativ = înapoi), `stage=142` cea mai mare diferență din ultimele 30 de mesaje, ~30 s (`code`; 25000 = 1 s).

## De încercat în joc (~5 minute)

1. Pe hartă, stai pe loc un minut, cu camera nemișcată și un copac sau un oraș în cadru: umbrele sar cam la 4 s?
2. Oprește mișcarea soarelui (`bMapSunMoves=false` în `rgl_config.ini` al clientului, cu jocul închis) și uită-te din nou.
3. Dă clic pe trei grupuri: unul aproape, unul departe, unul care fuge.
4. Lasă un grup de bandiți să te ajungă, fără să dai clic pe el.
5. Încheie o discuție și dă imediat clic pe același grup: ar trebui să apară `INTALNIRE_OPRITA`, `sebep=64`.

## Rămas

- [ ] Decizie: `bMapSunMoves=false` pus de lansator sau umbre recalculate mai des din executabil.
- [ ] După joc: pragul de 2 unități pentru vânători, după `mesafe`; pauza de 15 s la un clic voit, după `INTALNIRE_OPRITA`.

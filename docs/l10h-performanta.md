# L10h: unde se pierde performanța

Scris 2026-12-26. **Doar studiu: nimic nu e reparat.** Surse: jurnalele jocurilor din aceeași zi (16:09–19:15), codul de la `6ff95bc`, configurațiile instalate.
Jocul era oprit în timpul studiului, deci procesorul, placa video și memoria proceselor **nu sunt măsurate**; pentru ele e `tools/perf_watch.py`.

## Pe scurt

- Singura pierdere dovedită pe hartă e salvarea: lumea stă în medie 167 ms. Verificarea „așteaptă până nu merge nimeni” nu pare să fi amânat vreo salvare.
- În luptele mici măsurate nu e nimic de câștigat la cadre: clientul stă la 60 pe secundă (limita ecranului), serverul la fel.
- Unde nu știm nimic: cât consumă cele patru servere de luptă degeaba, cât de încărcată e placa video, ce crește în memoria clientului.

## 1. Serverul de campanie

**Măsurat**
- Turul modulului (`coop_server_realtime_tick`) ține cel mult 1–6 ms în toate cele 18 rezumate `IZ-OZET` (câte 5 minute fiecare).
- Din cele 8 jurnale, singurele pauze de cel puțin 150 ms fără salvare sunt 6, de 303–387 ms, câte una la pornire (`kayit=0`, `toplam=1`).
- Jurnalul: 586 de rânduri în ~7 minute la ultimul joc. `IZ-DURAN` și `BIRLIK ONARIM` se repetă la ~4 s pentru același grup oprit (#310); e zgomot, nu cost văzut.

**Din cod**
- Buclele peste toate grupurile (630–637 la ultimul joc) sunt deja rărite: vânătorii la 100 ms (`coop_def_hunt_tick`), ostilii apropiați la 1 s (`coop_foe_watch`), sondajul meniurilor la 250 ms,
  coada SQLite la 120 ms (40 ms cât se așteaptă un server de luptă). `coop_map_bump` trece prin grupuri la fiecare tur, dar doar pentru un jucător în mers.
- **Loc nevăzut:** `IZ-OZET` nu cuprinde celelalte declanșatoare (0,05 s, 0,5 s, cele zilnice) și nici motorul, iar `DURAKLAMA` scrie abia de la 150 ms.
  O pauză de 20–149 ms, care s-ar vedea ca o mică smucitură, nu apare nicăieri.

**Concluzie:** rărirea buclelor sau a jurnalului nu are un câștig dovedit. Întâi se astupă locul nevăzut (O3).

## 2. Salvările

**Cele trei de la 19:15:08–19:15:16**

| Ora | Ce a pornit-o | De prisos? |
|---|---|---|
| 19:15:08 | autosalvarea la 24 de ore de joc (`module_simple_triggers.py:4298`); cererile cad la orele 274, 298, 322, 346 | nu, dar e prea deasă; singura simțită |
| 19:15:12 | ultimul jucător a ieșit (`coop_save_player_left`, sare peste limita de 60 s) | nu: serverul se poate închide oricând |
| 19:15:16 | `coop stop` (comanda `wsave`; jurnalul scrie `KAYIT ODA: verified`) | aproape: la 4 s după cealaltă, fără nimeni conectat |

Ultimele două nu le-a văzut nimeni: jucătorul plecase la 19:15:12.

**Măsurat, pe 55 de salvări**
- În medie 167 ms: 132 ms în motor (`auto_save`) și 35 ms în jurul lui, în modul.
- 16 din 55 au avut un jucător pe hartă; 9 dintre ele cad pe autosalvarea la 24 de ore (~96 s de joc nepauzat).
- Nicio salvare nu a așteptat mai mult decât limita de 60 s dintre două salvări. La 19:11:14 așteptarea a fost de 4 ms, deși jucătorul dădea clicuri de mers la 19:11:13 și 19:11:15.
- Discul, probat separat, cu o copie de 5,8 MB: scrierea forțată pe disc ține 4–12 ms, suma MD5 6 ms (modulul face două). Proba e din Linux, nu din Wine.
- Pe client nu apare nicio oprire de cel puțin 150 ms (`stage=140`) la vreo salvare: imaginea merge, dar grupurile stau.

**Presupus**
- Cauza pentru care nu se amână: `coop_save_quiet` (`module_coop_v47.py`) citește ordinul (`get_party_ai_behavior`), care nu arată clicul jucătorului. Același defect e descris în `l10d-intalniri.md`, la Rămas.
  Se potrivește cu așteptările de mai sus; nu e probat în joc.
- Discul ar fi cel mult ~10% din pauză; restul e motorul care adună și verifică lumea. Prin Wine, multe scrieri mici pot costa mai mult.
- Din cei 35 ms ai modulului, ~12 sunt sumele MD5; restul nu e lămurit.

**Găsit pe lângă, nu ține de viteză:** cu jocul închis și serverul pornit, lansatorul salvează la fiecare 5 minute. Între 17:35 și 18:14 s-au făcut așa 9 salvări fără jucători.
Se păstrează doar ultimele 5, deci copiile din timpul jocului dispar în ~25 de minute.

## 3. Clientul

**Măsurat**
- Luptele, cu VSync: 2116 cadre în 35,3 s la 19:12 și 4667 în 77,8 s la 17:30, adică 60 pe secundă; cel mai lung cadru, 23 și 25 ms. Limita de 90 nu mai contează cât VSync e pornit.
- Serverul de luptă, în aceeași luptă: 60 de tururi pe secundă, cel mai lung 17 ms, coada SQLite cel mult 1 ms. Două tururi lungi, 1683 și 550 ms, doar la încărcarea scenei.
  Deci bănuiala din `l9f-lupta.md` despre SQLite nu se confirmă în lupta asta.
- DXVK folosește RTX 3050 și `FIFO`. Toate cele 13 suprafețe din `client.log` au 1024x787.
- Opriri `stage=140`: cinci în toată ziua. Două la intrarea în luptă (2957 și 2283 ms), trei la 18:26 (1250–1833 ms).
- Intrarea în lupta de la 19:11:59: ~3 s până la prima imagine (19:12:02). Întoarcerea: lupta gata la 19:12:38, harta la 19:12:44–19:12:46.

**Presupus**
- Cele trei opriri de la 18:26 cad odată cu mesaje din discuții (`stage=144`), deci probabil era deschisă o fereastră, nu o imagine blocată.
- La 1024x787 placa video ar trebui să aibă rezervă, deci setările grafice mai mici nu ar aduce cadre. Dacă fereastra lui El-Petriko e mai mare, imaginea e doar întinsă. De întrebat și de măsurat.
- Dacă placa se dovedește plină în lupte mari, primele de încercat, câte una: `iFloraShadows=2`, `bWaterWaves`/`bWaterFoam`, `iSkyCubeProbes=4`, `fGrassDensity=0.5`. Ordinea e o estimare.
- Încărcarea: tururile lungi arată că timpul e în motor. Câștigul ar veni din pregătirea scenei din timp, care cere un al treilea server liber (`campaign_warm`, `SPARE_SLOTS = 2`).

**Din cod:** modulul face puțin la fiecare cadru: `coop_client_map_top` și `coop_client_stall_look`. Bucla peste grupuri pentru nume rulează la 0,3 s, câte 200 de nume, doar când limba clientului diferă.
Lansatorul pune `WINEFSYNC=1`, `WINEDEBUG=-all` și VSync prin DXVK; nu am găsit o setare greșită. Cadrele pe hartă după pornirea VSync-ului nu sunt numărate.

## 4. Procesele

**Știut:** patru servere de luptă pornite tot timpul, fiecare cu `iMaxFrameRate=60`, plus campania, `tick.exe` (o comandă la 50 ms), `gamescope` pentru ecranul invizibil și `wineserver`.
Calculatorul are 13,8 GB; cu jocul închis erau 6,5 GB liberi și 2,1 GB mutați în zram de alte programe.

**Nemăsurat:** cât iau când nu e luptă. Prag propus: dacă cele patru trec împreună de 20% dintr-un nucleu sau de 1 GB, O5 merită; altfel nu se atinge.
Numărul 4 nu e întâmplător: doi jucători în lupte diferite plus două libere, cerute de `battle_ipc.lua`.

## 5. Memoria clientului

**Măsurat la L8:** de la 1.730 MB la ~2.050–2.100 MB în 55 de minute, ~50 MB la fiecare luptă, fără să se oprească. Serverul de campanie stă la 187 MB.

**Estimare:** ~350 MB pe oră, deci ~1 GB după trei ore. Cu 6,5 GB liberi nu încetinește o seară obișnuită.
**Cauza nu e cunoscută.** Creșterea se vede la încărcarea scenelor, în motorul WSE2, nu într-o listă găsită în modul.
**Recomandare:** nicio lucrare separată acum. Repornirea clientului după 2–3 ore ajunge. Se reia dacă `perf_watch.py` arată peste 100 MB pe luptă sau dacă swapul crește în timpul jocului.

## Optimizările propuse, în ordine

**Făcut 2026-12-26: O1 și O3**, testate fără joc. O1 citește `slot_party_coop_rides` (grupul chiar s-a mișcat), nu comportamentul curent: clicul rămâne scris și după sosire,
deci salvarea ar fi așteptat mereu cele 180 s. O3: rândul `IZ-OZET` are `en_uzun_ara=` (cea mai lungă pauză fără salvare) și `ara_40ms=` (câte au trecut de 40 ms).

| # | Problema | Dovada | Schimbarea | Câștig așteptat | Risc | Fișiere |
|---|---|---|---|---|---|---|
| O1 | Lumea se oprește ~167 ms în timpul mersului | Măsurat: pauza. Dedus: cauza | `coop_save_quiet` citește `get_party_ai_current_behavior`, ca la L10d; salvarea așteaptă să stai, cel mult 180 s | Estimare: cele mai multe pauze din mers cad când stai pe loc | Mic. Salvarea poate întârzia; la o cădere se pierd până la 3 minute. Limita de 180 s rămâne | `module_coop_v47.py`, un test în `test_coop_phase_ab.py` |
| O2 | Autosalvarea vine la ~96 s | Măsurat: 9 din 16 salvări cu jucător pe hartă | `coop_autosave_interval_hours` de la 24 la 48; `SAVE_EVERY` de la 300 la 480 s, ca lansatorul să nu forțeze o salvare în mers | Estimare: ~4–5 pauze mai puțin din 16 | Mic–mediu: la o cădere se pierde mai mult joc. Salvarea de după luptă nu se schimbă | `module_coop_constants.py`, `launcher/coop` |
| O3 | Pauzele de 20–149 ms nu se văd nicăieri | Din cod | `coop_server_stall_look` ține cea mai lungă pauză fără salvare și câte au trecut de 40 ms; `IZ-OZET` le scrie la 5 minute | Niciunul direct; spune dacă mai e ceva de reparat pe server | Foarte mic | `module_coop_v47.py`, `module_coop_scripts.py` |
| O4 | Nu știm consumul proceselor și al plăcii | Lipsă | O rulare `perf_watch.py`, mai jos | Decide O5 și setările grafice | Niciunul pentru joc | niciunul |
| O5 | Patru servere de luptă stau pornite | Nemăsurat | Doar dacă trec pragul de la punctul 4: trei la pornire, al patrulea când intră al doilea jucător | Estimare: un sfert din consumul lor | Mediu: atinge pornirea luptelor și repornirea după cădere | `launcher/coop`, eventual `battle_ipc.lua` |
| O6 | 35 ms ai modulului la fiecare salvare | Măsurat: totalul. Nelămurit: din ce | O singură sumă MD5, refolosită la salvarea următoare | Estimare: ~6 ms din 167 | Mediu: verificarea apără lumea salvată | `module_coop_scripts.py` |

**Nu recomand:** O6 (câștig prea mic pentru risc), buclele de pe server, setările DXVK, scăderea graficii fără măsurătoare, scoaterea salvărilor de la ieșire sau de la `coop stop`.

## Împărțirea pe lucrări

- **A, serverul:** O1 + O3 + constanta din O2. Fișiere: `module_coop_v47.py`, `module_coop_scripts.py`, `module_coop_constants.py`, `test_coop_phase_ab.py`.
  Pornește **după** ce intră în `main` ramura `l10-aggro`: ea are deja schimbări în `module_coop_constants.py` și `test_coop_phase_ab.py`.
- **B, lansatorul:** `SAVE_EVERY` din O2, păstrarea copiilor din timpul jocului și, dacă măsurătoarea o cere, O5. Fișier: `launcher/coop`. Poate merge în paralel cu A.
- **C, măsurătoarea:** O4, fără cod. Poate merge prima.

Proba pentru A: după un joc, `bekleme=` trebuie să treacă de 60000 ms când se merge continuu, iar salvările să cadă după oprire.

## Măsurătoarea cu El-Petriko

Într-un terminal separat, înainte de `coop host`:

```bash
python3 ~/Projects/warband-coop-wt/l9-harta/tools/perf_watch.py
```

Scrie „Aștept jocul”, apoi măsoară singur. În joc, ~8 minute, cu ora notată la fiecare pas:
1. Un minut pe hartă, stând pe loc.
2. Două minute de mers continuu.
3. Un minut într-un oraș, pe străzi sau în tavernă.
4. O luptă, cât mai mare. Înapoi pe hartă, un minut.
5. Încă o luptă, apoi un minut pe hartă.
6. Ora exactă a oricărei sacadări. La sfârșit, Ctrl+C în terminal sau `coop stop`.

Rezultatul e în `~/warband-perf/`: un `.txt` cu rezumatul și un `.csv` cu fiecare secundă. Se citesc:
- `lupta_0`–`lupta_3` la pasul 1: consumul degeaba (O5);
- `client`, firul cel mai ocupat: aproape de 100% înseamnă că procesorul limitează, nu placa;
- placa video peste ~90% în luptă: abia atunci merită setările grafice;
- `client`, RAM + swap după fiecare luptă: creșterea de memorie.

Un proces al jocului pornit fără lansator nu e găsit singur; pentru el există `--pid`.

**Probat fără joc:** un proces care lucrează jumătate din timp a ieșit cu 50%, iar memoria lui, crescută cu 100 MB, de la 212 la 312 MB. A doua probă: un proces cu variabila lansatorului a fost găsit și
numit `lupta_2`, iar măsurarea s-a oprit singură când s-a închis. **Neîncercat pe joc:** numele proceselor Wine și costul scriptului când sunt sute de fire.

## Ținta: să se simtă ca vanilla

Cerut de El-Petriko, 2026-12-26: nu 1 la 1, dar același feeling. Deci se compară aceiași pași în jocul original și în coop, cu MangoHud (cadru cu cadru) în ambele și
`perf_watch.py` la coop. **Neîncercat:** MangoHud pe clientul coop.

Setări citite: ambele rulează în fereastră, cu VSync, pe un ecran de 60 Hz. Limita e 60 de cadre la vanilla și 90 la coop; cu VSync, tot 60.
De lămurit: coop desenează la 1024x787, deși `client/rgl_config.ini` cere 1600x900. Cât desenează vanilla nu se știe; MangoHud arată.

| Ce se simte | Vanilla | Coop, știut până acum |
|---|---|---|
| Lumea stă la o salvare | de măsurat | 167 ms în medie, inclusiv în mers |
| De la clic la mers | același cadru (presupus) | ~73 ms (simulat) |
| Intrarea în luptă | de măsurat | ~3 s până la prima imagine; întoarcerea ~6–8 s |
| Cadre în luptă | de măsurat | 60 pe secundă, cel mult 25 ms, în lupte mici |
| Lovituri și blocaje | local | trec prin serverul de luptă; întârzierea nu e măsurată |

Ordinea aleasă de sesiunea principală: O1 și O3 după ce intră `l10-aggro`; O2 abia dacă pauzele se mai simt; restul după comparație.

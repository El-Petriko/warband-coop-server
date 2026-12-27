# L17: reparații după partida cu Alpha 1.1

Stare 2026-12-27: cod și teste fără joc. Nimic încercat în joc. Jurnalele: `~/Projects/warband-coop-server/jurnale-test/2026-12-27-alpha-1.1/`.

## 3. Ctrl pe hartă

**Cauza pâlpâirii, dovedită.** Turul scriptului serverului pornește din două locuri: din motor (60 pe secundă, fiecare după o mișcare a grupurilor) și din comanda
`wtick` pe care lansatorul o scrie în consolă la 50 ms (20 pe secundă), care nu mișcă nimic. Cine se uita la poziție în turul din consolă și apoi iar în turul motorului
vedea un călăreț care „stă”: un tur pierdut la fiecare `wtick`.
- `IZ-OZET`, scăzând timpul fără jucători (doar `wtick`): 79,7, 78,5 și 79,5 de tururi pe secundă, adică 60 + 20.
- Cele mai multe treceri `0->2` într-o secundă: 21 (15:31:18), adică ritmul `wtick`.
- Refăcut fără joc, cu ordinea asta: viteza cădea la fiecare al treilea cadru. Același test arată și Space care cere două apăsări: apăsat în turul greșit, cerea „aștept”, nu pauză.

**Întârzierea** de 200 ms era pusă de noi pe client, ca Ctrl+D să nu ceară viteză.

**Schimbat**
- `coop_meet_watch` (`module_coop_v49.py`), locul comun: doar turul motorului hotărăște dacă merge; turul din consolă păstrează răspunsul. Toți cititorii slotului sunt reparați odată.
- Clientul (`module_coop_release.py`) spune serverului în cadrul în care se apasă Ctrl. Dacă vine și D sau U, retrage cererea până se ridică Ctrl.
  Preț: la Ctrl+D din mers, lumea merge repede cât trece între cele două taste.

**În jurnal:** `IZ-ZAMAN 0->2` o dată la apăsare și `2->0` o dată la ridicare. Perechi repetate în aceeași secundă, cu Ctrl ținut și fără opriri = nereparat.
**De probat:** mers lung cu Ctrl ținut; Ctrl scurt, de mai multe ori; Space din mers, din prima; Ctrl+D.

## 1. Ieșirea din luptă

**Cauza, dovedită.**
- `coop_pause_tick` număra doar jucătorii trecuți de `HELLO_OK`. Cu unul singur, între `KATILDI` (15:33:09, 15:39:10) și `HELLO_OK` (15:33:11, 15:39:12) „nu era nimeni”,
  iar lumea mergea; `0->3` vine abia la `HELLO_OK`. Grupul lui e deja pe hartă de la `KATILDI` (`enable_party`); până acolo e scos de pe hartă (`IZ-YOK`), deci în siguranță.
- Cât era o fereastră deschisă, `slot_player_coop_go_ms` se punea mereu la „acum”, deci la închiderea ei lumea mai mergea o secundă (15:33:50–15:33:51, când s-a deschis Ruluns).
- În plus, găsit la testare: când cineva era mutat pe hartă (întoarcere, ieșire dintr-un loc), schimbarea poziției era luată drept mers și pornea aceeași secundă.

**Schimbat**
- Cine se încarcă oprește lumea doar dacă nu mai e nimeni; dacă prietenul merge, se odihnește sau ține Ctrl, lumea lui merge ca înainte.
- Întoarcerea pe hartă și închiderea unei ferestre, oricare, nu mai pornesc lumea. Secunda de după mers sau după clic a rămas.
- De la intrarea pe hartă până la primul gest (mers, clic, Space, odihnă, meniul unui loc, tabără) nimeni nu îl vede, nu îl vânează și nu îi deschide o întâlnire
  (`slot_party_coop_fresh`, citit de `cf_coop_def_prey` și `cf_coop_may_meet`). E valabil la orice conectare, nu doar după luptă.

**Rămâne:** în doi, cu lumea pornită de prieten, meniul unei așezări pe care o atingi se poate deschide și înainte de primul gest; protecția e pentru grupuri, nu pentru așezări.

**În jurnal:** `IZ-ZAMAN` are la sfârșit `yuklenen` (câți se încarcă). După `KATILDI` trebuie `0->3 … yuklenen=1`, apoi niciun `3->0` până la `IZ-TUS` sau la primul mers;
după `IZ-KILIT … 4->0`, la fel.
**De probat:** ieșit din luptă lângă dușmani, nu apăsa nimic câteva secunde, apoi închide prada: lumea stă până la clic. La fel la ieșirea din oraș.

## 2. Ordinele în luptă: steagul (F1 ținut)

Jucătorul ține F1 intenționat, ca să pună steagul. Stare: cod și teste fără joc, nimic încercat în joc.

**Cauza (din binar și din cod; în joc nu s-a văzut).** La ridicarea lui F1 clientul trimite motorului serverului doar locul steagului. Serverul pune grupele pe `mordr_hold`
(`0x1401b12dd`-`0x1401b1366`), dar pe niciuna dintre părți nu rulează `ti_on_order_issued`, deci mesajul 249 nu pleacă. Modulul ținea minte „atac” și la fiecare secundă
trimitea oamenii spre inamic, cu destinații scriptate, peste steag.

**Dovada:** testul `test_a_flag_the_server_was_never_told_of_holds_the_men` pică pe codul vechi. Jurnalele partidei nu pot arăta steagul: drumul nu scria nimic.

**Schimbat**
- `coop_btl_flag` (server), locul comun: grupele din mască pe care motorul le ține pe `mordr_hold` sunt preluate ca la un ordin dat de jucător (`coop_btl_engine_order`
  și `coop_btl_let_go`). Cine era în marș, și cel de după 30 s fără contact, e eliberat pe loc. Nu dă ordin în motor și nu mută steagul. Un al doilea steag trece
  pe același drum; un ordin vechi din ecranul Backspace nu mai calcă steagul.
- Client (`coop_client_flag_trace`): când steagul dispare (`order_flag_is_active`, apoi nu), spune serverului (mesajul 249 cu numărul 31). Merge și în primele 6 secunde.
- Server, la 0,1 s (`coop_btl_flag_tick`): preia și un steag despre care nu a venit mesaj, pentru grupele despre care modulul ține minte „atac”.
- Motorul pune singur un jucător pe `hold` la intrare (`ILK_EMIR … eski emir=0`, de două ori în primele 3 s). De aceea, în primele 6 s ale fiecărui corp al jucătorului
  (și ale luptei), verificarea de la 0,1 s nu preia nimic; la sfârșitul lor `coop_btl_first_order` mai dă o dată atacul. Astfel cine intră târziu nu își găsește oamenii pe loc.

**Rămâne / presupus, nedovedit**
- Că `order_flag_is_active` merge pe clientul WSE2. Dacă nu, rămâne verificarea de pe server, iar un steag pus în primele 6 s ale unui corp se pierde, ca înainte.
- Că mesajul nostru ajunge după evenimentul motorului. Dacă ajunge înainte, îl prinde verificarea de pe server (după cele 6 s).
- Un `hold` pus singur de motor după cele 6 s ar fi luat drept steag și oamenii ar sta. În jurnale nu s-a văzut; întăririle nu schimbă ordinul grupei.
- Un steag anulat (altă tastă F cu F1 încă ținut) nu schimbă nimic, fiindcă serverul preia doar grupele ținute deja de motor.

**În jurnal (server):** la fiecare steag preluat `IZ-STEAG: oyuncu= siniflar= x= y= savas_ms=`, urmat de `IZ-EMIR … emir=0`. `x`, `y` = locul steagului, în cm.
Pe client, în `coop_metrics_client.log`, `COOP-KEY … key=0 … order=31` = clientul a spus de steag.
- `key=1` ridicat după peste 300 ms, fără `order=31`: clientul nu vede steagul.
- `order=31` fără `IZ-STEAG`: motorul nu avea grupele pe `hold` când a ajuns mesajul.
- `IZ-STEAG` fără să fi pus steagul: motorul a pus singur `hold`.

**De probat:** (1) în primele 6 secunde, F1 ținut și steag: oamenii merg acolo din prima; (2) același lucru mai târziu, și după 30 s fără contact; (3) al doilea steag
în alt loc; (4) steag după un ordin din Backspace; (5) steag doar pentru o grupă; (6) F1+F1, F1+F2, F1+F3 lovite scurt, și două ordine repede; (7) al doilea jucător
intră târziu în luptă: oamenii lui atacă.

**Urma tastelor** (`COOP-KEY`, rămâne): `[ora] [COOP-KEY] t_ms= key= down= order= menu= classes= ctrl= window=`. `key` 1-6 = F1-F6, 10 = toți, 11-19 = grupurile, 0 = ordin trimis;
`down` 1 apăsată, 0 ridicată; `menu` e dedus de noi; `window` 0 niciuna, 1 încărcare, 2 ecranul de ordine, 3 dialog, 4 personaj, 5 chat.

**Jurnalul loviturilor** (doar măsurătoare, loviturile nu s-au schimbat): `COOP-SWING` ajunge acum și în `coop_metrics_*` (`coop_metric_write` nu îi cunoștea forma), iar serverul
scrie `[COOP-HIT] ms= atacator= victima= damage=` când aplică lovitura unui jucător. Vezi „Cum se citesc jurnalele” din `docs/l16-probleme.md`.

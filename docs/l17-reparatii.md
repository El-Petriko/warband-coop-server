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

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

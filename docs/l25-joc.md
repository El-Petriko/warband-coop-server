# Lista cu 2 puncte din 29 decembrie 2026 (după Beta 1.6)

Stare (ramura `l25-joc`): scris și testat fără joc; **nimic încercat în joc**.

## 1. Armele de pe jos
**Întrebarea:** se pot ridica arme în timpul unei bătălii? Da, după codul motorului. Nici modul, nici serverul de scenă nu le interzic.
Cauza exactă a ceea ce a văzut El-Petriko **nu e dovedită**: jurnalele nu scriau nimic despre ridicări.

Regulile motorului (citite din executabile, aceleași pentru orice jucător):
- arma cade când se oprește corpul, la cel puțin 3 secunde după moarte, nu în clipa morții;
- butonul apare doar dacă jucătorul se uită la armă și e la cel mult 2,7 m de ea (măsurat de la ochi); serverul acceptă până la 3,5 m;
- personajul are nevoie de atributul sau skill-ul cerut de armă;
- armele căzute dispar după 180 de secunde.

În ambele bătălii pe câmp din jurnal, El-Petriko era călare (`IZ-CAL ... calare=1`). De pe cal, 2,7 m se ating greu; e bănuiala principală, nedovedită.

**Reparat:** în scenele comune (sate, orașe) serverul ștergea corpurile în fiecare secundă, înainte să le cadă armele. De aceea fugarul dintr-un manhunt nu lăsa niciodată arma.
Acum corpul lui rămâne (`coop_btl_no_corpses`, `module_coop_v46.py`). Bătăliile obișnuite nu aveau defectul acesta.

**Adăugat, ca data viitoare să se vadă cauza:**
- `coop_metrics_client.log`, la fiecare F apăsat în bătălie: `[COOP-PICK] things=<câte lucruri sunt pe jos> near_cm=<cel mai apropiat, de la picioare; -1 = niciunul> item=<care> mounted=<călare>`;
- jurnalul serverului de scenă, la fiecare ridicare: `[COOP] PICKUP: <jucător> took <armă> from the ground`.

**După luptă:** arma ridicată nu ajunge în inventarul permanent și nu îl schimbă. Echipamentul merge doar dinspre campanie spre scenă (`pl_<uid>_eq<k>`);
în cod nu există drumul invers. Bagajul de pe câmp schimbă arme doar în datele luptei respective.

## 2. Sunetul de quest terminat la întoarcerea pe hartă
**Cauza:** după o scenă, clientul își golește lista de questuri și o reface. În motor, fiecare operație de quest pornește sunetul ei, fără excepție:
un quest reușit se închide cu `complete_quest`, adică exact sunetul auzit. Beta 1.6 încerca să-l taie cu `stop_all_sounds`; în joc nu s-a tăiat.

**Reparat:** sunetele pornite de motor (`quest_completed` și celelalte patru) nu mai au fișier, cum avea deja `quest_taken`.
Aceleași fișiere stau în sunete noi, `coop_quest_*`, pe care clientul le pornește doar când serverul îi spune ceva nou. La refacerea listei nu pornește nimic.
Un quest încheiat cât jucătorul era într-o scenă se aude o dată, la întoarcere. Unul eșuat se închide fără sunet, ca în vanilla.
Lista, stările și notele din jurnalul de questuri se refac la fel ca înainte.

## De probat în joc
1. Cu un quest reușit, dar nepredat, intră și ieși de câteva ori dintr-un oraș: liniște, iar questul apare tot ca reușit.
2. Predă un quest: sunetul se aude o singură dată.
3. În bătălie, **pe jos**, așteaptă câteva secunde lângă un mort, uită-te la arma căzută și apasă F: o iei în mână. Apoi încearcă de pe cal.
4. După luptă, inventarul e cel dinainte.
5. Dacă nu merge, `[COOP-PICK]` arată de ce: `things=0` înseamnă că pe client nu există arme pe jos; `near_cm` mare înseamnă că e prea departe.

## Nesigur
- La prima intrare după actualizare se poate auzi o dată sunetul unui quest încheiat într-o scenă jucată cu Beta 1.6: salvarea îl ține încă drept „nespus”.
- Că un sunet fără fișier tace la toate operațiile se bazează pe `quest_taken`, care e așa în vanilla.

# Registrul copiilor, 25–26 decembrie 2026

Pentru evaluarea modului delegat (TODO #73).

| Data | Sesiune | Lucrare | Rezultat | Corecturi cerute |
|---|---|---|---|---|
| 2026-12-25 | wse2-proba (`local_1fbbeb68-579b-4f2d-a00f-d6e2803da9f7`) | proba WSE2 sub Proton | gata: `docs/proba-wse2.md` | 1 (testare fără om) |
| 2026-12-25 | wt-studiu (`local_15aa9a82-26f1-473b-b27e-c93c78521d35`) | studiul WarbandTogether | gata: `docs/studiu-warbandtogether.md` | 0 |
| 2026-12-25 | omerf-test (`local_2abbd01c-76b4-4529-a475-26920e35a82f`) | testul modului OmerF-CS | parțial: `docs/test-omerf.md`; server dovedit cu 1.1.5.8; clientul oprit de auto mode | 1 (continuare după acord) |
| 2026-12-25 | coop-l1-harta (`local_26b28a70-35fb-4a51-9d31-539eb595f767`) | L1, clientul pe hartă | blocat la cheia serială; clientul pornește: `docs/l1-client.md` | 0 (2 întrebări) |
| 2026-12-25 | coop-l1b-harta (`local_bf56318a-5bf2-4c27-8d6d-7124ab575849`) | restul lui L1: conectare, hartă, reintrare | gata, verificat și de principală: `docs/l1-client.md`; context la final 196k | 0 |
| 2026-12-25 | coop-l2-lupta (`local_6ab8fd2e-2091-469f-b2ab-b95cc06e1dad`) | L2, o luptă întreagă | parțial: serverele de luptă pornesc, nicio luptă încercată; oprit la 159k context: `docs/l2-lupta.md` | 0 |
| 2026-12-25 | coop-l2b-lupta (`local_c46745fd-127c-47b8-8dae-a39f1984de7a`) | restul lui L2: lupta în joc (al doilea și ultimul copil prevăzut) | lupta merge condusă manual; testul automat scris, netrecut; pauză pentru baterie | 0 |
| 2026-12-26 | coop-l2c-test | L2: testul automat al luptei | gata: `e2e_battle.sh` trecut de două ori la rând | 0 |
| 2026-12-26 | coop-l3-identitate | L3, partea fără joc (ramura `l3-identitate`) | gata, neunit; context la final 278k | 0 |
| 2026-12-26 | coop-l6-salvare | L6: salvare sigură, testul lansatorului, proba în joc | gata cu un jucător: `e2e_save.sh` trecut de două ori la rând; unit în `main` | 0 |
| 2026-12-26 | coop-l3-identitate (același copil) | proba în joc pentru L3 | gata: `e2e_two.sh` trecut de două ori la rând; unit în `main` | 0 |
| 2026-12-26 | coop-l7-distanta | L7, partea fără joc (ramura `l7-distanta`, pornită din `l6-salvare`) | în pauză, vezi Status | |
| 2026-12-26 | coop-l5-doi | L5: lupta în doi (ramura `l5-doi`) | cod gata; proba în joc în pauză, vezi Status | |
| 2026-12-26 | coop-l8-durata | L8: `tests/soak.sh`, întâi fără joc (ramura `l8-durata`, pornită din `l5-doi`) | în pauză, vezi Status | |
| 2026-12-25 | coop-l4-lansator (`local_f5d128d7-5c06-4fb6-a1fb-019d8fdcc514`) | L4, lansatorul Python | gata pe teste false, 11/11; neîncercat cu jocul: `docs/l4-lansator.md` | 0 |

La evaluare se compară, din transcrieri: contextul și costul sesiunii principale, costul copiilor, de câte ori a trebuit El-Petriko să deschidă un copil.

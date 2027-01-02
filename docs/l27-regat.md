# L27: știrile, regatul, questurile, meniurile de așezări

Trecut doar în memorie (scripturile compilate, fără joc). Modulul compilează. Nimic probat în joc sau în simulator.
`mod/tools/test_coop_phase_ab.py` întreg nu a fost rulat (rămâne la testarea mare); meniurile și scripturile din el ating zone schimbate aici.

| Bug | Stare | Cauza | De probat în joc |
|---|---|---|---|
| 1 | reparat | `display_log_message` scrie data în `s1`, iar textul știrii se compunea după | jaf, asediu, lord capturat: numele în jurnal la ambii |
| 4 | reparat | opțiunea de la poartă era „treabă a serverului” trimisă clientului, care nu o știe | Castel, „Request a meeting”: listă, lord, discuție, întoarcere |
| 23 | reparat (prin 4) | idem | predarea unei scrisori la un lord aflat în castel |
| 24 | reparat (numele); „failed” + „completed” e vanilla | titlul se completează din registre în clipa cererii; `abort_quest` din original dă ambele mesaje | abandonezi o scrisoare la ore după ce ai luat-o: numele apare |
| 51 | reparat | votul lorzilor dădea locul, iar cererea jucătorului se ștergea fără veste; meniului îi lipsea renunțarea la jurământ | ceri un castel, aștepți o zi: meniu cu „Accept” și „Renounce” |
| 13, 61 | reparat (din Warband Together, v54) | implicit un regat e „activ” (0) și are conducător trupa 0 | campanie nouă și lume veche: Reports și Notes fără „Player Kingdom N” |
| 26 | reparat | locul tău trecea drept neatribuit: jucătorul nu e trupa 0 | ministrul, după „make myself lord” |
| 27 | reparat | idem la mareșal | „replace myself as marshal” |
| 57 | reparat | nota jucătorului o scrie codul original, care știe soția doar pentru trupa 0; profilul nu se retrimitea la nuntă | Notes, personajul tău după nuntă: „Spouse: …” |
| 49, 68 | reparat | liniile coop se adăugau după „Leave...” (oraș, sat, tabără) | ordinea în oraș, cetate, sat, tabără |
| 20 | vanilla (de confirmat) | lista arată doar lorzii cunoscuți: agentul nu vorbise cu niciunul; jurnalul de joc era gol înainte de prima știre | vorbești cu un lord și deschizi lista; Game Log după o știre |
| doamna din castelul luat | vanilla | triggerul original mută doamnele o dată la 4 ore; `test claim` e instantaneu | după 4 ore de campanie nu mai e acolo |

## Pentru unire
- `module_dialogs.py`: trei linii în replicile ministrului (zona `l27-dialoguri`, dacă au atins aceleași replici).
- `module_scripts.py`, `game_get_troop_note`: un bloc pentru soția jucătorului.
- Text nou: `coop_profile_spouse` (tradus în `texts.json`).
- Mesaj nou de protocol: niciunul.

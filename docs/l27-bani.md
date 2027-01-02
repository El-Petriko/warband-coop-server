# L27: bani și inventar

Trecut doar în memorie (scripturile compilate, fără joc). Modulul compilează. Nimic probat în joc sau în simulator.

| Bug | Stare | Cauza | De probat în joc |
|---|---|---|---|
| 8 | nereparat | meniurile coop înlocuiesc fereastra de jaf cu luare automată (`coop_mnu_take_loot`); ce nu încape rămâne în grămada temporară și se pierde. Fereastra de jaf există doar pentru prada de luptă; pentru meniuri ar trebui grămadă pe server și fereastră la client (funcție nouă) | — |
| 14 | reparat | mesajul de livrare se trimitea și cu 0 | intrare la negustor fără negoț |
| 15, 35 | reparat | serverul recalcula coșul și lua totalul lui, nu cel afișat | cumperi și vinzi: suma plătită este cea afișată |
| 21 | nedovedit | „You lost” arată diferența față de ultima sincronizare, deci mai multe schimbări se adună într-un mesaj; nu se poate spune din jurnal unde s-au dus ceilalți 38 de denari | cazare plătită la oraș: mesajul și aurul |
| 22 | reparat („-0”); textul de la prețuri nereparat | semnul minus stătea fix în fața soldei; textul lung este desenat de fereastra de meniu a motorului (neschimbat) | raportul de buget fără soldă |
| 31 | reparat | după vânzarea în tavernă nu se trimitea punga | vinzi prizonieri în tavernă: aurul de sus |
| 33 | reparat | ferestrele pe care motorul nu le anunță (Inventory cu tasta I) nu trimiteau schimbările | pui coif din Inventory, `save`, `stop`, `resume` |
| 41 | nereparat | fereastra de ajutor este a motorului; modulul nu o cheamă | — |
| 43 | intenționat (L13), de confirmat | solda și veniturile se iau proporțional cu orele în care jucătorul a fost în joc în săptămâna aceea; cele 1928 de la 13 s după ieșire sunt pentru săptămâna jucată | — |
| 46 | reparat | după mesajul serverului cu motivul, clientul și tabla mai spuneau „Trade rejected” | doi cumpără același obiect: un singur mesaj de refuz |
| 64 | reparat | cartea nu se citește cu inteligență mică, dar mesajul nu spunea asta; cartea rămâne în bagaj | carte cu INT prea mic: mesajul |
| 67 | vanilla | `val_clamp 0 100` din original oprește ținta la 99, deci rândurile pot da cu până la câteva puncte peste total (50 −13 +24 +41 = 102, debit 3, „Recent events” −86) | — |
| stiva aruncată (WT) | reparat | aruncarea unei stive putea șterge una mai plină | arunci o stivă de mâncare parțială |
| împărțire la zero la jaf (WT) | reparat | sat fără producție și grupă de luptă dispărută | jaf într-un sat sărac |
| salarii față de buget | reparat | deschiderea raportului de buget ștergea reducerea pentru zilele în oraș, apoi plata era întreagă. Restul diferenței (74 în raport, 43–51 plătit) este reducerea din original | raport deschis după zile în oraș, apoi plata: aceeași sumă |

16 ține de `l27-trupa2`.

## Pentru unire
- `module_coop_constants.py`: constantă nouă `coop_market_told = 9`, stare nouă în răspunsul existent al coșului (4 biți). Mesaj nou de protocol: niciunul.
- `module_coop_v41.py`: `coop_budget_lines` păstrează `slot_party_coop_rest_days`.
- Test nou: `test_budget_report_keeps_the_days_in_a_town`. Testele care așteptau refuz 0 pentru un coș explicat așteaptă acum `coop_market_told`.

`mem.sh` întreg: 969 teste, 0 picate.

## De hotărât de El-Petriko
- 8: facem fereastră de jaf la sat (funcție nouă), sau rămâne luarea automată?
- 43: rămâne plata proporțională cu timpul petrecut în joc?

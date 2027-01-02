# L27: bani și inventar

Trecut doar în memorie (scripturile compilate, fără joc). Modulul compilează. Nimic probat în joc sau în simulator.

| Bug | Stare | Cauza | De probat în joc |
|---|---|---|---|
| 8 | reparat | meniurile coop luau prada automat; ce nu încăpea se pierdea. Acum grămada stă pe server (sloturi ale grupului) și se deschide fereastra de la prada de luptă | jaf de sat, provizii de la bătrân, vite tăiate: fereastra apare după meniu, iei o parte, bagaj plin, deconectare cu fereastra deschisă |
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

## Bugul 8: fereastra de jaf din meniuri

Toate locurile care cheamă `coop_mnu_take_loot` au fereastră și în original, deci o primesc toate: `village_loot_complete`, `village_take_food`, `village_infestation_removed`, `train_peasants_against_bandits_success`, vitele tăiate (cele 5 opțiuni „cattle_kill”), `bandit_lair`. `total_victory` are deja fereastra de după luptă.

Reguli: ce rămâne în fereastră la închidere se pierde (la bătrân rămâne în stocul lui); ce ai luat și nu mai are loc rămâne și fereastra se deschide din nou; după deconectare fereastra se reoferă la intrare; un jaf nou înlocuiește o grămadă nevăzută. Banii, relațiile și renumele nu s-au schimbat.

De văzut neapărat în joc: dacă fereastra se deschide bine peste hartă imediat după închiderea meniului (în memorie nu se poate proba).

## Pentru unire
- `module_coop_constants.py`: valori noi în răspunsurile existente: `coop_market_told = 9`, `coop_market_loot_menu = 10`; sloturi noi pe grup 2198–2343. Mesaj nou de protocol: niciunul (mesajul 118 cu bătălia 0 înseamnă grămada unui meniu).
- `module_coop_scripts.py`: potrivirea din `coop_server_recv_post_battle_loot` mutată în `coop_loot_match`; textul „Items added to your bags” scos din `texts.json`.
- `module_coop_v41.py`: `coop_budget_lines` păstrează `slot_party_coop_rest_days`.
- Test nou: `test_budget_report_keeps_the_days_in_a_town`. Testele care așteptau refuz 0 pentru un coș explicat așteaptă acum `coop_market_told`.

`mem.sh` întreg: 973 teste, 0 picate.

## De hotărât de El-Petriko
- 43: rămâne plata proporțională cu timpul petrecut în joc?

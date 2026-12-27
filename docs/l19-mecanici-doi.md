# L19: mecanicile din Native, în doi

Inventar scris 2026-12-27 pe `l13-decizii` (`007a5ce`). **Doar citit codul**: nimic construit, rulat sau văzut în joc.

## Rezumat
Toate cele 11 grupe; 218 din 218 meniuri și 91 din 91 questuri apar cel puțin cu numele. Grupele 10 și 11 sunt verificate mai superficial. Nimic nu a fost rulat: sunt **bănuieli din cod**, fiecare se dovedește întâi cu un test.
1. Mercenari dublați: o opțiune de dialog nu se verifică din nou la alegere (grupa 9); aceeași cauză ca la meniuri.
2. Satul eliberat de un prieten: questul celuilalt rămâne agățat (4.1).
3. Aceeași doamnă escortată de amândoi: un erou în două partide (4.2).
4. Regulile lumii care compară stăpânul doar cu `trp_player`: fiefurile jucătorilor tratate ca ale unui lord (grupa 5).
5. Pacea ridică asediul prietenului rămas în război (grupa 6).
6. Oferta de pace veche, acceptată târziu de regele absent (grupa 6).
7. Prizonier într-un castel luat de un NPC: nu e eliberat (grupa 7).
8. Bandiții de noapte ai lui J2 dispar, questul lui așteaptă (4.3).
9. Aceeași doamnă cerută de amândoi: cel care pierde rămâne cu questul (3.2).
10. Sat salvat de unul, apoi jefuit prin înfrângerea celuilalt (grupa 10).

## Cum se citește
- Fișiere coop: numele fără `module_coop_` și `.py` (`tournament:65` = `mod/module_system/module_coop_tournament.py:65`). `GM` = `module_game_menus.py`, `DLG` = `module_dialogs.py`, `ST` = `module_simple_triggers.py`, `TR` = `module_triggers.py`, `NS` = `module_scripts.py`.
- Teste: `T:123` = `mod/tools/test_coop_phase_ab.py:123`; celelalte, `tests/<nume>.py`. Un test citat **există**; nu a fost rulat acum.
- J1, J2: primul și al doilea jucător. „punte” = codul Native tradus la compilare și rulat pe server în numele jucătorului: meniurile prin `menus:353` (`_collect`), dialogurile prin `module_coop_dialogs.py`, declanșatoarele prin `life:89`.
- Celula „merge (cod)” = există linia de cod, fără test. „neverificat” = nu am găsit dovadă. **[presupus]** = deducție, nu fapt citit.
- Prioritate: **blochează** campania / **greșit** / **cosmetic** / „–” = nicio problemă găsită.

## 1. Turnire

| Mecanica | Native | Coop | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| Înscriere (`town_tournament`) | GM `town` → `join_tournament` | `menus:155`, `tournament:65`, `:144` | merge | merge | aceeași listă; pornește când sunt gata toți ori expiră timpul primului (`tournament:173-184`) | cine pleacă din oraș e șters (`tournament:158`) și nu îi ține pe ceilalți | T:11393, T:11408, T:11420 | – |
| Celălalt e în tavernă sau în luptă la start | nu există | `tournament:210-215` | – | – | pornește fără el, cu mesaj; turnirul orașului se consumă (`:229`) | absentul pierde turnirul | doar cod | cosmetic |
| Runde, echipe (`tournament_participants`, `tournament_withdraw_verify`) | GM:10115-10280 | `tournament:626`, `:826`, `:1003` | merge | merge | echipe trase la sorți: pot fi aliați sau adversari | cine pică din rețea iese din listă; ceilalți continuă | T:11501, T:11516, T:11559, T:11599 | – |
| Armele orașului | GM `town_tournament` | `tournament:21-60`, `:916` | merge | merge | la fel | – | T:11629, T:13942 | – |
| Pariu (`tournament_bet`, `tournament_bet_confirm`) | GM:10118, GM:10374; NS:35736 | `tournament:287-303`, `:330` | merge | merge | fiecare cu pariul lui (sloturi pe partidă), dar **cota e a orașului** | vezi greșeala 1.1 | T:11610 (un jucător) | greșit (mic) |
| Victorie (`town_tournament_won`) | GM:9993 și urm. | `v41:542` | merge | merge | câștigă unul singur | – | T:11501 | – |
| Înfrângere (`town_tournament_lost`, `town_tournament_won_by_another`) | GM | `tournament:304`, `:312`, `:814` | merge | merge | al doilea rămâne în arenă și joacă mai departe | – | T:11548 | – |
| Loc la ospăț după turnir | GM `town_tournament_lost` | `tournament:322-327`, `court:25` | merge (cod) | merge (cod) | fiecare cu dreptul lui | se șterge la finalul ospățului (`court:74`) | T:11908 | – |
| Nu e server de luptă liber | – | `tournament:222-229` | merge | merge | turnirul rămâne | – | T:11429 | – |

**Greșeli bănuite**
1. *Cota se schimbă sub al doilea jucător.* Arena arată câștigul cu cota citită la început (`tournament:547`, `$g_coop_tn_odds`), dar campania plătește cu cota orașului din acel moment (`:297`). J1 pică după ce a pariat: cota crește (`:308-309`), iar pariurile următoare ale lui J2 aduc altă sumă decât scrie în fereastră. Rezultat: diferență de bani mică, în favoarea lui J2.
2. *Pornirea consumă turnirul.* `:229` scoate turnirul dacă măcar unul a intrat; cel aflat în tavernă primește doar mesajul. Regulă nouă propusă: rămâne așa (vanilla: un singur turnir), dar mesajul de înscriere să ajungă și în scena orașului. Nu schimbă jocul.

**Scenarii de simulator, după risc**
1. Amândoi se înscriu, aceeași rundă, J1 pariază și pică, J2 pariază în runda următoare: suma arătată = suma plătită.
2. Amândoi ajung în finală în echipe diferite: exact un premiu, un `coop_tournament_won`, un `tn_lost`.
3. Amândoi în aceeași echipă, runda câștigată: trec amândoi; la 2 rămași, ultima rundă îi pune unul contra altuia.
4. J2 cade din rețea în mijlocul rundei: J1 își termină turnirul, J2 revine pe hartă cu armele lui.
5. J2 e în tavernă când pornește J1.
6. J1 iese prin „withdraw” între runde, J2 rămâne singur până la capăt.

## 2. Ospețe

| Mecanica | Native | Coop | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| Ospăț al regatului, vestea (`notification_player_kingdom_holds_feast`, `notification_player_feast_in_progress`) | GM; NS `decide_faction_ai` | `life:18-27`, coada `life:455` | merge (cod) | merge (cod) | fiecare cu coada lui | regate diferite: fiecare află de al lui [presupus: după `life:525`] | doar cod | – |
| Intrarea în sală (`cannot_enter_court`) | GM `town_castle` | `court:17-31` | merge | merge | fiecare după faima, nunta sau turnirul lui | doar cel cunoscut intră; prietenul necunoscut rămâne afară, ca în vanilla | T:11908 | – |
| Ospăț dat de jucător (`qst_organize_feast`) | DLG spouse; NS `decide_faction_ai` | `life:125-131`, `court:36` | merge | merge, **după** J1 dacă sunt în același regat | un singur ospăț pe regat; J1 e mereu primul (`court:41-49`) | gazda neconectată sau captivă nu e luată în seamă (`court:43`) | T:11927 | greșit (mic) |
| Cămara gospodăriei | `trp_household_possessions` | `court:88-111` | merge | merge | fiecare cu cufărul locului lui | fără loc propriu: cade pe trupa comună (vezi 2.2) | T:11939 | greșit (mic) |
| Sfârșitul ospățului, faima gazdei | NS `faction_conclude_feast` | `court:67-84`, `life:375` | merge | merge | o singură gazdă pe loc | gazda absentă la final primește totuși evenimentul (rulează pe partidă, `court:77`) | T:11952 | – |
| Celălalt jucător, invitat | nu există | aceeași regulă ca la intrare, `court:17` | – | – | invitatul intră după faimă sau rudenie; **nu există invitație de la gazdă** | prieten cu faimă sub 125 din alt regat: ușa închisă | doar cod | greșit (mic) |
| `notification_feast_quest_expired` | GM | `life:18-27` | merge (cod) | merge (cod) | separat | – | doar cod | – |
| Masă, dans, toast, skanderbeg | nu există | `v44`, `v45` | merge | merge | gândite pentru doi | cine pleacă la mijloc încheie | T:12471, T:12675, T:12903, T:12974 | – |

**Greșeli bănuite**
1. *Gazda respinsă la ușă de prieten.* `court:17-31` nu întreabă dacă ospățul e dat de un jucător. Propunere, aproape de vanilla: cât ține ospățul unui jucător, celălalt intră fără condiția de faimă. Nu schimbă jocul.
2. *Prioritate fixă.* `cf_coop_feast_wish` se oprește la prima partidă; J2 așteaptă cât timp J1 are questul activ, chiar dacă regatul nu poate ține ospățul lui J1 [presupus]. Propunere: cine a cerut primul.
3. *Cămara fără castel.* `coop_larder` întoarce trupa comună dacă jucătorul nu are niciun loc (`court:92`, `reg1 = -1`): doi jucători căsătoriți, fără castel, ar vedea aceeași cămară [presupus: dialogul poate fi deschis fără loc].

**Scenarii de simulator, după risc**
1. J1 dă ospăț, J2 (alt regat, faimă 60) vine la ușă.
2. Amândoi vasali la același rege, amândoi cu `organize_feast`: se țin pe rând, fiecare quest se încheie o dată.
3. Gazda se deconectează în timpul ospățului și revine după: faima vine o dată.
4. Amândoi căsătoriți fără castel vorbesc cu soția despre provizii: cămările nu se amestecă.
5. Regatul lui J1 intră în război în timpul ospățului lui.

## 3. Curtare și nuntă

| Mecanica | Native | Coop | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| Vizita la doamnă (`garden`, `notification_lady_requests_visit`, quest `visit_lady`) | GM:13690, GM:13784; ST:276-312 | `menus:310`, `v41:1330`, `life:103` | merge (cod) | merge (cod) | fiecare cu doamna lui (`slot_troop_coop_love_interest`) | aceeași doamnă: `slot_lady_last_suitor` e comun, îl scrie ultimul | doar cod | neverificat |
| Relația cu doamna, poeziile | NS `courtship_poem_reactions` | `dialogs:160-163` (`_PERSONAL`) | merge | merge | separate | – | T:1572; `logic_life.py:97` | – |
| Permisiunea tatălui, rivali | DLG:11469, 16727, 16871 | punte | neverificat | neverificat | celălalt jucător **nu apare ca rival**: dialogurile caută doar lorzi cu `slot_troop_love_interest_1` | vezi 3.1 | nimic | greșit (mic) |
| Duel pentru doamnă, cu rivalul, pentru insultă, denunț | GM:3687-3715; `mt_duel_with_lord` | `life:355-364`, `life:366` | merge | merge | fiecare cu duelul lui | rivalul e deja în luptă sau prizonier la celălalt: neverificat | T:10958 | – |
| Cererea (`formal_marriage_proposal`, `obtain_liege_blessing`) | DLG:11406, 17574 | punte, `life:251` | neverificat | neverificat | – | aceeași doamnă: vezi 3.2 | `cf_coop_can_marry` T:1539 | greșit |
| Logodnă, ospățul de nuntă (`wed_betrothed`, `notification_player_wedding_day`) | NS:24337-24341 | `v41:1570-1590` | merge | merge | fiecare află de nunta lui, indiferent cine ține questul în motor | celălalt e invitat în biserică | T:12555, T:12765 | – |
| Nunta (`mt_wedding`) | NS:41849 | `dialogs:277`, `dialogs:354`, `scripts:12908`, `v44:859-1022` | merge | merge | două nunți deodată în locuri diferite: neverificat | mirele pleacă la mijloc: tratat | T:12555-12664, T:12823 | – |
| Mireasă jucător (`wed_betrothed_female`) | DLG:4978 | `life:130`, `life:188`, `court:51` | merge | merge | – | – | T:12617; `logic_life.py:84` | – |
| Fuga cu doamna (elopement) | DLG:15923 | punte | neverificat | neverificat | neverificat | – | nimic | – |
| Căsătorie între cei doi jucători | nu există | nu există; `scripts:12897` nu o interzice explicit | lipsește | lipsește | – | propunere: lipsește, ca în vanilla | nimic | – |

**Greșeli bănuite**
1. *Doamna nu știe că o curtează amândoi.* Rivalii din dialoguri sunt doar lorzii jocului. Propunere: nimic special; cine se logodește primul o ia, iar celălalt primește vestea. Nu schimbă jocul.
2. *Pierzătorul rămâne cu questul.* `scripts:12886-12905` oprește a doua nuntă, dar la nunta lui J1 (NS:41849 rulează în numele lui J1) se închid doar `visit_lady` și `duel_courtship_rival` ale lui J1 (NS:41931-41946). La J2, `visit_lady` și `formal_marriage_proposal` pentru aceeași doamnă rămân deschise până expiră. Nu am găsit o linie care să le închidă.
3. *Drept de domnie în plus la nuntă.* Native dă 15 (NS:41917-41920), iar coop adaugă încă 5 și 10 faimă (`scripts:12922-12926`). Propunere: rămâne doar valoarea Native. Dacă ambele linii rulează la aceeași nuntă nu am urmărit până la capăt.

**Scenarii de simulator, după risc**
1. Amândoi au `formal_marriage_proposal` pentru aceeași doamnă; J1 se însoară; questul lui J2 se închide, J2 află.
2. J1 logodit cu doamna, J2 cere aceeași doamnă tatălui ei: refuz, fără erori.
3. Amândoi logodiți cu doamne diferite din același regat: două nunți, un singur ospăț pe rând.
4. Logodnicul e prizonier sau deconectat când începe ospățul.
5. Doi jucători se duelează cu același lord în aceeași zi.

## 4. Questuri

**Cum ține coop questurile.** Primul jucător care ia questul îl are în motor; următorii, în sloturile questului (`quests:94`, `:110`, `:132`). Termenele și „nu mai da din nou” ale celorlalți: `quests:521`. Declanșatoarele Native rulează pentru fiecare jucător prin `life:89-290`.
**Riscul comun:** codul lumii care întreabă `check_quest_active` vede doar questul primului. De asta coloana J2 e cea importantă.
**EQ** = `EveryQuestTests` (`tests/logic_quests.py:241`): fiecare quest luat de J1, de J2 și de amândoi, apoi predat, expirat, abandonat; al celuilalt rămâne. Dovedește **evidența** questului, nu și drumul lui pe hartă.
„merge” fără altă notă = evidența (EQ); „flux” = pașii questului.
Unul absent: termenele curg și pentru cel deconectat (T:1741, `quests:521`).

### De la lorzi

| Quest | Native (`module_quests.py`; prima replică în DLG) | Coop pentru flux | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| `deliver_message` | 15; DLG:10186 | punte | merge | merge | fiecare cu scrisoarea lui | destinatar capturat: neverificat | EQ; T:1592 | – |
| `deliver_message_to_enemy_lord` | 18; DLG:10204 | punte | merge | merge | la fel | – | EQ; flux: doar cod | – |
| `raise_troops` | 21; DLG:13823 | punte | merge | merge | separat | – | EQ; flux: doar cod | – |
| `escort_lady` | 24; DLG:14549; GM:5622; NS:18280 | `life:138`, `menus:478` | merge | merge | **aceeași doamnă în două partide** dacă același tată dă questul amândurora (NS:18288-18290 ia ultima fiică) | vezi 4.2 | EQ; flux: doar cod | greșit |
| `deal_with_bandits_at_lords_village` | 42; DLG:21366; GM:7845; NS:32276 | punte; NS:32290 | merge | merge | același sat: cel care nu luptă rămâne cu questul | vezi 4.1 | EQ | greșit |
| `collect_taxes` | 45; DLG:13852; GM:7642 | punte de meniuri; NS:32292 | merge | merge | fiecare cu încasarea lui [presupus în același sat] | – | EQ; T:1267; `logic_quests.py:314` | – |
| `meet_spy_in_enemy_town` | 87; DLG:6363, DLG:15162-15195; NS:18205 | punte; niciun cod coop propriu pentru spionul de pe stradă (`walkert_spy`) | merge | merge | tipul trecătorului e al orașului, deci comun [presupus] | flux neverificat: spionul trebuie găsit în scena orașului | EQ; flux: nimic | neverificat |
| `hunt_down_fugitive` | 48; DLG:13952; GM:7568 | `v41:122`, `v41:782` | merge | merge | același sat: luptă separată | – | EQ; T:5752 | – |
| `kill_local_merchant` | 57; DLG:6458 | `life:143`, `v41:131-140` | merge | merge | separat | – | EQ; flux: doar cod | – |
| `bring_back_runaway_serfs` | 60; DLG:6711; TR:520 | `life:113`, `dialogs:61` | merge | merge | partidele de șerbi ale fiecăruia | le poate bate celălalt: neverificat | EQ; flux: doar cod | – |
| `follow_spy` | 63; DLG:6629; TR:1024 | `life:114`, `dialogs:61` | merge | merge | spionul fiecăruia | la fel | EQ; flux: doar cod | – |
| `capture_enemy_hero` | 66; DLG:7250; NS:25498 | `life:201` | merge | merge | un lord prins e al celui care îl ține | pacea îl anulează la amândoi | EQ; `logic_quests.py:297` | – |
| `lend_companion` | 69; DLG:9969; ST:4176 | `life:244` | merge | merge | companionul fiecăruia | – | EQ; flux: doar cod | – |
| `collect_debt` | 72; DLG:6422 | punte | merge | merge | separat, chiar cu același datornic | – | EQ; flux: doar cod | – |
| `incriminate_loyal_commander` | 81; DLG:6334; TR:471 | `life:112`, `life:176` | merge | merge | separat | același comandant ales de ambii: neverificat | EQ; `logic_life.py:47-62` | – |
| `capture_prisoners` | 90; DLG:13734; NS:25485 | `life:201` | merge | merge | separat | pacea îl anulează | EQ; `logic_quests.py:297` | – |
| `lend_surgeon` | 102; DLG:6209; NS:3248 | punte | merge | merge | – | la J2, un lord învins cu chirurgul lui nu închide questul (NS:3248 vede doar motorul; limită cunoscută din L14) | EQ | greșit (mic) |
| `persuade_lords_to_make_peace` | 183; DLG:10026; NS:25513, NS:35196 | `life:207` | merge | merge | separat | lordul prins pentru questul lui J2 **poate evada** (NS:35196 vede doar motorul) | EQ | greșit (mic) |

### Din armată

| Quest | Native (`module_quests.py`; prima replică în DLG) | Coop pentru flux | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| `follow_army` | 110; DLG:6827; ST:3299 | `life:228`, `life:95` | merge | merge | amândoi în aceeași armată | un jucător mareșal: T:13156 | EQ; T:13156 | – |
| `report_to_army` | 113; DLG:6906; GM:12403 | `life:96`, `life:262` | merge | merge | fiecare cu chemarea lui | – | EQ; flux: doar cod | – |
| `deliver_cattle_to_army` | 118; DLG:6811; ST:3396 | `life:162` | merge | merge | cireada fiecăruia | – | EQ; `logic_quests.py:123` | – |
| `join_siege_with_army` | 121; NS:20481, NS:24440; GM:5435 | `life:239` | merge | merge | – | după cădere, `follow_army` nu repornește singur la J2 (`life:238`) | EQ | cosmetic |
| `scout_waypoints` | 127; DLG:6841; ST:3596 | `life:98` | merge | merge | separat | – | EQ; flux: doar cod | – |

### De la doamne, duel, nuntă

| Quest | Native (`module_quests.py`; prima replică în DLG) | Coop pentru flux | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| `rescue_lord_by_replace` | 137; DLG:5314; NS:35359, NS:39203 | `life:215`, NS:35388 | merge | merge | același prizonier: cine îl scoate primul închide și questul celuilalt | – | EQ; `logic_quests.py:305` | – |
| `deliver_message_to_prisoner_lord` | 140; DLG:10225; NS:35363 | `life:215`, NS:35388 | merge | merge | la fel | – | EQ; `logic_quests.py:305` | – |
| `rescue_prisoner` | 286; DLG:2285; NS:18999 | `life:215` | merge | merge | la fel; questul așteaptă discuția | – | EQ; `logic_life.py:68` | – |
| `duel_for_lady` | 145; DLG:2368; GM:3687 | `life:356` | merge | merge | separat | – | EQ; T:10958 | – |
| `duel_courtship_rival` | 149; DLG:5172; GM:3695 | `life:356` | merge | merge | separat | vezi 3.2 | EQ; T:10958 | – |
| `duel_avenge_insult` | 154; DLG:5124; GM:3703 | `life:356` | merge | merge | separat | – | EQ; T:10958 | – |
| `visit_lady` | 228; DLG:16095; GM:13759; ST:276 | `life:103` | merge | merge | separat | vezi 3.2 | EQ; flux: doar cod | greșit (mic) |
| `formal_marriage_proposal` | 231; DLG:11406; GM:13813 | `life:251` | merge | merge | aceeași doamnă: vezi 3.2 | – | EQ; flux: doar cod | greșit |
| `wed_betrothed` | 237; DLG:6264; NS:24337; ST:3094 | `v41:1570` | merge | merge | separat | – | EQ; T:12555 | – |
| `wed_betrothed_female` | 240; DLG:4978; NS:24343 | `life:130` | merge | merge | separat | – | EQ; T:12617 | – |

### Din oraș (starostele negustorilor)

| Quest | Native (`module_quests.py`; prima replică în DLG) | Coop pentru flux | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| `move_cattle_herd` | 164; DLG:22262; ST:3186 | `life:156-161` | merge | merge | cireada fiecăruia | – | EQ; `logic_quests.py:102, 114` | – |
| `escort_merchant_caravan` | 167; DLG:23083; TR:1194 | `life:115-117`, `life:148`, `dialogs:692` | merge | merge | caravana fiecăruia | – | EQ; `logic_quests.py:321` | – |
| `deliver_wine` | 170; DLG:19882 | punte, `dialogs:61` | merge | merge | datoria e pe jucător | – | EQ; flux: doar cod | – |
| `troublesome_bandits` | 173; DLG:22337; TR:1224 | `life:152`, `dialogs:307` | merge | merge | bandiții învinși se numără pe jucător | bandiții lui J1 bătuți de J2: „altcineva”, ca în vanilla | EQ; flux: doar cod | – |
| `kidnapped_girl` | 177; DLG:22300; TR:1246; GM:5635 | `life:118`, `life:169`, `defense:893` | merge | merge | aceeași trupă `trp_kidnapped_girl` la ambii; se numără pe partidă | neverificat | EQ; `logic_quests.py:169` | – |
| `deal_with_looters` | 189; DLG:22131; NS:33807 | `dialogs:307` | merge | merge | numărate pe jucător; tâlhari în plus apar doar pentru questul din motor (NS:33807) | puțini tâlhari pentru J2 | EQ; flux: doar cod | cosmetic |
| `deal_with_night_bandits` | 192; DLG:22113; GM:8096; ST:2771 | `v41:1255-1275` | merge | merge, **dar pot dispărea** | bandiții orașului sunt unici | vezi 4.3 | EQ; T:10843 | greșit |
| `raid_caravan_to_start_war` | 84; fără replică în DLG; NS:34902 | – | nu se dă nicăieri | la fel | – | – | EQ; `logic_quests.py:328` | – |
| `track_down_bandits` | 267; DLG:1492; TR:90; GM:4449 | `life:154` | merge | merge | aceeași bandă posibilă: neverificat | – | EQ; flux: doar cod | – |
| `retaliate_for_border_incident` | 274; DLG:20133; NS:19039 | punte | nu se poate termina nici în vanilla (L14) | la fel | – | – | EQ | – |
| `cause_provocation` | 282; DLG:6383; NS:25127 | `life:163` | merge | merge | un război pornit de unul închide questul celuilalt | – | EQ; `logic_quests.py:160` | – |
| `destroy_bandit_lair` | 290; DLG:6170; GM:14115 | `world:752`, `life:382` | merge | merge | toți cei trimiși la același bârlog îl termină | – | EQ; `logic_quests.py:139` | – |

### Din sat

| Quest | Native (`module_quests.py`; prima replică în DLG) | Coop pentru flux | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| `deliver_grain` | 200; DLG:24180 | punte | merge | merge | separat | – | EQ; flux: doar cod | – |
| `deliver_cattle` | 203; DLG:23631; ST:3536 | `life:162` | merge | merge | nu ia vitele prietenului | – | EQ; T:1639; `logic_quests.py:123` | – |
| `train_peasants_against_bandits` | 206; DLG:24282; GM:7654; ST:3578 | punte de meniuri; NS:32294 | merge | merge | același sat: neverificat | – | EQ; T:5468, T:5505 | – |
| `eliminate_bandits_infesting_village` | 217; DLG:21365; GM:7839; NS:32264 | punte; NS:32288 | merge | merge | **același sat: cel care nu luptă rămâne cu questul** | vezi 4.1 | EQ | greșit |

### Regat și restul

| Quest | Native (`module_quests.py`; prima replică în DLG) | Coop pentru flux | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| `join_faction` | 246; DLG:4842; GM:12513 | punte, `v41:1580` | merge | merge | separat | vezi grupa 6 | EQ; flux: grupa 6 | – |
| `rebel_against_kingdom` | 251; DLG:1732; NS:40865; ST:3834 | `life:133`, `v41:807` | merge | merge | vezi grupa 6 | – | EQ; T:11255 | – |
| `consult_with_minister` | 256; DLG:3250; GM:13650 | punte | merge | merge | fiecare cu ministrul lui | – | EQ; T:1400 | – |
| `organize_feast` | 258; DLG:7292; NS:41475 | `life:127` | merge | merge | vezi grupa 2 | – | EQ; T:11927 | – |
| `resolve_dispute` | 259; DLG:3251; NS:19376 | punte | merge | merge | separat | – | EQ; flux: doar cod | – |
| `offer_gift` | 260; DLG:3336; NS:19436 | punte | merge | merge | separat | – | EQ; flux: doar cod | – |
| `denounce_lord` | 261; DLG:5098; NS:19201; GM:3711 | `life:356` | merge | merge | separat; efectul politic e al regatului | același lord: neverificat | EQ; T:10958 | – |
| `intrigue_against_lord` | 262; DLG:7436; NS:19231 | punte | merge | merge | la fel | – | EQ; flux: doar cod | – |

### Fără efect asupra coop

| Questuri | De ce |
|---|---|
| `screen_army` (124), `obtain_liege_blessing` (234), `track_down_provocateurs` (271) | nicio replică în DLG; [presupus: nici vanilla nu le dă] |
| `collect_men`, `learn_where_merchant_brother_is`, `save_relative_of_merchant`, `save_town_from_bandits` (398-410) | prologul cu negustorul, sărit prin decizie (R9 din `l14-singleplayer.md`) |
| `blank_quest_2` … `blank_quest_27` | locuri goale în Native |
| `quests_end` | marcaj de sfârșit |

**Greșeli bănuite**
1. *Satul eliberat de prieten blochează questul celuilalt.* Meniul de după luptă ajunge doar la cel care a pornit-o: `menus:1720-1757` cere `slot_party_coop_mnu_fight > 0`. Eliberarea satului (`scripts:19645`) nu atinge niciun quest. Dacă J2 ține questul în sloturi, NS:32288-32290 se oprește la „al doilea deținător” și nu mai face nimic: questul nu are termen (DLG:21372-21376) și satul nu mai poate fi atacat de bandiți cât questul e activ. J2 îl poate doar abandona [presupus]. Același lucru pentru `deal_with_bandits_at_lords_village` (are termen de 30 de zile, NS:18481).
   Regula propusă: satul eliberat termină questul tuturor celor care îl aveau, ca la bârlog (`world:752`). Aproape de vanilla, nu schimbă jocul.
2. *Aceeași doamnă escortată de amândoi.* `escort_lady` alege fiica după tată, fără să verifice dacă e deja pe drum. Doamna e erou: ar fi în două partide. Propunere: al doilea nu primește questul cât timp doamna e în partida altui jucător.
3. *Bandiții de noapte ai lui J2 dispar.* ST:2771 îi păstrează doar pentru questul din motor; altfel dispar cu 20% șansă la fiecare trecere (ST:2795-2807) și revin cu 3%. Dacă îi bate J1, orașul rămâne gol și questul lui J2 așteaptă. Propunere: ST:2771 să întrebe și `cf_coop_quest_record_has`.
4. *Țăranul din tavernă.* `scripts:5285` și `dialogs:1295` ascund „fermierul din satul cu bandiți” când **oricine** are questul în motor: J2 nu îl mai vede. Propunere: întrebarea pusă pentru jucătorul care intră.
5. *Lordul din pacea negociată evadează la J2* (NS:35196) și *chirurgul împrumutat de J2* (NS:3248): lumea vede doar questul din motor.

**Scenarii de simulator, după risc**
1. Amândoi au `eliminate_bandits_infesting_village` pentru același sat; J1 luptă singur; apoi invers; apoi luptă împreună. Ambele questuri se închid.
2. J2 ține `deal_with_night_bandits`, J1 are alt quest în motor sau îi bate primul; trec 30 de zile.
3. Același lord dă `escort_lady` amândurora: doamna e într-o singură partidă.
4. J1 are questul cu satul, J2 intră în tavernă: fermierul e acolo.
5. J2 ține `persuade_lords_to_make_peace` și are un lord prizonier 30 de zile: nu evadează.
6. Amândoi antrenează țăranii aceluiași sat în aceeași zi.
7. Amândoi strâng taxele aceluiași sat; revoltă la unul.
8. Fiecare quest din tabele cu „flux: doar cod”: J2 îl duce de la replică la premiu, cu J1 având deja același quest.
9. Fata răpită: ambii o au, unul e prins de bandiți pe drum.

## 5. Fiefuri

| Mecanica | Native | Coop | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| Cerere după cucerire | DLG / GM `give_center_to_player` | `v41:1378` (`coop_fief_question`), `coop_fief_ask` | merge | merge | regele jucător hotărăște pentru vasalul jucător | rege absent: după 3 zile locul rămâne al cuceritorului | T:10777, `logic_fiefs:160-166` | – |
| Vasal la rege NPC cere locul | DLG | `v41:1409` | merge | merge | neverificat când cer amândoi același loc | – | T:10807 | – |
| Dăruire unui lord | DLG | punte | merge | merge | – | – | `logic_fiefs:120-163` | – |
| Acordare / refuz (`requested_castle_granted_*`, `give_center_to_player_2`) | GM | `life:18-27` | merge (cod) | merge (cod) | fiecare cu coada lui | opțiune veche oprită dacă locul are stăpân (`w10`, `_FIEF_OPEN`) | `tests/logic_menus_two.py` | – |
| Temnița propriului loc | GM | `v41:606` | merge | merge | – | prietenul nu scoate oameni pe la spatele stăpânului | `logic_fiefs:59-74` | – |
| Construcții (`center_manage`, `center_improve`) | GM | punte, `coop_built` | merge (cod) | merge (cod) | fiecare în locul lui | absentul e anunțat mai târziu | `logic_fiefs:177` | – |
| Raport de loc (`center_reports`) | GM | punte | merge | merge | separat | – | `logic_fiefs:210-213` | – |
| Loc asediat / sat jefuit / pierdut (`notification_center_under_siege`, `_village_raided`, `_village_raid_started`, `_center_lost`, `_sortie_possible`) | GM | `life:18-27`, `coop_siege_tell` | merge (cod) | merge (cod) | fiecare de ale lui [presupus] | absent: coadă | doar cod | – |
| Curte și ministru (`establish_court`, `notification_court_lost`) | GM; ST | sloturi pe regat (`constants:642,683`), `life:102` | merge | merge | curtea e a regatului, nu a jucătorului | vasalul nu o mută [presupus] | T:1391, T:1400 | – |
| Reguli de lume care întreabă `slot_town_lord == trp_player` | ST:487,557,1582,2642,2907,3207,3336; NS:22365,22699,23304,23651,26169,31621,34263,35411,47374 | stăpânul jucător este `trp_coop_player_NN` | neverificat | neverificat | – | – | fără dovadă | greșit (de verificat) |

**Greșeli bănuite**
1. *Locurile jucătorilor tratate ca ale unui lord oarecare.* ST:487 și ST:557 exclud doar `trp_player` („center does not belong to player”); în coop stăpânul e `trp_coop_player_NN`, deci ce face lumea automat pentru locurile NPC se poate face și în locurile jucătorilor [presupus: n-am urmărit dacă blocurile sunt înlocuite de `life`]. Invers, ST:1582, 2642, 3207, 3336 (efecte doar pentru jucător) pot să nu ruleze deloc.
2. *Invers la odihnă:* ST:2907 `neg ... trp_player` pe `$g_last_rest_center`: odihna în propriul castel poate fi taxată [presupus].

**Scenarii, după risc**
1. J2 stăpânește sat și castel, trec 4 săptămâni: rente, taxe, garnizoană, construcții, ce face lumea singură în ele (compară cu un loc de lord).
2. J2 doarme 2 zile în castelul lui și în al lui J1: cât plătește.
3. Amândoi cer același castel de la rege NPC.
4. J1 rege, deconectat, J2 cucerește: după 3 zile locul e al lui J2.
5. Locul lui J2 asediat cât e deconectat: la revenire primește vestea o dată.

Meniuri: `requested_castle_granted_to_player`, `requested_castle_granted_to_player_husband`, `requested_castle_granted_to_another`, `requested_castle_granted_to_another_female`, `give_center_to_player`, `give_center_to_player_2`, `enter_your_own_castle`, `center_manage`, `center_improve`, `center_reports`, `establish_court`, `notification_court_lost`, `notification_center_under_siege`, `notification_village_raided`, `notification_village_raid_started`, `notification_center_lost`, `notification_sortie_possible`, `coop_fief_ask`, `coop_fief_got`, `coop_fief_other`, `coop_fief_lords`, `coop_built`.

## 6. Regat

| Mecanica | Native | Coop | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| Mercenar (contract, soldă, expirare `oath_fulfilled`) | DLG; GM | `scripts` `server_mercenary_pay/_expiry`, `life:92` | merge | merge | fiecare contract separat | – | T:6831, T:6867, `logic_realm:120` | – |
| Vasal la rege NPC | DLG | punte | merge | merge | pot fi în regate dușmane | pace: regatele nu o fac în spatele jucătorului | T:6554, T:6578, T:10255-11255 | – |
| Invitații (`invite_player_to_faction*`) | ST:1700-1711 | `life:94` | merge (cod) | neverificat | neverificat dacă vasalul prietenului mai e invitat | – | doar cod | – |
| Un jucător vasalul celuilalt | nu există | `peer` rând 9, `coop_peer_pledge_request` | merge | merge | gândit pentru doi | cere acceptare; absent: nu se poate | T:6797, T:6545 | – |
| Mareșal (`marshall_selection_candidate_ask`, `notification_relieved_as_marshal`) | GM; ST | `v41` `cf_coop_marshal_state`, `life:120` | merge | merge | unul pe regat; regele jucător îl numește pe prieten | 48 h absent sau prizonier: eliberat din funcție | T:11089, T:11117 | – |
| Questuri din armată (`kingdom_army_*`) | GM | `life:96`, `_not_himself` | merge (cod) | merge (cod) | mareșalul jucător nu se cheamă pe sine | – | doar cod | – |
| Regat propriu | GM `notification_player_faction_active` | `v41:990`, `scripts:12683` | merge | merge | fiecare are locul lui de regat; pot fi două | unirea: `v41:393` | T:6645, T:11143 | – |
| Căderea regatului | GM `notification_faction_defeated`, `_player_faction_deactive`, `_oath_renounced_*` | `coop_realm_lost` | merge | merge | toți slujitorii sunt liberi | așteaptă pe cel absent | T:10830, T:11207, T:11215 | – |
| Ofertă de pace (`question_peace_offer`) | GM:12596 | `v41:1561` doar la regele jucător | merge (cod) | merge (cod) | vasalul nu e întrebat | rege absent: rămâne în coadă, poate fi veche | doar cod | greșit |
| Ministru (curte, teme, numire `minister_confirm`) | DLG; GM:13036 | punte, `dialogs:1258`, `menus:356` | merge | merge | ministru pe regat | vorbit de la distanță `life:936` | T:1391, T:1400 | – |
| Soli și misiuni de companioni (recunoaștere, pace, sprijin) | DLG; TR:1376-1500 | punte; `life:108-109` | neverificat | neverificat | neverificat: același lord curtat pentru doi pretendenți | întoarcerea: conversație pe hartă, a fiecăruia | fără test găsit | greșit (de verificat) |
| Pretendenți / rebeliune | DLG | `v41:798-900` | merge | merge | doi susținători ai aceluiași pretendent: tronul o singură dată | – | `logic_realm:37-50`, T:11227, T:11255 | – |
| Inculpare, lord dezertat (`notification_treason_indictment`, `_lord_defects`) | GM | `life:544`, `coop_lord_left` | merge | merge | regele jucător aude | – | `logic_realm:81-92` | – |
| Sfat politic (`notification_player_faction_political_issue_resolved*`, `_should_consult`) | GM | `life:18-27` | merge (cod) | merge (cod) | opțiuni fără condiție pe stare comună (`w10`) | – | doar citit | greșit (mic) |
| Redenumire regat, steag (`action_rename_kingdom`, `action_modify_banner`) | GM `camp_action` | ascunse (`menus` `_HIDE`); numele prin `server_rename_kingdom` | neverificat | neverificat | – | – | doar cod | cosmetic |

**Greșeli bănuite**
1. *Pacea și asediul prietenului.* `scripts:25425-25431` ridică asediul după facțiunea celui care îl ține; prietenul rămas în război nu e căutat (deja în `w10`, netestat).
2. *Oferta de pace veche.* `v41:1561-1565` pune meniul în coadă fără termen; regele absent poate accepta după ce războiul s-a schimbat; `_AS_DRAWN`/reverificarea nu ajută, opțiunea are condiție goală (GM:12596 și urm.).
3. *Pretendent „liber”.* `cf_coop_rebel_free` (`v41:798`) pică dacă vreun jucător susține deja pretendentul; apelantul nu a fost găsit în `module_coop_*.py`, efectul asupra lui J2 e neverificat.
4. *Invitații către cuplul rege-vasal* [presupus]: ST:1700 rulează pe jucător (`life:94`); de văzut că vasalul lui J1 nu primește invitație de la un rege NPC.

Regulă propusă pentru rege + vasal: regele hotărăște pacea, războiul, curtea, ministrul; vasalul primește doar vestea (vanilla: nu schimbă jocul). Pace fără vasal întrebat: la fel.

**Scenarii, după risc**
1. J1 asediază, J2 e în alt regat în război cu locul; J1 face pace: asediul lui J2 rămâne.
2. J1 rege, J2 vasal: pace, război, fief, mareșal, ospăț; J2 pleacă din vasalitate cu fief.
3. J1 rege deconectat: ofertă de pace, război nou, revine și apasă „Accept”.
4. Amândoi trimit companioni ca soli / pentru sprijin în aceeași zi; fiecare se întoarce la stăpânul lui.
5. J1 susține un pretendent, J2 vrea același, apoi unul rival.
6. J1 vasal la Swadia, J2 la Vaegiri, se întâlnesc în aceeași bătălie, apoi trec în același regat.
7. J2 mercenar al regatului lui J1: solda, expirarea, `oath_fulfilled`.
8. J2 mareșal cade prizonier; după 48 h se numește altul, apoi e eliberat.

Meniuri: `leave_faction`, `oath_fulfilled`, `marshall_selection_candidate_ask`, `notification_relieved_as_marshal`, `invite_player_to_faction_without_center`, `invite_player_to_faction`, `invite_player_to_faction_accepted`, `question_peace_offer`, `notification_truce_expired`, `notification_casus_belli_expired`, `notification_border_incident`, `notification_lord_defects`, `notification_treason_indictment`, `notification_player_faction_active`, `minister_confirm`, `notification_player_faction_deactive`, `notification_one_faction_left`, `notification_oath_renounced_faction_defeated`, `notification_troop_left_players_faction`, `notification_troop_joined_players_faction`, `notification_war_declared`, `notification_peace_declared`, `notification_faction_defeated`, `notification_rebels_switched_to_faction`, `notification_player_faction_political_issue_resolved`, `..._resolved_for_player`, `notification_player_should_consult`, `faction_orders`, `faction_relations_report`, `lord_relations`, `kingdom_army_quest_report_to_army`, `kingdom_army_quest_messenger`, `kingdom_army_quest_join_siege_order`, `kingdom_army_follow_failed`.

## 7. Captivitate

| Mecanica | Native | Coop | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| Prins de o armată (`total_defeat`, `captivity_start_*`, `*_taken_prisoner`) | GM | `menus:1820-1860`, `:1925-1945` | merge | merge | ambii la același lord: fiecare cu marcajul lui | legătura pierdută nu eliberează | T:5523, T:5568 | – |
| Predare (`captivity_start_*_surrender`) | GM | punte | neverificat | neverificat | – | – | fără test găsit | – |
| Așteptare, evadare, schimb (`captivity_wilderness_check`, `_castle_check`, `_end_*`) | GM:12183, GM:12271 | `menus:1975-1999`, punte | merge | merge | ceas separat | – | T:5523, T:5583 | – |
| Răscumpărare proprie (`captivity_end_propose_ransom`) | GM:12328 | punte (aurul jucătorului) | merge | merge | – | – | T:5593 | – |
| Captorul dispare (învins de prieten) | captorul piere | evadare la prima verificare | merge | merge | ambii liberi | – | T:5583 (lord scos din lume, nu o bătălie) | – |
| Prietenul ia cetatea cu temnița | nu există | `conquest:325-332` | merge (cod) | merge (cod) | gândit pentru doi | – | doar cod | – |
| Prietenul sparge temnița | DLG | `v41:647`, `v41:1228` | merge | merge | eliberează lorzi și prieteni; pierzi = ajungi și tu prizonier (`v41:657`) | – | T:10868, T:10879 | – |
| Răscumpărarea prietenului ținut de NPC | nu există | nu există | – | – | – | doar arme sau evadare | `v41:348-365` cere `peer_captured` | – (nu se adaugă) |
| Jucător prins de jucător | nu există | `peer:472`, `:656`, `:683` | merge | merge | 5% evadare pe zi, maxim 72 h, liber dacă unul lipsește | – | T:6149, T:6173, T:6201, T:6265 | – |
| Al treilea plătește pentru prizonierul unui jucător | nu există | `v41:368` | fără obiect în doi | – | – | – | T:10706 | – |
| Lorzii prizonieri ai jucătorului: răscumpărare (`enemy_offer_ransom_for_prisoner`) | ST; GM | `defense:1060`, `menus:1422` | merge | merge | fiecare din partida și castelele lui | plecat între timp: refuzat (`menus:93`) | T:8143 | – |
| Oamenii tăi evadează | ST | `v41:1157` | merge (cod) | merge (cod) | separat | – | doar cod | – |
| Eliberat: răgaz pe hartă | NS | `menus:1172` | merge | merge | – | – | T:7736, T:7766 | – |

**Greșeli bănuite**
1. *Marcajul captorului e numărul partidei.* `menus:1854-1855` ține `captor + 1`; „captorul a dispărut” se vede doar prin `party_is_active` (GM:12271 și urm.). Dacă motorul refolosește numărul pentru o partidă nouă înainte de verificare, prizonierul rămâne la un străin și e dus cu ea (`scripts:2510-2545`) [presupus].
2. *Prietenul învinge captorul, dar nu află nimeni.* Nu am găsit cod care să elibereze la bătălie; eliberarea vine la următoarea verificare, cu textul de evadare (GM `captivity_end_wilderness_escape`). Funcțional, derutant; regulă mică: mesaj către amândoi. Nu schimbă jocul.
3. *Cetatea luată de altcineva.* `conquest:330` eliberează doar la cucerirea prin server de jucător (`coop_server_conquest`); dacă un NPC ia castelul-temniță, prizonierul jucător rămâne cu marcajul centrului (partidă mereu activă) până la răscumpărare sau schimb [presupus].

**Scenarii, după risc**
1. J1 prizonier la lord; J2 bate lordul: J1 liber în cel mult o verificare, fără bătălie imediată.
2. La fel, dar lordul scapă și revine cu partidă nouă cât J1 e încă prizonier.
3. J1 în castel; un NPC cucerește castelul; apoi un aliat al lui J1.
4. J2 sparge temnița și pierde: ambii în aceeași temniță; cine îi mai scoate.
5. Ambii prizonieri deodată (la același lord și la lorzi diferiți): timpul curge, fiecare iese separat.
6. J1 prizonier deconectat 5 zile, revine: meniul continuă, aurul intact.
7. J1 îl prinde pe J2 în duel de armate; J2 iese din joc; 72 h.
8. J1 mareșal sau rege cade prizonier cât curg questurile și oferta de pace.

Meniuri: `captivity_avoid_wilderness`, `captivity_start_wilderness`, `captivity_start_wilderness_surrender`, `captivity_start_wilderness_defeat`, `captivity_start_castle_surrender`, `captivity_start_castle_defeat`, `captivity_start_under_siege_defeat`, `captivity_wilderness_taken_prisoner`, `captivity_wilderness_check`, `captivity_end_wilderness_escape`, `captivity_castle_taken_prisoner`, `captivity_rescue_lord_taken_prisoner`, `captivity_castle_check`, `captivity_end_exchanged_with_prisoner`, `captivity_end_propose_ransom`, `captivity_castle_remain`, `enemy_offer_ransom_for_prisoner`, `camp_recruit_prisoners`, `camp_no_prisoners`, `total_defeat`, `permanent_damage`, `coop_camp_prisoners`, `coop_break_won`.

## 8. Companioni

| Mecanica | Native | Coop | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| Recrutare în tavernă | DLG `companion_recruit_signup_confirm` | `dialogs:711`, `:1217`; `scripts:8562`, `:8818`; slot `slot_troop_coop_owner_uid` | merge | merge | unul singur îl ia (owner = 0 verificat la execuție) | al doilea nu îl mai vede | T:1508, T:2605 | – |
| Ceartă între companioni, potrivire | TR (0,0,24); NS `post_battle_personality_clash_check` | `life:109`, `:339` (filtru pe stăpân) | merge (cod) | merge (cod) | fiecare în partida lui | companioni din partide diferite nu se ceartă | doar cod | – |
| Obiecții morale, plângeri | NS:34740 `objectionable_action` | copie pe jucător (`dialogs:487-501`, `main_party_has_troop`) | merge (cod) | merge (cod) | separat | apelurile NS din afara punții văd trupa goală [presupus] | doar cod | neverificat |
| Plecare, întoarcere, discuții pe hartă | ST:3728-3830 | `life:108` | merge (cod) | merge (cod) | separat | stăpân neconectat: stă pe loc | T:3384 (plecarea) | – |
| Misiuni de emisar (sprijin, informații) | DLG:2033, :2065; TR:1470-1495 | `life:109` | merge (cod) | merge (cod) | fiecare pe al lui | zilele nu curg cât stăpânul e absent [presupus: `life` rulează pe jucător conectat] | doar cod | – |
| Echipament, skill-uri, discuție | party window | `friends`, `life:1088` | merge | merge | fiecare pe ai lui | – | T:2946, T:3440, T:9281 | – |
| Concediere | DLG:1908 | `v40:34-49`, `life:1075` | merge | merge | – | redevine liber | T:3384 | – |
| Înfrângere: companionul fuge sau e prins | NS:15422-15485 | GM `total_defeat` prin punte | merge (cod) | merge (cod) | separat | stăpânul rămâne notat (greșeala 8.1) | doar cod | greșit |
| Saluturi după întâlnire (`turned_down_twice`, `met_previously`, `playerparty_history`) | DLG:2925-3190 | sloturi comune pe companion | – | – | refuzul primului se vede la al doilea | se resetează zilnic doar la cei liberi | doar cod | cosmetic |
| Sfatul „între femei” pe timp | ST:1650 | oprit în coop (`neg multiplayer_is_campaign`), nu e în `life` | nu | nu | – | replica nu apare din acest declanșator | ST:1650 | cosmetic |

**Greșeli bănuite**
1. *Companionul împrăștiat după înfrângere rămâne al pierzătorului.* NS:15453-15482 pune `occupation = 0`, dar nu șterge `slot_troop_coop_owner_uid`; tavernele cer owner = 0 (`scripts:5256`, `:8445`). Îl eliberează `coop_friends_settle` (`life:1075`), apelat doar după o discuție (`dialogs:1646`, `:1776`). Până atunci nu apare nimănui. Propunere: settle și după meniul de înfrângere. Nu schimbă jocul.
2. *Istoricul e comun.* J2 poate primi replica de reîntâlnire a companionului lui J1 (DLG:3125, :3173). Cosmetic.

**Scenarii de simulator, după risc**
1. J1 pierde o luptă cu 3 companioni, nu vorbește cu nimeni; J2 caută companionul în tavernă.
2. Amândoi apasă „angajează” pe același companion (dialog, apoi invers).
3. J1 jefuiește un sat: se plâng doar companionii lui.
4. J1 trimite un companion în misiune, iese din joc, revine după 30 de zile.
5. J1 refuză de două ori un companion, J2 vorbește cu el.

## 9. Taverne, arenă, antrenament

| Mecanica | Native | Coop | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| Mercenari | DLG:21430-21515 | `dialogs:1291` (vorbitor), `scripts:8495` (panou) | merge | merge | **opțiunea veche se execută** (greșeala 9.1) | stoc pe oraș | doar cod | greșit |
| Negustor de sclavi, Ramun | DLG `ransom_broker_*` | `dialogs:130-132`, `scripts:8530` | merge | merge | prizonieri proprii | – | T:5674, T:1467 (zonă) | – |
| Călători, menestreli (poezii) | DLG | punte; poezii pe jucător (`dialogs:975-984`, slot 470) | merge (cod) | merge (cod) | fiecare plătește și învață | – | doar cod | – |
| Cumpărat cărți | DLG `bookseller_buy` | `dialogs:133` | merge | merge | stoc comun al vânzătorului | exemplarul cumpărat nu mai e pentru celălalt [presupus: stocul nu se reface] | T:1470 | cosmetic |
| Citit cărți | GM `camp_action_read_book`; ST:3122 | `menus:63`, `scripts:16153-16230` | merge | merge | progres pe jucător (slot 950+) | – | T:2895, T:12731 | – |
| Bețivul | DLG:1071; `mt_town_center` | `v41:146`, `:739`, `defense:345` | merge | merge | unul singur în lume | după victorie nu am găsit să fie scos din tavernă: 50 de dinari și sabie de fiecare dată [neverificat în Native] | doar cod | neverificat |
| Asasinul plătit | NS:45770 | `v48:275` | merge | merge | fiecare, o dată pe săptămână | – | T:13412 | – |
| Fugarul, negustorul din alee | DLG | `v41:735`, `defense:338-355` | merge | merge | quest pe jucător | – | T:13445 (locul luptei) | – |
| Arenă, luptă liberă | `mt_arena_melee_fight` | `dialogs:207`, `menus:59` | merge | merge | aceeași luptă, fiecare cu premiul lui | – | `tests/logic_arena.py:50,120`, T:11574 | – |
| Câmpul de antrenament | GM `training_ground*` | închis (`$g_coop_training_grounds`, `menus:1516`) | nu | nu | – | decizie v44 | T:12757 | – |
| Antrenament în trupă (skill Trainer) | ST | XP pe eroi valizi | merge | merge | separat | – | T:2982 | – |

**Greșeli bănuite**
1. *Mercenari dublați.* Opțiunile se filtrează doar la afișare: `cf_coop_offer_current` este `(eq, 0, 0)` (`dialogs:1085`), iar urmarea (DLG:21509-21514) adaugă `$temp` oameni și pune stocul 0 fără să-l mai citească. J1 și J2 au discuția deschisă, J1 angajează tot, J2 apasă: primește aceiași mercenari (plătește). Propunere: urmarea limitată la stocul curent, ca la recruții din sat (`dialogs:728-735`). Nu schimbă jocul.
2. *Aceeași cauză în alte discuții.* Orice opțiune de dialog care schimbă stare comună rămâne valabilă după ce lumea s-a schimbat; `coop_mnu_still` acoperă doar meniurile. Propunere: `cf_coop_offer_current` să ruleze din nou condiția opțiunii.

**Scenarii de simulator, după risc**
1. Amândoi la același căpitan de mercenari, J1 angajează tot, J2 apasă opțiunea veche.
2. Bețivul bătut de J1; J2, apoi J1 din nou, intră în aceeași tavernă.
3. Amândoi cumpără aceeași carte din fereastra deschisă.
4. Amândoi în arenă la același maestru, apoi unul iese la mijloc.
5. Amândoi învață aceeași poezie de la același menestrel.

## 10. Sate cu bandiți, bârloguri, ambuscade, caravane, jaf

| Mecanica | Native | Coop | J1 | J2 | Amândoi deodată | Conflict / unul absent | Dovada | Prioritate |
|---|---|---|---|---|---|---|---|---|
| Sat ocupat de bandiți (`village_infest_bandits_result`, `village_infestation_removed`) | GM:7598, :7819-7885 | punte (`menus:29`); XP/aurul din meniu scoase (`menus:452`) | merge (cod) | merge (cod) | două lupte posibile pe același sat [presupus] | greșeala 10.1 | doar cod | greșit |
| Bârlog (`bandit_lair`) | GM; NS:3043 | luptă de câmp, `field:97-130` | merge (cod) | merge (cod) | neverificat | questul se închide la toți cei trimiși | `tests/logic_quests.py:139`, T:12141 | neverificat |
| Ambuscadă noaptea în oraș (`town_bandits_failed`, `town_bandits_succeeded`) | `cf_enter_center_location_bandit_check` | verificarea Native oprită în punte (`menus:450`), lupta proprie | merge | merge | o dată pe noapte | – | T:10843 | – |
| Caravană atacată | GM encounter; GM:4304 | întâlnire prin punte | merge (cod) | merge (cod) | neverificat | relațiile de după: neverificat | T:12141 (prada) | neverificat |
| Caravană escortată | DLG; ST | `life:115-117`, `:149`, `:274` | merge (cod) | merge (cod) | fiecare cu ordinul lui | – | `tests/logic_quests.py:321,328` | – |
| Jaf de sat (`village_start_attack`, `village_loot_no_resist`, `village_loot_continue`, `village_loot_complete`, `village_loot_defeat`) | GM | punte; condiții `menus:81-92`; `menus:1631` | merge | merge | un singur jefuitor (stare normală cerută, `slot_village_raided_by` la `menus:1621`) | prietenul apărător: neverificat | T:5626, `tests/logic_menus_two.py:347` | – |
| Vite și hrană (`village_steal_cattle_confirm`, `village_steal_cattle`, `village_take_food_confirm`, `village_take_food`, `village_hostile_action`, `cattle_herd`, `cattle_herd_kill`, `cattle_herd_kill_end`) | GM | punte | merge (cod) | merge (cod) | stoc comun al satului | opțiunile se reverifică (`coop_mnu_still`), urmările din `continue` nu | doar cod | neverificat |
| Gonirea jefuitorilor | DLG/întâlnire | orice sat | merge | merge | se poate intra în lupta prietenului | – | T:7599, T:7615, T:7680 | – |

**Greșeli bănuite**
1. *Sat salvat, apoi ars.* `continue` din `village_infest_bandits_result` pe înfrângere (GM:7834-7836) pune satul jefuit fără să întrebe dacă prietenul i-a gonit între timp; `continue` n-are condiție, deci nu se reverifică. Propunere: urmarea doar dacă `slot_village_infested_by_bandits` e încă > 0. Nu schimbă jocul. [presupus: cele două lupte pot rula deodată]

**Scenarii de simulator, după risc**
1. Amândoi atacă bandiții aceluiași sat; unul câștigă, celălalt pierde după el.
2. Amândoi în același bârlog, unul moare înaintea celuilalt.
3. J1 jefuiește, J2 apără sau deschide meniul satului.
4. Amândoi iau hrana aceluiași sat din meniuri deschise deodată.
5. J1 atacă o caravană pe care J2 o escortează.

## 11. Restul meniurilor

„P” = trece prin punte, „S” = sărit de punte (`menus:39-44`), „N” = netrecut.

### Asediu (nu intră în grupele 1-10)

| Meniu | Coop | Amândoi / observație | Dovada | Prioritate |
|---|---|---|---|---|
| `castle_outside`, `castle_guard`, `castle_entry_granted`, `castle_entry_denied` (P) | punte; porți și discuții `v41` (`coop_gate_meet`) | fiecare separat | doar cod | neverificat |
| `castle_besiege` (P) | `menus:442`, `world` (`coop_siege_pass`) | al doilea intră doar dacă avea meniul deschis (w10) | `tests/logic_menus_two.py` | greșit |
| `construct_ladders`, `construct_siege_tower` (P) | punte | pregătiri comune: neverificat | doar cod | neverificat |
| `join_siege_outside`, `cut_siege_without_fight`, `besiegers_camp_with_allies`, `castle_taken_by_friends` (N) | nu trec; NS:3077, GM:5465 le deschid în SP | asediu alături de NPC: echivalentul coop neverificat | – | neverificat |
| `siege_started_defender`, `siege_join_defense`, `siege_attack_meets_sally` (S) | apărarea proprie (`defense`) | neverificat | doar cod | neverificat |
| `castle_attack_walls_simulate`, `castle_besiege_inner_battle` (S), `castle_attack_walls_with_allies_simulate` (N) | asaltul e luptă reală sau simulare coop | neverificat | – | neverificat |
| `castle_taken` (S), `castle_taken_2` (N) | cererea fiefului: grupele 5-7 | – | – | grupele 5-7 |
| `castle_meeting`, `castle_meeting_selected` (S) | `coop_gate_meet` | separat | doar cod | neverificat |

### Întâlniri și lupte

| Meniu | Coop | Amândoi / observație | Dovada | Prioritate |
|---|---|---|---|---|
| `simple_encounter`, `pre_join`, `join_battle`, `encounter_retreat_confirm`, `encounter_retreat`, `order_attack_begin`, `total_defeat` (P) | punte (`menus:434-436`) | fiecare întâlnirea lui; intrare în lupta prietenului | T:5523, T:7680 | – |
| `join_order_attack`, `order_attack_2`, `battle_debrief` (S) | luptă simulată coop | neverificat | – | neverificat |
| `total_victory` (S) | urmările în `life:300-365`; prada proprie | relațiile se scriu o dată pe luptă (`life:323`) | `tests/logic_loot.py:184`, `tests/test_spoils.py` | – |
| `enemy_slipped_away` (N) | GM:4570, din meniu SP | neverificat | – | neverificat |
| `arena_duel_fight`, `arena_duel_conclusion` (N) | duelul propriu `v41:1733` | cu lord; între jucători `peer` | doar cod | neverificat |
| `village_hunt_down_fugitive_defeated`, `kill_local_merchant_begin`, `lost_tavern_duel` (N) | înlocuite de `coop_manhunt_end`, `coop_alley`, `coop_brawl_end` (`v41:121-158`) | quest pe jucător | T:13445 | – |

### Oraș, tabără, rapoarte

| Meniu | Coop | Amândoi / observație | Dovada | Prioritate |
|---|---|---|---|---|
| `village`, `recruit_volunteers` (P) | punte | recruți: stoc comun, urmare limitată (`dialogs:728`) | T:1132 | – |
| `town_trade`, `town_trade_assessment_begin`, `town_trade_assessment`, `price_and_production` (P) | comerț pe client (`menus:52-55`) | piață comună | T:5674 (parțial) | neverificat |
| `sneak_into_town_suceeded`, `sneak_into_town_caught`, `sneak_into_town_caught_dispersed_guards`, `sneak_into_town_caught_ran_away` (P) | punte | captivitatea: grupele 5-7 | doar cod | neverificat |
| `lady_visit` (P) | punte | grupa 3 | doar cod | – |
| `camp` (P), `camp_action_read_book_start` (S) | punte; cărți: grupa 9 | separat | T:2895 | – |
| `reports`, `morale_report`, `companion_report`, `character_report`, `party_size_report` (P) | pe jucător (`menus:298-365`) | doar citire | doar cod | – |
| `courtship_relations` (P) | punte | doar citire; grupa 3 | doar cod | – |
| `notification_player_faction_political_issue_resolved_for_player` (P) | grupele 5-7 | opțiune fără condiție pe stare comună (w10) | – | grupele 5-7 |
| `auto_return_to_map`, `close` (P) | închid fereastra | – | – | – |

### Meniuri de quest (tratate în grupa 4 după numele questului)

| Meniu | Coop | Amândoi / observație | Dovada | Prioritate |
|---|---|---|---|---|
| `collect_taxes_complete`, `collect_taxes_rebels_killed`, `collect_taxes_failed`, `collect_taxes_revolt_warning`, `collect_taxes_revolt` (P) | punte (`menus:29-37`, `menus:545`) | quest pe jucător; vezi grupa 4 | grupa 4 | grupa 4 |
| `train_peasants_against_bandits_ready`, `train_peasants_against_bandits_training_result`, `train_peasants_against_bandits_attack`, `train_peasants_against_bandits_attack_result`, `train_peasants_against_bandits_success` (P) | punte, lupta coop (`menus:1768`) | quest pe jucător; vezi grupa 4 | T:5468, T:5505 | grupa 4 |

### Fără efect asupra coop

| Meniuri | De ce |
|---|---|
| `start_game_0`, `start_phase_2`, `start_phase_2_5`, `start_game_1`, `start_game_3`, `start_phase_3`, `start_phase_4`, `start_character_1`, `start_character_2`, `start_character_3`, `start_character_4`, `choose_skill`, `past_life_explanation`, `auto_return`, `tutorial` | crearea personajului și începutul SP; coop are fluxul lui |
| `custom_battle_scene`, `custom_battle_end` | lupta rapidă din meniul principal |
| `zendar`, `salt_mine`, `four_ways_inn`, `test_scene`, `battlefields`, `dhorak_keep`, `training_ground`, `training_ground_selection_details_melee_1`, `training_ground_selection_details_melee_2`, `training_ground_selection_details_mounted`, `training_ground_selection_details_ranged_1`, `training_ground_selection_details_ranged_2`, `training_ground_description`, `training_ground_training_result` | rămășițe de test [presupus] sau câmpuri închise în coop (`menus:1516`) |
| `camp_cheat`, `cheat_find_item`, `cheat_change_weather`, `debug_alert_from_s65` | trișare și depanare |
| `disembark`, `ship_reembark` | debarcare: coop nu le trece; [presupus: Native nu are nave] |
| `retirement_verify`, `end_game` | retragerea din joc, ascunsă în coop (`action_retire`, `menus:46`) |
| `coop_tavern` | meniu propriu al modului (`scripts:8622`), prins în lista `native` a inventarului |

### Alte lucruri din surse, în afara meniurilor
Neinventariate sistematic: declanșatoarele din ST/TR care nu sunt în `life` (ex. ST:1650) și opțiunile de dialog care nu sunt reverificate (greșeala 9.1).

**Greșeli bănuite**
1. Asediul în doi depinde de momentul deschiderii meniului (w10, nereparat).
2. Meniurile de asediu alături de aliați NPC (`join_siege_outside`, `besiegers_camp_with_allies`) nu trec prin punte; n-am găsit dovada unui echivalent.

**Scenarii de simulator, după risc**
1. J1 asediază, J2 sosește apoi: poate intra?
2. J2 vine la un asediu al unui lord NPC aliat.
3. Amândoi în aceeași luptă: relații și jurnal o singură dată, prada fiecăruia.
4. Scări sau turn construite de unul, asalt dat de celălalt.

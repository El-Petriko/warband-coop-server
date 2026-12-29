# L13: ce lipsește până la „vanilla, dar în doi”

Raport din 2026-12-27, pe ramura `l12-vanilla` (`2885732`). Doar citit cod, documente și jurnale; nimic schimbat, nimic pornit în joc.
**Cum răspunzi:** scrie ID-urile aprobate sau respinse, ori schimbă propunerea. „Aprob valul 1” e de ajuns.
**Mărime:** mic = câteva locuri în cod; mediu = o bucată de lucru cu teste; mare = mai multe, cu probe de-ale tale pe parcurs.
**Dovada:** ✔ = verificat de mine în cod sau jurnal; ○ = citit de un worker, cu fișier și linie; ? = presupus, cere probă în joc.

## Întâi, 6 decizii ale tale
| # | Întrebare | Propun |
|---|---|---|
| D1 | Timpul stă când nu te miști, ca în vanilla? În doi, când merge? | Da. Merge dacă **oricare** jucător de pe hartă călărește, așteaptă sau se odihnește. Space: stând, lasă timpul să treacă; mergând, oprește lumea. |
| D2 | Când cazi în luptă, continui ca unul dintre soldați (azi) sau privești, ca în vanilla? | Privești. Varianta de azi rămâne ca opțiune. |
| D3 | Tabăra mai mare are mai mulți oameni pe teren, ca în vanilla? Azi fiecare are cel puțin jumătate din locuri. | Da, proporțional cu efectivele. |
| D4 | Dificultatea o alegi tu? Azi e fixă: damage primit 100%, 200 de oameni pe teren. | Da, câteva opțiuni la `coop host`. |
| D5 | Jucătorul plecat încasează chirii, dar nu plătește solde și nu mănâncă. Rămâne? | Cât lipsește, nici venituri, nici cheltuieli. |
| D6 | Nivelul lumii (bandiți, grupuri) vine din cel mai avansat personaj, chiar plecat. | Doar din cei conectați, cel mai avansat. |

## Valul 1: se simte imediat
| ID | Ce e | Dovada | Propunere | Mărime |
|---|---|---|---|---|
| **V1** | **Lumea merge și când stai pe loc, în dialog sau în meniu.** Cea mai mare diferență față de vanilla. | ✔ jurnal: 15 s fără mișcare, ora 107 → 111; `coop_pause_tick` oprește doar la Space | regula din D1 | mediu |
| **V2** | **Relația nu apare la cursor în dialog** (exemplul tău). Numărul ajunge deja la client, dar numai fereastra veche îl desena. | ✔ `module_coop_v48.py:57`, `coop_talk_frame` | dat ferestrei originale: bară, număr, cuvânt; la companioni, moralul. Că motorul le arată pe client: ? | mic |
| **V3** | **Regatele nu cad niciodată.** Verificarea zilnică e oprită pe server: un regat fără pământ rămâne activ, rebeliunea nu se poate câștiga. | ✔ `module_simple_triggers.py:4250` (indicele 76), `:2929` | repornită, adaptată pentru doi jucători, cu test pe un regat golit. Atenție: în lumea ta, un regat deja golit va cădea în prima zi. | mediu |
| V4 | „Wait here” și odihna trec la viteza normală | ○ `module_coop_menus.py:414` | ×10 automat când toți cei de pe hartă așteaptă | mic, după V1 |
| V5 | ~35 de texte cu etichete: `[SIEGE]`, `[VILLAGE]`, `[TEST] Action unavailable`, „saved to server” | ○ | fără etichete, texte din Native unde există; diagnosticul doar în jurnal | mic |
| V6 | „Connecting to Campaign Map...”, „Preparing Shared Scene...” la fiecare drum | ○ `module_coop_presentations.py:643` | „Loading...”, ca în vanilla | mic |
| V7 | Cine e în luptă sau în scenă pierde veștile lumii | ✔ limită știută | adunate pe server, trimise la întoarcerea pe hartă | mic |
| V8 | Când cazi, continui ca soldat | ○ `module_coop_v48.py:330` | după D2 | mic |

## Valul 2: stabilitate și performanță
Nu am găsit nimic critic. Buclele de pe hartă sunt deja rărite: cel mai lung tur al serverului a fost de 1–11 ms în jurnale.
| ID | Ce e | Dovada | Propunere | Mărime |
|---|---|---|---|---|
| **S1** | **Copiile de siguranță acoperă doar minute:** cele 5 de azi, între 08:50 și 09:01. O greșeală văzută mai târziu nu se mai poate da înapoi. | ✔ `launcher/coop:366` | în plus, una pe oră (12) și una pe zi (7), ~6 MB fiecare | mic |
| **S2** | Salvarea oprește lumea 160–266 ms: cea mai mare sacadare din timpul jocului. Cea pornită de lansator nu așteaptă un moment liniștit. | ✔ `coop_save_may`, jurnale | cea periodică așteaptă până stă toată lumea; cu V1, aproape nu se mai vede | mic |
| **S3** | Un server de luptă înghețat (nu căzut) nu e repornit; slotul se pierde până la `coop stop` | ✔ `launcher/coop:724` verifică doar dacă procesul trăiește | repornit după 60 s fără semn de viață, dar nu cât încarcă o scenă | mediu |
| S4 | Server de campanie înghețat: niciun mesaj clar | ✔ `launcher/coop:693` | după 3 salvări neconfirmate, mesaj cu ce ai de făcut | mic |
| S5 | Un server de luptă care cade la pornire e repornit la nesfârșit | ✔ `launcher/coop:724` | limită, ca la campanie (3 în 15 minute) | mic |
| S6 | O eroare de citire a bazei dintre servere trece fără urmă; rezultatul unei lupte s-ar putea pierde | ○ `battle_ipc.lua:193, 437` (că se întâmplă: ?) | scrisă în jurnal, rezultatul rămâne în coadă | mic |
| S7 | Dacă un server de luptă cade, lupta se anulează; ce vede jucătorul: ? | ○ | întâi o probă cu acordul tău, apoi reparația | mediu |
| S8 | Clic pe un grup refuzat de motor de 7 ori într-o sesiune (`Rejected party control`) | ✔ jurnal, 26 dec., 21:24 | aflată cauza în executabil; posibil clic pe inamic fără efect | mediu |
| S9 | `ara_40ms` numără opriri false când ceasul stă, deci nu e bun de judecat performanța | ○ `module_coop_v47.py:195` | numărate doar tururile hărții | mic |
| S10 | Eroare de script în dialog: `Invalid Faction ID: 63` (stema de pe scut) | ○ jurnalul clientului, 08:50 | verificată facțiunea înainte | mic |
| S11 | Jurnalele și fișierele de măsurători doar cresc | ○ | păstrate ultimele 20, la pornire; salvările nu se ating | mic |
| S12 | Schimbările peste Native se fac după poziție sau text; dacă nu mai nimeresc, nimic nu avertizează. V3 vine din același mecanism. | ✔ `module_coop_life.py:290`, `_COOP_SP_ONLY_ST` | compilarea se oprește dacă o potrivire lipsește | mic |

## Valul 3: ecrane, lupte și campanie
| ID | Ce e | Dovada | Propunere | Mărime |
|---|---|---|---|---|
| **M1** | Meniurile nu au imaginea din dreapta și nici sunetele lor | ○ `module_coop_menus.py:202` | trimise odată cu meniul | mediu |
| M2 | Împărțirea taberelor pe teren | ✔ `module_coop_war.py`, `coop_btl_side_share` | după D3 | mic |
| M3 | Dificultate, mărimea bătăliei, regulile lumii | ✔ sunt în configurare, lansatorul nu le oferă | după D4 | mic |
| M4 | Muzica nu ține cont de cultura locului; dialogurile nu au sunete | ✔ `coop_client_music`; ○ sunetele | trimise cultura și sunetul | mic |
| M5 | Tab din oraș te duce pe hartă, nu în meniul orașului | ○ (dacă meniul se redeschide singur: ?) | redeschis meniul | mic |
| M6 | Ușile și trecerile de pe străzi par fără efect | ○ codul lipsește; în joc: ? | trec în scena următoare | mediu |
| M7 | Comerțul și prizonierii, din dialogul din scenă, te trimit în meniu | ○ `module_coop_dialogs.py:72` | deschisă fereastra originală pe loc | mediu |
| M8 | Notițele lorzilor pot rămâne vechi | ○ `module_coop_scripts.py:11862`; ? | trimise relațiile, refăcute notițele | mediu |
| M9 | Raportul săptămânal e un rând de text; rapoartele de prețuri și producție lipsesc | ○ | raportul original; restul ca text | mediu |
| M10 | Companionii nu se plâng de foame | ○ `module_coop_scripts.py:11606` | apelul din Native, pe fiecare jucător | mic |
| M11 | Economia celui plecat, nivelul lumii | ○ | după D5 și D6 | mic |
| M12 | Lipsește „Retire from adventuring” | ○ `module_coop_menus.py:45` | întâi hotărât ce se întâmplă cu lumea celuilalt | mediu |
| M13 | Panouri proprii la alăturarea la o luptă, la personaj și la inventar | ○ (cât de des apar: ?) | ferestrele și meniurile originale | mediu |

## Valul 4: mari, pe rând, fiecare cu probă de-a ta
| ID | Ce e | Propunere |
|---|---|---|
| **G1** | **Dialogul din orașe și scene** e tot fereastra veche: portret 2D, camera spre cer | fereastra originală, întâi din meniuri, apoi în scene |
| **G2** | **Lupta rulează pe regulile multiplayer ale motorului.** Ce diferă la blocare, cai, scuturi și AI nu e măsurat. | întâi o comparație măsurată, aceeași luptă în vanilla și în coop; apoi reparații punctuale |
| G3 | Intrarea în luptă sau scenă: 3,5–8 s | citite timpii din `[COOP-WARM]` după proba ta, apoi potrivită pregătirea serverelor |
| G4 | Asedii: fără turn de asediu; luptele de după ziduri, neverificate | portate din Native, pe rând |

## Limitările știute și soluția lor
| Limitarea | Soluția |
|---|---|
| Veștile pierdute în luptă | V7 |
| Teleportările sub 6 unități se văd ca o alunecare | o las: apare rar, iar pragul mic făcea iconițele să sară la ×10 |
| Scutul rupt | probă cu `ti_on_shield_hit` pe un singur scut; dacă dă un moment sigur, pus pe toate (mediu) |
| Couched lance | detectată după animația călărețului, întâi doar în jurnal, la o probă de-a ta (mediu, nesigur) |
| Shot difficulty | doar cu petic în motor; propun să rămână ultima |
| Măiestria în timpul luptei | propun să rămână după luptă, unde o calculează deja serverul |
| Întâlnirea la 0,22 unități; sub 0,18 nu se poate | o las; e aproape de atingere |
| Umbrele hărții sunt fixe; noaptea nu a fost văzută | te uiți o noapte la hartă; dacă nu place, soarele se mișcă iar, cu ceasul netezit |
| Dialog închis de server cu mai multe opțiuni pe ecran: mai cere un clic | o las până la G1 |

## Rămân diferite, pentru că sunteți doi
Pauza și ×10 cer acordul amândurora; salvarea o face gazda; chatul pe Enter; prada se împarte; 15 s de protecție după captivitate.

## Scoase după verificare
Lista de servere la trecere (acoperită, confirmat de tine), imaginea de 1024x787 (azi clientul desenează la 1920x1002), „Tab nu te scoate din luptă” (merge, cu regula din Native), lupta fără muzică (are tema de luptă), opriri de 300–400 ms (doar la pornirea serverului).

## Neacoperit
Comportamentul lorzilor și al mareșalului, căsătoria, vasalitatea, regatul propriu, captivitatea, misiunile parcurse cap-coadă, tooltip-urile de pe hartă, meniul Esc, potrivirea tuturor mesajelor dintre client și server. Propun un audit separat după valul 1.
Detaliile, cu fișier și linie: `w1.md`–`w5.md` din folderul de note al sesiunii `2026-12-27_01_warband-l13-analiza`.

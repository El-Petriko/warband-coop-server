# Warband în doi: unde suntem și drumul până la 1.0

Scris 2026-12-28, pentru Beta 1.1, din documente și cod. „Tu” este El-Petriko. Dovezile vechi pot fi depășite: starea la zi e în `STATE.md`.
Când un rând din tabel capătă o dovadă mai bună, schimbi rândul și numărătoarea.

## Pe scurt
- **Baza campaniei există:** hartă, lupte, pradă, salvare, lansator. Aproape tot ce are jocul original are un corespondent în modul.
- **Dovada e mult în urma construcției.** Din 99 de părți din tabel, 12 au fost jucate de tine, toate înainte de Beta, și 8 au fost văzute doar în jocul ascuns. Restul: simulator, teste în memorie sau doar cod citit.
- **Beta 1.1 nu a fost jucată de niciun om.** A trecut testele fără joc și două probe în jocul ascuns.
- **Doi oameni, pe două calculatoare, nu au jucat niciodată împreună.** E cel mai mare semn de întrebare.
- **Nesigure:** asediul dus până la capăt, veniturile unui fief, turneul complet, questurile duse de la cap la coadă, jocul prin internet.
- **De urmărit:** memoria jocului creștea cu ~50 MB la fiecare luptă, iar cauza nu a fost căutată.
- **Următorii 3 pași:**
  1. Instalezi Beta 1.1 și faci partea de 20 de minute, singur, din lista de probat.
  2. Până la 10 ianuarie, agentul probează linia slabă, sesiunea lungă și ce nu are încă scenariu în doi.
  3. Proba în doi oameni, întâi doar conectarea, apoi o luptă împreună.

## 1. Ce s-a făcut până la Beta

Punctul de plecare a fost modulul „Warband Together”. Pornea serverul, salva și încărca scene; la proba noastră, clientul lui nu a ajuns pe hartă. De atunci: 359 de schimbări salvate în patru zile, dintre care 82 funcții noi, 85 reparații și 62 teste.

**Hartă și timp**
- Adăugat: lumea stă când nu se mișcă nimeni; pauză comună; Ctrl = de zece ori mai repede; protecție după luptă.
- Reparat: salturile de ceas, clipirea la Ctrl, tastele pierdute în pauză, lumea care pornea singură după luptă.
- Șlefuit: mersul lin al iconițelor („mersul e în sfârșit lin”, ai spus pe 26 decembrie).

**Luptă**
- Adăugat: rămâi pe câmp după victorie și ieși cu Tab; mesajele de damage și de căderi; tabere proporționale cu efectivele.
- Reparat: ordinele, steagul de la F1, lorzii care apăreau târziu în luptă.
- Șlefuit: scenele se încarcă din timp, un singur ecran de încărcare.

**Pradă și prizonieri**
- Adăugat: ferestrele originale pentru pradă, prizonieri și oameni salvați; se deschid una după alta.
- Reparat: „Inventory changes rejected”, butonul de pradă care nu răspundea, răscumpărarea unui prizonier plecat.
- Șlefuit: fereastra goală e sărită.

**Economie**
- Adăugat: cine lipsește nu încasează și nu plătește; rapoarte pentru satele și orașele tale.
- Reparat: solda de mercenar la un rege condus de calculator; garnizoana ta primea bani și experiență gratis.

**Asedii**
- Adăugat: amândoi în același asediu.
- Reparat: asediul prietenului dispărea când pleca unul sau când celălalt făcea pace.

**Questuri**
- Adăugat: amândoi puteți avea același quest, fiecare cu al lui.
- Reparat: questurile celui de-al doilea jucător, satul salvat de prieten, bandiții de noapte, fata răpită, aceeași doamnă dată la escortă amândurora.

**Personaj și trupă**
- Adăugat: puncte libere la început, mai multe personaje pe lume, relația și moralul în fereastra de dialog.
- Reparat: mercenarii angajați de două ori din aceeași discuție.

**Fiefuri și regat**
- Adăugat: fief dat unui lord al tău, jurăminte pentru doi regi, vești despre lume.
- Reparat: regatele care nu cădeau niciodată, fieful dat de două ori, oferta de pace veche.

**Lansator**
- Adăugat: meniu, lumi și personaje multiple, reguli ale lumii, pachet pentru prieten, actualizare, bară de progres.
- Reparat: jocul închis, luat drept deschis.

**Stabilitate**
- Adăugat: o copie pe oră din ultimele 12 ore jucate; jurnalele vechi se curăță; mesaj clar când salvarea nu e confirmată.
- Reparat: serverul de luptă înghețat e repornit, cu limită; rezultatul luptei nu se mai pierde la o eroare de citire.

**Viteză**
- Adăugat: orașul și arena se încarcă cât e meniul deschis.
- Reparat: desenarea neuniformă pe hartă.
- Șlefuit: salvarea așteaptă, de regulă, un moment în care stați.

## 2. Fiecare parte din jocul original

**Statusul**
- **merge**: văzut mergând în jocul adevărat.
- **merge în teste**: construit și trecut prin teste, dar nevăzut în joc. L-am separat de „merge” ca să nu pară mai sigur decât este.
- **parțial**: o bucată lipsește sau nu are dovadă.
- **neclar**: codul există, dar nimeni nu a dovedit că face ce trebuie.
- **lipsește** / **scos** (intenționat).

**Verificat prin** (cea mai puternică dovadă)
- **jucat**: de tine, înainte de Beta.
- **joc ascuns 1 / 2**: jocul adevărat, cu unul sau doi jucători virtuali.
- **simulator**: doi jucători virtuali, fără joc.
- **memorie**: doar teste pe bucăți de cod.
- **neverificat**: doar citit în cod.

### Hartă, timp, întâlniri
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 1 | Mersul pe hartă | merge | jucat | |
| 2 | Pauza cu Space | merge | jucat | regula comună, mai nouă, e văzută doar în teste |
| 3 | Lumea stă când stai, Ctrl repede | merge în teste | simulator | în Alpha 1.1 mergea prost; reparat, neconfirmat de tine |
| 4 | Data și ora la fel la amândoi | merge | joc ascuns 2 | |
| 5 | Așteptare și odihnă, tabără | merge în teste | memorie | |
| 6 | Întâlniri și lorzi care atacă | merge | jucat | |
| 7 | Vreme, zi și noapte, locuri văzute pe hartă | parțial | memorie | testat doar ce se vede pe hartă |
| 8 | Vești despre lume | parțial | memorie | cine e în luptă sau în scenă le pierde |

### Luptă
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 9 | Luptă pe câmp, singur | merge | jucat | |
| 10 | Aceeași luptă, amândoi | merge | joc ascuns 2 | și pe Beta |
| 11 | Căzut din joc și revenit în luptă | merge | joc ascuns 2 | și pe Beta |
| 12 | Unul în luptă, altul pe hartă | merge în teste | memorie | |
| 13 | Ordine pentru trupe, steagul de la F1 | merge în teste | memorie | în Alpha 1.1 nu mergea; reparat, nevăzut în joc |
| 14 | Lovituri, blocaje, cai, scuturi | parțial | jucat | reguli de multiplayer; diferența față de original nu e măsurată |
| 15 | Scut crăpat, lance fixată, dificultatea tragerii | lipsește | neverificat | absența mesajelor e confirmată în cod |
| 16 | Continui ca soldat când cazi, sau privești | merge în teste | memorie | alegi la pornire |
| 17 | Lupta rezolvată fără tine | neclar | neverificat | „trimite oamenii” are înlocuitor propriu, fără dovadă în doi |
| 18 | Dificultate și mărimea bătăliei | merge în teste | memorie | nu s-a măsurat viteza la bătălii mari |

### Pradă, prizonieri, captivitate
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 19 | Prada în fereastra originală | merge | jucat | reparată apoi; pe Beta, joc ascuns 1 și 2 |
| 20 | Prizonieri luați după luptă | merge | joc ascuns 1 | |
| 21 | Oameni salvați după luptă | merge în teste | memorie | fereastra a mers, dar fără oameni salvați în ea |
| 22 | Vânzarea și recrutarea prizonierilor | merge în teste | memorie | recrutarea din tabără: doar citită |
| 23 | Răscumpărarea lorzilor prinși | merge în teste | memorie | |
| 24 | Ești prins și scapi | merge | jucat | în doi: simulator |
| 25 | Prietenul te scoate din temniță | merge în teste | simulator | textul vorbește de un schimb de prizonieri |
| 26 | Predarea fără luptă | neclar | neverificat | |

### Economie și lumea din jur
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 27 | Comerț cu negustorii | parțial | jucat | o singură tranzacție în jurnale |
| 28 | Evaluarea prețurilor, rapoarte de producție | parțial | memorie | nu în fereastra originală |
| 29 | Ateliere (întreprinderi) | merge în teste | memorie | |
| 30 | Solde, mâncare, moral | parțial | memorie | companionii nu se plâng de foame |
| 31 | Bugetul săptămânal | parțial | memorie | un rând de text, nu raportul original |
| 32 | Prosperitate, caravane, țărani | neclar | neverificat | |
| 33 | Bandiți pe hartă și bârloguri | parțial | memorie | bârlogul în doi: neverificat |

### Orașe, sate, taverne
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 34 | Scene de oraș | merge | jucat | |
| 35 | Uși și treceri de pe străzi | lipsește | neverificat | codul lipsește; efectul în joc e neverificat |
| 36 | Discuții în scene | parțial | memorie | fereastra veche, cu portret plat; comerțul te trimite în meniu |
| 37 | Discuții pe hartă, fereastra originală | merge în teste | memorie | |
| 38 | Recruți din sate | merge în teste | memorie | |
| 39 | Jaf de sat | merge în teste | simulator | prada, o singură dată |
| 40 | Vite și hrană luate cu forța | neclar | neverificat | |
| 41 | Sat ocupat de bandiți | merge în teste | memorie | |
| 42 | Mercenari și negustor de sclavi | merge în teste | memorie | |
| 43 | Călători, menestreli, bețivul | neclar | neverificat | |
| 44 | Cărți | merge în teste | memorie | |
| 45 | Bandiți noaptea și asasini în oraș | merge în teste | memorie | |
| 46 | Furișare în oraș | neclar | neverificat | |
| 47 | Turneu: intrarea în arenă | merge | jucat | |
| 48 | Turneu: runde, pariuri, premiu | merge în teste | memorie | suma pariului poate diferi puțin în doi; fără scenariu în doi |
| 49 | Lupta liberă din arenă | parțial | memorie | cine iese cu Tab nu ia premiu |
| 50 | Câmpuri de antrenament | scos | memorie | hotărât mai demult |

### Asedii
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 51 | Pornirea unui asediu, amândoi | merge în teste | simulator | |
| 52 | Asaltul cu scări | parțial | memorie | bătălia de asediu nu a fost văzută cu jucător |
| 53 | Turnul de asediu | lipsește | neverificat | nu există deloc în partea coop; cum se poartă castelele care îl cer: neclar |
| 54 | Lupta de după ziduri | neclar | neverificat | |
| 55 | Cucerirea și stăpânul nou | merge în teste | memorie | nejucată în simulator |
| 56 | Apărarea propriului loc | merge în teste | memorie | |
| 57 | Asalt alături de lorzi | neclar | neverificat | documentul vechi nu îl găsise; în cod există |

### Questuri
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 58 | Evidența questurilor, fiecare cu ale lui | merge în teste | memorie | luat, predat, expirat, abandonat |
| 59 | Questuri de la lorzi | parțial | memorie | drumul complet, la multe, doar citit; spionul din oraș: fără dovadă |
| 60 | Questuri din oraș | parțial | memorie | la fel |
| 61 | Questuri din sat | parțial | memorie | la fel |
| 62 | Questuri din armată | parțial | memorie | la fel |
| 63 | Questuri de regat și politică | parțial | memorie | la fel |
| 64 | Incidentul de graniță | parțial | neverificat | nu se poate termina nici în original |
| 65 | Prologul cu negustorul | scos | neverificat | hotărât: sărit; 4 questuri |

### Personaj, trupă, companioni
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 66 | Personaj nou cu puncte libere | merge | jucat | |
| 67 | Atribute, abilități, experiență | parțial | memorie | experiența din arenă nu ajunge în campanie |
| 68 | Inventar și echipament | merge | joc ascuns 1 | probat la fereastra de pradă |
| 69 | Trupe: avansare, aranjare, garnizoană | merge în teste | memorie | |
| 70 | Companioni: angajare, echipare, plecare | merge în teste | memorie | |
| 71 | Certurile companionilor | neclar | neverificat | după Beta |
| 72 | Misiunile companionilor | neclar | neverificat | după Beta |
| 73 | Retragerea din aventură | scos | neverificat | opțiune ascunsă; propusă în afara 1.0 |

### Fiefuri, regat, viață personală
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 74 | Primirea unui fief | merge în teste | simulator | fiecare cu satul lui |
| 75 | Venituri și taxe din fief | parțial | memorie | nu au scenariu; unele reguli ale lumii caută doar jucătorul din original |
| 76 | Clădiri, garnizoană, cufăr | merge în teste | memorie | |
| 77 | Mercenar și vasal | merge în teste | memorie | |
| 78 | Un jucător vasalul celuilalt | merge în teste | memorie | nou față de original |
| 79 | Mareșal | merge în teste | memorie | |
| 80 | Regat propriu | merge în teste | memorie | |
| 81 | Război, pace, oferte de pace | merge în teste | memorie | |
| 82 | Căderea unui regat | merge în teste | memorie | |
| 83 | Pretendenți la tron | parțial | memorie | în doi, după Beta |
| 84 | Miniștri | parțial | memorie | în doi, după Beta |
| 85 | Soli | neclar | neverificat | după Beta |
| 86 | Vasalii tăi și disputele lor | parțial | memorie | primirea unui lord ca vasal: neparcursă |
| 87 | Numele și steagul regatului | parțial | neverificat | opțiunile originale sunt ascunse; numele are alt drum |
| 88 | Ospețe | parțial | memorie | prietenul poate rămâne la ușă; după Beta |
| 89 | Curtare, poezii, dueluri | parțial | memorie | aceeași doamnă, curtată de amândoi: nerezolvat |
| 90 | Nunta | merge în teste | memorie | în doi, după Beta |

### Ecrane, sunet, sistem
| # | Partea | Status | Verificat prin | De știut |
|---|---|---|---|---|
| 91 | Meniuri comune, amândoi deodată | merge în teste | simulator | |
| 92 | Imaginile și sunetele meniurilor | parțial | neverificat | o parte există, restul lipsește |
| 93 | Muzică | neclar | neverificat | un document o dă incompletă, codul are o variantă mai nouă |
| 94 | Rapoarte și notițe despre lorzi | parțial | neverificat | notițele pot rămâne vechi |
| 95 | Traduceri | parțial | neverificat | textele noi nu au fost recitite |
| 96 | Salvare, oprire, repornire | merge | joc ascuns 2 | lumea revine și după o cădere a serverului |
| 97 | Meniul lansatorului | merge | jucat | instalarea și pornirea; restul, cu programe false |
| 98 | Sesiune lungă | parțial | joc ascuns 2 | 55 de minute, 7 lupte, înainte de Beta; ținta era 120 |
| 99 | Joc prin internet | parțial | joc ascuns 1 | doar linie slabă imitată, pe același calculator, 26 decembrie |

Nu sunt în tabel: tutorialul, lupta rapidă din meniul principal, multiplayerul original și meniurile de trișat. Nu țin de campanie.

**Numărătoarea, din cele 99 de rânduri de mai sus** (rândurile nu au aceeași greutate, deci nu e un procent de „gata”):
- Status: merge 16, merge în teste 35, parțial 30, neclar 12, lipsește 3, scos 3.
- Dovada: jucat 12, joc ascuns 2 5, joc ascuns 1 3, simulator 6, memorie 51, neverificat 22.

## 3. Ce a rămas pe dinafară sau netestat

**Lipsește**
- Turnul de asediu, ușile de pe străzi, mesajele de scut crăpat, lance fixată și dificultatea tragerii.
- Foamea companionilor, veștile pierdute în luptă, o parte din imaginile și sunetele meniurilor.
- Fereastra originală de discuție în scene; comerțul direct din discuție.

**Scos intenționat**
- Prologul cu negustorul, câmpurile de antrenament, retragerea din aventură (ultima e doar propusă, nu hotărâtă).

**Amânat pentru după Beta, cum ai hotărât**
- Nunta și curtarea, ospețele, pretendenții, solii, miniștrii, certurile companionilor.

**Construit, dar nedovedit cap-coadă**
- Asediul până la cucerire, venitul unui fief, turneul, questurile, bârlogul în doi, furișarea.
- Pentru questuri, taverne, comerț, turneu, regat și companioni nu există niciun scenariu cu doi jucători virtuali. Testele pe bucăți există.

**Reparat, dar neconfirmat de tine**
- Ctrl și pauza, protecția după luptă, steagul de la F1. Toate au teste, însă o reparație mai veche a ordinelor avea și ea teste și nu a mers.

**Fluiditate și viteză**
| Ce | Ultima măsurătoare | Încă nu știm |
|---|---|---|
| Cadre în luptă | 60 pe secundă, cel mai lung cadru 25 ms | la bătălii mari |
| Intrarea în luptă | ~3 s până la prima imagine | pe calculatorul prietenului |
| Întoarcerea pe hartă | 6–8 s | dacă se mai poate scurta |
| Oprirea la salvare | ~0,17 s | cât se simte în doi |
| De la clic la mers | ~0,07 s, calculat, nu măsurat | valoarea reală, mai ales prin internet |

Toate sunt din 26 decembrie, înainte de Beta.

**Internet**
- Probat: 80 ms pe sens și 1% pierderi, imitate, cu un singur jucător virtual.
- Neprobat: întârziere care variază, bandă îngustă, ZeroTier adevărat, două calculatoare.

**Riscuri tehnice rămase**
- Creșterea memoriei: ~50 MB pe luptă, fără oprire în 55 de minute.
- Unele schimbări peste codul original se potrivesc după poziție. Nu peste tot există o verificare care să oprească pachetul dacă potrivirea dispare.
- Clicul refuzat pe un grup de pe hartă, văzut de 7 ori într-o sesiune: cauză neaflată.
- O recenzie a schimbărilor nu a găsit probleme serioase dovedite; ce era mediu s-a reparat.
- Cine cade și revine poate primi încă o dată oferta de oameni pe care îi lăsase.

## 4. Drumul până la 1.0

Mărimile și riscurile sunt **estimări**. Mic = o lucrare; mediu = câteva; mare = mai multe zile sau rezultat nesigur.

### Etapa 1. Beta confirmată de tine
| Ce | Gata când | Mărime | Risc | Cine |
|---|---|---|---|---|
| Instalare și lista de 20 de minute | toate rândurile „singur” sunt bifate | mic | mediu: steagul și Ctrl | tu |
| Reparat ce raportezi | fiecare problemă are un test care pica și acum trece, iar tu nu o mai vezi | mic–mediu | mediu | agentul, apoi tu |

### Etapa 2. Pregătirea probei în doi, până pe la 10 ianuarie
| Ce | Gata când | Mărime | Risc | Cine |
|---|---|---|---|---|
| Linie slabă, cu doi jucători virtuali, pe Beta | o luptă și întoarcerea trec la 80 ms pe sens și 1% pierderi, apoi și cu întârziere variabilă | mediu | mediu | agentul |
| Memoria care crește | cauza e scrisă, iar 10 lupte la rând nu mai cresc memoria constant | mediu | mare: poate fi în motor | agentul |
| Sesiune de 120 de minute, 10 lupte | testul dă verdict bun | mic | mediu | agentul |
| Scenarii în doi: cucerire, venit de fief, turneu, 3 questuri | fiecare trece în simulator, pentru ambii jucători | mediu | mic | agentul |
| Asaltul unui castel, în jocul ascuns | castelul e cucerit, are un stăpân, amândoi revin pe hartă | mediu | mare: nevăzut niciodată | agentul |
| Potrivirile peste codul original | pachetul nu se mai face dacă una lipsește | mic | mic | agentul |
| Calculatorul prietenului | instalat, același pachet, ajunge la ecranul de intrare | mic | mediu | tu și prietenul |

### Etapa 3. Proba în doi oameni
| Ce | Gata când | Mărime | Risc | Cine |
|---|---|---|---|---|
| Conectare și mers împreună | amândoi pe hartă 15 minute, fără căderi | mic | mare: prima dată | doi oameni |
| Lista „în doi”, 60 de minute | bifată, cu ora la fiecare problemă | mic | mare | doi oameni |
| Măsurarea întârzierii reale | jurnalul spune cât trece de la clic la mers și de la tastă la ordin | mic | mic | agentul pregătește, voi jucați |
| Reparații | trei sesiuni la rând de 60 de minute, cu câte 3 lupte, fără căderi și fără pierderi | mare | mare | agentul și doi oameni |

### Etapa 4. Restul campaniei
| Ce | Gata când | Mărime | Risc | Cine |
|---|---|---|---|---|
| Questurile, drum complet | fiecare quest care se dă în original e dus la premiu în simulator, ca jucătorul 1 și ca jucătorul 2 | mare | mediu | agentul |
| Regat: pretendenți, miniștri, soli, vasali | un scenariu pentru rege și vasal și unul pentru doi regi trec | mare | mediu | agentul, apoi doi oameni |
| Nuntă, curtare, ospețe | două nunți și aceeași doamnă cerută de amândoi trec fără quest agățat | mediu | mediu | agentul, apoi doi oameni |
| Companioni: certuri și misiuni | pleacă și se întorc la stăpânul lor, chiar dacă el a lipsit | mediu | mic | agentul |
| Lumea în fiefurile voastre | patru săptămâni în simulator: aceleași reguli ca pentru jucătorul din original | mediu | mediu | agentul |
| Rândurile „neclar” din tabel | niciunul nu mai e „neclar” | mediu | mic | agentul |

### Etapa 5. Să se simtă ca originalul
| Ce | Gata când | Mărime | Risc | Cine |
|---|---|---|---|---|
| Discuțiile din scene, în fereastra originală | o discuție și un comerț pornite din tavernă merg fără meniu separat | mare | mare | agentul, apoi tu |
| Uși, imagini, sunete, vești, foame, notițe | fiecare are un rând bifat de tine în joc | mediu | mic–mediu | agentul, apoi tu |
| Comparația luptei cu originalul | aceeași luptă, măsurată în ambele; diferențele sunt pe o listă | mediu | mediu | agentul și tu |
| Reparații la lupte | doar cele aprobate de tine din listă | mare | mare | agentul, apoi tu |
| Viteză | țintele de mai jos sunt atinse, măsurate și pe calculatorul prietenului | mare | mare | agentul și doi oameni |

**Ținte de viteză propuse**, de confirmat după prima probă în doi:
- pe hartă și în lupta obișnuită: 60 de cadre pe secundă, fără opriri peste 0,1 s în afara încărcărilor;
- de la tastă la server: sub 0,1 s; de la clic la mers, prin internet: sub 0,25 s;
- intrarea în luptă: cel mult 5 s; întoarcerea pe hartă: cel mult 5 s.

### Etapa 6. Versiunea 1.0
| Ce | Gata când | Mărime | Risc | Cine |
|---|---|---|---|---|
| Înghețare: doar reparații | nicio funcție nouă până la lansare | mic | mic | tu hotărăști |
| Verificarea finală | toate testele și probele cu doi jucători virtuali trec de două ori la rând, pe același pachet | mic | mediu | agentul |
| Campanie adevărată în doi | ultimele 3 sesiuni nu au nicio problemă care vă oprește | mare | mediu | doi oameni |
| Tabelul din partea 2 | fiecare rând e „merge”, „scos” sau lăsat cu acordul tău în afara 1.0 | mic | mic | tu |

## 5. Hotărâri de luat

1. **Calculatorul prietenului are Linux, Steam și Warband cumpărat?** Pachetul e făcut doar pentru Linux. *Recomand:* verificați săptămâna asta; dacă are Windows, se schimbă tot planul pentru 10 ianuarie.
2. **Turnul de asediu intră în 1.0?** *Recomand:* întâi vedem un asalt cu scări. Turnul intră doar dacă sunt castele care nu se pot cuceri fără el.
3. **Ce ai amânat după Beta (nuntă, ospețe, pretendenți, soli, miniștri, certuri) e obligatoriu pentru 1.0?** *Recomand:* da, fiindcă vrei tot conținutul, dar după trei sesiuni bune în doi.
4. **Rămân în afara 1.0 prologul, câmpurile de antrenament, retragerea și mesajele de scut, lance și tragere?** *Recomand:* da. Mesajele cer schimbări în motor, cu risc mare și câștig mic.
5. ~~Codul nou pe GitHub și versiunea principală.~~ Hotărât pe 28 decembrie: repo public, `main` la zi cu Beta 1.1.
6. **Pragul pentru sfârșitul probelor în doi: 3 sesiuni la rând, de 60 de minute, cu 3 lupte fiecare, fără căderi?** *Recomand:* da.
7. **Facem o comparație măsurată a luptei cu originalul?** Ar cere de la tine cam aceeași luptă, jucată în ambele. *Recomand:* da, după proba în doi; nicio lovitură nu se schimbă înainte să vezi lista.

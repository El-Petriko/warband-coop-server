# Roadmap: Alpha 1.2 → Beta 1.0 → 1.0

Scris 2026-12-27, pe `l13-decizii` (`a3ea5ed`, Alpha 1.1). Doar citit; nimic pornit sau testat. **De aprobat de El-Petriko.**
Jurnale: `~/Projects/warband-coop-server/jurnale-test/` (`2026-12-27` = partide vechi, din 26 și 27.12; `…-alpha-1.1`). ID-urile V/S/M/G vin din `l13-raport.md`, care nu e pe ramură: e în `~/Projects/warband-coop-server/docs/`.

**Atenție:** în toate jurnalele de campanie ale acestor partide există o singură trupă de jucător (`parti=#240`). Doi clienți au rulat doar în testele automate în joc din 26.12, pe același calculator (`l3`, `l5`). **Doi oameni, pe două calculatoare, nu au jucat încă.**

## 1. Față de vanilla

„Probat” = văzut într-o partidă (jurnal sau cuvântul lui El-Petriko), cu versiunea de atunci. Testele fără joc nu se pun.

| Funcția | Stare | Dovada |
|---|---|---|
| Mers pe hartă, lin | probat în joc | `l10c-proba-2.md` |
| Pauză cu Space | probat în joc (înaintea regulii noi de timp) | `l11b-pauza.md` |
| Lupte pe câmp, un jucător | probat în joc | jurnale: `SAVAS BITTI` #4–#12, #1–#2 |
| Lorzi care atacă și vin în ajutor | probat în joc | jurnale: `LORD SALDIRDI`, `SAVAS DESTEK` |
| Captivitate și eliberare | probat în joc | `l10f-proba-3.md` |
| Scene de oraș | probat în joc | jurnale: `SAHNE ACILDI` (Praven, Sargoth) |
| Turneu: intrare în arenă | probat în joc (restul turneului nedovedit) | jurnale: `TURNUVA` |
| Comerț | probat în joc (o singură tranzacție) | jurnale: `TICARET` 13:41 |
| Personaj nou cu puncte libere | probat în joc | Alpha 1.1: `COOP-CHAR` 4/6/10 → 0/0/0 |
| Prada în fereastra originală | probat în joc; uneori refuz de inventar | Alpha 1.1: `COOP-LOOT`; `prompt-alpha-1.2.md` |
| Rămas pe câmp după victorie, ieșire cu Tab | probat în joc | Alpha 1.1: `CIKIS sebep=1` |
| Doi jucători în aceeași luptă, revenire după cădere | probat în joc, doar automat | `l5-doi.md` |
| Ordine instant în luptă | făcut, **nu merge** | `STATE.md`, problema din Alpha 1.1 |
| Ctrl = timp repede | făcut, **nu merge bine** | `TODO.md`; Alpha 1.1: `IZ-ZAMAN` |
| Lumea stă cât nu se mișcă nimeni; clic care o pornește | făcut, cu probleme | `l13-decizii.md`; `prompt-alpha-1.2.md` |
| Taste după pauză lungă, ieșire din joc, fără hartă înainte de luptă | făcut, neîncercat | `l16-probleme.md` |
| Meniul nou din terminal | făcut, neîncercat | `l15-meniu.md` |
| Fereastra originală de dialog pe hartă, relație în ea | făcut, neîncercat | `l11d-dialog.md`, `l13-decizii.md` |
| Dificultate, mărimea bătăliei, pierderi la absență (D2–D6) | făcut, neîncercat | `l13-decizii.md` |
| Questuri, inclusiv pentru doi | făcut, neîncercat (niciun quest în jurnale) | `l14-singleplayer.md` |
| Fiefuri, rapoarte, regat, pretendenți, căderea regatelor | făcut, neîncercat | `l14-singleplayer.md` |
| Arenă liberă, curtare, căsătorie | făcut, neîncercat | `l14-singleplayer.md` |
| Asedii cu jucător | făcut parțial, neîncercat | jurnale: doar asedii NPC ridicate |
| Doi oameni, de la distanță | făcut, neîncercat | `l7-distanta.md`, `l3-doi-jucatori.md` |
| Prizonieri și trupe salvate în fereastra originală | probat în joc | `tests/e2e_spoils.sh`, `l17-prizonieri.md` |
| „Retire” | lipsește | `action_retire` în `_HIDE`, `module_coop_menus.py` |
| Prologul cu negustorul | lipsește (sărit prin decizie) | niciun `meet_with_merchant` în `module_coop_*.py` |
| Comerț/prizonieri direct din scenă | lipsește (mesaj de trimitere în meniu) | `module_coop_dialogs.py:85` |
| Uși și treceri de pe străzi (nu porțile) | lipsește din cod; în joc: neverificat | `set_passage_menu` scos, `module_coop_menus.py:206` |
| Turn de asediu | lipsește | niciun `belfry` în modul |
| Scut crăpat, lance fixată, „shot difficulty” | lipsește | niciun `ti_on_shield_hit`, `couched` în modul |
| Texte fără etichete (`[SIEGE]`, „Connecting to Campaign Map...”) | lipsește | `module_coop_scripts.py:4847`, `:10562`, `module_coop_defense.py` |
| Repornirea unui server de luptă înghețat; limită la reporniri | lipsește | `launcher/coop:1018` verifică doar `poll()` |
| Curățarea jurnalelor vechi | lipsește | nimic în `launcher/coop` |
| Copii de siguranță pe ore | lipsește (sunt ultimele 5 și 7 zile) | `launcher/coop:13` |

## 2. Ce e riscant

1. **Doi oameni reali, neprobat.** Rețeaua, întârzierea și alegerile simultane în meniuri pot scoate probleme pe care un singur jucător nu le vede.
2. **Testele fără joc nu garantează jocul.** Reparația ordinelor avea teste și tot nu merge. Testele `e2e_*` nu au mai fost rulate după schimbările din L12–L16.
3. **Timpul pe hartă e cârpit** (`TODO.md`). De el atârnă pauza, tastele, întâlnirile și protecția după luptă.
4. **Pradă și inventar.** „Inventory changes rejected” după pradă: nu știm dacă se pierd obiecte.
5. **Lucruri mari, niciodată jucate:** asediu, quest, fief, regat.
6. **Petice pe motor la adrese fixe** și schimbări în Native după poziție sau text (S12): o nepotrivire poate tăia o funcție fără avertisment.
7. **Lupta rulează pe regulile multiplayer** (G2); loviturile „care trec prin inamic” sunt doar măsurate.
8. **Munca e doar pe un calculator:** commiturile de după `8ce6c8e` nu sunt pe GitHub, `main` e rămas în urmă, unele documente nu sunt comise.

## 3. Etape

`cmd:` comandă care iese cu 0, rulată din `~/Projects/warband-coop-wt/l9-scene`. `om:` El-Petriko spune da sau nu.

### Alpha 1.2: cele 5 probleme
- [x] Ctrl, ieșirea din luptă, pauza comună, obiectele refuzate (`l13-decizii`)
- [ ] ordinul cu steag (`l17-ordine`)
- [ ] fereastra de prizonieri și trupe salvate; meniurile când aleg amândoi deodată (`l17-ecrane`)
- [ ] ramurile unite, build, suita, pachetul

Gata când:
- `cmd:` `tools/build-mod.sh && nice -n 19 bash tests/run_all.sh --no-e2e`
- `cmd:` scenariile Alpha din `docs/l18-jucatori-virtuali.md` trec în jocul ascuns
- `om:` cele 5 probleme au dispărut în joc

### Beta 1.0: campania ține în doi
Lista aprobată de El-Petriko pe 2026-12-27 („Ok scrie lista pana la beta ... si incepem implementarile si testele”).

**A. Jucătorii virtuali** (`docs/l18-jucatori-virtuali.md`)
- [ ] simulatorul în memorie, cu comenzi și partide la întâmplare
- [ ] testele existente cu doi clienți trec din nou pe Alpha 1.2
- [ ] scenarii noi în jocul ascuns

**B. Stabilitate și texte** (codurile din `docs/l13-raport.md`, pe `main`)
- [ ] S3, S5: serverul de luptă înghețat e repornit, cu limită la reporniri
- [ ] S4: mesaj clar când îngheață serverul de campanie
- [ ] S6: rezultatul unei lupte nu se pierde la o eroare de citire
- [ ] S1: copii de siguranță din fiecare oră
- [ ] S11: jurnalele vechi se curăță; salvările nu se ating
- [ ] V5, V6: fără etichete tehnice în texte
- [ ] S10: `Invalid Faction ID: 63`

**C. După victorie, partea a doua** (`docs/l17-meniuri.md`, pașii 3 și 4; doar după ce fereastra de prizonieri a fost văzută mergând)
- [x] ferestrele se deschid una după alta, opțiunile vechi dispar (văzut în joc, un jucător, 2026-12-28: `tests/e2e_spoils.sh`)

**D. Mecanici jucate cap-coadă** (întâi jucătorii virtuali, cât se poate; apoi El-Petriko)
- [ ] un asediu
- [ ] 3 questuri: de la un lord, din oraș, din sat
- [ ] un sat sau castel al unui jucător
- [ ] un turneu până la final
- [ ] salvat, oprit lumea, pornit din nou: totul e la loc

**F. Toate mecanicile din vanilla, în doi** (cerut de El-Petriko pe 2026-12-27; se lucrează înainte de E)
Întâi inventarul: `docs/l19-mecanici-doi.md`, un rând pentru fiecare mecanică din Native (meniuri, dialoguri, questuri, declanșatoare), nu doar pentru cele de mai jos.
La fiecare rând: merge pentru jucătorul 1, pentru jucătorul 2, pentru amândoi deodată, în conflict (unul rege și unul vasal, regate diferite, unul absent); cum e dovedit: cod, simulator, joc ascuns.
O regulă pentru doi care nu există încă primește varianta cea mai apropiată de vanilla; întrebare doar dacă schimbă jocul.
- [ ] turnire: înscriere, runde, pariuri, premiu; amândoi în același turneu, în echipe diferite sau unul contra altuia
- [ ] ospețe: invitație, participare, ospăț dat de un jucător, celălalt invitat
- [ ] curtare, poezii, duel, cerere, nuntă; amândoi curtează aceeași doamnă
- [ ] toate questurile de lord, doamnă, oraș și sat, pentru 1, 2 și amândoi
- [ ] fiefuri: clădiri, venituri, garnizoană, cufăr, ateliere, apărare
- [ ] mercenar, vasal, mareșal, regat propriu, ministru, soli, pretendenți; un jucător rege și celălalt vasal
- [ ] captivitate, evadare, răscumpărare; un jucător îl eliberează pe celălalt
- [ ] companioni: recrutare, certuri, misiuni; același companion cerut de amândoi
- [ ] taverne: mercenari, călători, negustori de sclavi, cărți; arenă și antrenament
- [ ] sate ocupate de bandiți, bârloguri, ambuscade, caravane, jaf

**E. Proba în doi oameni** (în jur de 2027-01-10)
- [ ] instalare pe al doilea calculator, conectare
- [ ] unul în luptă, celălalt pe hartă; apoi amândoi în aceeași luptă
- [ ] pauză, Ctrl și același meniu, folosite de amândoi
- [ ] unul iese brusc și revine

Gata când: toate criteriile din secțiunea 4.

### 1.0: restul mecanicilor
În ordine: (1) regat, pretendenți, căsătorie, captivitate, companioni, cap-coadă; (2) meniuri și ferestre originale: M1 (imagini și sunete rămase), M5, M7, M13, G1; (3) M6 uși, M10 foamea companionilor, V7 veștile pierdute; (4) asedii complete (G4); (5) comparație măsurată a luptei cu vanilla (G2), apoi reparații punctuale.

Gata când:
- `cmd:` suita de la Alpha 1.2, plus `bash tests/e2e_battle_two.sh && bash tests/e2e_battle_two.sh`
- `om:` fiecare rând din tabel e „probat în joc” sau trecut în secțiunea 5.
- `om:` o campanie de doi, fără nicio problemă blocantă în ultimele 3 sesiuni.

De probat: jurământ la un rege, război și pace; regatul vostru; nuntă și ospăț; captivitate până la eliberare; un companion cu misiune.

## 4. Criterii de trecere la Beta (propunere)

Toate, pe aceeași versiune instalată:

| # | Criteriu | Cum se verifică |
|---|---|---|
| B1 | Suita fără joc trece | `cmd:` ca la Alpha 1.2 |
| B2 | Teste cu doi clienți, de două ori la rând | `cmd:` `bash tests/e2e_two.sh && bash tests/e2e_two.sh && bash tests/e2e_battle_two.sh && bash tests/e2e_battle_two.sh` |
| B3 | 3 sesiuni la rând în doi oameni, minim 60 de minute și 3 lupte fiecare | `om:` |
| B4 | În acele sesiuni: zero căderi, zero blocaje care cer repornire, zero salvări, obiecte sau oameni pierduți | `om:` |
| B5 | Zero erori de script în jurnalele lor | `cmd:` `! grep -q 'SCRIPT ERROR' <jurnalele sesiunii>` |
| B6 | Zero mesaje „Inventory changes rejected” | `om:` (mesajul nu ajunge în jurnale; devine `cmd:` după ce serverul îl scrie) |
| B7 | Ordine și Ctrl fără întârziere simțită | `om:` (ținta din jurnal: sub 100 ms de la tastă la server) |
| B8 | Zero atacuri între apariția pe hartă și prima comandă | `om:` |
| B9 | Un asediu, 3 questuri și un fief duse cap-coadă în joc | `om:` + rândurile din jurnal |
| B10 | Nicio problemă blocantă deschisă | `om:` |

Pragurile din B3 și B7 sunt propuneri; el le poate schimba.

## 5. Ce rămâne în afara 1.0, și ce hotărăște El-Petriko

**Propun afară:** prologul cu negustorul; „Retire”; scut crăpat, lance fixată, „shot difficulty” (cer petic în motor); măiestrie anunțată în luptă; rapoarte de prețuri și producție ca fereastră originală; mai mult de doi jucători.

**Hotărât pe 2026-12-27:** timpul pe hartă = pauză comună (`l17-timp.md`); în meniuri fiecare alege pentru el (`l17-meniuri.md`); proba în doi, peste două săptămâni.

**De hotărât de El-Petriko:**
1. Turnul de asediu: în 1.0 sau după? (restul asediului intră la D)
2. Când se trimit pe GitHub commiturile noi și când se unește în `main`?
3. Pragurile din secțiunea 4 rămân propuneri până le confirmă sau le schimbă.

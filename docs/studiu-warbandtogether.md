# Studiu: WarbandTogether sau implementare proprie?

Data: 2026-12-25. Doar citire de cod și de pagini publice; nimic rulat, autorul necontactat.
Surse: `Night1099/WarbandTogether` la commit `c993207` (v0.0.91) și `OmerF-CS/Warband-Together` la `e5e7500`.
Căile fără alt prefix sunt din primul repo; `WT/` = `wse2work/Native-Coop-master/`. Ce e deducere e marcat **[deducere]**. Nu e sfat juridic.

## Concluzii

1. **Nu construim pe WarbandTogether.** Autorul lasă intenționat proiectul fără licență, iar codul C e legat de o versiune WSE2 (motorul modificat pe care rulează modul) deja depășită.
2. **Din cele trei căi cerute, recomand codul propriu pe WSE2, în variantă mică:** hartă comună, lupte împreună, salvare. Campania completă nu e realistă ca primă țintă.
3. **A apărut o a patra cale, care trebuie probată înainte să scriem cod:** `OmerF-CS/Warband-Together`, publicat pe 24 decembrie 2026.
   Are licență (CC BY-NC-SA 4.0: folosire și modificare necomercială, cu atribuire și aceeași licență), WSE2 curent și mult mai multe sisteme.
   E însă foarte nou, iar versiunile v41–v51 sunt notate chiar de autor „oyunda denenmedi” (neîncercate în joc).
4. Cifra „46 din 181 gata” e prea bună: 11 dintre ele sunt „Not in coop” (excluse). Funcționează **35 din 181, adică 19%**.
5. Toate căile cad dacă WSE2 nu merge sub Proton. Proba din sesiunea soră decide prima.

**Ordinea propusă:** proba WSE2 → proba Warband-Together (OmerF-CS) sub Proton, cu doi jucători → dacă trece, pornim de la el; dacă nu, varianta mică proprie.

## 1. Drepturi

| Componentă | Ce scrie | Dovada |
|---|---|---|
| WarbandTogether, codul propriu | „intentionally ships **no license file**” | `CONTRIBUTING.md`, secțiunea „Contribution license grant” |
| GitHub: „Other / NOASSERTION” | Nu e o licență: nu există fișier `LICENSE`; `license.url` e `null` | `gh api repos/Night1099/WarbandTogether` |
| ENet, Lua | MIT | `THIRD_PARTY_LICENSES.md`, care spune și că **nu** acoperă codul modului |
| Contribuții | Contributorul dă întreținătorilor drept perpetuu și irevocabil; nu primește nimic înapoi | `CONTRIBUTING.md` |
| WSE original (cmpxchg8b) | WTFPL, dar e alt program decât WSE2 | https://github.com/Swyter/wse |
| WSE2 (K700) | Nicio licență în repo-ul de versiuni sau în README-ul SDK-ului; pare distribuit doar ca binar | https://github.com/Ruslan-700/WSE2-Releases |
| Module System (TaleWorlds) | Termeni negăsiți | vezi „Necunoscut” |
| OmerF-CS/Warband-Together | CC BY-NC-SA 4.0 pe codul propriu; baza rămâne sub termenii TaleWorlds | `LICENSE`, `THIRD_PARTY_LICENSES.md` din acel repo |

Ce înseamnă pentru WarbandTogether:
- **Joc privat:** README-ul invită la descărcare și joc, deci folosirea ca jucător e în intenția autorului **[deducere]**.
- **Fork pe GitHub:** butonul e permis (există 8 fork-uri; termenii GitHub dau altor utilizatori dreptul de a vedea și a face fork în platformă).
  Asta nu dă drept de a modifica și distribui în altă parte. Verificat doar din cunoștințe generale, nu recitit azi.
- **Contribuție:** acceptată explicit, dar codul rămâne la ei, fără licență pentru noi.
- **Refolosire de cod:** fără permisiune scrisă, nu.
- O permisiune de la Night1099 ar acoperi doar ce a scris el. `docs/flows/siege.md` (rândul 4 din audit) spune că o parte din design vine dintr-un
  mod coop mai vechi, iar folderul se numește `Native-Coop-master`. Trebuie întrebat ce e al altora.

**Necunoscut:**
- Termenii WSE2: firul oficial de pe forum e în spatele unei verificări anti-bot, pe care n-am ocolit-o. Un rezumat de căutare spune că firul
  le cere modderilor să includă WSE2 în pachet; e un semn bun, nu o licență.
- EULA Warband: pagina Steam `48700_eula_0` dă eroare la încărcare; în folderul local al jocului n-am găsit textul.
- Consecință: ținem repo-ul fără binare WSE2 și fără fișiere ale jocului; fiecare le ia de la sursă.

## 2. Stare

Numărat din `roadmap.json` (182 de intrări; una e în afara campaniei, deci 181):

| Etapă | Works | In testing | Partly | Known issue | Planned | Neevaluat | Exclus |
|---|---|---|---|---|---|---|---|
| Adventurer (124) | 33 | 13 | 22 | 14 | 30 | 10 | 2 |
| Mercenar și vasal (18) | 1 | 0 | 1 | 3 | 13 | 0 | 0 |
| Lord (8) | 0 | 0 | 0 | 1 | 6 | 1 | 0 |
| Suveran (2) | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| Paritate completă (29) | 1 | 2 | 1 | 6 | 6 | 4 | 9 |

Din cele 35 „Works”, câteva sunt unelte interne (`dev_tooling`, `dedicated_ghidra_project_stale`, `debug_launcher`), nu lucruri de joc.

**Eșantion verificat în cod** (există și e legat; neîncercat în joc):
- Salvare: `WT/module_coop_scripts.py:7958` (`auto_save`) și `:7971` (toți jucătorii); pornită din `WT/module_simple_triggers.py`, în jurul liniei 4625.
- Salarii: `WT/module_coop_scripts.py:13882`, cu datorie și zile ținute per jucător.
- Intrare și reîncărcare personaj: `:9889` și `:9688`.
- Asedii: merg, dar simplificat: o singură rundă, turnul deja lipit de zid (`docs/flows/siege.md`, rândurile 2 și 4).
- Gaură confirmată: `:1779` încheie lupta la cererea oricui, fără verificare de admin (e și în roadmap, și în PR 4).

**Ce lipsește și doare:** pradă din lupte, discuții cu lorzii pe hartă, tabără, turnee, arenă, raiduri, apărarea cetăților, jurământ, feude, regat, căsătorie.
**Cele mai grele [deducere]:** facțiune per jucător, feude și regat (scripturile originale presupun un singur jucător, `trp_player` / `p_main_party`),
apoi lumea care reacționează la fiecare jucător și vizitele în oraș împreună.

**E viu?** Da, dar e proiectul unui singur om:
- 26 de commit-uri publice, toate ale lui Night1099, din 20 iulie până pe 27 noiembrie 2026; sunt exporturi dintr-un repo privat.
- 10 versiuni; ultima, v0.0.91, are 199 de descărcări; repo-ul are 31 de stele.
- PR 1 (11.354 de linii, extern) nu a fost îmbinat, ci rescris de mână în v0.0.8, cu credit.
- PR 4 (extern, mic, bine testat) și issue 5 stau fără răspuns din 11 decembrie.
- Un fork, `JulianAM5/WarbandTogether`, e cu 20 de commit-uri înainte (circa 3.500 de linii în scriptul coop, toate din 16 decembrie: misiuni de la lorzi,
  contracte, prizonieri, discuții pe hartă). Nu are PR deschis în upstream și nici el nu are licență.

## 3. Arhitectură

```
client (o fereastră) ──7240──> server de campanie (WSE2 dedicated campaign)
        │                           │ ENet, port 7242
        └──7241 + 2×slot──> 1–4 servere de luptă (WSE2 dedicated)
```

- **Starea:** serverul de campanie decide. Lumea stă în salvarea jocului; fiecare jucător are fișiere-dicționar `.wsedict` (cheia: contul Steam sau numele).
  Clientul primește starea și trimite diferențe, validate parțial (`docs/BUILD.md`, „Architecture”; `docs/flows/inventory-sync.md`).
- **Intrarea în luptă:** serverul alege un slot, scrie lupta într-un fișier și anunță portul. Clientul cheamă `multiplayer_connect_to_server`
  din bucla jocului, nu din funcția care primește mesajul (`WT/module_simple_triggers.py`, sub comentariul „Deferred battle-server connect”). Ceilalți apasă B.
- **Ieșirea:** serverul de luptă scrie pierderile pe disc, apoi semnalează sfârșitul. Ele se aplică **abia când jucătorul revine și personajul e încărcat**.
  Dacă nu revine nimeni, slotul rămâne ocupat până la repornire (`docs/flows/battle-pipeline.md`, „Invariants”).
- **Salvare:** la 20 de minute de joc și la plecarea ultimului jucător. Un crash poate pierde până la 20 de minute **[deducere]**.
- **Unele lupte rulează local**, pe client, ca misiune single-player; rezultatul vine de la client.

| Strat | Mărime | Rol |
|---|---|---|
| Module system (Python) | 31.320 de linii în `module_coop_*.py` | aproape toată logica |
| C/DLL | ~7.200 de linii + ENet | legătura între servere, tunel Steam, 9 hook-uri în motor, rapoarte de crash |
| WSE2 | binar extern | modul campanie multiplayer, dicționare, conectare din script |

**Legat de Windows:** DLL-uri încărcate prin `winmm.dll` și `dinput8.dll` false, assembler MSVC pe 32 de biți, adrese fixe (`src/shared/warband_addrs_wse2.h`),
lansatoare `.bat`, registrul Windows (issue 5: serverul de luptă citește de acolo ultimul modul jucat). Clientul livrat are și 4 modificări binare (`docs/wse2-binary-patches.md`).
Sub Proton pot merge, dar DLL-urile false cer `WINEDLLOVERRIDES` **[deducere, de confirmat din probă]**.

## 4. Calitate

**Bun:** dosare pe fluxuri cu invarianți și lista de probleme, hook-uri care verifică octeții înainte de scriere, reguli clare de validare.
**Slab ca bază:**
- Testele există doar în repo-ul privat: `docs/BUILD.md` vorbește de `tests/` și `build_tests.bat`, care lipsesc din cel public. La fel `docs/DEFERRED.md`, `patches/` și `CLAUDE.md`.
- Un singur fișier de 18.488 de linii ține aproape tot; restul e amestecat în fișierele jocului original.
- **Build pe Linux:** partea Python cere Python 2.7 și schimbarea căii din `WT/module_info.py`; pare portabilă **[deducere, nerulat]**.
  Partea C cere Visual Studio x86; cu MinGW ar trebui rescris assemblerul (11 linii `__asm` în 3 fișiere) și blocurile `__try` (4).
  Nici Python 2.7, nici MinGW nu sunt instalate aici. Resursele modulului nu sunt în repo, ci doar în arhiva de release.

**Probleme de sincronizare recunoscute:** iteme pierdute la companioni, inamicul se mișcă pe hartă în timpul luptei, pierderi greșite după un asediu local,
trupe pierdute în cetatea asediată, rapoarte cu valori vechi. `docs/INSTALL.md` avertizează despre desincronizări în sesiuni lungi.

**Cele mai mari trei riscuri:**
1. **Drepturile:** nu putem distribui o versiune modificată, iar autorul poate opri proiectul oricând.
2. **Versiunea înghețată:** e legat de WSE2 1.1.4.5 (rev. 1145), iar WSE2 e la 1.1.5.8. La fiecare trecere, adresele trebuie găsite din nou.
3. **Un singur om și un repo privat:** testele și notele importante nu sunt publice, iar munca noastră ar aștepta portarea lui manuală.

## 5. Lecții folosibile fără să copiem cod

Fapte despre motor și idei; le reimplementăm din descriere, fără codul lor deschis alături.
1. WSE2 are mod de campanie multiplayer, server dedicat pentru el și `multiplayer_connect_to_server` cu parametru de campanie: o singură fereastră e posibilă.
2. Conectarea la luptă se face din bucla jocului, nu din receptorul de mesaje.
3. Rezultatul luptei: întâi pe disc, apoi semnalul; se aplică o singură dată, după încărcarea personajului, cu identificator de luptă.
4. Ordinea la intrare: întâi abilitățile, apoi inventarul; altfel sloturile din plus se pierd fără eroare.
5. Declanșatoarele simple se opresc cât e deschisă o fereastră a jocului: așa se află că un ecran s-a închis, dar nimic urgent nu trebuie să depindă de ele.
6. Un mesaj repetat către toți (`party_set_flags` la 0,1 s) poate îneca un client; pozițiile nu mai pleacă până nu se golește coada.
7. La server, intervalele declanșatoarelor sunt în ore de campanie, nu în secunde.
8. Personajul se leagă de un identificator stabil, nu de numele jucătorului.
9. Serverul de luptă pornește cu modulul numit explicit, iar în Proton trebuie verificată și valoarea din registru.
10. Pe versiunea x64 de WSE2 există un crash cunoscut când un grup AI intră într-o luptă deja dispărută (`golauncher/files.go` din repo-ul OmerF-CS).

## 6. Comparația căilor

Efortul e relativ la varianta mică proprie (= 1×) **[estimare]**. Reperul din notele sesiunii `2026-12-25_04`: 3–5 mii de linii, ~$50–140, 5–16 h active pentru un prototip.

| Cale | Ce avem primul | Efort | Risc principal | Când eșuează |
|---|---|---|---|---|
| A. Contribuție sau fork WarbandTogether | hartă, târg, lupte, asedii | 0,5× la început, apoi crește | fără drepturi; versiune înghețată | autorul nu răspunde sau DLL-urile nu merg sub Proton |
| B. Cerem licență, apoi construim pe el | la fel ca A | ca A, plus așteptare | răspuns negativ; părți care nu sunt ale lui | nu răspunde (PR 4 așteaptă de 14 zile) |
| C. Cod propriu pe WSE2, mic | doi jucători pe hartă, apoi o luptă comună | 1×; campania completă 10–30× | bug-uri ale motorului pe care le descoperim noi | extindem lista de sisteme prea devreme |
| **D. Pornim de la OmerF-CS/Warband-Together** | aproape toată campania, dacă merge | 0,3–1× pentru Linux și corecturi | cod de o zi public, neprobat în joc la ultimele versiuni | nu merge sub Proton sau autorul n-avea drept să licențieze |

**Varianta mică (C) e realistă.** Conținut: hartă comună, personaj salvat, recrutare și târg simplu, lupte de câmp împreună, revenire automată pe hartă.
Fără politică, feude, asedii și misiuni per jucător. Semn că pasul de bază e fezabil: jurnalul OmerF-CS notează doi jucători conectați pe hartă la „Adım 1”, 12 decembrie.

**Despre calea D, ce am verificat:**
- Nu pare copiat după WarbandTogether: 1 nume de script comun din 288 / 1.388; cel mult 5% linii lungi comune cu partea lui coop, în orice fișier.
  Comparația prinde copierea directă, nu o rescriere.
- 50.485 de linii `module_coop_*.py`, lansator în Go, legătura între servere prin Lua și SQLite, 68 de teste Go și 571 de funcții de test în Python (nerulate).
- WSE2 1.1.5.8 pe 64 de biți; lansatorul modifică și el executabilele, după verificarea sumei SHA.
- Jurnalul lui spune că tunelul a trecut testele sub Wine 9; jocul sub Proton nu apare nicăieri ca încercat.
- Conectarea trece prin Steam (`golauncher/lan.go`), nu prin IP. ZeroTier ar cere pornirea manuală a serverelor sau o modificare **[deducere]**.
- Zero versiuni publicate pe GitHub, zero stele, documentație tehnică în turcă. Fără o arhivă gata făcută, proba cere build local.
- Licența ne obligă ca și modificările noastre, dacă le distribuim, să fie CC BY-NC-SA. Pentru joc între prieteni nu încurcă.

**Ce mi-ar schimba recomandarea:**
- spre D definitiv: doi jucători intră sub Proton, dau o luptă, revin pe hartă și starea rămâne după repornirea serverului;
- spre A/B: Night1099 publică o licență clară **și** trece pe WSE2 curent, iar D pică;
- spre niciuna: serverul de campanie WSE2 nu pornește sau clientul nu poate schimba serverul sub Proton.

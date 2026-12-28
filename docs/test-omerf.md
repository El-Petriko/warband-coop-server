# Test: `OmerF-CS/Warband-Together` ca bază pentru modul nostru

Data: 2026-12-25, două runde. Commit testat: `e5e7500` (protocol v52). Folder de lucru: `~/Games/warband-omerf-test`.
Runda 2 folosește versiunea cerută, **WSE2 1.1.5.8 pe 64 de biți**, cu modificările binare ale autorului (sumele SHA-256 ies exact ca ale lui).
Scripturile probei (`tools-ours/`) nu sunt în repo; `py2run.py` și `tick.cs` sunt acum în `launcher/`.
Rulat în cutie izolată (bubblewrap), cu copie proprie a jocului și prefix Proton propriu. Instalarea Steam și prefixul ei nu au fost modificate.

## Concluzii

1. **Verdict: nu se poate spune încă.** Partea de server e acum dovedită cu versiunea cerută. Lipsește partea decisivă: clientul pe hartă și o luptă terminată.
2. **Serverul merge sub Proton cu 1.1.5.8**: pornește, salvează, reîncarcă, iar serverul de luptă încarcă scene de câmp, tavernă și asediu.
3. **Pauzele de ~2 secunde sunt explicate și dispar.** Lipsea ajutorul din lansator care scrie `wtick` în consola serverului la 50 ms.
4. **Clientul e blocat, nu picat.** Prima pornire cu Steam s-a oprit în `steam.exe` din Proton, înainte de fereastra jocului. A doua pornire,
   cu jurnal de erori, a fost oprită de o verificare automată de permisiuni („Unauthorized Access”). Nu am ocolit-o.
5. **Ce ar lămuri verdictul:** acordul direct al lui El-Petriko pentru repornirea clientului (vezi „Ce blochează restul”).

## Runda 2, pas cu pas

| Pas | Rezultat | Dovada |
|---|---|---|
| 1. Servere: pornire, salvare, reîncărcare | **merge** | „HAZIR” pe 7240; luptă pe 7241 și 7243; `sg00.sav` 3,9 MB; reîncărcat la aceeași oră, 6h; scene 4/4 (1,8 / 4,9 / 3,5 / 1,8 s) |
| 2. Client: conectare, personaj, hartă | **netestat** | jocul nu a ajuns să deschidă fereastra |
| 3. Luptă și întoarcere în aceeași fereastră | **netestat** | depinde de 2 |
| 4. Reconectare, apoi repornirea serverului | **parțial**: lumea goală se păstrează; starea unui jucător e netestată | depinde de 2 |
| 5. Doi clienți | **netestat**; varianta minimă de identitate de test e descrisă la „Clientul” | depinde de 2 |
| 6. Pauzele serverului gol | **rezolvat, cauză dovedită** | cu ajutor: 2 pauze în 100 s (585 ms la pornire, 190 ms la salvare); fără ajutor, același server: 44 în 50 s, până la 3,2 s |

## Ce blochează restul

- Aprobarea dată („Da, la ambele”) acoperă clientul cu Steam, dar verificarea automată a oprit comanda. Nu a spus ce parte a comenzii a deranjat-o.
- Comanda oprită pornea `tools-ours/client.sh 1` în `tools-ours/boxs.sh`, cu jurnal de erori, după ce oprea clientul blocat și crea un folder gol `Steam/config` în prefixul de probă.
- **Ce deschide cutia cu Steam** (`boxs.sh`): rețeaua și lista de procese ale calculatorului (Steam ascultă pe 127.0.0.1:57343), `steam.pipe`, `steam.pid`,
  fișierul de memorie comună al Steam și, doar pentru citire, bibliotecile `linux64`, `linux32`, `legacycompat`.
  Nu deschide: configurația Steam, `userdata`, `steam.token`, prefixul 48700, desktopul. ufw blochează implicit conexiunile venite din afară.
- **Ce s-a aflat până acum:** într-un test separat, cu o comandă simplă în locul jocului, `steam.exe` din Proton a încărcat biblioteca Steam, a citit limba și numărul jocului
  și a lansat comanda. Deci legătura cu Steam pare să meargă din cutie; de ce nu a apărut jocul e neaflat.
- **Altă problemă posibilă:** proba WSE2 a avut nevoie de `d3dx9` de la Microsoft pe 32 de biți. Clientul cerut e pe 64 de biți, iar pe disc nu există varianta pe 64;
  dacă și aici cade cu cea din Proton, va fi nevoie de o descărcare (cere acord). Reparația `winmm_sys.dll` nu se aplică: arhiva aceasta nu are acel fișier.

## Răspunsuri scurte

| # | Întrebare | Rezultat |
|---|---|---|
| 1 | Se compilează pe Linux? | **Modulul: da**, cu un adaptor scris aici. **Lansatorul Go: netestat** (lipsește Go) |
| 2 | Trec testele proprii? | **Da, toate cele rulabile:** 544 + 20 + 5 + 2. Netestate: 68 de teste Go și cele care pornesc WSE2 pe Windows |
| 3 | Server sub Proton: pornire, salvare, reîncărcare | **Merge** cu WSE2 1.1.5.8 |
| 4 | Client | **1.1.4.5 pornește și se randează; 1.1.5.8 nu a ajuns la fereastră. Conectarea, harta, lupta: netestate** |
| 5 | Dependența de Steam | **Doar în lansator.** Calea directă prin IP există parțial |
| 6 | Cele 10 sisteme | **8 prezente, 2 parțiale, niciunul lipsă** (citire de cod) |
| 7 | Teste automate | Server și logică: da, de acum. Clientul: uneltele sunt gata, pornirea e blocată |

## 1. Compilarea

- Autorul cere Python 2.7, `cmd.exe` și Go 1.24+. Niciunul nu e aici.
- `tools-ours/py2run.py` rulează compilatorul original, neschimbat, sub Python 3.14 (convertește din mers sintaxa Python 2).
- Pași, din `~/Games/warband-omerf-test`: `tools-ours/sb.sh tools-ours/build_module.sh`. Durează cam un minut și se termină cu `BUILD_OK`.
- Dovezi că rezultatul e corect: `ID_parties`, `ID_troops` și `ID_factions` ies identice cu cele din repo; cele 1.630 de variabile vechi își păstrează ordinea (salvările depind de ea);
  WSE2 încarcă modulul. Rezultatul nu a fost comparat octet cu octet cu unul făcut de Python 2.7.
- Apoi se copiază peste el `module_files/`, `map.txt` din Native și resursele Native lipsă (asta face lansatorul în mod normal).
- **Lansatorul** (`golauncher/`) e scris pentru Windows: Steam, consola serverului, ferestrele. Pe Linux are doar un Steam fals, pentru interfață.
  Poate fi compilat de pe Linux pentru Windows și rulat sub Proton, dar asta e neîncercat.
- Lansatorul modifică cele trei executabile WSE2 (repară blocaje), doar dacă suma SHA-256 e exact cea din 1.1.5.8. Altă versiune WSE2 e refuzată la client.

## 2. Testele lui

| Suită | Rezultat | Observații |
|---|---|---|
| `test_coop_phase_ab.py` (logica scripturilor, simulată în memorie) | **544/544** | ~45 s, în 6 procese; cere fișierele `ID_*.py` din compilarea nouă, cele din repo sunt vechi |
| `test_coop_ipc.py` (legătura campanie–luptă, SQLite) | **20/20** | cu Lua 5.1 din sistem în locul DLL-ului |
| `run_coop_tests.py` | **5/5** | inclusiv pe `scripts.txt` compilat aici |
| `test_connection_metrics.py`, `validate_coop_strings.py` | **2/2**, texte OK | |
| 68 de teste Go (lansator, tunel) | netestat | lipsește Go |
| `run_coop_runtime.py`, `test_coop_native_*.py`, `test_coop_peer_recovery.py` | netestat direct | cer Windows; prima a fost rescrisă, vezi mai jos |

Testele simulează motorul jocului. Prind greșeli de logică, nu diferențe de comportament ale motorului.

## 3. Serverul, sub Proton Experimental

Cu WSE2 1.1.5.8 pe 64 de biți și modificările autorului, refăcute de `tools-ours/patch_wse2.py`. Runda 1, cu 1.1.4.5, a dat aceleași rezultate la pornire, salvare și scene.

- **Pornire:** `[COOP] HAZIR: dunya calisiyor` („gata, lumea rulează”), UDP 7240 deschis pe toate interfețele, la 1–6 s după încărcare.
- **Salvare:** `wsave` a scris `sg00.sav` în ~0,1 s, fără să blocheze vizibil lumea.
- **Reîncărcare:** aceeași oră a campaniei. Conținutul nu a fost comparat mai adânc, iar fără jucători nu exista stare de personaj.
- **Scene cerute artificial** (`tools-ours/scene_smoke.py`), 4/4, cu revenire la „liber” după fiecare. Arată încărcarea scenei, nu o luptă cu oameni.
- **Pauzele:** serverul gol, fără jucători, avansează abia când primește ceva în consolă. Lansatorul autorului trimite `wtick` la 50 ms;
  `tools-ours/tick.cs` face același lucru. **Orice lansator al nostru trebuie să aibă acest ajutor.** Comportamentul cu jucători conectați e netestat.

## 4. Clientul

- **1.1.4.5 (runda 1):** pornește pe ecran virtual, se randează prin DXVK, primește mouse și tastatură; profil și personaj create automat.
  La conectare apare „Please enter your serial key”, fiindcă în cutie nu era Steam. Nicio cheie nu a fost citită, introdusă sau ocolită.
- **1.1.5.8 cu Steam (runda 2):** oprit înainte de fereastra jocului, vezi „Ce blochează restul”.
- Modificările autorului la client nu ating locurile din program unde se folosește cheia serială (verificat pe adrese).
- **Doi clienți pe un singur cont vor fi refuzați [deducere]:** serverul recunoaște jucătorul doar după `player_get_unique_id` și respinge dublurile (`module_coop_scripts.py:410`).
- **Identitatea de test, schimbarea minimă în copia noastră [propunere, neîncercată]:** un script comun `coop_player_uid` în locul apelurilor directe `player_get_unique_id`
  (câteva zeci, în ~12 fișiere, inclusiv în misiunile de luptă; se pot înlocui automat la compilare). Dacă o setare `test_identity=1` e pornită, întoarce un număr fix
  calculat din numele jucătorului (ex. `test1`, `test2`); altfel, identificatorul adevărat. Serverele de hartă și de luptă trebuie să dea același număr. Setarea e oprită implicit.
  Rămâne de aflat dacă motorul însuși refuză doi clienți cu aceeași cheie înainte să ajungă la modul; atunci e nevoie de al doilea cont cu jocul.

## 5. Steam și conexiunea directă

- **Ce face Steam:** camere, invitații și transportul datelor între calculatoare, totul în `golauncher/` (`steam_windows.go`, `tunnel.go`, `lan.go`).
  Opțiunea „LAN” doar găsește camera; datele trec tot prin Steam.
- **Jocul vorbește mereu cu 127.0.0.1**, iar lansatorul duce pachetele mai departe. Gazda se conectează deja fără tunel, deci protocolul direct e folosit.
- La primul pas din decembrie autorul avea exact varianta A: `tools/pack_step1_client.py:49` face un `connect_direct_ip.bat` cu redirecționare UDP pentru Radmin VPN / Tailscale.
  Acoperă doar portul hărții (7240), nu și pe cele de luptă. Tot acolo indică meniul „Join a Campaign → LAN”.

| Variantă | Ce se schimbă | Greutate [estimare] |
|---|---|---|
| A. Redirecționare UDP la invitat | Nimic în mod: 127.0.0.1:7240 și 7241, 7243 … 7263 trimise la adresa ZeroTier a gazdei | mică; bună pentru probă |
| B. Adresă în mod | Cele două adrese fixe, `module_coop_scripts.py:1453` (spre luptă) și `:6120` (înapoi la hartă), citite dintr-o setare; plus `--address` la pornire | mică: câteva zeci de linii și teste |
| C. Lansator propriu pentru Linux | Script care pregătește modulul, aplică modificările WSE2, pornește serverele și trimite `wtick`/`wsave` | medie: înlocuiește ~7.000 de linii Go, necesare doar în parte |

Recomand A pentru probă, apoi B + C. Toate sunt neîncercate. Prin ZeroTier dispar parola și verificarea de versiune din tunel; ne bazăm pe rețeaua privată.

## 6. Cele 10 sisteme, din cod

„Prezent” = lanțul e legat cap la cap (client, server, efect, răspuns), **nu** că a fost văzut în joc.

| Sistem | Stare | Slăbiciunea principală |
|---|---|---|
| Mișcare pe hartă | prezent | o face motorul WSE2; modul doar urmărește și blochează |
| Lupte | prezent | adresa fixă 127.0.0.1; campania se încrede în rezultatul scris de serverul de luptă |
| Trupă | prezent | sincronizare tăiată la 63 de tipuri de trupe |
| Inventar | prezent | verificat de server; o singură nepotrivire respinge toată schimbarea |
| Comerț | prezent | aur și marfă pe server; protocol propriu, complicat |
| Misiuni | **parțial** | doar primul care ia o misiune o are vie în motor; ceilalți primesc o copie |
| Asedii | **parțial** | nu am găsit cod pentru turnul de asediu; timp de pregătire după formulă proprie |
| Facțiuni | prezent | variabilele originale se schimbă pe rând pentru fiecare jucător |
| Salvare | prezent | pe server: la 24 h de joc, la evenimente și când pleacă ultimul; datele jucătorilor sunt în salvare |
| Reconectare | prezent | legată doar de identificatorul unic; dacă se schimbă, personajul nu mai e găsit |

Limite: 16 jucători, 12 servere de luptă. În codul coop nu există TODO/FIXME, dar jurnalul marchează v41–v50 „oyunda denenmedi” (neîncercat în joc).
Tunelul e notat ca trecut prin teste sub Wine 9; jocul sub Proton nu e menționat nicăieri.

## 7. Ce se testează automat

- **De acum, fără nimic în plus:** compilarea, 571 de teste de logică, pornire–salvare–reîncărcare, încărcarea scenelor. Din `~/Games/warband-omerf-test`:
  `tools-ours/up.sh [--load-game]` (cutie, ecran, server, ajutor), `tools-ours/battles.sh`, `scene_smoke.py`, `tools-ours/stop.sh` (oprește doar procesele probei; `-n` le listează).
  Salvarea: `echo wsave > tmp/concmd`.
- **După deblocarea clientului:** `BOX=boxs.sh tools-ours/up.sh`, apoi `client.sh 1`, `act.sh` (mouse, taste, ecranul citit ca text).
- **Cu a doua identitate:** doi jucători, reconectare în timpul luptei.
- **Cere om:** fluiditatea luptei și a hărții, întârzierea reală prin ZeroTier cu un prieten, dacă ecranele sunt clare, sesiuni lungi.

## Descărcări

- **Făcută, cu acord:** `WSE2.zip` 1.1.5.8, 83.095.376 octeți, din https://github.com/Ruslan-700/WSE2-Releases/releases/download/v1.1.5.8/WSE2.zip,
  SHA-256 `3aa3290f92d128b267db3385679ae004fe66c2264e355925f98a384585db2e1d` (exact cea așteptată).
- **Neaprobată, opțională:** `go1.26.12.linux-amd64.tar.gz`, 67,1 MB, https://go.dev/dl/go1.26.12.linux-amd64.tar.gz, pentru lansator și cele 68 de teste ale lui.

## Riscuri

1. **Neprobat în joc.** Nici autorul nu a încercat ultimele versiuni; defectele se văd abia cu doi jucători.
2. **Legat de o singură versiune WSE2**, prin sume SHA și modificări la adrese fixe. La fiecare WSE2 nou se refac sau rămânem pe 1.1.5.8.
3. **Cod mare, al altcuiva:** ~50 de mii de linii coop, documentație în turcă, un singur autor.

## Ce ar decide

- **Bază bună:** cu 1.1.5.8, un client intră pe hartă, dă o luptă, revine în aceeași fereastră, iar starea lui rămâne după repornirea serverului.
- **Bază proastă:** clientul de 64 de biți nu merge sub Proton, trecerea hartă–luptă–hartă cade sau pauzele revin cu jucători conectați.

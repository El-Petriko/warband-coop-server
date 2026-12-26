# L5: doi jucători în aceeași luptă

Data: 2026-12-26. Ramura `l5-doi`. **Stare: partea fără joc e gata. Nimic din L5 nu a rulat încă în joc; `tests/e2e_battle_two.sh` e scris și nerulat.**

## Lansatorul
- `prepare_directx()` pune lângă joc `d3dx9_43.dll` și `D3DCompiler_43.dll` pe 64 de biți, din `directx_Jun2010_redist.exe` (Microsoft, SHA-256 verificat), și
  `d3d9.dll` (DXVK) din Proton. Arhiva e căutată în `~/.cache/winetricks/directx9/` sau la `[paths] directx`; nu rulează nimic din ea, doar o desface cu
  `cabextract`. Dacă `<folder de lucru>/directx` conține deja cele două fișiere, le folosește pe acelea. Fără arhivă, lansatorul avertizează și continuă.
- Clientul pornea cu `d3dcompiler_42=n`; biblioteca cerută este `d3dcompiler_43`. Corectat.
- `py2run.py` și `tick.cs` există doar în `launcher/`.

### De ales la unirea cu `l7-distanta`
- `prepare_directx()` există în ambele ramuri, deci va fi conflict în `launcher/coop`. **Se păstrează varianta din `l5-doi`**: ia bibliotecile din
  `<folder de lucru>/directx`, unde le pune `launcher/instaleaza`, exact ca varianta L7; în plus, dacă lipsesc, le scoate din arhiva de pe disc.
  `d3dcompiler_43` e la fel în ambele. Încercat: testele pachetului (`tests/test_package.py` din L7) trec cu lansatorul de aici.
- `instaleaza` are propria copie a funcției `extract_directx`. După unire o poate folosi pe cea din lansator; nu e obligatoriu.
- `tests/run_all.sh`: se păstrează varianta din `l5-doi`, care ia singură orice `tests/test_*.py`.

## Ce am verificat în cod
| Întrebare | Răspuns |
|---|---|
| Clientul 2 care pleacă spre luptă e recunoscut? | Da. La ieșire, trupa e găsită după numărul conexiunii, nu după adresă sau nume. Test cu adresa și numele goale. |
| Pierderile, aurul și prada sunt separate? | Da, și un rezultat venit de două ori se aplică o dată. Test cu doi câștigători, al doilea cu identitatea de test. |
| Cine cade din joc poate reveni în aceeași luptă? | **Nu mereu.** Două defecte, reparate. |

### Defecte reparate în mod
1. **Jucătorul căzut putea rămâne blocat.** Conexiunea lui moartă rămânea un timp pe serverul de luptă, iar la revenire era refuzat ca dublură. În plus, `coop_kick`
   nu făcea nimic pe serverul de luptă, deci refuzatul nici nu era scos. Acum conexiunea veche e închisă când campania anunță că jucătorul e din nou pe hartă,
   iar `coop_kick` merge pe ambele servere.
2. **Însoțitorii învățau de două ori.** Experiența și exercițiul cu armele se dădeau la plecare și încă o dată la sfârșit, dacă trupa revenea. Acum numărătoarea
   lor pornește de la zero după plecare (`coop_heroes_sent`), ca la jucător.

Testele pentru ele au picat înainte de reparație și trec acum.

### Schimbări doar pentru probă
- Cu lumea de test **și** identitatea de test pornite, „Fight looters here” îl aduce lângă tine pe celălalt jucător și îl pune să te urmeze, deci intră în aceeași luptă.
- Linia `TEST TRUPA` are în plus `esya=<obiecte în rucsac>`, înainte de `altin=`.

## Testul `tests/e2e_battle_two.sh`
Lansatorul (o copie, în `~/Games/warband-coop-e2e-two`) pornește campania și serverele de luptă. Clienții sunt cei din folderul de probă, cu prefixul lor (`pfx1`).

1. Doi jucători, două trupe diferite, aceeași luptă, până cade cineva (cel mult 4 lupte). Fiecare ia prada proprie.
2. Clientul 2 e omorât cu SIGKILL în luptă, repornește și apasă „Ride back into the battle.”. Dacă lupta se termină înainte, se încearcă iar (cel mult 4).

După fiecare luptă, `tests/battle_check.py` compară fiecare trupă cu fișierele serverului de luptă: morți, răniți, aur, plecarea și revenirea numărate o dată.
Apoi testul cere încă un raport identic, ca să vadă că nimic nu se aplică a doua oară. Un atac pe hartă sau o luptă pierdută înseamnă ghinion: se rulează din nou.

## Verificat fără joc
- `COOP_TEST_DIR=<folder temporar> tests/run_all.sh --no-e2e`: toate trec, în ~41 s (testele lansatorului rulează acum câte 8 odată). Modulul a fost compilat acolo cu `tools/build-mod.sh`.
- Extragerea DirectX din arhiva adevărată.
- Din `e2e_battle_two.sh`: sintaxa, pregătirea copiei lansatorului și funcțiile de citire și click, pe date false. `battle_check.py` are teste proprii, inclusiv cu cifre greșite.

## Proba în joc, pași exacți
Condiții: Steam pornit, niciun client sau server de probă, porturile UDP 7240–7247 libere. Din această copie git:

1. Modulul în folderul de probă (~2 minute); trebuie să apară `BUILD_OK`:
   ```bash
   nice tools/build-mod.sh
   ```
2. Doar pregătirea, fără să pornească nimic:
   ```bash
   COOP_E2E_BATTLE_TWO=1 COOP_E2E_SETUP_ONLY=1 bash tests/e2e_battle_two.sh
   ```
3. Proba (estimare: ~15 minute prima dată, cu copierea jocului și compilare, apoi ~10):
   ```bash
   COOP_E2E_BATTLE_TWO=1 bash tests/e2e_battle_two.sh
   ```
4. La eșec: `host.out`, `fail1.*`, `fail2.*`, `files/` din `~/Games/warband-coop-e2e-two` și `work/game/Logs/`.
5. După primul PASS, încă o dată; apoi se șterg blocul „NERULAT” și verificarea `COOP_E2E_BATTLE_TWO`. Până atunci `run_all.sh` fără `--no-e2e` arată FAIL la el, intenționat.
6. `bash tests/e2e_battle.sh`: drumul cu un singur jucător trebuie să meargă ca înainte.

## Ce poate face doar omul
Clientul pornit chiar de lansator (`launcher/coop host`) are prefix propriu și va cere **cheia serială** la prima pornire. Testul nu trece pe acolo și nu atinge cheia.

## Nedovedit
- Tot ce ține de joc: doi clienți în aceeași luptă, identitatea de test pe serverul de luptă, revenirea după cădere, bibliotecile DirectX puse de lansator.
- Dacă motorul refuză numele de profil cât timp conexiunea veche mai există. Închiderea ei ar trebui să rezolve și asta.
- Dacă revenirea încape în timpul unei lupte. În jurnalele L3, repornirea până la intrare a durat ~10 s; o luptă ține 65–130 s.
- Locurile clickurilor din ecranul de după luptă (prada) nu au fost folosite de niciun test până acum.
- Memoria: doi clienți și cinci servere pe 13 GB.

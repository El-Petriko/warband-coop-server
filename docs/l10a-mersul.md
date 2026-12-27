# L10a: netezirea mersului pe hartă

Stare 2026-12-26: **codul e scris, probat izolat pe procesor și pus în `files.go`. Nu a fost încercat în joc.**
Ramura `l10-mers`, neunită în `main` și neinstalată.

## Ce s-a schimbat

Clientul desena iconița exact pe poziția primită, iar pozițiile vin de cel mult 30 de ori pe secundă. Acum, la fiecare cadru, iconița parcurge
o parte din drumul rămas până la poziția primită: `desenat + (primit - desenat) * timp cadru / T`. Se schimbă doar desenul, nu poziția partidei.

- **T = 0,1 s** și **pragul = 6 unități de hartă** (2 până la L12): peste prag, saltul e socotit teleportare și se desenează direct. Ambele stau în `tools/map_smoothing.py`.
- Netezirea lucrează doar în starea de rețea 4 (client legat la un server). Un timp de cadru peste T sau nevalid duce la poziția primită.
- În `patches`: salt la `1c3ccf` (fișier `0x1c30cf`), 136 de octeți la `0x140515942` (fișier `0x514d42`, loc de 190) și mărimea secțiunii `.text`
  de la `0x250`, crescută la `0x514a00` ca să cuprindă codul. `patchedSHA` nou: `132b4b01…a4c50245`.

Ca să schimbi T sau pragul: modifici numărul în `tools/map_smoothing.py`, rulezi scriptul, pui cele două linii și suma nouă în `files.go`, rulezi testul.

## Cifrele (simulare, nu joc)

Octeții adevărați, cu mesaje la 33 sau 50 ms, amestecate, și un mers drept. „Pasul cel mai mare” e față de un mers perfect uniform (1,00).
Întârzierea e față de poziția primită. Alunecarea e timpul până când iconița ajunge la 0,02 unități de locul opririi.
Tabelul întreg: `python3 tests/test_map_smoothing.py --table`.

| T | Cadre/s | Viteză | Cadre fără mișcare | Pasul cel mai mare | Întârziere | Alunecare |
|---|---|---|---|---|---|---|
| fără reparație | 60 | 1,5 | 61% | 3,00 | 0 ms | 0 ms |
| fără reparație | 90 | 1,5 | 74% | 4,50 | 0 ms | 0 ms |
| 0,05 s | 90 | 1,5 | 0% | 1,66 | 39 ms | 46 ms |
| 0,08 s | 90 | 1,5 | 0% | 1,42 | 69 ms | 115 ms |
| **0,1 s** | 60 | 1,5 | 0% | 1,36 | 83 ms | 167 ms |
| **0,1 s** | 90 | 1,5 | 0% | 1,35 | 89 ms | 170 ms |
| **0,1 s** | 90 | 3,8 | 0% | 1,35 | 89 ms | 259 ms |
| 0,15 s | 90 | 1,5 | 0% | 1,26 | 139 ms | 328 ms |

**De ce 0,1 s:** peste el, pasul scade puțin, dar întârzierea și alunecarea cresc repede. La viteza 1,5 iconița rămâne în urmă cu ~0,13 unități.

**De la L12 pragul e 6**, pentru Ctrl+Space ×10 (`l12-vanilla.md`). Ce urmează explică pragul vechi, la viteza normală.

**De ce 2 unități:** viteza pe hartă, în unități pe secundă, este viteza calculată de `mbParty::calculateSpeed` × 0,25. Din constantele ei, cu abilitățile
la 10, maximul e ~14 (3,5 unități pe secundă); am folosit 3,8 ca rezervă. Un grup obișnuit, estimat din aceeași formulă, are 1–2 unități pe secundă.
Distanța cea mai mare dintre desenat și primit, la 3,8 și 90 de cadre pe secundă:

| Pauza dintre mesaje | 33 ms | 50 ms | 100 ms | 200 ms | 300 ms | 500 ms |
|---|---|---|---|---|---|---|
| Distanța | 0,43 | 0,47 | 0,58 | 0,86 | 1,19 | 1,91 |

Pragul ține deci și la o pauză de o jumătate de secundă, la viteza maximă. O teleportare sub 2 unități se vede ca o alunecare scurtă.

## Verificat

- **Pe procesor, cu octeții din `files.go` la adresele lor** (`tests/test_map_smoothing.py`): stare diferită de 4, teleportare pe fiecare axă, poziție desenată
  nevalidă, timp 0, negativ, foarte mare, infinit și NaN, mers la 60, 75 și 90 de cadre pe secundă, oprire. Registrele generale, `rsp` și `xmm6`–`xmm15` ies neschimbate.
  Fără petic testul pică. Tot el verifică dacă octeții din `files.go` sunt cei produși de unealtă.
- **Suma:** funcția `patched` din `launcher/coop`, rulată pe executabilul din arhiva WSE2, într-un folder temporar, produce suma din `patchedSHA`.
- `tests/run_all.sh --no-e2e` iese cu 0.
- **Numele de deasupra grupurilor urmează iconița** (citit din cod): `mbGame::createMapLegendMesh` adaugă textul cu `rglEntity::addMesh` în același obiect
  desenat, cel de la `[partidă+0x52b0]` (`1400deab9`, `1400dec16`–`1400dec1e`, `1400d7e4f`). `mbParty::update` doar rescrie textul.
- **Particulele de la mers** citesc poziția desenată (`1c40fe`–`1c412a`).

## Neverificat

- Tot ce ține de joc: că pornește, că harta se deschide, cum arată mersul.
- Mesajele la 33–50 ms sunt o deducție din cod; rata reală nu e măsurată.
- Camera urmărește poziția primită, cu un arc propriu (`11f3b2`–`11f60e`), și nu e în simulare. Cifrele sunt pentru iconița pe hartă, nu pentru
  iconița față de cameră.
- Umbrele și ce valoare are timpul cadrului la revenirea din scenă. Dacă e peste 0,1 s, iconița sare direct la locul ei.
- O partidă ascunsă nu își actualizează poziția desenată (`1c3052`). Când reapare la sub 6 unități, alunecă scurt din locul vechi.

## Fapte despre loc

- `rdi` e partida, `rax` obiectul desenat, `[rax+0x90]` poziția desenată la cadrul trecut, `xmm13` timpul cadrului înmulțit cu variabila de la `0x140630920`.
- Variabila aceea e 0,25 în fișier, dar `rglConfig::load` o poate înlocui din secțiunea `Campaign`. De aceea codul împarte la ea, nu la un 0,25 fix.
- O partidă nouă (`mbGame::spawnPartyFromNetwork`) și `party_set_position` pun direct poziția în obiect, deci nu alunecă.
- Adresele au baza `0x140000000`; în `.text`, offsetul în fișier = adresa − `0xc00`.

## Cum se dă înapoi

`git revert` pe commitul `feat: Added smoothing of the party icons on the campaign map`, apoi reinstalare: lansatorul reface clientul din executabilul original,
pe care nu îl modifică.

## De încercat în joc (o cere sesiunea principală)

- [ ] Jocul pornește și harta se deschide, după reinstalare.
- [ ] Mers lung, drept, cu camera aproape: iconița merge continuu și nu tremură față de cameră.
- [ ] Oprire: alunecarea de ~0,2 s nu deranjează.
- [ ] Intrare și ieșire dintr-un oraș, apoi revenirea dintr-o luptă: iconița apare la locul ei.
- [ ] Un grup care iese din ceață și numele de deasupra grupurilor.

Dacă iconița pare în urmă, T scade la 0,08. Dacă se văd încă pași, crește la 0,12.

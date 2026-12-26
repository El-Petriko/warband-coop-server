# L10a: netezirea mersului pe hartă

Stare 2026-12-26: **pasul 1 (verificarea pe octeți) e gata. Codul de netezire nu e scris**, deci nici cifre, nici test, nici petic în `files.go`.
Sesiunea s-a oprit la limita de context. Jocul nu a fost pornit și nimic instalat nu a fost schimbat, deci nu e nimic de dat înapoi.

Adresele au baza `0x140000000`. În `.text`, offsetul în fișier = adresa − `0xc00`. Totul e citit din executabilul produs de lansator din arhiva WSE2, plus simbolurile din `.pdb`.
Unelte, în folderul comun de note: `l10a-build.py` (scoate cele două executabile și `.pdb`-ul într-un folder temporar), `l10a-who.py` (adresă → funcție).

## Confirmat pe octeți

- **Locul:** la `1c3ccf` (fișier `0x1c30cf`) stă `0f1097a8000000`, `movups xmm2, [rdi+0xa8]`, la fel în original și în `coop5`.
- **`rdi`** e partida. **`rax`** e obiectul desenat, citit chiar înainte din `[rdi+0x52b0]`; `[rax+0x90]` e poziția lui (x, y, z, w), rescrisă abia la `1c3cfb`.
- **`xmm13`** e parametrul `frameTime` al lui `mbParty::frameMove`. În starea 4 saltul de la `1c33cf` ajunge la `1c3c86`, peste codul care îl refolosește, deci e intact.
- **De păstrat:** `rax`, `rdi`, `rsi`, `r12`, `r13`, `r15`, `rsp`, `rbp` și `xmm6`–`xmm15` (`xmm7` e 0). **Libere:** `rcx`, `rdx`, `r8`–`r11`, `xmm0`, `xmm1`, `xmm3`–`xmm5`
  și flagurile: `xmm0`/`xmm1` se rescriu imediat, flagurile la `1c3d08`, restul sunt volatile după apelul de la `1c3cc3`. `xmm2` e rezultatul.
- **Starea rețelei** e la `0x140680c08`.
- **Spațiul:** 190 de octeți, toți zero, la fișier `0x514d42` = adresa `0x140515942`. `VirtualSize` al `.text` e la fișier `0x250`: `05495100` în original, `42495100` acum.
  Pentru tot spațiul: intrarea `{0x250, "05", "42"}` devine `{0x250, "0549", "004a"}` (mărimea `0x514a00`, cât are secțiunea și în fișier).

## Corecturi la `l9a-harta.md`

- **0,25 nu e o constantă.** E variabila de la `0x140630920`: 0,25 în fișier, dar `rglConfig::load` o poate înlocui dintr-o cheie din secțiunea `Campaign`.
  Mai sigur decât `k = 4 * xmm13 / T` este `k = xmm13 / (T * [0x140630920])`, cu 0 tratat separat.
- În starea 4 timpul cadrului nu e oprit și nu e accelerat: `mbGame::frameMove` ocolește ramurile de pauză (`dc93f`–`dc970`). Netezirea nu îngheață când jucătorul stă.
- `l9a-dis.py` nu mai e în folderul de note.

## Cine mai scrie sau citește poziția desenată

- **Prima apariție:** `mbGame::spawnPartyFromNetwork` pune direct poziția brută în obiect (`eaf8e`–`eafba`), deci o partidă nouă nu alunecă.
- **`party_set_position`** la fel (`1c4be7`–`1c4c1b`): și aici desenul sare direct, orice prag am alege.
- **Partidă ascunsă:** poziția desenată nu se mai actualizează (`1c3052`). La reapariție, sub prag, iconița ar aluneca scurt din locul vechi.
- **Particulele de la mers** citesc poziția desenată (`1c40fe`–`1c412a`), deci urmează iconița. Cele legate de grup sunt adăugate la același obiect (`1c87a1`); că îl urmează e o deducție.
- **Copia de la `[rdi+0x52f8]`** folosește poziția brută doar ca să decidă, după distanța până la cameră, dacă se animă (`1c41b9`–`1c420f`).
- **Camera** urmărește poziția brută, dar ca un arc cu viteză proprie (`11f3b2`–`11f60e`). Pe ecran contează iconița față de cameră, deci simularea ar trebui să le includă pe amândouă.
- **Neverificat:** numele de deasupra grupurilor (`mbParty::update`, `1c457d`, `1c45ee`, `1c4889`). Dacă urmează poziția brută, numele ar tremura față de iconiță.
  Neverificate și umbrele, dacă timpul cadrului e limitat înainte de `frameMove`, și ce valoare are la revenirea din scenă.

## Propunere, neprobată

Salt de 5 octeți plus 2 `nop` la `1c3ccf`, apoi, la `0x140515942`:

1. `xmm2 = [rdi+0xa8]` (poziția primită); dacă starea nu e 4, înapoi la `1c3cd6`.
2. `d = primit - [rax+0x90]`; dacă `|d|²` nu e sub prag (comparație care respinge și NaN), înapoi cu poziția primită.
3. `k = xmm13 / (T * [0x140630920])`; dacă `k` nu e sub 1 (inclusiv NaN), înapoi cu poziția primită. Dacă `k` e negativ, devine 0.
4. `xmm2 = desenat + d * k`, înapoi la `1c3cd6`.

T și pragul stau ca două numere de 4 octeți la capătul codului. Punctele de plecare T = 0,08 s și pragul sunt de ales din simulare, față de viteza reală a grupurilor (necitită încă).

## Rămas

- [ ] Codul. `gcc` și `as` există; `unicorn`, `capstone` și `keystone` nu.
- [ ] Proba izolată. Idee neîncercată: octeții se rulează direct pe procesor dintr-un program mic, cu memoria pusă la adresele adevărate.
  Cazuri: stare diferită de 4, teleportare, timp 0, negativ, foarte mare și NaN, registrele păstrate, mers la 33–50 ms cu 60–90 de cadre pe secundă, oprire.
- [ ] Alegerea lui T din cifre: pasul pe cadru înainte și după, întârzierea, alunecarea după oprire.
- [ ] `patches` și `patchedSHA` din `files.go`; lansatorul verificat pe o copie; `tests/test_map_smoothing.py`; `tests/run_all.sh --no-e2e`.
- [ ] Verificat din cod numele grupurilor și umbrele.
- [ ] În joc, cerut de sesiunea principală: mers lung drept cu camera aproape, oprire, intrare și ieșire dintr-un oraș, un grup care iese din ceață.

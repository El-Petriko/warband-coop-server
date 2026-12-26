# L11c: un singur ecran între hartă și luptă

Stare 2026-12-26: petic, modul și teste scrise pe `l11c-ecran`. Nimic nu a fost pornit în joc.

## Ce era
1. **Bara noastră nu se mișca niciodată**: `prsnt_coop_loading` o desena la 7% și nu o mai atingea.
2. **`mbLoadingWindow` nu are bară**: desenează imaginea modulului (aceeași ca a noastră), sigla, un sfat la întâmplare, o dungă neagră și textul etapei.
   Imaginea e deci deja comună; diferă doar ce e peste ea. Trece prin 7 pași (`doStep` 0–6), câte unul pe cadru.
3. **`mbMultiplayerClientWindow`** (lista de servere) face conectarea, deci rămâne, dar se poate acoperi.

## Ce s-a ales
Varianta mică: lista e acoperită, nu rescrisă. Peticul cheamă chiar `mbLoadingWindow::open` ca să pună un popup peste listă.
Toate ecranele au aceeași imagine, aceeași bară și textul în același loc.

- **`tools/one_screen.py`** scrie cele 5 petice din `files.go`. Codul stă peste cel al sfaturilor din `mbLoadingWindow::open` (`0x140116180`–`0x140116b66`),
  pentru că sfârșitul lui `.text` e plin. Sigla și sfaturile nu mai apar pe ecranul motorului, nici la prima intrare în campanie.
- **Acoperirea** (la `open` și la începutul lui `frameMove`) e pusă cât timp conectarea automată așteaptă (`0x140680cf5`) sau rețeaua se conectează
  (`0x14070b534`, orice stare în afară de 0 și 3–5, care umplu lista). Se vede din primul cadru.
- **Conectare picată:** la 0,7 s după ultimul semn, acoperirea se scoate, iar lista, butoanele și mesajul de eroare sunt ca înainte.
  Dacă nu răspunde nimeni, se scoate la 15 s. Lista deschisă de mână nu e acoperită; după „Join” da, cât se conectează.
- **Stare în memorie:** `0x140750d80`–`0x140750d8f`, restul nefolosit al ultimei pagini din `.data`.

## Bara (în miimi)

| Ecran | Porțiune | Cum avansează |
|---|---|---|
| al nostru, înainte de plecare | 20–500 | după timp, încetinește: `20 + 480·t/(t+2500)` |
| conectarea | 510–660 | după timp: `510 + 150·t/(t+1000)` |
| motorul | 680–925 | câte 35 la fiecare pas real |
| al nostru, după sosire | 930–1000 | după timp, până când jucătorul e în lume |

Porțiunile sunt etape reale; în interiorul primelor două și al ultimei, mișcarea e după timp, fiindcă motorul nu dă un procent.
Constantele: `coop_bar_*` în `module_coop_constants.py` și începutul lui `tools/one_screen.py`; testul le compară.
Orașele, satele, arena și întoarcerea trec prin aceleași ferestre. La întoarcere, ecranul nostru nu se mai închide dacă jucătorul e încă în viață pe câmp
(`$g_coop_load_arriving`), ca să nu se vadă scena până la plecare.

## Dovedit fără joc
`tests/test_one_screen.py`: octeții din `files.go` rulează pe procesor cu înlocuitori pentru funcțiile motorului (acoperire din primul cadru, conectare picată,
nimeni nu răspunde, listă deschisă de mână, bara), suma executabilului și porțiunile barei.
`tests/test_battle_loading.py`: codul ecranului din modul, în simulator; lățimea trimisă barei nu scade și rămâne în porțiunea etapei, la plecare și la sosire.

## Nedovedit (doar în joc)
- Că acoperirea se desenează peste listă și că mesajul de eroare apare deasupra ei.
- Un cadru cu harta poate apărea între ecranul nostru și conectare: ecranul se închide întâi, apoi pleacă harta (`module_coop_scripts.py`, fișierul lui L11d).
- Înălțimea textului pe ecranul motorului poate diferi cu câțiva pixeli de a noastră (`place` în `one_screen.py`).
- La întoarcere, harta se lansează ~3 s cu motorul blocat: bara stă la ultimul pas.

## Încălzirea scenei la lupta #10: cauza nu e dovedită
| Luptă | De la încălzire la clic | `hazirlik` | De la încălzire la gata |
|---|---|---|---|
| #7 | 5 s | 1456 ms | ~6 s |
| #8 | 14 s | 754 ms | ajunsese deja |
| #10 | 4 s | 4476 ms | ~8 s |
| #9, fără încălzire | - | 3768 ms | - |

Încălzirea merge, dar durează mai mult (6–8 s) decât o schimbare de scenă pornită de luptă (~3,8 s cu totul), deși ambele cheamă aceleași două operații.
La #10, „Starting map” vine la 7 s după comandă, iar START așteaptă în coadă până se termină încălzirea (`M.warming` în `battle_ipc.lua`); de aceea nu s-a câștigat nimic.
Unde se duc cele ~4 s în plus nu se vede: serverul de scenă nu notează când primește `CMD_WARM`. Pasul următor: un rând de jurnal în `coop_btl_warm`, apoi o luptă.
Nereparat: fără măsurătoare ar fi o ghicire.

## Cum se dă înapoi
`git revert` pe commiturile ramurii. Executabilul se reface singur după suma din `files.go`.

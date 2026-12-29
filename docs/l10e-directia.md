# L10e: răspunsul grupului la clic

Stare 2026-12-26: **codul e scris și probat izolat pe procesor. Nu a fost încercat în joc și nu e instalat.** Ramura `l10-directie`.

## Pe scurt

De la clic până la primul pas în direcția nouă treceau ~130–190 ms; acum, în simulare, ~73 ms. Până la 90% din viteză: de la ~300 la ~160 ms.
Mersul drept rămâne fără cadre oprite, cu cel mai mare pas 1,49 (era 1,37 sau mai mult, vezi mai jos).

## Întârzierea, pe bucăți

Citită din cod. Timpii sunt calculați din cod, la 90 de cadre pe secundă la client și 60 de tururi pe secundă la server; nimic nu e cronometrat în joc.

| Bucata | Înainte | Acum | De unde |
|---|---|---|---|
| Clicul așteaptă cadrul următor | 0–11 ms | la fel | `mbMapWindow::updateControls` pune comanda în coadă |
| Comanda așteaptă pachetul clientului | 0–33 ms | 0, pleacă în același cadru | `mbnetNetworkClient::sendToPlayer`, `18d616`–`18d720`: cel puțin 1/30 s între pachete |
| Drumul la server și înapoi | ~0 local, 80 ms la un prieten | la fel | |
| Comanda așteaptă turul serverului | 0–17 ms | la fel | `mbCoreGame::frameMove`: citește rețeaua, mișcă grupurile, trimite, în același tur |
| Serverul întoarce grupul | 0 | 0 | la grupurile jucătorilor destinația se recalculează la fiecare tur (`d8429`–`d8449`); viteza nu are rampă |
| Pachetul serverului | 0–33 sau 0–50 ms, la întâmplare | 0–33 ms | `d544b`: 1/30 s e fix cât două tururi, deci ies când 2, când 3 |
| Grupul jucătorului își așteaptă rândul în pachet | 0 până la 2 pachete în plus, 0–100 ms | 0, e mereu primul | `getPartyReplicationPriority`, `d5a20` |
| Desenul netezit | T = 100 ms | T = 60 ms, doar grupul propriu | `tools/map_smoothing.py` |

**Rândul în pachet** nu era cunoscut. Un pachet are cel mult 1350 de octeți, iar o poziție e socotită la 57 de biți, deci încap cel mult ~189.
Pleacă întâi cele netrimise de mult, iar grupul jucătorului nu avea nicio prioritate. Cu mai mult de ~189 de grupuri în mers, el lipsea din unele pachete.
Câte din cele ~615 merg deodată nu e măsurat, deci nici cât de des lipsea.

**Rotirea iconiței pornește de la destinația trimisă de server, nu de la clic.** În starea de rețea 4, clientul sare peste calculul destinației (`1c2d73` → `1c3042`)
și ia `+0x250` din pachet (`18bf77`). Apoi se rotește spre ea cu o constantă de ~80 ms (`1c3390`). Destinația intră și ea în prioritatea nouă.

## Ce s-a schimbat

Toate în `mod/golauncher/files.go`; primele trei perechi de linii le tipărește `tools/map_smoothing.py`.

1. **Server:** grupul fiecărui jucător intră primul în pachetele trimise lui (`0xd4f05`, `0x2ca780`). Nu adaugă trafic.
2. **Client:** o comandă pe hartă pleacă în același cadru (`0x1995a0`, `0x514de4`). Se aplică doar la comenzile de mers, nu și în scene.
3. **Client:** T = 0,06 s pentru grupul propriu; celelalte rămân la 0,1 s (`0x514d42`).
4. **Server:** 0,025 s între pachete în loc de 1/30 (`0xd484f`), adică mereu două tururi.

Sume noi: client `acf9eed3…`, server de campanie `43d19e5d…`. Serverul de scene e neschimbat.

## Datele

La pachete pline, spre fiecare jucător: ~32 KB/s înainte (24 de pachete pe secundă), 40 KB/s acum (30). E chiar limita pe care o voia motorul, iar plafonul lui de
100 KB/s și scăderea la pierderi au rămas. **Un pachet la fiecare tur a fost respins:** ar câștiga încă ~20 ms, dar dublează traficul, la 81 KB/s de prieten.

## Cifrele (simulare cu octeții adevărați, nu joc)

`python3 tests/test_map_smoothing.py --table`. Întoarcere în sens opus, 90 de cadre pe secundă, viteza 1,5; 100 de încercări, medie / maxim.
„Pasul” e cel mai mare pas la mers drept, față de unul uniform. Cadre fără mișcare la mers drept: 0% peste tot.

| Caz | Primul pas înapoi, ms | 90% din viteză, ms | Pasul |
|---|---|---|---|
| Înainte, în fiecare pachet | 131 / 173 | 295 / 383 | 1,37 |
| Înainte, în tot al doilea pachet | 156 / 211 | 311 / 435 | 1,67 |
| Înainte, în tot al treilea pachet | 189 / 273 | 307 / 431 | 2,06 |
| + comanda pleacă imediat | 112 / 145 | 276 / 360 | 1,37 |
| + pachete la două tururi | 105 / 129 | 276 / 359 | 1,32 |
| **+ T = 0,06 pentru grupul propriu (ales)** | **73 / 94** | **160 / 222** | **1,49** |
| la fel, cu T = 0,05 | 60 / 83 | 129 / 176 | 1,57 |
| la fel, cu T = 0,08 | 91 / 109 | 219 / 318 | 1,39 |
| Prieten la 80 ms, înainte | 212 / 250 | 375 / 444 | 1,37 |
| Prieten la 80 ms, acum | 154 / 176 | 241 / 295 | 1,49 |

Cu 80 ms și 1% din pachete pierdute (o rulare separată, nu e în test), pasul cel mai mare e 1,48 înainte și 1,59 acum, tot fără cadre oprite.

## Verificat

- Clicul și T propriu folosesc același câmp din client, `[joc+0x418]`; îl pune `mbGame::playerSetParty` (citit din cod).
- Pe procesor, cu octeții din `files.go` la adresele lor: netezirea cu cele două valori T, comanda care pleacă imediat, prioritatea grupului propriu și a altuia.
  Cu `files.go` vechi, șase din cele nouă teste pică, câte unul sau mai multe pentru fiecare petic.
- Funcția `patched` din `launcher/coop` produce sumele noi din arhiva WSE2, fără să scrie în joc.
- `tests/run_all.sh --no-e2e` iese cu 0.

## Neverificat

- Tot ce ține de joc: că pornesc clientul și serverul, că harta se deschide, cum se simte clicul.
- Rata reală a pachetelor, câte grupuri merg deodată și turul real al serverului.
- Legătura cu un prieten: încărcarea e calculată, nu măsurată.
- Camera nu e în simulare.

## Cum se dă înapoi

`git revert` pe commitul `feat: Shortened the delay between a map click and the party turning`, apoi reinstalare. Lansatorul reface ambele executabile din cele originale.

## Space, Ctrl și clicul din pauză (2026-12-28)

Sunt mesaje ale modulului (`multiplayer_send_composite_message_to_server`, operația 3402), nu comenzi de mers, deci așteptau și ele pachetul (0–33 ms).
Acum apelul `sendEvent` care trimite un asemenea mesaj la server (`1f0517`, `mbStatement::executeWSE`) pune întâi momentul ultimului pachet la 0
(`0x1ef917`, `0x1bded3` în umplutura de după `mbnetPlayer::fillPacket`). Prin locul ăsta trec doar mesajele clientului spre server.

Se aplică și în scene și lupte, fără limită: modulul trimite acolo mesaje la acțiuni ale jucătorului, cel mai des din sine la 500 ms (Ctrl, doar pe hartă)
și la 2 s (fereastră deschisă). Cel mult un pachet în plus de mesaj, adică vreo două pe secundă. Probat doar pe procesor, nu în joc.

## De încercat în joc
- [ ] Space, Ctrl și clicul în pauză: lumea răspunde fără întârziere.

- [ ] Serverul și clientul pornesc, harta se deschide.
- [ ] Clicuri repezi în direcții opuse: grupul se întoarce repede.
- [ ] Mers lung, drept: grupul propriu rămâne lin. Dacă se văd pași, `T_OWN` crește la 0,08; dacă încă pare greoi, scade la 0,05.
- [ ] Celelalte grupuri merg la fel de lin ca înainte.
- [ ] Clic pe un grup și pe un oraș, intrare și ieșire dintr-o luptă.

Dacă tot se simte întârzierea, rămân pachetul la fiecare tur (trafic dublu) și mișcarea grupului înaintea serverului (risc mare, neîncepută).

# Timpul în joc: butonul, pauza și 10x prin acord

Hotărât cu El-Petriko pe 2026-12-29. Pașii 2-4 și textele sunt scrise pe ramura `l23-timp`; butonul, la fel, cu petic în motor (Beta 1.5, `2beac3a`), neîncercat în joc. Înlocuiește regula 3 din `docs/l17-timp.md` (Ctrl ținut de unul singur).
Preview: `sessions/2026-12-29_02_coop-timp-buton/preview-buton-timp.html`; regula, executabilă: `regula.js` (testul: `node test-regula.js`), în același folder.

## Reguli confirmate
| Regulă | Motiv |
|---|---|
| Un buton pe hartă, dreapta jos, deasupra datei: `Paused`, `1x`, `10x` | se vede mereu ce face timpul și de ce |
| 10x merge doar când îl aprobă toți cei care merg, așteaptă sau se odihnesc | nimeni nu pierde zile fără voia lui |
| Cine doar stă pe loc nu contează la 10x | cineva plecat de la calculator nu îi blochează pe ceilalți |
| Cineva în luptă, scenă sau meniu: lumea merge, cel mult 1x | 5 minute reale = ~3 zile la 1x, ~31 la 10x |
| Pauza o pune și o ridică oricine de pe hartă | nu rămâne nimeni blocat |
| Ctrl aprobă sau retrage 10x (o apăsare, nu ținut); Space = pauză | cerut de El-Petriko |

## Completări confirmate de El-Petriko (2026-12-29)
1. 10x nu pornește niciodată singur: cere un Ctrl sau începutul unei odihne. Altfel ar porni când celălalt se oprește ori iese din joc.
2. Aprobările se șterg când lumea se oprește sau când cineva intră în luptă, scenă ori meniu. După aceea se pornește de la 1x.
3. O retragere oprește 10x imediat; aprobările celorlalți rămân, deci revine cu un singur Ctrl.
4. Cine pornește la drum fără să fi aprobat readuce lumea la 1x.
5. Odihna și captivitatea aprobă singure. Când toți cei prezenți se odihnesc sau sunt prizonieri, lumea merge la 10x.
6. Ctrl în pauză, cu lumea oprită sau cu cineva ocupat e refuzat, cu motivul scris.
7. Cine se încarcă sau e ieșit din joc nu contează. Pauza lui rămâne, o ridică altcineva; dacă nu e nimeni pe hartă, se șterge.
8. Clientul trimite ce vrea („stai”, „mergi”, „aprob”, „retrag”), nu „schimbă”: două apăsări deodată nu se anulează.
9. Ctrl se ia în seamă la ridicare și doar dacă a fost apăsat singur (Ctrl+D și Ctrl+U rămân ale lor).

## Găsit în cod (Beta 1.3)
- `coop_pause_tick` numără luptele doar la jucătorii conectați la hartă. Cine intră în luptă se deconectează de acolo, deci, din cod, Ctrl și odihna rapidă merg cât celălalt luptă. Neprobat în doi.
- `coop_max_players` = 16, iar bucla trece deja prin toți.

## Plan de implementare (aprobat 2026-12-29)
| # | Pas | Gata când |
|---|---|---|
| 1 | Probă: un buton ținut pe harta vie. Rămân clicul de mers, camera și Space? | om: El-Petriko merge pe hartă cu butonul vizibil. Dacă nu: doar afișaj, fără click |
| 2 | Regula în `coop_pause_tick`: aprobări pe jucător, „ocupat” și pentru cel plecat în luptă sau scenă | cmd: `tests/logic_pause.py`, cu cele 16 situații și invarianții din `test-regula.js` |
| 3 | Clientul: Ctrl la ridicare trimite „aprob” sau „retrag”; dispare Ctrl ținut și cele 0,3 s | cmd: testul de taste |
| 4 | Mesajul către clienți: starea, motivul, cine a votat. Client și server din același pachet | cmd: `logic_pause.py` |
| 5 | Butonul, rândul cu motivul, bifele și animațiile (`overlay_animate_to_alpha`, `_position`, `_size`, `_color`) | om: arată ca în preview |
| 6 | Proba în doi: luptă, meniu, ieșire, pauză deodată | mai târziu: în jur de 2027-01-10 |

Riscuri: pasul 1 poate cere un petic în motor; pasul 4 atinge un mesaj comun; `module_coop_scripts.py` se scrie pe rând cu cealaltă sesiune.

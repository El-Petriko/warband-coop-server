# L11: planul pentru cele cinci cerințe ale lui El-Petriko

Stare 2026-12-26, seara: valul 1 (L11a + L11b) confirmat în joc; L11c + L11d instalate (`b38c6ea1`), neîncercate în joc. Cerute în plus, la final: L11g (ținta de mers în pauză) și L11h (căderea jucătorului se vede înainte să se încheie lupta), vezi `STATE.md`. Dovezile sunt din partida de la 19:43–19:47 (versiunea `1d903506`) și din cod.

## Ce s-a aflat

**1. Blocajul de la atac (dovedit din jurnale).** Lupta #9:

| Moment | De la clic | Ce se întâmplă |
|---|---|---|
| 19:45:38 | -1,5 s | contact la 21 cm, dialogul se deschide; serverul 3 începe să încarce scena din timp |
| 19:45:39 | 0 | răspunsul din dialog; grupurile din luptă sunt oprite (`IZ-KILIT` 32), restul lumii merge |
| 19:45:43 | +3,6 s | scena e gata pe server (`hazirlik=3768ms`), clientul pleacă de pe hartă |
| 19:45:45 | +6,1 s | clientul a intrat pe serverul de luptă |
| 19:45:46 | +7,0 s | ultimul pas al intrării |

- Pe hartă se așteaptă 3,6 s fără niciun semn: ecranul de încărcare există (`prsnt_coop_loading`), dar la lupte nu l-am găsit pornit înainte de plecare.
- Pregătirea din timp s-a irosit: dialogul a pornit scena pe serverul 3, dar lupta a primit serverul 1, de la zero.
  `campaign_find_free` cere `idle=1`, iar un server care încă încarcă are `idle=0`. Dacă lupta l-ar aștepta pe cel început, s-ar câștiga timpul petrecut în dialog (aici ~1,4 s, cel mult ~3,1 s).

**2 și 3. Pauza și viteza sunt același număr.** Serverul înmulțește pasul lumii cu un factor (`0x14035ec40`, folosit la `0x14008032f`).
0 = pauză, factorul de azi = normal, mai mare = repede. Un singur mecanism în loc de două. Presupunere: factorul se poate schimba din mers fără alte efecte.
Regulile pauzei sunt în `l10g-pauza-aggro.md`, secțiunea 3.

**4. Ecranele de trecere.** Azi sunt trei la rând: harta, fereastra de conectare a motorului (lista goală de servere), ecranul de încărcare al motorului.
Fereastra de conectare nu se poate sări: ea face conectarea (`l9b-scene.md`). Un ecran al modului e șters la schimbarea ferestrei. Deci un singur ecran cere și un petic în client:
fereastra de conectare și cea de încărcare desenează aceeași imagine și aceeași bară ca ecranul nostru.

**5. Dialogul ca în vanilla: pare posibil, nedovedit.** Clientul are fereastra originală de conversație (`mbConversationWindow`), iar WSE2 o poate deschide de pe hartă
la o replică aleasă de noi (`start_map_conversation` cu `set_dialog_state`). Textul și opțiunile ar veni de la server, ca acum.
Necunoscut: dacă fereastra merge într-un client de campanie multiplayer și dacă așteaptă corect răspunsul serverului.
Azi portretul e o poză (`tableau_troop_note_mesh`).

## Lucrările

| # | Lucrare | Fișiere | Gata când | După |
|---|---|---|---|---|
| L11a | Blocajul: ecranul de încărcare apare la clic; lupta preia serverul care încarcă deja scena; la eșec, ecranul se închide și harta revine | `module_coop_v38.py`, `module_coop_presentations.py`, `battle_ipc.lua` | cmd: test pentru preluarea serverului și pentru eșec; om: niciun grup înghețat la vedere | - |
| L11b | Pauza pe Space, prin factor, cu mesaj pe ecran | peticul serverului, `module_coop_scripts.py`, `module_coop_v49.py`, `module_coop_release.py`, lansatorul | cmd: teste pentru regula de pauză și pentru ieșirea unui jucător; om: lumea stă și repornește fără salt | - |
| L11c | Un singur ecran hartă–luptă și înapoi, cu bară pe etape reale: scena pregătită, conectat, încărcat, intrat | peticul clientului, lansatorul, `module_coop_presentations.py` | om: o singură imagine, fără lista de servere; cmd: la conectare picată apare eroarea și există ieșire | L11a, L11b |
| L11d | Probă mică: fereastra originală de dialog, cu o replică și două opțiuni venite de la server | copie de probă, nimic în `main` | om: NPC-ul se mișcă, opțiunea ajunge la server; altfel se scrie cauza | L11b |
| L11e | Toate dialogurile de pe hartă în fereastra originală | se stabilesc după probă | om: „ca în vanilla”; cmd: testele de dialog trec | L11c, L11d reușit |
| L11f | Ctrl+Space: lumea merge mai repede | aceleași ca L11b | cmd: test pentru regulă și revenire; om: mersul rămâne lin | L11e |

- **Valuri:** 1 = L11a + L11b; 2 = L11c + L11d; 3 = L11e + L11f; la final L11g + L11h. Cel mult doi copii deodată; fiecare își pune testele în fișier separat.
  Dacă L11a are nevoie de `module_coop_scripts.py`, modificarea aceea se face după unirea lui L11b.
- **După fiecare val:** testele fără joc, pachet instalat, El-Petriko joacă. Valul următor pornește după părerea lui.
- **Bara:** etapele sunt reale, dar motorul poate sta blocat în timpul unei etape. Dacă nu se poate mișca atunci, bara avansează pe etape, iar textul spune ce se întâmplă.
- **Dacă L11d pică:** rămâne fereastra noastră, refăcută după aspectul celei originale (portret în stânga sus, opțiuni care apar treptat). Dacă portretul se poate anima acolo nu e verificat.
- Salvarea care oprește lumea (O1, O3) se face după L11b, pe aceleași fișiere.

## De decis de El-Petriko
Regula pentru Ctrl+Space în doi. Propunere: repede doar când toți cei de pe hartă cer și nimeni nu e în luptă; oricine o poate opri. Singur: imediat.
E nevoie de răspuns abia la L11f.

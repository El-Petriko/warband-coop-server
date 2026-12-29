# L11, partea finală: tot ce a rămas, în două valuri

Scris 2026-12-26, 21:30. El-Petriko a cerut: tot ce a rămas, în unul sau două valuri, făcut într-o sesiune nouă; el încearcă **o singură dată, la final**.
Baza: ramura `l11-val2` (`b38c6ea1`, instalată). Ecranul unic (L11c): „e mai bine acum”, deci confirmat. Valul 1 e în `main`.

**Stare 2026-12-27:** A1, A2, B1–B4 scrise pe `l11e-lume` (`e309181`), suita întreagă trecută, instalate (`2026.12.26-e3091818`). Neîncercate în joc. Presupuneri și limite: `STATE.md`.

## Valul A
**A1. Dialogul ca în vanilla (L11e).** Cerut: fereastra originală, NPC animat în stânga sus, opțiunile vanilla. Studiu, proiect și jurnal: `docs/l11d-dialog.md` pe `l11-val2`.
- Proba nu a arătat nimic. Dovedit din jurnalul clientului: comutatorul a fost pornit la 21:23:13 (`stage=150 code=1`), discuția cu Jarl Reamald a venit la 21:23:21 (`stage=144`),
  dar `stage=145` lipsește. Deci `coop_talk_show` (`module_coop_v49.py`) a ales fereastra veche: a picat una dintre condițiile lui.
- Bănuit, nedovedit: `map_free` e fals în clipa în care sosește mesajul. Celelalte condiții de verificat: `$nr_window`, `$g_coop_nm_active`, `$g_coop_in_center`, `$g_coop_peer_token`, trupa, numărul de opțiuni.
  Dacă de vină e momentul, cererea se poate ține minte și deschide din `coop_talk_map_frame`, la primul cadru liber al hărții.
- De făcut: cauza; jurnal pentru condiția care refuză; apoi fereastra originală **implicită** pentru toate discuțiile de pe hartă, cu Ctrl+D ca întoarcere la cea veche și cu revenirea automată la eroare.
  Orașele și meniurile intră doar dacă e simplu și sigur; altfel se notează. Limita cu 2+ opțiuni (încă un clic la închidere): un petic mic în client, dacă e sigur.

**A2. Lumea (L11f + L11g).** Aceleași fișiere, un singur executant. Mecanismul: finalul lui `docs/l11b-pauza.md`.
- **L11g, clic în pauză:** cât lumea stă, un clic pe un loc, un grup sau un oraș se ține minte, lumea rămâne oprită, iar la Space grupul pornește spre el. Se poate da clic de mai multe ori; contează ultimul.
  La fel, Space apăsat din mers și apoi iar Space: grupul își continuă drumul. Schimbă regula de azi, în care clicul de mers anulează pauza.
  Atenție: motorul clientului pune el însuși ordinul „stai” la Space și îl trimite serverului.
- **L11f, Ctrl+Space:** lumea merge mai repede; încă o apăsare revine la normal. Singur: imediat. În doi: doar când toți de pe hartă cer și nimeni nu e în luptă; oricine o oprește.
  Mersul rămâne lin, iar ceasul clientului ține același factor.

## Valul B
**B1. Căderea în luptă (L11h).** Când moare jucătorul, lupta se încheie instant (lupta #11: 21:24:51–21:24:58). Cerut: să se vadă căderea omului sau a calului, apoi lupta se încheie și urmează harta sau meniul.
Propunere: ~4 s de la moartea ultimului jucător, reglabile printr-o constantă. Cât mai luptă un prieten, lupta nu se încheie.
**B2. Încălzirea scenei.** Durează 6–8 s, față de ~3,8 s la o luptă pornită direct, iar lupta o așteaptă (`hazirlik`: 4476 ms la #10, 3256 ms la #11). Întâi jurnal la primirea comenzii și cauza.
Fără cauză sigură: lupta nu mai așteaptă o încălzire care ar dura mai mult decât o pornire directă.
**B3. Salvările** opresc lumea ~167 ms, uneori în mers: O1 și O3 din `docs/l10h-performanta.md`.
**B4. Textele noi** (pauză, ecran, dialog) apar doar în engleză: traducerile din `mod/module_files/languages`, cum fac celelalte texte ale modului.

## Rămân în afara valurilor
Comparația cu vanilla (cere măsurători cu El-Petriko), celelalte locuri care citesc greșit clicul (decizia lui), cauza lui `test_soak`, proba cu un prieten.

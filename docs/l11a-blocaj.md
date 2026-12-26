# L11a: blocajul de pe hartă la începutul unei lupte

Stare 2026-12-26: cod și teste comise pe `l11a-blocaj`. Nimic nu a fost încercat în joc.

## Cauza
1. La deschiderea dialogului, `campaign_warm` punea serverul pe `idle=0` și îi cerea scena. Un server abia pornit are tot `idle=0`,
   așa că `campaign_find_free` și `campaign_reserve` le ocoleau pe amândouă. Lupta #9 a pornit de la zero pe slotul 1, deși slotul 3 încărca deja scena.
2. Clientul nu află că începe o luptă până la mesajul 207 („conectează-te”), trimis abia când scena e gata.
   Ce răspuns duce la luptă se decide pe server, deci clientul nu poate deschide singur ecranul la clic.

## Ce s-a schimbat
- **`battle_ipc.lua`**: `idle=2` înseamnă „liber, încarcă o scenă din timp”.
  - `find_free` alege, în ordine: un server cu scena gata, unul care o încarcă, orice alt server liber.
  - Serverul care încarcă e luat doar pentru scena lui și doar dacă a dat semn de viață în ultimele 10 s (`WARM_TTL`). Altfel lupta ia unul liber.
  - Comanda de start așteaptă în coadă până când scena stă în picioare; altfel misiunea ar fi pornită de două ori.
  - Rezervarea rămâne o singură scriere atomică, deci două lupte nu pot lua același server. `SPARE_SLOTS` nu se schimbă.
- **`module_coop_v38.py`, `module_coop_menus.py`**: cât timp jucătorul așteaptă scena, serverul îi trimite la fiecare 250 ms un mesaj nou
  (tipul 5 pe canalul meniurilor), iar clientul deschide `prsnt_coop_loading`. Merge la fel pentru dialog, meniuri, asedii, dueluri și scene din orașe,
  pentru că semnalul e starea de așteptare, nu răspunsul ales. Răspunsurile fără luptă nu o pornesc.
- **`module_coop_presentations.py`**: pe hartă, ecranul așteaptă cel mult 20 s (serverul renunță la 15 s; înainte limita era 12 s).

## Când lupta nu pornește
- Niciun server liber: nu există așteptare, deci ecranul nu apare; rămâne mesajul de până acum.
- Expirare, anulare sau server mort: `coop_server_battle_abort` trimite mesajul existent, care închide ecranul. Meniul, dacă era deschis, e readus de `coop_client_nm_poll`.
- Serverul campaniei tace: la 20 s ecranul se închide singur, cu mesaj. Esc îl închide oricând, pentru lupta respectivă.
- La plecare, 207 închide ecranul ca înainte, deci fereastra hărții poate porni conectarea.

## Dovedit (teste fără joc)
- `tests/test_battle_loading.py`: 10 teste pentru servere și 6 pentru ecran, în simulator. Pe codul vechi pică 7 din 10 și 5 din 6.
- Modulul se compilează (`BUILD_OK`).

## Presupus
- Ecranul se desenează corect peste dialogul care tocmai se închide și peste un meniu (ordinea e copiată de la intrarea în oraș, `coop_client_req_scene`).
- După o luptă eșuată pornită din meniu, meniul revine singur.
- Câștigul de timp: cel mult timpul petrecut în dialog (~1,4 s la lupta #9).

## Limite
- Ecranul apare la cel mult ~250 ms după ce serverul a pornit lupta, nu chiar în cadrul clicului. Pentru zero întârziere, în `module_coop_scripts.py`,
  `coop_server_battle_start`, imediat după `(player_set_slot, ":player_no", slot_player_coop_wait_slot, ":wait_slot"),`
  (neaplicat, neîncercat; fișierul e al lui L11b):
  ```python
          (call_script, "script_coop_server_loading_tick", ":player_no"),
  ```
- Un mesaj al altui jucător închide ecranul; următorul semnal îl redeschide în cel mult 250 ms, deci poate clipi o dată.

## Ce se încearcă în joc
1. Atac din dialog asupra unor bandiți: ecranul „Taking the field...” apare imediat și ține până la plecare; harta nu se mai vede înghețată.
2. Atac din meniul de întâlnire și un asediu: la fel.
3. Dialog încheiat fără luptă: ecranul nu apare.
4. În jurnalul campaniei, `SAHNE_ONCEDEN: slot=X`, apoi `SAVAS_BASLADI ... slot=X` cu același X; `hazirlik` sub ~3,8 s.

## Cum se dă înapoi
`git revert` pe commiturile ramurii. Baza de date nu se schimbă; `idle=2` rămas de la versiunea nouă e șters la pornirea serverului de scenă.

## Deschis: două așteptări vechi în `mod/tools/test_coop_ipc.py`
Fișierul nu e pe lista permisă, deci nu a fost atins. Două teste cer exact comportamentul vechi (serverul care încarcă nu poate fi luat),
așa că `tests/run_all.sh --no-e2e` iese cu 1. Pe o copie cu patch-ul de mai jos, suita `ipc` trece (21 de teste).
```diff
-        self.assertEqual(campaign.evaluate("return ipc.campaign_reserve(3,50,1)"), (0,))  # not while it loads
-        self.assertEqual(campaign.evaluate("return ipc.campaign_find_free(9,7)"), (1,))
+        self.assertEqual(campaign.evaluate("return ipc.campaign_find_free(8,7)"), (1,))  # not for another scene while it loads
+        self.assertEqual(campaign.evaluate("return ipc.campaign_find_free(9,7)"), (3,))
-        self.assertEqual([campaign.evaluate("return ipc.campaign_reserve(%d,%d,1)" % (slot, 50 + slot))[0] > 0 for slot in range(4)],
-                         [True, True, False, False])  # both players can fight meanwhile
+        self.assertEqual([campaign.evaluate("return ipc.campaign_reserve(%d,%d,1)" % (slot, 50 + slot))[0] > 0 for slot in range(2)],
+                         [True, True])  # both players can fight meanwhile
```

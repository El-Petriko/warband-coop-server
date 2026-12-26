# L6: salvarea sigură

Stare la 2026-12-26: partea fără joc e gata și testată cu procese false. **Neîncercat cu jocul**: `tests/e2e_save.sh` e scris, dar nerulat.

## Ce face lansatorul

| Situație | Ce se întâmplă |
|---|---|
| Lumea merge | lansatorul cere `wsave` la 5 minute; o salvare făcută de joc amână următoarea cerere |
| Orice salvare confirmată | e copiată în `~/Games/warband-coop/backups/`; rămân ultimele 5 copii bune |
| `coop stop`, Ctrl+C, SIGTERM | salvează, verifică, copiază, apoi oprește. Dacă salvarea nu e bună, nu oprește nimic |
| Fereastra lansatorului închisă | supravegherea continuă; mesajele merg în `logs/host.log`; se oprește cu `coop stop` |
| La pornire, salvarea lipsește, e stricată sau nu e între copii | pune la loc cea mai nouă copie bună și spune asta; fișierul înlocuit rămâne ca `backups/pusa-deoparte-*.sav` |
| Serverul de campanie cade | pornește din nou tot, din ultima salvare bună; clientul gazdei doar dacă era deschis |
| Cade iar | cel mult 3 reporniri în 15 minute (valorile autorului), apoi oprește tot și arată unde sunt copiile |

## Când e bună o salvare

1. Jurnalul serverului are `KAYIT: dunya kaydedildi` după ultimul `IZ-KAYIT giris`, iar fișierul nu s-a schimbat cât a fost citit.
2. Începe cu `WRDR` și are versiunea modulului.
3. Nu e mai mică de jumătate din ultima copie bună.

Copia se scrie întâi în `copy.partial`, ajunge pe disc (`fsync`) și abia apoi primește numele `sg00-<număr>-<data>-<SHA-256 scurt>.sav`.
Numele conține suma, deci o copie stricată mai târziu se recunoaște și nu se numără între cele 5.

## Decizii

- Salvarea dintre pornirea lansatorului și cădere se copiază și ea, dacă jurnalul o confirmă; altfel se revine la copia dinainte.
- Un singur lansator odată salvează, pornește sau oprește (`flock` pe `~/Games/warband-coop/lock`). `coop stop` în timpul unei reporniri o încheie;
  `coop stop --force` nu așteaptă un server blocat.
- La repornire se închide și clientul: împarte cu serverele același `wineserver`. Prietenul reintră cu `coop join`.
- O lume nouă primește prima copie imediat, nu după 5 minute.
- Cu copii prezente, un `sg00.sav` adus din altă parte e înlocuit. Pentru a-l folosi, sau pentru o lume nouă, mută întâi și folderul `backups/`.

## Limite cunoscute

- Ultimele 5 salvări pot acoperi doar câteva minute: jocul salvează cel mult o dată pe minut, la evenimente. Nu e o arhivă pe zile.
- Formatul `.sav` nu are sumă de control. Un fișier „confirmat” de joc, dar trunchiat cu mai puțin de jumătate (disc plin), nu e recunoscut.
- O salvare întreagă care doboară serverul la fiecare încărcare consumă cele 3 încercări. Atunci se pune manual o copie mai veche peste `sg00.sav`.
- Un server blocat, dar pornit, nu e repornit; lansatorul scrie doar că salvarea periodică nu a fost confirmată.
- Fișierele `pusa-deoparte-*` nu se șterg singure (~4 MB fiecare).

## Testul instabil: cauza

Bash pornește joburile din fundal (`&`, fără control de joburi) cu SIGINT ignorat, iar starea trece la procesele copil. Python instalează `KeyboardInterrupt`
doar dacă SIGINT nu e ignorat la pornire. Deci `coop host` pornit așa nu vedea semnalul trimis de test.

- Reprodus: 3 din 3 în fundal, cu `SigIgn: …06` în `/proc/<pid>/status`; în prim-plan testul trecea.
- Defectul era în lansator: orice gazdă pornită din script ignora Ctrl+C / `kill -INT`. `coop stop` nu era afectat (folosește SIGTERM). Reparat în `main()`.
- Testul pornește acum gazda mereu cu SIGINT ignorat, deci verifică reparația și în prim-plan.
- `tests/run_all.sh` rulează testul în prim-plan din cauza asta; acum poate merge și în fundal. Nu l-am schimbat (în afara limitelor lucrării).

## Verificat

- `python3 tests/test_launcher.py`: 21 de teste, ~90 s; pe 2026-12-26 a trecut de 5 ori la rând în prim-plan și de 5 ori în fundal, cele două serii în paralel.
- Șase defecte puse intenționat (fără SIGINT, 4 copii în loc de 5, salvare neconfirmată acceptată, o repornire în plus, `--force` care așteaptă, trunchiere
  neobservată) au picat fiecare testul potrivit.
- Pe o copie a unei salvări adevărate (4,5 MB) și a jurnalului ei din folderul de probă: acceptată și copiată în ~10 ms; trunchiată, a fost înlocuită cu copia.
- Din `e2e_save.sh`, fără joc: sintaxa, pregătirea copiei lansatorului și expresiile de citire, încercate pe jurnale adevărate.

## Proba cu jocul

`run_all.sh` rulează orice `tests/e2e_*.sh`, deci va arăta FAIL la `e2e_save.sh` („NERULAT”) până la prima probă reușită. E intenționat.

Se rulează din copia git din care a fost compilat clientul de probă (acum `warband-coop-wt/l5`, după unirea acestei ramuri), nu din `l6`:
modulul de aici e mai vechi, iar testul refuză să pornească dacă sursa modulului diferă de `build/module_system` din folderul de probă.
Clientul folosește prefixul de probă existent (`pfx1`); serverele au prefixul lor, fără cheie. Cheia serială nu se citește și nu se copiază.

1. Așteaptă să nu mai ruleze altă probă: `tools/client-test.sh status` și porturile UDP 7240–7247 libere. Steam pornit.
2. Doar pregătirea, fără să pornească nimic:

   ```bash
   COOP_E2E_SAVE=1 COOP_E2E_SETUP_ONLY=1 bash tests/e2e_save.sh
   ```

3. Proba (estimare: ~10 minute prima dată, cu copierea jocului și compilare, apoi ~6):

   ```bash
   COOP_E2E_SAVE=1 bash tests/e2e_save.sh
   ```

4. Folderul ei e `~/Games/warband-coop-e2e-save` (se schimbă cu `COOP_SAVE_TEST_DIR`). La eșec: `host.out`, `fail.png` sau `fail.txt` de acolo și
   `work/game/Logs/coop_campaign_server.log`.
5. După primul PASS: șterge blocul „NERULAT” și verificarea `COOP_E2E_SAVE` din test, apoi schimbă starea de aici.

Ce face: serverele pornite de lansator, un client din cutia de probă, personaj cu oameni și aur, așteaptă o copie, trupa pleacă mai departe, `kill -KILL` pe
serverul de campanie. Cere aurul, oamenii și locul **din salvare**, nu din momentul căderii. Apoi oprire forțată, salvare trunchiată și aceleași cerințe.

Riscuri la prima rulare: prefix Proton nou, creat de lansator (niciodată încercat cu jocul); aurul poate diferi dacă trece o zi de plată între salvare și citire;
`truncate` presupune o salvare peste 1 MB (cele văzute au 4–5 MB). Proba cu **doi** jucători, cerută de plan, vine după L5: al doilea client cu `COOP_CLIENT=2`.

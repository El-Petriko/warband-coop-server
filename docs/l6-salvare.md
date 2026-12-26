# L6: salvarea sigură

Stare la 2026-12-26: gata pentru un jucător, testat cu procese false **și cu jocul adevărat**: `tests/e2e_save.sh`, în forma cu un jucător, a trecut de două ori la rând.
**Cu doi jucători: testul e scris (ramura `l6-doi`), neîncercat în joc.**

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
- Cu jocul adevărat: vezi mai jos.

## Proba cu jocul

```bash
bash tests/e2e_save.sh
```

Estimat ~10 minute (nemăsurat; prima dată mai mult, cu copierea jocului și compilarea). Pentru dovadă se rulează de două ori la rând.
Condiții: Steam pornit, nicio altă probă, UDP 7240–7247 libere, iar clientul de probă compilat din aceeași sursă a modulului ca această copie git
(altfel testul refuză; se compilează cu `tools/build-mod.sh`). `COOP_E2E_SETUP_ONLY=1` face doar pregătirea.
Clienții folosesc prefixul de probă existent (`pfx1`); serverele au prefixul lor, fără cheie. Cheia serială nu se citește și nu se copiază.

Ce face:
1. Lansatorul pornește serverele, cu identitatea de test. Doi clienți fac două personaje: al doilea are oamenii antrenați și cu 10000 de dinari mai mult,
   iar trupa lui pleacă din loc. Dacă trupele, aurul sau oamenii celor doi nu diferă, testul se oprește: o încurcătură nu s-ar vedea.
2. Așteaptă o copie făcută cât ambele trupe stau pe loc, apoi clientul 2 pleacă mai departe. `kill -KILL` pe serverul de campanie.
   Lansatorul repune lumea; amândoi reintră și fiecare trebuie să aibă trupa, aurul, oamenii și locul lui **din salvare**, nu din momentul căderii.
3. Încă o copie, încă un drum, oprire forțată, salvare trunchiată și aceleași cerințe. La sfârșit, o oprire obișnuită, cu salvare.

Folderul ei e `~/Games/warband-coop-e2e-save` (se schimbă cu `COOP_SAVE_TEST_DIR`). La eșec: `host.out`, `fail1.*` și `fail2.*` de acolo și
`work/game/Logs/coop_campaign_server.log`. Dacă o trupă e atacată pe drum, testul ia singur o lume nouă, cel mult 4. Un atac chiar cât se verifică
starea revenită rămâne eșec; se citește jurnalul și se rulează din nou.

### Schimbat pentru doi jucători
- Același test, nu unul nou. Pașii de creare și de citire a ecranului sunt cei din `tests/e2e_battle_two.sh`.
- Drum după salvare și înainte de oprirea forțată; înainte era doar la prima cădere.
- O salvare făcută de joc chiar înainte de cădere se vede acum și din jurnal, nu doar din copii, care apar cu până la 2 secunde mai târziu.
- La oprirea forțată cad întâi serverele, apoi clienții: jocul salvează când pleacă un jucător.

- Ziua de plată (o dată la 168 de ore de joc) nu mai strică aurul comparat. Lansatorul începe un jurnal nou la fiecare pornire, deci:
  aurul din salvare = aurul din raport fără toate plățile din jurnal (`unpaid`) + plățile scrise înaintea liniei acelei salvări (`paid`);
  aurul revenit = aurul din raport fără plățile din jurnalul nou. Se scade exact ce scrie `MAAS`; orice altă diferență e eșec.

### Verificat fără joc (2026-12-26)
- `bash -n`, pregătirea (`COOP_E2E_SETUP_ONLY=1`) și `tests/run_all.sh --no-e2e`, toate în foldere temporare: trec.
- Tot testul, pe un server și clienți falși (unelte de unică folosință, necomise): trece; pică la fiecare defect pus intenționat după revenire: aur schimbat
  între jucători, oameni schimbați, trupe schimbate, loc greșit, jucător lipsă, personaj creat din nou, 40 de dinari lipsă fără linie `MAAS`.
- Tot acolo, cu lefuri înainte de salvare, între salvare și raport, după repornire și toate la un loc: trece. Forma dinainte pica la al doilea și al treilea caz.

### Neîncercat
- Jocul adevărat cu doi jucători. Cel mai nesigur pas: clicul pe „+10000 denars” din meniul de test, găsit după textul citit de pe ecran.

### Rezultate cu un jucător, 2026-12-26 (forma dinainte a testului)

| Trecerea | În salvare | La cădere | După cădere | După salvarea trunchiată |
|---|---|---|---|---|
| 1 | aur 90, 11 oameni, la -95,25 | la -103,26 | ca în salvare | ca în salvare |
| 2 | aur 130, 11 oameni, la -98,27 | la -105,27 | ca în salvare | ca în salvare |
| 3 | trupa a intrat în Praven și un click a deschis arena: eșec al testului, reparat | – | – | – |
| 4 | aur 130, 11 oameni, la -96,26 | la -103,26 | ca în salvare | ca în salvare |
| 5 | aur 130, 11 oameni, la -97,27 | la -104,27 | ca în salvare | ca în salvare |

Trecerile 4 și 5, la rând, sunt pe forma finală a testului. Înainte de tabel au fost patru rulări picate, din cauzele de mai jos și dintr-un atac pe drum.

Găsite de probă:
- **Defect în lansator:** serverul nu creează folderul `Logs` și, fără el, nu scrie jurnal și nu spune nimic. Lansatorul aștepta 150 de secunde și renunța, deci
  la o instalare nouă lumea nu pornea niciodată. Acum lansatorul creează folderul, iar serverul fals din teste se poartă ca cel adevărat.
- În test: clientul rămânea în meniul de test, revenea înainte ca serverul să-l vadă plecat, salvarea automată de la un minut cădea pe drum, iar un click de mers putea nimeri meniul unui oraș.

De știut:
- Un client închis brusc e văzut ca plecat abia după ~15 secunde. Dacă revine mai repede, serverul îl refuză (`sebep=4`, „Kicked from server”).
- În trecerile 2, 4 și 5 (la prima mesajul nu s-a păstrat) salvarea trunchiată a fost respinsă pentru că jurnalul nu o confirma, nu pentru mărime. Regula mărimii e verificată doar cu procese false.

### Nedovedit
- Doi jucători: vezi „Neîncercat”.
- Clientul pornit de lansator (testul îl folosește pe cel din cutia de probă), deci și repornirea lui după o cădere.
- Căderea în timpul unei lupte; limita de 3 reporniri și salvarea la 5 minute cu serverul adevărat (în probă, jocul salva singur în fiecare minut).

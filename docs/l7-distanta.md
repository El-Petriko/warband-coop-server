# L7: joc la distanță, pachet și ghid

Stare la 2026-12-26: partea fără joc e gata și testată, cu testele din `l5-doi` de după proba lor în joc. **Neîncercat cu jocul**: `tests/e2e_remote.sh` nu a rulat niciodată, iar pachetul nu a pornit niciodată jocul.

## Pachetul

```bash
python3 tools/package.py build
```

- Rezultatul: `build/warband-coop-<data>-<commit>.tar.gz` (~3 MB). Git ignoră `build/`. Nu e publicat și nu e trimis nicăieri.
- Conține doar fișiere din ultimul commit și doar din lista `PATHS`. Același commit dă același fișier, octet cu octet.
- `python3 tools/package.py check <fișier>` verifică orice pachet; `build` face aceeași verificare și nu scrie nimic dacă găsește o problemă.
- Ramura are `l5-doi` (cu L3), deci modulul din pachet citește `server_address`. Verificarea refuză un modul care nu o citește sau are adresa fixă.
- Pachetul se reface după orice schimbare în `mod/` sau `launcher/`; gazda și prietenul folosesc aceeași versiune.

Verificarea refuză: alte tipuri de fișiere decât cele știute, programe ascunse sub alt nume, fișiere identice cu cele ale jocului instalat, chei, ceva în
forma unei chei seriale, adrese de e-mail, căi personale, numele utilizatorului și al calculatorului, proprietarul fișierelor, lipsa licenței.

## Instalarea

`instaleaza [folder]` (în repo: `launcher/instaleaza`) cere un folder gol sau unul făcut tot de el; atunci actualizează doar programul.

| Ce pune | De unde | Verificare |
|---|---|---|
| `program/`, comanda `coop` | din pachet | |
| `descarcari/WSE2.zip` 1.1.5.8 | publicarea oficială de pe GitHub (Ruslan-700/WSE2-Releases) | SHA-256 |
| `directx/`: `d3dx9_43.dll`, `D3DCompiler_43.dll`, pe 64 de biți | arhiva Microsoft din iunie 2010, scoase cu `cabextract` | SHA-256 a arhivei |
| `~/.config/warband-coop.ini` | scrie `work` și `wse2`, păstrează restul | |

Nu rulează nimic din arhive și nu pornește Wine. `--wse2` și `--directx` primesc fișiere deja descărcate, cu aceeași verificare.
Fișierul din `~/.config` este singurul scris în afara folderului ales.

## Licențe

- **Modulul:** CC BY-NC-SA 4.0. `CITESTE.md` din pachet dă autorul, adresa, licența și lista fișierelor schimbate, făcută automat din git; tot pachetul rămâne sub
  aceeași licență. Din lansatorul autorului luăm doar `files.go`, citit pentru sume și modificări.
- **WSE2 nu e inclus.** Depozitul lui de publicare nu are nicio licență (nici fișier, nici câmpul de pe GitHub, nici în README), iar autorul modulului scrie că se ia separat.
- **DirectX nu e inclus**, după decizia din `PROJECT.md`.
- `mod/module_system` și `game_variables.txt` pornesc de la fișierele TaleWorlds pentru modderi, deja publicate de autorul modulului și schimbate de el.
  Niciun fișier din pachet nu e identic cu unul din joc (comparat cu instalarea de aici).

## Lansatorul

`launcher/coop` este cel din `l5-doi`, neschimbat. `prepare_directx()` de acolo folosește bibliotecile puse de `instaleaza` în `<folder>/directx`.
`instaleaza` are propria funcție de extragere, fiindcă rulează înainte ca lansatorul să fie instalat.

## Linia proastă

`tools/relay.py` e un releu UDP: ascultă pe porturile jocului și trimite mai departe la port + 20, cu întârziere fixă și pierderi întâmplătoare în fiecare sens.
Fără sudo și fără schimbări de rețea. Serverele de probă se mută pe 7260, 7261 și 7263, deci clientul nu are cum să le găsească pe lângă releu.

- **80 ms sunt pe sens**, deci ping de ~160 ms: varianta mai grea a cerinței din plan. Pentru 80 ms în total: `COOP_DELAY=40`.
- Nu imită variația întârzierii (jitter), pachetele inversate sau limita de viteză.
- Am ales releul, nu un spațiu de rețea separat: clientul are nevoie de legătura locală cu Steam, iar `pasta` și `slirp4netns` lipsesc.

## Proba cu jocul

`run_all.sh` rulează orice `tests/e2e_*.sh`, deci va arăta FAIL la `e2e_remote.sh` („NERULAT”) până la prima probă reușită. E intenționat.

1. Întâi trebuie să treacă `tests/e2e_battle.sh` pe linie bună: proba asta îl rulează întreg, prin releu. Rândul probei vine după L6 și L5.
2. Nicio altă probă pornită (`tools/client-test.sh status`), porturile UDP 7240–7243 și 7260–7263 libere, Steam pornit, modulul compilat (`tools/build-mod.sh`).
3. Doar pregătirea, fără să pornească nimic:

   ```bash
   COOP_E2E_REMOTE=1 COOP_E2E_SETUP_ONLY=1 bash tests/e2e_remote.sh
   ```

4. Proba (estimare: 5–10 minute):

   ```bash
   COOP_E2E_REMOTE=1 bash tests/e2e_remote.sh
   ```

5. Încă o dată prin adresa ZeroTier a acestui calculator, ca să fie folosit și `server_address`:

   ```bash
   COOP_E2E_REMOTE=1 COOP_REMOTE_ADDRESS=<adresa ZeroTier de aici> bash tests/e2e_remote.sh
   ```

6. După primul PASS: șterge blocul „NERULAT” și verificarea `COOP_E2E_REMOTE`, apoi schimbă starea de aici.

Trece doar dacă trece toată proba de luptă și releul arată trafic în ambele sensuri pe hartă și pe cel puțin un port de luptă, cu pachete pierdute.
Înainte să pornească ceva, proba cere ca modulul din folderul de probă să fie compilat din sursa acestei ramuri (`tools/build-mod.sh`); altfel refuză.
Așteptările din `e2e_battle.sh` sunt de 3 ori mai lungi prin releu (`COOP_SLOW=3`); clickurile nu se repetă mai des. O luptă pierdută sau un atac pe drum reia
singur pe o lume nouă, cel mult 4, fără să oprească releul.
Lucrează pe o copie a uneltelor (`tmp/remote` în folderul de probă) și cu `server-remote/` și `client/remote1.ini` proprii; pe ultimele două le șterge la final.
Dacă uneltele s-au schimbat și o înlocuire nu mai prinde, se oprește la pregătire. La eșec: aceleași fișiere ca la `e2e_battle.sh`, plus `tmp/remote/relay.log`.

Riscuri la prima rulare:
- **Serverul refuză clientul venit prin releu** (`Incorrect authorization key.`). În L3 a fost refuzat un client ale cărui pachete plecau de la `127.0.0.2`; același client,
  fără schimbarea adresei, a intrat, și unul venit prin adresa din rețea la fel. Prin releu serverul vede tot `127.0.0.1`, deci adresa nu ar trebui să fie o problemă.
  Rămâne o diferență neîncercată: clientul crede că serverul e pe 7240, iar el ascultă pe 7260. Se vede în primele 2–3 minute, iar testul scrie cauza dacă o citește de pe ecran.
- **Pică din altă cauză:** se rulează o dată cu `COOP_DELAY=0 COOP_LOSS=0`. Dacă pică și așa, vina e a releului sau a porturilor, nu a liniei proaste. Dacă trece, urmează `COOP_DELAY=40`.

### Găsit la recitire, după proba L5 (2026-12-26)

| Ce ar fi picat sau putea pica | Dovada | Reparat |
|---|---|---|
| serverul de campanie rămânea pe 7240, portul releului | `campaign.txt` are `set_port 7240`, iar testul muta doar porturile din celelalte fișiere | se mută și el; pregătirea refuză orice port 724x rămas |
| fișierul cu rezultatul luptei nu era prins | în L5 un fișier al luptei dispărea în sub 0,1 s | `tests/battle_catch.py`, și în `e2e_battle.sh` |
| harta văzută înaintea ecranului cu prada trecea drept final | prada vine de la server; L5 așteaptă și el ecranul ei | așteaptă întâi textul ecranului cu prada |
| comanda de atac dată doar cât se încarcă lupta | cinci încercări, din secunda 5 | de 3 ori mai multe prin releu |
| așteptări de 10 s la personaj, intrare și luptă | pe linie bună intrarea a durat cel mult 2 s (92 de intrări) | de 3 ori mai lungi prin releu |
| modul compilat din altă ramură | s-a adăugat același refuz în L5 și L6 | refuz la pornire |

**Pachetul, cu jocul (după L5):** instalare într-un folder nou, apoi `coop host`. De urmărit: fereastra cu cheia (o scrie doar omul), dacă jocul cere singur un nume de
profil la prima pornire și ce nume are profilul implicit. Ghidul presupune că jucătorul îl poate alege; nu am văzut asta.

## Verificat

- `tests/test_relay.py`, 4 teste (~8 s): întârzierea pe fiecare sens, ~1% pierderi din 10.000 de pachete pe sens, ordinea, trei porturi, doi clienți, server repornit.
- `tests/test_package.py`, 11 teste (~1 minut): conținutul și 11 feluri de fișiere interzise, modul fără `server_address`, instalare în folder gol, actualizare fără pierderi, refuzuri, descărcare
  schimbată; toți pașii de compilare a modulului merg din programul instalat.
- `run_all.sh --no-e2e`, după ultima unire cu `l5-doi`, cu modulul compilat într-un folder temporar.
- Pachetul refăcut, `check`, apoi instalat de două ori într-un folder gol, cu `HOME` temporar și descărcările luate de pe disc; mesajele din ghid comparate cu cele din `instaleaza` și `launcher/coop`.
- O instalare cu descărcările adevărate, într-un folder temporar (31 s): cele două DLL-uri sunt aceleași ca în copia de probă, unde clientul pornește.
- `e2e_remote.sh`, doar pregătirea, pe un folder fals: cu uneltele de acum, pentru `127.0.0.1` și pentru o adresă ZeroTier; o unealtă schimbată sau un port rămas pe 724x e observat.

## Nedovedit

- Tot ce ține de joc: proba prin releu, clientul din pachet, conectarea prin ZeroTier, regula ufw, pașii din ghid pe alt calculator sau altă distribuție decât Arch.
- Paginile ZeroTier și meniurile Steam din ghid sunt scrise din cunoștințe generale, nu verificate pe ecran.

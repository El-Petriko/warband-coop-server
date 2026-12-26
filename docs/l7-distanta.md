# L7: joc la distanță, pachet și ghid

Stare la 2026-12-26: partea fără joc e gata și testată. **Neîncercat cu jocul**: `tests/e2e_remote.sh` e scris, dar nerulat, iar pachetul nu a pornit niciodată jocul.

## Pachetul

```bash
python3 tools/package.py build
```

- Rezultatul: `build/warband-coop-<data>-<commit>.tar.gz` (~3 MB). Git ignoră `build/`. Nu e publicat și nu e trimis nicăieri.
- Conține doar fișiere din ultimul commit și doar din lista `PATHS`. Același commit dă același fișier, octet cu octet.
- `python3 tools/package.py check <fișier>` verifică orice pachet; `build` face aceeași verificare și nu scrie nimic dacă găsește o problemă.
- **După unirea ramurilor pachetul se reface**: cel de acum are modulul vechi, fără `server_address` (L3), deci prietenul nu ar ajunge în luptă.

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

## Schimbat în `launcher/coop`

1. `prepare_directx()`, chemată în `prepare()`: copiază lângă joc bibliotecile din `<folder>/directx` și `d3d9.dll` (DXVK) din Proton. Fără folder, doar avertizează.
2. `WINEDLLOVERRIDES` al clientului: `d3dcompiler_42` a devenit `d3dcompiler_43`, ca în `tools/inside.sh`, singura variantă cu care clientul a pornit.

Nimic altceva. La unire, `address_for_client()` mai spune că modulul nu citește `server_address`; după L3 nu mai e adevărat.

## Linia proastă

`tools/relay.py` e un releu UDP: ascultă pe porturile jocului și trimite mai departe la port + 20, cu întârziere fixă și pierderi întâmplătoare în fiecare sens.
Fără sudo și fără schimbări de rețea. Serverele de probă se mută pe 7260, 7261 și 7263, deci clientul nu are cum să le găsească pe lângă releu.

- **80 ms sunt pe sens**, deci ping de ~160 ms: varianta mai grea a cerinței din plan. Pentru 80 ms în total: `COOP_DELAY=40`.
- Nu imită variația întârzierii (jitter), pachetele inversate sau limita de viteză.
- Am ales releul, nu un spațiu de rețea separat: clientul are nevoie de legătura locală cu Steam, iar `pasta` și `slirp4netns` lipsesc.

## Proba cu jocul

`run_all.sh` rulează orice `tests/e2e_*.sh`, deci va arăta FAIL la `e2e_remote.sh` („NERULAT”) până la prima probă reușită. E intenționat.

1. Întâi trebuie să treacă `tests/e2e_battle.sh` pe linie bună: proba asta îl rulează întreg, prin releu. E bine să fie unite și L2, și L3.
2. Nicio altă probă pornită (`tools/client-test.sh status`), porturile UDP 7240–7243 și 7260–7263 libere, Steam pornit, modulul compilat (`tools/build-mod.sh`).
3. Doar pregătirea, fără să pornească nimic:

   ```bash
   COOP_E2E_REMOTE=1 COOP_E2E_SETUP_ONLY=1 bash tests/e2e_remote.sh
   ```

4. Proba (estimare: 5–10 minute):

   ```bash
   COOP_E2E_REMOTE=1 bash tests/e2e_remote.sh
   ```

5. După L3, încă o dată prin adresa ZeroTier a acestui calculator, ca să fie folosit și `server_address`:

   ```bash
   COOP_E2E_REMOTE=1 COOP_REMOTE_ADDRESS=<adresa ZeroTier de aici> bash tests/e2e_remote.sh
   ```

6. După primul PASS: șterge blocul „NERULAT” și verificarea `COOP_E2E_REMOTE`, apoi schimbă starea de aici.

Trece doar dacă trece toată proba de luptă și releul arată trafic în ambele sensuri pe hartă și pe cel puțin un port de luptă, cu pachete pierdute.
Lucrează pe o copie a uneltelor (`tmp/remote` în folderul de probă) și cu `server-remote/` și `client/remote1.ini` proprii; pe ultimele două le șterge la final.
Dacă uneltele s-au schimbat și o înlocuire nu mai prinde, se oprește la pregătire. La eșec: aceleași fișiere ca la `e2e_battle.sh`, plus `tmp/remote/relay.log`.

Riscuri la prima rulare:
- serverul poate refuza un client venit prin releu (`Incorrect authorization key.`, văzut în L3 la o adresă falsă);
- așteptările din `e2e_battle.sh` sunt gândite pentru o linie bună. Dacă pică prin timp, încearcă `COOP_DELAY=40`, ca să se vadă dacă linia e cauza.

**Pachetul, cu jocul (după L5):** instalare într-un folder nou, apoi `coop host`. De urmărit: fereastra cu cheia (o scrie doar omul), dacă jocul cere singur un nume de
profil la prima pornire și ce nume are profilul implicit. Ghidul presupune că jucătorul îl poate alege; nu am văzut asta.

## Verificat

- `tests/test_relay.py`, 4 teste (~8 s): întârzierea pe fiecare sens, ~1% pierderi din 10.000 de pachete pe sens, ordinea, trei porturi, doi clienți, server repornit.
- `tests/test_package.py`, 10 teste (~1 minut): conținutul și 11 feluri de fișiere interzise, instalare în folder gol, actualizare fără pierderi, refuzuri, descărcare
  schimbată; toți pașii de compilare a modulului merg din programul instalat.
- `tests/test_launcher.py`: 21 de teste, trecute după schimbările din lansator.
- O instalare cu descărcările adevărate, într-un folder temporar (31 s): cele două DLL-uri sunt aceleași ca în copia de probă, unde clientul pornește.
- `e2e_remote.sh`, doar pregătirea, pe un folder fals: cu uneltele de aici și cu cele din L3; o unealtă schimbată e observată.

## Nedovedit

- Tot ce ține de joc: proba prin releu, clientul din pachet, conectarea prin ZeroTier, regula ufw, pașii din ghid pe alt calculator sau altă distribuție decât Arch.
- Paginile ZeroTier și meniurile Steam din ghid sunt scrise din cunoștințe generale, nu verificate pe ecran.

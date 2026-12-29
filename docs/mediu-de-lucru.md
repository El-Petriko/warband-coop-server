# Mediul de lucru: de la clonare la primul test verde

**Atenție:** totul a fost încercat doar pe CachyOS (Arch). Pe PikaOS/Debian **nu a fost încercat**: așezarea folderelor (`/lib64`) a fost doar imitată, iar numele pachetelor `apt` de mai jos sunt neverificate. Dacă ceva nu merge, notează mesajul și corectează aici.

## Ce trebuie cumpărat și instalat

Warband cumpărat pe Steam și, din Steam, „Proton - Experimental”. Steam instalat din pachetul distribuției (cel din Flatpak nu e acoperit). Ai nevoie de Python 3.11 sau mai nou.

### Pentru jucat

PikaOS / Debian:

    sudo apt install python3 git cabextract gamescope iproute2 iputils-ping libnotify-bin

Arch:

    sudo pacman -S python git cabextract gamescope iproute2 iputils libnotify

`gamescope` îi trebuie doar gazdei.

### Pentru testat (pe lângă cele de mai sus)

PikaOS / Debian:

    sudo apt install bubblewrap lua5.1 liblua5.1-0-dev lm-sensors util-linux procps file
    sudo apt install mono-mcs imagemagick tesseract-ocr tesseract-ocr-afr   # doar nivelul C

Arch:

    sudo pacman -S bubblewrap lua51 lm_sensors util-linux procps-ng file
    sudo pacman -S mono imagemagick tesseract tesseract-data-afr            # doar nivelul C

Fără `lm-sensors` (sau fără senzor `Tctl` ori `Package id 0`) testele merg, dar fără pauze când calculatorul se încinge.

## Cele trei niveluri

| Nivel | Ce verifică | Ce cere | Comanda |
|---|---|---|---|
| A | compilarea modulului și testele în memorie | doar repo-ul și programele de mai sus | `tools/verifica.sh memorie` |
| B | simulatorul pentru doi (scenarii și jocuri la întâmplare) | la fel ca A | rulează în aceeași comandă, după A |
| C | jocul adevărat, ascuns, cu doi clienți | jocul, Proton, Steam pornit, cheia ta | `tools/verifica.sh joc` |

## A și B: primul test verde

    git clone https://github.com/El-Petriko/warband-coop-server.git
    cd warband-coop-server
    tools/verifica.sh memorie

Durează câteva minute. La final apar `run_all: exit 0` și `sim: exit 0`. Folderul de test e temporar (`$XDG_RUNTIME_DIR/coop-verificare`), iar jurnalele sunt tot acolo: `run_all.log`, `sim.log`, `simlog/`.

Pentru un folder care rămâne: `tools/setup-test.sh` (face `~/Games/warband-omerf-test` și compilează), apoi `bash tests/run_all.sh --no-e2e`. Alt loc: `export COOP_TEST_DIR=...`.

## C: jocul ascuns

Pașii nu au fost încercați de la zero pe niciun calculator.

1. Instalează și pornește o dată jocul ca jucător, ca în `docs/ghid.md`. Din repo: `python3 tools/package.py build` (face pachetul în `build/`), dezarhivezi `.tar.gz`-ul în alt folder, rulezi `./instaleaza` de acolo, apoi `~/Games/warband-coop/coop host`. Închide cu `~/Games/warband-coop/coop stop`.
2. `tools/setup-test.sh joc`. Copiază din `~/Games/warband-coop` și din Proton (doar citește de acolo) și face prefixe Proton noi. Scriptul refuză un folder existent pe care nu l-a făcut el.
3. `tools/enter-key.sh ~/Games/warband-omerf-test/pfx1` și scrii tu cheia serială, o singură dată. Cheia nu se copiază, nu se trimite și nu o scrie un agent.
4. Cu Steam pornit: `tools/client-test.sh start`, apoi `tools/client-test.sh shot /tmp/a.png` ca să vezi ecranul. Dacă jocul cere ceva la prima pornire (profil de personaj), rezolvă cu `click` și `type`. Oprește cu `tools/client-test.sh stop`.
5. `tools/verifica.sh joc` (testul de luptă pentru doi) sau `tools/verifica.sh joc tests/e2e_spoils.sh`.

Cât rulează testele, nu juca: scripturile așteaptă sau se opresc când văd jocul pornit din `~/Games/warband-coop`.

## Jurnale

- Testele pornite cu `verifica.sh`: `$XDG_RUNTIME_DIR/coop-verificare/*.log`.
- Folderul de test: `logs/` (build, server, client, imagini la eșec) și `game/Logs/`.
- Jocul ca jucător: `~/Games/warband-coop/logs/` și `~/Games/warband-coop/game/Logs/`.

## Probleme cunoscute

- `missing programs: ...`: instalează pachetul din listele de mai sus.
- `bwrap: ... Permission denied` sau `No permissions to create new namespace`: sistemul interzice spațiile de nume pentru utilizatori (se întâmplă pe unele derivate Debian/Ubuntu). Neîncercat pe PikaOS.
- `gamescope` pe Debian stă în `/usr/games`; scripturile îl caută și acolo, dar în terminal trebuie să fie în `PATH`.
- Un test de `launcher` care pică după `heavy: paused Ns` poate fi un fals: rulează-l singur încă o dată.
- Doi clienți pe același cont Steam merg doar cu serverul de test (`tools/server-test.sh start --two`).

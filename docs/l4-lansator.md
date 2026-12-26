# L4: lansatorul

Stare la 2026-12-25: scris și testat cu procese false. **Neîncercat cu jocul adevărat** (nici Wine, nici Proton, nici Steam nu au fost pornite).

## Comenzi

| Comandă | Ce face |
|---|---|
| `launcher/coop host` | pregătește copia, pornește serverul de campanie, `tick.exe`, 4 servere de luptă, apoi clientul; rămâne deschis, salvează periodic și repornește ce cade |
| `launcher/coop join <IPv4>` | pregătește aceeași copie și pornește doar clientul |
| `launcher/coop stop` | trimite `wsave`, așteaptă `KAYIT ODA: verified slot=0` în jurnal, apoi oprește procesele lansatorului |

- Ctrl+C sau SIGTERM în `coop host` face același lucru ca `coop stop`. Dacă fereastra se închide, lansatorul merge mai departe, cu mesajele în `logs/host.log`, iar `coop stop` îl oprește.
- Dacă salvarea nu e confirmată în 30 s, `stop` nu oprește nimic. `coop stop --force` oprește fără salvare; este singura opțiune adăugată, pentru un server blocat.
- `host` încarcă `sg00.sav` dacă există; altfel creează o lume nouă. O salvare stricată sau lipsă e înlocuită cu
  cea mai nouă copie bună (vezi `docs/l6-salvare.md`); fără copii, refuză și salvarea stricată, și lumea nouă dacă a rămas doar `last_savegame_backup.sav`.

## Fișiere

- `launcher/coop`: tot lansatorul. `py2run.py`, `tick.cs`, `tick.exe` stau doar aici; `tools/` și testele le folosesc de aici.
- Folderul de lucru: `~/Games/warband-coop/` (`game/`, `pfx/`, `logs/`, `backups/`, `state.json`). Instalarea Steam se citește doar; prefixul 48700 nu e folosit.
- Căile se găsesc singure și se schimbă dintr-un singur loc, `~/.config/warband-coop.ini`:

```ini
[paths]
work = ~/Games/warband-coop
game = /cale/MountBlade Warband
proton = /cale/Proton - Experimental
wse2 = /cale/WSE2.zip
directx = /cale/directx_Jun2010_redist.exe
```

## Decizii

- Sumele SHA-256 și modificările WSE2 se citesc din `mod/golauncher/files.go`, deci există într-un singur loc. Toate trei executabilele se verifică înainte de a copia ceva.
- Procesele noastre poartă în mediu `COOP_SESSION=<cod aleator>`, moștenit și de `wineserver`. `stop` le caută după el, nu după nume sau PID.
- 4 servere de luptă, nu 6: două lupte separate plus cele 2 libere cerute de `battle_ipc.lua` (`SPARE_SLOTS`). Porturi: 7241, 7243, 7245, 7247.
- Serverele rulează pe un ecran invizibil `gamescope`, ca în probă. Gazda are nevoie de `gamescope`; invitatul, nu.
- La fiecare pornire a gazdei, configurațiile serverelor se rescriu din șabloane, cu o parolă de administrator nouă în locul celei publice (`DEGISTIR`).
- Când se schimbă `mod/module_system` sau `mod/module_files`, modulul se recompilează singur (1-2 minute). Setările grafice, salvările și `WSE/` rămân.

## Adresa gazdei

Tot ce ține de adresă e în `address_for_client()`: dă clientului `--address <IP>` pentru prima conectare și scrie `server_address=<IP>` în
`Modules/CoopCampaign/client/rgl_config.ini`, la `[Coop]`. Modulul citește de acolo adresa când trimite jucătorul în luptă și când îl aduce pe hartă
(L3, `docs/l3-doi-jucatori.md`). Dacă setarea lipsește, folosește `127.0.0.1`.

## Verificat

- `python3 tests/test_launcher.py`: 21 de teste (11 din L4, 10 din L6), ~90 s, pe porturi libere și în foldere temporare.
- Patru defecte puse intenționat (fără salvare la oprire, fără verificarea SHA, oprirea altei sesiuni, fără client) au picat testele.
- Fără Wine: pregătirea cu arhiva WSE2 și sursa modulului adevărate dă aceleași trei executabile și același modul ca în `~/Games/warband-omerf-test`,
  în afară de configurațiile generate.

## Rămas de încercat cu jocul (L5)

- Crearea prefixului cu `wineboot`, cele 4 servere împreună, memoria folosită, `tick.exe` și `wsave` pornite din lansator. Ritmul de 50 ms stă în `tick.exe`; testele îl imită.
- Oprirea prin SIGTERM a proceselor Wine adevărate.
- Pornirea clientului din copia lansatorului. Bibliotecile DirectX pe 64 de biți sunt puse acum de `prepare_directx()` (L5, `docs/l5-doi.md`), dar
  **cheia serială** se cere o dată: `~/Games/warband-coop/pfx` este alt prefix decât cel de probă. O introduce doar omul.
- Copia întreagă a jocului din Steam (testată cu un joc mic).

Nu intră aici: copiile de siguranță ale salvărilor (`docs/l6-salvare.md`), pachetul pentru prieten și firewall-ul (L7).

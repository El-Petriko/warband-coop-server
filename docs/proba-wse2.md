# Proba WSE2 (WarbandTogether v0.0.91) sub Proton

Data: 2026-12-25. Scripturile, capturile și jurnalele probei (`run.sh`, `act.sh`, `*.job.in` etc.) nu sunt în repo. Folder de probă: `~/Games/warband-wse2-probe` (jocul din Steam și prefixul lui nu au fost modificate).

## Verdict
**WSE2 merge sub Proton până la lista de servere, cu două reparații mici.** Direcția nu cade, dar drumul „client conectat → hartă → luptă → înapoi” nu e dovedit:
clientul cere cheia serială a jocului, iar prefixul curat al probei nu o are.

| # | Întrebare | Verdict | Dovada |
|---|---|---|---|
| 1 | Serverul de campanie pornește și ascultă pe 7240 | **merge**, după reparația 1 | `udp UNCONN 0.0.0.0:7240` (`ss`); consola: `Starting mission...`, `[COOP] server config coop server cfg campaign applied` |
| 2 | Serverul de luptă pornește și ascultă | **merge**, după reparația 1 | `0.0.0.0:7241`; `[ipc] HELLO: battle slot 0 online`, `slots online mask = 0x1` |
| 3 | Clientul ajunge la meniul principal | **merge**, după reparațiile 1 și 2, fără Steam | captură `cli.png`; `Loading time: 5803` |
| 4a | Clientul vede serverul de campanie | **merge** | lista LAN: `CoopCampaign NativeCoop 0/10`, ping 1 |
| 4b | Se conectează, arată harta | **netestat** (oprit la fereastra „Serial Key”) | `evidence-serialkey.png` |
| 4c | Trece în luptă și înapoi, în aceeași fereastră | **netestat** | depinde de 4b |

La 1: încărcarea unei campanii **salvate** nu e testată. Fără `sg00.sav` serverul scrie `Unable to open savegame`; README spune că atunci începe o lume nouă.
Comanda `campaign_save` trimisă în consolă n-a creat niciun fișier; cel mai probabil tastele n-au ajuns la consolă, deci nu spune nimic despre salvare.

## Cele două reparații
1. **`winmm_sys.dll` blochează tot (servere și client).** Arhiva aduce un `winmm.dll` propriu, care trimite apelurile la `winmm_sys.dll`, o copie a DLL-ului din Windows 10.
   Copia cere `timeGetTime` prin `api-ms-win-mm-time-l1-1-0.dll`, pe care Wine îl leagă de `winmm.dll`, adică înapoi la primul. Rezultă o buclă fără sfârșit:
   procesul ține ~100% dintr-un nucleu, fără fereastră și fără port. Stiva din `winedbg`: firul principal în `winmm_sys+0x88e6`, chiar pe saltul `timeGetTime`.
   Reparația: `winmm_sys.dll` înlocuit cu `winmm.dll` din Proton (`files/lib/wine/i386-windows/`), cu semnul `Wine builtin DLL` de la octetul 0x40 șters, ca Wine să-l încarce ca DLL obișnuit.
2. **Clientul cade la pornire (`c0000409`) cu `d3dx9_43` din Wine**, imediat după compilarea unui shader (`vkd3d: hlsl_yylex Unsupported preprocessor #pragma`).
   Cu DLL-ul Microsoft pornește. În probă am folosit versiunea 42 din `DirectX/` al jocului, redenumită `d3dx9_43.dll` (are toate cele 15 funcții cerute), plus `D3DCompiler_42.dll`.
   Pentru joc adevărat, varianta curată e `d3dx9_43` prin protontricks: este o descărcare, deci cere acord. Neîncercată.

Mai trebuie `WINEDLLOVERRIDES="winmm=n,b;dinput8=n,b;d3d9=n;d3dx9_43=n;d3dcompiler_42=n"`. N-am testat fără el.

Observație: la prima pornire serverul de campanie scrie `server cfg dict WRITE FAILED`, fiindcă `WSE/NativeCoop/` nu există încă. La a doua pornire dispare.

## Cum s-a rulat
- Arhiva: 42092980 octeți, sha256 `38099f81d389db4a181787ff57c9e077a361c575a2f7fbe66bad70eda68aaa08`; conținutul are 775 de intrări.
- Proton: `experimental-11.0-20261221-x86_64` (copie), prefix nou în `pfx/`. Kernel 7.4.0-3-cachyos.
- Pornit direct cu `wine` din Proton. Cu `proton run`, procesul rămâne în `steam.exe` (ajutorul Proton) și jocul nu mai pornește; în cutie nu există Steam.
  Cu Steam pornit, prin lansarea obișnuită, nu s-a testat.
- Izolare: `bwrap` cu rețea proprie (doar loopback), fără acces la home, ca utilizator normal. Ecran: `gamescope --backend headless`, nimic pe desktop.
- Placa video folosită de gamescope: AMD integrat (RADV RENOIR). Sunetul nu mergea în cutie (`mmdevapi: Unable to load UNIX functions`); neurmărit.

## Cheia serială
Jocul o citește din registru, `HKCU\Software\MountAndBladeWarbandKeys`, valoarea `serial_key`. În prefixul obișnuit din Steam valoarea există; în cel de probă nu.
Am verificat doar numele valorilor; cheia nu a fost citită, copiată sau introdusă, iar verificarea ei nu a fost ocolită.
Pentru 4b și 4c e nevoie de acordul lui El-Petriko ca această valoare să fie copiată din prefixul lui în prefixul de probă (cutia nu are internet).
Nu știm dacă serverul local acceptă cheia fără internet.

## Ce se poate testa automat
Toate comenzile se dau din `~/Games/warband-wse2-probe`, cu cutia pornită (`./box.sh`, în fundal) și un ecran virtual pentru servere:
`./run.sh gs <<<'gamescope --backend headless -W 1280 -H 720 -- bash -c "sleep infinity"'`

**Merge automat azi**
- serverul de campanie și portul: `./run.sh camp < camp.job.in`, apoi `./run.sh ss <<<'ss -lun'` și `queue/ss.out`;
- serverul de luptă și legătura cu campania: `run.sh` cu `COOP_BATTLE_SLOT=0` și `Configs\BattleServer_0.txt`, apoi `grep HELLO game/warband_coop_host.log`;
- clientul până la ecranul de multiplayer, din linia de comandă: `./run.sh cli < cli-addr.job.in` (opțiunea `--address 127.0.0.1:7240`);
- clicuri, taste și capturi din client: `./act.sh click 770 470` (coordonate 1024x768, captura în `act.png`). `xdotool` nu merge aici: jocul nu-i vede clicurile;
  `act.sh` folosește `tool/inp.cs`, care trimite `SendInput` din interiorul Wine;
- crearea profilului și găsirea serverului în listă;
- **doi clienți deodată, fără Steam și fără două conturi:** `./run.sh cli2 < cli2.job.in`. Au pornit împreună cu cele două servere, ~0,8 GB fiecare,
  cu folder de joc și prefix separate. **Netestat:** dacă serverul îi acceptă pe amândoi conectați, mai ales cu aceeași cheie.

**Posibil cu încă puțină muncă**
- conectare, hartă, luptă, întoarcere: după acordul pentru cheie, cu aceleași unelte;
- salvarea și reluarea campaniei: după prima conectare (serverul salvează când iese ultimul jucător);
- doi clienți în aceeași campanie: după conectarea primului;
- modul cu Steam (invitații, tunel): cere Steam în cutie, deci mai puțină izolare.

**Cere un om**
- acordul pentru cheia serială (acum);
- cum se simte: fluiditate, sunet, mouse în luptă, trecerea hartă–luptă pe ecranul lui;
- jocul cu un prieten adevărat prin ZeroTier.

## Urme rămase
Procesele probei sunt oprite. Folderul `~/Games/warband-wse2-probe` a rămas, pentru continuare; jurnalele sunt în `logs/`.

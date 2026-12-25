# L1: clientul WSE2 1.1.5.8 sub Proton

Data: 2026-12-25. **Stare: blocat la fereastra „Please enter your serial key”.** Clientul pornește; nu a intrat pe hartă.

## Dovedit
- **Cauza opririi vechi:** clientul e pe 64 de biți, iar `d3d9.dll` și `d3dx9_43.dll` de lângă joc erau pe 32.
  Jurnalul de dinainte (`~/Games/warband-omerf-test/logs/client1-before-libs.log`): „Library d3d9.dll … not found”, la fel `d3dx9_43.dll`, `status c0000135`.
- **Reparația:** `tools/client-libs.sh` pune variantele pe 64 de biți (Microsoft, din arhiva de pe disc; DXVK, din Proton). Cele vechi sunt în `removed/x86/`.
- **După reparație, fără server pornit:** jocul se încarcă în ~4 s și arată lista de servere, desenată corect.
- **Cu serverul pornit:** serverul a scris `HAZIR`, iar clientul a arătat fereastra cu cheia serială. Serverul nu a înregistrat niciun jucător (`HELLO_OK`, `KATILDI`).
  Clientul și serverul au fost oprite imediat. Nicio cheie nu a fost citită, copiată sau introdusă.

## Presupus
- Fereastra apare fiindcă prefixul de probă nu are cheia; `docs/proba-wse2.md`, „Cheia serială”, spune unde o caută jocul. Steam deschis nu a fost de ajuns.
- Nu am verificat dacă jocul însuși s-a legat la Steam. În jurnalul de dinainte de reparație, `steam.exe` din Proton raporta „Failed to create config directory”; urmarea e necunoscută.

## Unelte
- `tools/client-test.sh`: singura cale de pornire a clientului. Folosite: `start [debug]`, `stop`, `status`, `text`, `shot`. **Neîncercate:** `click`, `move`, `key`, `type`, `where`.
- `tools/server-test.sh`: `start` și `stop` folosite; `save` și `start --load-game` neîncercate. Refuză să pornească dacă UDP 7240 e ocupat (probat).
- Oprirea găsește și procesele pe jumătate închise: fir principal terminat, celelalte vii, portul încă ținut. Probat cu un proces fals pe 7240.
- Clientul are prefix propriu, `pfx1` (copie a lui `pfx`); doar cutia lui vede Steam. Serverul rulează fără Steam.
- `text` (OCR) citește slab fontul jocului; pentru ecrane importante folosiți `shot`.

## Rămas
1. El-Petriko pune el cheia în prefixul de probă `~/Games/warband-omerf-test/pfx1` sau alege altă cale.
2. Conectare, personaj, mișcare, ieșire, reintrare.
3. `tests/e2e_map.sh`, pe jurnalul `game/Logs/coop_campaign_server.log`: `KATILDI … yeni=1` la prima intrare, `KARAKTER … gecerli=1`, `konum=(x,y)` schimbat,
   `AYRILDI`, apoi `KATILDI … yeni=0` cu aceeași `parti=#`. Semnele sunt luate din cod, nevăzute încă în jurnal.
4. `tests/run_all.sh` există: cele 571 de teste vechi și testul lansatorului trec, în ~40 s. Iese cu 1 până apare `tests/e2e_map.sh`, intenționat:
   fără el nu e nimic dovedit în joc.

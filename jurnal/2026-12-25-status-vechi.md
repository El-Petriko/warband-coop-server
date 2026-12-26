# Status și pași, așa cum erau după L1–L4

Mutat din `PROJECT.md` pe 2026-12-26; nu mai e starea curentă.

### L1: de unde începe
Suspect principal, din fișiere, **neîncercat**: clientul e pe 64 de biți, dar `game/d3dx9_43.dll` e pe 32, iar `client.sh` cere `d3dx9_43=n` (doar varianta din afara Wine).
Fișierul bun, `Jun2010_d3dx9_43_x64.cab`, e deja în `~/.cache/winetricks/directx9/directx_Jun2010_redist.exe`: nu trebuie descărcat.
De verificat la fel `d3dcompiler` și `d3d9` (`d3d9=n`, cu o copie pe 32 de biți lângă joc).

## Status
2026-12-25, după L1 și L4. `mod/` e încă neatins.
- **L1 gata:** clientul intră pe hartă, creează personaj, se mișcă și reintră cu același personaj. Test: `tests/e2e_map.sh` (~3,5 min).
- **Clientul pornește.** Cauza opririi, dovedită: DLL-uri DirectX pe 32 de biți lângă un client pe 64; reparate în copia de probă (`tools/client-libs.sh`).
- **Cheia serială** e în `pfx1`, scrisă de El-Petriko, și jocul o acceptă. Claude nu o citește și nu o copiază; `pfx1` nu se reface din `pfx`.
- **Lansatorul** (`launcher/coop`) trece testele cu procese false; nu a rulat niciodată cu jocul.
- WSE2 rev 1145 pornește sub Proton, cu două reparații în copia de probă (`winmm_sys.dll`, `d3dx9`): serverele de campanie și de luptă ascultă,
  clientul ajunge la meniu și vede serverul. Totul rulează automat, pe ecran virtual.
- OmerF-CS: modulul se compilează, 571 de teste trec. Cu WSE2 1.1.5.8 (cel cerut), serverele pornesc, salvează și reîncarcă; pauzele de ~2 s au soluție (`wtick`).
- **Nedovedit:** luptă dusă până la capăt, starea jucătorului după repornirea serverului, doi clienți simultan. Detalii: `docs/test-omerf.md`.

## Pași rămași
1. Prefixul lansatorului, `~/Games/warband-coop/pfx`, va cere și el cheia: `tools/enter-key.sh <prefix>`, rulat de El-Petriko, la L5.
2. L2, L3 și L6 sunt în `main`. Urmează în joc: L5, L7, L8. După L5, `e2e_save.sh` și cu doi jucători.
3. L3: modulul citește `server_address` din `[Coop]`, `client/rgl_config.ini` (cerut de L4).
4. L5: o singură copie a lui `py2run.py` și `tick.cs` (acum în `tools/` și `launcher/`); lansatorul primește DirectX pe 64 de biți.
5. L7: prietenul își ia DirectX din arhiva Microsoft; nu punem DLL-ul în pachet.

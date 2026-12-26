# L9a: microlagul la mersul pe hartă

Stare 2026-12-26: **cauza e găsită; reparația din modul (`party_set_position`) nu e bună, dovedit din codul motorului. Modulul nu a fost schimbat.**
Rămâne varianta din executabilul clientului, descrisă mai jos, nescrisă și neprobată. Nimic nu a fost pornit sau măsurat în joc.

Adresele sunt din `mb_warband_wse2_x64_coop5.exe` (client) și `mb_warband_wse2_dedicated_campaign_x64_coop.exe` (server), citite cu simbolurile
din `.pdb`-urile livrate cu WSE2; baza e `0x140000000`. Scriptul de citit: `l9a-dis.py`, în folderul comun de note al sesiunilor.

## Cauza

Poziția partidelor ajunge la client de cel mult 30 de ori pe secundă, iar clientul nu face nimic între două mesaje. La ~89 de cadre pe secundă,
același loc e desenat ~3–4 cadre la rând, apoi partida sare.

1. **Clientul copiază poziția primită direct în partidă:** `mbnetNetworkClient::receiveReplicationData`, `18bfa4`–`18bfb4`.
2. **Clientul nu mișcă partida între mesaje:** `mbParty::frameMove` sare peste mișcare când starea rețelei e 4 (`1c33bf`–`1c33cf`) și desenează poziția
   brută (`1c3ccf`–`1c3cfb`). Rotația e netezită (`1c3390`–`1c33b7`), poziția nu. Ramura e aceeași pentru partida jucătorului și pentru celelalte.
3. **Serverul ține un interval minim între pachete:** `mbnetPlayer::computePacketValues`, `d544b`–`d5469`, limitează intervalul între 1/30 s și 1/10 s;
   `mbnetNetworkServer::sendToPlayer` îl citește la `c65c4`. Bucla serverului merge la 60 pe secundă (`server_config.ini`, `iMaxFrameRate=60`).
   Deducție: pachetele pleacă la 2 sau 3 tururi, adică la 33–50 ms, deci 20–30 pe secundă și inegal. Rata reală nu e măsurată.

## Setările de cadre

- Clientul pornește cu `--config-path Modules\CoopCampaign\client\rgl_config.ini` (`launcher/coop:577`). Fișierul nostru nu are `iMaxFrameRate` și `bForceVSync`;
  90 și `false` apar în `pfx-client/.../Documents/Mount&Blade Warband WSE2/rgl_config.ini`, scris de joc.
- La reinstalare, `prepare_module` (`launcher/coop:227-229`) păstrează fișierul de client instalat, deci o cheie nouă pusă doar în șablon nu ajunge la cine are deja jocul.
  Ar trebui scrisă ca în `address_for_client` (`launcher/coop:301-307`), dar atunci ar trece peste alegerea jucătorului.
- 90 de cadre pe un ecran de 60 Hz, cu `IMMEDIATE`, pot adăuga o neregularitate mai mică. Limita la 60 nu repară cauza: poziția tot stă pe loc 2–3 cadre.
  Jurnalele nu au timpii dintre cadre, doar totalul. Nicio setare nu a fost schimbată.

## De ce nu merge din modul

Ideea era un declanșator la client care scrie la fiecare cadru, cu `party_set_position`, o poziție între cea veche și cea primită.
Operația face mai mult decât să mute partida:

1. `party_set_position` (`1d8551`–`1d85e7`) cheamă `mbParty::updatePosition`, care pune și **destinația de mers egală cu poziția** (`1c4b40`, câmpul `0x250`).
2. La client, în `mbGame::frameMove`, declanșatoarele rulează (`dcc15`) chiar înainte de `mbParty::frameMove` (`dce34`). Destinația primită de la server
   e deci ștearsă înainte să fie folosită, la fiecare cadru în care scriem, oricât de des ar trimite-o serverul.
3. `mbParty::frameMove` întoarce partida și pornește mersul doar dacă distanța până la destinație e peste 0 (`1c326a`–`1c33b7`). Cu distanța 0,
   partida nu se mai rotește, iar iconița rămâne în poza de stat pe loc, fără sunet de pași (`1c3fdc`, `1c415d`–`1c4180`).

Efectul ar fi o partidă care alunecă înghețată, cu fața în direcția veche: mai rău decât microlagul.
Nu am găsit o ocolire: la client, destinația o mai scriu doar mesajul de la server (`18bf77`) și click-ul pe hartă (`121378`); nicio operație din modul nu o scrie separat.
Scrisul doar în unele cadre ar face mersul să pâlpâie. `party_relocate_near_party` trece tot prin `updatePosition`.

Cele patru puncte de verificat:
- [x] `party_set_position` la client nu trimite nimic serverului și recalculează corect bucata de hartă (`getQuadAtPosition`), dar strică destinația, ca mai sus.
  Poziția primită o suprascrie pe a noastră la fiecare mesaj (`18bfa4`), deci diferența s-ar fi rezolvat singură.
- [x] Pe server, un astfel de declanșator ar opri partidele din mers (același câmp), deci ar fi trebuit oprit acolo cu `(neg|multiplayer_is_server)`.
- [ ] Costul la ~615 partide: nu mai contează pentru modul, nemăsurat.
- [ ] Ce cod vede poziția întârziată și ce se întâmplă sub un ecran deschis: nu mai contează, varianta de mai jos nu schimbă poziția partidei.

## Ce ar cere varianta din executabil

Se netezește **doar desenul**, nu poziția partidei. Click-urile, întâlnirile și rotația rămân pe poziția primită.
Camera care urmărește partida are deja inerție proprie (`11f3b2`–`11f60e`), deci ce sare pe ecran e mai ales iconița.

- **Locul:** `1c3ccf`, `movups xmm2, [rdi+0xa8]`, 7 octeți (`0f1097a8000000`), offset în fișier `0x1c30cf`, același în original și în `coop5`.
  Se înlocuiește cu un salt la cod nou. Aici `rax` e obiectul desenat, iar `[rax+0x90]` e poziția desenată la cadrul trecut, deci nu trebuie memorie în plus.
- **Codul nou:** dacă starea rețelei e 4 și distanța desenat–primit e sub prag, `xmm2 = desenat + (primit - desenat) * k`; altfel `xmm2 = primit`
  (teleportare, revenire din scenă, partidă nou apărută). `k = min(1, timp cadru / T)`.
  Timpul cadrului e în `xmm13`, înmulțit cu 0,25 (`dc95c`), deci `k = 4 * xmm13 / T`. T de început: 0,08 s (mesajele vin la 33–50 ms); de reglat după proba în joc.
- **Spațiu:** 190 de octeți liberi la `0x514d42`, după codul adăugat deja. Mărimea secțiunii `.text` (patch-ul de la `0x250`) trebuie crescută ca să-l cuprindă.
- **Fișiere:** lista `patches` și `patchedSHA` din `mod/golauncher/files.go`, plus orice loc din lansatorul Linux care verifică suma clientului (necăutat).
- **Risc:** un registru sau un salt greșit închide jocul la deschiderea hărții. Umbrele și particulele legate de partidă nu au fost verificate.
  Codul nou se poate proba întâi fără joc, rulat izolat (de exemplu cu un emulator de procesor), apoi în joc, cu acordul lui El-Petriko.

## Rămas

- [ ] Decizia pentru varianta din executabil (sesiunea principală și El-Petriko).
- [ ] Dacă da: codul, testul lui, `tests/run_all.sh --no-e2e`.
- [ ] Proba în joc: mers lung în linie dreaptă, cu camera aproape, apoi intrare și ieșire dintr-un oraș. Prea multă netezire: iconița rămâne vizibil în urmă
  și mai alunecă după oprire. Prea puțină: se văd tot pași mici.

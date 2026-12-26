# L9a: microlagul la mersul pe hartă

Stare 2026-12-26: **cauza e găsită în codul motorului; reparația nu e scrisă.** Lucrarea s-a oprit la limita de context.
Nimic nu a fost pornit și nimic nu a fost măsurat în joc.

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

## Reparația propusă, neprobată

Un declanșator simplu cu interval 0, doar la client. La client, `mbGame::frameMove` rulează declanșatoarele la fiecare cadru (`dc93f`–`dc970`, apoi `dcc15`).
- Pentru fiecare partidă din apropiere: dacă poziția citită diferă de cea scrisă de noi la cadrul trecut, a venit una nouă și devine ținta.
- Se scrie cu `party_set_position` o poziție între cea veche și țintă, pe ~50–60 ms. Peste o distanță-prag (teleportare) se sare direct.
- Se schimbă chiar poziția partidei, ca harta și camera care o urmărește să rămână împreună.

De verificat întâi:
- [ ] `party_set_position` la client: nu trimite nimic serverului și nu strică `getQuadAtPosition`.
- [ ] Costul la ~615 partide: doar partida jucătorului și cele vizibile.
- [ ] Ce cod de client citește poziția și ar vedea una întârziată cu ~50 ms (click pe partidă, întâlniri).
- [ ] Declanșatoarele merg și când e deschis un ecran peste hartă; altfel, la închidere se sare la țintă.

Dacă nu merge din modul: o modificare în executabilul clientului, prin lista din `mod/golauncher/files.go`, care netezește poziția în `mbParty::frameMove`.

## Rămas

- [ ] Acordul sesiunii principale pentru declanșatorul nou din `module_simple_triggers.py` (blocul `simple_triggers +=`, linia 4266).
- [ ] Reparația, un test pentru ea, `tests/run_all.sh --no-e2e`.
- [ ] Proba în joc: mers lung în linie dreaptă pe hartă, cu camera aproape, apoi intrare și ieșire dintr-un oraș.

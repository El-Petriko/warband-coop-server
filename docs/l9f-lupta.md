# L9f: cadrele greoaie din luptă

Stare 2026-12-26: **măsurătoarea e scrisă și testată fără joc; nu a rulat încă într-o luptă. Cauza nu e dovedită și nimic nu e reparat.**
Urmează un joc cu modulul reinstalat, apoi „Cum se citește”.

Lupta: 16:52:36–16:54:31, un jucător și 9 țărani. Adresele sunt din `mb_warband_wse2_x64_coop5.exe`, baza `0x140000000`, citite cu `l9a-dis.py`
(folderul comun de note al sesiunilor).

## Ce știm sigur

- **Clientul își mișcă singur jucătorul, iar serverul îl corectează.** `mbnetNetworkClient::receivePlayerAgentData` (`18b9c0`) primește starea de la server.
  `mbMission::updatePlayerAgentData` (`14de20`) pornește de la ea și reia mișcările făcute între timp (`14e333`–`14e4c6`).
  Mecanismul e pornit implicit (`2ceb4`, câmpul `0x549d0` al misiunii).
- **Diferența nu apare dintr-odată.** Se adună într-un decalaj de desen (`14e5a5`–`14e611`, câmpurile `0x4c`–`0x54` ale luptătorului), micșorat la fiecare cadru în
  `mbAgent::frameMove` (`2a6ab`–`2a791`). Peste 5 m, codul sare peste micșorarea treptată (`2a70d`). O corecție s-ar vedea deci ca o alunecare de câteva cadre,
  cu desenarea mergând normal. Se potrivește cu „până se sincroniza mișcarea mea”, dar nu dovedește că s-a întâmplat.
- **Modul nu mută jucătorul în timpul luptei.** `agent_set_position` pe jucător apare doar la nașterea lui (`module_coop_scripts.py:7059-7075`).
  `coop_btl_bring` (`module_coop_battle.py:395`) mută doar luptători conduși de calculator.

## Cauzele, după dovezi

| # | Cauza | Pentru | Contra sau lipsă | Ce ar infirma-o |
|---|---|---|---|---|
| 1 | Corecția poziției, fără ca serverul să se oprească (ciocniri, lovituri, luptători văzuți cu întârziere) | mecanismul există; se potrivește cu descrierea | nicio corecție măsurată | sacadare simțită fără salt de poziție la acea oră |
| 2 | Tur lung pe serverul de luptă, care duce la corecție | serverul scrie în SQLite și în jurnal pe firul jocului | niciun tur măsurat | niciun tur lung la acea oră |
| 3 | Cadru lung la client | — | filmarea nu arată cadre înghețate în luptă (`l9-fluiditate.md`), dar pierde o treime din cadre | niciun cadru peste 40 ms la acea oră |

Ce lucrează pe firul serverului de luptă, pentru cauza 2:
- citirea cozii SQLite la cel mult 25 ms (`coop_btl_ipc_poll`), o scriere la 3 s (`battle_heartbeat`) și una la 10 s pentru fiecare jucător (`coop_ipc_battle_scene_presence`);
- mutarea jurnalului SQLite în bază, făcută de procesul care trece de prag. Fișierul `-wal` avea la 17:05, după luptă, 4120032 octeți: exact 1000 de pagini, pragul implicit.
  Aceasta așteaptă discul, deci poate dura. Nu știm când s-a întâmplat și nici cât a ținut;
- un grup de verificări la 1 s și rândul `COOP-PACE` la 5 s, care deschide și închide fișierul.

**Infirmate pentru lupta asta:**
- **Salvarea campaniei:** pauzele sunt la 16:52:34 și 16:54:31, la marginile luptei, și în alt proces.
- **Jurnalul clientului:** niciun rând între 16:52:37 și 16:54:31.
- **Un server încetinit continuu:** la fiecare 5 s, timpul misiunii rămâne la cel mult 4 ms de cel real. Un singur tur lung nu e exclus.

**Puțin probabil:** sosirea unui val. Numărul celor care merg pornește de la 9 și nu mai crește, dar `COOP-PACE` numără doar pe cei în mișcare, la 5 s.

## Măsurătoarea: rândurile `COOP-HITCH`

Scrise de `coop_hitch_frame` și `coop_hitch_tick` din `lua/main.lua`, chemate la fiecare cadru, respectiv tur, din `module_coop_mission_templates.py`.
Doar în lupte, nu și în scene.

| Unde | Fișier |
|---|---|
| client | `~/Games/warband-coop/pfx-client/drive_c/users/steamuser/Documents/Mount&Blade Warband WSE2/WSE/CoopCampaign/coop_metrics_client.log` |
| server de luptă | `~/Games/warband-coop/game/WSE/CoopCampaign/coop_metrics_worker_*.log` |

```
[2026-12-26 16:53:21.034] [COOP-HITCH] app_ms=213034 kind=frame ms=57                      client: cadru de cel puțin 40 ms
[2026-12-26 16:53:21.140] [COOP-HITCH] app_ms=213140 kind=shift cm=-22 speed=480 window=104  client: în ~100 ms a mers cu 22 cm mai puțin decât îi arată viteza
[2026-12-26 16:53:21.020] [COOP-HITCH] app_ms=216020 kind=tick ms=55 poll=45                server: tur de cel puțin 40 ms, din care 45 ms citirea cozii SQLite
[2026-12-26 16:54:31.000] [COOP-HITCH] app_ms=286000 kind=sum n=… max=… poll=… shift=… lost=…  câte cadre sau tururi s-au măsurat și cele mai mari valori
```

- **Ora** din față e a evenimentului (sfârșitul cadrului sau al turului), nu a scrierii. Clientul și serverul folosesc ceasul aceleiași mașini.
  Eroarea e de cel mult un cadru sau un tur, după prima secundă măsurată. `app_ms` se compară doar în același proces, de exemplu cu `COOP-PACE`.
- **Scrierea:** rândurile stau în memorie, cel mult 200, și pleacă odată cu următorul rând obișnuit. La server acela e `COOP-PACE`, la 5 s.
  La client e ieșirea din luptă sau, după o conexiune pierdută, următoarea conectare. **Dacă jocul se închide în timpul luptei, rândurile clientului se pierd.**
- **`kind=sum`** apare și când nu s-a întâmplat nimic. Fără el, măsurătoarea nu a mers și lipsa celorlalte rânduri nu înseamnă nimic.
- **Pragurile** (40 ms, 15 cm la 100 ms) sunt alese din calcul, nu din joc. `max` și `shift` din `kind=sum` arată dacă trebuie mutate.

**De ce nu se caută un salt într-un singur cadru.** `agent_get_position` (`1da145`) întoarce matricea obiectului desenat, iar `mbAgent::updatePosition`
(`140030ad4`–`b09`) adună decalajul la poziție. Corecția apare deci ca alunecare: un om pierde din decalaj cel mult de 3 ori valoarea lui pe secundă (constanta de la `58d3b8`).
Pragul de 15 cm la 100 ms prinde corecții de la aproximativ 0,5 m.

**Ce nu se vede din modul:**
- corecția însăși; se vede doar efectul ei. Și o lovitură, o ciocnire sau un obstacol pot da `kind=shift`, dacă viteza din motor nu le cuprinde (neverificat);
- o corecție mai mică sau una perpendiculară pe mers, fiindcă se compară lungimea drumului, nu direcția;
- unde s-a dus timpul într-un tur lung cu `poll` mic (motorul, alt declanșator, sistemul) și cadrele prezentate neregulat pe ecran de DXVK sau de compozitor.

**Costul:** la client, un apel Lua și câteva citiri pe cadru; la server, un apel pe tur. Niciun fișier deschis în plus. Costul nu e măsurat în joc.

## Cum se citește rezultatul

El-Petriko notează ora sacadării (sau secunda din filmare). Se caută rândurile la ±1 s. Întâi se verifică `kind=sum` în ambele fișiere.

| Cauza | O confirmă | O infirmă (cu `kind=sum` prezent) |
|---|---|---|
| 1. corecție fără oprirea serverului | la client `kind=shift`, fără `kind=frame` și fără `kind=tick` în secunda dinainte | niciun `kind=shift` la acea oră; doar pentru corecții de peste ~0,5 m pe direcția mersului |
| 2. tur lung pe server | la server `kind=tick`, urmat în cel mult ~1 s de `kind=shift` la client. `poll` aproape cât `ms`: SQLite; `poll` mic: altceva din tur | niciun `kind=tick` la acea oră |
| 3. cadru lung la client | la client `kind=frame` | niciun `kind=frame` la acea oră |

- `kind=shift` în aceeași clipă cu `kind=frame` nu dovedește o corecție: într-un cadru lung, drumul calculat din viteză e nesigur. Se citește ca o cauză 3.
- `kind=tick` cu `app_ms` imediat după cel dintr-un `COOP-PACE`: scrierea jurnalului e de vină.
- Niciun rând în afară de `kind=sum`: se coboară pragurile după `max` și `shift`; dacă și acestea sunt mici, urmează ritmul cadrelor pe ecran (1a din `l9-fluiditate.md`).

## Rămas

1. Un joc cu modulul nou și citirea rândurilor, cu tabelul de mai sus. Abia apoi se alege reparația.
2. La prima citire: dacă viteza din motor se potrivește cu drumul în mers obișnuit (`shift` mic în `kind=sum`) și dacă loviturile dau `kind=shift`.
3. Filmarea (secundele ~137–250) nu a fost cercetată: pragurile ies mai sigur din `kind=sum` decât dintr-o înregistrare care pierde o treime din cadre.
   `COOP-PACE` are trei intervale mai scurte cu un tur (16:53:21, 16:53:31, 16:54:01, adică secundele ~182, ~192, ~222): un loc de început, nu o dovadă.

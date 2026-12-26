# L9f: cadrele greoaie din luptă

Stare 2026-12-26: **pasul 1 e gata (codul modului și al motorului, plus jurnalele). Cauza nu e dovedită. Nimic nu e reparat, iar măsurătoarea nu e scrisă.**
Filmarea nu a fost cercetată aici. Oprit la limita de context a sesiunii.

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

## Rămas

1. **Filmarea**, secundele ~137–250: alunecări ale camerei fără oprirea desenului. Cadrele pierdute de înregistrare nu sunt dovadă.
   `COOP-PACE` are trei intervale mai scurte cu un tur (16:53:21, 16:53:31, 16:54:01, adică secundele ~182, ~192, ~222): un loc de început, nu o dovadă.
2. **Măsurătoarea.** Propunere, nescrisă:
   - client, la fiecare cadru al luptei: cadrele peste 40 ms și salturile de poziție ale jucătorului față de viteza lui (`agent_get_position`, `agent_get_speed`);
   - server, la fiecare tur: tururile peste 40 ms și, separat, cât a durat `script_coop_btl_ipc_poll`, cronometrat în jurul apelului din `module_coop_mission_templates.py`;
   - rândurile se țin în memorie, în `main.lua`, cu ora la milisecundă și un număr maxim, și se scriu la ieșirea din luptă. Scrise pe loc, ar putea produce ele sacadarea.
     Ieșirea prin pierderea conexiunii trebuie acoperită;
   - `coop_metric_write` acceptă doar forme de rând cunoscute; cea nouă trebuie adăugată. Atenție: `str_store_string` schimbă `_` în spațiu.
3. **De verificat înainte:** dacă `agent_get_position` întoarce poziția corectată sau pe cea desenată, cu decalaj. În primul caz corecția e un salt într-un cadru;
   în al doilea e întinsă pe mai multe cadre și pragul trebuie ales altfel.
4. Testul, compilarea modulului și `tests/run_all.sh --no-e2e`. Nu au fost rulate: s-a schimbat doar documentul acesta.

## Cum se citește rezultatul măsurătorii

| La ora sacadării | Înseamnă |
|---|---|
| salt de poziție la client, fără tur lung la server | cauza 1 |
| tur lung la server, apoi salt la client | cauza 2; dacă și citirea cozii a durat mult, SQLite e de vină |
| cadru lung la client, fără salt | cauza 3 |
| niciunul | toate trei infirmate; urmează ritmul cadrelor pe ecran (1a din `l9-fluiditate.md`) |

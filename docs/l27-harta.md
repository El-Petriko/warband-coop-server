# L27: harta, timpul și rețeaua

Ramura `l27-harta`. Jocul adevărat nu a fost pornit: nimic de mai jos nu e probat în joc.

## 1. Viteza: 3x în loc de 10x (reparat)
- O constantă: `coop_fast_times = 3` (`module_coop_constants.py`). Butonul arată `Paused` / `1x` / `3x`, acordul e ca înainte.
- Când **toți** cei de pe hartă se odihnesc sau sunt prizonieri, rămâne `coop_rest_times = 10` (cât era). Vanilla așteaptă la 5x (`rest_for_hours_interactive ..., 5`).
- Dacă unul se odihnește și celălalt stă sau merge, butonul celuilalt e vizibil și lumea merge cel mult la 3x.
- Prizonierul pe hartă nu are butonul ascuns; când toți sunt așa, butonul arată `10x`.
- Peticul de motor (`tools/map_button.py`, `tools/world_pause.py`, `files.go`) nu conține valoarea: nu s-a schimbat.
- Textele `coop_tm_*` sunt scrise de mână în `module_files/languages/*` (nu sunt în `tools/languages/texts.json`): o regenerare le-ar pierde. Problemă veche.

**De probat:** cele 10 puncte din `docs/l17-timp.md`, cu 3x.

## 40 și 50. Grupul nu se vede pe hartă până nu e mișcat (nereparat)
- Serverul nu lasă grupul unui jucător conectat dezactivat: la intrare face `enable_party` pe server și pe client.
- Bănuială nedovedită: la ieșirea dintr-un loc (`party_detach`) sau din captivitate, clientul nu află până nu vine o poziție nouă. Cum trimite motorul atașarea se vede doar în clientul pe 64 de biți, pe care nu l-am dezasamblat.
- Adăugat jurnal pe client, `[COOP-LINK] stage=156`, la fiecare schimbare: 1 = grup normal, 2 = dezactivat la client, 3 = atașat de un loc la client.

**De probat:** odihnă în oraș și ieșire, răscumpărare, reluare din așteptare; dacă grupul lipsește, ultima linie `stage=156`. La 2 sau 3 reparația e pe client (`enable_party` sau `party_detach` pe grupul propriu); la 1 cauza e în desenare.

## 42. Fișa „Player” apare singură (nereparat)
- Modulul deschide o fișă pe hartă în două locuri: după crearea personajului (o dată, fereastra motorului, care arată `trp_player`) și la butonul de personaj. Niciuna nu ține de atingerea celuilalt grup.
- Cazul „de la pornire” se potrivește cu prima; cel de la atingere nu se explică din cod.
- Adăugat jurnal `[COOP-LINK] stage=157`: 1 = fișa de după creare, 2 = fișa modulului. Dacă fereastra apare fără linie, e a motorului.

## 44. Numele coechipierului roșu la jucătorul 2 (reparat)
- Harta scrie numele în culoarea facțiunii; `fac_coop_kingdom_1` era roșu (`0xFF5544`), a doua albastră. Nu era dușmănie.
- Prima e acum verde (`module_factions.py`). Un regat întemeiat își ia în continuare culoarea de la stindard.

**De probat:** jucătorul 2 vede numele jucătorului 1 verde.

## Procesorul (adăugat, neîncercat pe client real)
- `launcher/calm.c` (din lumile de probă) adoarme firul care întreabă ceasul în buclă. Lansatorul îl compilează o dată cu `gcc` și îl încarcă doar în client (`LD_PRELOAD`). Fără `gcc`, jocul pornește ca înainte, fără mesaj.
- Oprire: Setări, „Procesor mai liber” (`[client] calm = nu`). Pornit implicit.
- Risc: orice fir care întreabă des ceasul doarme 1 ms; se poate vedea ca mers sacadat sau mai puține cadre.

**De probat:** procesorul cu și fără, mersul pe hartă și o luptă, cu MangoHud.

## 5. Datele în bucăți și harta doar unde s-a schimbat (Warband Together v64, v65): lăsate
- v64 schimbă ordinea intrării (HELLO, grup, personaj, hartă, quest-uri), pe drumul comun cu reparațiile noastre de intrare și întoarcere din luptă. Un defect acolo blochează intrarea: prea riscant înaintea probei în doi.
- v65 cere memorie nouă pe jucător (un slot pentru fiecare loc) ca să trimită doar diferențele. La noi harta întreagă pleacă doar la intrare și când un loc își schimbă stăpânul, nu periodic; câștigul e mic cu doi jucători.
- De reluat dacă în probă prietenul sacadează la intrare sau la cucerirea unui loc.
- v63 (politica trimisă rând cu rând) nu l-am verificat separat.

## Teste
Modulul compilează. Vezi mesajul final pentru suita în memorie; simulatorul și jocul nu au rulat.

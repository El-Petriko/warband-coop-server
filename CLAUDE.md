# Warband coop: reguli pentru agent

Mod de campanie coop pentru 2 jucători, peste Mount & Blade: Warband (motorul WSE2, Linux + Proton).
Ținta: tot conținutul original, jucabil în doi, fluid și fără buguri. **La alegere: ca în vanilla.**

La început citești `STATE.md` (starea la zi). Restul doar la nevoie: `docs/teste.md`, `docs/roadmap-1.0.md`, `docs/stare-si-drum-1.0.md`, `mod/docs/PROTOCOL.md`.
Fișierele `docs/l<N>-*.md` sunt note istorice: verifică în cod înainte să te bazezi pe ele.

## Comenzi
- Mediul, o dată: `docs/mediu-de-lucru.md`
- Teste fără joc (build, suita, simulatorul): `tools/verifica.sh memorie`
- Proba cu jocul adevărat, ascuns, cu doi clienți: `tools/verifica.sh joc` (cere Steam pornit)
- Orice alt build sau test greu: `tools/heavy.sh <comanda>`; unul singur odată pe calculator
- Pachetul: `tools/package.py build`, din ultimul commit

## Cum lucrezi
- **Întâi cauza dovedită, apoi reparația**, cu un test care pică înainte. Nu slăbi și nu șterge teste.
- Repari la cauza comună, cu schimbarea cea mai mică, nu în fiecare loc unde se vede simptomul.
- Aceeași cauză pică de două ori: schimbi abordarea. A treia oară te oprești și scrii ce ai încercat.
- Testele care trec nu dovedesc jocul. Spui mereu ce a trecut doar în memorie, ce în simulator, ce în jocul adevărat și ce e neîncercat.
- Munca mare o împarți la subagenți cu brief clar: obiectiv, fișiere permise, cum se verifică. Doi agenți nu scriu în aceleași fișiere; fiecare are copia lui (`git worktree`). `module_coop_scripts.py` se schimbă pe rând.
- Imaginile și jurnalele lungi le citește un subagent. În probele cu jocul: locuri fixe la click și jurnale la verificare; citirea automată a ecranului greșește des.
- La final actualizezi `STATE.md`: rescris, scurt, doar ce e adevărat acum.

## Întrebi omul înainte de
- unirea în `main`, push, pachet publicat, instalare peste jocul lui, oprirea unei lumi pornite
- reguli noi de joc, schimbări la lovituri sau damage
- orice ștergere de salvări sau de fișiere pe care nu le-ai făcut tu

## Nu faci
- Nu citești, nu copiezi și nu tipărești cheia serială. Dacă apare ecranul ei, oprești testul și nu păstrezi captura.
- Nu atingi instalarea din Steam și nici salvările din `~/Games/warband-coop`.
- Nu rulezi teste cât joacă omul și nu pornești tu Steam.
- Fără `sudo`, `git reset --hard`, `git stash` sau force-push fără cerere explicită.
- Nu pui în repo căi cu numele utilizatorului, e-mailuri, adrese de rețea, jurnale întregi, fișiere din joc.

## Stil
- Commituri convenționale, engleză, la trecut, prima linie sub 72 de caractere, o schimbare logică fiecare, fără `Co-Authored-By`, fără numele modelului.
- Codul și comentariile în engleză, scurte. Documentele și textele lansatorului în română.
- Textele din joc: ca în vanilla, fără etichete tehnice; traducerile în `mod/tools/languages/texts.json`.

## Capcane
- Codul din `mod/module_system` e Python 2, rulat prin `launcher/py2run.py`.
- Jurnalele serverului au cuvinte turcești din codul original: `SAVAS` luptă, `KATILDI` a intrat, `AYRILDI` a ieșit, `IZ-ZAMAN` timpul hărții, `IZ-KILIT` protecție, `IZ-TUS` taste, `TEST TRUPA` trupa.
- Jurnalul scrie spațiu unde textul din cod are `_`.
- Slotul `slot_party_coop_captive`: 0 liber, 1 eliberat dar încă în meniu, N+1 ținut de partida N.
- Starea 5 a mesajului 251 (prada nu a încăput) se păstrează în orice meniu nou, altfel prada se pierde.
- Unele schimbări peste codul original se potrivesc după poziție sau text: după o schimbare în `module_*.py` original, verifică dacă încă se aplică.

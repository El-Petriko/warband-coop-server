# Cum contribui

Se lucrează cu Claude Code sau fără. Regulile sunt aceleași; varianta pentru agent e în [CLAUDE.md](CLAUDE.md), pe care Claude Code o citește singur.

## Prima zi
1. Pregătește calculatorul: [docs/mediu-de-lucru.md](docs/mediu-de-lucru.md). Jocul e cel din Steam-ul tău, cu cheia ta.
2. Rulează testele fără joc, înainte să schimbi ceva. Dacă pică la tine și sunt verzi la noi, asta e prima ta contribuție utilă.
3. Citește [STATE.md](STATE.md), apoi alege ceva din „De făcut acum”.
4. Scrie într-un issue ce iei, ca să nu lucrăm amândoi la același lucru.

## Drumul unei schimbări
1. Ramură nouă din ramura de bază scrisă în `STATE.md`: `<numele tău>/<subiect>`, de exemplu `ana/turneu-doi`.
2. **Întâi cauza dovedită, apoi reparația.** Scrii un test care pică, apoi repari până trece. Nu slăbești și nu ștergi un test ca să treacă.
3. Rulezi testele atinse; înainte de pull request, toate testele fără joc.
4. Pull request spre ramura de bază, cu: ce se schimbă pentru jucător, cum ai verificat, ce n-ai încercat. Celălalt se uită pe el înainte de unire.
5. Actualizezi `STATE.md` dacă s-a schimbat starea, și documentul temei din `docs/`.

**Mesaje de commit:** convenționale, în engleză, la trecut, prima linie sub 72 de caractere, o schimbare logică fiecare: `fix: Fixed the prisoner count after a battle`.
Tipuri: `feat`, `fix`, `test`, `docs`, `refactor`, `chore`. Fără trailere `Co-Authored-By` pentru unelte.

## Ce discutăm înainte
- reguli noi de joc, adică orice nu e „ca în original”
- schimbări la lovituri și la damage
- petele de motor (`mod/golauncher/files.go`)
- ce schimbă mesajele dintre joc și server: ambii jucători trebuie să aibă aceeași versiune
- unirea în `main`, un pachet nou, orice publicare

## Ce nu intră niciodată în repo
- cheia serială, profilul de joc sau folderul `pfx-client`
- fișiere din joc, WSE2, DirectX sau alte programe
- salvări, jurnale întregi, capturi cu date personale, adrese ZeroTier, căi cu numele tău de utilizator (scrie `~/`)

`tools/package.py` verifică o parte din ele la pachet, dar nu ține loc de atenție.

## Cum raportezi o problemă
Versiunea din titlul meniului, ora, ce ai făcut, ce s-a întâmplat, ce te așteptai. Din oră se găsește locul în jurnal; unde sunt jurnalele scrie în `docs/mediu-de-lucru.md`.

## Licența contribuțiilor
Ce trimiți intră sub CC BY-NC-SA 4.0, la fel ca restul ([LICENSE](LICENSE)). Rămâi autorul părții tale.

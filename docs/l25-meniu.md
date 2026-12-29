# L25: meniul refăcut, în română și engleză

Cererea lui El-Petriko (2026-12-29): meniul în engleză și română, aspect refăcut cu totul și nimic în afara lui, nici jurnale, nici mesaje.
Din două machete a ales varianta B, „Harta”: lista în stânga, lumea și detaliile în dreapta. Ce face fiecare acțiune a rămas ca în `docs/l15-meniu.md`.

## Fișierele
- `launcher/ui.py`: ferestrele (listă, mesaj și confirmare, câmp de scris, progres, text lung) și culorile.
- `launcher/menu.py`: ecranele și ce fac ele.
- `launcher/texts.py`: limba și `tr()`; `launcher/english.py`: traducerile, cu textul românesc drept cheie.
- `launcher/guide.en.md`: ghidul în engleză. Stă în `launcher/` ca să intre în pachet fără schimbări la `tools/package.py`. **Când se schimbă `docs/ghid.md`, se schimbă și el.**

## Decizii
- **Totul rămâne în meniu.** Curses se deschide o dată, la pornire, și se închide la ieșire. Cât e deschis, `print()` din `coop` ajunge în fereastra de progres,
  stderr nu ajunge nicăieri, iar programele pornite au ieșirile lor. Bara se citește din rândurile lui `progress()`, aceleași ca în `host.log`.
- **Ce durează rulează în alt fir** (`ui.work`), iar ecranul arată etapa, bara, timpul și ultimele mesaje. Esc lasă pornirea lumii în fundal; la restul nu se oferă oprirea.
- **Ctrl+C e o tastă obișnuită** (înapoi). Înainte putea întrerupe o copiere la jumătate.
- **O problemă neprevăzută** se arată în meniu, cu detaliile în `logs/menu.log` (se vede la „Jurnale și ajutor”). La ieșire sau la SIGTERM terminalul rămâne curat.
- **Limba:** la prima pornire a meniului se ia din sistem (română sau, pentru orice altceva, engleză) și se scrie în `~/.config/warband-coop.ini`, `[menu] language`.
  Se schimbă pe loc din primul ecran. Lumea pornită o recitește, deci și notificările se schimbă.
- **Comenzile din terminal** (`coop host`, `coop stop`...) vorbesc limba aleasă în meniu; fără una aleasă rămân în română, ca probele care caută „Totul e pornit” să meargă.
  `instaleaza` ia limba aleasă sau pe cea a sistemului. Numele comenzilor și valorile lor (`--fallen privesc`, `vsync = nu`) nu se traduc.
- **Numele de pe disc nu se traduc:** „Lumea principală” rămâne folderul ei, dar pe ecran apare „Main world”. Punctele de revenire automate primesc numele în limba de atunci.
- **Culorile** au contrast pe fundal închis și deschis. Fără culori (`NO_COLOR` sau un terminal simplu) rămân semnele `›`, `●`, `○`, `✓`, `✗` și rândul inversat.
- **Terminal mic:** sub 70 de coloane, panoul din dreapta trece sub listă; sub 24x7 apare doar „Mărește fereastra.”.
- Ștergerea unei lumi care nu e cea aleasă cere acum confirmare. Un nume greșit se spune în câmpul de scris, fără să se piardă textul.

## Cum se încearcă fără joc
`python3 tests/try_menu.py` (sau cu `ro` / `en`): meniul adevărat, pe un calculator fals din `~/Games/coop-t-l25-meniu`, cu lumi, salvări, un prieten și servere false.

## Cum adaugi un text
Îl scrii în română, `tr("... {nume}", nume=...)`, fără f-string, și pui traducerea în `english.py`. `tests/test_menu.py` pică dacă lipsește, dacă diferă câmpurile sau dacă un text cu diacritice ocolește `tr()`.

## Limite
- Jurnalele se văd cum au fost scrise: rândurile vechi rămân în limba de atunci, iar serverul are cuvinte turcești. Se arată ultimul megaoctet.
- Numele regatelor și ale locurilor vin din joc, în limba lui.
- Încercat doar cu serverele false. **Neîncercat cu jocul adevărat**, pe altă distribuție sau în consola fără mediu grafic.

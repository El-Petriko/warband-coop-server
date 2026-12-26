# L10: harta lumii, punct de pornire

Scris 2026-12-26, după primele patru jocuri ale lui El-Petriko cu pachetele de azi. Instalat acum: `5b975476`.
Cererea lui: întâi harta lumii pusă la punct (mersul, întâlnirile dintre grupuri, trecerea timpului). Restul se încearcă mai târziu, împreună.

## Ce vede El-Petriko

1. Mersul pe hartă are microlag, și cu VSync pornit.
2. Interacțiunile cu alte grupuri sunt greoaie. Nu a spus încă exact ce: ajunsul din urmă, clicul, apariția dialogului sau despărțirea.
3. Trecerea timpului se sacadează uneori.

## Ce știm

### Mersul
- Serverul trimite poziția de cel mult 30 de ori pe secundă, iar clientul o desenează brut, fără netezire (cod citat în `l9a-harta.md`).
- VSync merge: `d3d9.presentInterval = 1` și `FIFO` în `client.log`. În filmarea a doua camera curge uniform, dar rămân salturi la 19–23 Hz. Legătura cu pozițiile e indirectă.
- Din modul nu se poate netezi: `party_set_position` șterge destinația de mers, iar grupul ar aluneca în poza de stat pe loc.
- Varianta rămasă: netezirea desenului în executabilul clientului. Locul, formula, spațiul liber și riscurile sunt în `l9a-harta.md`, „Ce ar cere varianta din executabil”.
  Ordinea: cod probat izolat (fără joc), apoi o probă în joc. O greșeală închide jocul la deschiderea hărții. Copia din Steam nu se atinge.

### Trecerea timpului
- Fiecare client își numără singur timpul. Serverul îi trimite ora o dată pe secundă, iar clientul **sare** la ea dacă diferă cu cel puțin `coop_clock_slack` = 5000,
  adică trei minute de campanie, ~0,2 s reale (`module_coop_v49.py:537-561`, `module_coop_constants.py:1520`).
- Serverul se oprește 159–234 ms la fiecare salvare. Salvările vin la ~5 minute și la intrarea în scenă, la întoarcere și la ieșirea din joc.
- **Ipoteză, nemăsurată:** o pauză de salvare lasă clientul înainte cu ~0,2 s, iar potrivirea trage ceasul înapoi dintr-odată. De măsurat: cât de des sare ceasul, cu cât, și dacă
  salturile cad după salvări. Nu știm nici dacă El-Petriko vede ceasul, lumina, grupurile sau toate.
- În afara salvărilor, turul serverului de campanie e scurt: cel mult 6 ms în rezumatele `IZ-OZET` citite.

### Întâlnirile dintre grupuri
- Reparat în `main`, neconfirmat în joc: în cele 45 s de după prizonierat se deschide întâlnirea cu grupul pe care jucătorul a dat clic (`cf_coop_may_meet`, `l9e-reparatii.md`).
- La o întâlnire anulată, serverul desparte grupurile, deci ținta pleacă mai departe (`coop_party_encounter`, `module_coop_scripts.py:1656`).
- Pauze care pot opri o întâlnire: 3 s după o discuție, 15 s după o luptă, 45 s după prizonierat (`module_coop_constants.py:549`, `:759`, `:807`).
- La o anulare, jurnalul nu spune care condiție a oprit-o. Fără asta, „greoi” nu se poate explica din jurnale. Primul pas: motivul, scris în jurnal.
- La 17:30:07 întâlnirea cu dezertorii s-a deschis la primul contact din acel joc (contorul de anulări a rămas 13).
- Nemăsurat: timpul de la contact până la dialogul de pe ecran și poziția grupurilor văzută de client față de cea de pe server.

## Pus deoparte, nu se pierde

- **Lupta, cadrele greoaie:** prima măsurătoare, 2026-12-26, 17:30–17:31. Clientul nu a avut cadre lungi (cel mult 25 ms). Serverul de luptă nu a avut tururi peste 40 ms
  în timpul luptei, doar unul de 350 ms la început, la 17:30:17. În schimb, la 17:31:11 jucătorul, cu viteza 0, a fost tras ~1,5 s, cu pași în scădere, ultimii 12 de la 48 la 15 cm pe 100 ms
  (maximul din luptă: 64 cm). Seamănă cu o corecție de poziție de la server. E o singură luptă și nu știm dacă atunci a simțit sacadarea. Detalii: `l9f-lupta.md`.
- **Arena încărcată din timp:** reparată, neîncercată în joc. Lupta de la 17:30 s-a pregătit în 3222 ms, cu scena cerută din timp la 7 s înainte de finalul pregătirii.
- **NPC-urile** nu sunt încetinite. **Meniul de servere** rămâne: nu se ascunde ieftin (`l9b-scene.md`).
- **Memoria clientului** crește cu ~50 MB la fiecare luptă; cauza nu e căutată.
- **De încercat de El-Petriko mai târziu:** turnir cu ~10 s în pagina lui înainte de intrare, clic pe un grup imediat după prizonierat, mouse-ul în luptă cu VSync.
  VSync se oprește din `~/.config/warband-coop.ini`, secțiunea `[client]`, `vsync = nu`.

## Unelte și locuri

- Filmările: `~/Videos/Screencasts/Screencast_20261226_165019.webm` (harta la secundele 0–14 și 259–309) și `Screencast_20261226_170257.webm` (harta; primele ~52 s sunt din prizonierat).
  Pierd cam o treime din cadre, la intervale regulate de 17 și 33 ms: se compară deplasarea cu timpul dintre cadre, nu cadrele între ele.
- Jurnale: `~/Games/warband-coop/logs/`, `~/Games/warband-coop/game/Logs/`, `~/Games/warband-coop/game/WSE/CoopCampaign/`, iar ale clientului în
  `~/Games/warband-coop/pfx-client/drive_c/users/steamuser/Documents/Mount&Blade Warband WSE2/WSE/CoopCampaign/`.
  Jurnalul serverului de campanie se păstrează la repornire; `coop_battle_*.log` se suprascriu.
- Copii git libere, la zi cu `main` până la `5b97547` sau mai vechi: `~/Projects/warband-coop-wt/l9-harta`, `l9-scene`.
- Reinstalare: `tools/package.py build`, dezarhivat într-un folder gol, `./instaleaza`. Refuză dacă jocul e pornit. Lumea, personajul și cheia rămân.

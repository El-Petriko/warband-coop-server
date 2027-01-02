# Ghid: campania coop de Warband, în doi

Jucați amândoi aceeași campanie de Mount & Blade: Warband, fiecare cu personajul și trupa lui, pe aceeași hartă. Vă bateți împreună, iar lumea se salvează.

Unul dintre voi este **gazda**: lumea stă și merge pe calculatorul lui. Celălalt este **prietenul**, care intră în lumea gazdei. Prietenul poate juca doar
cât timp gazda ține jocul pornit.

| Pas | Gazda | Prietenul |
|---|---|---|
| 1. Pregătirea calculatorului | da | da |
| 2. Instalarea | da | da |
| 3. ZeroTier | creează rețeaua | intră în ea |
| 4. Firewall | da | nu |
| 5. Prima pornire: cheia și numele | da | da |
| 6. Jocul | `coop host` | `coop join <adresă>` |

Comenzile se scriu în aplicația numită Terminal (sau Konsole). Le copiezi pe rând și apeși Enter.

## 1. Pregătirea calculatorului (amândoi)

Ai nevoie de:

- **Linux** și **Steam** instalat normal, din sistem. Varianta Flatpak a Steam nu a fost încercată.
- **Mount & Blade: Warband** cumpărat și instalat pe **contul tău** de Steam; fiecare joacă cu contul lui.
- **Proton Experimental**: în Steam, la Bibliotecă, caută `Proton Experimental` și apasă Instalează.
- Programele `python3` (3.11 sau mai nou) și `cabextract`. Gazda mai are nevoie de `gamescope`.
- Aproximativ **5 GB** liberi: se face o copie separată a jocului. Jocul tău din Steam și salvările lui nu sunt atinse.

Pe Arch, CachyOS sau Manjaro, programele se instalează așa (`gamescope` îl poate scoate prietenul din listă):

```bash
sudo pacman -S --needed python cabextract gamescope
```

Pe Ubuntu sau Debian:

```bash
sudo apt install python3 cabextract gamescope
```

## 2. Instalarea (amândoi, din același pachet)

Gazda îi dă prietenului fișierul `warband-coop-<versiune>.tar.gz`. Trebuie să aveți **exact aceeași versiune**.

1. Dezarhivează fișierul în Descărcări (click dreapta, Extrage aici). Apare folderul `warband-coop`.
2. Deschide Terminalul în acel folder și scrie:

   ```bash
   ./instaleaza
   ```

Scriptul descarcă aproximativ 175 MB, de la sursele oficiale: WSE2 (motorul modificat al jocului) de pe GitHub și bibliotecile DirectX de la Microsoft.
La final scrie ce mai lipsește, dacă lipsește ceva. Totul ajunge în folderul `Games/warband-coop` din folderul tău personal.

Pentru alt loc, scrie un folder gol: `./instaleaza /cale/folder`. Atunci înlocuiește `~/Games/warband-coop` cu el în comenzile de mai jos.
Când primești o versiune nouă a pachetului, oprești întâi jocul (`coop stop`) și faci aceiași pași: programul se schimbă, iar lumea, personajul și cheia rămân.

## 3. ZeroTier: o rețea doar a voastră

ZeroTier vă leagă calculatoarele ca și cum ar fi în aceeași casă, fără setări la router.

**Gazda, o singură dată:**

1. Instalează ZeroTier (`zerotier-one`, vezi https://www.zerotier.com/download/) și pornește-l:

   ```bash
   sudo systemctl enable --now zerotier-one
   ```

2. Fă un cont pe https://my.zerotier.com și creează o rețea. Las-o **privată** (Private). Ea are un cod de 16 caractere, Network ID.
3. Trimite-i prietenului codul rețelei.

**Amândoi**, cu codul rețelei în loc de `CODUL_REȚELEI`:

```bash
sudo zerotier-cli join CODUL_REȚELEI
```

**Gazda** aprobă apoi ambele calculatoare pe pagina rețelei (bifa Auth de la Members). Verifică la fiecare:

```bash
sudo zerotier-cli listnetworks
```

Trebuie să scrie `OK`, iar la capătul rândului apare adresa ta, de exemplu `10.147.17.5/24`. **Adresa gazdei** (fără `/24`) îi trebuie prietenului.
Pe același rând, numele care începe cu `zt` este interfața ZeroTier; gazda are nevoie de el la pasul următor.

## 4. Firewall (doar gazda)

Dacă ai firewallul `ufw` pornit, el oprește prietenul la intrare. Deschide doar porturile jocului și doar pentru rețeaua ZeroTier. Rulează tu comanda, cu
numele interfeței tale în loc de `ztXXXXXXXX`:

```bash
sudo ufw allow in on ztXXXXXXXX to any port 7240:7263 proto udp comment 'warband coop'
```

Restul internetului rămâne blocat. Când nu mai jucați, regula se scoate cu:

```bash
sudo ufw delete allow in on ztXXXXXXXX to any port 7240:7263 proto udp
```

Dacă `sudo ufw status` scrie `inactive`, nu ai nimic de făcut. Cu alt firewall, deschide UDP 7240–7263 doar pe interfața ZeroTier.
Nu deschide porturi în router: nu e nevoie.

## 5. Prima pornire: cheia și numele (fiecare pe calculatorul lui)

**Cheia serială.** Copia de joc e nouă, deci te poate întreba o dată de cheia serială. Folosește **cheia ta**: în Steam, la Bibliotecă, click dreapta pe
Warband, Gestionează, Chei CD. Scrie-o în fereastra jocului. Ea rămâne doar pe calculatorul tău.

- Cheia e personală: nu îi trimite prietenului cheia ta și nu o cere pe a lui.
- Nu trimite nimănui folderul `~/Games/warband-coop/pfx-client`: acolo stă cheia.

**Numele de profil.** Jocul ține un profil de jucător, cu un nume. **Numele voastre trebuie să fie diferite.** Dacă sunt la fel, al doilea primește mesajul
`Your profile name is used by another player.` și nu intră. Stabiliți dinainte cine ce nume își pune. Dacă ați ajuns la mesajul acesta, unul dintre voi
iese în meniul principal, își face un profil cu alt nume și intră din nou.

**Dacă după crearea profilului rămâi în meniul cu Host Game și Join Game**, nu alege nimic: ieși din joc, scrie `~/Games/warband-coop/coop stop`, apoi pornește
din nou cu aceeași comandă. A doua oară intră singur în lume.

Numele profilului nu este numele personajului: pe acela îl alegi când îți creezi personajul.

## 6. Jocul

**Cel mai simplu, amândoi:** meniul.

```bash
warband-coop
```

Dacă terminalul nu găsește comanda, scrie `~/.local/bin/warband-coop`.

Alegi cu săgețile și Enter sau cu cifra; `q` sau Esc te duce înapoi. În dreapta vezi lumea, cine e în joc și ce face rândul ales.
Tot ce se întâmplă apare în meniu: progresul, întrebările, erorile, jurnalele. Meniul pornește și Steam, dacă e nevoie.

La prima pornire meniul ia limba sistemului: română sau engleză. O schimbi oricând din primul ecran, la **Limba / Language**; rămâne ținută minte.

- **Joacă** pornește lumea și jocul tău (gazda). **Intră la un prieten** ține minte adresele. Adresa pe care i-o dai prietenului scrie în dreapta.
- Pornirea durează; cu Esc o lași să meargă în fundal. Meniul se poate închide: lumea merge mai departe în fundal. Se oprește din meniu, cu **Salvează și oprește**, sau cu `coop stop`.
- **Joc nou:** o campanie de la zero, cu numele ei. Cea de acum rămâne. Personajul ți-l faci în joc, la prima intrare.
- **Lumi și salvări:** toate campaniile, cu ziua din joc și personajele fiecăreia. Le poți redenumi, copia sau șterge. O lume ștearsă trece la
  **Lumi șterse**, de unde o aduci înapoi sau o ștergi definitiv. Singura lume nu se poate șterge.
  Tot aici se aduce un fișier .sav de la prieten.
- **Salvări mai vechi:** copiile automate ale lumii alese (ultimele 5 și ultima din fiecare zi jucată, 7 zile) și punctele de revenire cu nume, care rămân până le ștergi.
  Punctele se pot redenumi și șterge; copiile automate și salvările puse deoparte se pot șterge, mai puțin copia salvării de acum. Doar cu lumea oprită.
  Înainte de încărcare vezi ziua, personajele (nivel, faimă, bani, oameni, feude, regat, locul) și cu câte zile de joc te întorci.
  Salvările făcute înainte de versiunea cu detalii arată doar ziua.
- **Personaj nou** (doar gazda, cu jocul ei închis): în aceeași lume; cel de acum stă deoparte, cu tot ce are. **Schimbă personajul** te duce înapoi la unul vechi.
  Tot de acolo se schimbă și ale prietenului, cât el nu e în joc. Încap 16 personaje într-o lume.
  **Schimbă numele** primește litere fără diacritice, cifre și spații, cel mult 28; prietenul conectat vede numele nou pe loc.
  **Șterge personajul** e definitivă: face întâi un punct de revenire („înainte de ștergere ...”), apoi dispar nivelul, banii, lucrurile, oamenii,
  companionii (se întorc la taverne), misiunile și relațiile, iar feudele se întorc la regat. Nu merge cât e în joc, în luptă, în asediu sau rege.
- **Cine e în joc** (gazda, la unelte): jucătorii de pe hartă și întârzierea lor. O notificare apare când intră prietenul sau când cade serverul.
- **Regulile lumii:** damage, mărimea bătăliei, ce se întâmplă când cazi.
- **Setări:** limba jocului, fereastra, limita de cadre, vsync, MangoHud, regulile lumii, cât de des se salvează, notificările și oprirea lumii când nu mai e nimeni în joc.
- **Unelte și verificări:** verifică totul, testează conexiunea cu prietenul, fă pachetul pentru el, actualizează dintr-un pachet, pune meniul în lista de aplicații, jurnale, ghidul.
  Un text lung se derulează cu săgețile, PgUp și PgDn; `/` caută în el, `n` sare la următorul loc.

Când iese o versiune nouă: unul alege **Fă pachetul pentru prieten**, celălalt pune fișierul în Descărcări și alege **Actualizează dintr-un pachet**. Amândouă sunt la **Unelte și verificări**.

Mai jos sunt aceleași lucruri, prin comenzi. Porniți amândoi Steam și lăsați-l deschis.

**Gazda:**

```bash
~/Games/warband-coop/coop host
```

Prima dată durează câteva minute: se copiază jocul și se pregătește modulul. Când scrie „Totul e pornit”, prietenul poate intra. Lasă fereastra Terminalului deschisă.

**Prietenul**, cu adresa ZeroTier a gazdei în locul celei din exemplu:

```bash
~/Games/warband-coop/coop join 10.147.17.5
```

Și la prieten prima pornire durează câteva minute, cu aceleași pregătiri. Terminalul lui se eliberează după „Clientul a pornit”.

La prima intrare fiecare își creează personajul. Data viitoare îl găsește unde l-a lăsat.

- **Timpul pe hartă:** lumea merge cât călărești și stă cât stai pe loc sau ești într-un meniu. În doi, merge dacă oricare dintre voi călărește sau așteaptă.
  - **Space** oprește lumea pentru toți, iar încă un Space sau un clic de mers o pornește; poate apăsa oricine e pe hartă. Stând pe loc, Space lasă timpul să treacă.
  - **Butonul de peste dată** arată `Paused`, `1x` sau `3x`, iar deasupra lui scrie de ce. Un clic pe el face ce face Space; cu mouse-ul pe el vezi ce face fiecare.
  - **Ctrl, o apăsare scurtă:** ceri sau aprobi 3x; încă una retrage. Lumea merge de trei ori mai repede când au aprobat toți cei care călăresc sau așteaptă; cine doar stă nu contează. Cât cineva e în luptă, într-o scenă sau într-un meniu, lumea merge normal. Dacă vă odihniți toți („Wait here”), timpul trece singur de trei ori mai repede.
- **Regulile lumii** le alege gazda la pornire și rămân și data viitoare: `coop host --damage 50` (25, 50 sau 100), `--battle-size 300` (40–500), `--fallen privesc` (când cazi, privești lupta) sau `--fallen soldat` (continui ca unul dintre oamenii tăi, implicit).
  Cât lumea stă poți da clic unde vrei să mergi; pornești spre ultimul loc ales.
- **Discuțiile de pe hartă** se văd în fereastra originală. Dacă ceva nu arată bine, Ctrl+D pe hartă o aduce pe cea veche.
- **Questurile și politica** sunt ale fiecăruia: puteți lua amândoi același quest, sluji regi diferiți sau avea regatul vostru. Din orașul sau satul tău vezi rapoartele și prețurile („Show reports.”).
- **Arena:** maestrul arenei vă primește și la lupta liberă. Dacă i-o cereți amândoi în același oraș, intrați în aceeași luptă, fiecare pentru el.
- **Lupta** se deschide în aceeași fereastră, iar la final te întorci pe hartă. Nu închide jocul între ele.
- **A căzut prietenul din joc?** Închide fereastra rămasă, scrie `~/Games/warband-coop/coop stop`, apoi intră din nou cu `coop join`.
- **A căzut jocul gazdei?** Tot `coop stop`, apoi `coop host`. Asta salvează și oprește lumea pentru amândoi, deci și prietenul intră din nou după „Totul e pornit”.
- **A căzut serverul?** Lansatorul gazdei îl repornește singur din ultima salvare și deschide din nou jocul gazdei. Când scrie „Lumea merge din nou”,
  prietenul face `coop stop` și intră din nou.
- **Prietenul termină:** iese din meniul jocului, apoi `~/Games/warband-coop/coop stop`. „Nu rulează nimic” e un răspuns bun: jocul era deja închis.
- **Gazda termină:** tot `~/Games/warband-coop/coop stop`. Salvează lumea, apoi oprește serverele. Nu opri calculatorul înainte să scrie „Oprit.”

Lumea se salvează singură cam o dată la 5 minute, când niciun jucător nu merge pe hartă: din mers, o salvare s-ar vedea ca un salt. După 10 minute fără ocazie salvează oricum, iar `coop stop` salvează mereu pe loc. Ultimele 5 copii bune stau în `~/Games/warband-coop/backups`; ele pot acoperi doar
ultimele câteva minute.

## Dacă ceva nu merge

| Ce vezi | Ce faci |
|---|---|
| `Permission denied` la `./instaleaza` | scrie `python3 instaleaza` |
| `Lipsește cabextract` | instalează-l (pasul 1) și rulează din nou scriptul |
| `suma SHA-256 diferă` | fișierul descărcat nu e cel așteptat; rulează din nou, iar dacă se repetă, spune-i gazdei. Nu ocoli verificarea |
| `Nu găsesc jocul Warband` sau `Proton Experimental` | instalează-le din Steam. Dacă sunt pe alt disc, scrie calea în `~/.config/warband-coop.ini`, cum arată mesajul |
| `Steam nu este pornit` | pornește Steam și așteaptă să se încarce |
| `O sesiune pornită de lansator rulează deja` | `~/Games/warband-coop/coop stop`, apoi comanda din nou |
| `Porturi UDP deja folosite` (gazda) | alt program ține porturile, de obicei o altă copie a campaniei: oprește-o pe aceea |
| `Salvarea nu a fost confirmată` la `coop stop` | nimic nu s-a oprit; mai scrie o dată `coop stop`. Dacă se repetă: `coop stop --force`, care pierde ce s-a jucat după ultima salvare |
| Prietenul nu se conectează | 1. gazda a văzut „Totul e pornit”? 2. `ping` spre adresa gazdei merge? 3. `listnetworks` scrie `OK` la amândoi? 4. gazda a făcut pasul 4? |
| Intră pe hartă, dar nu și în luptă | la firewall e deschis doar 7240; trebuie tot intervalul 7240–7263 |
| Jocul desenează doar 60 de cadre pe secundă și vrei mai multe | așteaptă ecranul ca mișcarea să fie uniformă; în `~/.config/warband-coop.ini` scrie `vsync = nu` sub un rând `[client]` |
| `Your profile name is used by another player.` | aveți același nume de profil: pasul 5 |
| `Incorrect authorization key.` | serverul nu ți-a acceptat identitatea. Verifică adresa ZeroTier a gazdei și că fiecare folosește contul și cheia lui |
| Fereastra jocului se închide imediat | rulează din nou `./instaleaza` din pachet, apoi uită-te în `~/Games/warband-coop/logs/client.log` |

**Dezinstalare:** oprește jocul cu `coop stop`, apoi șterge folderul `~/Games/warband-coop` și fișierul `~/.config/warband-coop.ini`. Se pierd lumea și
personajele, deci copiază întâi folderul `backups` dacă vrei să le păstrezi. Jocul din Steam rămâne cum era.

## Ce e în pachet

Modulul este o versiune modificată a **Warband Together**, de **OmerF-CS** (https://github.com/OmerF-CS/Warband-Together), sub licența CC BY-NC-SA 4.0:
îl puteți da mai departe gratuit, cu numele autorului și sub aceeași licență. Detaliile sunt în `CITESTE.md` și `LICENTA`.
Jocul, WSE2 și bibliotecile DirectX nu sunt în pachet; fiecare le ia din sursa lor.

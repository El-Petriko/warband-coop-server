# L27: lupte și asedii (2027-01-02)

Ramura `l27-lupta`. Nimic nu a fost probat în joc. Trecut: build-ul modulului, suita din `test_coop_phase_ab.py` (583), `logic_battle`, `logic_ghosts`, `logic_village`, `logic_spoils`. Simulatorul nu a rulat. Mesaje noi în protocol: niciunul.

## Starea fiecărui punct

| Punct | Stare | Cauza |
|---|---|---|
| Lista lui El-Petriko, 1: grupul învins rămâne pe hartă | reparat | Serverul ștergea grupul doar când nu mai avea niciun om; răniții rămâneau. Acum, ca în vanilla, un grup învins fără oameni în stare de luptă dispare (răniții fuseseră deja oferiți ca prizonieri). |
| 3: luptă pierdută cu o fereastră deschisă | reparat (așteptare mai lungă) | Clientul se conectează abia după ce închide fereastra; serverul de luptă decidea lupta după 45 s. Acum așteaptă 5 minute. Un atac adevărat nu pornește cât e fereastra deschisă (`cf_coop_def_prey`); cazul vine din comanda de test sau dintr-o fereastră deschisă în aceeași clipă. |
| 47: asalt înțepenit la Uxkhal | plasă de siguranță, cauza nedovedită | Bănuială din cod: la 12 m (distanță în spațiu, fără înălțime) omul e socotit ajuns sus și rămâne pe seama motorului. **Plasa:** un atacator care stă pe loc 60 s sub zid, la mai puțin de 18 m de spărtură, e pus sus. În jurnal: `stuck below the wall`. |
| 7, 66: după retragere ajungi pe hartă | reparat | Cel care se întorcea era marcat „abia venit” și meniul de întâlnire era refuzat. |
| 7, 66: textul și opțiunile | schimbat ca în vanilla | Regula „de pe câmp nu mai scapi” (din Warband Together, v49) e scoasă: după retragere, „Leave” apare după regulile Native, iar mesajul de la Tab cere doar confirmarea. Dacă El-Petriko vrea regula înapoi: `git revert 3179b24`. Două teste care cereau regula veche au fost schimbate. |
| 37: fiecare moarte de două ori | alarmă falsă | Lansatorul pune `iMultiplayerKills=0`; lumile agenților aveau `2`. Instalarea lui El-Petriko are `0`. |
| 29: un ordin scrie 10 rânduri | nereparat | Rândurile le scrie motorul de multiplayer, câte unul pentru fiecare grupă („[Nume]: Infantry, hold this position!”). Nu am găsit o setare care să le oprească fără probă în joc. |
| 59: „Declaration of War” abia după captivitate | vanilla (din cod, neprobat) | Anunțul se pune în coadă la atac și se arată când jucătorul ajunge liber pe hartă; lupta începe înainte. |
| WT v54d: corpul pregătit după naștere | preluat | Dacă motorul face corpul mai târziu, viața, calitatea echipamentului, locul din afara zidurilor și bagajul se dau când apare. |
| WT v65: lupta comună din sat | preluat | Al doilea jucător intră în lupta primului; dacă bandiții au plecat, primește un mesaj, nu o luptă cu sătenii. |
| WT v65: ordinele retrimise cu aliați AI | nepreluat | La ei cauza nu e dovedită, ordinele noastre sunt altfel și agenții nu au văzut simptomul. |
| WT v57: lordul lipit de grupul jucătorului | preluat parțial | Grupurile lipite de un jucător sunt desprinse. Intrarea lordului ca ajutor în luptă (la ei) nu e preluată. |

## De probat în joc
1. Victorie asupra unui grup din care rămân doar răniți: dispare de pe hartă; prada și prizonierii apar ca înainte.
2. Tab, Tab într-o luptă de câmp pornită din meniul de întâlnire și una pornită de un atac: apare meniul, cu opțiunile din vanilla.
3. Asalt la Uxkhal: urcă sau apare `stuck below the wall`; dacă oamenii puși sus ajung într-un loc prost, plasa trebuie mutată.
4. Luptă pornită cu `test looters` cu fereastra Character deschisă: după închidere, intri în luptă.
5. Intrare în luptă rănit: viața de pe hartă e și în scenă.
6. În doi: haydutarii din sat, al doilea jucător intră în aceeași luptă.

## De știut
- La 3: dacă jucătorul iese din joc înainte să ajungă în luptă, grupurile din ea stau blocate până la 5 minute.

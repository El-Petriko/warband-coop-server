# L27, zona trupă și fereastra Party (2027-01-02)

## Stare pe numere

| Nr. | Stare | Cauza într-un rând |
|---|---|---|
| 2 „Disband” | reparat | Dacă harta lua fereastra drept închisă prea devreme, plasa de rezervă trimitea doar avansările. |
| 25 ordinea trupelor | reparat | Aceeași cauză ca 2. |
| 48 garnizoană, răniți | reparat | Serverul muta întâi sănătoșii; acum primește câți răniți arată fereastra. |
| v63 trupă goală | reparat | Lipsea paza la închiderea ferestrei. |
| v53 peste 63 de tipuri | reparat la trimitere | Restul rândurilor era socotit trimis. Lista primită de la server are tot cel mult 64 de tipuri. |
| v60 experiență peste 29.999 | reparat | `add_xp_to_troop` primea totul într-o bucată. |
| 10 lord peste Party | reparat probabil, nedovedit | Fereastra luată drept închisă spune serverului „închisă”, și lordul te poate aborda. Acum se așteaptă 1 s. |
| 16, 28, 19, 45, 12, 39, 69, Party ca prizonier | neînceput | Oprit la limita de context. |

Despre 2 și 25: că motorul mai desenează cadre de hartă după ce anunță fereastra e din comentariul vechi din cod, nu a fost văzut acum.
Rândurile `[COOP-PARTY]` erau filtrate de `main.lua` și nu ajungeau în jurnal; acum ajung, deci proba poate dovedi cauza.
Reparația datelor (2, 25) nu depinde de ipoteză: harta compară trupa la fiecare 250 ms.

## Protocol
Niciun număr nou. Mesajul 120: fiecare rând de soldați are încă un câmp, răniții (10 biți), și pot veni mai multe mesaje la o închidere.

## Verificat
Compilare: da. În memorie: `logic_spoils` (28), `logic_menus_two` (27), `logic_pause` (71), `DefenceTests` și `PartySweepTests` (47).
Suita întreagă, simulatorul și jocul adevărat: nerulate.

## De probat în joc
1. Party: Disband la un soldat și la un prizonier, mută o trupă, Done; după un minut pe hartă rămân așa.
2. Același lucru urmat de Cancel: nimic nu se schimbă.
3. Garnizoană: dă o trupă cu răniți; după Done răniții sunt unde i-a arătat fereastra.
4. Party deschisă lângă un lord care te urmărește: dialogul nu apare peste ea.
5. `coop_metrics_client.log`: rândurile `[COOP-PARTY] client window opened` / `closed`.

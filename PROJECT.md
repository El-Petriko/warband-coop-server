# Warband coop: proiectul și deciziile

Starea la zi e în `STATE.md`. Planul de la început și istoria: `jurnal/`.

## Ce facem
Campanie coop pentru Mount & Blade: Warband, pentru 2 jucători pe Linux. O singură fereastră pe jucător, lumea pe un server de campanie, legătura prin ZeroTier.

## Gata înseamnă
- toate testele fără joc trec, iar probele cu doi clienți trec de două ori la rând
- trei sesiuni la rând în doi oameni, de minimum 60 de minute și 3 lupte, fără căderi și fără salvări, obiecte sau oameni pierduți (prag propus)
- fiecare rând din tabelul din `docs/stare-si-drum-1.0.md` merge în joc sau e lăsat pe dinafară cu acordul lui El-Petriko

## Decizii care țin
- **Baza:** `OmerF-CS/Warband-Together` la `e5e7500` + WSE2 1.1.5.8 pe 64 de biți. Nu urmărim versiunile lor mai noi. `Night1099/WarbandTogether` nu are licență, deci nu luăm nimic din el.
- **La alegere, ca în vanilla.** O regulă pentru doi care nu există în original ia varianta cea mai apropiată; dacă schimbă jocul, se întreabă.
- **Timpul pe hartă:** lumea merge cât se mișcă sau așteaptă cineva; pauza e comună; o apăsare pe Ctrl aprobă sau retrage 10x, care pornește doar cu acordul tuturor celor care merg; butonul de pe hartă arată starea (`docs/l17-timp.md`).
- **Meniurile:** fiecare alege pentru el; condiția se verifică din nou la alegere (`docs/l17-meniuri.md`).
- **Serverul hotărăște**, jocul doar arată: prada, prizonierii, banii și oamenii se socotesc pe server.
- **Prada:** ce pui din rucsac în stânga ferestrei se pierde, ca în original.
- **După Beta:** nunta, curtarea, ospețele, pretendenții, solii, miniștrii, certurile companionilor.
- **Petele de motor** se aplică pe copia jocului, niciodată pe instalarea din Steam.
- **Testele în doi:** simulatorul întâi, jocul ascuns doar înainte de un pachet sau când se schimbă lupta, ferestrele ori rețeaua.

## Cine hotărăște
El-Petriko: direcția, regulile de joc, ce se simte bine, `main`, pachetele. Restul se rezolvă în pull request.

## Mod de lucru
Lucrul delegat al lui El-Petriko (sesiune principală și sesiuni-copil) și planul celor 8 puncte: `jurnal/2026-12-29-proiect-de-lucru.md`.

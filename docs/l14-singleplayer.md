# L14: restul mecanicilor din singleplayer, pentru doi jucători

Plan: `l14-plan-singleplayer.md` (aprobat de El-Petriko pe 2026-12-27). Testat fără joc; **neîncercat în joc**.

## Timpul pe hartă
**Înlocuit de `l17-timp.md`.** Regula veche:

Lumea merge cât călărești. Space din mers cere pauză; stând, Space o ia și o oprește. Ctrl ținut apăsat în mers = repede.
În doi, repede merge doar dacă țin Ctrl toți cei care călăresc sau așteaptă. Cine doar stă nu contează.

## Reparat
| Ce | Cum era |
|---|---|
| Regatele rămase fără pământ și lorzi cad (R1) | nu cădeau niciodată; pretendentul nu putea fi încoronat |
| Questurile celui de-al doilea jucător (R2, R3): cireadă, vite, bârlog, provocare, termene, pace, prizonier eliberat | se terminau, expirau sau se anulau doar la primul |
| Fata răpită (R8) | nu se putea termina |
| Scrisoarea falsă (`incriminate_loyal_commander`) | mesagerul nu putea fi trimis |
| Caravana escortată, spionul, șerbii fugiți, negustorul | partida lor se uita la următoarea discuție |
| Fieful dat unui lord al tău (R4) | regele putea doar să îl țină sau să îl dea jucătorului |
| Rapoarte de sat și oraș, prețuri (R6) | lipseau; în vanilla apar doar cu trișat, aici le vede stăpânul locului |
| Garnizoana ta (R5) | primea bani și experiență gratuite, iar prizonierii scăpau, ca la lorzii conduși de calculator |
| Clădire terminată cât ești plecat | nu aflai |
| Plata de mercenar la un rege condus de calculator | nu venea |
| Jurământul depus în dialog | mareșalul și bugetul nu îl vedeau |
| Regatul tău fără castel | lorzii plecau sigur; acum ca în vanilla. Afli când pleacă unul |
| Vasalul care întreabă de „regatul lui” | dialogul citea relațiile regatului propriu, adormit |
| Pretendentul cu doi susținători | al doilea îl scotea de pe tron |
| Lupta liberă din arenă (R7) | replica lipsea. Acum: 40 de adversari, premiile din vanilla; al doilea jucător poate intra în aceeași luptă |
| Cererea în căsătorie pentru un personaj femeie; poeziile fiecăruia | nu venea niciodată; poeziile erau comune |

## Decizii
- Același quest poate fi luat de amândoi, fiecare cu al lui.
- Prologul (R9) este sărit.

## Limite
- `retaliate_for_border_incident` nu se poate termina nici în vanilla.
- Un lord care schimbă tabăra, sau e învins cât are chirurgul tău, nu anulează questul celui de-al doilea jucător.
- Arenă: armele sunt cele ale arenei coop, experiența din lovituri nu ajunge în campanie, iar cine iese cu Tab înainte să cadă nu primește premiu.
- Doar citite în cod, fără test: captivitatea cap-coadă, misiunile companionilor, discuția în temniță, ministrul și solii.
- Neparcurse replică cu replică: primirea unui lord ca vasal, cererea de pace sau război.
- **Lume veche:** un regat deja golit cade în prima zi de joc.

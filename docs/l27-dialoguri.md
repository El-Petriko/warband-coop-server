# L27: dialogurile

Starea fiecărui bug din `buguri.md` pentru zona asta. Nimic nu a fost încercat în jocul adevărat.

| Nr. | Stare | Cauza | De probat în joc |
|---|---|---|---|
| 55, 53 | reparat | Pe hartă, serverul lipea bucățile la loc și trimitea replica într-un singur mesaj de rețea, tăiat la 299 de octeți (toate capturile se opresc acolo). | Guild Master „job”, „tasks” la rege ca vasal, menestrelul: textul întreg, cu recompensa. Și în română. |
| 56 | reparat | Sala aducea lordul care cere primire (`coop_lord_waits`), dar verificarea de la începutul vorbirii nu îl cunoștea. | Lordul anunțat în sală răspunde cu jurământul. |
| 9 | reparat, cauză probabilă | Aceeași verificare: cine e pus în sală și apoi pleacă cu grupul (timpul merge) rămâne în scenă, dar refuză vorba. | Regele în sală, după ce a trecut timp în scenă. |
| 58 | neconfirmat | Sala nu a fost căutată toată; lista sălii are cel mult 16 oameni. | Anunț de doi lorzi: ambii în sală. |
| 65 | reparat | După luptă jucătorul e „proaspăt pe hartă”, deci întâlnirea cu lordul învins era refuzată și el devenea direct prizonier. | Victorie asupra unui lord: „prizonier / liber”. |
| 5 | reparat | După ultima replică serverul trimitea închiderea ferestrei odată cu replica, care nu mai apuca să se vadă (valabil pentru orice replică finală pe hartă). | „Surrender!” la asediu: răspunsul se vede și fereastra se închide la clic. |
| 62 (și Ramun, călătorul) | vanilla | Motorul nu afișează o singură opțiune („click to continue”), iar modul îi scrie textul sub replică cu „- ” (`docs/l11d-dialog.md`). Neschimbat: vezi întrebarea. | |
| 30 | nereparat | Văzut o dată, în fereastra veche a arenei: cele 3 rânduri au rămas „...”. Din cod, opțiunile pleacă înaintea comenzii de afișare; cauza nu e găsită. | Prima vorbire cu maestrul arenei. |
| 60 | vanilla | „I ask again” apare când tutorele e deja marcat cu refuz; originalul îl marchează și singur, din meniul grădinii, fără cerere. Marcajul e comun ambilor jucători. | |
| 54 | neconfirmat | Condițiile sunt cele din original (reputație 30, relație ≥ 0, regat în război, o ofertă la 24 h, apoi 20% șansă în prima săptămână; femeile doar de la lorzii vicleni sau cumsecade). Nerulat în memorie. | „Any tasks?” la lorzii unui regat în război, personaj bărbat. |
| 52 | neconfirmat | Văzut după „Wait here” urmat de comanda de test `meet`, care deschide vorba peste așteptare; pe drumul normal nu se poate. | |

## Rămas
- Notițele de sub replică (`coop_mnu_note`) se taie la 360 de octeți într-un singur mesaj, deci de fapt la 299.

## Întrebare
- 62: la o singură replică posibilă, o lăsăm scrisă sub vorbele celuilalt („- Never mind.”) sau o ascundem, ca în original?

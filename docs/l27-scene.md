# L27: scene civile, arenă, turneu

| Nr. | Stare | Cauza | De probat în joc |
|---|---|---|---|
| 34 | reparat | Prima plimbare pe zi pleca din punctul 1 al scenei, care în fișierele `town_1_center` și `town_8_center` e în afara zidurilor. Acum pleacă din punctul 0. Calul rămâne. | Prima plimbare a zilei în Praven, Sargoth, Tulga: ești înăuntru. |
| 6 | reparat | Costumul de pelerin se dădea doar la lupta cu gărzile. Acum îl ai la orice vizită în oraș cât ești furișat, fără cal. | Furișează-te într-un oraș inamic și plimbă-te. |
| 36, Suno | reparat | Scena vizitei nu înlocuia niciodată flamura implicită (leul Swadiei). Acum arată flamura lordului locului, ca în vanilla. | Sala din Sargoth, Jelkala, Reyvadin, Suno cucerit. |
| 38 | reparat | Vizita nu scria blazonul jucătorului în fișierul scenei. | Scutul în oraș = cel din luptă. |
| 11 | reparat | Motorul deschidea meniul de ordine pe F1–F6 și în vizite. În vizite sunt oprite; în luptă revin. | `test feast`, F2 și F3; apoi o luptă: F1–F3 merg. |
| arbaletă la ospăț | reparat | Apăreai cu arma în mână. Acum o ai în teacă (`agent_set_wielded_item -1`). | Intră în sală cu arbaleta echipată. Scutul poate rămâne în mână. |
| 17 | reparat, neprobat | Relațiile dintre echipe erau puse doar pe server; fiecare joc le are pe ale lui. | Turneu: fără „has killed a teammate!”. |
| 18 | reparat, neprobat | Eticheta și conturul agentului privit sunt desenate de motor; se opresc cât e deschis un dialog (`show_object_details_overlay`). | Vorbește cu maestrul arenei. |
| arenă fără turneu | vanilla | Lupta fără pariu e cea din joc; pariul există doar la turneu. Lupta de 16 „fiecare pentru el” e o alegere a modului. | Nimic. |
| v56b | reparat (din Warband Together) | Echipa 2 sau 3 făcea din jucător spectator, fără om. | Arenă și turneu în doi: amândoi primesc om, în culoarea echipei. |
| 30 | nereparat | Cauza nu e găsită (vezi `docs/l27-dialoguri.md`). | Prima vorbire cu maestrul arenei. |
| 32 | nereparat | Mesajul apare când serverul de scenă nu poate fi publicat. O singură dată; probabil calculatorul încărcat. | Dacă se repetă, jurnalul serverului din acel minut. |
| 63 | alarmă falsă | `test feast` doar pornește ospățul în datele regatului; nu aduce lorzii în oraș. | Un ospăț pornit de joc. |

## Protocol
`coop_ev_btl_s2c_hud` are un număr în plus la coadă: flamura locului (`coop_bits_troop`, 0 = neschimbată). Fără mesaj nou.

## Testare
Modulul compilează. Testele în memorie trec. Nimic rulat în simulator sau în jocul adevărat.

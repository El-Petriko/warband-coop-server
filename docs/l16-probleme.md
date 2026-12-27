# L16: cele 12 probleme din partida de pe 27 decembrie

Stare 2026-12-27: cod și teste fără joc. Nimic încercat în joc. Regula: aproape identic cu vanilla, ajustat pentru coop.

## 5 și 12. Taste care nu mai răspund, mesaj întârziat
Cât lumea stătea, motorul clientului își continua ceasul, iar modulul îl dădea înapoi. Declanșatoarele care citesc tastele rulează doar când ceasul a trecut
de ultima lor rulare, deci tăceau până îl ajungea din urmă. Acum, cu lumea oprită, clientul nu mai adună timp (`tools/world_pause.py`), iar modulul nu mai dă ceasul înapoi.
În plus, chemarea la luptă și pornirea pe hartă scriau în același slot (`slot_player_coop_go_ms`); chemarea are acum `slot_player_coop_call_ms`.
Un test verifică să nu mai existe două constante pe același slot și două scripturi cu același nume.

## 4. „Quit without saving”
Butonul folosește acum ieșirea obișnuită a motorului (cea de la închiderea ferestrei), nu întoarcerea la lista de servere.

## 6. Jocul închis era văzut ca deschis
`start.exe` și `steam.exe` trăiesc după joc. Lansatorul urmărește acum procesul jocului: `docs/l15-meniu.md`.

## 8. Ordinele în luptă
Motorul dă ordinul oamenilor chiar în cadrul în care ajung tastele, dar modulul ținea minte ordinul vechi până venea mesajul lui și îi trimitea înapoi la atac.
Serverul ascultă acum ordinul motorului (`ti_on_order_issued`) și îl ține minte pe loc, doar pentru grupele pe care motorul le-a mutat.

## 10. Harta văzută înainte de luptă
În motor, numai fereastra hărții pornea conectarea, deci harta se deschidea și se desena între ecranul nostru și cel de încărcare.
Acum orice fereastră care se închide spre hartă, un meniu, o discuție sau o prezentare, cât timp e cerută o conectare, merge direct la încărcare (`tools/one_screen.py`, `on_window`).

## 11. Rămâi pe câmp după victorie
- Rezultatul se scrie și se salvează imediat. Fiecare învingător iese când vrea, cu un singur Tab; prada vine la ieșirea lui.
- Cel mult 180 s, cu un avertisment cu 30 s înainte. Deconectarea e la fel ca Tab. Cine a pierdut sau a fugit pleacă imediat.
- Cât e pe câmp, grupul lui nu e pe hartă, deci nu poate fi atacat. La fel pentru cine e deconectat cu totul.
- Serverul de luptă rămâne ocupat până iese ultimul: sunt patru, deci două lupte cu oameni rămași pe câmp nu încurcă pe nimeni.

## 9. Lovituri care trec prin inamic: doar măsurat
Numai serverul hotărăște dacă o lovitură atinge; clientul desenează oamenii unde erau cu puțin înainte. Nu s-a schimbat nimic în joc, doar se notează.

## Cum se citesc jurnalele
| Punct | Unde | Ce se caută |
|---|---|---|
| 5, 12 | jurnalul campaniei | `IZ-TUS` (tasta a ajuns), `IZ-ZAMAN: vechi->nou` (lumea a pornit sau a stat). O tastă apăsată fără `IZ-TUS` = clientul nu a trimis-o. |
| 8 | jurnalele luptei | `IZ-EMIR-MOTOR` (ordinul motorului) și `IZ-EMIR-ALINDI` (mesajul nostru), cu `savas_ms`: diferența e întârzierea de dinainte. |
| 9 | jurnalul luptei și `coop_metrics_*` al serverului și al clientului | `COOP-SWING`, câte un rând la începutul (`faza=1`) și la sfârșitul (`faza=2`) loviturii; pe server și `COOP-HIT`, la lovitura aplicată. |
| 11 | jurnalul luptei și al campaniei | `SAVAS_BITTI … sahada_kalan`, `CIKIS`, `TEMIZLIK`; pe hartă `IZ-YOK`. |

`COOP-SWING`: `cm` = distanța până la cel mai apropiat inamic, `lateral` și `inainte` = unde e față de privirea ta (cm), `lovit` = agentul atins + 1, 0 = nimeni.
Clientul nu știe `lovit`. `lovit` e scris de obicei înainte ca serverul să aplice lovitura, deci `lovit=0` nu înseamnă că nu a atins; pentru asta e
`COOP-HIT` (`ms= atacator= victima= damage=`), care se potrivește cu `COOP-SWING` după `agent` = `atacator` și `ms`. Rândurile aceleiași lovituri se potrivesc după ordine și `agent`; ceasurile `ms` sunt ale fiecărui proces.
- Aproape pe client, departe pe server: pozițiile diferă; abia atunci are rost un petic de ritm.
- Lovitură pe client fără pereche pe server: s-a pierdut tasta.
- Aproape și în față și pe server, `stare=0` și fără `COOP-HIT`: coliziunea motorului sau arma prea scurtă (se vede doar pe o filmare).

## 7. Prada, în fereastra originală
- „Claim loot into available backpack slots.” deschide fereastra de pradă din vanilla: tragi ce vrei, vezi ce nu încape, „Take all” e al motorului.
- Fiecare jucător își alege din partea lui. Ce pui tu în fereastră din raniță se aruncă (în `a3ea5ed` serverul refuza asta în primele 120 de secunde; reparat, vezi `docs/l17-meniuri.md`, secțiunea 3). Ce lași rămâne de luat până pleci din meniu.
- Serverul nu crede inventarul clientului: află doar ce a rămas și dă rândurile lipsă din fișierul de recompensă, o singură dată. Dacă jocul cade, prada rămâne de luat.
- „Look over the battlefield and choose.” e acum doar pentru oameni și prizonieri. Aurul vine ca înainte.
- Cu ranița plină, un obiect tras pe un loc gol de echipament ajunge acolo, dacă îl poți purta. Ce tot nu încape rămâne în pradă, iar jocul îți spune câte.

## 2. Personaj nou
- Ca la un joc nou din vanilla: atribute 4, plus ce dau răspunsurile, apoi 4 puncte de atribute, 4 de skill și 10 de arme de împărțit (din `mbGame::start`).
  Până acum motorul împărțea la întâmplare niște puncte pe trupa jucătorului.
- Fereastra de personaj se deschide singură, o dată, când ajungi pe hartă. Punctele neîmpărțite rămân și se pot pune mai târziu cu C. Personajele vechi nu primesc nimic.

| Punct | Unde | Ce se caută |
|---|---|---|
| 7 | jurnalul campaniei | `COOP-LOOT … op=0` (oferit) și `op=1 rows_offered/taken/left/no_room/rejected` (rezultatul: `left` = lăsate de tine, `no_room` = nu au încăput). |
| 2 | jurnalul campaniei | `COOP-CHAR points=a/s/p` la creare și la închiderea ferestrei. |

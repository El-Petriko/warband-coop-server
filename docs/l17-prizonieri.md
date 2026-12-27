# L17: fereastra de prizonieri și salvați

2026-12-27. Testat fără joc (`tests/logic_spoils.py`); **neîncercat în joc**.

## Cum e făcut

1. După o victorie, „Continue...” cere oferta (mesajul 117). Lanțul e în `l17-meniuri.md`.
2. Serverul trimite ce n-ai luat încă din recompensa ta, fără eroi.
3. Clientul pune rândurile în `p_temp_party` și deschide fereastra de schimb de oameni (cea de la garnizoană), cu titlul „Battlefield”. `$g_coop_gar_center = -1` o deosebește de garnizoană; limitele partidei sunt puse doar cât e deschisă.
4. La întoarcerea în meniu trimite doar ce a rămas în stânga. Serverul dă diferența. Ce ai pus în plus în stânga (oameni de-ai tăi) iese din partida ta.
5. Serverul răspunde cu mesajul 251: 7 = pasul e gata, urmează prada; 8 = nu s-a numărat (salvare) sau un om luat n-a avut loc, rămâi în meniu.

**Avansarea în fereastră.** Se trimite separat, ca la garnizoană, dar **înaintea** rezultatului, cât serverul îți are partida ca înainte de fereastră. Un om avansat și lăsat în stânga e întâi avansat, apoi scos; unul avansat și păstrat nu se numără ca luat.

Opțiunile vechi au dispărut din meniu. Pașii de mai jos cu numele vechi: acum e „Continue...”.

## Dovedit și presupus

Dovedit în joc pe 2026-12-28: fereastra se deschide peste meniul de după luptă în aceeași secundă; „Take” ia câte unul; la închidere te întorci în același meniu; a doua deschidere arată exact restul (6 oferiți, 1 luat, 5 rămași, apoi 1 luat, 4 rămași); prada se deschide după ea din același meniu.

Dovedit fără joc: restul trimis e cel din fereastră; fereastra nedeschisă nu trimite nimic; o partidă de lucru golită de altceva nu trimite nimic; a doua deschidere arată doar restul; avansare cu luare și cu lăsare în urmă. Testele garnizoanei trec după mutarea codului comun.

Presupus:
- motorul oprește la limite cu titlul și partida de lucru de acolo;
- motorul nu lasă să avansezi oamenii din stânga (salvații sosesc fără experiență).

## Proba din joc

1. Câștigă o luptă în care ai și prizonieri, și aliați salvați. Notează câți ai din fiecare în partidă.
2. Alege „Choose prisoners and rescued troops.”. Trebuie să se deschidă fereastra, cu prizonierii și salvații în stânga.
3. Ia un prizonier și un salvat, lasă restul, închide.
4. Trebuie să fii tot în meniu, iar în partidă (după „Return to the map.”) să ai exact un prizonier și un om în plus.
5. La altă luptă: deschide, ia o parte, închide, deschide iar. Trebuie să apară doar restul.
6. Ia tot: opțiunea dispare.
7. Dacă ai oameni gata de avansat, avansează unul în fereastră și ia și un salvat.

Ideea cade dacă fereastra nu se deschide, meniul dispare la închidere sau jurnalul arată alt rest decât cel lăsat.

## Jurnal

- Client, `coop_metrics_client.log`: `[COOP-SPOILS] client window asked`, `client window opened prisoners=N rescued=N`, `client window closed left_prisoners=N left_rescued=N` sau `client window closed, nothing sent`.
- Server: `[COOP] COOP-SPOILS player=N offered prisoners=N rescued=N` și `result offered=N/left=N/given=N/refused=N/removed=N`. După fiecare închidere apare încă un `offered` (întrebarea „câți au rămas”).

# Beta 1.6: lista cu 8 puncte din 29 decembrie 2026

Stare (ramura `l24-reparatii`): scris și testat fără joc; **nimic încercat în joc**.

## Regula de salvare (aprobată de El-Petriko, 2026-12-29)
O salvare ține lumea ~0,2 secunde; cine merge o vede ca un salt.
1. Se salvează doar când niciun jucător conectat nu e pe hartă: așezare, meniu, discuție, luptă, scenă, încărcare, odihnă, captivitate.
2. După 3 minute fără ocazie ajunge ca toți să stea pe hartă sau să fie pauză. După 10 minute se salvează oricum.
3. Pe loc: la `coop stop`, la „Salvează acum” din meniu, când ultimul jucător pleacă de pe hartă (și spre o luptă) și la prima salvare a unei lumi noi.
4. Lumea cere singură o salvare la 5 minute de timp real; cele 24 de ore de campanie nu mai contează. Între două salvări trece cel puțin un minut.
5. Rezultatul unei lupte sau al unei scene nu mai forțează salvarea. Serverul ei rămâne ocupat până atunci; dacă nu mai e niciunul liber, se salvează imediat.

**În cod:** `coop_save_may` (`module_coop_world.py`) hotărăște, `coop_save_quiet` și `coop_save_servers_full` (`module_coop_v47.py`) se uită la jucători și la servere.
Lansatorul trimite `wask` (cere; răspunsul `KAYIT_ODA: asked` = amânată, nu eșec) la salvarea periodică și `wsave` (pe loc, confirmată) la oprire.
Dacă o salvare cerută nu vine în 15 minute, lansatorul o socotește eșuată și spune. Suma de control a motorului a rămas.
**În jurnal:** `bekleme=` din rândul `KAYIT:` = cât a așteptat salvarea.

## Ce s-a schimbat, punct cu punct
1. **Sunetul de quest eșuat:** la orice schimbare și în fiecare zi de joc, clientul ștergea și refăcea questurile, iar motorul sună la fiecare pas. Acum le actualizează pe loc (`module_coop_quests.py`).
   **În joc nu a ajuns:** sunetul de quest terminat a rămas la întoarcerea pe hartă. Reparat în Beta 1.7 (`docs/l25-joc.md`).
   Mesajul are felul nou 4 (quest terminat) și starea +8 (i s-a spus deja, fără sunet).
2. **Manhunt:** serverul mai deschidea o fereastră („Continue...”) după întoarcerea în sat, iar questul se termina abia din ea. După ucidere nu mai apare; questul se termină la întoarcerea pe hartă.
   De ce s-a văzut fereastra fără nicio opțiune nu s-a aflat: în jurnal avea una.
3. **Calul:** cine îl are echipat e călare pe toate străzile orașelor, în sate, în vizuinile bandiților și în lupta de pe aleea negustorului (vizuinile și aleea sunt altfel decât în vanilla).
   Pe jos rămân: ambuscada, interioarele, castelul, asediul, duelul, turneul și antrenamentul cu echipament dat.
   În manhunt-ul din 29 decembrie personajul **nu avea cal** pe server (`IZ-CAL ... eq8=-1`). La 11:20 îl avea, la 11:24 a fost făcut prizonier; probabil l-au luat captorii, ca în vanilla (`loot_player_items`).
4. **Încărcarea:** scena se pregătește de la clicul pe așezare (încă o dată aproape de ea) și de la deschiderea meniului, acum și pentru sate și castele. Încărcarea din timp lasă liber un server, nu două (`WARM_SPARE`).
   Taverna, sala și temnița nu se pot ghici. **Întoarcerea pe hartă (~5,5 s) a rămas la fel:** `finish_mission` are deja 0, iar conectarea pleacă înaintea lui; unde se duc ~4 s nu se vede din cod.
5. **Pauza la ieșirea din așezare:** mutarea în fața porții era luată drept mers și pornea secunda de după mers (`coop_pause_tick`). Secunda de la mersul obișnuit a rămas.
6. **Iconița:** serverul o pune după calul echipat și o trimite tuturor, doar la schimbare (`coop_server_center_poll_tick`).
7. **Harta înaintea luptei:** ecranul de încărcare pleacă odată cu cererea, nu la tura următoare (până la 250 ms). La refuz se închide; altfel cu Esc sau singur după 20 de secunde.
8. **Saltul:** regula de salvare de mai sus. În plus, o discuție deschisă singură fixa grupul în locul ferestrei de dinainte (`slot_player_coop_held`). Nu e dovedit că saltul văzut venea de aici.

## De probat, un om
1. Mergi pe hartă câteva zile de joc, intră și ieși dintr-o scenă: niciun sunet de quest eșuat. Lasă un quest să expire: se aude o dată.
2. Manhunt: după ucidere ieși din sat. Vine mesajul cu sunetul, fără fereastră. Mesajul trebuie să aibă numele țintei.
3. Pune întâi un cal în inventar, la locul calului. Intră într-un sat, pe străzile unui oraș și într-o vizuină: ești călare. În tavernă, pe jos.
4. Clic de departe pe un sat, apoi intră pe jos: încărcarea trebuie să scadă cu ~3 secunde. La fel la castel și la oraș. Clicul de foarte aproape câștigă mai puțin.
5. Ieși din meniul unui oraș: scrie `Paused`/stă imediat. Du-te apoi la un grup: întâlnirea se deschide ca înainte.
6. Scoate și pune calul: iconița se schimbă în mai puțin de o secundă. În doi: și la celălalt.
7. Intră într-o luptă: după alegere vine direct ecranul de încărcare. Încearcă și una la care te alături.
8. Mergi 5–10 minute cu opriri în orașe: fără salt. Dacă apare, notează ora. `coop stop` din mers salvează și oprește.

## Măsurat pe 29 decembrie, înainte de reparații
- O salvare: 176 ms, din care recitirea motorului pentru suma de control 122 ms, scrierea 21 ms, modulul (două MD5) ~30 ms. Recitirea e procesor, nu disc. Un petic care o scoate ar lăsa ~55 ms, dar pierde verificarea: de făcut doar dacă regula nouă nu ajunge.
- La 13:20:11 o salvare a căzut la o secundă după un clic de mers, forțată de rezultatul unei scene.
- Intrarea: 3,3–4,6 s pregătirea unei scene neîncărcate, sub 0,1 s una încărcată, plus 2,3–3 s la client. Întoarcerea: 3,9 s până la reconectare, 1,7 s până la hartă.

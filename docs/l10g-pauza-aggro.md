# L10g: protecția după captivitate, distanța de întâlnire, Space pentru toată lumea

Stare 2026-12-26: punctele 1 și 2 sunt făcute și testate fără joc; **nimic nu a fost încercat în joc**. Punctul 3 e studiat, cu plan, dar **nescris**.
Adresele sunt din `mb_warband_wse2_dedicated_campaign_x64_coop.exe`, baza `0x140000000`; în fișier se scad `0x140000c00`.

## 1. Ostilii după captivitate

- Cauza (dovedită în jurnal, `l10f-proba-3.md`): `coop_menu_capture_grace_ms` = 45000. O folosește un singur loc, `coop_mnu_set_free`, care o scrie în
  `slot_party_coop_interact_cd` (citit de `cf_coop_def_prey`: cine îl vede) și în `slot_party_coop_free_ms` (citit de `cf_coop_may_meet`: ce întâlnire se deschide).
- Schimbat: 15000, cât după o luptă pierdută (`coop_battle_escape_ms`).
- Bucla: în primele 15 s niciun ostil nu îl vede și niciun contact nu se deschide, dacă nu merge el spre cineva. După 15 s poate fi prins din nou.
  În jurnal, la eliberarea de la 19:10:56 erau patru grupuri de Sea Raiders la 3–4 unități, cu putere 96–128 față de 1. **Presupunere:** cine rămâne pe loc acolo va fi prins iar;
  cine pleacă imediat face ~18 unități în 15 s, la viteza de ~1,2. Dacă deranjează, valoarea se mărește la 20000–25000.

## 2. Distanța la care se deschide întâlnirea

**De unde vin cei 28 cm (dovedit din cod).** `mbParty::frameMove` (`d8c7a`–`d8c91`) deschide întâlnirea când distanța e sub suma a două raze (`+0x110`).
Raza e 0,15 pentru orice grup, pusă în `mbParty::initialize` (`d6d17`). Suma e 0,30; pasul unui tur duce la 27–28 cm în jurnal.

De aceeași rază depind și: luptele dintre grupurile AI și intrarea în așezări prin același loc, sosirea la o așezare (`d8f41`), intrarea într-o luptă de pe hartă (`d8d6f`)
și locul unde motorul oprește urmăritorul, la 1,2 × 0,15 = **0,18** de centrul țintei (`d8710`). De aceea raza nu se schimbă, iar pragul nu poate coborî până la 0,18: nu s-ar mai atinge.

**Pe ecran** (calcul; iconița ostilului e cu 0,1 s în urmă, a jucătorului cu 0,06 s, viteza 1,2): se adaugă ~5 cm când e urmărit, ~12 cm când stă, ~19 cm când vin unul spre altul.
Diferența dispare în ~0,3 s după oprire.

**Schimbat:**
- Petic în server (`tools/contact_distance.py`, `0xd807a` și `0x2ca7a8`): suma devine **0,22** când o parte e jucător. Așezările și luptele AI–AI rămân la 0,30.
- `coop_hunt_catch_cm`: de la 40 la 25. Ține până la 3 unități pe secundă la apropiere; peste, întâlnirea o deschide motorul la 0,22, deci nimeni nu trece fără contact.
- Suma nouă a serverului de campanie: `9cdcc5eb…`. Clientul și serverul de scene sunt neschimbate.

## 3. Space oprește toată lumea: studiu și plan

**Dovedit din cod:**
- Timpul campaniei crește într-un singur loc, `mbGame::frameMove` (`80300`): pasul se înmulțește cu un factor, se adună la ceas, apoi rulează declanșatoarele, grupurile și luptele de pe hartă, cu același pas.
- Motorul are o pauză reală: octetul `mbGame+0x40c`. Când e pornit, funcția se întoarce imediat (`8030e`), în afară de client.
- Îl scrie operația `stop_time` (3608), la `ff21b`, fără verificări: „doar singleplayer, cu cheats” din `header_operations.py` nu e adevărat în serverul nostru.
- Folosită așa cum e, pauza oprește și declanșatoarele, deci `coop_server_realtime_tick` (interval 0). Ar rămâne doar comanda `wtick` din consolă, la 50 ms.
- Cu pasul 0 grupurile nu se mișcă, iar contactul nu se deschide (`d8c02` cere pas peste 0). Motorul folosește și el pasul 0, la `46fc6`.

**Ce trebuie scris, în ordine:**
1. **Petic în server, fără spațiu nou:** la `0x7f717`, cei 24 de octeți `833daa042f0004740f33db899f8c5e01004883c4385f5bc3` devin `0f57c9` și 21 de `90`.
   Pauza pune atunci pasul pe 0 și lasă funcția să continue: declanșatoarele cu interval 0 merg, ceasul și grupurile stau.
2. **Server, starea:** un slot nou pe jucător, „cere pauză”. O funcție apelată din `coop_server_realtime_tick` recalculează la fiecare tur, din jucătorii activi aflați pe hartă:
   toți au cerut și e cel puțin unul → `stop_time 1`, altfel `stop_time 0`. Fiind recalculată, nu rămâne blocată când cineva iese (`coop_server_player_left` șterge slotul).
   De hotărât: cine e în scenă, în oraș sau în meniu nu se numără, deci nu ține lumea pornită. Dacă nu e nimeni pe hartă, lumea merge ca azi.
3. **Cererea:** Space pe hartă, în client, trimite un mesaj ca `coop_menu_pick_wake` (`coop_client_rest_frame`, `module_coop_release.py`), cu aceleași verificări de ferestre.
   Al doilea Space sau un clic de mers anulează. Atenție: ordinul de mers ajunge în motor și în pauză, deci serverul poate vedea anularea și cu `get_party_ai_current_behavior`.
4. **Client, ceasul:** steagul `+0x40c` nu are efect la client, ceasul lui merge singur. La anunțul de pauză se ține minte ora serverului și se scrie cu `set_campaign_time` la fiecare cadru
   (lângă `coop_clock_ease`); `coop_clock_recv` nu corectează cât timp lumea stă. La repornire se pleacă de la ora serverului, fără salt.
5. **Mesaje:** „Lumea stă” / „Lumea merge” la schimbare, iar la doi jucători „X vrea pauză”.

**De verificat înainte de scris:** ce intervale de peste 0 trebuie să meargă și în pauză. `coop_server_center_poll_tick` e la 0,05 ore de campanie și ar sta; probabil trebuie chemat și din turul în timp real.
Salvarea și odihna în oraș au aceeași întrebare. Nu am urmărit ce face motorul clientului la Space și nici dacă animația de mers a iconiței se oprește.

## Verificat

- Teste noi: `test_enemies_leave_a_freed_captive_alone_for_15_seconds` (cu 45000 pică), `test_a_hunter_meets_his_prey_where_they_nearly_touch` cere cel mult 25 (cu 40 pică),
  `test_how_near_two_parties_meet` rulează octeții din `files.go` pentru jucător, AI și așezare.
- `patched` din `launcher/coop` dă sumele așteptate pentru cele trei executabile, în memorie, pornind de la originale.
- Modulul compilat într-un folder separat, apoi `tests/run_all.sh --no-e2e`: ieșire 0.

## Cum se dă înapoi

`git revert` pe commitul punctului; lansatorul reface singur executabilul, după sumă.

## De încercat în joc

1. După eliberare: ostilii atacă din nou după ~15 s, nu mai devreme. Notat dacă e prins de mai multe ori la rând.
2. Un ostil care te prinde și un clic pe un lord: grupurile sunt mai aproape când se deschide. Clicul pe un grup care stă trebuie să deschidă de fiecare dată.
3. Intrarea în oraș, castel și sat: neschimbată. Luptele dintre grupurile AI încep ca înainte.

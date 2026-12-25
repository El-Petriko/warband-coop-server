# L1: clientul WSE2 1.1.5.8 sub Proton

Data: 2026-12-25. **Stare: gata.** Clientul intră pe hartă, iar `tests/e2e_map.sh` trece.

## Dovedit în joc
- **Cheia serială e acceptată:** după ce El-Petriko a scris-o în `pfx1`, fereastra nu mai apare. Clientul intră singur pe server la ~10 s de la pornire.
- **Personaj nou:** meniurile din joc, numele, apoi harta. **Mișcare:** un click pe hartă schimbă poziția din jurnalul serverului.
- **Ieșire din meniu** (Esc, „Quit without Saving”) și **reintrare** cu un client pornit din nou: același personaj, aceeași trupă.
- Un click pe un oraș deschide meniul orașului; „Leave” întoarce pe hartă.

## Semnele din jurnal (`game/Logs/coop_campaign_server.log`), văzute
| Moment | Linia |
|---|---|
| prima intrare | `KATILDI: player no=2, … yeni=1`, apoi `HELLO OK` |
| personaj creat | `KARAKTER: … ad=<nume> gecerli=1` |
| poziție, la fiecare 15 s | `-> #2 <nume> … parti=#240 konum=(-96,26)` |
| ieșire | `AYRILDI: … parti=#240` |
| reintrare | `KATILDI: … yeni=0` |

Diferă de cod: jurnalul scrie `player no`, nu `player_no`, și `HELLO OK`, nu `HELLO_OK`.

## Cauza opririi vechi, reparată
Clientul e pe 64 de biți, iar `d3d9.dll` și `d3dx9_43.dll` de lângă joc erau pe 32 („Library d3d9.dll … not found”, `status c0000135`).
`tools/client-libs.sh` pune variantele pe 64 de biți (Microsoft, din arhiva de pe disc; DXVK, din Proton). Cele vechi sunt în `removed/x86/`.

## Unelte
- `tools/client-test.sh`: singura cale de pornire a clientului. Toate comenzile sunt probate, inclusiv `click`, `move`, `key`, `type`, `where`.
  `key` primește și un număr de repetări (`key 08 30` șterge un câmp).
- `where REGEX` dă coordonatele cuvintelor de pe ecran, bune direct pentru `click`. Fontul jocului se citește parțial: alegeți cuvinte lungi și simple.
- `tools/server-test.sh`: `start` și `stop` probate; `save` și `start --load-game` neîncercate. `start` face o lume nouă și refuză dacă UDP 7240 e ocupat.
- Clientul are prefix propriu, `pfx1`. **Nu se reface din `pfx`: s-ar pierde cheia.** Doar cutia clientului vede Steam.
- Oprirea căuta procesele în ~50 s; `coop_pids` din `tools/box.sh` face acum aceeași căutare cu un singur `grep`, în 0,03 s.

## Testul `tests/e2e_map.sh` (~2–4 minute)
Lume nouă, client real, personaj cu nume aleatoriu, mișcare, ieșire din meniu, client nou, reintrare. Trece doar dacă jurnalul serverului arată:
`yeni=1`, personaj acceptat, două poziții egale înainte de click și apoi cel puțin 2 unități distanță, `AYRILDI`, `yeni=0`,
aceeași `parti=#`, același nume, același loc, un singur `KARAKTER`. La final verifică singur procesele și portul.
La eșec lasă textul ecranului în `logs/e2e_map-fail.txt` și o captură, dar nu și captura dacă pe ecran scrie „serial” sau „key”.

Capcane, toate întâlnite:
- cursorul lăsat pe un rând de meniu îl colorează, iar textul nu mai poate fi citit: după click, mouse-ul se mută deoparte;
- după creare, orice personaj își alege steagul; harta se vede o clipă înainte, iar ecranul cu steagul înghite apoi click-urile;
- un click pe hartă duce grupul doar 1–2 unități; testul dă mai multe click-uri pe aceeași parte, iar dacă nimerește un oraș, iese și încearcă altă direcție;
- **tâlharii pot ataca** un grup nou (văzuți: Steppe Bandit, Looters, Deserters). Testul pornește din Praven; dacă serverul scrie `LORD SALDIRDI` sau `HARITA ETKILESIM: <nume> <-> …`,
  scrie `AMBUSHED` și reia pe o lume nouă, cel mult 4 lumi. Orice alt eșec rămâne eșec. Reluarea însăși nu a fost încă declanșată.
- în bash, `$((Y-$2))` cu `$2` negativ devine `Y--21` și strică tăcut calculul: de aici parantezele din `far`.

## Nedovedit
- Doar un client, pe 127.0.0.1. Doi clienți, luptele, salvarea și `--load-game` nu au fost încercate.
- Reintrarea a fost probată cu serverul rămas pornit, nu după repornirea lui.
- Recunoașterea jucătorului se bazează pe `player_get_unique_id`; numele e verificat, dar nu el decide (din cod).

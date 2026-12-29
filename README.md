# Warband coop

Campania din **Mount & Blade: Warband**, jucată în doi: aceeași hartă, fiecare cu personajul, trupa și questurile lui, lupte împreună, lumea salvată pe un server.
Rulează pe Linux, cu Steam și Proton. Proiect necomercial, făcut de fani.

**Viziunea:** tot conținutul din Warband, jucabil de doi oameni, fluid, fără buguri și cu răspuns rapid. Când avem de ales: ca în jocul original.

**Unde suntem (29 decembrie 2026): Beta 1.5.** Baza merge: hartă, lupte, pradă, prizonieri, salvare, meniu de pornire. Doi oameni, pe două calculatoare, **nu au jucat încă**.

## De unde începi

| Vrei să | Citești |
|---|---|
| joci | [docs/ghid.md](docs/ghid.md) |
| pregătești calculatorul pentru dezvoltare și teste | [docs/mediu-de-lucru.md](docs/mediu-de-lucru.md) |
| știi ce se lucrează acum și ce e stricat | [STATE.md](STATE.md) |
| contribui, singur sau cu Claude | [CONTRIBUTING.md](CONTRIBUTING.md); regulile pentru agent sunt în [CLAUDE.md](CLAUDE.md) |
| știi ce e de testat și cum | [docs/teste.md](docs/teste.md) |
| vezi ce are fiecare parte din joc și drumul până la 1.0 | [docs/stare-si-drum-1.0.md](docs/stare-si-drum-1.0.md), [docs/roadmap-1.0.md](docs/roadmap-1.0.md) |
| înțelegi deciziile | [PROJECT.md](PROJECT.md) |

## Cum e făcut

```
meniul / coop (Python)  ──pornește──>  server de campanie (lumea, salvările)
                                       4 servere de luptă (câte o bătălie fiecare)
jocul fiecărui jucător (motorul WSE2, prin Proton)  ──UDP 7240-7263──>  serverele
```

| Folder | Ce are |
|---|---|
| `launcher/` | `coop` (pornire, oprire, salvări, actualizare), `menu.py` (meniul), `instaleaza` |
| `mod/module_system/` | modulul: `module_coop_*.py` e partea de coop, restul e codul original adaptat |
| `mod/module_files/` | setări, texte, scriptul Lua |
| `mod/golauncher/files.go` | petele aplicate motorului (restul lansatorului Go al autorului nu îl folosim) |
| `mod/docs/PROTOCOL.md` | mesajele dintre joc și server |
| `tests/` | teste în memorie, simulatorul cu doi jucători, probele cu jocul adevărat |
| `tools/` | build, pachet, pornirea clienților de probă |
| `docs/` | documentația; fișierele `l<N>-*.md` sunt notele fiecărei lucrări, pentru istoric |

## Licență

Modulul pornește de la **Warband Together (Co-op Campaign Mod)** de **OmerF-CS** și rămâne sub **CC BY-NC-SA 4.0**, împreună cu tot ce am adăugat. Vezi [LICENSE](LICENSE).
Repo-ul nu conține fișiere ale jocului, WSE2, DirectX sau chei: fiecare folosește jocul cumpărat de el.

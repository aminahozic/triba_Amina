Predmet: Uvod u AI 
Autorica: Amina Hozić


## Opis projekta

Projekat obuhvata računarskog igrača za Tribu i web aplikaciju za igranje i pregled partija. Tabla je pravougaona, dimenzija do 20 × 20, uz mogućnost uklanjanja pojedinih tačaka. Aplikacija podržava čovjek–AI, AI–AI i čovjek–čovjek.

U potezu se odaberu tri različite slobodne nekolinearne tačke. Trouglovi se ne smiju dodirivati niti presijecati stranicama. Ugniježđeni trouglovi su dozvoljeni ako nema dodirivanja stranica. Tačka uklonjena prije partije ne smije biti vrh, ali stranica smije prolaziti preko nje. Igrač koji ne može napraviti legalan potez gubi.

## Reprezentacija i algoritam

- Cjelobrojne geometrijske operacije: orijentacija, kolinearnost, presjek duži, tačke na duži pomoću NZD-a i granični pravougaonici.
- Dvije bitmaske za uklonjene i zauzete tačke. Operacija poništavanja poteza omogućava rekurzivnu pretragu.
- Negamax s alfa-beta odsijecanjem i iterativnim produbljivanjem. Na vrhu stabla razmatra se do 24 radar-kandidata, u unutrašnjim čvorovima do 16, a na listovima do osam kandidata za procjenu. Ove granice ne važe u potpunoj završnici.
- Radar odabire slobodne tačke, traži vidljive susjede, sortira ih po polarnom uglu i rangira legalne trouglove pomoću lokalne kolinearnosti, broja blokiranih tačaka i kompaktnosti.
- Heuristička evaluacija koristi parnost pohlepno odabranih međusobno kompatibilnih poteza, lokalnu kolinearnost, blokiranje dodatnih tačaka i mobilnost. Težine su početni heuristički izbori, a ne dokazane optimalne vrijednosti.
- Zobristovo heširanje i transpozicijska tabela (TT), uz kanonske simetrije koje poštuju uklonjene tačke. TT rezultati iz selektivne pretrage služe za poredak kandidata; ne koriste se kao pouzdane granice za odsijecanje. U potpunoj završnici koristi se i ponovno korištenje granica rezultata. Killer potezi i tabela historije poboljšavaju redoslijed.
- Kada broj aktivnih tačaka padne na 12 ili manje, razmatra se potpuni skup legalnih poteza. To ne znači da je svaka takva pozicija riješena: pretraga je i dalje ograničena dubinom i budžetom.
- Na pogodnim neparnim simetričnim tablama prvi igrač koristi strategiju ogledala. Legalnost početnog i reflektovanog poteza se provjerava.
- Vremenski budžet provjerava se i tokom generisanja kandidata. Ako prva iteracija ne završi, koristi se najbolji od pregledanih korijenskih poteza ili legalni rezervni potez. Budžet je mekan: provjera da legalan potez postoji može trajati duže od njega.

### Porijeklo ideja

Osnovni dio pretrage (Negamax, alfa-beta odsijecanje, iterativno produbljivanje, redoslijed poteza i horizont efekat) oslanja se na gradivo KN210 (poglavlja 02 i 03). Dodatni koncepti su Zobristovo heširanje, transpozicijska tabela, Killer i History heuristika, simetrijska redukcija, standardni postupci računarske geometrije i strategija ogledala. Dodatna objašnjenja ovih tehnika mogu se pronaći u Chess Programming Wiki, CP-Algorithms, literaturi iz algoritama i kombinatorne teorije igara. U seminarskom radu navode se konkretni izvori koji su zaista korišteni.

Upotreba AI alata i odluke dokumentuju se u [AI_IZJAVA.md](AI_IZJAVA.md) i [DNEVNIK.md](DNEVNIK.md).

## Struktura projekta

```text
src/
    geometry.py        # geometrija
    board.py           # stanje table i legalnost poteza
    candidates.py      # generator kandidata i potpuni generator
    evaluator.py       # heuristička procjena
    mirror.py          # strategija ogledala
    agents.py          # Random i Negamax igrači
    experiments.py     # eksperimenti 1, 2 i 3
    analyze_losses.py  # pregled pojedinačnih poraza
app/
    main.py            # FastAPI server
    static/index.html  # grafički interfejs
tests/                 # automatski testovi
docs/                  # seminarski rad i dokumentacija
results/
    exp1/              # prvo izvršavanje eksperimenta 1
    exp1_rerun/        # ponovljeno izvršavanje i analiza poraza
    exp2/              # neparne table
    exp3/              # uticaj dubine pretrage
analyze_all_losses.py  # analiza svih sačuvanih poraza
requirements.txt
README.md
DNEVNIK.md
AI_IZJAVA.md
```

## Instalacija i pokretanje (Windows CMD)

Naredbe se pokreću iz glavnog direktorija projekta. Za prvo pokretanje potrebno je pripremiti Python virtualno okruženje i instalirati zavisnosti:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

Ako okruženje već postoji, dovoljno je aktivirati ga. Zavisnosti su navedene u `requirements.txt`.

### Web aplikacija

```cmd
python -m uvicorn app.main:app --reload --port 8001
```

Nakon poruke `Application startup complete` otvoriti [http://127.0.0.1:8001/](http://127.0.0.1:8001/) u web pregledniku. CMD mora ostati otvoren dok aplikacija radi. Server se zaustavlja kombinacijom `Ctrl+C`.

Aplikacija omogućava:

- izbor dimenzija table do 20 × 20;
- igru čovjek protiv AI-ja, AI protiv AI-ja i čovjek protiv čovjeka;
- izbor tri slobodne tačke klikom na tablu;
- provjeru legalnosti poteza, prikaz trouglova, blokiranih i izbačenih tačaka te igrača na potezu;
- uređivanje posebne ploče prije početka igre klikom na dugme **Uređuj ploču**, zatim na tačke koje se izbacuju ili vraćaju;
- pregled historije poteza i odigrane partije pomoću klizača.

Izbačene tačke su označene križićima; stranica trougla smije prolaziti preko njih, ali ne smiju biti vrhovi. Koordinate počinju od nule (npr. širina 13 znači koordinate 0–12).

### Automatski testovi

```cmd
python -m pytest -v --durations=10
```

Samo regresijski testovi, bez pytest biblioteke:

```cmd
python -m unittest discover -s tests -p test_revision.py -v
```

## Eksperimenti

Sve naredbe pokreću se iz glavnog direktorija. Slučajni protivnik dobija deterministički izvedene seedove iz osnovnog seeda 2026. Vrijeme izvršavanja zavisi od računara i opterećenja sistema, pa odluke uz vremenski prekid mogu biti različite i s istim seedom. Konfiguracija i identitet izvornog koda bilježe se u JSON fajlovima. Probna mjerenja su odvojena od konačnih rezultata.

Opcije su dostupne naredbom:

```cmd
python -m src.experiments --help
```

**Napomena:** naredbe ispod dokumentuju izvršena mjerenja. Za novo nezavisno izvršavanje koristiti drugi, prazan izlazni direktorij kako se postojeći rezultati ne bi prepisali.

### Eksperiment 1 – AI protiv slučajnog igrača

Na svakoj od tabli 6 × 6, 10 × 10 i 20 × 20 odigrano je po 1000 partija, od toga 500 kao prvi igrač (P1) i 500 kao drugi igrač (P2). Slučajni protivnik bira ravnomjerno među legalnim potezima putem nasumičnog uzorkovanja, uz rezervni reservoir sampling kada je potrebno. Nakon probnog poređenja budžeta od 100 i 250 ms odabrano je 250 ms po potezu uz maksimalnu dubinu 4. Veći budžet omogućio je veću ostvarenu dubinu u probnim mjerenjima bez prevelikog čekanja pri igranju.

Probna mjerenja:

```cmd
python -m src.experiments --only exp1 --exp1-games 10 --time-limit 0.1 --max-depth 4 --seed 2026 --output-dir results/pilot_exp1
python -m src.experiments --only exp1 --exp1-games 10 --time-limit 0.25 --max-depth 4 --seed 2026 --output-dir results/pilot_exp1_250ms
```

Prvo potpuno izvršavanje:

```cmd
python -m src.experiments --only exp1 --exp1-games 1000 --time-limit 0.25 --max-depth 4 --seed 2026 --output-dir results/exp1
```

Nastavak nakon prekida, s istom konfiguracijom i verzijom koda:

```cmd
python -m src.experiments --only exp1 --exp1-games 1000 --time-limit 0.25 --max-depth 4 --seed 2026 --output-dir results/exp1 --resume
```

U prvom izvršavanju ostvareno je 1608/3000 pobjeda (53,60%). Izvršavanje je bilo prekinuto, a u jednoj partiji na tabli 20 × 20 evidentirano je izrazito vremensko odstupanje. Originalni rezultati i njihova analiza zadržani su u `results/exp1/`. Radi pouzdanijeg mjerenja eksperiment je ponovljen s istim zadanim parametrima:

```cmd
python -m src.experiments --only exp1 --exp1-games 1000 --time-limit 0.25 --max-depth 4 --seed 2026 --output-dir results/exp1_rerun
```

#### Rezultati ponovljenog izvršavanja

| Tabla | P1 (pobjede/partije) | P2 (pobjede/partije) | Ukupno pobjeda | Stopa pobjeda | 95% Wilsonov interval | Prosječno ms/potez | Prosječna dubina |
|---|---:|---:|---:|---:|---:|---:|---:|
| 6 × 6 | 280/500 (56,0%) | 304/500 (60,8%) | 584/1000 | 58,4% | 55,32–61,42% | 173,09 | 1,52 |
| 10 × 10 | 253/500 (50,6%) | 255/500 (51,0%) | 508/1000 | 50,8% | 47,70–53,89% | 227,93 | 1,18 |
| 20 × 20 | 247/500 (49,4%) | 259/500 (51,8%) | 506/1000 | 50,6% | 47,50–53,69% | 251,09 | 0,75 |

Ukupno: **1598 pobjeda, 1402 poraza**, odnosno 53,27% pobjeda. Ponovljeni eksperiment trajao je 16 722,52 s (približno 4 h i 39 min). AI pokazuje prednost nad slučajnim igračem na 6 × 6, dok na većim tablama ukupni intervali pouzdanosti uključuju 50%, pa prednost nije statistički utvrđena. Na tabli 20 × 20 prosječna ostvarena dubina manja je od 1, što pokazuje ograničenje selektivne pretrage unutar zadanog vremena.

Rezultati ponovljenog izvršavanja:

- [Pojedinačne partije](results/exp1_rerun/exp1_ai_vs_random_games.csv)
- [Zbirna statistika](results/exp1_rerun/exp1_ai_vs_random_summary.csv)
- [Grafikon](results/exp1_rerun/exp1_ai_vs_random.png)
- [Konfiguracija](results/exp1_rerun/exp1_config.json) i [metapodaci](results/exp1_rerun/run_metadata_exp1.json)

#### Analiza poraza

Skripta `analyze_all_losses.py` koristi već sačuvane historije partija; ne igra ih ponovo. Analiza svih poraza iz ponovljenog izvršavanja:

```cmd
python analyze_all_losses.py results/exp1_rerun/exp1_ai_vs_random_games.csv
```

Ako izlazni direktorij već postoji, za novo izvršavanje odabrati novi `--output-dir`. Podrazumijevani režim ispituje posljednja tri AI poteza i provodi potpunu pretragu završnih pozicija s najviše devet aktivnih tačaka. Zato analiza ne mora pronaći grešku nastalu ranije u partiji.

| Tabla | Uloga | Porazi | Dokazani propusti | Već gubitnička završnica | Nedokazan uzrok |
|---|---|---:|---:|---:|---:|
| 6 × 6 | P1 | 220 | 0 | 110 | 110 |
| 6 × 6 | P2 | 196 | 0 | 144 | 52 |
| 10 × 10 | P1 | 247 | 1 | 183 | 63 |
| 10 × 10 | P2 | 245 | 5 | 186 | 54 |
| 20 × 20 | P1 | 253 | 8 | 239 | 6 |
| 20 × 20 | P2 | 241 | 1 | 234 | 6 |
| **Ukupno** | | **1402** | **15** | **1096** | **291** |

Analiza je trajala 157,17 s. U 15 partija matematički je utvrđen propušten pobjednički potez. U 1096 partija potvrđena je gubitnička pozicija u provjerenom dijelu završnice, a za 291 uzrok nije dokazan. Ovi podaci ne dokazuju da je samo 15 grešaka napravljeno u cijelom eksperimentu niti da su druge partije izgubljene zbog jedne određene heuristike.

Detaljni rezultati: [loss_analysis](results/exp1_rerun/loss_analysis/), uključujući `loss_summary.csv`, `loss_games.csv`, `loss_moves.csv`, `win_loss_search.csv`, `timing_outliers.csv` i `analysis_metadata.json`.

Za pregled pojedinačnih poraza moguće je koristiti i naredbu:

```cmd
python -m src.analyze_losses results/exp1_rerun/exp1_ai_vs_random_games.csv --board 10x10 --role P2
```

Dodavanjem `--game-idx N` pregledava se konkretna partija.

Dopunska deterministička provjera bez vremenskog limita, s budžetom čvorova (nije dio glavnog vremenskog eksperimenta):

```cmd
python -m src.experiments --only exp1 --exp1-games 10 --time-limit 0 --node-limit 40 --seed 2026 --output-dir results/pilot_exp1_nodes
```

### Eksperiment 2 – table s neparnom dimenzijom

Na praznim malim tablama 3 × 3, 3 × 4, 4 × 3, 5 × 3 i 4 × 5 potpunom pretragom provjerava se da li odabrani početni potez AI igrača ostavlja protivnika u gubitničkoj poziciji. Na većim praznim tablama 5 × 5, 5 × 6, 6 × 7, 9 × 10 i 19 × 20 AI igra kao prvi protiv ravnomjerno slučajnog igrača i Negamax protivnika sa slučajnim prvim odgovorom. Po protivniku i tabli odigrano je 10 partija.

```cmd
python -m src.experiments --only exp2 --exp2-games 10 --exp2-depth 3 --exp2-time-limit 0.1 --seed 2026 --output-dir results/exp2
```

Potvrđen je optimalan početni potez na svih pet malih tabli. Na većim tablama AI je ostvario **100 pobjeda u 100 partija** (50 protiv slučajnog i 50 protiv Negamax protivnika). Izvršavanje je trajalo 104,37 s. Eksperimentalni rezultat na većim tablama nije sam po sebi matematički dokaz optimalnosti za sve moguće protivničke poteze.

Rezultati: [tačne provjere](results/exp2/exp2_odd_exact.csv), [partije](results/exp2/exp2_odd_games.csv), [zbirna statistika](results/exp2/exp2_odd_summary.csv), [grafikon](results/exp2/exp2_odd_wins.png) i [metapodaci](results/exp2/run_metadata_exp2.json).

### Eksperiment 3 – uticaj maksimalne dubine

Na tablama 6 × 6 i 10 × 10 upoređene su maksimalne dubine 1, 2, 3 i 4. Za svaku kombinaciju korišteno je 20 istih početnih pozicija za pripadnu veličinu table (generisanih iz dva legalna poteza), po jedna partija u svakoj ulozi, odnosno 40 partija po kombinaciji. Vremensko ograničenje je 1 s po potezu.

```cmd
python -m src.experiments --only exp3 --exp3-games 40 --exp3-time-limit 1.0 --exp3-opening-moves 2 --seed 2026 --output-dir results/exp3
```

| Maksimalna dubina | Pobjede na 6 × 6 | ms/potez (6 × 6) | Pobjede na 10 × 10 | ms/potez (10 × 10) |
|---:|---:|---:|---:|---:|
| 1 | 17/40 (42,5%) | 32,36 | 13/40 (32,5%) | 59,15 |
| 2 | 28/40 (70,0%) | 130,29 | 19/40 (47,5%) | 402,42 |
| 3 | 34/40 (85,0%) | 426,06 | 19/40 (47,5%) | 812,47 |
| 4 | 35/40 (87,5%) | 470,41 | 21/40 (52,5%) | 837,53 |

Odigrano je ukupno 320 partija za 775,08 s. Na 6 × 6 porast stope pobjeda od dubine 1 do dubine 4 iznosi 45 procentnih poena, a na 10 × 10 20 procentnih poena. Veća maksimalna dubina povećava vrijeme pretrage, ali ne garantuje njeno ostvarivanje; na 10 × 10 dubina 4 dostignuta je u samo 5,79% AI poteza. Uzorak od 40 partija po kombinaciji ne daje dovoljno dokaza da svako pojedinačno povećanje dubine poboljšava igru.

Rezultati: [početne pozicije](results/exp3/exp3_starting_positions.csv), [partije](results/exp3/exp3_depth_games.csv), [zbirna statistika](results/exp3/exp3_depth_summary.csv), [grafikon](results/exp3/exp3_depth_comparison.png) i [metapodaci](results/exp3/run_metadata_exp3.json).

## Ograničenja i zaključak

Selektivna pretraga ne garantuje optimalan potez na velikim tablama. Vremensko ograničenje je mekano jer program mora vratiti legalan potez ili utvrditi da više nema legalnih poteza. Pokazalo se da AI na manjim parnim tablama može nadmašiti slučajnog protivnika, dok na većim tablama ima prostora za unapređenje. Strategija ogledala daje dobre rezultate u testiranim neparnim pozicijama. Najvažniji pravci daljeg rada su efikasnije generisanje kandidata i kvalitetnija heuristička procjena, uz eksperimentalnu provjeru svake izmjene.

Dodatna optimizacija keširanja lokalne okoline kandidata razmatrana je nakon mjerenja. Nije uključena u ovdje opisanu verziju izvornog fajla `candidates.py`. Rezultati različitih verzija ne mogu se pripisivati istoj implementaciji bez provjere `source_sha256` u metapodacima.

Detaljna analiza, metodologija, izvori i diskusija pripadaju seminarskom radu. Proces rada dokumentovan je u [DNEVNIK.md](DNEVNIK.md), a upotreba AI alata u [AI_IZJAVA.md](AI_IZJAVA.md).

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
docs/                  # seminarski rad i ANALIZA_PORAZA.md
results/
    exp1/              # prvo izvršavanje eksperimenta 1
    exp1_rerun/        # ponovljeno izvršavanje i analiza poraza
    exp2/              # neparne table
    exp3/              # ranije mjerenje dubina
    final_2s/          # konačni rezultati sva tri eksperimenta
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

Konačno izvršavanje svih eksperimenata koristi fiksni osnovni seed 2026. Slučajni protivnik dobija deterministički izvedene seedove, ali odluke AI-ja zavise i od raspoloživog vremena na računaru. Rezultati, konfiguracije i identitet izvornog koda bilježe se u CSV, PNG i JSON fajlovima. Ranija mjerenja odvojena su od konačnih, koja se nalaze u `results/final_2s/`.

### Pokretanje konačnih eksperimenata

Izvršena naredba:

```cmd
python -m src.experiments --only all --exp1-games 1000 --time-limit 2 --max-depth 4 --exp2-games 10 --exp2-depth 3 --exp2-time-limit 0.1 --exp3-games 40 --exp3-time-limit 1 --exp3-opening-moves 2 --seed 2026 --output-dir results/final_2s
```

Vremenski budžeti u naredbi izraženi su u sekundama. Eksperiment 1 koristi 2 s, eksperiment 2 koristi 0,1 s za pretragu, a eksperiment 3 koristi 1 s po potezu. Sva tri izvršavanja zajedno trajala su 88 995,71 s (24 h 43 min 16 s). Za nezavisno ponovno mjerenje treba koristiti drugi prazan direktorij kako bi konačni rezultati ostali sačuvani. Opcije: `python -m src.experiments --help`.

### Eksperiment 1 – AI protiv slučajnog igrača

Na svakoj od tabli 6 × 6, 10 × 10 i 20 × 20 odigrano je 1000 partija (500 kao P1, 500 kao P2). Slučajni agent bira ravnomjerno među legalnim potezima putem slučajnog uzorkovanja i rezervnog reservoir samplinga. AI koristi Negamax uz maksimalnu dubinu 4 i budžet od 2 s po potezu.

#### Konačni rezultati

| Tabla | P1 | P2 | Ukupno | Stopa pobjeda | 95% Wilsonov interval | ms/potez | Prosječna dubina |
|---|---:|---:|---:|---:|---:|---:|---:|
| 6 × 6 | 439/500 (87,8%) | 436/500 (87,2%) | 875/1000 | 87,5% | 85,31–89,41% | 1118,59 | 2,29 |
| 10 × 10 | 313/500 (62,6%) | 292/500 (58,4%) | 605/1000 | 60,5% | 57,44–63,48% | 1645,10 | 2,27 |
| 20 × 20 | 245/500 (49,0%) | 251/500 (50,2%) | 496/1000 | 49,6% | 46,51–52,69% | 1891,74 | 2,14 |

**Ukupno: 1976 pobjeda, 1024 poraza, 65,87% pobjeda.** Intervali pouzdanosti na prve dvije table leže iznad 50%, dok interval najveće table uključuje 50%.

![Konačni rezultati eksperimenta 1](results/final_2s/exp1_ai_vs_random.png)

#### Poređenje vremenskih budžeta

Prvo mjerenje s 250 ms imalo je ekstremno vremensko odstupanje. Ponovljeno mjerenje s istim budžetom spremljeno je u `results/exp1_rerun/`. Nakon dodatnih probnih mjerenja odabran je budžet od 2 s. U zasebnom pilotu od 100 partija na 6 × 6 zabilježeno je 83% pobjeda. U konačnoj seriji rezultati su sljedeći:

| Tabla | 250 ms (ponovljeno) | 2 s (konačno) | Razlika |
|---|---:|---:|---:|
| 6 × 6 | 58,4% | 87,5% | +29,1 p. p. |
| 10 × 10 | 50,8% | 60,5% | +9,7 p. p. |
| 20 × 20 | 50,6% | 49,6% | −1,0 p. p. |
| **Ukupno** | **53,27%** | **65,87%** | **+12,60 p. p.** |

Duži budžet je povezan s boljim rezultatima na manjim tablama, ali nije dovoljan na 20 × 20. Za strogo poređenje samo vremenskog budžeta treba potvrditi da su uporedivi kod i svi drugi parametri u metapodacima. Vremenski ograničena pretraga nije potpuno deterministička.

Rezultati: [pojedinačne partije](results/final_2s/exp1_ai_vs_random_games.csv), [zbirna statistika](results/final_2s/exp1_ai_vs_random_summary.csv), [konfiguracija](results/final_2s/exp1_config.json).

Zasebno pokretanje eksperimenta 1 u novom direktoriju:

```cmd
python -m src.experiments --only exp1 --exp1-games 1000 --time-limit 2 --max-depth 4 --seed 2026 --output-dir results/exp1_2s_new
```

Ako je takvo izvršavanje prekinuto, može se nastaviti istom naredbom uz `--resume`, uz nepromijenjenu konfiguraciju, kod i okruženje. Ne koristiti `--resume` uz `--only all`.

#### Analiza poraza

Izvršena je analiza svih 1024 poraza za približno 171,2 s. Skripta čita sačuvane historije, provjerava legalnost i krajnji ishod te posljednja tri AI poteza u pozicijama s najviše devet aktivnih tačaka ispituje potpunim rješavačem.

| Tabla | Uloga AI | Porazi | Dokazani propusti | Već gubitnička završnica | Nedokazan uzrok |
|---|---|---:|---:|---:|---:|
| 6 × 6 | P1 | 61 | 0 | 29 | 32 |
| 6 × 6 | P2 | 64 | 0 | 48 | 16 |
| 10 × 10 | P1 | 187 | 0 | 159 | 28 |
| 10 × 10 | P2 | 208 | 0 | 180 | 28 |
| 20 × 20 | P1 | 255 | 2 | 242 | 11 |
| 20 × 20 | P2 | 249 | 2 | 238 | 9 |
| **Ukupno** | | **1024** | **4** | **896** | **124** |

U četiri partije (0,39%) dokazan je propušten pobjednički potez; u 896 (87,50%) posljednja AI pozicija bila je već gubitnička, dok u 124 (12,11%) uzrok nije dokazan. To ne znači da postoje samo četiri greške u svih 3000 partija: greške mogu nastati prije pregledane završnice. Ranija analiza od 250 ms klasifikovala je 15, 1096 i 291 partiju u odgovarajuće kategorije.

Naredba koja je stvarno izvršena:

```cmd
python analyze_all_losses.py results/final_2s/exp1_ai_vs_random_games.csv
```

Rezultati analize nalaze se u `results/final_2s/loss_analysis/`. Podrazumijevani prag za vremenska odstupanja (2500 ms) evidentirao je jednu dobijenu partiju na 20 × 20 kao P2, indeksa 475, s najdužim AI potezom 3302,505 ms. Ta vrijednost prelazi budžet od 2 s, ali ne prag od 20 s (10 puta budžet). Prema dostavljenom ispisu nije bilo odstupanja iznad tog višeg praga. Parametar `--budget-ms` utiče na izvještaj o vremenu, a ne na klasifikaciju poraza.

Poređenje pobjeda i poraza iz `win_loss_search.csv` pokazuje da je prosječno vrijeme poteza u porazima veće u svih šest kombinacija table i uloge; prosječna dubina također je nešto veća. Na 6 × 6 i 10 × 10 udio pretraga s dubinom 0 prikazan je kao 0,0%, a na 20 × 20 kao 0,01–0,03%. Udio rezervnih poteza prikazan je kao 0,0% u svim grupama. Veća dubina i vrijeme nisu garancija pobjede; ovo je opisno poređenje i ne dokazuje uzrok poraza.

Opcionalno ponavljanje s pragom prilagođenim budžetu od 2 s (novi direktorij da se ne prepišu rezultati):

```cmd
python analyze_all_losses.py results/final_2s/exp1_ai_vs_random_games.csv --budget-ms 2000 --output-dir results/final_2s/loss_analysis_2s
```

Detaljno: [analiza poraza](docs/ANALIZA_PORAZA.md). Za pregled pojedinačnih partija može se koristiti:

```cmd
python -m src.analyze_losses results/final_2s/exp1_ai_vs_random_games.csv --board 20x20 --role P2
```

### Eksperiment 2 – table s neparnom dimenzijom

Na praznim malim tablama 3 × 3, 3 × 4, 4 × 3, 5 × 3 i 4 × 5 nezavisna potpuna pretraga provjerava da li početni AI potez ostavlja protivnika u gubitničkoj poziciji. Svih pet provjera je uspješno. Na većim praznim tablama AI igra kao prvi protiv slučajnog igrača i Negamax protivnika sa slučajnim prvim odgovorom. Vremenski budžet je 100 ms i maksimalna dubina 3.

| Tabla | Protiv slučajnog | Protiv Negamax | Ukupno |
|---|---:|---:|---:|
| 5 × 5 | 10/10 | 10/10 | 20/20 |
| 5 × 6 | 10/10 | 10/10 | 20/20 |
| 6 × 7 | 10/10 | 10/10 | 20/20 |
| 9 × 10 | 10/10 | 10/10 | 20/20 |
| 19 × 20 | 10/10 | 10/10 | 20/20 |
| **Ukupno** | **50/50** | **50/50** | **100/100** |

Strategija ogledala daje 100% pobjeda u testiranim većim praznim tablama. Empirijski rezultat nije sam po sebi dokaz optimalnosti za sve moguće nastavke; matematičko obrazloženje strategije nalazi se u seminarskom radu.

```cmd
python -m src.experiments --only exp2 --exp2-games 10 --exp2-depth 3 --exp2-time-limit 0.1 --seed 2026 --output-dir results/exp2_new
```

Rezultati: [tačne provjere](results/final_2s/exp2_odd_exact.csv), [partije](results/final_2s/exp2_odd_games.csv), [zbirna statistika](results/final_2s/exp2_odd_summary.csv), [grafikon](results/final_2s/exp2_odd_wins.png).

### Eksperiment 3 – uticaj maksimalne dubine

Na tablama 6 × 6 i 10 × 10 upoređuju se maksimalne dubine 1, 2, 3 i 4. Za svaku veličinu koristi se 20 istih početnih pozicija nastalih nakon dva legalna poteza, u obje uloge AI-ja (40 partija po kombinaciji). Vremenski budžet iznosi 1 s po potezu.

| Tabla | Maks. dubina | Pobjede | Stopa pobjeda | ms/potez | Čvorovi/potez | Puna dubina |
|---|---:|---:|---:|---:|---:|---:|
| 6 × 6 | 1 | 17/40 | 42,5% | 27,46 | 19,5 | 100,0% |
| 6 × 6 | 2 | 28/40 | 70,0% | 114,57 | 90,5 | 72,3% |
| 6 × 6 | 3 | 32/40 | 80,0% | 413,64 | 332,0 | 37,1% |
| 6 × 6 | 4 | 37/40 | 92,5% | 460,02 | 429,1 | 16,2% |
| 10 × 10 | 1 | 13/40 | 32,5% | 46,38 | 19,0 | 100,0% |
| 10 × 10 | 2 | 19/40 | 47,5% | 300,36 | 108,2 | 93,6% |
| 10 × 10 | 3 | 18/40 | 45,0% | 827,23 | 188,4 | 14,2% |
| 10 × 10 | 4 | 20/40 | 50,0% | 880,24 | 104,0 | 1,0% |

Ukupno 320 partija. Na 6 × 6 stopa pobjeda porasla je za 50 procentnih poena između dubina 1 i 4; na 10 × 10 za 17,5. Na većoj tabli stopa pobjeda ne raste pri svakom povećanju dubine. Samo 1% AI poteza dostiglo je ciljnu dubinu 4 na 10 × 10. Mali uzorak i vremenski prekidi ograničavaju zaključke.

![Uticaj dubine pretrage](results/final_2s/exp3_depth_comparison.png)

```cmd
python -m src.experiments --only exp3 --exp3-games 40 --exp3-time-limit 1 --exp3-opening-moves 2 --seed 2026 --output-dir results/exp3_new
```

Rezultati: [početne pozicije](results/final_2s/exp3_starting_positions.csv), [partije](results/final_2s/exp3_depth_games.csv), [zbirna statistika](results/final_2s/exp3_depth_summary.csv).

Zajednički metapodaci konačnog izvršavanja: [run_metadata_all.json](results/final_2s/run_metadata_all.json).

## Ograničenja i zaključak

Konačni igrač je uspješan na 6 × 6 i pokazuje prednost na 10 × 10. Na 20 × 20 rezultati su približno jednaki slučajnom igraču. Selektivna pretraga većih pozicija ne garantuje optimalan potez, a vremenski budžet je mekan. Duže vrijeme olakšava dublju pretragu, no efikasniji generator kandidata i kvalitetnija heuristika ostaju glavni pravci unapređenja. Strategija ogledala provjerena je u eksperimentu 2; učinak maksimalne dubine ispitan je u eksperimentu 3.

Zasebna optimizacija keširanja lokalne okoline kandidata razmatrana je, ali nije potrebna za reprodukciju opisanih mjerenja; svaku izmjenu koda treba posebno izmjeriti i provjeriti. Konačni brojčani rezultati u ovom dokumentu preuzeti su iz ispisa završenog izvršavanja. Klasifikacija svih 1024 poraza unesena je prema stvarnom ispisu analize; provjeru metapodataka i pojedinačnih zapisa treba obaviti nad sačuvanim CSV fajlovima.

Dokumentacija: [seminarski rad](docs/Seminarski_rad_Triba_Amina_Hozic_2s.docx), [dnevnik rada](DNEVNIK.md) i [AI izjava](AI_IZJAVA.md).
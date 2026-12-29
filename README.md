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

Osnovni dio pretrage (Negamax, alfa-beta odsijecanje, iterativno produbljivanje, redoslijed poteza i horizont efekat) oslanja se na gradivo KN210 (poglavlja 02 i 03). Dodatni koncepti su Zobristovo heširanje, transpozicijska tabela, Killer i History heuristika, simetrijska redukcija, standardni postupci računarske geometrije i strategija ogledala. Izvori navedeni u dosadašnjoj dokumentaciji uključuju Chess Programming Wiki, CP-Algorithms, CLRS, Wikipedia i Sensei's Library. Tačne bibliografske reference i stvarno konsultovane izvore treba navesti u seminarskom radu.

Upotreba AI alata i odluke dokumentuju se u [AI_IZJAVA.md](AI_IZJAVA.md) i [DNEVNIK.md](DNEVNIK.md).

## Struktura

```text
src/
    geometry.py        # geometrija
    board.py           # stanje table i legalnost
    candidates.py      # generator poteza
    evaluator.py       # heuristika
    mirror.py          # strategija ogledala
    agents.py          # Random i Negamax
    experiments.py     # eksperimenti 1, 2 i 3
    analyze_losses.py  # pregled poraza iz exp1
app/
    server.py          # FastAPI
    static/index.html  # korisnički interfejs
tests/                 # automatski testovi
docs/                  # seminarski rad i bilješke
results/               # CSV, JSON i PNG rezultati
```

## Instalacija i pokretanje (Windows CMD)

Iz korijena projekta:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

Ako virtuelno okruženje već postoji, nije ga potrebno kreirati ponovo.

Pokretanje web aplikacije:

```cmd
python -m uvicorn app.server:app --reload
```

Otvori http://127.0.0.1:8000. Serverski dio i interfejs ostaju iz postojeće implementacije.

Testovi:

```cmd
python -m pytest -v --durations=10
```

Samo novi regresijski testovi (bez pytest biblioteke):

```cmd
python -m unittest discover -s tests -p test_revision.py -v
```

## Eksperimenti

Sve naredbe pokreću se iz korijena projekta. Probne rezultate treba držati odvojeno od službenih rezultata. Vremenska ograničenja su u sekundama, seed je fiksiran radi ponovljivosti slučajnog protivnika. Vrijeme je zavisno od hardvera, a odluke uz vremenski prekid mogu varirati između pokretanja.

Opcije:

```cmd
python -m src.experiments --help
```

### Eksperiment 1 – AI protiv slučajnog igrača

Na svakoj od tabli 6 × 6, 10 × 10 i 20 × 20 potrebno je izvršiti po 1000 partija: AI je P1 u 500 i P2 u 500 partija. Slučajni agent ne koristi radar-kandidate; bira ravnomjerno među legalnim potezima preko slučajnog uzorkovanja, odnosno rezervnog reservoir samplinga.

Probno pokretanje 10 partija po tabli, najviše četiri nivoa pretrage i početni budžet 100 ms:

```cmd
python -m src.experiments --only exp1 --exp1-games 10 --time-limit 0.1 --max-depth 4 --seed 2026 --output-dir results/pilot_exp1
```

Zvanično pokretanje 3000 partija (100 ms je predložena početna postavka; konačno vrijeme treba obrazložiti na osnovu lokalnih mjerenja):

```cmd
python -m src.experiments --only exp1 --exp1-games 1000 --time-limit 0.1 --max-depth 4 --seed 2026 --output-dir results/exp1
```

Ako je izvršavanje prekinuto, ista naredba s dodatkom `--resume` nastavlja od sačuvanih partija. Parametri, Python, platforma i identitet izvornog koda moraju ostati isti. Ako se mijenja budžet ili kod, koristi se novi direktorij. CSV se dopisuje nakon svake partije; u slučaju nasilnog prekida usred zapisivanja provjeriti ispravnost posljednjeg reda.

```cmd
python -m src.experiments --only exp1 --exp1-games 1000 --time-limit 0.1 --max-depth 4 --seed 2026 --output-dir results/exp1 --resume
```

Rezultati: `exp1_ai_vs_random_games.csv`, `exp1_ai_vs_random_summary.csv`, `exp1_ai_vs_random.png`, `exp1_config.json` i `run_metadata_exp1.json`. Pored stope pobjeda i Wilsonovog intervala pouzdanosti bilježe se dubina, čvorovi, trajanje partija i poteza, rezervni potezi i historija poraza.

Pregled poraza na 10 × 10 kao P2:

```cmd
python -m src.analyze_losses results/exp1/exp1_ai_vs_random_games.csv --board 10x10 --role P2
```

Za konkretnu izgubljenu partiju dodati `--game-idx N` (N je ID iz ispisa). Alat ponavlja poteze i, samo u malim završnicama s najviše devet aktivnih tačaka, potpunom pretragom traži dokazanu grešku. Nepostojanje dokazane greške ne znači da AI ranije nije pogriješio.

Dodatno, za determinističko poređenje bez zavisnosti odluka od zidnog sata, može se isključiti vremenski limit i zadati budžet čvorova:

```cmd
python -m src.experiments --only exp1 --exp1-games 10 --time-limit 0 --node-limit 40 --seed 2026 --output-dir results/pilot_exp1_nodes
```

Ovaj režim je dopunska provjera ponovljivosti, a ne mjerenje strogog vremenskog budžeta.

### Eksperiment 2 – table s neparnom dimenzijom

Na malim tablama 3 × 3, 3 × 4, 4 × 3, 5 × 3 i 4 × 5 nezavisna potpuna pretraga provjerava da li protivnik može pobijediti nakon početnog poteza AI igrača. Ako protivnik nema pobjedničku strategiju, početni potez je optimalan.

Na većim praznim tablama 5 × 5, 5 × 6, 6 × 7, 9 × 10 i 19 × 20 AI igra kao prvi protiv:

1. Ravnomjerno slučajnog igrača.
2. Negamax protivnika koji svoj prvi odgovor bira slučajno uz seed, a zatim koristi Negamax (različite početne pozicije bez ponavljanja identičnog determinističkog otvaranja).

Empirijski rezultati većih tabli ne predstavljaju sami po sebi matematički dokaz pobjedničke strategije. Bilježe se pobjede i korištenje ogledala.

```cmd
python -m src.experiments --only exp2 --exp2-games 1 --exp2-depth 2 --exp2-time-limit 0.05 --seed 2026 --output-dir results/pilot_exp2
python -m src.experiments --only exp2 --exp2-games 10 --exp2-depth 3 --exp2-time-limit 0.1 --seed 2026 --output-dir results/exp2
```

Druga naredba provodi 5 tačnih provjera početnog poteza i 100 partija na pet većih tabli, po 10 za svaki tip protivnika. `--exp2-games` može se povećati uz isto obrazloženje. Fajlovi: `exp2_odd_exact.csv`, `exp2_odd_games.csv`, `exp2_odd_summary.csv`, `exp2_odd_wins.png` i `run_metadata_exp2.json`.

### Eksperiment 3 – uticaj maksimalne dubine

Na tablama 6 × 6 i 10 × 10 porede se maksimalne dubine 1, 2, 3 i 4. Za svaku dubinu koriste se iste početne pozicije generisane iz dva legalna poteza i iste postavke slučajnog protivnika. Bilježe se stopa pobjeda, vrijeme, čvorovi, stvarno završena dubina i procenat poteza koji su dostigli ciljnu dubinu. Maksimalna dubina nije nužno ostvarena dubina.

```cmd
python -m src.experiments --only exp3 --exp3-games 2 --exp3-time-limit 0.05 --exp3-opening-moves 2 --seed 2026 --output-dir results/pilot_exp3
python -m src.experiments --only exp3 --exp3-games 40 --exp3-time-limit 0.25 --exp3-opening-moves 2 --seed 2026 --output-dir results/exp3
```

Druga naredba provodi 320 partija (2 dimenzije × 4 dubine × 40 partija), sa 20 pozicija i obje uloge AI igrača po postavci. Fajlovi: `exp3_starting_positions.csv`, `exp3_depth_games.csv`, `exp3_depth_summary.csv`, `exp3_depth_comparison.png` i `run_metadata_exp3.json`.

## Ograničenja i rezultati

Selektivna pretraga većih pozicija ne garantuje optimalan potez. Postizanje optimalnosti na testiranim neparnim tablama provjerava se odvojeno od procjene opšte snage igrača. Vremenske postavke i njihove posljedice trebaju se obrazložiti u seminarskom radu. Zvanične brojčane rezultate dodati tek nakon izvršavanja eksperimenata na vlastitom računaru.
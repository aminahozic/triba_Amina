# Dnevnik rada na projektu Triba

Ovdje ću bilježiti važnije korake tokom izrade projekta, probleme na koje naiđem i razloge zbog kojih sam odabrala određena rješenja.

## 24.12.2026. – Početak rada

Na početku sam razmatrala dvije ideje za projekat: program za organizaciju distribucije robe i izradu računarskog igrača za Tribu. Odlučila sam se za Tribu jer mi pruža priliku da se više posvetim algoritmima pretrage i primjeni gradiva iz vještačke inteligencije.

Prvi zadatak bio je pripremiti razvojno okruženje i organizovati strukturu projekta. Odlučila sam koristiti Python, a za praćenje izmjena Git i GitHub.

### Prvi izbori u implementaciji

Za osnovu računarskog igrača odabrala sam Negamax algoritam s alfa-beta odsijecanjem. Planiram koristiti i iterativno produbljivanje kako bi program mogao prvo pronaći plića rješenja, a zatim postepeno proširivati pretragu.

Kod predstavljanja table odlučila sam se za bitmaske, jer omogućavaju jednostavnije praćenje zauzetih i uklonjenih tačaka.

Pored same pretrage, planiram uključiti Zobrist transpozicijsku tabelu, Killer poteze i tabelu historije.

### Geometrijski dio

Za provjeru poteza koristim cjelobrojne koordinate. Na taj način izbjegavam probleme koji bi mogli nastati zbog zaokruživanja decimalnih vrijednosti.

Posebno je važno razlikovati dvije situacije:
- Tačka koja je uklonjena ne može se koristiti kao vrh trougla.
- Stranica novog trougla može prolaziti preko uklonjene tačke.

Također, potrebno je omogućiti postavljanje jednog trougla unutar drugog, pod uslovom da se njihove stranice ne presijecaju niti dodiruju.

### Odakle su pojedine ideje

Kako bi mi sve bilo jasno i uredno dokumentovano za seminarski rad i odbranu, odvojila sam porijeklo svake tehnike:

- **Iz gradiva predmeta KN210 (Poglavlja 02 i 03):** iterativno produbljivanje, Negamax trik, alfa-beta odsijecanje, osnovna ideja da se dobri potezi iz sličnih pozicija gledaju prvi, razlika između Shannonovog Tipa A i Tipa B te horizont efekat u završnici.
- **Ideje drugih autora pronađene u literaturi i online izvorima:**
  - Zobrist heširanje (Albert Zobrist, 1970.) i transpozicijska tabela, opisani na Chess Programming Wiki i Wikipedia — prilagodila sam ih Tribi tako što ključeve pridružujem ivicama trouglova, a ne figurama.
  - Killer Heuristic, History Heuristic (Jonathan Schaeffer) i rad s bitmaskama (bitboards) — standardne ideje iz šahovskih i drugih igara na tabli (Chess Programming Wiki).
  - Simetrijska redukcija pomoću simetrija pravougaonika ($D_2$, 4 transformacije) i kvadrata ($D_4$, 8 transformacija) — ideja koja se koristi u igrama poput križić-kružića i Goa (Chess Programming Wiki, Wikipedia).
  - Cjelobrojni test orijentacije, provjera presjeka duži, pronalaženje tačaka mreže na duži preko `gcd` i sortiranje tačaka po polarnom uglu(poznato iz algoritama poput Graham scan) — standardni postupci iz računarske geometrije (CP-Algorithms, Wikipedia, udžbenik CLRS).
  - Strategija ogledala (copycat / mirroring iz kombinatorne teorije igara, Tweedledum and Tweedledee princip) — poznata iz igara poput Cram, Domineering i Mirror Go(Wikipedia, Sensei's Library).

- **Uz pomoć AI alata (Gemini):** alat sam koristila za razradu, sužavanje i prilagođavanje tih ideja baš pravilima Tribe. Konkretno, Gemini mi je pomogao da spojim sortiranje po uglu i Shannonov Tip B u koncept „radarskog zamaha“, da dodam lokalni Collinearity Kill (vlastiti radni naziv za pravilo izvedeno iz kolinearnosti u Tribi).



### Zaključani skup tehnika

- **Radarski zamah + lokalni Collinearity Kill:** iz najvažnijih slobodnih tačaka biram kandidate uglovnim skeniranjem vidljivih tačaka, uključujući trouglove koji namjerno prolaze preko kolinearnih tačaka te poteze koji sve preostale tačke na tabli ili u maloj okolini ostavljaju kolinearnim.
- **Strategija ogledala:** za simetrične neparne table (kada igram kao prvi igrač) prvi trougao dijeli tablu na dva odvojena simetrična dijela, pa se svaki protivnikov potez kopira preko ose.
- **Simetrijska redukcija u transpozicijskoj tabli:** za svaku tablu čuvam samo simetrije koje ne mijenjaju skup uklonjenih tačaka (do 4 na pravougaonim i do 8 na kvadratnim tablama), a kao ključ stanja uzimam najmanji od njihovih Zobrist heševa.
- **Exact Endgame Switch po aktivnim tačkama:** ne brojim sve slobodne tačke nego samo one koje mogu učestvovati bar u jednom legalnom trouglu. Čim broj takvih aktivnih tačaka pređe zadani prag, prekidam brojanje; kad padne na prag ili ispod njega, gasim filtriranje kandidata i prelazim na potpunu listu legalnih trouglova.


### Plan za nastavak

Nakon završetka osnovne reprezentacije table i testova (`src/geometry.py`, `src/board.py`, `tests/test_board.py`) slijedi implementacija generatora mogućih poteza, procjene pozicije, strategije ogledala i algoritma kojim će računar birati svoje poteze.

## 26.12.2026. – Razrada generatora poteza i procjene pozicije

Jedan od glavnih problema koji sam uočila kod Tribe jeste veliki broj mogućih poteza, posebno na većim tablama. Razmatrala sam generisanje svih kombinacija triju slobodnih tačaka, ali taj pristup zahtijeva previše vremena. Zbog toga sam se odlučila za selektivno generisanje kandidata na osnovu vidljivosti i rasporeda tačaka. Za procjenu pozicije odabrani su parnost potencijalnih poteza, mobilnost, blokiranje dodatnih tačaka i lokalna kolinearnost. U malim završnicama predviđen je potpuni skup legalnih poteza.

## 27.12.2026. – Razrada računarskog igrača i planiranje eksperimenata

Kao osnovu igrača zadržala sam Negamax s alfa-beta odsijecanjem i iterativnim produbljivanjem uz vremensko ograničenje. Razmatrana su ubrzanja putem transpozicijske tabele, simetrija i uređenja poteza. Za neparne table razrađena je strategija ogledala. Za eksperimente je planirano mjerenje pobjeda, poraza, ostvarenih dubina, vremena i broja čvorova. Kao treći eksperiment odabrano je poređenje maksimalnih dubina pretrage.

## 28.12.2026. – Pregled pretrage i korekcija eksperimenata

U prethodnoj verziji generisanje kandidata na listovima stabla bilo je skupo. Probno mjerenje u privremenoj kopiji pokazalo je da sa 100 ms algoritam često nije završavao ni prvi nivo. Uz pomoć ChatGPT-a revidirani su generator kandidata, vremenske provjere, rezervni potez i korištenje transpozicijske tabele. Rezultati selektivne pretrage služe za redoslijed poteza, a pouzdane granice zadržane su u potpunoj završnici.

Prvi eksperiment dopunjen je zapisivanjem pojedinačnih partija, statistika i mogućnošću nastavka. Ranije planirana ablacija simetrijske redukcije zamijenjena je provjerom optimalnog početnog poteza i strategije ogledala na neparnim tablama, u skladu s obaveznim drugim eksperimentom. Treći eksperiment ostaje poređenje dubina.

Probna mjerenja sa 100 i 250 ms poslužila su za izbor budžeta. Pokrenula sam pilot od 10 partija po veličini sa 250 ms. Na 6 × 6 zabilježene su 4/10 pobjeda, na 10 × 10 5/10, a na 20 × 20 3/10. Zbog malog uzorka ovo nije bio konačni rezultat.

## 29.12.2026. – Izvršavanje eksperimenata i analiza rezultata

Izvršeni su eksperimenti predviđeni projektom. Rezultati su sačuvani u CSV i PNG fajlovima. Prvo kompletno mjerenje AI-ja protiv slučajnog protivnika obuhvatilo je 3000 partija i 1608 pobjeda (53,60%). U analizi vremena uočeno je ekstremno odstupanje kod jedne partije na tabli 20 × 20, pa rezultat vremena nije bio reprezentativan. Laptop je tokom izvršavanja bio prekinut/režim mirovanja je predstavljao problem pri mjerenju.

Uz pomoć ChatGPT-a pripremljena je skripta `analyze_all_losses.py` koja analizira sačuvane historije poraza bez ponovnog odigravanja svih partija. Razdvojila sam konačne rezultate, probne rezultate i sigurnosne kopije.

## 30.12.2026. – Ponovljeno mjerenje, testiranje aplikacije i dokumentovanje

Ponovila sam eksperiment 1 s budžetom od 250 ms. Zabilježeno je 1598 pobjeda (53,27%) i 1402 poraza. Pokrenula sam analizu svih 1402 poraza: u 15 partija pronađen je dokazani propust pobjedničkog poteza, u 1096 već gubitnička završnica, a u 291 uzrok nije dokazan. Izlazni fajl `timing_outliers.csv` nije sadržavao nijedan zapis iznad praga ove analize (2500 ms).

Provjerila sam web aplikaciju pokretanjem servera, igranjem čovjek–AI, pregledom table 13 × 13 i prikazom izbačenih tačaka. Koordinate počinju od nule, a izbačena tačka može se nalaziti na stranici legalnog trougla, ali ne smije biti vrh. Ažurirani su README i dokumentacija. Rezultati i analiza poslani su na GitHub; uspješan push prikazan je u terminalu (commit b7542dc).

## 31.12.2026. – Veći vremenski budžet i konačna mjerenja

Nisam bila zadovoljna stopom pobjeda s 250 ms, pa sam ispitala može li više vremena za pretragu poboljšati igru bez promjene osnovnog algoritma. Pilot s 2 s po potezu na 6 × 6 dao je 83 pobjede u 100 partija. Zasebno mjerenje od 1000 partija na istoj tabli dalo je 880 pobjeda (88%). U tom zasebnom izvršavanju uočen je problem režima mirovanja laptopa, pa je važno razlikovati vrijeme stvarne pretrage od vremena provedenog u mirovanju.

Pokrenula sam sva tri eksperimenta u jednom izvršavanju:

```cmd
python -m src.experiments --only all --exp1-games 1000 --time-limit 2 --max-depth 4 --exp2-games 10 --exp2-depth 3 --exp2-time-limit 0.1 --exp3-games 40 --exp3-time-limit 1 --exp3-opening-moves 2 --seed 2026 --output-dir results/final_2s
```

Izvršavanje je završeno za 88 995,71 s, odnosno približno 24 sata i 43 minute. Rezultati eksperimenta 1 su:

| Tabla | 250 ms | Konačno 2 s | Porazi pri 2 s |
|---|---:|---:|---:|
| 6 × 6 | 58,4% | 87,5% | 125 |
| 10 × 10 | 50,8% | 60,5% | 395 |
| 20 × 20 | 50,6% | 49,6% | 504 |

Zaključak: budžet od 2 s značajno je povezan s boljim rezultatom na 6 × 6 i 10 × 10. Ukupno je ostvareno 1976 pobjeda i 1024 poraza iz 3000 partija (65,87%). Na 20 × 20 duže vrijeme nije poboljšalo stopu pobjeda, pa prostor za unapređenje prvenstveno vidim u generatoru kandidata i evaluaciji.

U eksperimentu 2 potvrđeno je svih pet tačnih provjera početnog poteza, a na većim neparnim tablama ostvareno je 100/100 pobjeda. U eksperimentu 3, pri maksimalnoj dubini 4, rezultat je 92,5% na 6 × 6 i 50% na 10 × 10. I dalje nije isto zadati dubinu i stvarno je dostići.

Pokrenula sam analizu konačnog eksperimenta naredbom:

```cmd
python analyze_all_losses.py results/final_2s/exp1_ai_vs_random_games.csv
```

Analiza 1024 poraza trajala je približno 171,2 s. Utvrđene su četiri partije s dokazanim propustom (0,39%), 896 s već gubitničkom završnicom (87,50%) i 124 bez dokazanog uzroka (12,11%). Sva četiri dokazana propusta registrovana su na tabli 20 × 20. Pri podrazumijevanom pragu analize od 2500 ms zabilježena je jedna dobijena partija s najdužim AI potezom od 3302,505 ms na tabli 20 × 20. Taj potez premašuje budžet 2 s, ali ne prag 20 s. Zaključila sam da detaljna analiza završnica ne dokazuje optimalnost ranijih poteza.

Pregledala sam i ispis statistike pobjeda i poraza iz `win_loss_search.csv`. U svih šest grupa porazi su imali nešto veću prosječnu dubinu i duže vrijeme pretrage. Na najvećoj tabli udio pretraga s dubinom nula bio je 0,01–0,03%, a udio rezervnih poteza prikazan je kao 0,0% u svim grupama. To nije dokaz uzroka poraza, ali pokazuje da samo duža pretraga ne garantuje pobjedu.

Uz pomoć ChatGPT-a unesene su stvarne vrijednosti iz konzolnog ispisa u README, dnevnik, analizu poraza i seminarski rad te dopunjena AI izjava.

### Preostale završne provjere

- Pokrenuti `python -m pytest -v --durations=10` na lokalnoj završnoj verziji i evidentirati stvarni ispis.
- Provjeriti i sačuvati CSV fajlove analize 1024 poraza i metapodatke iz `results/final_2s/`.
- Pregledati seminarski rad, izvore i opis upotrebe AI alata.
- Dodati konačnu dokumentaciju i rezultate na GitHub uz stvarni datum commita.
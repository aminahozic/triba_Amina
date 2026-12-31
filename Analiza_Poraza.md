# Analiza poraza – eksperiment 1 (konačno mjerenje, 2 s)

## 1. Zbirna analiza

Konačno izvršavanje AI protiv slučajnog igrača obuhvatilo je po 1000 partija na tri table uz maksimalnu dubinu 4, vremenski budžet 2 s i osnovni seed 2026. U svakoj grupi P1 i P2 ima 500 partija.

| Tabla | Uloga AI | Pobjede | Porazi | Stopa poraza |
|---|---|---:|---:|---:|
| 6 × 6 | P1 | 439 | 61 | 12,2% |
| 6 × 6 | P2 | 436 | 64 | 12,8% |
| 10 × 10 | P1 | 313 | 187 | 37,4% |
| 10 × 10 | P2 | 292 | 208 | 41,6% |
| 20 × 20 | P1 | 245 | 255 | 51,0% |
| 20 × 20 | P2 | 251 | 249 | 49,8% |
| **Ukupno** | | **1976** | **1024** | **34,13%** |

Na 6 × 6 izgubljeno je 125 partija (12,5%), na 10 × 10 395 (39,5%), a na 20 × 20 504 (50,4%). Najveća tabla čini 49,22% svih poraza. Uloga P1 ukupno ima 503 poraza, a P2 521.

## 2. Poređenje s ranijim mjerenjem

| Tabla | Porazi s 250 ms | Porazi s 2 s | Promjena |
|---|---:|---:|---:|
| 6 × 6 | 416 | 125 | −291 |
| 10 × 10 | 492 | 395 | −97 |
| 20 × 20 | 494 | 504 | +10 |
| **Ukupno** | **1402** | **1024** | **−378** |

Ukupna stopa pobjeda povećana je s 53,27% na 65,87% (+12,60 procentnih poena). Smanjeno je 378 poraza, odnosno oko 26,96% u odnosu na broj poraza ranijeg mjerenja. Najveći napredak uočava se na 6 × 6. Za poređenje samo vremenskog budžeta potrebno je potvrditi jednakost ostalih postavki i identitet koda.

| Tabla | Prosječna dubina (2 s) | Prosječno vrijeme AI poteza (2 s) | Stopa pobjeda (2 s) |
|---|---:|---:|---:|
| 6 × 6 | 2,29 | 1118,59 ms | 87,5% |
| 10 × 10 | 2,27 | 1645,10 ms | 60,5% |
| 20 × 20 | 2,14 | 1891,74 ms | 49,6% |

Na većim tablama znatno više vremena troši se na generisanje i provjeru poteza, a ostvarena dubina je niža. Selektivni generator može izostaviti dobar potez, a evaluacija može loše procijeniti poziciju. To su moguća objašnjenja, ne dokazani uzroci pojedinačnih poraza. Na 20 × 20 interval pobjeda 46,51–52,69% uključuje 50%.

## 3. Analiza pojedinačnih poraza

Skripta `analyze_all_losses.py` ponavlja sačuvane historije poraza. Za posljednja tri AI poteza ispituje završnicu s najviše devet aktivnih tačaka potpunom pretragom. Klasifikacija:

- **Dokazani propust:** prije AI poteza postojala je pobjednička strategija, ali poslije stvarnog poteza protivnik ima pobjedničku strategiju.
- **Već gubitnička završnica:** u provjerenom dijelu završnice AI je bio u gubitničkoj poziciji. Greška je mogla nastati ranije.
- **Nedokazan uzrok:** u okviru dostupne analize nije utvrđen uzrok. Ne znači da greške nije bilo.

### Ranije izvršavanje (250 ms) – historijski podaci

| Tabla | Uloga | Porazi | Dokazani propust | Već gubitnička | Nedokazan uzrok |
|---|---|---:|---:|---:|---:|
| 6 × 6 | P1 | 220 | 0 | 110 | 110 |
| 6 × 6 | P2 | 196 | 0 | 144 | 52 |
| 10 × 10 | P1 | 247 | 1 | 183 | 63 |
| 10 × 10 | P2 | 245 | 5 | 186 | 54 |
| 20 × 20 | P1 | 253 | 8 | 239 | 6 |
| 20 × 20 | P2 | 241 | 1 | 234 | 6 |
| **Ukupno** | | **1402** | **15** | **1096** | **291** |

Ti brojevi pripadaju isključivo ranijem izvršavanju i ne predstavljaju klasifikaciju konačnih 1024 poraza.

### Konačno izvršavanje (2 s) – stvarni rezultati

Iz korijena projekta izvršena je naredba:

```cmd
python analyze_all_losses.py results/final_2s/exp1_ai_vs_random_games.csv
```

Obrađena je historija svih 1024 izgubljene partije za približno 171,2 s. Sljedeća tabela preuzeta je iz završnog konzolnog ispisa.

| Tabla | Uloga AI | Porazi | Dokazani propusti | Već gubitnička završnica | Nedokazan uzrok |
|---|---|---:|---:|---:|---:|
| 6 × 6 | P1 | 61 | 0 | 29 | 32 |
| 6 × 6 | P2 | 64 | 0 | 48 | 16 |
| 10 × 10 | P1 | 187 | 0 | 159 | 28 |
| 10 × 10 | P2 | 208 | 0 | 180 | 28 |
| 20 × 20 | P1 | 255 | 2 | 242 | 11 |
| 20 × 20 | P2 | 249 | 2 | 238 | 9 |
| **Ukupno** | | **1024** | **4** | **896** | **124** |

| Kategorija poraza | Broj partija | Udio u porazima |
|---|---:|---:|
| Dokazani propust | 4 | 0,39% |
| Već gubitnička završnica | 896 | 87,50% |
| Nedokazan uzrok | 124 | 12,11% |
| **Ukupno** | **1024** | **100,00%** |

U četiri partije, sve na tabli 20 × 20 (dvije kao P1 i dvije kao P2), u pregledanim potezima dokazan je prelaz iz pobjedničke u gubitničku poziciju. U 896 partija posljednji AI potez bio je iz matematički gubitničke pozicije. U 124 partije uzrok nije utvrđen u pregledanim potezima, zbog veličine pozicije ili zato što nije pronađen dokazani propust. To nije dokaz da u ostalim partijama nije bilo grešaka. Broj partija s dokazanim propustom opao je sa 15 na 4 u odnosu na ranije mjerenje; to je poređenje dvije eksperimentalne serije, a ne dokaz da je duže vrijeme jedini uzrok razlike.

### Poređenje statistike pretrage u pobjedama i porazima

Izvještaj `win_loss_search.csv`, dostavljen u cijelosti kao konzolni ispis, obuhvata svih 3000 partija, razdvojenih po tabli, ulozi AI-ja i ishodu. Prosječna dovršena dubina računa se po pretraženom AI potezu, a vrijeme po AI potezu.

| Tabla | Uloga | Dubina u pobjedama | Dubina u porazima | Vrijeme u pobjedama (ms) | Vrijeme u porazima (ms) |
|---|---|---:|---:|---:|---:|
| 6 × 6 | P1 | 2,259 | 2,384 | 1180,41 | 1360,05 |
| 6 × 6 | P2 | 2,300 | 2,437 | 1010,04 | 1199,42 |
| 10 × 10 | P1 | 2,216 | 2,284 | 1635,47 | 1712,21 |
| 10 × 10 | P2 | 2,275 | 2,365 | 1593,94 | 1670,25 |
| 20 × 20 | P1 | 2,097 | 2,130 | 1888,12 | 1909,76 |
| 20 × 20 | P2 | 2,156 | 2,158 | 1869,01 | 1900,05 |

U svih šest kombinacija AI u porazima prosječno troši više vremena po potezu i ostvaruje nešto veću prosječnu dubinu. Najmanja razlika u dubini je na 20 × 20 kao P2: 2,158 u porazima i 2,156 u pobjedama. Veće vrijeme ili veća dubina u ovim grupama ne garantuju pobjedu. Moguće je da su nepovoljne ili složenije pozicije zahtijevale više pretrage; podaci ne utvrđuju uzročni odnos.

Na 6 × 6 i 10 × 10 udio pretraga s dubinom 0 u svim grupama iznosi 0,0%, dok je na 20 × 20 između 0,01% i 0,03%. Udio rezervnih poteza (`fallback_pct`) u svim grupama prikazan je kao 0,0%. Izvještaj je zaokružen, pa vrijednost 0,0% ne garantuje nužno apsolutno odsustvo takvih poteza. Najveća tabla ima prosječnu dovršenu dubinu približno 2,1 u svim grupama i vrijeme blizu budžeta od dvije sekunde. Dalji napredak stoga zahtijeva ispitivanje selekcije kandidata i procjene pozicija, a ne samo produžavanje budžeta.

### Vremenska odstupanja

Dostavljeni ispis datoteke `timing_outliers.csv` sadrži jedan red:

| Tabla | Uloga | Indeks partije | Seed partije | Ishod AI | Trajanje partije (s) | Najduži AI potez (ms) |
|---|---|---:|---|---|---:|---:|
| 20 × 20 | P2 | 475 | 9410370666859538913 | Pobjeda | 75,3633 | 3302,505 |

Naredba je pokrenuta s podrazumijevanim parametrom `--budget-ms 250`. Skripta prijavljuje vrijednosti iznad desetostrukog budžeta, pa je prag bio 2500 ms. Najduži evidentirani AI potez (3,303 s) prelazi stvarni budžet od 2 s, ali ne prelazi prag 20 s, prilagođen tom budžetu. Prema dostavljenom ispisu ne postoji zabilježeni ekstrem iznad 20 s. To ne znači da su svi potezi trajali manje od 2 s niti utvrđuje uzroke prekoračenja. Parametar budžeta utiče samo na vremenski izvještaj, ne na klasifikaciju poraza.

### Provjera i reprodukcija

Izlazni direktorij stvarno izvršene analize je `results/final_2s/loss_analysis/`. Pregled pojedinačnih izvještaja izvršava se odvojenim naredbama:

```cmd
type results\final_2s\loss_analysis\loss_summary.csv
type results\final_2s\loss_analysis\win_loss_search.csv
type results\final_2s\loss_analysis\timing_outliers.csv
type results\final_2s\loss_analysis\analysis_metadata.json
```

Opcionalno se može ponoviti analiza s pragom 20 s, bez ponavljanja partija i prepisivanja prethodnih izlaza:

```cmd
python analyze_all_losses.py results/final_2s/exp1_ai_vs_random_games.csv --budget-ms 2000 --output-dir results/final_2s/loss_analysis_2s
```

Klasifikacija, statistika `win_loss_search.csv` i vremenski zapis zasnivaju se na dostavljenim konzolnim ispisima. Detaljni redovi `loss_games.csv` i `loss_moves.csv` nisu nezavisno pregledani pri izradi ove dokumentacije.

## 4. Zaključak

Veći vremenski budžet povezan je s osjetnim napretkom na 6 × 6 i 10 × 10, ali povećanje vremena nije dovoljno da riješi problem kvaliteta igre na 20 × 20. Za dalji rad prednost imaju smanjenje troška generatora, bolji izbor kandidata i preciznija evaluacija pozicija. Analiza je potvrdila četiri partije s propuštenim pobjedničkim potezom u pregledanoj završnici. U 896 partija završnica je već bila gubitnička, što ukazuje na važnost boljih odluka ranije u igri; za 124 partije uzrok nije dokazan. Analiza ne dokazuje optimalnost svih ranijih poteza.

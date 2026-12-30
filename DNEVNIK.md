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

Jedan od glavnih problema koji sam uočila kod Tribe jeste veliki broj mogućih poteza, posebno na većim tablama. Razmatrala sam mogućnost generisanja svih kombinacija triju slobodnih tačaka, ali takav pristup zahtijevao bi previše vremena.

Zbog toga sam se odlučila za selektivno generisanje kandidata na osnovu vidljivosti tačaka i njihovog rasporeda. Ideja je da se izdvoje perspektivni trouglovi prije pokretanja detaljnije pretrage.

Također sam razmatrala na koji način procijeniti kvalitet pozicije kada nije moguće pretražiti stablo igre do kraja. Kao kriterije odabrala sam parnost potencijalnih poteza, mobilnost, blokiranje dodatnih tačaka i lokalnu kolinearnost.

U završnim fazama igre, kada se broj aktivnih tačaka dovoljno smanji, odlučila sam omogućiti razmatranje svih legalnih poteza.

## 27.12.2026. – Razrada računarskog igrača i planiranje eksperimenata

Kao osnovu računarskog igrača zadržala sam Negamax s alfa-beta odsijecanjem. Razmatrala sam korištenje fiksne dubine pretrage, ali sam zbog različitih veličina tabli odabrala iterativno produbljivanje uz vremensko ograničenje.

Za dodatno ubrzanje pretrage odlučila sam koristiti transpozicijsku tabelu i simetrije table, kao i heuristike za određivanje redoslijeda poteza.

Posebno sam razmatrala ponašanje igrača na tablama s neparnom dimenzijom. Ideja strategije ogledala jeste da prvi igrač odgovara na protivnikove poteze njihovim preslikavanjem preko odgovarajuće ose simetrije.

Razradila sam i način izvršavanja eksperimenata. Odlučila sam evidentirati broj pobjeda i poraza, trajanje pretrage, ostvarenu dubinu i broj posjećenih čvorova. Za treći eksperiment odabrala sam ispitivanje uticaja različitih dubina pretrage na uspješnost računarskog igrača.

Naredni korak je provjera ispravnosti implementacije i mjerenje njene efikasnosti prije izvršavanja kompletnog broja eksperimentalnih partija.


## 28.12.2026. – Pregled pretrage i korekcija eksperimenata

U prethodnoj verziji AI je koristio Negamax, alfa-beta odsijecanje i iterativno produbljivanje, ali je generisanje kandidata na listovima bilo skupo. U probnom mjerenju na privremenoj kopiji projekta pokazalo se da uz budžet od 100 ms algoritam često nije završavao ni prvi nivo pretrage.

Zadržan je osnovni algoritam, a izmijenjen broj kandidata i rad generatora u različitim dijelovima stabla. Dodane su češće provjere vremenskog ograničenja i mogućnost zadržavanja najboljeg pregledanog poteza kada prva iteracija ne završi. Razmatrano je i povećavanje vremenskog budžeta, ali bi ono bez optimizacije produžilo trajanje 3000 partija.

Transpozicijska tabela sada koristi rezultate selektivne pretrage za redoslijed poteza, umjesto za pouzdana odsijecanja: izbor radar-kandidata zavisi od posljednjeg poteza, pa nije dovoljan samo zajednički heš stanja. U maloj potpunoj završnici zadržano je korištenje granica.

Prvi eksperiment dopunjen je zapisivanjem pojedinačnih partija, historijom poraza, dodatnim statistikama i mogućnošću nastavka nakon prekida. Za drugi eksperiment ranije planirano poređenje simetrijske redukcije zamijenjeno je provjerom optimalnosti AI-ja na neparnim tablama prema zahtjevu zadatka. Na malim tablama početni potez provjerava nezavisna potpuna pretraga; na većim se igra protiv slučajnog i Negamax protivnika sa slučajnim prvim odgovorom. Treći eksperiment ostaje poređenje dubina.

U privremenoj kopiji uz AI pomoć izvršene su probne partije i regresijski testovi. Konačni rezultati nisu još utvrđeni.



### Lokalna provjera

- Nakon izmjena pokrenuti su automatski testovi. Uspješno su prošla 33 testa i 7 podtestova, uz ukupno vrijeme izvršavanja od 2,66 sekundi.
- Izvršena su probna mjerenja s vremenskim ograničenjima od 100 ms i 250 ms po potezu. Ograničenje od 250 ms omogućilo je ostvarivanje veće prosječne dubine pretrage, posebno na tabli 20×20.
- Za prvi obavezni eksperiment odabrano je vremensko ograničenje od 250 ms i maksimalna dubina pretrage 4. Ovaj izbor predstavlja kompromis između kvaliteta pretrage, vremena čekanja na potez i ukupnog trajanja eksperimenta.
- Pripremljeni su posebni direktoriji za konačne rezultate kako bi se oni razlikovali od prethodnih probnih mjerenja.
- Uvedeno je periodično zapisivanje rezultata pojedinačnih partija, što omogućava nastavak eksperimenta nakon prekida bez ponovnog odigravanja već završenih partija.
- Izmjene implementacije pripremljene su uz pomoć AI alata, nakon čega su prenesene u lokalni projekat i provjerene pokretanjem testova i probnih eksperimenata.






## 29.12.2026. – Izvršavanje eksperimenata i pregled rezultata

Nakon provjere ispravnosti implementacije završeno je izvršavanje sva tri eksperimenta. Rezultati su sačuvani u odvojenim direktorijima unutar foldera `results`, zajedno s konfiguracijom, statističkim podacima i grafičkim prikazima.

### Prvi obavezni eksperiment – AI protiv slučajnog igrača

Odigrano je ukupno 3000 partija na tablama 6×6, 10×10 i 20×20, odnosno po 1000 partija za svaku veličinu table. Računarski igrač je na svakoj tabli odigrao 500 partija kao prvi i 500 partija kao drugi igrač.

Dobijeni su sljedeći rezultati:

| Veličina table | AI kao prvi igrač | AI kao drugi igrač | Ukupna uspješnost |
|---|---:|---:|---:|
| 6×6 | 54,6% | 62,2% | 58,4% |
| 10×10 | 53,8% | 51,2% | 52,5% |
| 20×20 | 49,2% | 50,6% | 49,9% |

Računarski igrač ostvario je ukupno 1608 pobjeda i 1392 poraza.

Primijetila sam da se uspješnost računarskog igrača smanjuje s povećanjem dimenzija table. Na većim tablama raste broj mogućih poteza, zbog čega algoritam unutar istog vremenskog ograničenja ostvaruje manju dubinu pretrage.

Na tabli 6×6 rezultati pokazuju prednost nad slučajnim igračem, dok na većim tablama nije utvrđena statistički značajna prednost na osnovu ukupnih intervala pouzdanosti.

Tokom izvršavanja eksperimenta došlo je do prekida, ali zahvaljujući zapisivanju pojedinačnih partija eksperiment je nastavljen bez ponavljanja prethodno završenih partija.

Uočeno je i neuobičajeno odstupanje u izmjerenom vremenu na tabli 20×20. Potrebno je dodatno pregledati pojedinačna mjerenja prije donošenja zaključka o uzroku odstupanja.

### Drugi obavezni eksperiment – table s neparnom dimenzijom

Provjerena je strategija ogledala na tablama s najmanje jednom neparnom dimenzijom.

Na tablama 3×3, 3×4, 4×3, 5×3 i 4×5 potpunom pretragom potvrđeno je da odabrani početni potez vodi u pobjedničku poziciju.

Na većim tablama 5×5, 5×6, 6×7, 9×10 i 19×20 izvršeno je ukupno 100 eksperimentalnih partija protiv slučajnog igrača i Negamax protivnika sa slučajnim prvim odgovorom.

Računarski igrač ostvario je pobjedu u svih 100 partija.

Ovi rezultati pokazuju uspješnost primijenjene strategije u ispitivanim primjerima. Ipak, eksperimentalni rezultati na većim tablama sami po sebi ne predstavljaju matematički dokaz optimalnosti za sve moguće protivničke poteze.

### Treći eksperiment – uticaj dubine pretrage

Cilj trećeg eksperimenta bio je ispitati koliko povećavanje maksimalne dubine pretrage utiče na kvalitet igre i vrijeme potrebno za izbor poteza.

Ispitane su dubine 1, 2, 3 i 4 na tablama 6×6 i 10×10. Za svaku kombinaciju veličine table i maksimalne dubine odigrano je 40 partija, što ukupno iznosi 320 partija.

Radi uporedivosti rezultata korištene su iste početne pozicije za različite dubine, uz vremensko ograničenje od jedne sekunde po potezu.

| Maksimalna dubina | Uspješnost na 6×6 | Uspješnost na 10×10 |
|---|---:|---:|
| 1 | 42,5% | 32,5% |
| 2 | 70,0% | 47,5% |
| 3 | 85,0% | 47,5% |
| 4 | 87,5% | 52,5% |

Na tabli 6×6 povećanjem maksimalne dubine sa 1 na 4 uspješnost je porasla za 45 procentnih poena. Na tabli 10×10 porast je iznosio 20 procentnih poena.

Povećanje dubine istovremeno je dovelo do povećanja vremena pretrage i broja posjećenih čvorova.

Primijetila sam da zadana maksimalna dubina ne znači da će algoritam uvijek uspjeti ostvariti tu dubinu. Na tabli 10×10 maksimalna dubina 4 ostvarena je u samo 5,79% AI poteza zbog ograničenog vremena pretrage.

Rezultati ukazuju na to da dublja pretraga može poboljšati kvalitet igre, posebno na manjim tablama. Međutim, povećavanje maksimalne dubine nije dovoljno samo po sebi ako algoritam nema dovoljno vremena da je ostvari.

Treći eksperiment završen je za približno 13 minuta.

### Organizacija rezultata i naredni koraci

Konačni rezultati eksperimenata organizovani su u direktorije:

- `results/exp1/`
- `results/exp2/`
- `results/exp3/`

Probna mjerenja i sigurnosne kopije odvojeni su od konačnih rezultata.

Izmjene programskog koda, rezultati eksperimenata i dokumentacija evidentirani su kroz posebne Git commitove i preneseni na GitHub.

Naredni korak je detaljniji pregled izgubljenih partija iz prvog eksperimenta. Potrebno je istražiti da li su porazi povezani s ograničenom dubinom pretrage, heurističkim izborom kandidata ili propuštenim pobjedničkim potezima. Nakon toga slijedi dopuna dokumentacije konačnim zaključcima.


### Analiza izgubljenih partija

Nakon završetka prvog eksperimenta izvršena je dodatna analiza svih 1392 izgubljenih partija korištenjem prethodno sačuvanih historija poteza.

Analiza je izvršena za 139,61 sekundu. U sedam partija dokazano je postojanje propuštenog pobjedničkog poteza, dok je u 1111 partija utvrđeno da se računarski igrač u provjerenom dijelu završnice već nalazio u gubitničkoj poziciji. Za preostale 274 partije uzrok poraza nije pouzdano utvrđen.

Rezultati ukazuju na potrebu za daljim unapređenjem procjene pozicije i selekcije kandidata, posebno na većim tablama, gdje vremensko ograničenje otežava ostvarivanje dovoljne dubine pretrage.

Ograničenje ove analize jeste da se potpuna pretraga primjenjuje samo na dovoljno male završne pozicije, zbog čega nije moguće dokazati tačan uzrok svakog poraza.

Rezultati analize sačuvani su u direktoriju `results/exp1/loss_analysis/` radi naknadnog pregleda i ponovljivosti istraživanja.

## 30.12.2026. – Ponovljeno mjerenje i završna provjera aplikacije

Zbog tehničkog prekida i neuobičajenog vremenskog odstupanja tokom prvog eksperimenta izvršeno je ponovno mjerenje s istim zadanim parametrima.

Odigrano je 3000 partija, pri čemu je računarski igrač ostvario 1598 pobjeda i 1402 poraza. Ukupna uspješnost iznosila je 53,27%, a prosječno vrijeme izbora poteza na tabli 20×20 iznosilo je 251,09 ms.

Izvršena je analiza svih 1402 poraza. U 15 partija pronađen je dokazani propušteni pobjednički potez, u 1096 utvrđena je gubitnička pozicija u provjerenom dijelu završnice, dok za 291 partiju uzrok nije pouzdano utvrđen.

Razmatrana je dodatna optimizacija generatora kandidata keširanjem lokalne okoline tačaka. Odlučila sam zadržati postojeću testiranu implementaciju kako bih sačuvala usklađenost programskog koda i izvršenih eksperimenata.

Pokrenuta je web aplikacija i provjeren je prikaz neparnih tabli, posebnih ploča, izbačenih tačaka i historije poteza. Dodatno je razjašnjena razlika između izbačene tačke i tačke blokirane odigranim potezom.

Dokumentacija projekta dopunjena je stvarnim parametrima eksperimenata, rezultatima i uputstvima za pokretanje aplikacije.

Nakon završetka eksperimenata i analize poraza ažurirala sam datoteku README.md. Uskladila sam naredbe za pokretanje aplikacije i eksperimenata sa stvarno korištenim parametrima te dodala ostvarene rezultate, ograničenja algoritma i putanje do generisanih fajlova.

Poređenjem SHA-256 identifikatora izvornog koda u metapodacima potvrđeno je da su sva tri konačna eksperimenta izvršena s istom verzijom implementacije.

U ponovljenom prvom eksperimentu nisu pronađena ekstremna vremenska odstupanja prema definisanom kriteriju analize.

Odlučila sam zadržati trenutni algoritam umjesto uvođenja dodatnih optimizacija koje bi zahtijevale nova eksperimentalna mjerenja.

Preostaje izrada seminarskog rada, završno uređivanje izjave o korištenju AI alata.
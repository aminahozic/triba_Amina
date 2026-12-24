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
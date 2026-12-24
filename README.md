Predmet: Uvod u AI 
Autorica: Amina Hozić


## O čemu se radi?

Ovaj projekat se bavi razvojem programa koji može samostalno igrati Tribu. Pored računarskog igrača, planiram napraviti i jednostavnu web aplikaciju preko koje će korisnik moći pokrenuti partiju, birati način igranja i pratiti tok igre.
Jedan od izazova je napraviti igrača koji će moći donositi dobre odluke i na većim pločama, gdje postoji veliki broj mogućih kombinacija poteza.


## Kako planiram riješiti problem?

Stanje table čuvat ću pomoću bitmaski, odvojeno za tačke zauzete stranicama trouglova i za uklonjene tačke, jer stranica novog trougla smije prolaziti preko uklonjene tačke, ali ona ne smije biti vrh trougla. Sve geometrijske provjere radit ću u cjelobrojnim koordinatama kako bih izbjegla greške zaokruživanja kod decimalnih brojeva i uredno podržala i trouglove nacrtane jedan unutar drugog ako im se stranice ne dodiruju.

Za pronalaženje dobrih poteza koristit ću algoritam pretrage zasnovan na Negamax pristupu. Pretragu ću dodatno optimizovati alfa-beta odsijecanjem i iterativnim produbljivanjem, odnosno postepenim povećavanjem dubine pretrage kako bi program prvo brzo pronašao plića rješenja, a zatim ih poboljšavao.

Kako bi program efikasnije radio i na većim pločama, odlučila sam ugraditi i nekoliko dodatnih metoda. Prije detaljnije pretrage, za odabir perspektivnih poteza koristit ću takozvani radarski zamah: odaberem najvažnije slobodne tačke i oko njih sortiram vidljive susjede po uglu kako bih formirala čiste trouglove, uključujući i one koji namjerno prolaze preko kolinearnih tačaka. Uz to dodajem i lokalni *Collinearity Kill*, kojim prepoznajem poteze koji preostale tačke na cijeloj tabli ili u maloj okolini ostavljaju na jednoj pravoj, čime prestaju biti upotrebljive za nove trouglove.

Da se iste situacije ne bi ponovo analizirale, koristit ću Zobrist transpozicijsku tabelu u kojoj se ključevi računaju na osnovu nacrtanih ivica trouglova, uz simetrijsku redukciju. Na pravougaonim pločama uzimaju se u obzir do četiri simetrije, a na kvadratnim do osam, ali samo one koje čuvaju skup uklonjenih tačaka, kako bi redukcija ostala ispravna i na posebnim pločama. Radi češćeg alfa-beta odsijecanja, bolji redoslijed razmatranja poteza osigurat će *Killer* potezi i tabela historije.

Na simetričnim neparnim pločama, kada program igra kao prvi igrač, koristit će strategiju ogledala: prvim trouglom tabla se dijeli na dva odvojena simetrična dijela, pa se na svaki protivnikov potez odgovara njegovim kopiranjem preko ose simetrije. U završnici, kada broj aktivnih tačaka (onih koje uopšte mogu učestvovati bar u jednom legalnom trouglu) padne na zadani prag ili ispod njega, uključuje se prelaz na tačnu završnicu (*Exact Endgame Switch*): filtriranje kandidata se gasi i pregledaju se svi legalni trouglovi kako se ne bi propustili rijetki pobjednički potezi.

## Porijeklo ideja i dokumentacija

Osnovni dio pretrage (Negamax, alfa-beta odsijecanje, iterativno produbljivanje, osnovna ideja redoslijeda poteza, razlika između Shannonovog Tipa A i Tipa B te horizont efekat) oslanja se na gradivo predmeta KN210 (Poglavlja 02 i 03). Pojedine ideje za ubrzanje i geometriju preuzete su iz poznatih koncepata drugih autora i dostupnih online izvora: Zobristovo heširanje, transpozicijska tabela, *Killer* i *History* heuristika te simetrijska redukcija (*Chess Programming Wiki*), cjelobrojni test orijentacije, presjek duži, tačke mreže preko `gcd` i sortiranje po polarnom uglu (*CP-Algorithms*, udžbenik *CLRS*), te strategija ogledala i grupe simetrija (*Wikipedia*, *Sensei's Library*).

Uz pomoć alata vještačke inteligencije (Gemini) suženi su i prilagođeni prijedlozi specifično za pravila Tribe — posebno spajanje uglovnog skeniranja u radarski zamah, lokalni *Collinearity Kill*, prilagodba simetrija uklonjenim tačkama i prelaz u tačnu završnicu po broju aktivnih tačaka. Tok odluka i detalji o korištenju AI alata vode se u [Dnevniku rada](DNEVNIK.md) i [Izjavi o upotrebi AI alata](AI_IZJAVA.md).

## Raspored programskih dijelova

Projekat je podijeljen u nekoliko jasnih cjelina. Glavni dio programa nalazi se u folderu `src`, gdje će biti smještena pravila igre, cjelobrojne geometrijske operacije, generator kandidata, procjena pozicije, strategija ogledala, algoritmi pretrage i skripte za eksperimente. Dio namijenjen komunikaciji korisnika s programom putem web preglednika nalazit će se u folderu `app`. U folderu `tests` bit će provjere kojima ću utvrđivati da li pojedini dijelovi programa rade ispravno. Materijali, bilješke i seminarski rad nastali tokom izrade čuvat će se u folderu `docs`, dok će u folderu `results` biti podaci i grafici prikupljeni prilikom testiranja i poređenja različitih pristupa.

## Tehnologije

Za realizaciju projekta koristim Python. Za web dio planiram koristiti FastAPI u kombinaciji s HTML-om, CSS-om i JavaScriptom (uz `canvas` prikaz table), dok će `pytest` služiti za provjeru ispravnosti implementacije. Rezultate eksperimenata prikazivat ću pomoću biblioteke Matplotlib.

## Pokretanje

Prije pokretanja potrebno je aktivirati virtuelno okruženje i instalirati biblioteke navedene u `requirements.txt`:

```cmd
.venv\Scripts\activate.bat
pip install -r requirements.txt
python -m pytest
```
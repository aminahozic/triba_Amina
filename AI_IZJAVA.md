




# Izjava o upotrebi alata vještačke inteligencije

**Autorica:** Amina Hozić  
**Predmet:** Uvod u vještačku inteligenciju  
**Projekat:** Računarski igrač za igru Triba

Tokom izrade projekta koristila sam alate vještačke inteligencije Gemini kao pomoć pri razradi ideja, implementaciji algoritama, pronalaženju grešaka, testiranju programa i pripremi dokumentacije.

## Evidencija upotrebe AI alata

| Datum | Alat | Namjena |
|---|---|---|
| 24.12.2026. | Gemini | Razrada početnih ideja, organizacija strukture projekta, izbor metoda pretrage i prilagođavanje geometrijskih algoritama pravilima Tribe. Pomoć pri razradi radarskog zamaha i lokalne kolinearnosti. |
| 24.12.2026. | Gemini | Pomoć pri konfiguraciji razvojnog okruženja, korištenju Git naredbi i rješavanju problema povezanih s repozitorijem. |
| 28.12.2026. | Gemini | Pregled postojećeg programskog koda, pronalaženje nedostataka, generisanje i izmjena dijelova implementacije pretrage, generatora kandidata, evaluacijske funkcije i reprezentacije table. |
| 28.12.2026. | ChatGPT | Pomoć pri implementaciji eksperimenata, automatskih testova, zapisivanju pojedinačnih partija i omogućavanju nastavka eksperimenta nakon prekida. |
| 29.12.2026. | ChatGPT | Izrada skripte za analizu izgubljenih partija, tumačenje eksperimentalnih rezultata, poređenje ostvarene dubine i vremena pretrage te analiza vremenskih odstupanja. |
| 29–30.12.2026. | Gemini | Prijedlog optimizacije generatora kandidata i provjera njenog ponašanja na privremenoj kopiji implementacije. |
| 30.12.2026. | Gemini | Pomoć pri tumačenju pravila igre, testiranju funkcionalnosti aplikacije, uređivanju README-a, dnevnika odluka i ove izjave. |

## Prihvaćeni prijedlozi

AI alati korišteni su za razradu i implementaciju sljedećih rješenja:

- Negamax algoritam s alfa-beta odsijecanjem i iterativnim produbljivanjem.
- Predstavljanje stanja table pomoću bitmaski.
- Zobristovo heširanje i transpozicijska tabela.
- Selektivno generisanje kandidata pomoću radarskog zamaha.
- Primjena lokalne kolinearnosti pri rangiranju poteza.
- Simetrijska redukcija i strategija ogledala.
- Prelazak na potpuni skup legalnih poteza u malim završnim pozicijama.
- Evidentiranje rezultata eksperimenata i analiza izgubljenih partija.


## Izmijenjeni i odbačeni prijedlozi

Tokom razvoja pojedina predložena rješenja su izmijenjena ili odbačena:

- Potpuno generisanje svih mogućih poteza na velikim tablama nije odabrano kao glavni pristup zbog velikog broja kombinacija i vremenske složenosti.
- Početno vremensko ograničenje od 100 ms povećano je na 250 ms nakon probnih mjerenja, jer je pretraga s manjim budžetom često ostvarivala nedovoljnu dubinu.
- Prvobitno planirano poređenje simetrijske redukcije zamijenjeno je eksperimentom na neparnim tablama kako bi drugi obavezni eksperiment bio usklađen sa zahtjevima zadatka.
- Korištenje rezultata selektivne pretrage iz transpozicijske tabele za odsijecanje ograničeno je zbog zavisnosti skupa kandidata od prethodnog poteza.
- Dodatna optimizacija radarskog generatora keširanjem lokalne okoline tačaka razmatrana je, ali nije uključena u konačnu verziju koda korištenu za eksperimente.

## Vlastiti doprinos i provjera rezultata

Moj doprinos obuhvata izbor projekta, praćenje zahtjeva zadatka, organizovanje lokalnog projekta, prenos i pregled predloženih izmjena, pokretanje automatskih testova, odabir parametara eksperimenata, izvršavanje eksperimenata na vlastitom računaru, pregled rezultata, testiranje web aplikacije i evidentiranje izmjena putem Gita i GitHuba.

Eksperimentalni rezultati dobijeni su stvarnim izvršavanjem programa na mom računaru. Prvi eksperiment ponovljen je zbog tehničkog prekida i nepouzdanog vremenskog mjerenja u prethodnom izvršavanju. Oba skupa rezultata su sačuvana, a zaključci su zasnovani na dobijenim podacima.

Svjesna sam da korištenje AI alata ne zamjenjuje razumijevanje programskog koda i da sam odgovorna za provjeru, objašnjenje i odbranu implementiranih rješenja.
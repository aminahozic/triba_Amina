




# Izjava o upotrebi alata vještačke inteligencije

**Autorica:** Amina Hozić  
**Predmet:** Uvod u vještačku inteligenciju  
**Projekat:** Računarski igrač za igru Triba


U skladu s pravilima projekta, navodim upotrebu generativnih AI alata tokom planiranja, implementacije, testiranja, interpretacije rezultata i izrade dokumentacije. AI pomoć nije bila ograničena na jezičke ispravke.

| Period | Alat | Faza i konkretna pomoć |
|---|---|---|
| 24.12.2026. | Gemini | Razrada ideja i izbor metoda: radarski zamah, sortiranje po polarnom uglu, Shannonov tip B i lokalni Collinearity Kill. Pomoć pri strukturi repozitorija i problemima s Gitom. |
| 24–28.12.2026. | Gemini, ChatGPT | Prijedlozi i objašnjenja implementacije table, cjelobrojne geometrije, bitmaski, strategije ogledala, evaluacije i pretrage. Pomoć pri izradi i reviziji dijelova izvornog koda i testova. |
| 28.12.2026. | ChatGPT | Generisanje i korekcija dijelova Python koda, naročito generatora kandidata, Negamax pretrage, evidencije vremena, rezervnih poteza i eksperimenata. Pomoć u usklađivanju drugog eksperimenta sa zadatkom. Priprema regresijskih testova i dokumentacije. |
| 29–30.12.2026. | ChatGPT | Izrada i korekcija skripte za analizu svih poraza; tumačenje CSV rezultata i vremenskih odstupanja; prijedlozi optimizacije. Upute za CMD, Git, GitHub i pokretanje web aplikacije. Pomoć pri pisanju README-a i dnevnika. |
| 31.12.2026. | ChatGPT | Prijedlog uporednog mjerenja s dužim vremenskim budžetom; naredbe za eksperimente, izračun i tumačenje stopa pobjeda; 

## Odluke i provjere

Odabrala sam projekat Triba i koristila pristup zasnovan na Negamaxu, uz dodatne geometrijske i heurističke tehnike. Na vlastitom računaru pokretala sam eksperimente, pregledala njihove rezultate i provjeravala web aplikaciju. Zbog malog win rate-a s 250 ms ispitala sam budžet od 2 s. Odluke o izboru budžeta i konačnom predstavljanju rezultata zasnivaju se na izvršenim mjerenjima, a ne na izmišljenim podacima.

Generativni AI predlagao je i izrađivao konkretne dijelove koda, testova, analitičkih skripti i teksta. Izlazi AI alata nisu sami po sebi potvrda ispravnosti. Potrebno je razlikovati provedene testove i izmjerene rezultate od prijedloga, matematičkih argumenata i zaključaka koji zahtijevaju dodatnu provjeru. Ranije predloženo poređenje simetrijske redukcije nije korišteno kao konačni obavezni eksperiment 2, a moguća dodatna optimizacija kandidata nije predstavljena kao izmjereno poboljšanje.
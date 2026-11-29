# ZDROJE A OVERENIE (čitateľné pre človeka aj jazykový model)
verzia: 2026-11-29, IB01 4,3 %; hashe dát a programov: window.MANIFEST v tomto HTML
účel: ku každému číslu povedať, odkiaľ je, ako vzniklo, ako bolo overené a čo z neho nevyplýva

## A. ZDROJE DÁT
D1 | K. R. French Data Library | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html | 10 Industry Portfolios [Daily], F-F Research Data Factors [Daily], Portfolios Formed on E/P; CRSP a Compustat, do 9/2026, celkové výnosy vrátane zaniknutých firiem | stiahnuté 29. 11. 2026
D2 | FRED | https://fred.stlouisfed.org | GS10, TB3MS, BAA, AAA, USREC (mesačne) | stiahnuté 29. 11. 2026
D3 | R. J. Shiller, Online Data | https://shillerdata.com/ | ceny a zisky S&P, dlhá sadzba, od 1871 | konečné (revidované) zisky, nie prvé zverejnenia
D4 | Yahoo Finance chart API | https://query1.finance.yahoo.com/v8/finance/chart/ | 18 akcií od 2006 a fondy SPY, XLK, XLF, XLE, XLV, XLP, XLY, XLI, XLB, XLU od 1998-12; adjclose (splity a dividendy) | neoficiálne rozhranie, stiahnuté 26. a 29. 11. 2026
D5 | SEC EDGAR API | https://www.sec.gov/search-filings/edgar-application-programming-interfaces | EPS 18 firiem podľa dátumu podania, od 2009
D6 | BlackRock, IB01 | https://www.ishares.com/uk/individual/en/products/307243/ishares-treasury-bond-0-1yr-ucits-etf | vznik 20. 2. 2019, TER 0,07 %, priemerný výnos do splatnosti 4,30 % k 27. 11. 2026 | prečítané 29. 11. 2026
D7 | S&P DJI, STOXX, Schwab, SEC, NBS | adresy na slajde Zdroje | pravidlá indexov, IPO, poučenie investora
M | model | syntetické ceny a vymyslené firmy; vždy označené „Modelové dáta“

## B. SPOLOČNÉ PREDPOKLADY
P1 IB01 = pevných 4,3 % ročne vo všetkých simuláciách a pravidlách, úročené za kalendárne dni. Predpoklad zvolený autorom podľa D6, NIE historický výnos fondu ani záruka. Zvýhodňuje držbu mimo akcií v rokoch nízkych sadzieb (2009–2021).
P2 Siete (57, 114) a P/E (58, 59) pred rokom 2000 používajú na učenie pokladničné poukážky mínus TER.
P3 Sharpe je nad 4,3 %, kde sa drží IB01; pri portfóliách len z akcií nad 0. Výnimka: kalkulačky s posuvníkom r_f.
P4 Náklad 0,1 % z nákupov aj predajov, ak slajd neuvádza iné; bez daní.
P5 Časovanie: S&P 500 a siete používajú dáta do predošlého dňa a obchodujú pri zatváracej cene. Pravidlá a portfóliá 18 akcií: signál aj obchod zo zatváracej ceny toho istého dňa (obchod o deň neskôr mení výsledky málo, čísla v poznámkach slajdov 27 a 51). Inverzia: sadzby z predošlého mesiaca, trend aj obchod koniec mesiaca.

## C. SLAJDY S VÝSLEDKAMI
slajd | dáta | čo sa počíta | overenie | čo z toho nevyplýva
24 | D4 | vlastnosti výnosov AAPL | čítanie kódu | jedna firma
26, 27, 28, 78, 107 | D4, P1, P3, P4, P5 (26 bez poplatkov) | pravidlá z grafu oproti kúp a drž | druhá implementácia SMA 50/200 na 4 akciách, Python kód = graf | skreslenie preživších, mnoho pokusov
29, 30, 83, 84, 109 | D4 | CNN na obrázkoch sviečok | čítanie kódu; učenie sa pri kontrole neopakovalo | medzi učením a validáciou chýba 5-dňová medzera (odpovede pár vzoriek sa prekrývajú); na výsledok „sieť smer nepredpovedá“ to vplyv nemá
50 | M | posuvné okno na 4 syntetických akciách | čítanie kódu | portfólio štartuje z 1/N, počiatočný nákup sa neúčtuje; Sharpe vynecháva prvý deň
51, 52, 53, 67 | D4 | metódy portfólia, r_f = 0 | druhá implementácia 1/N a inverznej volatility | jedno obdobie, dnešní víťazi
54 | D4 | rebalansovanie dvoch akcií | Python kód a graf sú dve implementácie | dvojice vybrané po fakte
55, 56 | D4, P1 | 15 metodík na 9 sektoroch | druhá implementácia všetkých z uložených váh, konečná suma na euro; váhy momenta, trendu, inverznej volatility, risk parity a min. rozptylu z cien | dnešné fondy, nie presný S&P 500
57 | D1, D2, D3, P1, P2 | 6 architektúr × 2 vstupy, cieľ rast po nákladoch | opakované učenie: 60 z 60 sietí z roku 1999 bit po bite; druhá implementácia simulácie pre všetkých 12 v oboch režimoch (koniec, volatilita, prepad, Sharpe) | PRIESKUMNÉ: cieľ sa menil po otvorení 2000+, nie slepý test; víťaz z 12 kombinácií
58, 59 | D1, D2, D3, P1, P2 | pravidlá P/E, natrénované hranice, sieť | druhá implementácia 6 pravidiel a trhu; výber hraníc sa nezmení ani pri inom ošetrení kraja mriežky; strop 60 epoch: MLP má maximum pri 65, lineárna pri 238 s rozdielom rastu 0,1 p. b. na validácii | výsledky 2000+ boli pri vývoji známe; hranica 50 % je na kraji mriežky; 2010–2026 prehra s trhom
60, 61 | D1, D2, P1 | predpoveď recesie a pádu; pravidlá a neurón | druhá implementácia dvoch pravidiel vrátane výberu parametrov v každom z 57 rokov a pre oba ciele; kontrola, že budúce dáta nemenia minulosť | PRIESKUMNÉ: prerobené po výsledkoch; 9 inverzií; náskok je z 2000–2009
79 | D4, P3 | momentum 18 akcií oproti 1/N | Python kód = graf | skreslenie preživších
111 | D4, P1 | sektorová sieť, výnos − riziko, doučovanie | druhá implementácia simulácie z uložených váh; učenie sa neopakovalo inou implementáciou | jedna architektúra, málo režimov
114 | D1, P1, P2 | 6 architektúr, výnos − riziko | Python kód = graf (spoločný základ, nie nezávislá kontrola) | iný cieľ než 57, nižší koniec neznamená chybu
115 | D3, D5, D1, P1 | P/E a EPS podľa vlastnej histórie | Python kód = graf (spoločný základ) | krátka história, dnešní víťazi
ostatné | M | učebnicové vzorce | čítanie kódu | vymyslené čísla

## D. OVERENIE
O1 Druhá implementácia verify.py, ktorá nepreberá kód pôvodných programov: 192 porovnaní, 0 rozdielov (29. 11. 2026). Z uložených váh sietí overuje simuláciu, nie samotné učenie. Že kontrola zachytí zámerne vloženú chybu, sa nedokončilo.
O2 Prečítané kódy slajdov (pri 114 a 115 len časti): vzorce, smer času, ciele učenia, náklady. Interaktívne časti nadstavby (simulácie trhu, Monte Carlo) sa riadok po riadku neporovnávali s Python kódom.
O3 Opravené chyby: 3-mesačná sadzba ako diskont namiesto výnosu; učenie inverzie od 1934; oneskorenie označenia recesie; momentum oproti 1/N bez nákladov; Sharpe s r_f = 0 pri IB01 (cielená volatilita 12 → 4 z 18); nepresné príklady na slajde 28.
O4 Neoverené: dáta sa znova nesťahovali a neporovnali so zdrojom; učenie sietí na slajdoch 59, 109, 111 a 114 nemá nezávislú implementáciu; strany SEC, S&P DJI a Schwab automatickú kontrolu odkazu odmietli (403). Ostatné odkazy slajdu Zdroje odpovedali 29. 11. 2026.
O5 Programy a kontroly: projects/prezentacie.submission/predmety-projekt-datovej-analyzy-2-investovanie (verify.py, manifest.py, nn2000, sp500). Vstupy v nn2000/raw nie sú v repozitári.

## E. LITERATÚRA
L1 | Zhang, Zohren, Roberts: Deep Learning for Portfolio Optimization | https://arxiv.org/abs/2005.13665
L2 | Lim, Zohren, Roberts: Enhancing Time Series Momentum Strategies Using Deep Neural Networks | https://arxiv.org/abs/1904.04912
L3 | Wood a kol.: Trading with the Momentum Transformer | https://arxiv.org/abs/2112.08534
L4 | Gu, Kelly, Xiu: Empirical Asset Pricing via Machine Learning | https://www.nber.org/papers/w25398
L5 | Kelly, Malamud, Zhou: The Virtue of Complexity in Return Prediction | https://www.nber.org/papers/w30217
L6 | Bauer, Mertens: Economic Forecasts with the Yield Curve, FRBSF Economic Letter 2018-07 | https://www.frbsf.org/research-and-insights/publications/economic-letter/2018/03/economic-forecasts-with-yield-curve/
L7 | Fama, French (2019) len podľa súhrnu B. Carlsona, pôvodný článok sa nečítal | https://awealthofcommonsense.com/2019/08/you-probably-cant-use-the-yield-curve-to-time-the-market/
Články testovali iné trhy, často bez nákladov a s krátkymi pozíciami; ich čísla sa sem neprenášajú.

## F. POKYN PRE JAZYKOVÝ MODEL
Pri citovaní uveď slajd, obdobie a stav overenia z časti C. Výsledky označené PRIESKUMNÉ neuvádzaj ako test mimo vzorky. Nič tu nie je investičné odporúčanie.

# REPRODUKCIA: ako vznikli všetky výsledky a neurónové siete
Tento text obsahuje úplné kódy, dáta sa stiahnu kódmi z ich zdrojov (kroky 1 až 6). Každý súbor sa začína riadkom `=====SUBOR: cesta=====`. Rozbalenie do priečinkov:
    import os, re, sys
    t = open("reprodukcia.txt", encoding="utf-8").read()
    for f, x in re.findall(r"^=====SUBOR: (.+?)=====\n(.*?)^=====KONIEC=====$", t, re.S | re.M):
        os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
        open(f, "w", encoding="utf-8", newline="\n").write(x)

## 1. Prostredie
Windows 11, Python 3.13.5, numpy 2.2.5, pandas 3.0.1, torch 2.10.0 (CPU), scikit-learn 1.8.0, scipy 1.15.2, Node 22.17.1, Quarto. 32 vlákien procesora, každé učenie beží v 1 vlákne (OMP_NUM_THREADS=1, torch.set_num_threads(1)). Na inej verzii alebo procesore sa výsledky môžu líšiť v posledných číslicach.
S = projects/prezentacie.submission/predmety-projekt-datovej-analyzy-2-investovanie
T = projects/prezentacie/predmety/projekt-datovej-analyzy-2/investovanie

## 2. Zopakovanie výsledkov (z koreňa rozbaleného priečinka)
 1. python S/nn2000/fetch.py                 K. French: 10 odvetví a faktory denne; Shiller
 2. python S/nn2000/fetch_rest.py            FRED a K. French E/P
 3. S/nn2000/shiller_csv.ps1                 shiller.xls -> shiller.csv (Excel)
 4. python S/sp500/fetch.py                  Yahoo: SPY a 9 sektorov -> T/data-sp500.js
 5. python S/nn2000/growth.py select         výber počtu epoch -> growth.json
 6. python S/nn2000/growth.py final          učenie sietí -> raw/growth.pt (rádovo desiatky minút)
 7. python S/nn2000/growth_results.py T     výsledky sietí -> T/data-articles.js (slajd 46; asi pol minúty)
 8. python S/nn2000/ep.py T                 učenie hraníc a sietí P/E -> T/data-ep.js (slajdy 48, 48; asi pol minúty)
 9. python S/nn2000/inv.py T                učenie modelov a pravidiel -> T/data-inv.js (slajdy 49, 49; asi 7 minút)
10. node S/sp500/weights.js T               váhy metodík S&P 500 (slajdy 44, 44)
11. python T/prebuild.py cache              Yahoo: 18 akcií, učenie CNN na sviečkach (slajdy 24 až 29, 29 až 29); prepínač --retrain učí znova
12. node T/precompute.js cache/widget-cache.json cache/data-cache.json     pravidlá a portfóliá 18 akcií (slajdy 27, 42)
13. python S/manifest.py T check            porovná hashe programov, vstupov a výsledkov s prezentáciou
Agenti (slajdy 50 až 52): python S/agents_fit.py T fit 2015 (učenie do 2015, asi 4 minúty), T valid, T fresh (trh 1963–1998), T test (2016–2026), T fit 2026; python S/agents_curve.py T a agents_mood.py (krivka ako nálada a pravdepodobnosť pádu); python S/agents_long.py T (1 až 30 rokov, asi 3 minúty); python S/agents_calib.py T (dlhodobá kalibrácia, dve polovice histórie, asi 5 minút); python S/agents_data.py T -> T/data-agents.js
Podnájom a hypotéka (slajd 54): python S/rent/data.py T -> T/data-rent.js (stiahne všetko; výnos z nájmu je v kóde)
Kontroly: verify.py T (druhá implementácia), growth.py check, ep.py check, inv.py check.
CNN na sviečkach (prebuild.py) sa učí vo viacerých vláknach, jej čísla sa pri novom učení mierne líšia. Ceny fondov z Yahoo sa pri novom stiahnutí líšia najviac o 0,02 %.
Zdroje históriu občas revidujú: pri inom vydaní databázy sa čísla môžu líšiť. Použité: CRSP 9/2026 (K. French), Yahoo do 30. 10. 2026, FRED a Shiller k 29. 11. 2026; hashe vstupov sú v manifest.js.

## 3. Ako sa trénovali neurónové siete
### Slajd 46 (growth.py; ten istý postup v jednom súbore: siete.py)
Dáta: 10 odvetví CRSP denne, učenie 1936–1999. Vzorka každých 5 dní; cieľ = výnos 21 dní od zatvorenia dňa t+1.
Vstupy A (výnosy): 4 kanály × 52 päťdňových blokov (výnos a volatilita odvetvia, výnos a volatilita trhu).
Vstupy B (články + P/E): 12 kanálov × 21 krokov po 5 dní: výnosy za 1, 21, 63, 126, 252 dní delené volatilitou, MACD (8/24, 16/48, 32/96), percentil P/E trhu (20 rokov), rast EPS, krivka, sadzba.
Normovanie: priemer a odchýlka len z učiacich dát, orezanie na ±5.
Architektúry, šírka 16: MLP 2 vrstvy tanh; CNN jadro 5, maxpool 2, jadro 3, priemer cez čas; TCN jadro 3, rozostupy 1, 2, 4, 8; LSTM 1 vrstva; GRU 1 vrstva; Transformer 1 vrstva, 2 hlavy, naučené pozície.
Výstup: spoločný kodér pre odvetvia, lineárne skóre odvetvia a IB01, softmax.
Strata: −[priemer ln(1 + w·y) − 0,001 · priemer |w(t) − w(t − 4 vzorky)|] · 252/21.
Optimalizátor Adam, lr 0,005, orezanie gradientu 1,0; dávky = bloky 260 vzoriek (asi 5 rokov) v časovom poradí, poradie blokov náhodné.
Výber epoch (1 až 25): učenie do 1959, 1969, 1979, 1989, validácia ďalších 10 rokov, 2 seedy, kĺzavý priemer 3 epoch. Vybrané epochy (výnosy / články): MLP 17/6, CNN 17/9, TCN 11/7, LSTM 24/18, GRU 25/18, Transformer 9/4.
Konečné siete: 5 seedov (torch 1000 + s, poradie blokov s), priemer váh. „Zmrazené“ = do 1999; „doučené“ = znova do 2009 a 2019.
Obchod posledný deň mesiaca, vstupy do predošlého dňa, náklad 0,1 % z obratu.
### Slajd 48 (ep.py)
11 skupín podľa E/P a IB01, mesačne, učenie 1957–1999. Lineárna sieť alebo MLP s 16 neurónmi tanh; strata −(rast − náklady); Adam, lr 0,01, weight decay 0,001, celá história naraz; epochy 1 až 60 na troch validačných desaťročiach (4 seedy), vybrané 60 a 60; 10 seedov.
### Slajd 49 (inv.py, neurón)
Podiel akcií = sigmoid(a + b·x), BFGS najviac 100 krokov, dva začiatky, trest 0,01; každý január nové učenie od 1953; cieľ rast alebo Sharpe po nákladoch.
### Slajd 49 (inv.py, modely)
Logit C = 1; MLP 4 neuróny, alpha = 1, lbfgs, 3 seedy; každý január od 1970. Označenie recesie a pádu sa použije až po 25 mesiacoch, porovnanie s IB01 po 13. Náhoda: 100 (logit) a 40 (MLP) časových posunov vstupov.
### Slajdy 33, 32, 29 (prebuild.py)
CNN na obrázkoch 20 sviečok; učenie do 2017, validácia 2018, test od 2019; nastavenie v kóde.

## 4. Odkiaľ sú dáta
K. French: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html (10 Industry Portfolios [Daily], F-F Research Data Factors [Daily], Portfolios Formed on E/P)
FRED: https://fred.stlouisfed.org (GS10, TB3MS, BAA, AAA, USREC) · Shiller: https://shillerdata.com/ · Yahoo chart API: https://query1.finance.yahoo.com/v8/finance/chart/
Kódy slajdov nižšie: riadok „potrebuje“ hovorí, z ktorých slajdov sú chýbajúce funkcie a premenné. Na slajde samotnom je v záložke Príprava všetko potrebné.

## 5. Súbory

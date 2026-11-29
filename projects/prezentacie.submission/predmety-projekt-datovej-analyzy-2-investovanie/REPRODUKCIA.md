# REPRODUKCIA: ako vznikli všetky výsledky a neurónové siete
Tento text obsahuje úplné zdrojové kódy. Každý súbor sa začína riadkom `=====SUBOR: cesta=====`. Rozbalenie do priečinkov:
    import os, re, sys
    t = open("reprodukcia.txt", encoding="utf-8").read()
    for f, x in re.findall(r"^=====SUBOR: (.+?)=====\n(.*?)^=====KONIEC=====$", t, re.S | re.M):
        os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
        open(f, "w", encoding="utf-8", newline="\n").write(x)

## 1. Prostredie
Windows 11, Python 3.13.5, numpy 2.2.5, pandas 3.0.1, torch 2.10.0 (CPU), scikit-learn 1.8.0, scipy 1.15.2, Node 22.17.1, Quarto. 32 vlákien procesora, každé učenie beží v 1 vlákne (OMP_NUM_THREADS=1, torch.set_num_threads(1)). Na inej verzii alebo procesore sa výsledky môžu líšiť v posledných číslicach.
S = projects/prezentacie.submission/predmety-projekt-datovej-analyzy-2-investovanie
T = projects/prezentacie/predmety/projekt-datovej-analyzy-2/investovanie

## 2. Poradie spustenia (z koreňa rozbaleného priečinka)
 1. python S/nn2000/fetch.py                     K. French (odvetvia, faktory), Shiller, zoznam SEC
 2. python S/nn2000/fetch_rest.py                FRED a K. French E/P
 3. S/nn2000/shiller_csv.ps1                     shiller.xls -> shiller.csv (treba Excel)
 4. python S/nn2000/fetch_firms.py               EPS zo SEC a ceny 18 firiem
 5. python S/sp500/fetch.py                      SPY a 9 sektorov (Yahoo) -> T/data-sp500.js
 6. python S/nn2000/growth.py select             výber počtu epoch, len dáta pred rokom 2000 -> growth.json
 7. python S/nn2000/growth.py final              učenie sietí slajdu 49 -> raw/growth.pt (najdlhší krok, rádovo desiatky minút)
 8. python S/nn2000/growth_results.py T          -> T/data-articles.js (slajd 49)
 9. python S/nn2000/nets.py                      výber a učenie sietí slajdu 102 -> raw/frozen.pt, select.json (asi 23 minút)
10. python S/nn2000/results.py T                 -> T/data-nn2000.js (slajdy 102, 103)
11. python S/nn2000/ep.py T                      -> T/data-ep.js (slajdy 50, 51; pod minútu)
12. python S/nn2000/inv.py T                     -> T/data-inv.js (slajdy 52, 53; asi 7 minút)
13. python S/sp500/nn.py T ; node S/sp500/weights.js T     -> T/data-sp500.js (slajdy 47, 48, 99; asi 1 minúta)
14. python T/prebuild.py <cache>                 18 akcií a CNN na sviečkach (slajdy 23 až 27, 71, 72, 97)
15. node T/precompute.js <cache>/widget-cache.json <cache>/data-cache.json     pravidlá a portfóliá 18 akcií (25, 45)
16. python S/verify.py T ; python S/manifest.py T check    kontrola
Kontroly pohľadu do budúcnosti: python growth.py check | ep.py check | inv.py check | nn.py T --check.
Zdroje priebežne revidujú históriu, nové stiahnutie preto nemusí dať presne tie isté čísla. Hashe vstupov použitých v prezentácii sú v manifest.js.

## 3. Ako sa trénovali neurónové siete
### Slajd 49 (growth.py; ten istý postup v jednom súbore: siete.py)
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
### Slajd 102 (nets.py)
Vstupy A, učenie 1928–1999. Strata: −[ročný priemer − 5/2 · rozptyl − náklady]. Adam, lr 0,001, weight decay 0,001, orezanie 1,0, bloky 260. Mriežka: šírka 8/16, dropout 0/0,2, epochy 1 až 40, rovnaké 4 validačné desaťročia; konečných 10 seedov (100 až 109).
### Slajd 51 (ep.py)
11 skupín podľa E/P a IB01, mesačne, učenie 1957–1999. Lineárna sieť alebo MLP s 16 neurónmi tanh; strata −(rast − náklady); Adam, lr 0,01, weight decay 0,001, celá história naraz; epochy 1 až 60 na troch validačných desaťročiach (4 seedy), vybrané 60 a 60; 10 seedov.
### Slajd 99 (nn.py)
9 sektorov a IB01, 18 príznakov (9 vlastných a ich priemer za trh). Sektor: 16 neurónov tanh, dropout 0,1; IB01: 8 neurónov. Strata −[priemer − 5/2 · rozptyl − náklady]. Adam, lr 0,005, weight decay 0,001, najviac 300 epoch, zastavenie po 30 bez zlepšenia. Pre každý rok 2007–2026 učenie na 80 % a validácia na 20 % staršej histórie s medzerou 21 dní; 10 seedov (1000 · rok + s).
### Slajd 53 (inv.py, neurón)
Podiel akcií = sigmoid(a + b·x), BFGS najviac 100 krokov, dva začiatky, trest 0,01; každý január nové učenie od 1953; cieľ rast alebo Sharpe po nákladoch.
### Slajd 52 (inv.py, modely)
Logit C = 1; MLP 4 neuróny, alpha = 1, lbfgs, 3 seedy; každý január od 1970. Označenie recesie a pádu sa použije až po 25 mesiacoch, porovnanie s IB01 po 13. Náhoda: 100 (logit) a 40 (MLP) časových posunov vstupov.
### Slajdy 26, 71, 97 (prebuild.py)
CNN na obrázkoch 20 sviečok; učenie do 2017, validácia 2018, test od 2019; nastavenie v kóde.

## 4. Čo tu nie je
Surové vstupy (raw/, asi 100 MB) a uložené váhy sietí: vstupy stiahnu kroky 1 až 5, váhy vytvoria kroky 6 až 9. Výsledné dáta grafov (data-*.js) sú vložené priamo v tomto HTML.
Kódy slajdov nižšie: riadok „potrebuje“ hovorí, z ktorých slajdov sú chýbajúce funkcie a premenné. Na slajde samotnom je v záložke Príprava všetko potrebné.

## 5. Súbory

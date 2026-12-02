// Descriptions of the algorithms in the tables: a click on the name in the first column opens them.
// D: [title, idea, steps, example or formula, remark]; MAP: place (widget id or start of the slide title) -> [pattern of the name, key].
(function () {
  "use strict";
  const COV = "Kovariancie sa odhadnú len z minulých denných výnosov: pri 18 akciách za 1 alebo 3 roky, pri sektoroch za 249 dní.";
  const NETIN = "Vstup (variant bez P/E): posledných 260 dní rozdelených na 52 päťdňových blokov; v každom bloku výnos a volatilita odvetvia a výnos a volatilita trhu.";
  const NETRUN = ["Rovnaká sieť sa použije na každé z 10 odvetví a každému dá jedno skóre. Skóre dostane aj IB01.", "Softmax zmení 11 skóre na váhy: všetky sú kladné a dajú spolu 100 %.",
    "Učí sa priamo na cieľ: priemerný log-výnos portfólia za 21 dní mínus 0,1 % z obratu. Adam, bloky asi 5 rokov v časovom poradí.", "Zmrazené siete sa učia na 1936–1999, doučené navyše znova po rokoch 2009 a 2019. Počet epoch sa vybral na validácii 1960–1999, rok 2000+ sa pri výbere nepoužil.",
    "Použije sa priemer váh 5 sietí s rôznym náhodným začiatkom. Obchod je posledný deň mesiaca."];
  const net = (n, idea, how, rem) => [n, idea, [how, ...NETRUN], null, rem];
  const OLD = ["Vstup: 52 päťdňových blokov (výnos a volatilita odvetvia a trhu), výstup: softmax váhy 10 odvetví a IB01.", "Cieľ učenia: ročný priemerný výnos − 5/2 · rozptyl − náklady 0,1 % z obratu.",
    "Veľkosť siete, dropout a počet epoch sa vybrali na rokoch pred 2000, učenie 1928–1999, priemer 10 seedov."];
  const FALLNET = "Výstup je pravdepodobnosť udalosti, nie váha portfólia. Model sa každý január od 1970 učí znova len na mesiacoch, ktorých výsledok už bol v tom čase známy.";
  const AUC = "AUC 0,5 = hádanie, 1 = dokonalé zoradenie. Zelená = lepšie než 95 % náhodných posunov tých istých vstupov v čase.";
  const INVIN = "Krivka je 10-ročná sadzba mínus 3-mesačná (prepočítaná z diskontu na výnos), priemer predošlého mesiaca.";
  const INVW = "Každý január sa vyskúšajú všetky dvojice hranica × K na dátach od 1953 po minulý rok. Vyhrá tá s najlepším priemerom seba a susedov (nie osamelý rekord) a platí 12 mesiacov.";
  const INVC = "Mimo akcií sú peniaze v IB01 (predpoklad 4,3 % ročne). Prechod stojí 0,1 % za predaj a 0,1 % za nákup.";
  const EPIN = "Všetky firmy v USA sa koncom júna zoradia podľa P/E do 10 skupín. Použije sa zisk minulého účtovného roka a cena z minulého decembra, takže údaje boli známe.";
  const EPCOST = "Náklad 0,1 % z každej zmeny váh a 0,2 % ročne (v júli) za výmenu firiem v skupinách (predpoklady).";
  const SECT = "Deväť sektorových fondov S&P 500 a IB01 s pevným výnosom (4,3 % ročne, dá sa zmeniť). Náklad je 0,1 % z obratu.";
  // experiments with training: the same ten questions for each
  const Q = ["Vesmír a zdroj dát", "Vstupy", "Cieľ učenia (loss)", "Učenie a validácia", "Ako vznikajú váhy", "Ako často sa obchoduje", "Náklady a hotovosť", "Benchmark"];
  const CASH43 = "0,1 % z obratu vrátane obchodov s IB01. IB01 od 2000: pevných 4,3 % ročne (predpoklad). ";
  const EXP = {
    "w-art": ["Siete na váhy: rast po nákladoch", ["10 odvetví amerického trhu, CRSP (K. French), celkové výnosy aj so zaniknutými firmami; nie je to zloženie S&P 500.", "Výnosy a volatility 260 dní alebo vstupy z článkov (výnosy, MACD) s percentilom P/E, rastom EPS, výnosovou krivkou a sadzbou.", "Priemerný log-výnos portfólia − 0,1 % z obratu (rast).", "Validácia 1960–1999 po desaťročiach na výber epoch, potom učenie 1936–1999. Cieľ sa zmenil až potom, ako boli známe výsledky od roku 2000.", "Softmax z 11 skóre (10 odvetví a IB01), priemer 5 seedov, bez krátkych pozícií.", "Posledný deň mesiaca, váhy z dát do predošlého dňa.", CASH43 + "Učenie do 1999 používa pokladničné poukážky mínus TER.", "1/10 odvetví mesačne a SPY s dividendami.", "Prieskumný historický výsledok po vývoji: TCN + P/E a krivka skončila od 2000 vyššie než oba benchmarky, s väčším kolísaním.", "Nie je to slepý test ani dôkaz. Z 12 kombinácií niektorá vyhrá náhodou, rozsah seedov je široký a v jednom odvetví býva v priemere 78 % peňazí. Treba nové roky."]],
    "w-spnn": ["S&P 500: sektorové ETF, výnos − riziko, doučovanie", ["9 sektorových fondov S&P 500 (Yahoo, ceny s dividendami) a IB01.", "Výnosy a volatility za 21 až 250 dní, vzdialenosť od SMA 200 a ročného maxima, priemer cez sektory.", "Ročný priemer − 5/2 · rozptyl − 0,1 % z obratu.", "Walk-forward: každý rok 2007–2026 nové učenie len na starších dátach od 2000, posledných 20 % na zastavenie.", "Softmax, priemer 10 sietí; sektorové váhy sa násobia podielom mimo IB01.", "Posledný deň mesiaca, váhy z dát do predošlého dňa.", CASH43 + "IB01 aj pri učení s pevnými 4,3 % ročne.", "SPY, kúp a drž, mesačný pevný pomer, Trend SMA 200.", "Ako sa na tejto vzorke správala opatrná sieť, ktorá sa každý rok doučuje.", "Že siete nefungujú: je to jedna architektúra, málo trhových režimov a iný cieľ než rast."]],
    "w-arch": ["Šesť architektúr: výnos − riziko − obrat", ["10 odvetví amerického trhu, CRSP (K. French).", "52 päťdňových blokov: výnos a volatilita odvetvia a trhu.", "Ročný priemer − 5/2 · rozptyl − 0,1 % z obratu.", "Výber nastavenia na 1960–1999 po desaťročiach, potom učenie 1928–1999 a zmrazenie.", "Softmax 10 odvetví a IB01, priemer 10 seedov.", "Posledný deň mesiaca, váhy z dát do predošlého dňa.", CASH43 + "Učenie do 1999 používa pokladničné poukážky.", "SPY, 1/10 mesačne, kúp a drž 1/10, pravidlo P/E a EPS.", "Sieť, ktorá trestá riziko, drží viac IB01 a má menšie kolísanie: splnila svoj cieľ.", "Že je pokazená, lebo skončila nižšie: optimalizovala inú funkciu. Víťaz medzi architektúrami nie je preukázaný."]],
    "w-eptr": ["P/E: natrénované hranice", ["Všetky firmy USA v skupinách podľa E/P (K. French, CRSP a Compustat), aj zaniknuté.", "E/P skupiny a jeho história, výnosy, volatilita, P/E trhu, rast EPS, krivka, sadzba.", "Rast po nákladoch.", "5 období 1951–1999.", "Pevné váhy skupín podľa hraníc.", "Mesačne; zloženie skupín raz ročne v júni.", CASH43 + "Výmena firiem v skupinách 0,2 % ročne.", "Trh (všetky firmy, len počiatočný náklad) a rovnaké váhy skupín.", "Lacnejšie firmy v tejto histórii rástli rýchlejšie, hranice sa preniesli.", "Že vyhrajú aj nabudúce: v rokoch 2010–2026 prehrali. Obdobie 2000+ bolo pri vývoji slajdu známe."]],
    "w-invr": ["Inverzia: pravidlá", ["Celý trh USA (K. French) a sadzby FRED, mesačne od 1953.", "Krivka 10 r. − 3 mes., jej minimum za 12 mesiacov, trend trhu.", "Rast po nákladoch alebo Sharpe (dá sa prepnúť).", "Každý január od 1970 nové učenie len na minulosti; metodika bola prerobená po pohľade na výsledky.", "Pravidlo: 0 alebo 100 % akcií.", "Koniec mesiaca, sadzby z predošlého mesiaca.", "0,1 % za predaj a 0,1 % za nákup; IB01 pevných 4,3 % ročne v celom období (predpoklad).", "Kúp a drž (trh USA).", "Inverzia spolu s trendom v tejto histórii znížila prepad.", "Že pravidlo funguje: inverzií je deväť, náskok je z 2000–2009 a skúšalo sa viac metód. Nie je to slepý test."]]
  };
  const D = {
    n1: ["1/N (rovnaké váhy)", "Každá akcia dostane rovnaký podiel. Nič sa neodhaduje, preto je to dobrý benchmark.", ["Zistí sa počet akcií N.", "Každá dostane váhu 1/N.", "V teste na akciách sa rovnaké váhy obnovia každých 21 obchodných dní, medzitým ich menia ceny."], "18 akcií: každá 1/18 = 5,6 %.", "Obnovovanie predáva to, čo stúplo, a kupuje to, čo kleslo. Keď jeden víťaz rastie roky, brzdí to výnos."],
    invvol: ["Inverzná volatilita", "Pokojné akcie dostanú viac, divoké menej. Korelácie sa ignorujú.", ["Pre každú akciu sa z minulosti odhadne volatilita σ.", "Vypočíta sa 1/σ.", "Hodnoty sa vydelia súčtom, aby váhy dali 100 %."], "σ = 10 % a 20 % → 1/σ = 10 a 5 → váhy 67 % a 33 %.", "Dve takmer rovnaké akcie dostanú spolu dvojnásobok, lebo metóda nevidí ich koreláciu."],
    rp: ["Risk parity", "Každé aktívum má prispievať k riziku portfólia rovnako, nie mať rovnaký diel peňazí.", [COV, "Príspevok aktíva k riziku je w·(Σw): jeho váha krát to, ako sa hýbe s celým portfóliom.", "Začne sa z inverznej volatility.", "Opakovane (500×): nová váha = √(w / (Σw)), potom sa váhy vydelia súčtom. Kto prispieva veľa, tomu váha klesne."], "Pri dvoch aktívach vyjde to isté ako inverzná volatilita. Pri viacerých rozhodujú aj korelácie.", "Nepotrebuje odhad výnosov. Vo výsledku má viac aktív s nízkym rizikom."],
    hrp: ["HRP (hierarchické delenie rizika)", "Podobné akcie sa spoja do skupín a riziko sa delí medzi skupiny, potom vnútri nich.", [COV, "Z korelácie sa urobí vzdialenosť √((1−ρ)/2): podobné akcie sú blízko.", "Najbližšie akcie a skupiny sa postupne spájajú do stromu (single linkage).", "Akcie sa zoradia podľa stromu, podobné sú vedľa seba.", "Poradie sa delí na polovice. Pokojnejšia polovica dostane väčší diel: 1 − V₁/(V₁+V₂). Opakuje sa až po jednotlivé akcie."], "Rozptyl polovíc 1 a 3 → váhy 75 % a 25 %.", "Nepotrebuje inverziu Σ, preto je odolnejšia voči chybám odhadu."],
    lpmad: ["Min. MAD (lineárny program)", "Váhy s najmenšou priemernou absolútnou odchýlkou denného výnosu od priemeru.", ["Denné výnosy 9 sektorov za posledných 250 dní.", "Pre každý deň pomocná premenná uₜ ≥ |rₜᵀw − r̄ᵀw|, minimalizuje sa priemer uₜ.", "Váhy nezáporné so súčtom 1; rieši sa simplexom (HiGHS), každý koniec mesiaca."], null, "Nepotrebuje maticu Σ a celé je to lineárne."],
    lpcvar: ["Min. CVaR 95 % (lineárny program)", "Váhy s najmenším priemerom 5 % najhorších dní.", ["Denné výnosy 9 sektorov za posledných 250 dní.", "Premenné ζ a sₜ ≥ −rₜᵀw − ζ, sₜ ≥ 0; minimalizuje sa ζ + Σsₜ / (0,05 · 250).", "Váhy nezáporné so súčtom 1; každý koniec mesiaca."], null, "Chráni pred zlými dňami, bežné kolísanie ho nezaujíma."],
    minvar: ["Minimálny rozptyl", "Váhy, pri ktorých má portfólio najmenšie možné kolísanie. Na výnos sa nepozerá.", [COV, "Hľadá sa minimum wᵀΣw pri podmienkach: súčet váh 1 a žiadna záporná.", "Rieši sa numericky: projektovaný gradient v grafe, SLSQP v kóde v Pythone.", "Väčšina váh vyjde nulová, portfólio drží niekoľko pokojných akcií."], "σ = 10 % a 20 %, ρ = 0 → váhy 80 % a 20 %.", "Verí odhadu Σ. Keď sa vzťahy zmenia, skutočné riziko je vyššie než odhadnuté."],
    shrink: ["Min. rozptyl + zmrštenie", "Rovnaké ako min. rozptyl, ale nespoľahlivý odhad kovariancií sa najprv skrotí.", [COV, "Nová matica = ½ · odhad + ½ · (priemerný rozptyl na diagonále, nuly mimo nej).", "Extrémne korelácie sa tým oslabia na polovicu.", "Na upravenej matici sa nájde minimálny rozptyl (súčet 1, bez záporných váh)."], "Kovariancia 0,08 → 0,04.", "Váhy sú rozložené na viac akcií a menej skáču."],
    maxsh: ["Max Sharpe", "Váhy s najlepším pomerom výnosu k riziku, aké vychádzajú z minulosti.", [COV, "Z rovnakého okna sa odhadnú aj priemerné výnosy μ.", "Hľadá sa maximum (μᵀw − r_f) / √(wᵀΣw), váhy nezáporné so súčtom 1. V testoch na trhových dátach je r_f = 0.", "Ak sú všetky odhadnuté výnosy záporné, použije sa min. rozptyl."], null, "Priemerný výnos sa z pár rokov nedá dobre odhadnúť. Metóda preto preváži akcie, ktoré mali šťastie, a často obchoduje."],
    hold2: ["Kúp a drž", "Na začiatku sa nakúpi a potom sa už neobchoduje.", ["Nakúpia sa cieľové váhy, zaplatí sa náklad 0,1 % za nákup.", "Ďalej váhy menia len ceny.", "Čo rastie, má čoraz väčší podiel."], "60/40: akcia A +100 %, B 0 % → A má 75 %.", "Najnižšie náklady, ale riziko sa môže sústrediť do jedného aktíva."],
    rq: ["Štvrťročné rebalansovanie", "Posledný deň štvrťroka sa vráti pevný pomer.", ["Počas štvrťroka sa nič nerobí, váhy menia ceny.", "Posledný obchodný deň štvrťroka sa predá, čo je nad cieľom, a dokúpi, čo je pod cieľom.", "Platí sa 0,1 % z predaja aj z nákupu."], "Cieľ 60/40, stav 66/34 → predať 6 p. b. A, kúpiť 6 p. b. B.", "Drží riziko blízko cieľa a obchoduje najviac štyrikrát za rok."],
    rband: ["Hranica (pásmo)", "Obchoduje sa len vtedy, keď sa váha dosť vzdiali od cieľa.", ["Každý deň sa vypočíta skutočná váha každého aktíva.", "Porovná sa s cieľom.", "Ak je niektorá odchýlka väčšia než hranica z posuvníka, v ten deň sa obnovia cieľové váhy.", "Inak sa nič nedeje."], "Cieľ 60 %, hranica 10 p. b. → obchod pri váhe nad 70 % alebo pod 50 %.", "Na pokojnom trhu neobchoduje vôbec, pri veľkom pohybe hneď."],
    rqb: ["Kvartál + hranica", "Spojenie kalendára a pásma: hranica sa kontroluje len raz za štvrťrok.", ["Posledný deň štvrťroka sa vypočítajú váhy.", "Ak je niektorá odchýlka väčšia než hranica, obnovia sa cieľové váhy.", "Ak nie je, čaká sa ďalší štvrťrok, aj keby sa hranica medzitým prekročila."], "Hranica 5 p. b.: v máji odchýlka 8 → nič; koncom júna odchýlka 3 → nič; koncom septembra 6 → obchod.", "Najmenej obchodov spomedzi pravidelných metód, ale na náhly pohyb reaguje neskoro."],
    spy: ["S&P 500 (SPY)", "Porovnávací index: fond SPY držaný celé obdobie.", ["Na začiatku sa nakúpi fond, ktorý kopíruje 500 veľkých firiem USA vážených trhovou hodnotou.", "Dividendy sú započítané v upravenej cene.", "Potom sa neobchoduje."], null, "Váženie podľa trhovej hodnoty znamená, že víťazi sami dostávajú väčšiu váhu."],
    yearly: ["Ročné rebalansovanie", "Raz za rok sa vráti pevný pomer.", [SECT, "Posledný obchodný deň roka sa váhy vrátia: sektory rovnako, IB01 podľa posuvníka.", "Medzitým menia váhy len ceny."], "IB01 20 % → každý z 9 sektorov 80/9 = 8,9 %.", "Nízky obrat. Počas roka sa môže zloženie výrazne posunúť."],
    qtr: ["Štvrťročné rebalansovanie", "Štyrikrát do roka sa vráti pevný pomer.", [SECT, "Posledný obchodný deň štvrťroka sa obnovia váhy: sektory rovnako, IB01 podľa posuvníka."], null, "Kompromis medzi presnosťou a nákladmi."],
    monthly: ["Mesačne (pevný pomer)", "Referenčná metóda: každý mesiac rovnaké cieľové váhy.", [SECT, "Posledný obchodný deň mesiaca sa predá, čo je nad cieľom, a dokúpi, čo je pod cieľom.", "Všetky metódy s meniacimi sa váhami obchodujú v rovnaký deň, preto sa s touto dajú porovnať."], null, "Ak iná metóda neporazí túto, jej výpočet váh nič nepriniesol."],
    mom: ["Momentum", "Čo za posledný rok rástlo najviac, dostane najväčšiu váhu.", [SECT, "Pre každý sektor: výnos od ceny pred asi rokom po cenu pred mesiacom. Posledný mesiac sa vynecháva, krátkodobo sa ceny zvyknú vrátiť.", "Sektory sa zoradia od najlepšieho.", "Váhy klesajú lineárne: 1. dostane 8/36, 2. 7/36, …, posledný 0.", "Každý mesiac znova. IB01 má stále svoj podiel."], "Pri 20 % IB01 má najlepší sektor 0,8 · 8/36 = 17,8 %.", "Funguje pri dlhých trendoch, pri náhlom obrate stráca. Vysoký obrat."],
    contra: ["Protitrend", "Opak momenta: najviac dostane to, čo za rok zaostávalo.", [SECT, "Zistí sa rovnaký výnos za rok bez posledného mesiaca.", "Sektory sa zoradia od najhoršieho.", "Váhy: najhorší 8/36, ďalší 7/36, …, najlepší 0.", "Každý mesiac znova."], null, "Stavia na návrat k priemeru. Riziko: lacné môže dlho klesať ďalej."],
    volt: ["Cielená volatilita", "Keď sú akcie divoké, časť sa presunie do IB01.", [SECT, "Odhadne sa ročná volatilita rovnako vážených sektorov za 60 dní.", "Ak je nad 12 %, podiel akcií sa vynásobí 12 % / volatilita.", "Zvyšok ide do IB01. Pri nízkej volatilite sa nepožičiava, podiel je najviac pôvodný.", "Každý mesiac znova."], "Volatilita 24 % → akcií len polovica.", "Zmenšuje prepady, ale po krachu sa do akcií vracia neskoro."],
    sma: ["Trend SMA 200", "Sektor sa drží, len kým je nad svojím dlhodobým priemerom.", [SECT, "Pre každý sektor sa vypočíta priemer cien za 200 dní.", "Cena nad priemerom → sektor má svoju devätinu akciovej časti.", "Cena pod priemerom → jeho diel je v IB01.", "Kontrola raz mesačne."], "4 sektory pod priemerom, IB01 20 % → akcie 5/9 · 80 % = 44 %, zvyšok IB01.", "Vyhne sa dlhým poklesom. Pri kolísaní okolo priemeru kupuje draho a predáva lacno."],
    spnn: ["Neurónová sieť (S&P 500)", "Malá sieť sama určí váhy sektorov a IB01.", ["Vstup pre každý sektor: výnosy za 21, 63, 126, 250 dní, volatilita za 21, 63, 250 dní, vzdialenosť od priemeru 200 dní a od ročného maxima, plus priemer týchto čísel cez všetky sektory.", "Vrstva 16 neurónov (tanh, dropout 10 %) dá každému sektoru skóre. Druhá malá sieť dá skóre IB01.", "Softmax zmení skóre na váhy so súčtom 100 %.", "Cieľ: ročný priemer − 5/2 · rozptyl − náklady 0,1 % z obratu.", "Pre každý rok 2007–2026 sa učí znova len na starších dátach (posledná pätina na zastavenie), 10 sietí, použije sa priemer váh.", "Pri obchode sa výsledné váhy sektorov prenásobia podielom akcií z posuvníka."], null, "Cieľ trestá rozptyl, preto je sieť opatrná; to nie je to isté ako najvyšší konečný majetok."],
    nnworst: ["10 sietí: najhoršia", "Z desiatich sietí tá, ktorá v teste dopadla najhoršie.", ["Desať sietí má rovnaké dáta aj nastavenie, líši sa len náhodný začiatok.", "Každá sa otestuje sama.", "Riadok ukazuje najslabšiu."], null, "Rozdiel oproti najlepšej hovorí, koľko vo výsledku robí náhoda."],
    nnbest: ["10 sietí: najlepšia", "Z desiatich sietí tá, ktorá v teste dopadla najlepšie.", ["Desať sietí má rovnaké dáta aj nastavenie, líši sa len náhodný začiatok.", "Každá sa otestuje sama.", "Riadok ukazuje najlepšiu."], null, "Vopred sa nedá vedieť, ktorá to bude. Nie je to stratégia, ktorú by sa dalo použiť."],
    mlp: net("MLP (viacvrstvová sieť)", "Základná neurónová sieť: všetky čísla okna vstúpia naraz, každý neurón z nich spočíta vážený súčet.", "Dve vrstvy po 16 neurónov s funkciou tanh. Každý neurón spočíta vážený súčet všetkých vstupov.", "Nevie, že vstupy sú usporiadané v čase; poradie sa musí naučiť sama."),
    cnn: net("CNN (konvolučná sieť)", "Filtre sa posúvajú po čase a hľadajú krátke tvary, napríklad prudký pokles a odraz.", "16 filtrov dĺžky 5 → ReLU → z dvojíc sa berie maximum → 16 filtrov dĺžky 3 (variant bez P/E na slajde o inom cieli dĺžky 5) → priemer cez celý čas.", "Priemer cez čas znamená, že sieť nerozlišuje, či sa tvar objavil včera alebo pred rokom."),
    tcn: net("TCN (časová konvolučná sieť)", "Konvolúcia, ktorá vidí len minulosť a má čoraz dlhší dosah.", "Štyri vrstvy filtrov dĺžky 3 s rozostupmi 1, 2, 4 a 8 krokov. Spolu dosiahnu 31 krokov dozadu. Výstup je z posledného kroku.", "Vidí blízku minulosť podrobne a vzdialenejšiu hrubšie."),
    lstm: net("LSTM", "Sieť s pamäťou: číta okno krok po kroku a rozhoduje, čo si zapamätať a čo zabudnúť.", "16 pamäťových buniek. Vstupná brána pustí nové, zabúdacia zmaže staré, výstupná určí, čo sa použije. Výsledok je stav po poslednom kroku.", "Učí sa pomaly a na zašumených cenách si ľahko zapamätá náhodu."),
    gru: net("GRU", "Jednoduchšia sestra LSTM s dvoma bránami a menším počtom parametrov.", "16 buniek. Aktualizačná brána určí, koľko starého stavu ostane, resetovacia, koľko z neho vstúpi do nového návrhu. Výsledok je stav po poslednom kroku.", "Menej parametrov ako LSTM, preto menšie riziko preučenia."),
    cnnsv: ["CNN + sviečky", "Tá istá CNN ako v riadku CNN, navyše vidí obrázok sviečok tých istých 52 týždňov.", ["Vstup 1: 52 blokov po 5 dní, výnos a volatilita odvetvia a trhu, ako pri CNN.", "Vstup 2: týždenné sviečky tých istých blokov, odvetvie aj trh, obrázok 4 × 32 × 156 pixelov; spracuje ho 2D konvolúcia.", "Sviečka z denných záverov: otvorenie = záver pred týždňom, záver = posledný záver, maximum a minimum = krajné závery týždňa.", "Obe časti sa spoja do 16 čísel; ďalej rovnako ako CNN: skóre odvetví a IB01, softmax.", "Rovnaké dáta, cieľ (rast po nákladoch), výber epoch pred 2000 a 5 seedov ako CNN; rozdiel oproti CNN je teda len v sviečkach."], null],
    trf: net("Transformer", "Každý krok sa pozrie na všetky ostatné a sám si vyberie, ktoré sú dôležité (pozornosť).", "Vstup sa prevedie na 16 čísel a pridá sa naučená poloha v čase. Jedna vrstva s dvoma hlavami pozornosti, normalizácia a priemer cez čas.", "Potrebuje veľa dát; denné ceny majú slabý signál, preto tu nemusí vyhrať."),
    pefeat: ["Sieť + P/E a krivka", "Rovnaká architektúra ako v riadku bez prípony, ale so vstupmi odporúčanými v článkoch a s P/E, ziskom a úrokovou krivkou.", ["8 cenových vstupov odvetvia: výnosy za 1, 21, 63, 126 a 252 dní delené volatilitou a 3 signály MACD (rýchly mínus pomalý priemer).", "4 spoločné vstupy: percentil P/E trhu v posledných 20 rokoch, rast EPS, krivka 10 rokov − 3 mesiace, krátka sadzba. Len hodnoty v tom čase známe.", ...NETRUN], null, "Ako pracuje samotná architektúra, je v popise riadku bez prípony."],
    m110: ["1/10 mesačne", "Rovnaký diel v každom z 10 odvetví, obnovovaný každý mesiac.", ["Posledný deň mesiaca sa každé odvetvie vráti na 10 %.", "Platí sa 0,1 % z obratu."], null, "Benchmark pre siete: majú rovnaké odvetvia, ale váhy si volia."],
    h110: ["Kúp a drž 1/10", "Na začiatku 10 % do každého odvetvia a potom už nič.", ["Nákup rovnakých dielov na konci roka 1999.", "Ďalej váhy menia len ceny."], null, "Žiadne ďalšie náklady; víťazné odvetvia majú čoraz väčší diel."],
    peidx: ["P/E a EPS (index)", "Keď je celý trh drahý oproti vlastnej minulosti, drží sa menej akcií.", ["Koniec mesiaca: P/E = priemerná cena minulého mesiaca / zisk štvrťroka, ktorý skončil aspoň pred 3 mesiacmi.", "Percentil p: aká časť P/E za posledných 20 rokov bola nižšia.", "Podiel akcií = 100 % − 60 % · p, teda 40 až 100 %.", "Ak zisk (EPS) za rok klesol, podiel je najviac 70 %. Ak je zisk záporný, presne 70 %.", "Akciová časť je rovnako v 10 odvetviach, zvyšok v IB01."], "P/E je vyššie než 90 % histórie → akcie 46 %.", "Pravidlo bolo určené vopred, nič sa v ňom neučilo. Drahý trh však môže rásť roky."],
    old: ["Sieť učená na výnos − riziko", "Rovnaká architektúra ako na slajde so sieťami, ale s iným cieľom učenia: trestá aj kolísanie.", OLD, null, "Nižší konečný majetok neznamená pokazený model: optimalizoval pomer výnosu a rizika, nie rast."],
    epmkt: ["Trh (všetky firmy)", "Celý akciový trh USA vážený trhovou hodnotou, kúp a drž.", ["Nakúpia sa všetky firmy na NYSE, AMEX a NASDAQ podľa veľkosti.", "Dividendy sú započítané, jednorazový náklad 0,1 %."], null, "Benchmark pre pravidlá P/E."],
    epeq: ["Rovnako v každej z 10 skupín", "10 % peňazí do každej skupiny podľa P/E, bez ohľadu na to, či je drahá.", [EPIN, "Každá z 10 skupín má 10 %; firmy so stratou sa nedržia.", "Vnútri skupiny sú firmy vážené veľkosťou. Váhy skupín sa obnovujú mesačne.", EPCOST], null, "Ukazuje, čo spraví samotné rovnaké delenie, kým ešte nevyberáme lacné."],
    ep2020: ["Kúp 20 % najlacnejších, predaj 20 % najdrahších", "Lacným firmám dvojnásobný diel, drahé sa nedržia, stred normálne.", [EPIN, "Najlacnejších 20 % firiem (najnižšie P/E) má váhu 2, stredných 60 % váhu 1, najdrahších 20 % a stratové firmy 0.", "Váhy sa vydelia súčtom, aby dali 100 %.", EPCOST], "Lacné: 2·2 = 4 diely, stred 6 dielov → lacné majú 40 % peňazí, stred 60 %.", "Predať tu znamená nedržať; nešpekuluje sa na pokles."],
    epcheap: ["Len 20 % najlacnejších", "Všetky peniaze len do pätiny firiem s najnižším P/E.", [EPIN, "Dve najlacnejšie skupiny, každá 50 %.", "Vnútri vážené veľkosťou.", EPCOST], null, "Lacné firmy bývajú lacné z nejakého dôvodu: horšie vyhliadky alebo vyššie riziko."],
    epexp: ["20 % najdrahších", "Na porovnanie: všetko do pätiny firiem s najvyšším P/E.", [EPIN, "Dve najdrahšie skupiny, každá 50 %.", EPCOST], null, "Ukazuje, či cena voči zisku pomáha rozlíšiť budúce výnosy."],
    epfit: ["Natrénované hranice", "Hranice kúpy a predaja nie sú 20 %, ale také, aké vyšli najlepšie v minulosti.", [EPIN, "Skúšajú sa kombinácie: kupovať najlacnejších 10–50 %, predať najdrahších 0–50 %, lacné vážiť 1×, 2× alebo 3×.", "Pre každú sa vypočíta rast po nákladoch v 5 obdobiach rokov 1951–1999.", "Vyberie sa tá s najlepším priemerom seba a susedných nastavení, nie náhodný rekord.", "Vybrané: 20 % najlacnejších s váhou 3×, predať 50 % najdrahších. Od 2000 sa nemení.", EPCOST], "Lacné 2 skupiny · 3 = 6 dielov, stred 3 skupiny = 3 diely → 67 % a 33 %.", "Roky od 2000 sa na výber nepoužili."],
    epfitc: ["Natrénované: len najlacnejšie", "Učí sa jediné číslo: koľko najlacnejších firiem držať. Všetko ostatné je nula.", [EPIN, "Skúša sa 10 až 50 % najlacnejších.", "Kritérium je rovnaké: rast po nákladoch 1951–1999, priemer so susedmi.", "Vybrané: najlacnejších 10 %.", EPCOST], null, "Veľká koncentrácia v jednej skupine, väčšie kolísanie."],
    epnet: ["Natrénovaná sieť", "Sieť každý mesiac rozdelí peniaze medzi 11 skupín firiem (10 podľa P/E a stratové) a IB01.", [EPIN, "Vstupy skupiny: výnosy za 1, 6, 12 a 36 mesiacov, volatilita, E/P, jeho percentil vo vlastnej histórii, rozdiel oproti priemeru skupín.", "Spoločné vstupy: percentil P/E trhu, rast EPS, krivka 10 rokov − 3 mesiace, sadzba.", "Lineárna: skóre = vážený súčet vstupov. MLP: najprv 16 neurónov tanh.", "Softmax zmení skóre na váhy. Cieľ: rast po nákladoch na rokoch 1957–1999.", "Počet epoch (60) sa vybral na rokoch pred 2000; priemer váh 10 seedov. Od 2000 sa sieť nemení.", EPCOST], null, "Lineárna vie len priame závislosti, MLP aj kombinácie vstupov."],
    logit: ["Logit (logistická regresia)", "Vážený súčet vstupov prevedený na pravdepodobnosť od 0 do 1.", [INVIN, "p = 1 / (1 + e^−(a + b₁x₁ + …)).", "Koeficienty sa hľadajú tak, aby minulé udalosti vyšli čo najpravdepodobnejšie, s trestom za veľké koeficienty.", FALLNET], "Čím nižšia krivka, tým vyššia pravdepodobnosť recesie.", AUC],
    imlp: ["MLP (malá neurónová sieť)", "Ako logit, ale so 4 skrytými neurónmi, takže vie aj ohyby a kombinácie.", [INVIN, "4 neuróny (relu) → pravdepodobnosť.", "Priemer 3 sietí s rôznym náhodným začiatkom, trest za veľké váhy.", FALLNET], null, AUC],
    ihold: ["Kúp a drž (trh USA)", "Stále 100 % v akciách.", ["Nakúpi sa celý trh USA a nepredáva sa.", "Dividendy sú započítané."], null, "Benchmark pre pravidlá s inverziou."],
    iinv: ["Inverzia → IB01 na K mesiacov", "Keď krivka klesne pod hranicu, akcie sa predajú a K mesiacov sa čaká.", [INVIN, "Koniec mesiaca: bola krivka v posledných K mesiacoch aspoň raz pod hranicou? Ak áno → IB01, inak akcie.", INVW, INVC], "Hranica 0, K = 12: inverzia skončila v marci → späť do akcií v marci ďalšieho roka.", "Inverzia prichádza 6 až 24 mesiacov pred recesiou a akcie medzitým často rastú."],
    iend: ["Po skončení inverzie → IB01 na K mesiacov", "Predáva sa až vtedy, keď sa krivka po inverzii vráti nad hranicu. Recesia často začína vtedy.", [INVIN, "Koniec mesiaca: krivka je nad hranicou, minulý mesiac bola pod ňou → signál.", "K mesiacov od signálu je všetko v IB01, potom späť do akcií.", INVW, INVC], null, "Inverzia môže skončiť a o mesiac sa vrátiť, to dá falošný signál."],
    iand: ["Inverzia do K mesiacov A trh pod priemerom", "Dve podmienky naraz: ekonomika varuje (inverzia) a trh už naozaj klesá (pod priemerom).", [INVIN, "Podmienka 1: krivka bola v posledných K mesiacoch pod hranicou.", "Podmienka 2: trh je pod priemerom posledných 10 koncov mesiaca.", "Platia obe → IB01. Inak akcie.", INVW, INVC], "Inverzia pred rokom, trh stále rastie → ostať v akciách. Trh klesne pod priemer → predať.", "Druhá podmienka rieši, že samotná inverzia prichádza priskoro."],
    itrend: ["Trend: pod K-mes. priemerom → IB01", "Krivka sa nepoužíva, pozerá sa len na cenu trhu.", ["Priemer trhu za posledných K mesiacov.", "Trh je na alebo nad priemerom → akcie. Pod ním → IB01.", "K sa vyberá zo 6, 8, 10, 12, 15, 18 každý január na minulosti.", INVC], "K = 10: trh 95, priemer 100 → IB01.", "Porovnanie, koľko z výsledku robí trend a koľko inverzia."],
    ineu: ["Neurón: krivka", "Jeden neurón, ktorý plynulo určí podiel akcií od 0 do 100 %.", [INVIN, "Vstupy: krivka teraz a jej najnižšia hodnota za 12 mesiacov.", "Podiel akcií = 1 / (1 + e^−(a + b₁x₁ + b₂x₂)).", "Čísla a, b sa každý január hľadajú (BFGS) tak, aby minulý rast po nákladoch alebo Sharpe bol čo najvyšší, s miernym trestom za veľké b.", INVC], null, "Len deväť inverzií: na naučenie je to veľmi málo."],
    ineut: ["Neurón: krivka + trend", "Rovnaký neurón s jedným vstupom navyše: kde je trh voči svojmu priemeru.", [INVIN, "Vstupy: krivka, jej minimum za 12 mesiacov a odchýlka trhu od 10-mesačného priemeru.", "Podiel akcií = sigmoid(a + b·x), od 0 do 100 %.", "Každý január sa učí znova len na minulosti, priamo na zvolený cieľ po nákladoch.", INVC], null, "Na rozdiel od pravidla A podmienky sčítava, nevyžaduje obe naraz."],
    pefirm: ["P/E a EPS (firmy)", "Firma lacnejšia než jej vlastná história dostane viac, drahšia menej.", ["P/E = cena / zisk za posledné 4 štvrťroky, len zo správ podaných SEC pred dňom rozhodnutia.", "Percentil q v doterajšej histórii firmy (najviac 20, aspoň 5 rokov).", "Skóre = 1,5 − q: najlacnejšie 1,5, najdrahšie 0,5.", "Ak EPS za rok nerastie, skóre je najviac 1. Pri strate 0,5, pri krátkej histórii 1.", "Váhy = skóre / súčet, obmedzené na 2 až 10 %. Každý mesiac znova."], "q = 0,2 a zisk rastie → skóre 1,3.", "Pravidlo určené vopred; vzorka sú dnešné úspešné firmy."],
    m118: ["1/18 mesačne", "Každá z 18 firiem má rovnaký diel, obnovovaný mesačne.", ["Posledný deň mesiaca sa každá firma vráti na 5,6 %.", "Platí sa 0,1 % z obratu."], null, "Benchmark: rovnaké firmy bez pravidla P/E."],
    s50: ["SMA 50/200 a kĺzavý medián 50/200", "Krátkodobá cena nad dlhodobou = rastový trend.", ["Priemer (alebo medián) ceny za 50 dní a za 200 dní.", "Rýchly nad pomalým → držať akciu, inak IB01.", "Signál na konci dňa, obchod ďalší deň, 0,1 % z každého obchodu."], null, "Medián menej reaguje na jednotlivé extrémne dni."],
    s200: ["Cena nad SMA 200", "Akcia sa drží, kým je nad svojím 200-dňovým priemerom.", ["Priemer zatváracích cien za 200 dní.", "Cena nad ním → akcia, pod ním → IB01.", "Obchod ďalší deň."], null, "Reaguje rýchlejšie než SMA 50/200, ale častejšie sa pomýli."],
    brk: ["Prielom 55/20", "Kúpiť pri novom maxime, predať pri novom minime.", ["Cena nad maximom predošlých 55 dní → kúpiť.", "Cena pod minimom predošlých 20 dní → predať do IB01.", "Medzitým sa pozícia nemení."], null, "Zachytí veľké pohyby, bez trendu má veľa malých strát."],
    m121: ["Momentum 12–1", "Ak akcia za rok rástla, drží sa ďalej.", ["Každých 21 dní: cena pred 21 dňami oproti cene pred 252 dňami.", "Vyššia → držať mesiac, nižšia → IB01."], null, "Posledný mesiac sa vynecháva pre krátkodobé zvraty."],
    boll: ["Bollinger: návrat", "Prudký pokles pod obvyklé pásmo sa berie ako prehnaný.", ["Priemer a smerodajná odchýlka σ za 20 dní.", "Cena pod priemerom − 2σ → kúpiť.", "Cena nad priemerom → predať do IB01."], null, "Pri skutočnom páde kupuje príliš skoro."],
    rsi: ["RSI 14: návrat", "Meria, či v posledných dňoch prevládali poklesy (prepredané) alebo rasty.", ["Kĺzavé priemery rastov U a poklesov D za 14 dní.", "RSI = 100 − 100 / (1 + U/D).", "RSI < 30 → kúpiť, RSI > 55 → predať do IB01."], null, "V dlhom páde môže byť RSI nízke celé týždne."],
    v15: ["Cielená volatilita 15 %", "Podiel akcie sa mení tak, aby riziko bolo okolo 15 % ročne.", ["Volatilita denných výnosov za 20 dní, prepočítaná na rok.", "Podiel = min(1, 15 % / volatilita), zvyšok IB01.", "Prepočet každý deň, náklad z každej zmeny."], "Volatilita 30 % → podiel 50 %.", "Nehovorí, kam cena pôjde, len riadi riziko."],
    resid: ["Reziduálny zisk", "Firma má vyššiu hodnotu než účtovná, len ak zarába viac, než investori požadujú.", ["Reziduálny zisk = čistý zisk − požadovaný výnos · vlastný kapitál.", "Budúce reziduálne zisky sa odúročia.", "Hodnota = účtovný kapitál + ich súčasná hodnota."], "Kapitál 100, zisk 15, požadované 10 % → reziduálny zisk 5.", "Vhodné pre banky, kde je ťažké určiť voľný cash flow."],
    sotp: ["Súčet častí (SOTP)", "Konglomerát sa ocení po kúskoch.", ["Firma sa rozdelí na divízie.", "Každá sa ocení metódou a násobkom svojho odvetvia.", "Hodnoty sa sčítajú, odpočíta sa čistý dlh a spoločné náklady."], null, "Trh býva k zložitým firmám prísnejší, cena je často pod súčtom."],
    qual: ["Skórovanie kvality", "Firma dostáva body za zdravé čísla a vyberú sa najlepšie.", ["Za každé kritérium bod alebo poradie: ziskovosť, nízke zadlženie, rastúca marža.", "Body sa sčítajú.", "Vyberie sa najlepšia časť firiem."], null, "Kvalita nehovorí, či cena už nie je príliš vysoká."],
    mos: ["Bezpečnostná rezerva", "Odhad hodnoty je neistý, preto sa kupuje len s veľkou zľavou.", ["Odhadne sa hodnota (DCF, násobky).", "Určí sa zľava.", "Kupuje sa len pod cenou hodnota · (1 − zľava)."], "Hodnota 100, zľava 30 % → kúpiť pod 70.", "Väčšia rezerva znamená menej príležitostí."]
  };
  // F: formula of the algorithm; G: [input, output, when it trades]; V: numbers of the example as bars [label, value, unit]
  const PX = "ceny akcií za okno odhadu", M21 = "každých 21 dní (18 akcií) alebo koniec mesiaca (S&P 500)", ME = "posledný deň mesiaca, dáta do predošlého dňa", DAY = "zmena signálu; obchod zo záveru dňa, náklad 0,1 %";
  const NETG = ["výnosy a volatilita odvetvia a trhu, 52 blokov po 5 dní", "váhy 10 odvetví a IB01, súčet 100 %", ME], EPG = ["E/P všetkých firiem USA v júni", "váhy 10 skupín firiem", "mesačný návrat na váhy, zloženie skupín raz ročne"];
  const INVG = ["sadzby 10 r. a 3 mes. (priemer predošlého mesiaca), cena trhu", "akcie alebo IB01", "koniec mesiaca, 0,1 % predaj a 0,1 % nákup"], AUCG = ["krivka, jej pohyb, úvery, trh podľa riadku", "pravdepodobnosť udalosti 0 až 1", "neobchoduje, len predpovedá"];
  const X = {
    n1: ["wᵢ = 1 / N", ["počet akcií N", "rovnaké váhy", M21], [["každá z 18", 5.6, "%"]]],
    invvol: ["wᵢ = (1/σᵢ) / Σⱼ (1/σⱼ)", [PX, "váhy, súčet 100 %", M21], [["σ = 10 %", 66.7, "%"], ["σ = 20 %", 33.3, "%"]]],
    rp: ["wᵢ · (Σw)ᵢ = rovnaké pre všetky i", [PX, "váhy, súčet 100 %", M21], [["podiel rizika A", 33.3, "%"], ["podiel rizika B", 33.3, "%"], ["podiel rizika C", 33.3, "%"]]],
    hrp: ["dᵢⱼ = √((1 − ρᵢⱼ)/2),   α = 1 − V₁ / (V₁ + V₂)", [PX, "váhy, súčet 100 %", M21], [["vetva s rozptylom 1", 75, "%"], ["vetva s rozptylom 3", 25, "%"]]],
    lpmad: ["min (1/T) Σ uₜ,   uₜ ≥ ±(rₜ − r̄)ᵀw,   Σwᵢ = 1,   w ≥ 0", [PX, "váhy, súčet 100 %", M21], null],
    lpcvar: ["min ζ + Σ sₜ / ((1 − α) T),   sₜ ≥ −rₜᵀw − ζ,   sₜ ≥ 0", [PX, "váhy, súčet 100 %", M21], null],
    minvar: ["min wᵀΣw,   Σwᵢ = 1,   w ≥ 0", [PX, "váhy, súčet 100 %", M21], [["σ = 10 %", 80, "%"], ["σ = 20 %", 20, "%"]]],
    shrink: ["Σ_δ = ½ Σ + ½ · (tr Σ / n) · I,   min wᵀΣ_δ w", [PX, "váhy, súčet 100 %", M21], null],
    maxsh: ["max (μᵀw − r_f) / √(wᵀΣw),   Σwᵢ = 1,   w ≥ 0", [PX, "váhy, súčet 100 %", M21], null],
    hold2: ["wᵢ,ₜ₊₁ = wᵢ,ₜ (1 + rᵢ) / (1 + r_p)", ["začiatočné váhy", "váhy menia len ceny", "len na začiatku"], [["A po raste o 100 %", 75, "%"], ["B bez zmeny", 25, "%"]]],
    rq: ["koniec štvrťroka:  w → w*", ["aktuálne váhy", "cieľové váhy", "posledný deň štvrťroka"], [["A pred", 66, "%"], ["A po", 60, "%"]]],
    rband: ["obchod, keď  maxᵢ |wᵢ − wᵢ*| > h", ["denné váhy, hranica h", "cieľové váhy", "deň prekročenia hranice"], [["cieľ", 60, "%"], ["horná hranica", 70, "%"], ["dnes: obchod", 72, "%"]]],
    rqb: ["koniec štvrťroka a  maxᵢ |wᵢ − wᵢ*| > h", ["váhy na konci štvrťroka", "cieľové váhy", "najviac 4× za rok"], [["koniec júna: nič", 3, "p. b."], ["koniec septembra: obchod", 6, "p. b."], ["hranica", 5, "p. b."]]],
    spy: ["V_T = V₀ · P_T / P₀  (cena s dividendami)", ["cena fondu SPY", "hodnota indexu S&P 500", "len na začiatku"], null],
    yearly: ["koniec roka:  w → w*", ["aktuálne váhy", "cieľové váhy", "posledný deň roka"], [["každý z 9 sektorov", 8.9, "%"], ["IB01", 20, "%"]]],
    qtr: ["koniec štvrťroka:  w → w*", ["aktuálne váhy", "cieľové váhy", "posledný deň štvrťroka"], [["každý z 9 sektorov", 8.9, "%"], ["IB01", 20, "%"]]],
    monthly: ["koniec mesiaca:  w → w*", ["aktuálne váhy", "cieľové váhy", "posledný deň mesiaca"], [["každý z 9 sektorov", 8.9, "%"], ["IB01", 20, "%"]]],
    mom: ["mᵢ = P(t−21) / P(t−249),   w₍ₖ₎ = (9 − k) / 36", ["ceny 250 dní", "váhy podľa poradia", ME], [["1. najlepší", 22.2, "%"], ["2.", 19.4, "%"], ["5.", 11.1, "%"], ["8.", 2.8, "%"], ["9. najhorší", 0, "%"]]],
    contra: ["mᵢ = P(t−21) / P(t−249),   w od najhoršieho: (9 − k) / 36", ["ceny 250 dní", "váhy podľa poradia", ME], [["najhorší", 22.2, "%"], ["stredný", 11.1, "%"], ["najlepší", 0, "%"]]],
    volt: ["podiel akcií = min(1, 12 % / σ₆₀)", ["výnosy 60 dní", "podiel akcií, zvyšok IB01", ME], [["σ = 12 %", 100, "%"], ["σ = 16 %", 75, "%"], ["σ = 24 %", 50, "%"]]],
    sma: ["wᵢ = 1/9, ak  P > SMA₂₀₀,  inak IB01", ["ceny 200 dní", "sektor áno / nie", ME], [["nad priemerom", 5, "z 9"], ["pod priemerom", 4, "z 9"]]],
    spnn: ["w = softmax(s(x)),   max 12·r̄ − 5/2·Var − náklady", ["18 príznakov každého sektora", "váhy sektorov a IB01", ME], null],
    nnworst: ["min z 10 sietí", ["10 sietí s rôznym seedom", "najnižší koniec", "rovnako ako sieť"], null],
    nnbest: ["max z 10 sietí", ["10 sietí s rôznym seedom", "najvyšší koniec", "rovnako ako sieť"], null],
    mlp: ["h = tanh(W₂ · tanh(W₁x + b₁) + b₂)", NETG, [["vstupy", 208, ""], ["1. vrstva", 16, ""], ["2. vrstva", 16, ""]]],
    cnn: ["hₜ = ReLU(Σₖ wₖ xₜ₊ₖ + b)", NETG, [["dĺžka okna", 52, ""], ["filtre", 16, ""]]],
    tcn: ["h[t] = ReLU( Σk  w[k] · x[t − d·k] ),   d = 1, 2, 4, 8", NETG, [["dosah po 1. vrstve", 3, "krokov"], ["po 2.", 7, "krokov"], ["po 3.", 15, "krokov"], ["po 4.", 31, "krokov"]]],
    lstm: ["cₜ = fₜ⊙cₜ₋₁ + iₜ⊙c̃ₜ,   hₜ = oₜ⊙tanh(cₜ)", NETG, [["brány", 3, ""], ["bunky", 16, ""]]],
    gru: ["hₜ = (1 − zₜ)⊙hₜ₋₁ + zₜ⊙h̃ₜ", NETG, [["brány", 2, ""], ["bunky", 16, ""]]],
    trf: ["softmax(QKᵀ / √d) · V", NETG, [["hlavy", 2, ""], ["šírka", 16, ""]]],
    cnnsv: ["h = ReLU(A · [CNN₁ᴰ(čísla), CNN₂ᴰ(sviečky)]),   w = softmax(s(h))", ["čísla a sviečky 52 týždňov, odvetvie aj trh", "váhy 10 odvetví a IB01, súčet 100 %", ME], [["výška obrázka", 32, "px"], ["šírka obrázka", 156, "px"]]],
    pefeat: ["w = softmax(s(f_θ(x))),   max priemer ln(1 + wᵀy) − náklady", ["8 cenových a 4 makro vstupy, 21 krokov po 5 dní", "váhy 10 odvetví a IB01", ME], null],
    old: ["max 12·r̄ − 5/2·Var(r) − náklady", NETG, null],
    m110: ["wᵢ = 1 / 10", ["10 odvetví", "rovnaké váhy", "posledný deň mesiaca"], [["každé odvetvie", 10, "%"]]],
    h110: ["w₀ = 1/10, potom len drift", ["10 odvetví", "váhy menia ceny", "len na začiatku"], null],
    peidx: ["podiel akcií = 1 − 0,6 · q,   q = percentil P/E za 20 rokov", ["cena a zisk indexu S&P (Shiller)", "podiel akcií 40 až 100 %", "koniec mesiaca"], [["q = 0 (lacný trh)", 100, "%"], ["q = 0,5", 70, "%"], ["q = 1 (drahý trh)", 40, "%"]]],
    epmkt: ["wᵢ = Kᵢ / Σⱼ Kⱼ", ["všetky firmy USA", "kapitalizačné váhy", "len na začiatku"], null],
    epeq: ["w = 1/10 každej skupine", EPG, [["každá skupina", 10, "%"]]],
    ep2020: ["lacné 20 % : 2,   stred : 1,   drahé 20 % : 0", EPG, [["lacných 20 %", 40, "%"], ["stredných 60 %", 60, "%"], ["drahých 20 %", 0, "%"]]],
    epcheap: ["lacné 20 % : 1,   ostatné : 0", EPG, [["2 najlacnejšie skupiny", 100, "%"], ["ostatné", 0, "%"]]],
    epexp: ["drahé 20 % : 1,   ostatné : 0", EPG, [["2 najdrahšie skupiny", 100, "%"], ["ostatné", 0, "%"]]],
    epfit: ["max rast(x, y, b) na 1951–1999", EPG, [["lacných 20 % (váha 3)", 66.7, "%"], ["stredných 30 % (váha 1)", 33.3, "%"], ["drahých 50 %", 0, "%"]]],
    epfitc: ["max rast(x) na 1951–1999", EPG, [["10 % najlacnejších", 100, "%"], ["ostatné", 0, "%"]]],
    epnet: ["w = softmax(s₁, …, s₁₁, s_IB01)", ["E/P, jeho percentil, výnosy, volatilita, makro", "váhy 11 skupín a IB01", "mesačne"], null],
    logit: ["p = 1 / (1 + e^−(a + b₁x₁ + … + bₖxₖ))", AUCG, [["a + bᵀx = −2", 12, "%"], ["a + bᵀx = 0", 50, "%"], ["a + bᵀx = 2", 88, "%"]]],
    imlp: ["p = σ(vᵀ · ReLU(Wx + b) + c),   4 neuróny", AUCG, null],
    ihold: ["podiel akcií = 1", ["cena trhu USA", "100 % akcie", "len na začiatku"], null],
    iinv: ["IB01, ak  min(sₜ, …, sₜ₋ₖ₊₁) < h", INVG, [["mesiace v IB01 po inverzii (K)", 12, "mes."]]],
    iend: ["signál: sₜ₋₁ < h ≤ sₜ;  potom K mesiacov IB01", INVG, null],
    iand: ["IB01, ak  min(s) za K mesiacov < h  a  trh < SMA₁₀", INVG, null],
    itrend: ["akcie, ak  Pₜ ≥ priemer(Pₜ₋ₖ₊₁, …, Pₜ)", ["mesačná cena trhu", "akcie alebo IB01", "koniec mesiaca"], [["cena", 95, ""], ["priemer 10 mes.", 100, ""]]],
    ineu: ["podiel akcií = 1 / (1 + e^−(a + b₁s + b₂·min₁₂ s))", ["krivka s a jej minimum za 12 mesiacov", "podiel akcií 0 až 100 %", "koniec mesiaca"], null],
    ineut: ["podiel akcií = 1 / (1 + e^−(a + bᵀ(s, min₁₂ s, odchýlka od SMA₁₀)))", ["krivka, jej minimum, trend", "podiel akcií 0 až 100 %", "koniec mesiaca"], null],
    pefirm: ["skóre = 1,5 − q,   wᵢ = skóreᵢ / Σ skóre,   2 % ≤ wᵢ ≤ 10 %", ["P/E a EPS firmy známe v deň rozhodnutia", "váhy 18 firiem", "koniec mesiaca"], [["q = 0 (najlacnejšia)", 1.5, ""], ["q = 0,5", 1, ""], ["q = 1 (najdrahšia)", 0.5, ""]]],
    m118: ["wᵢ = 1 / 18", ["18 firiem", "rovnaké váhy", "koniec mesiaca"], [["každá firma", 5.6, "%"]]],
    s50: ["drž, ak  SMA₅₀ > SMA₂₀₀", ["200 denných cien", "akcia alebo IB01", DAY], null],
    s200: ["drž, ak  P > SMA₂₀₀", ["200 denných cien", "akcia alebo IB01", DAY], null],
    brk: ["kúp: P > max₅₅,   predaj: P < min₂₀", ["55 denných cien", "akcia alebo IB01", DAY], null],
    m121: ["drž, ak  P(t−21) > P(t−252)", ["252 denných cien", "akcia alebo IB01", "kontrola každých 21 dní"], null],
    boll: ["kúp: P < SMA₂₀ − 2σ,   predaj: P > SMA₂₀", ["20 denných cien", "akcia alebo IB01", DAY], null],
    rsi: ["RSI = 100 − 100 / (1 + Ū / D̄)", ["14 denných zmien ceny", "akcia alebo IB01", DAY], [["kúp pod", 30, ""], ["predaj nad", 55, ""]]],
    v15: ["podiel = min(1, 15 % / σ₂₀)", ["20 denných výnosov", "podiel akcie, zvyšok IB01", "každý deň"], [["σ = 15 %", 100, "%"], ["σ = 30 %", 50, "%"], ["σ = 60 %", 25, "%"]]],
    resid: ["V = B₀ + Σₜ (ROE − r) · Bₜ₋₁ / (1 + r)ᵗ", ["kapitál B, ROE, požadovaný výnos r", "hodnota firmy", "neobchoduje"], null],
    sotp: ["V = Σ EBITDAₖ · násobokₖ − čistý dlh", ["EBITDA a násobok každej divízie", "hodnota firmy", "neobchoduje"], null],
    qual: ["skóre = Σ body za splnené podmienky", ["výkazy firmy", "poradie firiem", "neobchoduje"], null],
    mos: ["kúp, ak  P < V · (1 − zľava)", ["odhad hodnoty V, cena P", "kúpiť / nekúpiť", "pod hraničnou cenou"], [["hodnota V", 100, "€"], ["kúpna hranica pri zľave 30 %", 70, "€"]]]
  };
  const W7 = [[/^1\/N/, "n1"], [/^(Min\. rozptyl \+|Zmrštenie)/, "shrink"], [/^(Min\. rozptyl|Minimálny rozptyl)/, "minvar"], [/^Max Sharpe/, "maxsh"], [/^Inverzná vol/, "invvol"], [/^Risk parity/, "rp"], [/^HRP/, "hrp"]];
  const SP = [[/^S&P 500/, "spy"], [/^Min\. MAD/, "lpmad"], [/^Min\. CVaR/, "lpcvar"], [/^Kúp a drž/, "hold2"], [/^Ročne/, "yearly"], [/^Štvrťročne/, "qtr"], [/^Mesačne/, "monthly"], [/^Kvartál/, "rqb"], [/^Hranica/, "rband"], [/^Momentum/, "mom"], [/^Protitrend/, "contra"], [/^Cielená/, "volt"], [/^Trend SMA/, "sma"], [/^Neurónová sieť/, "spnn"], [/najhoršia/, "nnworst"], [/najlepšia/, "nnbest"], ...W7];
  const BENCH = [[/SPY/, "spy"], [/^Kúp a drž 1\/10/, "h110"], [/^1\/10/, "m110"], [/^P\/E a EPS/, "peidx"]];
  const MAP = {
    "w-sptr": [[/SPY/, "spy"], [/^(SMA 50|Kĺzavý medián)/, "s50"], [/^Cena nad/, "s200"], [/^Prielom/, "brk"], [/^Momentum/, "m121"], [/^Bollinger/, "boll"], [/^RSI/, "rsi"]], "w-pfcmp": W7, "w-spcmp": SP, "w-spnn": SP, "w-rebal": [[/^Štvrťročne/, "rq"], [/^Hranica/, "rband"], [/^Kúp/, "hold2"]],
    "w-art": [[/^CNN \+ sviečky/, "cnnsv"], [/\+ P\/E/, "pefeat"], ...BENCH, [/^MLP/, "mlp"], [/^CNN/, "cnn"], [/^TCN/, "tcn"], [/^LSTM/, "lstm"], [/^GRU/, "gru"], [/^Transformer/, "trf"]],
    "w-arch": [...BENCH, [/^(MLP|CNN|TCN|LSTM|GRU|Transformer)/, "old"]],
    "w-ep": [[/^Trh/, "epmkt"], [/^Rovnako/, "epeq"], [/^Kúp 20/, "ep2020"], [/^Len 20/, "epcheap"], [/^20 %/, "epexp"], [/hranice$/, "epfit"], [/len najlac/, "epfitc"], [/sieť/, "epnet"]],
    "w-inv": [[/, logit/, "logit"], [/, MLP/, "imlp"]],
    "w-invr": [[/^Kúp/, "ihold"], [/ A trh/, "iand"], [/^Inverzia/, "iinv"], [/^Po skončení/, "iend"], [/^Trend/, "itrend"], [/krivka \+ trend/, "ineut"], [/^Neurón/, "ineu"]],
    "w-pe": [[/SPY/, "spy"], [/index/, "peidx"], [/^P\/E/, "pefirm"], [/^1\/18/, "m118"], [/^Kúp a drž 1\/10/, "h110"], [/^1\/10/, "m110"], [/^Kúp a drž/, "hold2"]],
    "Portfóliá bez odhadu": W7, "Backtest:": W7, "Vyhodnotenie:": W7,
    "Pravidlá z grafu": [[/^SMA 50/, "s50"], [/^Cena nad/, "s200"], [/^Prielom/, "brk"], [/^Momentum/, "m121"], [/^Bollinger/, "boll"], [/^RSI/, "rsi"], [/^Cielená/, "v15"]],
    "Ďalšie metódy z výkazov": [[/^Reziduálny/, "resid"], [/^Súčet/, "sotp"], [/^Skórovanie/, "qual"], [/^Bezpečnostná/, "mos"]]
  };
  MAP["w-eptr"] = MAP["w-ep"];
  const CD = window.CARDS, ARCH = [[/^MLP/, "mlp"], [/^CNN/, "cnn"], [/^TCN/, "tcn"], [/^LSTM/, "lstm"], [/^GRU/, "gru"], [/^Transformer/, "trf"]];
  for (const [k, e] of Object.entries(CD.EX)) D[k][3] = e;
  for (const [s, rows] of Object.entries(CD.ROWS)) MAP[s] = rows.map(([n, idea, f, steps, ex], i) => { const k = `${s}#${i}`; D[k] = [null, idea, steps, ex]; X[k] = [f, null, null]; return [{test: x => x.startsWith(n)}, k]; });
  MAP["Siete na váhy: ako"] = ARCH;
  const ARCHTXT = {MLP: "mlp", CNN: "cnn", TCN: "tcn", LSTM: "lstm", GRU: "gru", Transformer: "trf"};
  const rulesOf = table => {
    const w = table.closest(".widget");
    if (w) return MAP[w.id];
    const h = (table.closest("section") || table).querySelector("h2"), t = table.closest(".mtab")?.dataset.card || (h ? h.textContent.trim() : ""), k = Object.keys(MAP).find(x => !x.startsWith("w-") && t.startsWith(x));
    return k && MAP[k];
  };
  const find = td => { const r = rulesOf(td.closest("table")), s = td.textContent.trim(), q = r && r.find(x => x[0].test(s)); return q && q[1]; };
  const mark = root => {
    for (const t of root.querySelectorAll(".slides table, .widget table")) for (const b of t.tBodies) for (const r of b.rows) {
      const td = r.cells[0];
      if (!td || td.classList.contains("algo") || td.colSpan > 1 || !find(td)) continue;
      td.classList.add("algo"); td.tabIndex = 0; td.setAttribute("role", "button"); td.title = "Kliknite: čo robí tento algoritmus";
    }
  };
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  let box = null, back = null;
  const close = () => { if (box) { box.remove(); box = null; if (back && back.isConnected) back.focus({preventScroll: true}); } };
  const open = td => {
    close();
    back = td;
    const k = find(td), [title, idea, steps, ex] = D[k], name = td.textContent.trim(), a = el("div", "algo-card");
    const x = el("button", "algo-x", "×"); x.type = "button"; x.title = "Zavrieť (Esc)"; x.onclick = close;
    const sw = td.querySelector(".sw"), h = el("div", "algo-t", !title || k === "old" || k === "pefeat" || k === "epnet" ? name : title);
    if (sw) h.prepend(sw.cloneNode());
    const ol = el("ol");
    const S = [...steps];
    const arch = (k === "pefeat" || k === "old") && D[ARCHTXT[name.split(" ")[0]]];
    if (arch) S.splice(k === "old" ? 1 : 0, 0, arch[1] + " " + arch[2][0].replace(" (variant bez P/E na slajde o inom cieli dĺžky 5)", "").replace("dĺžky 3 →", k === "old" ? "dĺžky 5 →" : "dĺžky 3 →"));
    for (const s of S) ol.append(el("li", "", s.replace(" (variant bez P/E na slajde o inom cieli dĺžky 5)", "")));
    const [form, io, bars] = X[k];
    a.append(x, h, el("div", "algo-i", idea), el("div", "algo-f", form));
    show(a, x, io, S.length ? ol : null, bars, ex, title || name);
  };
  const show = (a, x, io, ol, bars, ex, title) => {
    if (io) {
    const g = el("div", "algo-io");
    [["Vstup", io[0]], ["Výstup", io[1]], [title.startsWith("Metóda") ? "Kedy sa hodí" : title.startsWith("Stratégia") ? "Kedy investuje" : "Kedy obchoduje", io[2]]].forEach(([t, v]) => { const c = el("div"); c.append(el("b", "", t), el("span", "", v)); g.append(c); });
    a.append(g); }
    a.append(el("div", "algo-h", io ? "Postup" : title.startsWith("Zaujímavosť") ? "Položky" : "Ako to funguje"), ol);
    if (bars || ex) a.append(el("div", "algo-h", "Príklad"));
    if (bars) { const m = Math.max(...bars.map(b => b[1])), t = el("div", "algo-b"); for (const [l, v, u] of bars) { const r = el("i"); r.style.width = `${Math.max(0.5, 100 * v / m)}%`; const w = el("div"); w.append(r); t.append(el("span", "", l), w, el("b", "", `${String(v).replace(".", ",")} ${u}`)); } a.append(t); }
    if (ex) for (const q of ex.split("\n")) a.append(el("div", "algo-e", q));
    box = el("div", "algo-box"); box.append(a); a.setAttribute("role", "dialog"); a.setAttribute("aria-label", title);
    box.addEventListener("click", e => { if (e.target === box) close(); });
    for (const n of ["wheel", "touchstart", "touchmove"]) box.addEventListener(n, e => e.stopPropagation());
    document.querySelector(".reveal").append(box);
    x.focus({preventScroll: true});
  };
  // the "?" behind the title of a slide
  const openSlide = b => {
    close(); back = b;
    const t = b.dataset.card, [idea, form, steps, ex] = CD.SLIDE[t], a = el("div", "algo-card"), x = el("button", "algo-x", "×"), ol = el("ol");
    x.type = "button"; x.title = "Zavrieť (Esc)"; x.onclick = close;
    for (const s of steps) ol.append(el("li", "", s));
    a.append(x, el("div", "algo-t", (b.dataset.title || b.parentNode.firstChild.textContent.trim())), el("div", "algo-i", idea), el("div", "algo-f", form));
    show(a, x, null, ol, null, ex, t);
    // the longer text of the slide (or of its tab) lies in .more and is read here
    const S = b.closest("section"), from = b.dataset.k !== undefined ? S.querySelectorAll(".mtab")[+b.dataset.k] : b.closest(".mtab") || S, M = [...from.querySelectorAll(".more")].filter(m => from !== S || !m.closest(".mtab.sl"));
    if (M.length) { a.append(el("div", "algo-h", "Podrobnosti")); for (const m of M) { const c = m.cloneNode(true); c.className = "algo-m"; a.append(c); } }
  };
  const markTitles = () => { for (const h of document.querySelectorAll(".slides section h2")) { if (h.closest("section").classList.contains("charts")) continue; const s = h.textContent.trim(), k = Object.keys(CD.SLIDE).find(q => s.startsWith(q)); if (!k) continue; const b = el("button", "card-btn", "?"); b.type = "button"; b.dataset.card = k; b.title = "Vysvetlivka s príkladom"; b.onclick = () => openSlide(b); h.append(b); }
    for (const m of document.querySelectorAll(".mtab[data-card]")) { const k = Object.keys(CD.SLIDE).find(q => m.dataset.card.startsWith(q)); if (!k) continue; const b = el("button", "card-btn tabq", "?"); b.type = "button"; b.dataset.card = k; b.dataset.title = m.dataset.card; b.title = "Vysvetlivka s príkladom"; b.onclick = () => openSlide(b); const bar = m.closest("section").querySelector(".tabbar"); if (bar) { b.dataset.k = [...m.closest("section").querySelectorAll(".mtab")].indexOf(m); b.hidden = !m.classList.contains("on"); bar.append(b); } else { m.prepend(b); dockInCtl(m, b); } } };
  // a slide with one tab has no tab bar: its "?" joins the control row of the widget once the widget is drawn
  const dockInCtl = (m, b) => {
    const put = () => { const ctl = m.querySelector(".widget > .ctl"); if (ctl && b.parentElement !== ctl) ctl.append(b); };
    put(); new MutationObserver(put).observe(m, {childList: true, subtree: true});
  };
  const openExp = b => {
    close(); back = b;
    const [title, rows] = EXP[b.dataset.exp], c = el("div", "algo-card exp"), x = el("button", "algo-x", "×"), dl = el("dl");
    x.type = "button"; x.title = "Zavrieť (Esc)"; x.onclick = close;
    Q.forEach((q, i) => rows[i] && dl.append(el("dt", "", q), el("dd", "", rows[i])));
    c.append(x, el("div", "algo-t", title), dl); c.setAttribute("role", "dialog"); c.setAttribute("aria-label", title);
    box = el("div", "algo-box"); box.append(c);
    box.addEventListener("click", e => { if (e.target === box) close(); });
    for (const n of ["wheel", "touchstart", "touchmove"]) box.addEventListener(n, e => e.stopPropagation());
    document.querySelector(".reveal").append(box); x.focus({preventScroll: true});
  };
  const openStrat = b => {
    close(); back = b;
    const [title, idea, form, io, steps, bars, ex] = CD.STRAT[b.dataset.strat], a = el("div", "algo-card"), x = el("button", "algo-x", "×"), ol = el("ol");
    x.type = "button"; x.title = "Zavrieť (Esc)"; x.onclick = close;
    for (const s of steps) ol.append(el("li", "", s));
    a.append(x, el("div", "algo-t", title), el("div", "algo-i", idea), el("div", "algo-f", form));
    show(a, x, io, ol, bars, ex, title);
  };
  document.addEventListener("click", e => { const b = e.target.closest && e.target.closest(".strat-btn"); if (b) openStrat(b); });
  document.addEventListener("click", e => { const b = e.target.closest && e.target.closest(".exp-btn"); if (b) openExp(b); });
  document.addEventListener("click", e => { const td = e.target.closest && e.target.closest("td.algo"); if (td) open(td); });
  window.addEventListener("keydown", e => {
    if (box) {
      if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); close(); }
      else if (!["Enter", " ", "Tab"].includes(e.key)) e.stopImmediatePropagation();           // the slide does not change under the card
      else e.stopPropagation();
      return;
    }
    if ((e.key === "Enter" || e.key === " ") && e.target.matches && e.target.matches("td.algo")) { e.preventDefault(); e.stopImmediatePropagation(); open(e.target); }
  }, true);
  // math slide: related topics as tabs, switched by the mouse only; the clicker and the arrow keys move between slides
  const tabs = () => {
    for (const s of document.querySelectorAll(".slides section.math")) {
      const M = [...s.querySelectorAll(".mtab")];
      if (M.length < 2) { M[0].classList.add("on"); continue; }
      const bar = el("div", "tabbar");
      let B = [];
      // fragments of a hidden tab are no steps: the clicker steps only through the shown tab, from its first step
      M.forEach(m => m.querySelectorAll(".fragment").forEach(f => f.classList.add("tabfrag")));
      const set = k => { M.forEach((m, n) => m.querySelectorAll(".tabfrag").forEach(f => { f.classList.toggle("fragment", n === k); f.classList.remove("visible", "current-fragment"); }));
        if (window.Reveal && Reveal.isReady && Reveal.isReady()) { Reveal.syncFragments(); if (Reveal.getCurrentSlide() === s) { const i = Reveal.getIndices(s); Reveal.slide(i.h, i.v || 0, -1); } }
        M.forEach((m, n) => m.classList.toggle("on", n === k)); B.forEach((b, n) => b.classList.toggle("on", n === k)); bar.querySelectorAll(".tabq").forEach(b => { b.hidden = +b.dataset.k !== k; }); };
      B = M.map((m, k) => { const b = el("button", "", m.dataset.name); b.type = "button"; b.tabIndex = -1; b.onclick = () => { set(k); b.blur(); }; bar.append(b); return b; });
      s.querySelector("h2").after(bar); set(0);
    }
  };
  // index cards as a 3D carousel: the middle card faces the viewer, its neighbours are turned away; drag with the mouse to rotate
  const carousels = () => {
    for (const box of document.querySelectorAll(".slides .cards5")) {
      const C = [...box.querySelectorAll(":scope > .column")], n = C.length;
      if (n < 4) continue;
      box.classList.add("carousel3d");
      const stage = el("div", "c3-stage"); box.append(stage); C.forEach(c => stage.append(c));
      let pos = 0, x0 = 0, p0 = 0, drag = false, vel = 0, tPrev = 0, pPrev = 0;
      const step = 170;                                                       // px of mouse travel per card; a fast flick spins on
      const draw = () => C.forEach((c, k) => {
        let d = ((k - pos) % n + n) % n; if (d > n / 2) d -= n;             // signed distance on the ring
        const a = Math.min(Math.abs(d), 2);
        c.style.transform = `translateX(${d * 330}px) translateZ(${-a * 140}px) rotateY(${-Math.max(-1.6, Math.min(1.6, d)) * 38}deg)`;
        c.style.opacity = a > 1.6 ? 0 : 1 - 0.35 * a; c.style.zIndex = String(100 - Math.round(a * 10));
        c.classList.toggle("front", Math.abs(d) < 0.5);
      });
      const fit = () => { stage.style.height = `${Math.max(...C.map(c => c.offsetHeight)) + 24}px`; };
      box.addEventListener("pointerdown", e => { drag = true; x0 = e.clientX; p0 = pos; vel = 0; tPrev = performance.now(); pPrev = pos; box.classList.add("drag"); box.setPointerCapture(e.pointerId); e.preventDefault(); });
      box.addEventListener("pointermove", e => { if (!drag) return; const k = box.getBoundingClientRect().width / box.offsetWidth || 1; pos = p0 - (e.clientX - x0) / k / step; const t = performance.now(); if (t > tPrev) { vel = 0.7 * vel + 0.3 * (pos - pPrev) / (t - tPrev); tPrev = t; pPrev = pos; } draw(); });
      const end = () => { if (!drag) return; drag = false; box.classList.remove("drag"); pos = Math.round(pos + Math.max(-3, Math.min(3, vel * 300))); vel = 0; draw(); };
      box.addEventListener("pointerup", end); box.addEventListener("pointercancel", end);
      box.after(el("div", "car-hint", "← podržte myš a otáčajte →"));
      draw(); fit(); new ResizeObserver(fit).observe(C[0]);
    }
  };
  const start = () => {
    tabs(); carousels();
    markTitles(); mark(document);
    new MutationObserver(l => { if (l.some(q => q.target.closest && q.target.closest(".widget"))) mark(document); }).observe(document.documentElement, {childList: true, subtree: true});
    if (window.Reveal && Reveal.on) Reveal.on("slidechanged", close);
  };
  window.ALGO = {D, MAP, EXP, X};
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();

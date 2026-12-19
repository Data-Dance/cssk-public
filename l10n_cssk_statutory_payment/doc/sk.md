---
title: Zákonné platby CZ/SK
summary: Rozpoznanie platieb miezd, daní a poistného na bankových výpisoch, ich druh a obdobie a zaúčtovanie na správny účet.
verified: 19.0.1.0.0
---

## Na čo slúži {#purpose}

Za väčšinou bankových pohybov stojí doklad: faktúra, došlá faktúra, výdavok.
Za niektorými nikdy. Čisté mzdy, sociálne a zdravotné poistenie, preddavky na
daň zo závislej činnosti, DPH, daň z príjmov, daň z motorových vozidiel,
poplatky banky a daň z finančných transakcií, ktorú banka zráža, sa platia na
základe výplatnej listiny alebo daňového priznania, nie faktúry.

Ak mzdy a priznania vznikajú v Odoo, ich účtovné zápisy vytvoria záväzky a
tieto platby ich vyrovnajú. Ak vznikajú inde (mzdový program účtovníčky,
priznanie podané ručne), bankový pohyb je jedinou stopou po nich v Odoo.
Ponechaný na účte 261 skresľuje náklady a záväzky firmy celý rok, a s nimi
každé číslo z účtovníctva, od výkazu ziskov a strát po odhad dane.

Tento modul ich rozpozná, označí **druhom** a **obdobím**, za ktoré sa platia,
a zaúčtuje ich na správny účet.

Závisí len od modulu `account` a od
[Platobných symbolov CZ/SK](module:l10n_cssk_payment_symbols), takže funguje
v Community aj Enterprise a nepotrebuje nástroj na párovanie. Pravidlá pre
jednotlivé krajiny sú v samostatnom module:
[Zákonné platby SK](module:l10n_sk_statutory_payment).

## Ako funguje {#how}

**Druhy platieb** hovoria, čo platba je: *čisté mzdy*, *sociálne poistenie*,
*zdravotné poistenie*, *preddavky na daň zo závislej činnosti*, *daň vyberaná
zrážkou*, *DPH*, *daň z príjmov*, *daň z motorových vozidiel*, *ostatné dane a
poplatky*, *pokuty a penále*, *bankové poplatky*; moduly krajín pridávajú
vlastné. Každý druh sa účtuje na prvý účet firmy, ktorého kód začína jeho
predponou (český a slovenský účtový rozvrh majú spoločné triedy: 331, 336,
341, 342, 343, 345, 538, 545, 568), ak firma nemá pri druhu nastavený iný účet.

**Pravidlá rozpoznania** hovoria, podľa čoho ho spoznať:

| Podmienka | Príklad |
|---|---|
| IBAN protistrany | predčíslie účtu daňového úradu, ktoré určuje druh dane |
| konštantný symbol | `3118` sociálne poistenie, `0038` mzdy |
| variabilný alebo špecifický symbol | `999` pri dani z finančných transakcií, ktorú zráža banka |
| text platby a názov protistrany | *Dôvera zdravotná poisťovňa* |
| bez účtu protistrany | poplatky banky |
| príjemca je zamestnanec | bankový účet zamestnanca (aplikácia Zamestnanci) |

Musia platiť všetky podmienky, ktoré pravidlo nastavuje; pravidlá sa skúšajú
v poradí a vyhráva prvé, ktoré sedí. Pravidlo tiež hovorí, kde platba uvádza
obdobie (symbol a vzor: mesiac, štvrťrok alebo rok). Ak ho neuvádza, rozhodne
druh: mzdy a poistné patria do mesiaca pred platbou, DPH nehádame vôbec.

Rozpoznanie beží pri vytvorení riadku výpisu, nech ho vytvorilo čokoľvek
(súbor z banky, napojenie na banku, ručne zadaný riadok), a na požiadanie.
Inštalácia modulu roztriedi riadky, ktoré už v databáze sú; nič nezaúčtuje.
Keď to, čo pravidlá čítajú, príde neskôr (platobné symboly alebo účet
protistrany, ktoré bankové napojenie doplní na riadok naimportovaný skôr
iným zdrojom bez nich), nespárovaný riadok sa rozpozná znova; druh zadaný
ručne zostane a nič sa tým nezaúčtuje.

## Použitie {#use}

**Účtovníctvo → Účtovníctvo → Transakcie → Zákonné platby** zobrazuje
rozpoznané riadky zoskupené podľa druhu, s obdobím a informáciou, či sú
zaúčtované. Filtre *Na zaúčtovanie* a *Nespárované, bez druhu* sú dva zoznamy,
ktoré sa oplatí každý mesiac prejsť.

- **Rozpoznať zákonné platby** (ponuka akcií): znovu spustí pravidlá na
  vybraných riadkoch. Druh, ktorý ste zvolili ručne, sa nikdy neprepíše.
- **Zaúčtovať zákonné platby** (ponuka akcií): presunie vybrané riadky z účtu
  261 na účet ich druhu a zapíše druh a obdobie na položku denníka. Riadok
  chránený dátumom uzamknutia alebo s druhom bez účtu sa preskočí a nahlási;
  nič sa nezaúčtuje do polovice. Vlastná akcia Odoo *Zrušiť párovanie* ho
  vráti späť.
- Druh riadku zmeníte priamo v zozname. Obdobie, ktoré bolo len odhadom
  pôvodného druhu, nahradí odhad nového druhu; obdobie prečítané zo symbolov
  platby zostane.

Ak je účet párovateľný a čaká na ňom práve jedna otvorená položka **toho
istého partnera** v rovnakej sume (napr. záväzok voči poisťovni z mzdového
zápisu), zaúčtovanie ich spáruje. Samotná suma sa nikdy nepovažuje za zhodu.

## Kontrola úplnosti {#coverage}

**Účtovníctvo → Výkazy → Pokrytie zákonných platieb** odpovedá, či je
účtovníctvo dosť úplné na to, aby sa mu dalo veriť, pre firmu a rozsah
mesiacov (predvolene tento rok po posledný celý mesiac):

- koľko bankových pohybov z rozsahu je spárovaných, ako podiel aj počty:
  *Nespárované*, *Nezaúčtované* (rozpoznané, ale stále na účte 261) a
  *Odchádzajúce bez druhu* (tam by sa skrývala chýbajúca platba miezd alebo
  dane). Každý počet otvorí svoje riadky;
- tabuľku zákonných platieb podľa druhu a mesiaca, do ktorého patria
  (poistné za október zaplatené 8. novembra patrí októbru); každá bunka
  ukazuje sumu a či je zaúčtovaná.

Druhy označené *Očakávané každý mesiac* (čisté mzdy, sociálne a zdravotné
poistenie, preddavky na daň zo závislej činnosti) sa v mesiaci bez platby
označia ako **chýba**, a to od prvého mesiaca, za ktorý firma takú platbu
zaplatila (hľadá sa aj rok pred rozsahom), keď už skončil mesiac po ňom.
Firma bez zamestnancov preto žiadne medzery nevidí a práve skončený mesiac
ukáže *ešte nesplatné*, nie chýba. DPH sa každý mesiac neočakáva: môže byť
štvrťročná alebo to môže byť nadmerný odpočet.

## Nastavenia {#settings}

**Účtovníctvo → Nastavenia → Banka a hotovosť → Zaúčtovať zákonné platby pri
importe**: riadky rozpoznané pravidlom s voľbou *Zaúčtovať automaticky* sa
zaúčtujú hneď pri importe. Predvolene vypnuté. Pravidlá, ktoré platbu spoznajú
len podľa názvu alebo všeobecného slova, sa samy nezaúčtujú nikdy.

Druhy a pravidlá sú v **Účtovníctvo → Konfigurácia → Zákonné platby**.
Pravidlá dodané modulom krajiny sú zákonné údaje a aktualizácia ich prepíše:
namiesto ich úprav pridajte vlastné pravidlá.

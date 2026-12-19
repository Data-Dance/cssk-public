---
title: Zákonné platby CZ/SK
summary: Rozpoznání plateb mezd, daní a pojistného na bankovních výpisech, jejich druh a období a zaúčtování na správný účet.
verified: 19.0.1.0.0
---

## K čemu slouží {#purpose}

Za většinou bankovních pohybů stojí doklad: faktura, přijatá faktura, výdaj.
Za některými nikdy. Čisté mzdy, sociální a zdravotní pojištění, zálohy na daň
ze závislé činnosti, DPH, daň z příjmů, silniční daň, poplatky banky se platí
na základě výplatní listiny nebo daňového přiznání, ne faktury.

Pokud mzdy a přiznání vznikají v Odoo, jejich účetní zápisy vytvoří závazky a
tyto platby je vyrovnají. Pokud vznikají jinde (mzdový program účetní,
přiznání podané ručně), bankovní pohyb je jedinou stopou po nich v Odoo.
Ponechaný na účtu 261 zkresluje náklady a závazky firmy celý rok, a s nimi
každé číslo z účetnictví, od výkazu zisku a ztráty po odhad daně.

Tento modul je rozpozná, označí **druhem** a **obdobím**, za které se platí,
a zaúčtuje je na správný účet.

Závisí jen na modulu `account` a na
[Platebních symbolech CZ/SK](module:l10n_cssk_payment_symbols), takže funguje
v Community i Enterprise a nepotřebuje nástroj na párování. Pravidla pro
jednotlivé země jsou v samostatných modulech.

## Jak funguje {#how}

**Druhy plateb** říkají, co platba je: *čisté mzdy*, *sociální pojištění*,
*zdravotní pojištění*, *zálohy na daň ze závislé činnosti*, *srážková daň*,
*DPH*, *daň z příjmů*, *silniční daň*, *ostatní daně a poplatky*, *pokuty a
penále*, *bankovní poplatky*; moduly zemí přidávají vlastní. Každý druh se
účtuje na první účet firmy, jehož kód začíná jeho předponou (český a slovenský
účtový rozvrh mají společné třídy: 331, 336, 341, 342, 343, 345, 538, 545,
568), pokud firma nemá u druhu nastaven jiný účet.

**Pravidla rozpoznání** říkají, podle čeho ho poznat:

| Podmínka | Příklad |
|---|---|
| IBAN protistrany | předčíslí účtu finančního úřadu, které určuje druh daně |
| konstantní symbol | `0038` mzdy |
| variabilní nebo specifický symbol | období platby |
| text platby a název protistrany | *Všeobecná zdravotní pojišťovna* |
| bez účtu protistrany | poplatky banky |
| příjemce je zaměstnanec | bankovní účet zaměstnance (aplikace Zaměstnanci) |

Musí platit všechny podmínky, které pravidlo nastavuje; pravidla se zkoušejí
v pořadí a vyhrává první, které sedí. Pravidlo také říká, kde platba uvádí
období (symbol a vzor: měsíc, čtvrtletí nebo rok). Pokud ho neuvádí,
rozhodne druh: mzdy a pojistné patří do měsíce před platbou, DPH nehádáme
vůbec.

Rozpoznání běží při vytvoření řádku výpisu, ať ho vytvořilo cokoli (soubor
z banky, napojení na banku, ručně zadaný řádek), a na požádání. Instalace
modulu roztřídí řádky, které už v databázi jsou; nic nezaúčtuje.
Když to, co pravidla čtou, přijde později (platební symboly nebo účet
protistrany, které bankovní napojení doplní na řádek naimportovaný dříve
jiným zdrojem bez nich), nespárovaný řádek se rozpozná znovu; druh zadaný
ručně zůstane a nic se tím nezaúčtuje.

## Použití {#use}

**Účetnictví → Účetnictví → Transakce → Zákonné platby** zobrazuje rozpoznané
řádky seskupené podle druhu, s obdobím a informací, zda jsou zaúčtované.
Filtry *K zaúčtování* a *Nespárované, bez druhu* jsou dva seznamy, které se
vyplatí každý měsíc projít.

- **Rozpoznat zákonné platby** (nabídka akcí): znovu spustí pravidla na
  vybraných řádcích. Druh, který jste zvolili ručně, se nikdy nepřepíše.
- **Zaúčtovat zákonné platby** (nabídka akcí): přesune vybrané řádky z účtu
  261 na účet jejich druhu a zapíše druh a období na položku deníku. Řádek
  chráněný datem uzamčení nebo s druhem bez účtu se přeskočí a nahlásí; nic
  se nezaúčtuje napůl. Vlastní akce Odoo *Zrušit párování* ho vrátí zpět.
- Druh řádku změníte přímo v seznamu. Období, které bylo jen odhadem
  původního druhu, nahradí odhad nového druhu; období přečtené ze symbolů
  platby zůstane.

Pokud je účet párovatelný a čeká na něm právě jedna otevřená položka **téhož
partnera** ve stejné částce (např. závazek vůči pojišťovně z mzdového zápisu),
zaúčtování je spáruje. Samotná částka se nikdy nepovažuje za shodu.

## Kontrola úplnosti {#coverage}

**Účetnictví → Výkazy → Pokrytí zákonných plateb** odpovídá, zda je
účetnictví dost úplné na to, aby se mu dalo věřit, pro firmu a rozsah
měsíců (výchozí je letošní rok po poslední celý měsíc):

- kolik bankovních pohybů z rozsahu je spárovaných, jako podíl i počty:
  *Nespárované*, *Nezaúčtované* (rozpoznané, ale stále na účtu 261) a
  *Odchozí bez druhu* (tam by se skrývala chybějící platba mezd nebo daně).
  Každý počet otevře své řádky;
- tabulku zákonných plateb podle druhu a měsíce, do kterého patří
  (pojistné za říjen zaplacené 8. listopadu patří říjnu); každá buňka
  ukazuje částku a zda je zaúčtovaná.

Druhy označené *Očekávané každý měsíc* (čisté mzdy, sociální a zdravotní
pojištění, zálohy na daň ze závislé činnosti) se v měsíci bez platby
označí jako **chybí**, a to od prvního měsíce, za který firma takovou platbu
zaplatila (hledá se i rok před rozsahem), jakmile skončil měsíc po něm.
Firma bez zaměstnanců proto žádné mezery nevidí a právě skončený měsíc
ukáže *ještě nesplatné*, ne chybí. DPH se každý měsíc neočekává: může být
čtvrtletní, nebo to může být nadměrný odpočet.

## Nastavení {#settings}

**Účetnictví → Nastavení → Banka a hotovost → Zaúčtovat zákonné platby při
importu**: řádky rozpoznané pravidlem s volbou *Zaúčtovat automaticky* se
zaúčtují hned při importu. Výchozí stav vypnuto. Pravidla, která platbu poznají
jen podle názvu nebo obecného slova, se sama nezaúčtují nikdy.

Druhy a pravidla jsou v **Účetnictví → Konfigurace → Zákonné platby**.
Pravidla dodaná modulem země jsou zákonná data a aktualizace je přepíše:
místo jejich úprav přidejte vlastní pravidla.

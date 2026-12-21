---
title: CZ statutární číselníky a údaje podávajícího
summary: Finanční úřady a údaje o podávajícím, které potřebuje každé české elektronické podání (EPO), a příznak opravy u nedobytné pohledávky na fakturách.
verified: 19.0.1.6.0
---

## K čemu slouží {#purpose}

Každé české podání přes daňový portál EPO — přiznání k DPH (DPHDP3),
kontrolní hlášení, souhrnné hlášení, přiznání k dani z příjmů právnických
osob (DPPO) — nese stejnou hlavičku: kterému finančnímu úřadu je určeno,
kdo je daňový subjekt, kdo podání podepisuje a kdo ho sestavil. Modul tyto
údaje zadává jednou pro všechny tyto formuláře:

- **české finanční úřady** a jejich kódy;
- **údaje o podávajícím** na společnosti: oprávněná osoba, kdo podání
  sestavil a zástupce, například daňový poradce;
- **kontrolu před exportem**, zda lze finanční úřad společnosti podat,
  kterou předem ukazuje panel připravenosti každého formuláře;
- **příznak opravy u nedobytné pohledávky** na fakturách a dobropisech,
  který čte přiznání k DPH i kontrolní hlášení.

Spolu s ním se nainstaluje modul `partner_nace`, ze kterého přiznání k DPH
a DPPO berou převažující činnost společnosti (kód CZ-NACE).

Samotné číselníky (*Finanční úřady*, *Typy osob / subjektů*) zavádí
[module:l10n_cssk_core](module:l10n_cssk_core); tento modul plní finanční
úřady českými daty, aby se nic z nich nenačetlo do slovenské databáze. Typy
daňových subjektů *Fyzická osoba* a *Právnická osoba* jsou přímo součástí
[module:l10n_cssk_core](module:l10n_cssk_core), protože i slovenská databáze
má české zákazníky.

## Právní rámec {#legal}

- **Oprava u nedobytné pohledávky.** Věřitel je oprávněn opravit základ
  daně v případě nedobytné pohledávky za podmínek
  [§ 46 a násl. zákona o DPH](law:cz/2004/235) (mimo jiné při vymáhání v
  exekučním nebo insolvenčním řízení). Dlužník, který je plátcem, je pak
  povinen snížit uplatněný odpočet daně —
  [§ 74b zákona o DPH](law:cz/2004/235). Ani jedno není běžný opravný daňový
  doklad: přiznání k DPH je vykazuje také na samostatných řádcích a kontrolní
  hlášení je uvádí bez ohledu na částku, a proto to musí být na dokladu
  vyznačeno.

## Nastavení {#setup}

**Společnost.** *Nastavení → Uživatelé a společnosti → Společnosti*, otevřete
společnost:

| Pole | Co zadat |
|---|---|
| Finanční úřad (*Tax Authority*) | **Krajský** finanční úřad, kterému společnost podává, např. *Finanční úřad pro Jihomoravský kraj*. Jeho kód se podává jako `c_ufo`. |
| Finanční Úřad (CZ) | Pole samotného Odoo: **územní pracoviště**. Jeho kód se podává jako `c_pracufo`. Nepovinné. |
| Typ subjektu | *Právnická osoba* nebo *Fyzická osoba*. Určuje, zda se podává za právnickou osobu (`typ_ds` P), nebo za fyzickou osobu (F). Nevyplněné pole se bere jako právnická osoba. |
| NACE (main activity) | Na kontaktu společnosti. Podává se jako kód převažující činnosti v podobě, kterou očekává číselník Činnosti EPO: šest číslic, kód CZ-NACE doplněný zprava nulami (62.10.1 se podá jako 621010). |

Obě pole pro finanční úřad se v češtině jmenují *Finanční úřad* a snadno se
zamění: první je krajský úřad, druhé územní pracoviště. Výchozí finanční úřad
lze nastavit i v *Účetnictví → Konfigurace → Nastavení*, blok *Česká /
slovenská lokalizace*, pole *Výchozí správce daně*.

**Karta *EPO podání*** ve formuláři společnosti, jen u českých společností:

| Skupina | Pole | Kdy |
|---|---|---|
| Fyzická osoba | Titul, Jméno, Příjmení | společnost je fyzická osoba |
| Oprávněná osoba | jméno, příjmení, vztah k právnické osobě (např. *jednatel*) | společnost je právnická osoba |
| Sestavil | jméno, příjmení, telefon | kdo podání sestavil |
| Zástupce | Zástupce, Typ zástupce, Evidenční číslo zástupce, Datum narození zástupce | za společnost podává někdo jiný |

Adresa, telefon a e-mail v podání se berou z kontaktních údajů společnosti.
Ulice se rozdělí na název ulice, číslo popisné a číslo orientační (z
`Diabasová 1141/11`); ulice, která nekončí číslem, se podá celá a bez čísla
domu.

U **zástupce** vyberte kontakt a *Typ zástupce* (jakmile je zástupce
vyplněn, je povinný) z číselníku EPO — například *4b – daňový poradce nebo
advokát (fyzická osoba)* nebo *4c – právnická osoba vykonávající daňové
poradenství*. Kontakt typu společnost se podá jako právnická osoba s názvem
a IČO; osoba se podá jako fyzická osoba — jméno se rozdělí podle poslední
mezery na jméno a příjmení — a potřebuje buď *Evidenční číslo zástupce* (u
daňového poradce číslo osvědčení Komory daňových poradců), nebo datum
narození.

**Finanční úřady.** *Účetnictví → Konfigurace → CZ/SK lokalizace → Finanční
úřady* obsahuje 14 krajských finančních úřadů a Specializovaný finanční úřad
s adresami a u každého krajského úřadu jeho územní pracoviště. Kódy se
přebírají z oficiálního seznamu finančních úřadů v Odoo, takže nový úřad se
objeví, jakmile Odoo tento seznam aktualizuje. Instalace i aktualizace
modulu doplní chybějící úřady a nikdy nepřepíše ty, které jste upravili.

## Před exportem: kontrola finančního úřadu {#export-check}

Při exportu českého podání se nejprve zkontroluje finanční úřad společnosti
a export se zastaví s vysvětlením, pokud:

- společnost nemá finanční úřad vyplněný;
- finanční úřad není český;
- úřad nemá *Kód podání*;
- kód má víc než tři číslice — typicky proto, že bylo místo krajského úřadu
  vybráno územní pracoviště; hláška pak jmenuje krajský úřad, který je
  třeba vybrat.

Kontrola platí pro společnosti s daňovou zemí Česká republika a netýká se
přiznání OSS ani účetní závěrky, které finanční úřad nenesou.

Tytéž kontroly se ukazují už před exportem, na panelu připravenosti v horní
části každého formuláře (viz [co společnosti ještě chybí](module:l10n_cssk_core#readiness)),
označené *Blocks export* a s odkazem na společnost nebo úřad, které je třeba
opravit. U přiznání k DPH, kontrolního hlášení a souhrnného hlášení se panel
navíc ptá, kdo podává — jako upozornění, která export nikdy nezastaví:

- **Typ subjektu** společnosti, není-li vyplněn (prázdný se podává jako
  právnická osoba);
- u fyzické osoby **Jméno** a **Příjmení** na stránce *EPO podání*;
- u právnické osoby **Oprávněná osoba** (jméno a příjmení).

## Oprava u nedobytné pohledávky na dokladech {#bad-debt}

Na faktuře, přijaté faktuře nebo dobropisu české společnosti, karta *Další
informace*, pole **Oprava u nedobytné pohledávky** označuje opravu daně u
nedobytné pohledávky:

| Hodnota | Použití |
|---|---|
| Oprava u nedobytné pohledávky (§ 46 / § 74b) | oprava věřitele (§ 46 a násl.) nebo dlužníka (§ 74b) |
| Drobná pohledávka (§ 46 odst. 1 písm. i)) / pohledávka po splatnosti (§ 74b odst. 3 a 4) | drobná pohledávka, nebo neuhrazená faktura po splatnosti u dlužníka. S modulem [module:l10n_cz_vat_return](module:l10n_cz_vat_return) ji volit nemusíte: určí se z důvodu opravy na dobropisu a z dokladu podle § 74b |
| Oprava věřitele, který přestal být plátcem (§ 46fa) | oprava věřitele po zrušení registrace; jen na vydaných dokladech |
| Oprava osoby, která přestala být plátcem (§ 42a / § 74a) | běžná oprava základu daně nebo odpočtu po zrušení registrace. Nejde o nedobytnou pohledávku: na ř. 33 / 34 se neuvádí |
| Oprava podle § 44 ve znění do 31. 3. 2019 | postup podle dřívějšího § 44, jen pro plnění uskutečněná do 31. 3. 2019 |

Na dokladu ponechte běžné daně; na správné řádky ho přesune právě tento
příznak. S modulem [module:l10n_cz_vat_return](module:l10n_cz_vat_return)
zůstane doklad na svých běžných řádcích přiznání k DPH a jeho daň se uvede
také na ř. 33 (věřitel) nebo ř. 34 (dlužník) a s modulem [module:l10n_cz_kh](module:l10n_cz_kh) se doklad uvede v
oddílu A.4 nebo B.2 kontrolního hlášení bez ohledu na částku. Jednotlivé
druhy kontrolní hlášení rozlišuje jen za období od ledna 2027
([podrobnosti](module:l10n_cz_kh#corrections)).

Pole lze měnit jen u dokladu ve stavu návrh a změny se zapisují do
chatteru. Hodnotu podle dřívějšího § 44 Odoo odmítne, pokud je opravovaný
doklad (ten, který dobropis opravuje) z doby po 31. 3. 2019, a příznak
odmítne úplně u společnosti, která české DPH nepodává.

## Tisk podání {#epo-print}

České přiznání k DPH, kontrolní hlášení a souhrnné hlášení mají v nabídce
**Tisk → … (PDF)**: čitelný opis podání **načtený z podaného XML**
(*Filed XML*), nikoli z řádků, které Odoo počítá teď a které po vrácení do
konceptu nebo přepočtu nemusí odpovídat tomu, co odešlo na finanční úřad.
První strana uvádí název souboru a jeho **SHA-256**, takže papír lze spárovat
se souborem uloženým na portálu. Následují oddíly XML (Údaje o podání, Daňový
subjekt, oddíly formuláře): opakované řádky jako tabulka, ostatní jako seznam
popsaných hodnot. Atribut bez popisku se vytiskne pod svým názvem z EPO, takže
z papíru nic nevypadne.

Dokud podání není označeno jako podané, tiskne se poslední exportované XML
s pruhem **Neodesláno**. Bez exportu není co tisknout a akce to oznámí.
Položka se nabízí jen u záznamů českých společností.

## Omezení {#limitations}

- Adresy finančních úřadů jsou jen pro pohodlí a automaticky se
  neaktualizují; pokud je tisknete, ověřte je.
- Jméno zástupce, který je fyzickou osobou, se dělí podle poslední mezery,
  takže dvojité příjmení v podání zkontrolujte.
- Číslo domu se oddělí jen z ulice, která končí číslem.
- Typ plátce v přiznání k DPH je vždy *plátce* (P), pokud jiný stav
  nezaznamená modul [module:l10n_cz_vat_status](module:l10n_cz_vat_status).
- Příznak opravy u nedobytné pohledávky nekontroluje samotné podmínky § 46
  (lhůty, řízení); jen zaznamenává, podle jakého postupu se doklad řídí.

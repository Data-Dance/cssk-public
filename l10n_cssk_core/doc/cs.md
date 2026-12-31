---
title: CZ/SK lokalizace — společné jádro
summary: Společný základ českých a slovenských zákonných modulů — nastavení, finanční úřady, kontrola IČO, období DPH dokladu, životní cyklus podání a porovnání podaného s vypočteným.
verified: 19.0.1.33.1
---

## K čemu slouží {#purpose}

Na tomto modulu staví každý český a slovenský zákonný modul lokalizace —
přiznání k DPH, kontrolní hlášení, souhrnné hlášení, účetní závěrka, přiznání
k dani z příjmů. Záměrně ho instalujete jen zřídka: nainstaluje se s prvním z
nich nebo s kompletními sadami
[module:l10n_cz_datadance](module:l10n_cz_datadance) a
[module:l10n_sk_datadance](module:l10n_sk_datadance).

Přímo přináší:

- jeden **blok nastavení** pro celou lokalizaci;
- seznam **finančních úřadů** a **typů subjektů**, které podání používají;
- **kontrolu IČO** u českých a slovenských kontaktů;
- **DUZP** v seznamech faktur a datum **Deklarované období DPH** na dokladech,
  volitelně s přeúčtováním DPH;
- **výskyt ve výkazech** u zaúčtovaného dokladu;
- **společný životní cyklus zákonných podání** — výpočet, export, označení
  jako podané, dodatečné podání — s **panelem připravenosti**, který říká, co
  společnosti ještě chybí k exportu každého formuláře, a obrazovky **Podané vs
  vypočtené**;
- **mapování účtů do výkazů** pro účtové rozvrhy, které nepoužívají čísla účtů
  ze směrné účtové osnovy.

Závisí jen na modulech `account` a `mail`, takže funguje v Community i
Enterprise.

## Nastavení {#setup}

*Účetnictví → Konfigurace → Nastavení*, blok **Česká / slovenská
lokalizace**:

| Nastavení | Co dělá |
|---|---|
| Rozšířené účetní menu (Community) | Nainstaluje modul OCA `account_usability` s nabídkami, které má Enterprise (hlavní kniha, deníky, saldokonto po splatnosti…). Jen v Community. |
| Finanční výkazy (Community) | Nainstaluje modul OCA `account_financial_report`: hlavní kniha, obratová předvaha, kniha partnerů, saldokonto po splatnosti, deník. Jen v Community. |
| Výchozí správce daně | Finanční úřad, kterému jsou podání adresována. Nabízejí se jen úřady země daňové příslušnosti společnosti. |
| DPH přiznaná v pozdějším období | Účet pro přeúčtování DPH — viz [Přeúčtování DPH](#vat-deferral). Prázdné = vypnuto. |
| Období DPH přijatých dokladů | Datum, podle kterého se přijatá faktura, opravný doklad nebo příjmový doklad zařadí do období DPH: *datum zaúčtování* (výchozí) nebo *DUZP* — viz [Deklarované období DPH](#vat-period-declared). |
| Datum zaúčtování podle DUZP | Jen pro slovenské společnosti: vydanou fakturu vystavenou po dodání zaúčtuje do období dodání — viz [Datum zaúčtování](#accounting-date). |
| Zákonná stopa u návrhů | Zobrazí tlačítko *Zákonná stopa* i u návrhu, jako náhled — viz [Výskyt ve výkazech](#footprint). Výchozí stav zapnuto. |
| Připravenost k podání | Jen pro čtení: co společnosti ještě chybí pro každý nainstalovaný zákonný formulář — viz [Připravenost k podání](#readiness). |
| Deníky závěrky roku | Deníky se zápisy uzavření a otevření účetního roku. Jejich doklady se nezapočítávají do účetní závěrky, daňového přiznání k dani z příjmů ani do finančních výkazů, aby uzavření roku nevynulovalo rozvahu a výsledovku. Prázdné, pokud se rok v této databázi neuzavírá. |

Kompletní sady přidávají do tohoto bloku vlastní přepínače, jeden pro každý
volitelný modul.

**Formát data ve slovenštině.** Modul nastaví slovenštině zápis data
dd.mm.rrrr (31.12.2026), jak ho používají slovenské doklady; Odoo ho dodává
jako 31/12/2026. Čeština už dd.mm.rrrr používá.

## Vaše společnost {#company}

Ve formuláři společnosti (*Nastavení → Společnosti*) za polem *Země*:

- **Finanční úřad** — totéž pole jako *Výchozí správce daně* výše.
- **Typ subjektu** — právnická nebo fyzická osoba, ze seznamu
  [typů subjektů](#registries) země společnosti; podle něj se liší některé
  formuláře.

Zápis v obchodním rejstříku (*zapsaná v obchodním rejstříku vedeném…*) patří
do pole Odoo **Zápis v obchodním rejstříku** (*Trade Registry*) u společnosti, které
česká a slovenská lokalizace tiskne na fakturu. Tento modul měl dříve
samostatné pole *Registrační údaje*, které netiskl žádný doklad; z formuláře
zmizelo a při aktualizaci se jeho hodnota zkopíruje do pole *Zápis v
obchodním rejstříku*, pokud bylo prázdné.

## Kontakty a IČO {#partners}

U kontaktů se zemí Česko nebo Slovensko:

- **IČO** se zobrazuje vedle pole DIČ bez ohledu na to, lokalizace Odoo které
  země je nainstalovaná: český odběratel ve slovenské databázi ho tam má také.
  Zobrazuje se i u fyzických osob (Odoo ho jinak ukazuje jen u společností),
  protože živnostník, který nakoupí přes e-shop, vznikne jako osoba a IČO má,
  a u kontaktní osoby společnosti jen pro čtení, protože tam jde o číslo
  samotné společnosti. Kopie, kterou Odoo drží v *Prodej a nákup → Různé*, je
  u těchto partnerů skrytá.
- IČO se **kontroluje při uložení**: musí mít 6 až 8 číslic a platnou
  kontrolní číslici (vážený součet modulo 11, stejný v obou zemích). Chybná
  hodnota se odmítne se zprávou, která jmenuje společnost — název firmy, DIČ
  ani `Test` už do pole zapsat nelze.
- Platné IČO se uloží **doplněné nulami na osm číslic**: z `580007` bude
  `00580007`.
- Před polem DIČ je **Typ subjektu** pro zařazení partnera v zákonných
  výkazech. Nabízí jen typy země partnera a u partnerů jiných zemí je skrytý.

U slovenského kontaktu musí být v poli pro **IČ DPH** číslo s předponou `SK`.
Deset číslic bez ní je slovenské DIČ a při uložení se **odmítne**. Odoo by
jinak předponu `SK` doplnilo samo a z DIČ firmy, která není registrovaná
k DPH, by udělalo IČ DPH, které firma nemá. U takové firmy nechte pole prázdné.

Kontakty jiných zemí se nekontrolují: německé `HRB 12345` se přijme tak, jak
je.

## Partneři, kteří nejsou plátci DPH {#non-payer}

Fiskální pozici lze označit jako **Partner není plátce DPH**. Při
automatickém určení se pak použije jen pro kontakt **bez** DIČ; Odoo umí DIČ
vyžadovat („Vyžadováno DIČ“), ale ne vyžadovat jeho nepřítomnost, takže bez
toho by pozice pro neplátce buď vzala každého plátce, nebo by se na ni nikdy
nedošlo. Může tedy mít stejnou zemi jako tuzemská pozice a stát před ní.
Rozhoduje samotné pole DIČ, ne odpověď VIES: plátce, jehož ověření ve VIES
selhalo, zůstává plátcem.
[module:l10n_sk_vat_return](module:l10n_sk_vat_return) přináší takovou pozici
pro Slovensko a guardrails i AI vytěžování faktur toto označení čtou. Český
neplátce má často DIČ v poli DIČ, proto se v Česku pozice přiřazuje na
kontaktu ručně.

## Finanční úřady a typy subjektů {#registries}

*Účetnictví → Konfigurace → CZ/SK lokalizace*:

- **Finanční úřady** — úřady, kterým se podání adresují, každý se stálým
  kódem, kódem zapisovaným do XML (*Kód podání*) a u územního pracoviště i s
  nadřízeným finančním úřadem. Úřady nahrávají české a slovenské zákonné
  moduly; vy obvykle jen jeden vyberete. Zobrazují se úřady zemí daňové
  příslušnosti společností právě **zvolených** v přepínači společností: kdo
  pracuje zároveň v české i slovenské společnosti, vidí obojí.
- **Typy osob / subjektů** — právnická a fyzická osoba pro každou z obou zemí
  (kódy SK-PO, SK-FO, CZ-PO, CZ-FO), instalované s tímto modulem, takže
  existují bez ohledu na to, zákonný modul které země je nainstalován.
- **Mapování účtů do výkazů** — viz [níže](#account-mapping). Vidí ho
  správci účetnictví.

## Období DPH dokladu {#vat-period}

### DUZP

Seznamy vydaných a přijatých faktur mají sloupec **DUZP** (volitelný, ve
výchozím stavu zobrazený) a ve vyhledávání filtr i seskupení podle něj. Datum
uskutečnění zdanitelného plnění určuje období DPH u prodeje.

Na **slovenské vydané faktuře nebo dobropisu** může datum zůstat prázdné,
pokud se plnění uskutečnilo v den vystavení faktury; zákon ho vyžaduje jen
tehdy, když se tyto dny liší. V prázdném poli je šedě *Datum faktury* a při
potvrzení dokladu se toto datum doplní. Datum, které jste zadali, se nikdy
nezmění. Prázdné zůstává pole na přijatých fakturách a na dokladu, jehož datum
zaúčtování je v jiném měsíci než datum faktury (například proto, že je měsíc
uzamčen), aby potvrzení nikdy nepřesunulo DPH do uzavřeného období. Českých
dokladů se to netýká: tam Odoo při vytvoření doplní dnešní datum, které na
faktuře zadané zpětně opravte.

### Datum zaúčtování u slovenského prodeje {#accounting-date}

Hlavní kniha, výsledovka a ostatní účetní sestavy se řídí **datem
zaúčtování**, které Odoo přebírá z data vystavení faktury. Ve slovenské
společnosti se **vydaná faktura nebo dobropis**, jejichž *DUZP* je dřívější než
datum vystavení, zaúčtuje k DUZP, takže výnos, pohledávka i DPH patří do
stejného období. Koncept ukáže výsledné *Datum zaúčtování* ještě před
potvrzením; chcete-li ho změnit, změňte DUZP. Splatnost se nadále počítá od
data vystavení. U českých společností to Odoo dělá samo, bez tohoto nastavení.

- **Číslo se řídí datem zaúčtování.** Faktura vystavená v lednu za prosinec
  dostane číslo starého roku.
- **Uzamčené období má přednost.** Doklad se pak zaúčtuje do prvního otevřeného
  období, přiznání k DPH ho však vykáže podle DUZP.
- **Dodání po datu vystavení** nic nemění: doklad se zaúčtuje k datu vystavení.
  Výnosy pozdějšího období řeší časové rozlišení.
- **Pravidlo sleduje datum, ne obsah.** Není-li DUZP obdobím, do kterého služba
  patří, například u ročního předplatného, použijte časové rozlišení jako
  dosud.

Přepínač **Datum zaúčtování podle DUZP** je pro novou společnost zapnutý a pro
společnost, která při zavedení funkce už měla zaúčtované vydané faktury,
vypnutý. Při přechodu již vedeného účetnictví ho zapněte a do pole **Pro plnění
uskutečněná od** zadejte první den účetního období. Zaúčtované doklady si své
datum zaúčtování ponechají. Koncept vytvořený před změnou převezme nové
pravidlo, když se změní jedno z jeho dvou dat.

### Deklarované období DPH {#vat-period-declared}

Na fakturách, opravných daňových dokladech a přijatých fakturách je za datem
splatnosti pole **Deklarované období DPH**: období, ve kterém se DPH vykáže,
liší-li se od obvyklého. V běžném případě ho nechte prázdné.

Zákonné výkazy zařadí doklad do období takto:

| Doklad | Období |
|---|---|
| Vydaná faktura, opravný daňový doklad odběrateli | *Deklarované období DPH*, je-li vyplněno; jinak DUZP; jinak datum zaúčtování |
| Přijatá faktura, opravný doklad od dodavatele, jiný účetní doklad | *Deklarované období DPH*, je-li vyplněno; jinak datum zaúčtování |

Vyplňte ho u přijaté faktury, z níž uplatňujete odpočet později, než je
zaúčtována, u opravy přiznávané v pozdějším období nebo u dokladu zadaného
opožděně. Právní základ je v části [Právní rámec](#legal).

**Brzy zamykané účetnictví.** Zamykáte-li období dříve, než přijdou všechny
jeho faktury, opožděná faktura se zaúčtuje do otevřeného období, ale odpočet
patří do přiznání za zamčené období. Nastavte **Období DPH přijatých dokladů**
na *DUZP* a druhý řádek tabulky se změní:

| Doklad | Období |
|---|---|
| Přijatá faktura, opravný doklad od dodavatele, příjmový doklad | *Deklarované období DPH*, je-li vyplněno; jinak DUZP; jinak datum zaúčtování |

*DUZP* na přijaté faktuře pak určuje období DPH v daňovém přiznání
i v kontrolním hlášení a *Datum dodání*, je-li vyplněno, je datum plnění
uvedené v kontrolním hlášení a datum, podle kterého se určí sazba daně. Daňový
doklad k přijaté platbě si pro obojí ponechává DUZP (den zaplacení zálohy).
Vydaných dokladů se nastavení netýká. Přeúčtování DPH níže se nadále řídí jen
polem *Deklarované období DPH*.

### Přeúčtování DPH {#vat-deferral}

Připadne-li *Deklarované období DPH* na pozdější měsíc než datum zaúčtování,
přiznání vykáže daň později, ale účet 343 ji nese v měsíci zaúčtování a s
přiznáním nesouhlasí. Vyberete-li v nastavení *DPH přiznaná v pozdějším
období* účet, vzniknou při zaúčtování takového dokladu i dva účetní doklady v
prvním deníku ostatních účetních operací:

1. k datu zaúčtování se daň převede z účtu DPH na zvolený účet;
2. k deklarovanému datu se vrátí zpět. Je-li to datum ještě v budoucnosti,
   doklad se zaúčtuje automaticky, jakmile nastane.

Převádějí se jen daňové řádky, které vstupují do uzávěrky DPH. Doklady nenesou
daně ani daňové štítky, takže je žádné přiznání nečte. Původní doklad zobrazí
**VAT deferral: *n* entries** s odkazem na ně; každý z nich ukazuje původní
doklad v poli *VAT Deferral Of*. Vrácení dokladu do konceptu, jeho zrušení
nebo změna deklarovaného data tyto doklady zruší (a podle potřeby vytvoří
nové).

## Právní rámec {#legal}

*Deklarované období DPH* existuje proto, že odpočet daně lze uplatnit později
než plnění:

- **Česko** — plátce je oprávněn uplatnit nárok na odpočet nejdříve za
  zdaňovací období, ve kterém jsou splněny podmínky (zejména má daňový doklad),
  a nelze ho uplatnit po uplynutí druhého kalendářního roku následujícího po
  roce, ve kterém nárok vznikl —
  [§ 73 odst. 2 a 3 zákona o DPH č. 235/2004 Sb.](law:cz/2004/235).
- **Slovensko** — odpočet se provede nejdříve v období vzniku práva a
  nejpozději v posledním období téhož kalendářního roku, má-li plátce fakturu
  do lhůty pro podání přiznání; jinak v období, kdy fakturu obdrží —
  [§ 51 ods. 2 slovenského zákona o DPH](law:sk/2004/222#paragraf-51.odsek-2).

*Datum zaúčtování* slovenského prodeje se řídí dnem dodání proto, že dnem
uskutečnění účetního případu je podle slovenských předpisů den splnění dodávky
([§ 2 ods. 1 opatření 740/2002 Z. z.](law:sk/2002/740)) a účetní případy se
účtují v období, s nímž časově a věcně souvisejí
([§ 3 ods. 1 slovenského zákona o účetnictví](law:sk/2002/431#paragraf-3.odsek-1)).

Modul zaznamená období, které zvolíte. Zda dodržíte tyto lhůty, nekontroluje.

## Výskyt ve výkazech {#footprint}

Zaúčtovaná faktura nebo účetní doklad má tlačítko **Výskyt ve výkazech**
(jen pro účetní). Zobrazí řádky zákonných výkazů, do kterých doklad vstupuje —
výkaz, kód řádku a popis — a pokud už podání za období existuje, i podání s
odkazem na ně. Prázdné podání znamená, že výkaz za období ještě nebyl
vytvořen; řádky ukazují, kam by doklad vstoupil. Které výkazy se zobrazí,
závisí na nainstalovaných modulech.

Tlačítko má i návrh, pokud v Nastavení není vypnuto *Zákonná stopa u návrhů*. Seznam je pak **náhled**: řádky, do kterých by doklad vstoupil, kdyby se potvrdil v této podobě. Přiznání se pro něj nehledá, protože každé přiznání čte jen zaúčtované doklady; ve sloupci *Podání* zůstane jen podání, které doklad už uvádí, například hlášení Intrastat podané před vrácením dokladu do návrhu. Řádky se mohou změnit úpravou dokladu i při *Potvrzení*, které může přesunout účetní datum do jiného období (například ze zamčeného). Zrušený doklad tlačítko nemá.

## Zákonná podání: společný životní cyklus {#filings}

Přiznání k DPH, kontrolní hlášení, souhrnné hlášení a další formuláře jsou
samostatné moduly, ale mají jeden společný životní cyklus:

| Krok | Tlačítko | Co se stane |
|---|---|---|
| Koncept → Náhled | *Vypočítat* | řádky se vypočtou z účetnictví |
| Náhled → Exportováno | *Exportovat XML* | proběhnou kontroly obsahu, vytvoří se XML, ověří se proti oficiálnímu schématu a přiloží se. Chyba v kontrole export zastaví; **upozornění** ne, ale zobrazí se v oznámení, zapíše se do chatu a zůstane v poli *Upozornění exportu* do dalšího exportu — přečtěte si je před podáním |
| Exportováno → Podáno | *Označit jako podané* | exportované XML se zmrazí jako **podaná kopie** (*Podané XML*), zaznamená se datum a podání se uzamkne: nelze ho už přepočítat, znovu exportovat ani smazat |
| | *Podat* | otevře záznam o doručení pro potvrzení od úřadu — viz [module:l10n_cssk_submission_base](module:l10n_cssk_submission_base) |
| Podáno → Koncept | *Vrátit do konceptu* | jen správci účetnictví; podaná kopie zůstane zachována |
| | *Dodatečný / opravný* | u podaného výkazu: vytvoří koncept dodatečného podání propojený s původním |

Každé XML, které bylo kdy označeno jako podané, zůstává v poli **Historie
podání**, takže i po vrácení, přepočtu a novém podání je původně podaná kopie
k dispozici. Číslo podání z portálu zapište do pole **Reference podání**.

**Období.** Přiznání k DPH, kontrolní hlášení a souhrnné hlášení se podávají
za kalendářní měsíc nebo kalendářní čtvrtletí a vybírají ho stejně: *Typ
období*, potom *Období* — jedno pole, které ukazuje „říjen 2026“ nebo
„Q4 2026“ a nabízí měsíce nebo čtvrtletí roku se šipkami pro změnu roku. Nové
podání se otevře na posledním uzavřeném období a podle něj se vybere verze
formuláře platná pro období a s ní řádný druh podání. Slovenská hlášení
o sražené dani a o dani z finančních transakcí, která jsou měsíční, vybírají
měsíc ve stejném poli. Podání, jehož období není celý kalendářní měsíc nebo
čtvrtletí, nebo jehož verze pro ně neplatí, se uloží (koncept nebo
historické podání tak, jak bylo podáno), ale jeho XML se neexportuje.

**Lhůty pro podání.** Pokud formulář počítá lhůtu pro podání (například
přiznání k DPH), lhůta, která připadne na sobotu, neděli nebo svátek země, se
posune na nejbližší pracovní den:
[§ 27 ods. 4 daňového poriadku č. 563/2009 Z. z.](law:sk/2009/563#paragraf-27.odsek-4)
a [§ 33 odst. 4 daňového řádu č. 280/2009 Sb.](law:cz/2009/280). Významný den
(*pamätný deň*) je pracovní den. Výjimkou je přiznání OSS: jeho lhůtu určuje
právo EU a neposouvá se.

**Historická podání.** Podání převzaté z předchozího systému je ve stavu
*Historické podání*: zaznamenává, co bylo skutečně podáno, a nelze ho
vypočítat, exportovat ani podat. Lze k němu vytvořit dodatečné podání a lze ho
porovnat s tím, co za stejné období vypočte Odoo (*Porovnat s vypočteným*, viz
níže).

## Připravenost k podání {#readiness}

Přiznání k DPH, kontrolní hlášení, souhrnné hlášení, přiznání OSS, přiznání k
dani z příjmů, účetní závěrka a několik formulářů zemských modulů ukazují
nahoře na formuláři žlutý panel, když společnost ještě není připravena
formulář podat: *Co ještě společnosti chybí pro tento formulář*, jeden řádek
na položku, každý s odkazem, který otevře záznam k opravě (společnost, daň).

| Označení | Význam |
|---|---|
| **Brání exportu** | Kontrola, kterou vynucuje export. Dokud trvá, *Exportovat XML* odmítne se stejným textem — například DIČ společnosti nebo finanční úřad, který vyžaduje zemský modul. |
| **Zkontrolovat** | Jen upozornění; export nikdy nezastaví. |

Upozornění, která přidává tento modul: země daňové příslušnosti společnosti
není Česko ani Slovensko; formulář, který identifikuje společnost podle IČO,
nenajde platné IČO; formulář, který se liší pro právnickou a fyzickou osobu,
nenajde u společnosti *Typ subjektu*; přiznání k DPH nebo kontrolní hlášení
je měsíční, ačkoli předchozí přiznání k DPH společnosti bylo čtvrtletní, nebo
naopak. Každý formulář přidává daně použité v jeho období, které neumí
přečíst; které, říká jeho vlastní stránka. Je-li nainstalován
[module:l10n_cssk_guardrails](module:l10n_cssk_guardrails), přiznání k DPH,
kontrolní hlášení a souhrnné hlášení uvádějí jako upozornění i to, co v jejich
období našly zákonné kontroly.

Panel se týká kmenových údajů společnosti a nastavení daní, které použila.
Kontroly samotných řádků výkazu (chybějící DIČ odběratele, kontrolní pravidla
formuláře) probíhají jako dosud při exportu. Historické podání panel nemá.

*Účetnictví → Konfigurace → Nastavení*, blok **Česká / slovenská
lokalizace**, **Připravenost k podání** ukazuje totéž pro všechny
nainstalované formuláře najednou: jeden řádek na formulář, buď *v kmenových
údajích nic nechybí*, nebo počet položek, který se rozbalí na položky s
odkazy. Období se tam nevybírá, takže kontroly daní čtou doklady posledních
dvanácti měsíců.

## Podané vs vypočtené {#comparisons}

*Účetnictví → Výkazy → Zákonné výkazy → Podané vs vypočtené*:

- **Porovnání** — jeden řádek za každé podání a způsob porovnání, s počtem
  shodných řádků, zjištění, řádků k posouzení a se součty.
- **Řádky k posouzení** — jednotlivé řádky všech porovnání, filtrované na ty,
  které čekají na odpověď.

Porovnání vznikne tlačítkem na podání. *Porovnat s vypočteným* u historického
podání ho postaví vedle toho, co Odoo vypočte za stejné období; slovenská sada
přidává porovnání podání s jiným podáním a s účtem 343. Pole **Porovnáno
vůči** říká, co je v pravém sloupci:

| Porovnáno vůči | Pravý sloupec |
|---|---|
| Podání, přepočítané | co Odoo vypočte za období podání |
| Účetnictví | zůstatek na účtech, např. 343 |
| Jiné podání | jiné podání za stejné období |

Každý řádek má **výsledek**:

| Výsledek | Význam |
|---|---|
| Shoduje se | stejná částka na obou stranách |
| Částka se liší | stejný řádek, jiná částka |
| Stejná částka, jiný řádek | obě strany mají stejnou částku na různých řádcích (zobrazeno jako propojená dvojice) |
| Má to jen podání / Počítáme to jen my | řádek je jen na jedné straně |
| Slovníky nejsou namapovány | strany používají kódy řádků, které nelze spárovat |
| Rozdíl je očekávaný | strukturální rozdíl, např. kontrolní hlášení obsahuje méně než přiznání |
| Informativní, nikoli kontrola | jen pro informaci, nikdy zjištění |

Zjištění vyřídíte nastavením **stavu** řádku — *Dotázán účetní*, *Podání bylo
správné*, *Podání bylo nesprávné*, *Chyba je u nás*, *Vysvětleno, bez zásahu*
— a zápisem vyjádření účetní do **Poznámky**. Odpověď i poznámka přežijí nové
spuštění, které aktualizuje jen částky. Řádek, který už není na žádné straně,
se nesmaže, ale označí jako *Již se neporovnává*.

Stav porovnání se odvíjí od jeho řádků — *Vše se shoduje*, *K posouzení*,
*Řeší se*, *Každý rozdíl zodpovězen* — a ručně ho nastavit nelze. Když
porovnání celé projdete, klikněte na **Schválit**; *Odvolat schválení* ho
zruší. Nové spuštění schválení nezruší.

## Mapování účtů do výkazů {#account-mapping}

Zákonné výkazy čtou zůstatky podle **čísla účtu** ze směrné účtové osnovy.
Rozvrh převzatý z jiného systému často používá vlastní analytické účty a takový
účet nepadne do žádného řádku výkazu.

*Účetnictví → Konfigurace → CZ/SK lokalizace → Mapování účtů do výkazů*
(správci účetnictví) vám umožní ponechat účtový rozvrh a určit, pod jakým
číslem se účet vykazuje:

| Pole | Význam |
|---|---|
| Účet | váš účet |
| Strana zůstatku | *Jakýkoli zůstatek* nebo *Jen debetní* / *Jen kreditní zůstatek* — např. bankovní účet vykázaný jako krátkodobý bankovní úvěr, jen když je přečerpaný |
| Vykazovaný kód | číslo účtu, pod kterým ho výkaz čte; čisté číslo bez mezer a operátorů |

Mapování podle strany zůstatku platí jen pro rozvahové zůstatky (ke dni); ve
výsledovce si účet ponechá vlastní číslo. Účet může mít buď jedno mapování
*Jakýkoli zůstatek*, nebo debetní a/nebo kreditní, ne obojí. Mapování platí
stejně pro náhled, XML i rozpad řádku.

## Omezení {#limitations}

- Kontrola IČO ověří, že číslo je správně utvořené, ne že existuje; ověření v
  rejstříku dělají jiné moduly.
- *Deklarované období DPH* se nekontroluje vůči zákonným lhůtám.
- Přeúčtování DPH jde do prvního deníku ostatních účetních operací
  společnosti; deník nelze vybrat. Společnost bez něj dostane při zaúčtování
  chybu.
- Panel připravenosti říká, co chybí kmenovým údajům a daním společnosti.
  Neslibuje, že export projde: kontroly řádků výkazu a ověření vůči schématu
  přijdou až při exportu.

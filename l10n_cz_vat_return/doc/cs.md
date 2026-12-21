---
title: CZ Přiznání k DPH (DPHDP3)
summary: České přiznání k DPH vypočtené z daňových štítků české účtové osnovy Odoo a exportované jako XML DPHDP3 pro EPO, pro každé období ověřené proti aktuálnímu úřednímu XSD.
verified: 19.0.1.26.0
---

## K čemu slouží {#purpose}

Česká vrstva [společného základu přiznání k DPH](module:l10n_cssk_vat_return_base).
Dodává:

- formulář **DPHDP3** (přiznání k dani z přidané hodnoty): jeho řádky
  napojené na daňové štítky české účtové osnovy Odoo (`l10n_cz`), XML šablonu
  pro EPO (`Pisemnost / DPHDP3`) a úřední schéma;
- větu o subjektu (VetaP) z údajů společnosti pro EPO;
- opravy u nedobytných pohledávek vykazované na ř. 33 a ř. 34;
- úpravy daní české osnovy, bez kterých by několik řádků zůstalo prázdných
  nebo chybných;
- archivované sazby platné před dnešními pro import starších dokladů.

Jak přiznání založit, vypočítat, zkontrolovat, exportovat a podat, popisuje
[stránka společného základu](module:l10n_cssk_vat_return_base#usage); tato
stránka se věnuje tomu, co je české.

## Právní rámec {#legal}

- **Kdo podává.** Daňové přiznání podává plátce a identifikovaná osoba —
  [§ 101 odst. 1 zákona o DPH](law:cz/2004/235) — a plátce je podává i za
  období, v němž mu povinnost přiznat daň nevznikla
  ([§ 101 odst. 3](law:cz/2004/235)).
- **Zdaňovací období.** Kalendářní měsíc ([§ 99](law:cz/2004/235)). Plátce se
  může pro kalendářní rok rozhodnout pro kalendářní čtvrtletí, pokud jeho obrat
  v tuzemsku za bezprostředně předcházející rok nepřesáhl 15 000 000 Kč, není
  nespolehlivým plátcem ani skupinou a změnu oznámí správci daně do konce ledna
  ([§ 99a odst. 1](law:cz/2004/235)).
- **Lhůta.** Je-li zdaňovací období kratší než rok, podává se přiznání **do 25
  dnů po uplynutí zdaňovacího období** a tuto lhůtu nelze prodloužit —
  [§ 136 odst. 4 daňového řádu](law:cz/2009/280).
- **Elektronicky a ve stanovené struktuře.** Plátce je povinen podat daňové
  přiznání i dodatečné daňové přiznání elektronicky
  ([§ 101a odst. 1](law:cz/2004/235)); podání, které nebylo učiněno stanoveným
  způsobem, ve stanoveném formátu nebo struktuře, je neúčinné
  ([§ 101a odst. 4](law:cz/2004/235)).
- **Opravné a dodatečné přiznání.** Před uplynutím lhůty lze přiznání nahradit
  opravným daňovým přiznáním ([§ 138 daňového řádu](law:cz/2009/280)). Zjistí-li
  plátce po lhůtě, že daň má být vyšší než poslední známá daň, podá dodatečné
  daňové přiznání do konce měsíce následujícího po měsíci, ve kterém to
  zjistil ([§ 141 odst. 1](law:cz/2009/280)), a uvede v něm rozdíl oproti
  poslední známé dani a den jeho zjištění ([§ 141 odst. 5](law:cz/2009/280)).
- **Nedobytné pohledávky.** Opravu základu daně u nedobytné pohledávky na
  straně věřitele upravuje [§ 46 a násl. zákona o DPH](law:cz/2004/235),
  odpovídající opravu odpočtu na straně dlužníka [§ 74b](law:cz/2004/235).

## Formulář a jeho struktura {#form}

Finanční správa zveřejňuje **jediné** schéma DPHDP3, `dphdp3_epo2.xsd`, a
přepisuje ho na místě; každé přiznání — za běžné i za staré období — se podává
ve struktuře platné v okamžiku podání. Modul proto obsahuje jedinou verzi bez
konce platnosti, **DPHDP3 (aktuální struktura)**, s tímto schématem a XML s
označením `verzePis="03.01.04"` — struktura 03.01.04 ze dne 11. 8. 2026.
Protože schéma samo neříká, o kterou revizi jde, modul si kontrolní součet
souboru a verzi struktury zapisuje do `data/SCHEMA_VERSION` i s postupem
aktualizace; test selže, pokud se přiložený soubor nebo `verzePis` šablony od
tohoto záznamu odchýlí. Nabízí se pro období od **1. 1. 2016**; toto
datum je opatrná hranice zvolená modulem, ne zákonná, a pro dřívější období
verze není.

Částky se exportují v celých korunách: daň na výstupu a řádky 61, 62 a 64–66
zaokrouhlené **nahoru** na celé koruny, jak říká § 146 odst. 1 daňového řádu
(„Daň se zaokrouhluje na celé koruny nahoru“); odpočet (řádky 40–47, částky
řádků 52 a 53, řádek 60 a součet na řádku 63) **dolů**, aby ho zaokrouhlení
nikdy nezvýšilo; základ nebo
hodnota na nejbližší celou korunu, polovina nahoru; koeficienty řádků 52 a
53 nahoru na celé procento (§ 76 odst. 3 ZDPH). Datum podání v XML
(*d_poddp*) je den exportu. Přiznání za období, ve kterém je každý řádek
nulový, se označí jako přiznání, u něhož daňová povinnost nevznikla
(*trans* = N v XML); jakýkoli údaj z něj dělá A.

## Nastavení {#setup}

Kromě [nastavení společného základu](module:l10n_cssk_vat_return_base#setup)
potřebuje XML na společnosti:

| Kde | Co |
|---|---|
| *DIČ* | DIČ (zapíše se bez `CZ`). |
| *Finanční úřad* | Finanční úřad; jeho kód pro podání jde do *c_ufo*. |
| *Finanční Úřad (CZ)* | Územní pracoviště, *c_pracufo*. |
| *Typ osoby / subjektu* | Rozhoduje, zda je podatel fyzická, nebo právnická osoba. |
| záložka **EPO podání** | U právnické osoby *oprávněná osoba* (jméno a postavení), u fyzické osoby jméno a titul; *Sestavil* a případně *Zástupce*. |
| *NACE (main activity)* | Kód převažující činnosti podle CZ-NACE, *c_okec*; přiznání bez něj EPO hlásí jako závažnou chybu. |
| adresa, telefon, e-mail | Adresa podatele (ulice a číslo se rozdělí), *c_telef*, *email*. |

Typ plátce (*typ_platce*) je vždy **P** (plátce), pokud modul
[module:l10n_cz_vat_status](module:l10n_cz_vat_status) nevede jiný status.

## České přiznání {#usage}

Typy výkazu jsou **Řádné** (B), **Opravné** (O), **Dodatečné** (D) a
**Dodatečné/opravné** (E). Kód řádku je název atributu v XML (`obrat23`,
`dan23`, `odp_tuz23_nar` …) a název řádku je jeho popis z formuláře podle
přílohy č. 1 vyhlášky č. 387/2025 Sb., od nejkonkrétnější části (sloupec —
sazba — řádek), např. *Základ daně — základní sazba — Dodání zboží nebo
poskytnutí služby s místem plnění v tuzemsku*.

**Počítají se ze štítků**: řádky 1–13 (základ i daň), 20–26, 30, 31, 32, 33, 34,
základ a odpočet v plné výši na řádcích 40–44 a 47, řádek 50, 51 a 61.

**Počítají se z ostatních řádků**, jak je definuje struktura EPO, po řádcích
výše (každý sčítán v celých korunách tak, jak se exportuje, aby součty
souhlasily):

| Řádek | Vzorec |
|---|---|
| 46 | součet řádků 40–45 v každém sloupci (*v plné výši*, *krácený odpočet*) |
| 62 | řádky 1–13 (daň) − řádek 61 |
| 63 | řádek 46 *v plné výši* + řádek 52 + řádek 53 + řádek 60 |
| 64 | řádek 62 − řádek 63, je-li kladný (vlastní daň) |
| 65 | řádek 63 − řádek 62, je-li kladný (nadměrný odpočet) |
| 66 | (řádek 62 − řádek 63) minus totéž u opravovaného přiznání, jen u dodatečného přiznání |

**Přepis** na kterémkoli z nich zůstane zachován a promítne se do dalších
řádků. Řádky 64 a 65 se do XML dodatečného přiznání nezapisují, řádek 66 do
žádného jiného. Daň podle § 108 odst. 4 písm. g) a h), kterou formulář
přičítá k řádku 62, ale nemá vlastní řádek, se nemodeluje: kde vznikne,
přičtěte ji k řádku 62 přes **Přepis**.

Řádky 64 a 65 také plní záložku *Vypořádání* (částka k úhradě nebo vrácení
a převod nadměrného odpočtu).

**Ručně** — zadejte je přes **Přepis**, jinak se exportují jako 0:

| Řádek | Obsah |
|---|---|
| 40–44, 47 (*reduced_claim*) | odpočet v krácené výši |
| 45 | korekce odpočtů |
| 52, 53 | koeficienty a vypořádání odpočtu |
| 60 | úprava odpočtu daně |

**Obsahové kontroly při exportu**: řádky 64 a 65 nesmějí být záporné a
nesmějí být vyplněny oba.

**Dodatečné přiznání** (typ D a E) se vytváří tlačítkem **Amended /
corrective** na podaném přiznání a uvádí jen **rozdíly** proti němu: „V
dodatečném přiznání se uvádí pouze rozdíly od údajů, ze kterých byla
stanovena poslední známá daň“ (pokyny k přiznání). Řádky na obrazovce
ponechávají plné údaje období — od nich se liší další dodatečné přiznání — a
XML uvádí každý řádek minus týž řádek opravovaného přiznání; koeficienty
řádků 52 a 53 se uvádějí tak, jak jsou. Dodatečné/opravné přiznání (E)
vytvořené z dodatečného ho nahrazuje, takže se liší od toho, co opravovalo
ono dodatečné. Bez opravovaného přiznání export odmítne.

Nelze ho ani exportovat bez pole **Důvody
zjištěny dne** (*d_zjist*), které se zobrazí vedle typu výkazu. Je to totéž
datum jako *Den zjištění rozdílu* společného základu (jedno pole, zobrazené
jednou pod českým názvem), takže přiznání vytvořené tlačítkem ho už nese.

**Podání přes EPO.** S modulem [module:l10n_cz_epo](module:l10n_cz_epo)
nabídne **Podat** kanál EPO: přiznání lze ověřit v testovacím režimu EPO a
podat s certifikátem společnosti.

## Úpravy české osnovy {#chart-fixes}

Při instalaci a vždy, když společnost načte českou osnovu, modul upraví daně
osnovy tak, aby je přiznání umělo vykázat:

- **Odpočet daně z přenesené povinnosti (ř. 43 a 44).** `l10n_cz` označuje
  štítkem jen přiznání daně u přenesené daňové povinnosti nebo pořízení z
  jiného členského státu, takže odpočet nešel do žádného řádku. Odpočtové
  větve dostanou nové štítky *VAT 43 Base/Total* a *VAT 44 Base/Total*; sazba
  (základní/snížená) se určí podle řádku, na kterém daň přiznává.
- **Dovoz zboží (ř. 7 a 8).** Tyto daně měly jedinou daňovou větev, takže
  přijatá faktura od dodavatele mimo EU chtěla zaplatit dodavateli i českou
  DPH navíc; doplní se vyrovnávající odpočtová větev. Řádek 9 (nový dopravní
  prostředek) zůstává beze změny.
- **Opravné doklady u přenesené daňové povinnosti z EU.** Čtyři daně měly účet
  daně jen na straně faktury; strana dobropisu dostane stejný účet, takže
  opravný daňový doklad už nenechá DPH na nákladovém účtu.
- **Pořízení z jiného členského státu.** Ve fiskální pozici *Vnitrokomunitární*
  se tuzemské nákupní daně (21 % a 12 %, zboží i služby) mapují na daně
  pořízení z EU, takže přijatá faktura od dodavatele z EU daň samovyměří a
  neponechá českou sazbu. Vazby se jen přidávají; ručně nastavené mapování
  zůstane.
- **Poskytnutí služeb do jiného členského státu.** `l10n_cz` uvádí tuzemské
  prodejní daně pro zboží i jako původní daně k `0% EU S`, takže řádek se
  zbožím dostal `0% EU G` i `0% EU S` a jeho základ se přiznal dvakrát (ř. 20
  a 21, v kontrolním i souhrnném hlášení), zatímco služba s `21% S` si
  ponechala českou DPH. `0% EU S` nyní nahrazuje jen `21% S` a `12% S`.
  Zaúčtované doklady si ponechají své daně.
- **Nákupy ze třetích zemí.** Stejná chyba ve fiskální pozici
  *Mimo Společenství* mapovala jeden řádek se zbožím na tři daně a přiznala ho
  na ř. 7, 12 a 42, a službu nakoupenou mimo EU nechala s českou sazbou 21 %.
  Zboží a služby se nyní mapují odděleně.
- **Pořízení majetku (ř. 47).** `l10n_cz` nedodává žádnou daň pro *hodnotu
  pořízeného majetku*, takže ř. 47 byl vždy 0,00. Každá nákupní daň
  s odpočtem na ř. 40–44 dostane dvojče *Majetek* (`21% G Majetek`,
  `21% EU G Majetek`, …), shodné až na to, že základ vykáže i na ř. 47. Na
  řádku přijaté faktury za dlouhodobý majetek zvolte toto dvojče.

## Opravy u nedobytných pohledávek {#bad-debt}

Doklad označený polem **Oprava u nedobytné pohledávky** (přidává ho
`l10n_cz_statutory`) se vykazuje dvakrát, jak požaduje informace GFŘ ze dne
4. 12. 2019. Zůstává na svém běžném řádku, ř. 1/2 u věřitele a ř. 40/41
u dlužníka, kde snižuje daňovou povinnost. Jeho daň se navíc uvede na **ř. 33**,
je-li to prodejní doklad, nebo na **ř. 34**, je-li to nákupní doklad, vedle
případných záznamů ručně označených štítkem *VAT 33* / *VAT 34*. Řádky 62 a 63
ř. 33 a ř. 34 nesčítají. Jedinou výjimkou je oprava osoby, která přestala být
plátcem (§ 42a / § 74a): netýká se nedobytné pohledávky a zůstává jen na svém
běžném řádku.

### Důvod opravy věřitele a malá pohledávka {#par46}

Dobropis vydaný s příznakem opravy věřitele žádá **Důvod opravy (§ 46 odst.
1)**: důvod podle [§ 46 odst. 1](law:cz/2004/235), o který se oprava opírá.
Důvody a) až h) stojí na exekuci, insolvenci nebo dědictví, které účetnictví
nevidí, a jen se zaznamenají. Důvod **i), malá pohledávka**, se při zaúčtování
dobropisu ověří proti faktuře, kterou dobropis stornuje (*Storno k*), a pokud
některá podmínka splněna není, zaúčtování se odmítne s uvedením důvodů:

| Podmínka | Do 31. 12. 2026 | Od 1. 1. 2027 |
|---|---|---|
| Pohledávka (částka faktury včetně daně) | nejvýše 10 000 Kč | nejvýše 20 000 Kč |
| Po splatnosti ke dni opravy | alespoň 6 měsíců | alespoň 3 měsíce |
| Pohledávky opravené podle písm. i) vůči jednomu dlužníkovi v kalendářním roce | nejvýše 20 000 Kč | nejvýše 100 000 Kč |
| Zdaňovací období opravy | poslední v roce (§ 46 odst. 9), u opravy datované nejpozději v roce 2026 | kterékoli |
| Dvě písemné výzvy k úhradě | obě | obě |

Nový sloupec zavádí [zákon č. 180/2026 Sb.](law:cz/2026/180), část třetí,
body 3 až 7. Podle jeho § 33 odst. 2 se použije na plnění uskutečněné od
1. 1. 2025, opravované ve zdaňovacím období začínajícím 1. 1. 2027 nebo
později. Starší plnění se posuzuje podle starého sloupce, i když se opravuje
v roce 2027. Data **dvou písemných výzev** zapište na dobropis. Ostatní
podmínky písm. i), tedy že věřitel vyvinul přiměřené úsilí a že nenastal
žádný z důvodů a) až h), potvrzujete vy. Měsíční nebo čtvrtletní zdaňovací
období se bere z posledního českého přiznání společnosti. Roční limit
počítá každou opravenou fakturu jednou a v roce 2027 sčítá opravy starších
i novějších plnění dohromady, což je přísnější výklad obou limitů. Dobropis
s budoucím datem se ověří až při zaúčtování.

## Faktury po splatnosti: odpočet podle § 74b {#par74b}

Od 1. ledna 2025 musí plátce, který dodavatelskou fakturu zcela neuhradil
do **posledního dne šestého kalendářního měsíce následujícího po měsíci
splatnosti**, snížit uplatněný odpočet daně v poměru neuhrazené části, a to
za zdaňovací období, do kterého tento den náleží:
[§ 74b odst. 3](law:cz/2004/235). Po pozdější úhradě se odpočet vrací
v poměru toho, co bylo uhrazeno (odst. 4). Pravidlo se nepoužije na nárok
na odpočet vzniklý před rokem 2025 (zákon č. 461/2024 Sb., čl. II bod 17).

**Od 1. ledna 2027 je lhůta tříměsíční** (zákon č. 180/2026 Sb., část
třetí, bod 10), pro dlužníka i pro čtvrtletního plátce. Modul počítá tři
měsíce u faktury za plnění uskutečněné od 1. ledna 2027 a šest měsíců
u dřívějšího plnění, i když je splatné až v roce 2027. Toto rozhraní je náš
výklad přechodného ustanovení zákona (§ 33 odst. 1, dosavadní právní
úprava pro daňové povinnosti vzniklé před 1. lednem 2027), které § 74b
nejmenuje; dokud finanční správa nezveřejní vlastní výklad, ověřte jej se
svým daňovým poradcem.

**Příprava oprav.** *Účetnictví → Účetnictví → Oprava odpočtu daně
(§ 74b)*:

| Pole | Význam |
|---|---|
| Ke dni | Nabídnou se faktury, jimž lhůta uplynula do tohoto dne: šest měsíců po měsíci splatnosti, tři u plnění uskutečněného od 1. ledna 2027. |
| Zdaňovací období | Měsíc nebo čtvrtletí. Čtvrtletnímu plátci povinnost nevzniká u faktury zcela uhrazené do konce čtvrtletí, v němž lhůta uplynula; faktura do té doby uhrazená zčásti se opraví o to, co zůstalo neuhrazeno ke konci čtvrtletí. |
| Datum opravy | *Poslední den lhůty* datuje každou opravu dnem, který určuje zákon. Je-li toto období uzamčeno, průvodce opravy odmítne a faktury vyjmenuje: období otevřete a podejte dodatečné přiznání, nebo zvolte *Den uvedený výše* a opravy vykažte k zadanému dni. |
| Účet nákladu | Kam se zaúčtuje daň, kterou už nelze odpočíst; navrhuje se 538. |

Seznam ukazuje nalezené faktury: zaúčtované přijaté faktury společnosti
s odpočtem, s datem uskutečnění plnění od 1. ledna 2025, s uplynulou lhůtou,
k rozhodnému dni ne zcela uhrazené a dosud neopravené. Úhrada po rozhodném
dni fakturu ze seznamu neodstraní; odpočet se díky ní vrátí až následně.

**Faktury splatné ve splátkách.** Každá splátka je dluh splatný ve svůj
vlastní den, a má proto vlastní lhůtu. Taková faktura se
nabídne, jakmile uplyne lhůta její nejstarší neopravené splátky, a ke každé
splátce vznikne samostatný doklad s datem posledního dne její lhůty, na tu
část splátky, která k rozhodnému dni nebyla uhrazena, vyjádřenou podílem na
celé faktuře. Faktura na 1 210 Kč ve dvou polovinách splatných v lednu
a v březnu se opraví o 105 Kč ke konci července a o dalších 105 Kč ke konci
září. Úhrada se započítává nejprve na nejstarší splátku, tak jak ji Odoo
páruje. Doklad uvádí svou splátku na záložce *Další informace* (*Splatnost
splátky (§ 74b)*). Průvodce takové faktury vyjmenuje pod seznamem.

**Připravit opravy** vytvoří ke každé faktuře jeden koncept dokladu
(u faktury splatné ve splátkách ke každé splátce) a otevře je. Zkontrolujte je a zaúčtujte. Každý je přijatý dobropis na **nulu**:

- řádek s daní původní faktury na neuhrazenou část základu, který sníží
  ř. 40 / 41 o základ i daň;
- řádek, který základ vrací, a řádek, který daň účtuje na nákladový účet,
  takže se saldo dodavatele nemění (dluh trvá).

Doklad nese číslo dodavatelské faktury a příznak *Oprava u nedobytné
pohledávky* = P, takže je jeho daň i na **ř. 34** a v kontrolním hlášení je
řádkem oddílu **B.2** bez ohledu na částku
([Opravy u nedobytných pohledávek](#bad-debt)). Účtuje se MD nákladový účet
/ D 343.

**Vrácení odpočtu.** Na opravené faktuře po úhradě tlačítko **Vrátit
odpočet (§ 74b odst. 4)** připraví zrcadlový doklad, přijatou fakturu na
nulu s dnešním datem, na daň z toho, co bylo od opravy uhrazeno a dosud
nevráceno. Lze ho použít po každé částečné úhradě. U faktury splatné ve
splátkách drží odpočet zpět jen to, co se dosud dluží z již opravených
splátek; splátka, jejíž lhůta ještě neuplynula, nikoli. Po konci druhého
kalendářního roku následujícího po poslední úhradě je odmítnut (odst. 9).

Fakturu najdete se stavem na záložce *Další informace*: *Stav § 74b*
a doklady, které k ní vznikly.

### Po opravě věřitele: odst. 1 a 2 {#par74b-creditor}

Opraví-li dodavatel základ daně u nedobytné pohledávky
([§ 46 až § 46d](law:cz/2004/235)), musíte odpočet snížit za období, ve
kterém jste se o tom dozvěděli (odst. 1), a smíte ho znovu zvýšit, když
dodavatel opravu později změní, doplní nebo zruší ve váš prospěch (odst. 2).
Z účetnictví se nepozná, kdy to nastane, takže tyto případy žádné hledání
nenajde: vycházíte z opravného daňového dokladu dodavatele. Na zaúčtované
faktuře použijte **Oprava věřitele (§ 74b odst. 1, 2)**:

| Pole | Význam |
|---|---|
| Oprava | *Snížení odpočtu (odst. 1)* nebo *Zvýšení opraveného odpočtu (odst. 2)*. |
| Evidenční číslo opravného daňového dokladu | Číslo dokladu dodavatele. Pod ním se oprava vykáže v oddílu B.2 kontrolního hlášení. Prázdné, pokud dodavatel neměl povinnost doklad vystavit; použije se číslo faktury. |
| Den opravy věřitele | Odst. 1: den, kdy jste se o opravě dozvěděli, zpravidla den doručení dokladu; snížení nese toto datum. Odst. 2: den doručení dokladu nebo den, kdy nastaly rozhodné skutečnosti. |
| Uplatnit ke dni | Jen odst. 2: pozdější den, ke kterému zvýšený odpočet uplatníte. Nesmí předcházet opravě dodavatele ani být po konci druhého kalendářního roku, který po ní následuje (odst. 8). |
| Daň podle opravy věřitele | Daň, o kterou doklad dodavatele mění daň této faktury, kladně, v korunách. |
| Účet nákladu | Jako v druhém průvodci; navrhne se účet dřívější opravy této faktury. |

Vpravo vidíte uplatněný odpočet, o kolik je snížen všemi doklady § 74b
k faktuře, a kolik nejvýše lze touto opravou pohnout. To je odst. 6, podle
něhož se při každé opravě přihlédne ke všem předchozím:

- snížení se odmítne nad uplatněný odpočet zmenšený o to, o co je už snížen
  (koncepty snížení se počítají, koncepty vrácení ne). Od roku 2025 lhůta
  šesti měsíců podle odst. 3 zpravidla uplyne dávno předtím, než se
  pohledávka stane nedobytnou, takže oprava dodavatele často najde daň již
  vrácenou a nic nemění;
- zvýšení se odmítne nad to, co opravy dodavatele vzaly a co dosud nebylo
  zvýšeno. Co bylo sníženo kvůli faktuře po splatnosti, se vrací s úhradou
  tlačítkem *Vrátit odpočet (§ 74b odst. 4)*, ne zde;
- přišla-li oprava dodavatele dřív, vezme průvodce pro faktury po
  splatnosti jen to, co neuhrazená část nad ni ještě nese.

**Připravit opravu** vytvoří koncept: stejný doklad na nulu jako výše,
s příznakem P a označením *§ 74b odst. 1 a 2*. U faktury s více sazbami se
zadaná daň rozdělí mezi sazby v poměru odpočtu; koncept porovnejte
s dokladem dodavatele a před zaúčtováním upravte. Zaúčtované snížení nelze
vrátit do konceptu, dokud je zaúčtován doklad, který ho vrátil.

U faktury, z níž nárok na odpočet vznikl před rokem 2025, průvodce upozorní,
že se § 74b v dnešním znění nepoužije (zákon č. 461/2024 Sb., čl. II
bod 17), a doklad přesto připraví; podle dřívějšího znění má stejnou podobu.

## Historické sazby {#historic-rates}

Při instalaci a vždy, když společnost načte českou osnovu, se sazby, které už
neplatí, vytvoří jako archivované daně (viz
[stránku společného základu](module:l10n_cssk_vat_return_base#historic-rates)).
Každá se kopíruje z dnešní sazby stejného pásma, protože DPHDP3 odděluje
základní sazbu (ř. 1/2, odpočet ř. 40) od snížené (ř. 3/4, ř. 41):

| Sazba | Platila | Kopíruje se z |
|---|---|---|
| 19 % | 1. 5. 2004 – 31. 12. 2009 | 21 % |
| 20 % | 1. 1. 2010 – 31. 12. 2012 | 21 % |
| 5 % | 1. 5. 2004 – 31. 12. 2007 | 12 % |
| 9 % | 1. 1. 2008 – 31. 12. 2009 | 12 % |
| 10 % | 1. 1. 2010 – 31. 12. 2023 | 12 % |
| 14 % | 1. 1. 2012 – 31. 12. 2012 | 12 % |
| 15 % | 1. 1. 2013 – 31. 12. 2023 | 12 % |

10 % je jedna daň pro obě svá období (2010–2011 a 2015–2023), takže tři roky
mezi nimi její data nevylučují.

## Tisk podání {#epo-print}

**Tisk → … (PDF)** vytiskne přiznání jako čitelný opis načtený z podaného
XML, se SHA-256 souboru; dokud není označeno jako podané, z posledního
exportovaného XML s pruhem *Neodesláno*. Viz
[tisk podání](module:l10n_cz_statutory#epo-print).

## Omezení {#limitations}

- **Opravy podle § 74b odst. 1 a 2 modul připraví, ale nenajde.** Nemůže
  vědět, že dodavatel opravil nedobytnou pohledávku; doklad sestaví z toho,
  co zadáte, a hlídá meze odst. 6 a 8. Nehlídá odst. 5 (po postoupení
  pohledávky se odpočet zvyšuje jen do výše základu daně z částky uhrazené
  postupníkovi) a doklad dodavatele neposuzuje.
- **§ 74b odst. 3 a 4.** Faktury v režimu přenesení
  daňové povinnosti se vynechávají: dodavateli se z nich žádná daň nedluží.
  Že má každá splátka vlastní lhůtu, je náš výklad odst. 3
  (zákon splátky nejmenuje); stejně tak to, že se neuhrazená část splátky
  měří podle plateb, které Odoo spárovalo s řádkem této splátky.
  „Uhrazeno“ znamená spárováno v Odoo, s datem
  pozdějšího ze dvou spárovaných zápisů; dodavatelský dobropis započtený
  proti faktuře se počítá jako úhrada. Zda je faktura neuhrazená, se čte
  z účetnictví, proto před spuštěním průvodce spárujte platby.
- Odpočty v krácené výši a řádky 45, 52, 53 a 60 jsou ruční (viz
  [výše](#usage)), stejně jako část řádku 62 podle § 108 odst. 4 písm. g) a h).
- Obsahové kontroly pokrývají jen řádky 64 a 65; schéma nepozná, zda jsou
  ostatní údaje navzájem konzistentní.
- Pro období před rokem 2016 verze není.
- Dodatečné přiznání se liší od přiznání, ze kterého bylo vytvořeno.
  Vytvořte ho z posledního přiznání podaného za období, aby to byla poslední
  známá daň.
- Záznam v `data/SCHEMA_VERSION` dokládá, že přiložené schéma je to, které
  bylo ověřeno k uvedenému dni, ne že je stále aktuální; aktualizujte ho
  postupem popsaným v tomto souboru.
- Řádky se řídí štítky `l10n_cz`. Daň založená ručně bez správných štítků
  skončí ve špatném řádku nebo v žádném.

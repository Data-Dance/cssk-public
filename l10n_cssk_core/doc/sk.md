---
title: CZ/SK lokalizácia — spoločné jadro
summary: Spoločný základ českých a slovenských štatutárnych modulov — nastavenia, daňové úrady, kontrola IČO, obdobie DPH dokladu, životný cyklus podania a porovnanie podaného s vypočítaným.
verified: 19.0.1.33.0
---

## Na čo slúži {#purpose}

Na tomto module stavia každý český a slovenský štatutárny modul lokalizácie —
daňové priznanie k DPH, kontrolný výkaz, súhrnný výkaz, účtovná závierka,
daňové priznanie k dani z príjmov. Zámerne ho inštalujete len zriedka:
nainštaluje sa s prvým z nich alebo s kompletnými sadami
[module:l10n_cz_datadance](module:l10n_cz_datadance) a
[module:l10n_sk_datadance](module:l10n_sk_datadance).

Priamo prináša:

- jeden **blok nastavení** pre celú lokalizáciu;
- zoznam **daňových úradov** a **typov subjektov**, ktoré používajú podania;
- **kontrolu IČO** pri českých a slovenských kontaktoch;
- **dátum zdaniteľného plnenia** v zoznamoch faktúr a dátum **Deklarované
  obdobie DPH** na dokladoch, voliteľne s preúčtovaním DPH;
- **výskyt vo výkazoch** pri zaúčtovanom doklade;
- **spoločný životný cyklus štatutárnych podaní** — výpočet, export, označenie
  ako podané, dodatočné podanie — s **panelom pripravenosti**, ktorý hovorí,
  čo spoločnosti ešte chýba na export každého tlačiva, a obrazovky **Podané
  vs vypočítané**;
- **mapovanie účtov do výkazov** pre účtové rozvrhy, ktoré nepoužívajú kódy
  vzorovej osnovy.

Závisí len od modulov `account` a `mail`, takže funguje v Community aj
Enterprise.

## Nastavenia {#setup}

*Účtovníctvo → Konfigurácia → Nastavenia*, blok **Česká / slovenská
lokalizácia**:

| Nastavenie | Čo robí |
|---|---|
| Rozšírené účtovné menu (Community) | Nainštaluje modul OCA `account_usability` s menu, ktoré má Enterprise (hlavná kniha, denníky, saldá po splatnosti…). Len v Community. |
| Finančné výkazy (Community) | Nainštaluje modul OCA `account_financial_report`: hlavná kniha, obratová súvaha, partnerská kniha, saldá po splatnosti, denník. Len v Community. |
| Predvolený správca dane | Daňový úrad, ktorému sú podania adresované. Ponúkajú sa len úrady krajiny daňovej príslušnosti spoločnosti. |
| DPH priznaná v neskoršom období | Účet na preúčtovanie DPH — pozri [Preúčtovanie DPH](#vat-deferral). Prázdne = vypnuté. |
| Obdobie DPH prijatých dokladov | Dátum, podľa ktorého sa dodávateľská faktúra, dobropis alebo príjmový doklad zaradí do obdobia DPH: *dátum účtovania* (predvolené) alebo *dátum zdaniteľného plnenia* — pozri [Deklarované obdobie DPH](#vat-period-declared). |
| Účtovný dátum podľa dátumu zdaniteľného plnenia | Len pre slovenské spoločnosti: odberateľskú faktúru vystavenú po dodaní zaúčtuje do obdobia dodania — pozri [Účtovný dátum](#accounting-date). |
| Zákonná stopa pri návrhoch | Zobrazí tlačidlo *Zákonná stopa* aj na návrhu, ako náhľad — pozri [Výskyt vo výkazoch](#footprint). Predvolene zapnuté. |
| Pripravenosť na podanie | Len na čítanie: čo spoločnosti ešte chýba pre každé nainštalované štatutárne tlačivo — pozri [Pripravenosť na podanie](#readiness). |
| Denníky koncoročnej uzávierky | Denníky so zápismi uzavretia a otvorenia účtovného roka (napr. *UZAVIERKA*, *OTVORENIE*). Ich doklady sa nezapočítavajú do účtovnej závierky, daňového priznania k dani z príjmov ani do finančných výkazov, aby uzavretie roka nevynulovalo súvahu a výsledovku. Prázdne, ak sa rok v tejto databáze neuzatvára. |

Kompletné sady pridávajú do tohto bloku vlastné prepínače, jeden na každý
voliteľný modul.

**Formát dátumu v slovenčine.** Modul nastaví slovenčine zápis dátumu
dd.mm.rrrr (31.12.2026), ako ho používajú slovenské doklady; Odoo ho
dodáva ako 31/12/2026. Čeština už dd.mm.rrrr používa.

## Vaša spoločnosť {#company}

Vo formulári spoločnosti (*Nastavenia → Spoločnosti*) za poľom *Krajina*:

- **Daňový úrad** — to isté pole ako *Predvolený správca dane* vyššie.
- **Typ subjektu** — právnická alebo fyzická osoba, zo zoznamu
  [typov subjektov](#registries) krajiny spoločnosti; od neho sa odvíjajú
  niektoré tlačivá.

Zápis v obchodnom registri (*Spoločnosť zapísaná v obchodnom registri…*) patrí
do poľa Odoo **Obchodný register** (*Trade Registry*) na spoločnosti, ktoré
slovenská a česká lokalizácia tlačí na faktúru. Tento modul mal predtým
samostatné pole *Registračné údaje*, ktoré netlačil žiadny doklad; z formulára
zmizlo a pri aktualizácii sa jeho hodnota skopíruje do poľa *Obchodný
register*, ak bolo prázdne.

## Kontakty a IČO {#partners}

Pri kontaktoch s krajinou Česko alebo Slovensko:

- **IČO** sa zobrazuje vedľa poľa DPH bez ohľadu na to, lokalizácia Odoo
  ktorej krajiny je nainštalovaná: český odberateľ v slovenskej databáze ho
  má tam tiež. Zobrazuje sa aj pri fyzických osobách (Odoo ho inak ukazuje
  len pri spoločnostiach), lebo živnostník, ktorý nakúpi cez e-shop, vznikne
  ako osoba a IČO má, a pri kontaktnej osobe spoločnosti len na čítanie,
  lebo tam ide o číslo samotnej spoločnosti. Kópia, ktorú Odoo drží v
  *Predaj a nákup → Rôzne*, je pri týchto partneroch skrytá.
- IČO sa **kontroluje pri uložení**: musí mať 6 až 8 číslic a platnú
  kontrolnú číslicu (vážený súčet modulo 11, rovnaký v oboch krajinách).
  Chybná hodnota sa odmietne so správou, ktorá menuje spoločnosť — názov firmy,
  IČ DPH či `Test` sa do poľa už zapísať nedajú.
- Platné IČO sa uloží **doplnené nulami na osem číslic**: z `580007` bude
  `00580007`.
- Pred poľom DPH je **Typ subjektu** na zatriedenie partnera v štatutárnych
  výkazoch. Ponúka len typy krajiny partnera a pri partneroch iných krajín je
  skrytý.

Pri slovenskom kontakte musí byť v poli **IČ DPH** číslo s predponou `SK`.
Desať číslic bez nej je DIČ a pri uložení sa **odmietne**. Odoo by inak
predponu `SK` doplnilo samo a z DIČ firmy, ktorá nie je registrovaná pre DPH,
by urobilo IČ DPH, ktoré firma nemá. Pri takej firme nechajte pole prázdne.

Kontakty iných krajín sa nekontrolujú: nemecké `HRB 12345` sa prijme tak, ako
je.

## Partneri, ktorí nie sú platiteľmi DPH {#non-payer}

Fiškálnu pozíciu možno označiť ako **Partner nie je platiteľ DPH**. Pri
automatickom určení sa potom použije len pre kontakt **bez** IČ DPH; Odoo vie
IČ DPH vyžadovať („Vyžadované IČ DPH“), ale nie vyžadovať jeho absenciu, takže
bez toho by pozícia pre neplatiteľov buď zobrala každého platiteľa, alebo by
sa na ňu nikdy nedošlo. Môže teda mať rovnakú krajinu ako tuzemská pozícia
a stáť pred ňou. Rozhoduje samotné pole IČ DPH, nie odpoveď VIES: platiteľ,
ktorého overenie vo VIES zlyhalo, zostáva platiteľom.
[module:l10n_sk_vat_return](module:l10n_sk_vat_return) prináša takú pozíciu
pre Slovensko a guardrails aj AI vyťažovanie faktúr toto označenie čítajú.
Český neplátce má často DIČ v poli IČ DPH, preto sa v Česku pozícia priraďuje
na kontakte ručne.

## Daňové úrady a typy subjektov {#registries}

*Účtovníctvo → Konfigurácia → CZ/SK lokalizácia*:

- **Daňové úrady** — úrady, ktorým sa podania adresujú, každý so stálym kódom,
  kódom zapisovaným do XML (*Kód podania*) a pri českom územnom pracovisku aj
  s nadriadeným regionálnym úradom. Úrady nahrávajú české a slovenské
  štatutárne moduly; vy spravidla len jeden vyberiete. Zobrazujú sa úrady
  krajín daňovej príslušnosti spoločností práve **zvolených** v prepínači
  spoločností: kto pracuje naraz v českej aj slovenskej spoločnosti, vidí
  oboje.
- **Typy osôb / subjektov** — právnická a fyzická osoba pre každú z oboch
  krajín (kódy SK-PO, SK-FO, CZ-PO, CZ-FO), inštalované s týmto modulom, takže
  existujú bez ohľadu na to, štatutárny modul ktorej krajiny je nainštalovaný.
- **Mapovanie účtov do výkazov** — pozri [nižšie](#account-mapping). Vidia ho
  správcovia účtovníctva.

## Obdobie DPH dokladu {#vat-period}

### Dátum zdaniteľného plnenia

Zoznamy odberateľských a dodávateľských faktúr majú stĺpec **Dátum
zdaniteľného plnenia** (voliteľný, predvolene zobrazený) a vo vyhľadávaní
filter aj zoskupenie podľa neho. Deň dodania určuje obdobie DPH pri predaji.

Na **slovenskej odberateľskej faktúre alebo dobropise** môže dátum zostať
prázdny, ak sa plnenie uskutočnilo v deň vystavenia faktúry; zákon ho vyžaduje
len vtedy, keď sa tieto dni líšia. V prázdnom poli je sivou *Dátum vystavenia* a
pri potvrdení dokladu sa tento dátum doplní. Dátum, ktorý ste zadali, sa nikdy
nezmení. Ak ste dodali v iný deň, zadajte ho pred potvrdením: Odoo ho nemá
odkiaľ vedieť. Prázdne zostáva pole na dodávateľských faktúrach a na doklade,
ktorého dátum účtovania je v inom mesiaci než dátum vystavenia (napríklad preto,
že mesiac je uzamknutý), aby potvrdenie nikdy nepresunulo DPH do uzavretého
obdobia. Českých dokladov sa to netýka: tam Odoo pri vytvorení doplní dnešný
dátum.

### Účtovný dátum pri predaji na Slovensku {#accounting-date}

Hlavná kniha, výsledovka a ostatné účtovné zostavy sa riadia **účtovným
dátumom**, ktorý Odoo preberá z dátumu vystavenia faktúry. Faktúra vystavená
5. decembra za dodanie z 30. novembra by tak bola výnosom decembra. V
slovenskej spoločnosti sa **odberateľská faktúra alebo dobropis**, ktorých
*Dátum zdaniteľného plnenia* je skorší než dátum vystavenia, zaúčtuje k dátumu
zdaniteľného plnenia, takže výnos, pohľadávka aj DPH patria do toho istého
obdobia. Návrh dokladu ukáže výsledný *Účtovný dátum* ešte pred potvrdením; ak
ho chcete zmeniť, zmeňte dátum zdaniteľného plnenia. Splatnosť sa naďalej
počíta od dátumu vystavenia.

- **Číslo sa riadi účtovným dátumom.** Faktúra vystavená v januári za december
  dostane číslo starého roka.
- **Uzamknuté obdobie má prednosť.** Doklad sa vtedy zaúčtuje do prvého
  otvoreného obdobia, priznanie k DPH ho však vykáže podľa dátumu
  zdaniteľného plnenia.
- **Dodanie po dátume vystavenia** nič nemení: doklad sa zaúčtuje k dátumu
  vystavenia. Výnosy neskoršieho obdobia rieši časové rozlíšenie.
- **Pravidlo sleduje dátum, nie obsah.** Ak dátum zdaniteľného plnenia nie je
  obdobím, do ktorého služba patrí, napríklad pri ročnom predplatnom, použite
  časové rozlíšenie ako doteraz.

Prepínač **Účtovný dátum podľa dátumu zdaniteľného plnenia** je pre novú
spoločnosť zapnutý a pre spoločnosť, ktorá pri zavedení funkcie už mala
zaúčtované odberateľské faktúry, vypnutý. Pri prechode už vedeného účtovníctva
ho zapnite a do poľa **Pre plnenia uskutočnené od** zadajte prvý deň účtovného
obdobia. Zaúčtované doklady si svoj účtovný dátum ponechajú. Návrh vytvorený
pred zmenou prevezme nové pravidlo, keď sa zmení jeden z jeho dvoch dátumov.

### Deklarované obdobie DPH {#vat-period-declared}

Na faktúrach, dobropisoch a dodávateľských faktúrach je za dátumom splatnosti
pole **Deklarované obdobie DPH**: obdobie, v ktorom sa DPH vykáže, ak je iné
ako obvykle. V bežnom prípade ho nechajte prázdne.

Štatutárne výkazy zaradia doklad do obdobia takto:

| Doklad | Obdobie |
|---|---|
| Odberateľská faktúra, dobropis odberateľovi | *Deklarované obdobie DPH*, ak je vyplnené; inak dátum zdaniteľného plnenia; inak dátum účtovania |
| Dodávateľská faktúra, dobropis od dodávateľa, iný účtovný doklad | *Deklarované obdobie DPH*, ak je vyplnené; inak dátum účtovania |

Vyplňte ho pri faktúre, z ktorej odpočítavate daň neskôr, než je zaúčtovaná,
pri oprave priznávanej v neskoršom období alebo pri doklade zadanom
oneskorene. Právny základ je v časti [Právny rámec](#legal).

**Skoro zamykané účtovníctvo.** Ak obdobie zamykáte skôr, než prídu všetky
jeho faktúry, oneskorená faktúra sa zaúčtuje do otvoreného obdobia, ale
odpočítanie dane patrí do priznania za zamknuté obdobie (§ 51 ods. 2 zákona
o DPH). Nastavte **Obdobie DPH prijatých dokladov** na *Dátum zdaniteľného
plnenia* a druhý riadok tabuľky sa zmení:

| Doklad | Obdobie |
|---|---|
| Dodávateľská faktúra, dobropis od dodávateľa, príjmový doklad | *Deklarované obdobie DPH*, ak je vyplnené; inak dátum zdaniteľného plnenia; inak dátum účtovania |

*Dátum zdaniteľného plnenia* na dodávateľskej faktúre potom určuje obdobie DPH
v daňovom priznaní aj v kontrolnom výkaze a *Dátum dodania*, ak je vyplnený,
je dátum dodania uvedený v kontrolnom výkaze a dátum, podľa ktorého sa určí
sadzba dane. Daňový doklad k prijatej platbe si pre oboje ponecháva dátum
zdaniteľného plnenia (deň zaplatenia preddavku). Odberateľských dokladov sa
nastavenie netýka. Preúčtovanie DPH nižšie sa naďalej riadi len poľom
*Deklarované obdobie DPH*.

### Preúčtovanie DPH {#vat-deferral}

Keď *Deklarované obdobie DPH* pripadne na neskorší mesiac ako dátum účtovania,
priznanie vykáže daň neskôr, ale účet 343 ju nesie v mesiaci zaúčtovania a s
priznaním sa nezhoduje. Ak v nastavení *DPH priznaná v neskoršom období*
vyberiete účet, pri zaúčtovaní takého dokladu vzniknú aj dva interné doklady v
prvom denníku interných účtovných dokladov:

1. k dátumu účtovania sa daň presunie z účtu DPH na zvolený účet;
2. k deklarovanému dátumu sa vráti späť. Ak je ten dátum ešte v budúcnosti,
   doklad sa zaúčtuje automaticky, keď nastane.

Presúvajú sa len daňové riadky, ktoré vstupujú do uzávierky DPH. Doklady
nenesú dane ani daňové značky, takže ich žiadne priznanie nečíta. Pôvodný
doklad zobrazí **VAT deferral: *n* entries** s odkazom na ne; každý z nich
ukazuje pôvodný doklad v poli *VAT Deferral Of*. Vrátenie dokladu do návrhu,
jeho zrušenie alebo zmena deklarovaného dátumu tieto doklady zruší (a podľa
potreby vytvorí nové).

## Právny rámec {#legal}

*Deklarované obdobie DPH* existuje preto, lebo odpočítanie dane sa môže
uplatniť neskôr ako dodanie:

- **Slovensko** — platiteľ odpočíta daň najskôr v zdaňovacom období, v ktorom
  právo vzniklo, a najneskôr v poslednom zdaňovacom období toho kalendárneho
  roka, ak má faktúru do uplynutia lehoty na podanie priznania; inak v období,
  keď faktúru dostane —
  [§ 51 ods. 2 zákona o DPH](law:sk/2004/222#paragraf-51.odsek-2).
- **Česko** — nárok možno uplatniť najskôr za obdobie, v ktorom sú splnené
  podmienky (najmä daňový doklad), a najneskôr do konca druhého kalendárneho
  roka po roku, v ktorom vznikol —
  [§ 73 odst. 2 a 3 zákona č. 235/2004 Sb.](law:cz/2004/235).

*Účtovný dátum* pri predaji sa riadi dňom dodania preto, lebo dňom
uskutočnenia účtovného prípadu je deň splnenia dodávky
([§ 2 ods. 1 opatrenia 740/2002 Z. z.](law:sk/2002/740)) a účtovné prípady sa
účtujú v období, s ktorým časovo a vecne súvisia
([§ 3 ods. 1 zákona o účtovníctve](law:sk/2002/431#paragraf-3.odsek-1)).

Modul zaznamená obdobie, ktoré zvolíte. Či dodržíte tieto lehoty, nekontroluje.

## Výskyt vo výkazoch {#footprint}

Zaúčtovaná faktúra alebo účtovný doklad má tlačidlo **Výskyt vo výkazoch**
(len pre účtovníkov). Zobrazí riadky štatutárnych výkazov, do ktorých doklad
vstupuje — výkaz, kód riadku a popis — a ak už podanie za obdobie existuje,
aj podanie s odkazom naň. Prázdne podanie znamená, že výkaz za obdobie ešte
nebol vytvorený; riadky ukazujú, kam by doklad vstúpil. Ktoré výkazy sa
zobrazia, závisí od nainštalovaných modulov.

Tlačidlo má aj návrh, ak v Nastaveniach nie je vypnuté *Zákonná stopa pri návrhoch*. Zoznam je vtedy **náhľad**: riadky, do ktorých by doklad vstúpil, keby sa potvrdil v tejto podobe. Priznanie sa preň nehľadá, pretože každé priznanie číta len zaúčtované doklady; v stĺpci *Podanie* zostane len podanie, ktoré doklad už uvádza, napríklad hlásenie Intrastat podané pred vrátením dokladu do návrhu. Riadky sa môžu zmeniť úpravou dokladu aj pri *Potvrdení*, ktoré môže presunúť účtovný dátum do iného obdobia (napríklad zo zamknutého). Zrušený doklad tlačidlo nemá.

## Štatutárne podania: spoločný životný cyklus {#filings}

Daňové priznanie k DPH, kontrolný výkaz, súhrnný výkaz a ďalšie tlačivá sú
samostatné moduly, ale majú jeden spoločný životný cyklus:

| Krok | Tlačidlo | Čo sa stane |
|---|---|---|
| Návrh → Náhľad | *Vypočítať* | riadky sa vypočítajú z účtovníctva |
| Náhľad → Exportované | *Exportovať XML* | prebehnú kontroly obsahu, vytvorí sa XML, overí sa voči oficiálnej schéme a priloží sa. Chyba v kontrole export zastaví; **upozornenie** nie, ale zobrazí sa v oznámení, zapíše sa do chatu a zostane v poli *Upozornenia exportu* do ďalšieho exportu — prečítajte si ho pred podaním |
| Exportované → Podané | *Označiť ako podané* | exportované XML sa zmrazí ako **podaná kópia** (*Podané XML*), zaznamená sa dátum a podanie sa uzamkne: nedá sa už prepočítať, znova exportovať ani zmazať |
| | *Podať* | otvorí záznam o doručení na potvrdenky úradu — pozri [module:l10n_cssk_submission_base](module:l10n_cssk_submission_base) |
| Podané → Návrh | *Vrátiť do návrhu* | len správcovia účtovníctva; podaná kópia zostane zachovaná |
| | *Dodatočný / opravný* | pri podanom výkaze: vytvorí návrh dodatočného podania prepojený s pôvodným |

Každé XML, ktoré bolo kedy označené ako podané, zostáva v poli **História podaní**,
takže aj po vrátení, prepočte a novom podaní je pôvodne podaná kópia k
dispozícii. Číslo potvrdenky z portálu zapíšte do poľa **Referencia podania**.

**Obdobie.** Daňové priznanie k DPH, kontrolný výkaz a súhrnný výkaz sa
podávajú za kalendárny mesiac alebo kalendárny štvrťrok a vyberajú ho
rovnako: *Typ obdobia*, potom *Obdobie* — jedno pole, ktoré ukazuje „október
2026“ alebo „Q4 2026“ a ponúka mesiace alebo štvrťroky roka so šípkami na
zmenu roka. Nové podanie sa otvorí na poslednom uzavretom období a podľa
neho sa vyberie verzia tlačiva platná pre obdobie a s ňou riadny druh
podania. Slovenské oznámenie o zrazení dane a oznámenie k dani z finančných
transakcií, ktoré sú mesačné, vyberajú mesiac v tom istom poli. Podanie,
ktorého obdobie nie je celý kalendárny mesiac alebo štvrťrok, alebo ktorého
verzia preň neplatí, sa uloží (návrh alebo historické podanie tak, ako bolo
podané), ale jeho XML sa neexportuje.

**Lehoty na podanie.** Ak tlačivo počíta lehotu na podanie (napríklad
priznanie k DPH), lehota, ktorá pripadne na sobotu, nedeľu alebo sviatok či
deň pracovného pokoja krajiny, sa posunie na najbližší pracovný deň:
[§ 27 ods. 4 daňového poriadku č. 563/2009 Z. z.](law:sk/2009/563#paragraf-27.odsek-4)
a [§ 33 odst. 4 daňového řádu č. 280/2009 Sb.](law:cz/2009/280). Pamätný deň
(*významný den*) je pracovný deň. Výnimkou je priznanie OSS: jeho lehotu
určuje právo EÚ a neposúva sa.

**Historické podania.** Podanie prenesené z predchádzajúceho systému je v stave
*Historické podanie*: zaznamenáva, čo bolo skutočne podané, a nedá sa
vypočítať, exportovať ani podať. Dá sa k nemu vytvoriť dodatočné podanie a dá
sa porovnať s tým, čo za rovnaké obdobie vypočíta Odoo (*Porovnať s
vypočítaným*, pozri nižšie).

## Pripravenosť na podanie {#readiness}

Daňové priznanie k DPH, kontrolný výkaz, súhrnný výkaz, priznanie OSS,
priznanie k dani z príjmov, účtovná závierka a viaceré tlačivá krajinských
modulov ukazujú hore na formulári žltý panel, keď spoločnosť ešte nie je
pripravená tlačivo podať: *Čo ešte spoločnosti chýba pre toto tlačivo*, jeden
riadok na položku, každý s odkazom, ktorý otvorí záznam na opravu
(spoločnosť, daň).

| Označenie | Význam |
|---|---|
| **Bráni exportu** | Kontrola, ktorú vynucuje export. Kým trvá, *Exportovať XML* odmietne s rovnakým textom — napríklad IČ DPH spoločnosti alebo daňový úrad, ktorý vyžaduje krajinský modul. |
| **Skontrolovať** | Len upozornenie; export nikdy nezastaví. |

Upozornenia, ktoré pridáva tento modul: krajina daňovej príslušnosti
spoločnosti nie je Slovensko ani Česko; tlačivo, ktoré identifikuje
spoločnosť podľa IČO, nenájde platné IČO; tlačivo, ktoré sa líši pre
právnickú a fyzickú osobu, nenájde na spoločnosti *Typ subjektu*; daňové
priznanie k DPH alebo kontrolný výkaz je mesačný, hoci predchádzajúce
priznanie k DPH spoločnosti bolo štvrťročné, alebo naopak. Každé tlačivo
pridáva dane použité v jeho období, ktoré nevie prečítať; ktoré, hovorí jeho
vlastná stránka. Ak je nainštalovaný
[module:l10n_cssk_guardrails](module:l10n_cssk_guardrails), priznanie k DPH,
kontrolný výkaz a súhrnný výkaz uvádzajú ako upozornenia aj to, čo v ich
období našli zákonné kontroly.

Panel sa týka kmeňových údajov spoločnosti a nastavenia daní, ktoré použila.
Kontroly samotných riadkov výkazu (chýbajúce IČ DPH odberateľa, kontrolné
pravidlá tlačiva) prebiehajú ako doteraz pri exporte. Historické podanie panel
nemá.

*Účtovníctvo → Konfigurácia → Nastavenia*, blok **Česká / slovenská
lokalizácia**, **Pripravenosť na podanie** ukazuje to isté pre všetky
nainštalované tlačivá naraz: jeden riadok na tlačivo, buď *v kmeňových údajoch
nič nechýba*, alebo počet položiek, ktorý sa rozbalí na položky s odkazmi.
Obdobie sa tam nevyberá, takže kontroly daní čítajú doklady posledných
dvanástich mesiacov.

## Podané vs vypočítané {#comparisons}

*Účtovníctvo → Výkazy → Zákonné výkazy → Podané vs vypočítané*:

- **Porovnania** — jeden riadok za každé podanie a spôsob porovnania, s
  počtom zhodných riadkov, zistení, riadkov na posúdenie a so súčtami.
- **Riadky na posúdenie** — jednotlivé riadky všetkých porovnaní, filtrované
  na tie, ktoré čakajú na odpoveď.

Porovnanie vznikne tlačidlom na podaní. *Porovnať s vypočítaným* pri
historickom podaní ho postaví vedľa toho, čo Odoo vypočíta za rovnaké obdobie;
slovenská sada pridáva porovnanie podania s iným podaním a s účtom 343 (pozri
[module:l10n_sk_datadance](module:l10n_sk_datadance)). Pole **Porovnané voči**
hovorí, čo je v pravom stĺpci:

| Porovnané voči | Pravý stĺpec |
|---|---|
| Podanie, prepočítané | čo Odoo vypočíta za obdobie podania |
| Účtovníctvo | zostatok na účtoch, napr. 343 |
| Iné podanie | iné podanie za rovnaké obdobie |

Každý riadok má **výsledok**:

| Výsledok | Význam |
|---|---|
| Zhoduje sa | rovnaká suma na oboch stranách |
| Suma sa líši | rovnaký riadok, iná suma |
| Rovnaká suma, iný riadok | obe strany majú rovnakú sumu na rôznych riadkoch (zobrazené ako prepojená dvojica) |
| Má to len podanie / Počítame to len my | riadok je len na jednej strane |
| Slovníky nie sú namapované | strany používajú kódy riadkov, ktoré sa nedajú spárovať |
| Rozdiel je očakávaný | štrukturálny rozdiel, napr. kontrolný výkaz obsahuje menej ako priznanie |
| Informatívne, nie kontrola | len na informáciu, nikdy nie zistenie |

Zistenia vybavíte nastavením **stavu** riadku — *Opýtané účtovníka*,
*Podanie bolo správne*, *Podanie bolo nesprávne*, *Chyba je u nás*,
*Vysvetlené, bez zásahu* — a zápisom vyjadrenia účtovníka do **Poznámky**.
Odpoveď aj poznámka prežijú nové spustenie, ktoré aktualizuje len sumy.
Riadok, ktorý už nie je na žiadnej strane, sa nezmaže, ale označí ako *Už sa
neporovnáva*.

Stav porovnania sa odvíja od jeho riadkov — *Všetko sa zhoduje*, *Na
posúdenie*, *Rieši sa*, *Každý rozdiel zodpovedaný* — a ručne sa nastaviť
nedá. Keď porovnanie celé prejdete, kliknite na **Schváliť**; *Odvolať
schválenie* ho zruší. Nové spustenie schválenie nezruší.

## Mapovanie účtov do výkazov {#account-mapping}

Štatutárne výkazy čítajú zostatky podľa **kódu účtu**, podľa kódov vzorovej
účtovej osnovy. Osnova prevzatá z iného systému často používa vlastné
analytické účty — `461001` pre dlhodobý bankový úver, kde súvaha čaká
`461100` — a taký účet nepadne do žiadneho riadku.

*Účtovníctvo → Konfigurácia → CZ/SK lokalizácia → Mapovanie účtov do
výkazov* (správcovia účtovníctva) vám umožní ponechať osnovu a určiť, pod akým
kódom sa účet vykazuje:

| Pole | Význam |
|---|---|
| Účet | váš účet |
| Strana zostatku | *Akýkoľvek zostatok* alebo *Len debetný* / *Len kreditný zostatok* — napr. bankový účet vykázaný ako krátkodobý bankový úver, len keď je v debete banky (prečerpaný) |
| Vykazovaný kód | kód, pod ktorým ho výkaz číta, napr. `461200`; čistý kód bez medzier a operátorov |

Mapovanie podľa strany zostatku platí len pre súvahové zostatky (ku dňu); vo
výsledovke si účet ponechá vlastný kód. Účet môže mať buď jedno mapovanie
*Akýkoľvek zostatok*, alebo debetné a/alebo kreditné, nie oboje. Mapovanie
platí rovnako pre náhľad, XML aj rozpad riadku.

## Obmedzenia {#limitations}

- Kontrola IČO overí, že číslo je správne utvorené, nie že existuje; overenie
  v registri robia iné moduly.
- *Deklarované obdobie DPH* sa nekontroluje voči zákonným lehotám.
- Preúčtovanie DPH ide do prvého denníka interných účtovných dokladov
  spoločnosti; denník sa vybrať nedá. Spoločnosť bez neho dostane pri
  zaúčtovaní chybu.
- Panel pripravenosti hovorí, čo chýba kmeňovým údajom a daniam spoločnosti.
  Nesľubuje, že export prejde: kontroly riadkov výkazu a overenie voči schéme
  prídu až pri exporte.

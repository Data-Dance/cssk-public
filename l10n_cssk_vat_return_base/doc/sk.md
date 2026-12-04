---
title: Daňové priznanie k DPH CZ/SK — spoločný základ
summary: Obrazovky a postup, na ktorých stojí slovenské aj české daňové priznanie k DPH — výpočet riadkov z daňových značiek, kontrola voči účtovným zápisom, export úradného XML a uchovanie podanej verzie.
verified: 19.0.1.18.2
---

## Na čo slúži {#purpose}

Modul je spoločným jadrom daňového priznania k DPH (na Slovensku *daňové
priznanie k DPH*, v Česku *přiznání k DPH*). Sám osebe nič nepodáva: samotné
tlačivo — jeho riadky, úradnú XSD schému a pravidlá krajiny — dodáva modul
[module:l10n_sk_vat_return](module:l10n_sk_vat_return) alebo
[module:l10n_cz_vat_return](module:l10n_cz_vat_return). Tento modul pridáva
všetko, čo majú obe krajiny spoločné:

- obrazovku **Daňové priznanie k DPH**, kde sa priznanie zakladá, počíta,
  kontroluje, exportuje a označuje ako podané;
- **verzie tlačiva** (vzory), ktoré určujú, aké riadky, aká XML šablóna a aká
  XSD schéma platia pre ktoré obdobia;
- výpočet, ktorý sčíta zaúčtované položky podľa **daňových značiek**, takže
  funguje rovnako v edícii Community aj Enterprise bez výkazového nástroja
  Odoo;
- preklik z každého riadku na účtovné zápisy, z ktorých vznikol;
- uchovanie podanej verzie, dodatočné a opravné priznania a historické sadzby
  dane pre import starších dokladov.

## Pred prvým priznaním {#setup}

- **Spoločnosť** musí mať vyplnené IČ DPH (v poli *DIČ*) — bez neho export
  neprebehne — a svoj daňový úrad: *Účtovníctvo → Konfigurácia → Nastavenia*,
  pole **Daňový úrad**, prípadne to isté pole na karte spoločnosti. Čo chýba,
  ukáže [panel pripravenosti](#readiness) na priznaní.
- **Modul krajiny** musí byť nainštalovaný. Prináša verzie tlačiva, bez ktorých
  sa nedá nič vypočítať.
- **Prístupové práva.** Účtovník môže priznania zakladať, počítať a
  exportovať. Upravovať verzie tlačiva a **vrátiť podané priznanie do
  návrhu** môže len administrátor účtovníctva.

## Príprava priznania {#usage}

*Účtovníctvo → Výkazy → Zákonné výkazy → Daňové priznanie k DPH*, potom
*Nové*.

| Pole | Čo vyplniť |
|---|---|
| Spoločnosť | Spoločnosť, za ktorú sa podáva (predvolená je aktuálna). |
| Typ obdobia | *Mesačne* alebo *Štvrťročne*. Nové priznanie začína typom predchádzajúceho priznania spoločnosti. |
| Obdobie | Mesiac alebo štvrťrok, vyberá sa v jednom poli: kliknite naň, šípkami prejdite na iný rok a zvoľte mesiac alebo štvrťrok. Nové priznanie sa otvorí na poslednom uzavretom období. *Dátumy* pod ním ukazujú prvý a posledný deň, ktoré z toho vyplývajú. |
| Verzia | Vzor tlačiva. Vyberie sa sám podľa obdobia; ponúkajú sa len verzie krajiny spoločnosti platné v danom období, pozri [Verzie tlačiva](#versions). |
| Druh podania | Riadne, opravné alebo dodatočné — možnosti určuje verzia, predvolené je riadne. Modul krajiny ho ukazuje pod názvom z tlačiva: *Druh priznania* na slovenskom priznaní, *Typ daňového přiznání* na českom. |

Po exporte alebo podaní sa obdobie už zmeniť nedá; priznanie najprv vráťte
do návrhu. *Referencia podania*, potvrdenie z portálu, sa zobrazí až po
exporte XML.

Potom kliknite na **Vypočítať**. Priznanie prejde do stavu *Náhľad* a karta
**Riadky** sa naplní riadkami tlačiva.

**Ktoré doklady patria do obdobia.** Obe strany priznania sa datujú inak, tak
ako ich datuje zákon:

- **Faktúry a dobropisy odberateľom** sa zahrnú do obdobia podľa **dňa
  dodania** (*Dátum zdaniteľného plnenia*); ak ho nemajú, rozhoduje dátum
  účtovania.
- **Prijaté faktúry a ostatné doklady** sa zahrnú podľa **dátumu účtovania**,
  lebo to je obvyklé obdobie uplatnenia odpočtu. Interný doklad s dňom dodania
  sa riadi týmto dňom.
- Ak má doklad vyplnené **Deklarované obdobie DPH** (pole jadra lokalizácie),
  rozhoduje toto pole na oboch stranách — pri odpočte uplatnenom neskôr, ako
  bolo dodanie, alebo pri oprave vykázanej v období, keď opravný doklad prišiel.

Čítajú sa len zaúčtované zápisy s daňovými značkami.

## Kontrola riadkov {#lines}

Každý riadok má kód (kód tlačiva, napr. `r03` alebo `obrat23`), názov a
**Hodnotu**. Riadok je jedného z troch druhov:

- **daňové značky** — súčet zostatkov účtovných položiek so značkami riadku so
  znamienkom. Stĺpec ✓ ukazuje, či preklik dáva rovnakú sumu, a **Doklady**
  otvorí tieto položky zoskupené podľa dokladu;
- **súhrn** — vzorec nad inými riadkami (zobrazený sivou, vzorec je v stĺpci
  *Odvodenie*);
- **ručne** — údaj, ktorý účtovníctvo nevie dodať (prenášaný nadmerný odpočet,
  koeficient, rozdiel oproti predchádzajúcemu priznaniu). Kým ho nezadáte, je
  nulový.

Ak chcete údaj zadať alebo opraviť, zapnite na riadku **Prepis**, vpíšte
**Ručnú hodnotu** a znova stlačte **Vypočítať**. Prepísané riadky sú
zvýraznené, pri každom prepočte si hodnotu ponechajú a vstupujú do súhrnných
riadkov, ktoré od nich závisia.

V hlavičke sa zobrazí **Riadky súhlasia**, ak sa každý riadok zo značiek zhoduje
so svojimi položkami, inak červené tlačidlo **Nesúladné riadky** so zoznamom
tých, ktoré sa nezhodujú. Riadok, ktorý berie len svoj podiel značky
(rozdelenie špecifické pre krajinu, napr. slovenské riadky § 69 ods. 3 pred
rokom 2021), sa preklikne a porovná len s týmto podielom.

## Vysporiadanie a nadmerný odpočet {#settlement}

Záložka **Vysporiadanie** sleduje nadmerný odpočet z jedného obdobia do
ďalšieho:

| Pole | Význam |
|---|---|
| Predchádzajúce obdobie | Priznanie predchádzajúceho obdobia. |
| Nadmerný odpočet z predchádzajúceho obdobia | Čo predchádzajúce priznanie prenieslo; **Preniesť nadmerný odpočet** ho (aj *Predchádzajúce obdobie*) z neho doplní. |
| Nadmerný odpočet na prenos | Časť nadmerného odpočtu tohto obdobia, ktorú si nedáte vrátiť; nesmie prevýšiť nadmerný odpočet obdobia. |
| Na úhradu / (vrátenie) | Vlastná daňová povinnosť − nadmerný odpočet − prenesené z minula + prenesené ďalej; kladná suma je daň na úhradu, záporná vrátenie. |

Polia možno meniť, kým je priznanie v koncepte alebo náhľade. Ktoré riadky
sú vlastná daňová povinnosť a nadmerný odpočet, určuje verzia tlačiva danej
krajiny; záložka žiadny riadok tlačiva nemení.

## Export XML {#export}

**Exportovať XML** (v stave *Náhľad* alebo *Exportované*) vykoná v tomto
poradí:

1. kontrolu, či je obdobie celý mesiac alebo štvrťrok a či preň verzia
   platí;
2. kontroly označené *Bráni exportu* na [paneli pripravenosti](#readiness):
   IČ DPH spoločnosti a to, čo pridá modul krajiny (napríklad daňový úrad);
3. obsahové kontroly, ktoré definuje modul krajiny (kontrolné pravidlá);
   chyba export zastaví a pomenuje porušené pravidlo;
4. vygenerovanie XML podľa šablóny verzie;
5. overenie voči úradnej XSD schéme verzie. Verzia bez schémy export odmietne,
   namiesto toho, aby vytvorila neoverený súbor.

Súbor sa priloží k priznaniu (*XML príloha*) a priznanie prejde do stavu
*Exportované*. Prepočítať a exportovať ho môžete opakovane, kým ho neoznačíte
ako podané.

**Upozornenia exportu.** Kontroly, ktoré export nezastavia (napríklad sadzba
DPH, ktorá nezodpovedá žiadnej zákonnej), sa zobrazia v žltom pruhu navrchu
formulára a v chatteri až do ďalšieho exportu.

## Čo spoločnosti ešte chýba {#readiness}

Žltý panel navrchu priznania vymenúva, čo spoločnosti ešte chýba na jeho
podanie, každú položku s odkazom na záznam, ktorý treba opraviť. Položky
označené **Bráni exportu** sú kontroly, ktoré vynucuje export (vyššie);
položky označené **Skontrolovať** sú len upozornenia a export nezastavia.
Panel a jeho súhrn v Nastaveniach opisuje
[stránka jadra](module:l10n_cssk_core#readiness). Na priznaní k DPH navyše
uvádza:

- **daň použitú v období, ktorá nesiaha do žiadneho riadku priznania**:
  žiadna z jej daňových značiek nie je riadkom verzie priznania, takže jej
  sumy v priznaní chýbajú. Nastavte dani daňové značky, alebo položku
  ignorujte pri plnení mimo predmetu DPH. Daň na nákup s 0 % bez značiek
  (letenka, zahraničné mýto) a plnenie, ktoré priznanie krajiny zo zákona
  vynecháva (slovenská služba do EÚ, ktorá patrí len do súhrnného výkazu), sa
  neuvádzajú;
- **zmenu zdaňovacieho obdobia**: priznanie je mesačné, hoci predchádzajúce
  priznanie k DPH spoločnosti bolo štvrťročné, alebo naopak.

Ak je nainštalovaný [module:l10n_cssk_guardrails](module:l10n_cssk_guardrails),
panel priznania, ktoré ešte nie je podané, uvádza aj to, čo v období našli
zákonné kontroly, jeden riadok upozornenia na pravidlo.

## Podanie a podaná verzia {#submission}

XML podajte na portáli finančnej správy alebo cez modul podacieho kanála. Potom:

- **Označiť ako podané** zmrazí exportované XML ako podanú verziu, pridá ho do
  **Histórie podaní**, zaznamená dátum a pridá poznámku do chatteru. Zároveň
  založí záznam o doručení v stave návrh — miesto pre potvrdenie z portálu.
  Jeho stav ukazuje hlavička v poli **Doručenie**.
- **Podať** otvorí (alebo založí) tento záznam o doručení. Ak je
  nainštalovaných viac kanálov, vyberiete si; ak len ručný kanál, zaznamená,
  kto priznanie podal na portáli, a uchová potvrdenia.
- Podané priznanie je zamknuté: nedá sa prepočítať, znova exportovať ani
  zmazať. **Vrátiť do návrhu** (len administrátor) ho znova otvorí; podaná
  verzia a história zostanú zachované.

## Uzamknutie podaného obdobia {#period-lock}

Ak je zapnuté **Podané priznanie k DPH uzamkne svoje obdobie** (*Účtovníctvo →
Konfigurácia → Nastavenia*, blok **Česká / slovenská lokalizácia**;
predvolene zapnuté), označenie priznania ako podaného — ručne alebo cez
podací kanál — nastaví spoločnosti **dátum uzamknutia daňového priznania** na
posledný deň obdobia, nikdy nie skôr, než už je. Doklady s daňami datovanými v
období potom nemožno zaúčtovať, zmeniť ani vrátiť do návrhu. Uzamkne sa len
spoločnosť samotného priznania a chatter uvedie, čo sa uzamklo.

- **Uzamknúť obdobie pri podaní** na každom priznaní pod *Druhom podania*
  preberá predvolenú hodnotu z tohto nastavenia a dá sa zmeniť, kým priznanie
  nie je podané; zmeny sa zaznamenávajú v chatteri. Ak nie je zaškrtnuté,
  podanie neuzamyká a chatter zaznamená, že obdobie zostalo zámerne otvorené a
  kto priznanie podal.
- Zrušenie priznania ani jeho vrátenie do návrhu obdobie **neodomkne**.
- **Povoliť zmeny v tomto období** (administrátori účtovníctva) na podanom
  priznaní udelí výnimku z dátumu uzamknutia, akú pozná samotné Odoo a pre
  ktorú Community nemá inú obrazovku: pre *Len ja* alebo *Všetci*, na 5 minút
  až 24 hodín, s dôvodom. Zaznamená sa na spoločnosti aj v chatteri
  priznania. Výnimka posunie dátum uzamknutia na deň pred obdobím, takže
  otvorí všetky obdobia od tohto po súčasný dátum uzamknutia, nie len toto.
  Zmena podaného obdobia sa potom uvádza v opravnom alebo dodatočnom
  priznaní.
- **Odomknúť obdobie** (administrátori účtovníctva, s dôvodom) vráti
  uzamknutie, ktoré nastavilo podanie tohto priznania. Ponúka sa len, kým je
  toto uzamknutie platné; keď ho posunie neskoršie priznanie, tlačidlo zmizne.
  Dátum uzamknutia sa vráti na koniec obdobia posledného iného podaného
  priznania, ktoré obdobie uzamyká, alebo sa zruší, ak také nie je.

**Opravné priznanie** za uzamknuté obdobie, ktoré je ešte v
[lehote na podanie](#amendments), ukáže modrý pruh s lehotou a tlačidlo
**Povoliť zmeny v tomto období**, aby sa doklady dali opraviť skôr, než sa
opravné priznanie vypočíta. Po lehote ho neukáže: podajte namiesto neho
dodatočné priznanie.

## Uzávierka DPH {#vat-closing}

Keď je priznanie *Exportované* alebo *Podané*, tlačidlo **Uzávierka DPH**
pripraví doklad, ktorý zúčtuje účty DPH obdobia (analytické účty 343 podľa
sadzby, na vstupe aj výstupe) na **účet zúčtovania DPH**; na ňom potom
zostane vlastná daňová povinnosť alebo nadmerný odpočet obdobia. Doklad
vznikne ako **návrh** k poslednému dňu obdobia; skontrolujete a zaúčtujete
ho sami.

- **Ktoré doklady** — presne tie z priznania: daň na výstupe podľa dňa
  dodania, na vstupe podľa dátumu uplatnenia odpočtu. Doklad zaúčtovaný
  v ďalšom mesiaci, ale s dodaním v tomto, sa uzavrie s týmto obdobím.
- **Musí súhlasiť s priznaním.** Doklad prenáša vlastnú daňovú povinnosť
  mínus nadmerný odpočet z priznania. Rozdiel do *tolerancie uzávierky DPH*
  je zaokrúhlenie (priznanie sa zaokrúhľuje po riadkoch) a ide na účty
  zaokrúhlenia; väčší rozdiel uzávierku zastaví a uvedie obe sumy — najprv
  skontrolujte nezosúladené riadky.
- **Každý daňový riadok sa uzavrie raz.** Opravné alebo dodatočné priznanie
  toho istého obdobia uzavrie len to, čo predchádzajúca uzávierka nezahrnula,
  a súhlasí s rozdielom voči predchádzajúcim priznaniam. Zmazaná alebo
  zrušená uzávierka svoje riadky opäť uvoľní.
- Prenesený nadmerný odpočet v doklade nie je: je to zostatok, ktorý na účte
  zúčtovania nechala predchádzajúca uzávierka.

Účty sa nastavujú v *Účtovníctvo › Konfigurácia › Nastavenia › Uzávierka
DPH*; prázdne sa nahradia účtami 343000 (zúčtovanie), 548000 a 648000
(zaokrúhlenie).

## Opravné a dodatočné priznanie {#amendments}

Na podanom priznaní tlačidlo **Dodatočné / opravné** založí nový návrh
prepojený s pôvodným (*Opravuje*) a prenesie doň ručné prepisy. Na novom
priznaní:

1. zvoľte správny druh priznania (*Druh priznania*) — kópia začína druhom pôvodného priznania;
2. pri dodatočnom priznaní vyplňte **Deň zistenia rozdielu** (predvolený je
   dnešný deň). Pole sa zobrazí len pri tomto type: opravné priznanie taký
   dátum neuvádza;
3. opravte účtovníctvo, **Vypočítajte**, skontrolujte, exportujte a podajte
   ako zvyčajne.

Čo ďalej vyžaduje tlačivo konkrétnej krajiny (napríklad slovenský riadok
rozdielu), opisuje stránka modulu krajiny.

Opravné priznanie nahrádza podané len do uplynutia **lehoty na podanie**:
25 dní po skončení obdobia, a ak tento deň pripadne na sobotu, nedeľu alebo
deň pracovného pokoja krajiny spoločnosti, najbližší nasledujúci pracovný
deň (SK § 27 ods. 4 daňového poriadku, CZ § 33 odst. 4 daňového řádu).
Priznanie za november 2026 sa tak podáva do 28. decembra, nie na prvý
sviatok vianočný. Dovtedy priznanie ponúka výnimku z uzamknutia, ktorú
oprava potrebuje (pozri [Uzamknutie podaného obdobia](#period-lock)).

## Verzie tlačiva {#versions}

*Účtovníctvo → Konfigurácia → CZ/SK lokalizácia → Verzie priznania k DPH*
zobrazuje vzory dodané modulmi krajín. Každý obsahuje obdobie platnosti,
riadky so vzorcami značiek alebo súhrnnými vzorcami, typy podania, XML šablónu
a XSD schému. Sú to dáta modulu krajiny: meňte ich len na pokyn účtovníka.
Archivovaná verzia sa pri priznaniach za svoje obdobia ponúka ďalej, archiváciou
sa len sprehľadní zoznam.

## Historické sadzby DPH {#historic-rates}

Keď spoločnosť načíta slovenskú alebo českú účtovú osnovu (a pri inštalácii
modulu krajiny), vytvoria sa sadzby platné pred dnešnými ako **archivované**
dane, skopírované z dnešnej dane rovnakého druhu, aby sa vykazovali v tých
istých riadkoch. Slúžia na import starších dokladov; pri vystavovaní novej
faktúry sa nikdy neponúknu. Nájdete ich v *Účtovníctvo → Konfigurácia → Dane*
s filtrom *Archivovaný* a **Historická sadzba**; formulár dane ukazuje
**Sadzba platná od**, **Sadzba platná do** a **Odvodené z**. Ktoré sadzby sa
vytvárajú, uvádza stránka modulu krajiny. Ak ich chcete pre spoločnosť
vytvoriť znova (opakovanie je bezpečné), správca účtovníctva otvorí
spoločnosť v *Nastavenia → Spoločnosti* a v ponuke *Akcia* spustí
**Vytvoriť historické sadzby DPH**.

Ak historická sadzba existuje, iné moduly lokalizácie podľa nej zdania doklad
sadzbou platnou k jeho dátumu. Historická sadzba je prepojená s daňami svojho
obdobia (*Nahradzuje (dane)* / *Nahradené (daňami)*), takže fiškálna pozícia priradí nákupu
z roku 2011 so sadzbou 20 % samovyrubenie 20 %, nie dnešnú sadzbu.

## Historické podania {#legacy}

Priznanie prenesené z predchádzajúceho systému je **Historické podanie**:
záznam o tom, čo bolo podané, označený stuhou. Nedá sa prepočítať, exportovať
ani podať. Jediná akcia, **Porovnať s vypočítaným**, prepočíta obdobie z
účtovníctva a zaznamená rozdiely v *Účtovníctvo → Výkazy → Zákonné výkazy →
Podané vs vypočítané*. Ak treba také obdobie opraviť, založte z neho dodatočné
priznanie; to je už bežné priznanie.

## Obmedzenia {#limitations}

- Registrované zdaňovacie obdobie spoločnosti nikto nepozná: *Typ obdobia*,
  ktorý sa líši od predchádzajúceho priznania, je len upozornením na
  [paneli pripravenosti](#readiness). Voči verzii sa kontroluje len podľa
  období, ktoré verzia pripúšťa (každá dodaná verzia pripúšťa obe).
- Stĺpec ✓ porovnáva absolútne sumy, chybu v znamienku teda neukáže.
- Dodatočné priznanie preberie *Druh podania* pôvodného; zmeniť ho musíte
  sami.
- Výpočet ukáže to, čo hovoria značky. Daň so zlými značkami alebo doklad bez
  značiek skončí v zlom riadku alebo v žiadnom; pred podaním si prejdite
  preklik **Doklady**.

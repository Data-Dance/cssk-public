---
title: CZ/SK zákonné kontroly
summary: Nájde doklady, partnerov a nastavenia, kvôli ktorým by slovenské alebo české podanie k DPH alebo účtovníctvo vyšlo nesprávne, skôr než to ukáže samotné podanie, a povie, ktorý záznam a prečo.
verified: 19.0.1.7.0
---

## Na čo slúži {#purpose}

Chyba v kmeňových údajoch alebo v doklade sa zvyčajne prejaví, až keď podanie
vyjde nesprávne alebo prázdne. Faktúra je vtedy už zaúčtovaná aj odoslaná a
nič nepovie, ktorý záznam chybu spôsobil. Typické prípady:

- súhrnný výkaz je prázdny, hoci faktúr do EÚ sú desiatky;
- priznanie k DPH vychádza nulové, lebo dane nemajú daňové značky;
- po prechode na Odoo 19 sa podnikateľovi z EÚ účtuje tuzemská DPH.

Modul kontroluje zdroj namiesto výsledku. Nezávisí od žiadneho z našich
modulov pre podania: číta vlastné údaje Odoo (dane, daňové značky, fiškálne
pozície, partnerov, faktúry), takže funguje v každej slovenskej alebo českej
databáze, nech beží na akejkoľvek lokalizácii.

## Ako ho používať {#use}

1. **Účtovníctvo › Zákonné kontroly › Spustiť kontroly.** Zvoľte obdobie
   (predvolene minulý mesiac) a ak chcete, len niektoré pravidlá.
2. Otvorí sa zoznam **Zistenia**, zoskupený podľa pravidla. Každé zistenie
   pomenuje záznam (faktúru, došlú faktúru, kontakt, daň, fiškálnu pozíciu),
   povie, čo je zle, a uvedie predpis. *Otvoriť záznam* vás k nemu prenesie.
3. Záznam opravte, alebo zistenie **Zamietnite** s dôvodom. Dôvod je povinný.
   Uchová sa s vaším menom a dátumom a je vidieť v histórii zistenia.
4. Kontroly môžete spúšťať opakovane:
   - zamietnuté zistenie zostane zamietnuté, kým sa nezmenia údaje, ktoré
     posudzovalo, a ak sa zmenia, **znovu sa otvorí**, lebo ste posudzovali
     iné údaje;
   - zistenie, ktorého záznam bol opravený, sa zmení na **Vyriešené**;
   - zistenie, ktoré stále platí, ale patrí do iného obdobia, si stav ponechá;
     nezobrazí sa ako vyriešené len preto, že ste sa pozreli na iný mesiac.

Každé pravidlo je kontrola **DPH** alebo kontrola **Účtovníctva**
(**Kategória** na pravidle aj na zistení). **Iba** v **Spustiť kontroly**
spustí jeden druh a zoznam zistení podľa neho filtruje a zoskupuje.

**Nastavenia › Fakturácia › Zákonné kontroly:**

- **Zákonné upozornenia na dokladoch** zobrazí kontroly priamo na faktúre
  (pozri nižšie). Predvolene je to **vypnuté**, aj po aktualizácii.
- **Plnenie predchádzajúceho mesiaca** je počet prvých dní mesiaca, v ktorých sa
  kontrola na faktúru opýta (pozri [pravidlo](#supply-date-mismatch)).
  Predvolene 5; 0 ju vypne.
- **Potvrdenie z VIES platí** je počet dní, po ktorých sa potvrdenie z VIES
  považuje za neoverené. Predvolene 365; 0 prijme akýkoľvek vek.
- **Pravidlá zákonných kontrol** umožní pravidlo pre túto spoločnosť vypnúť.
  Pravidlá sú predvolene zapnuté pre krajiny, pre ktoré platia. **Na
  upozornení** pravidlo stiahne z faktúr tejto spoločnosti a ponechá ho v
  kontrole obdobia.

## Na faktúre {#banner}

So zapnutými **Zákonnými upozorneniami na dokladoch** faktúra zobrazí nad
formulárom upozornenie, keď na nej alebo na jej partnerovi zaberie niektoré
z pravidiel **spôsobilých na upozornenie**. Pravidlo je spôsobilé až vtedy, keď
boli jeho zistenia overené na skutočných údajoch a menej ako 5 % z nich boli
plané poplachy. Podľa merania z 30. 11. 2026 (vlastné údaje Data Dance,
2023 – 2026) sú to:

- Tuzemská DPH fakturovaná podnikateľovi z EÚ;
- Prefix IČ DPH nezodpovedá krajine;
- IČ DPH nepotvrdené vo VIES (len varovania: keď v databáze nebeží žiadne
  overovanie vo VIES alebo je potvrdenie len staré, zostáva to v kontrole
  obdobia);
- Partner z EÚ bez krajiny.

Dňa 1. 12. 2026 na upozornenie pridal majiteľ aj tieto pravidlá, zo zoznamu
najčastejších chýb od účtovníčky, ešte pred meraním na skutočných údajoch (ak
vám niektoré robí šum, stiahnite ho cez **Na upozornení**):

- Faktúra uhradená hneď po zaúčtovaní;
- Riadok faktúry bez dane;
- Daň sa líši od tej, ktorú navrhuje Odoo;
- s modulom [module:l10n_cssk_guardrails_purchase](module:l10n_cssk_guardrails_purchase):
  Fakturované množstvo nie je prijaté a Fakturovaná cena sa líši od nákupnej
  objednávky.

Od 19. 12. 2026 je tam, tiež z rozhodnutia majiteľa a bez merania, aj pravidlo
Dátum zdaniteľného plnenia nesedí s ostatnými dátumami. Od 21. 12. 2026 za
rovnakých podmienok aj Faktúra zaúčtovaná v neskoršom mesiaci než jej plnenie.

Ostatné pravidlá zostávajú v kontrole obdobia. Doklad sa znova posúdi pri
každom uložení, zaúčtovaní či vrátení do konceptu, a to len tento doklad a
jeho partner. V tej istej chvíli sa aktualizuje aj zoznam zistení.

**Zamietnuť s dôvodom** v upozornení zamietne tieto zistenia rovnako ako
zoznam zistení: dôvod, vaše meno a dátum sa uchovajú a zistenie sa **znova
otvorí**, keď sa doklad zmení. Zistenie o partnerovi (VIES, prefix IČ DPH,
krajina) patrí partnerovi, takže jeho zamietnutie ho stiahne zo všetkých
dokladov tohto partnera. **Zistenia** ukáže všetko, čo sa na doklade a jeho
partnerovi kedy našlo, vrátane zamietnutých a vyriešených.

### Čo skontrolovať {#what-to-check}

Každé zistenie v upozornení uvádza **Čo skontrolovať**: kroky, ktoré vedú k
príčine, najpravdepodobnejšia prvá. Vychádzajú z jednej zásady: Odoo má vždy
pravdu. Daň na riadku faktúry je tá, ktorú Odoo vybralo podľa kontaktu,
produktu a fiškálnej pozície, takže neočakávaná daň znamená chybné nastavenie
tam, alebo chybné očakávanie (zákazník, ktorého IČ DPH VIES nepotvrdil,
tuzemskú DPH naozaj dostane, a to Vás ušetrilo od pokuty). **Daň na riadku
neprepisujte ručne.** Opravte nastavenie a nechajte Odoo doklad prepočítať:
**Obnoviť návrh**, zákazníka vymažte a vyberte znova (Odoo tak vyberie
fiškálnu pozíciu nanovo), kliknite na **Aktualizácia daní a účtov**, uložte a
zaúčtujte. Rovnaké kroky ukazuje zistenie a prvý z nich aj panely
pripravenosti podaní.

Účtovné kontroly vychádzajú z tej istej zásady: faktúra uhradená hneď po
zaúčtovaní, platba ponechaná vedľa faktúry, faktúra, ktorá nesedí s nákupnou
objednávkou, majú príčinu v nastavení (účet na kontakte, párovací model,
príjemka alebo kontrolná politika produktu). Kroky vás pošlú tam a potom k
prepočítaniu dokladu.

## Pravidlá {#rules}

Každé pravidlo hovorí, čo zámerne vynecháva, lebo kontrolu, ktorá hlási
správne doklady, prestane každý čítať.

### Tuzemská DPH fakturovaná podnikateľovi z EÚ {#sale-domestic-vat-eu}

Predaj zákazníkovi, ktorý uvádza IČ DPH iného členského štátu, nesie tuzemskú
DPH. Tovar odoslaný do tohto štátu je oslobodený
([§ 43 zákona o DPH](law:sk/2004/222#paragraf-43) /
[§ 64 zákona o DPH](law:cz/2004/235)) a služba podnikateľovi sa zdaňuje tam,
kde je zákazník (SK § 15 ods. 1, CZ § 9 odst. 1).

Nehlási sa:

- tovar doručený na tuzemskú adresu;
- zákazník s tuzemským IČ DPH;
- doklad s fiškálnou pozíciou so zahraničným IČ DPH (OSS alebo registrácia v
  zahraničí);
- zákazník bez IČ DPH;
- zákazník, ktorého IČ DPH VIES k dátumu dokladu alebo skôr označil za
  neplatné: oslobodenie nemožno uplatniť, tuzemská DPH je teda správna a
  číslo hlási pravidlo „IČ DPH nepotvrdené vo VIES“. Číslo, ktoré vo VIES
  nikdy overené nebolo, sa hlási naďalej.

Službu, ktorej miesto dodania zostáva podľa osobitného pravidla v tuzemsku
(nehnuteľnosť, vstupné na podujatia, krátkodobý nájom), z údajov rozoznať
nemožno; zamietnite ju s týmto dôvodom.

Ak je dodacia adresa dokladu v tuzemsku, ale zákazník nie, nález uvedie aj
túto adresu a fiškálnu pozíciu, ktorú doklad dostal. Odoo berie fiškálnu
pozíciu z dodacej adresy, nie od zákazníka, takže dodací kontakt evidovaný v
tuzemsku (pobočka, miesto, kde sa služba poskytuje) urobí doklad tuzemským,
hoci karta zákazníka vyzerá správne. Ak zákazník na tejto adrese nemá stálu
prevádzkareň, opravte túto adresu alebo fiškálnu pozíciu dokladu.

### Tovar v rámci EÚ za 0 % bez platného IČ DPH {#sale-eu-goods-no-vat-id}

Od 1. januára 2020 je identifikácia nadobúdateľa pre DPH v inom členskom štáte
hmotnou podmienkou oslobodenia (smernica 2018/1910, „Quick Fixes“). Pravidlo
hlási dodanie **tovaru** za 0 % do iného členského štátu, keď zákazník má:

- žiadne IČ DPH;
- číslo mimo EÚ;
- číslo štátu, z ktorého sa tovar odosiela;
- číslo, ktoré neprejde kontrolou kontrolnej číslice;
- číslo, ktoré VIES vyhodnotil ako neplatné.

Pravidlo sa týka len tovaru: služba podnikateľovi v inom členskom štáte nie je
oslobodené dodanie. Vývoz do tretích krajín sa nehlási. Číslo, ktoré len nikdy
nebolo overené vo VIES, hlási pravidlo VIES nižšie.

### Prefix IČ DPH nezodpovedá krajine {#partner-vat-prefix}

Prefix IČ DPH obchodného partnera označuje iný štát než jeho krajinu. Grécko
je **EL**, nikdy GR. **XI** (Severné Írsko) patrí len ku krajine Spojené
kráľovstvo. Hlási sa aj partner v inom členskom štáte, ktorého IČ DPH nemá
prefix. Čísla tuzemských partnerov bez prefixu sa nehlásia, keďže sa tam
často uvádza DIČ. Nehlási sa ani partner mimo EÚ s IČ DPH z EÚ: je to
spoločnosť registrovaná pre DPH v tom štáte.

### IČ DPH nepotvrdené vo VIES {#partner-vies}

Zákazník alebo dodávateľ z EÚ, s ktorým spoločnosť v období obchodovala a
ktorého IČ DPH VIES vyhodnotil ako neplatné, nikdy ho neoveril, alebo ho
naposledy potvrdil dávnejšie, ako spoločnosť pripúšťa. S modulom
[module:l10n_cssk_vies](module:l10n_cssk_vies) sa použije datovaný záznam
overení, overenie najbližšie pred koncom obdobia. Bez neho je k dispozícii len
príznak platnosti z VIES v Odoo, a ak žiadne overenie VIES nebeží, zistenie to
povie ako informáciu.

### Partner z EÚ bez krajiny {#partner-eu-no-country}

Obchodný partner s IČ DPH z EÚ a bez krajiny. Podania uvádzajú partnerov podľa
členského štátu a partnerovi bez krajiny nezodpovedá žiadna fiškálna pozícia.

### Faktúra dodávateľa z EÚ bez samozdanenej DPH {#purchase-eu-no-self-assessment}

Došlá faktúra od dodávateľa s IČ DPH iného členského štátu, ktorej riadky
nenesú žiadnu daň (SK § 69 ods. 2, 3 a 6; CZ § 108 odst. 2 a 3).

Niektoré také nákupy sa správne nesamozdaňujú: osobná doprava sa zdaňuje
tam, kde sa vykonáva (SK § 16 ods. 4, CZ § 10a), a hotel, palivo, diaľničná
známka či konferencia v zahraničí nesú DPH dodávateľa. Také riadky zaúčtujte
s **0 % daňou na vstupe** pre plnenia mimo predmetu tuzemskej DPH (v českej
účtovej osnove Odoo „0% NA“) a pravidlo ich neposudzuje, rovnako ako
oslobodený dovoz či nadobudnutie prostredníka v českom trojstrannom obchode.
Zaúčtované bez akejkoľvek dane vyzerajú presne ako zabudnuté samozdanenie;
zamietnite ich s týmto dôvodom. Na skutočných údajoch boli také nákupy 3 zo 7
zistení, a preto pravidlo zostáva v kontrole obdobia.

### Daň bez daňových značiek {#tax-no-tags}

Daň použitá v období, ktorej riadky rozdelenia nenesú žiadnu daňovú značku.
Pravidlo hlási daň bez značky na faktúrach, na dobropisoch alebo na oboch.
Daňové výkazy Odoo vyberajú položky denníka podľa značky, takže taká daň v
priznaní chýba.

Daň 0 % na nákupe bez značiek sa nehlási: nákupy mimo predmetu dane sa
oprávnene nevykazujú a česká účtová osnova Odoo tak dodáva svoju daň
„0 % NA“. Po doplnení značiek treba preznačiť aj zaúčtované položky denníka.

### Fiškálne pozície v nesprávnom poradí {#fpos-order}

Odoo 19 použije **prvú** automatickú fiškálnu pozíciu, ktorá zodpovedá, podľa
poradia; Odoo 18 uprednostňovalo pozíciu, ktorá vyžaduje IČ DPH. Dva druhy
zistení:

- pozícia, ktorú predchádzajúca vždy predbehne. Najhorší prípad je pozícia pre
  spotrebiteľov z EÚ pred pozíciou pre podnikateľov z EÚ: každý podnikateľ
  potom platí tuzemskú DPH;
- automatická pozícia pre EÚ, ktorá mapuje predaj na 0 % bez požiadavky na
  IČ DPH, čím oslobodenie dostanú aj spotrebitelia.

### Dátum zdaniteľného plnenia nesedí s ostatnými dátumami {#supply-date-mismatch}

Dátum zdaniteľného plnenia (deň dodania) určuje obdobie DPH pri predaji.
Pravidlo ho porovnáva s ostatnými dátumami odberateľských faktúr a dobropisov;
ak nie je zadaný, platí dátum vystavenia.

| Čo nájde | Úroveň |
|---|---|
| Dátum zdaniteľného plnenia v neskoršom mesiaci než dátum vystavenia. Typické pre české spoločnosti: Odoo doplní dnešný dátum aj na faktúru zadanú neskôr so skorším dátumom. | Upozornenie |
| Dátum zdaniteľného plnenia v skoršom mesiaci a faktúra vystavená viac než 15 dní po konci toho mesiaca. | Upozornenie |
| Dátum dodania v inom mesiaci než dátum zdaniteľného plnenia. | Upozornenie |
| Faktúra vystavená v prvých dňoch mesiaca (predvolene 5, určíte v Nastaveniach) a nič neukazuje, kedy sa plnenie uskutočnilo. | Upozornenie; po odoslaní faktúry informácia |
| Dátum zdaniteľného plnenia chýba a dátum účtovania je v inom mesiaci než dátum vystavenia. | Upozornenie |
| Plnenie predchádzajúceho mesiaca fakturované v týchto 15 dňoch. Je to bežné; ak ho potvrdzuje dátum dodania, neuvedie sa vôbec. | Informácia |
| Dodanie v iný deň toho istého mesiaca: obdobie DPH je správne, uvedený dátum nie. | Informácia |

Dátum dodania sa neporovnáva pri dobropisoch a pri daňových dokladoch k
prijatým zálohám, ktorých dátumom je deň platby. Dodávateľské faktúry (majú [vlastnú kontrolu mesiaca](#bill-supply-other-month)) a
doklady s vyplneným poľom **Deklarované obdobie DPH** sa tu nekontrolujú. Objednávka dodaná po častiach má na každej faktúre dátum prvej
dodávky, nález na nej preto nemusí byť správny: zamietnite ho s
odôvodnením. Pravidlo funguje pri kontrole obdobia a na paneloch pripravenosti
priznania k DPH a kontrolného výkazu a zobrazuje sa aj na faktúre.

**Prvé dni mesiaca.** Faktúra vystavená 3. decembra často účtuje to, čo sa
dodalo v novembri. Kontrola sa na to opýta, keď je dátum zdaniteľného plnenia
prázdny alebo ho doplnilo Odoo. Ak sa plnenie uskutočnilo v predchádzajúcom
mesiaci, zadajte jeho deň; ak nie, zamietnite zistenie s dôvodom. Faktúry s
dátumom dodania alebo s dátumom plnenia, ktorý niekto zvolil, sa netýka.

Upozornenie sa objaví po **uložení** faktúry. Ak novú faktúru vyplníte a hneď
kliknete na *Potvrdiť*, uvidíte ho na potvrdenej faktúre, ešte pred odoslaním.

## Účtovné kontroly {#accounting}

Zo zoznamu najčastejších chýb od účtovníčky. Pokazia účtovníctvo, nie podanie
k DPH, okrem dvoch kontrol daní na riadkoch, ktoré sú kontrolami DPH a
uvádzajú ich panely daňového priznania a kontrolného výkazu.

### Účet pohľadávok alebo záväzkov nesprávneho typu {#partner-account-type}

Kontakt, s ktorým spoločnosť v období obchodovala, alebo predvolený účet
spoločnosti pre kontakty, má účet pohľadávok, ktorý nie je typu
**Pohľadávka**, alebo účet záväzkov, ktorý nie je typu **Záväzok**. Výber na
kontakte ponúka len správny typ, ale import alebo účet, ktorému sa typ neskôr
zmenil v účtovnej osnove, prejde. Odoo 19 potom odmietne uložiť novú faktúru
pre kontakt so správou, ktorá príčinu nepomenuje („Každá položka denníka na
účte pohľadávok musí mať dátum splatnosti a naopak.“), a doklady zaúčtované
pred zmenou sú uhradené. Prázdne pole sa nehlási: kontakt preberá predvolený
účet spoločnosti. Len v kontrole obdobia.

### Faktúra uhradená hneď po zaúčtovaní {#invoice-no-receivable}

Faktúra alebo prijatá faktúra s nenulovou sumou, ktorej suma na úhradu nie je
na účte pohľadávok ani záväzkov, alebo ktorá riadok so sumou na úhradu nemá
vôbec. Odoo počíta, čo zostáva uhradiť, len na týchto účtoch, takže doklad je
po zaúčtovaní hneď **Uhradený**, a ak si to účtovník nevšimne, nepôjde na
úhradu ani do upomienok. Vznikne zmenou typu účtu po zaúčtovaní alebo
importom. Na upozornení sa kontroluje aj návrh.

### Riadok faktúry bez dane {#line-no-tax}

Riadok faktúry alebo prijatej faktúry bez akejkoľvek dane v spoločnosti, ktorá
je platiteľom DPH: nedostane sa do žiadneho riadku daňového priznania ani
kontrolného výkazu. „Žiadna daň na produkte alebo chybná daň na produkte =
faktúra, ktorá nejde do DP, alebo ide do zlého riadku.“ Plnenie, ktoré naozaj
nie je predmetom DPH (letenka, hotel alebo palivo v zahraničí, zahraničná DPH
dodávateľa), alebo oslobodené plnenie má **0 % daň** pre takéto plnenie, nie
prázdne pole dane. Nehlásia sa:
riadky s nulovou sumou; rozdiel zo zaokrúhlenia zaúčtovaný ako riadok (bez
produktu, najviac pol centa na riadok a dva centy, ako ho pridá AI
vyťažovanie faktúr); záloha alebo jej odpočet (záporný riadok bez produktu);
riadky na účte pohľadávok alebo záväzkov (zápočet); a prijatá faktúra od
dodávateľa, ktorého údaje označujú ako neplatiteľa DPH (nižšie). Spoločnosť sa považuje za
platiteľa, ak má IČ DPH; s modulom
[module:l10n_sk_vat_registration](module:l10n_sk_vat_registration) alebo
[module:l10n_cz_vat_registration](module:l10n_cz_vat_registration) rozhoduje
zaznamenaná registrácia a jej dátum.

### Dodávatelia, ktorí nie sú platiteľmi DPH {#bill-vat-from-non-payer}

Živnostník pod hranicou registrácie fakturuje bez DPH: nie je čo odpočítať ani
čo vykázať. S modulom [module:l10n_cssk_core](module:l10n_cssk_core) možno
fiškálnu pozíciu označiť ako **Partner nie je platiteľ DPH**; pri automatickom
určení sa potom použije len pre kontakt **bez** IČ DPH. Slovenská účtová
osnova ([module:l10n_sk_vat_return](module:l10n_sk_vat_return)) prináša
pozíciu „Tuzemsko – neplatiteľ DPH“, ktorá mapuje každú tuzemskú daň na vstupe
na **0 % NEPL**, 0 % daň bez riadkov priznania, takže bežná nákupná daň
produktu dá správny výsledok sama. Prijatá faktúra s touto pozíciou alebo od
dodávateľa, pri ktorom štátny register
([module:l10n_cssk_registry_verify](module:l10n_cssk_registry_verify)) nenašiel
registráciu pre DPH, sa pre riadky bez dane nehlási. Samotné pravidlá
chýbajúce IČ DPH nikdy nečítajú ako „neplatiteľ“, lebo rovnako často je to
číslo, ktoré nikto nezadal. Automatická pozícia áno: platiteľ bez IČ DPH na
kontakte ju dostane a príde o odpočet, preto majte čísla vyplnené (overenie
v registri ich doplní).

**Odpočet DPH od dodávateľa, ktorý nie je platiteľom** hlási takú faktúru, keď
riadok aj tak odpočítava DPH: odpočítať možno len daň, ktorú fakturoval
platiteľ (§ 49 ods. 1, § 51 ods. 1 písm. a) ZDPH; CZ § 72 odst. 1, § 73
odst. 1 ZDPH). Buď je daň zlá, alebo sa dodávateľ medzitým zaregistroval.

### Faktúra od platiteľa zaúčtovaná ako od neplatiteľa {#bill-non-payer-fpos-vat-payer}

Opačný prípad: prijatá faktúra s pozíciou pre neplatiteľov od dodávateľa, ktorý
má IČ DPH alebo ho register ukázal ako registrovaného (pri českom kontakte
rozhoduje len register: české DIČ má aj neplátca). Pozícia bola nastavená
ručne alebo kontakt dostal IČ DPH neskôr; DPH z faktúry sa neodpočíta.

### Daň sa líši od tej, ktorú navrhuje Odoo {#line-tax-overridden}

Riadok s produktom, ktorého dane nie sú tie, ktoré Odoo samo vypočíta z
produktu a fiškálnej pozície dokladu (výpočet za tlačidlom **Aktualizácia
daní a účtov**). Buď je chybné nastavenie a Odoo bude chybnú daň navrhovať
ďalej, alebo bola daň prepísaná ručne a Odoo malo pravdu. Posudzuje sa len
tam, kde má produkt vlastnú daň pre danú stranu dokladu: produkty bez
vlastnej nákupnej dane by boli len šum. Riadky bez produktu, riadky bez
akejkoľvek dane (tie hlási pravidlo vyššie) a riadky záloh sa nehlásia.
Zaúčtovaný doklad sa porovnáva s tým, čo Odoo navrhuje dnes, takže zmena
fiškálnej pozície alebo dane produktu po zaúčtovaní sa prejaví aj na
starších dokladoch: práve toto nastavenie treba preveriť, ale kontrola
starého obdobia je preto dlhá. Daň, ktorá účtuje a vykazuje presne ako navrhnutá (rovnaká sadzba, účty, daňové mriežky aj zákonné nastavenia, líši sa len názvom alebo rozsahom služba / tovar, napríklad „23%“ a „23% S“), sa nehlási: riadok nie je chybný.

### Platba nespárovaná s faktúrou {#payment-unmatched}

Platba alebo riadok bankového výpisu ponechaný celý alebo z časti na účte
pohľadávok alebo záväzkov (311 / 321), hoci ten istý partner má otvorenú
faktúru, s ktorou by sa dal spárovať: saldokonto nesedí. Automatické párovanie
v Odoo 19 to robí, keď platba nepríde v 100 % výške. Spárovať faktúru
čiastočne je správne a zvyšok zostane otvorený na faktúre; nechať platbu
vedľa nej je chyba. Taký riadok bez partnera sa hlási vždy; platba, ku ktorej
nie je čo spárovať (záloha), nie. Funguje s párovaním Odoo aj OCA. Len v
kontrole obdobia.

### Faktúra zaúčtovaná v neskoršom mesiaci než jej plnenie {#bill-supply-other-month}

Dodávateľská faktúra alebo dobropis, ktorých účtovný dátum je v neskoršom
mesiaci než dátum zdaniteľného plnenia. Ak dátum plnenia nie je zadaný, platí
dátum faktúry. Hlavná kniha aj výkaz ziskov a strát sa riadia účtovným dátumom,
takže novembrová služba fakturovaná 5. decembra je v nich
decembrovým nákladom. Na konci roka je náklad v nesprávnom roku.

Kontrola dátum sama nemení, lebo ten určuje aj obdobie odpočítania DPH, ak
spoločnosť nemá nastavené, že sa riadi dátumom zdaniteľného plnenia. Ďalší
postup závisí od toho, kedy faktúra prišla:

- **Včas na odpočítanie DPH v mesiaci plnenia:** nastavte účtovný dátum do
  tohto mesiaca. Náklad aj odpočítanie sú potom v ňom.
- **Neskôr:** nastavte účtovný dátum do mesiaca plnenia a do poľa
  **Deklarované obdobie DPH** zadajte neskoršie obdobie. Naše priznanie k DPH
  a kontrolný výkaz sa týmto poľom riadia, daňové výkazy samotného Odoo nie.
- **Také sumy časovo nerozlišujete:** zamietnite zistenie s dôvodom.

Keď je mesiac plnenia zamknutý, faktúra sa doň zaúčtovať nedá. Zistenie je
potom len informáciou: uvedie ho kontrola obdobia a na faktúre sa upozornenie
nezobrazí. Vynechávajú sa faktúry, na ktorých má každý riadok obdobie služby,
lebo náklad sa rozloží podľa neho, a daňové doklady k zaplateným zálohám.

### Prijaté faktúry voči nákupnej objednávke {#purchase}

[module:l10n_cssk_guardrails_purchase](module:l10n_cssk_guardrails_purchase)
sa nainštaluje sám s modulmi Nákup a Sklad a pridá dve kontroly faktúr
vytvorených z nákupnej objednávky: vyfakturované viac, než bolo prijaté („po
spárovaní PO a faktúry nedosiahne množstvo a čiastky na faktúru: tovar nie je
prijatý“), a jednotková cena iná než na objednávke.

## Adaptéry pre podania {#adapters}

Niektoré chyby sa ukážu len voči tomu, kto podanie zostavuje. Adaptér vypíše
doklady, ktoré vyzerajú, že do podania patria, ale nie sú v ňom, aj s dôvodom:

- [module:l10n_cssk_guardrails_ec_summary](module:l10n_cssk_guardrails_ec_summary)
  pre náš súhrnný výkaz (nainštaluje sa sám spolu s ním);
- [module:l10n_cz_reports_guardrails](module:l10n_cz_reports_guardrails) pre
  české výkazy Odoo Enterprise (souhrnné a kontrolní hlášení);
- [module:l10n_cssk_guardrails_3way_match](module:l10n_cssk_guardrails_3way_match),
  aby sa kontroly nákupu riadili trojcestným párovaním Odoo Enterprise.

## Na paneloch pripravenosti podaní {#filing-panels}

Každé pravidlo uvádza podania, ktoré jeho chyba pokazí (**Podania** na pravidle). Panel pripravenosti každého nášho podania vypíše po jednom riadku na pravidlo, čo tieto pravidlá nájdu v spoločnosti a období podania, s počtom dotknutých záznamov a odkazom na ne:

| Pravidlo | Priznanie k DPH | Kontrolný výkaz | Súhrnný výkaz |
|---|---|---|---|
| Tuzemská DPH fakturovaná podnikateľovi z EÚ | áno | áno | |
| Tovar v rámci EÚ za 0 % bez platného IČ DPH | áno | | áno |
| Prefix IČ DPH nezodpovedá krajine | | áno | áno |
| IČ DPH nepotvrdené vo VIES | | | áno |
| Partner z EÚ bez krajiny | áno | | áno |
| Faktúra dodávateľa z EÚ bez samozdanenej DPH | áno | áno | |
| Daň bez daňových značiek | áno | | |
| Fiškálne pozície v nesprávnom poradí | áno | | áno |
| Riadok faktúry bez dane | áno | áno | |
| Daň sa líši od tej, ktorú navrhuje Odoo | áno | áno | |

Ostatné účtovné kontroly pokazia účtovníctvo, nie podanie, a žiadny panel ich neuvádza. Výsledky sú aktuálne; zamietnuté zistenia, pravidlá vypnuté pre spoločnosť a poznámky druhu *info* sa vynechajú. Každý riadok je len upozornenie: export neodmietne nič, čo predtým prijal. Prácu robí malý modul pre každé podanie a nainštaluje sa sám:

- [module:l10n_cssk_guardrails_vat_return](module:l10n_cssk_guardrails_vat_return) pre daňové priznanie k DPH;
- [module:l10n_cssk_guardrails_kv_kh](module:l10n_cssk_guardrails_kv_kh) pre kontrolný výkaz (KV DPH / KH);
- [module:l10n_cssk_guardrails_ec_summary](module:l10n_cssk_guardrails_ec_summary) pre súhrnný výkaz, ktorý tam uvádza aj svoje dve pravidlá.

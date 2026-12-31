---
title: Elektronická fakturácia Peppol (BIS Billing 3.0)
summary: Odosiela faktúry a dobropisy odberateľom ako elektronické faktúry Peppol BIS Billing 3.0, z prijatých elektronických faktúr vytvára koncepty dodávateľských faktúr a spracúva obchodné odpovede — cez ktoréhokoľvek nainštalovaného poskytovateľa EDI.
verified: 19.0.1.17.0
---

## Na čo slúži {#purpose}

**Peppol** je európska sieť na výmenu elektronických faktúr. Spoločnosť sa do nej
pripája cez **prístupový bod** (poskytovateľa služieb Peppol) a v sieti ju
nájdu podľa jej **Peppol adresy** — kódu schémy a identifikátora, napríklad
`0245:2020123456` pre slovenskú spoločnosť identifikovanú podľa DIČ. Samotná
faktúra je súbor **Peppol BIS Billing 3.0**: XML vo formáte UBL 2.1 podľa
európskej normy EN 16931.

Modul rieši všetko okolo dokladu a nič okolo prenosu:

- pri každej faktúre a dobropise odberateľovi rozhodne, či odíde ako
  **elektronická faktúra, alebo ako PDF**, a povie prečo
  ([smerovanie](#routing));
- vytvorí súbor BIS 3.0 vlastným generátorom Odoo a odovzdá ho
  nainštalovanému poskytovateľovi ([odoslanie](#sending));
- ukáže, čo sa s ním stalo ([stavy](#messages));
- z prijatých elektronických faktúr a dobropisov vytvorí **koncepty
  dodávateľských faktúr** ([prijímanie](#receiving));
- zaznamená **odpovede** odberateľov a umožní odpovedať dodávateľom
  ([odpovede](#responses)).

Prenos — pripojenie k prístupovému bodu — zabezpečuje modul poskytovateľa:

| Prístupový bod | Modul |
|---|---|
| ePošťák | [module:edi_epostak_peppol](module:edi_epostak_peppol) |
| Editel eXite | `edi_editel_peppol` |
| GRiT Orion | `edi_grit_peppol` |

Modul **nepoužíva** službu Peppol od Odoo (`account_peppol`). Ak je
nainštalovaná tiež, tú istú faktúru nikdy neodošlú obe a registrácia v Odoo je
zatvorená pre spoločnosť, ktorá posiela elektronické faktúry cez poskytovateľa —
pozri [služba Peppol od Odoo](#odoo-peppol).

Pre slovenské faktúry nainštalujte aj
[module:l10n_sk_ubl_bis3](module:l10n_sk_ubl_bis3). Ten identifikuje
slovenské subjekty podľa DIČ a zapíše variabilný symbol do súboru tam, kde ho
hľadá banka platiteľa; tento modul jeho generátor použije automaticky.

## Právny rámec {#legal}

**Slovensko.** Všetky odkazy sú na [zákon o DPH](law:sk/2004/222).

- **Do 31. decembra 2026** možno elektronickú faktúru vydať len so súhlasom
  príjemcu —
  [§ 71 ods. 1 písm. b)](law:sk/2004/222#paragraf-71.odsek-1.pismeno-b).
  Len pre rok 2026 [§ 85o ods. 21 a 22](law:sk/2004/222#paragraf-85o.odsek-22)
  súhlas nevyžadujú pri faktúre v dátovej štruktúre podľa európskej normy,
  ktorú platiteľ zasiela **doručovacou službou** tuzemskej zdaniteľnej osobe
  (alebo nezdaniteľnej právnickej osobe so sídlom v tuzemsku), ktorá si
  zabezpečila, že ju doručovacou službou prijme — okrem plnení oslobodených
  podľa § 28 až 43 a 47 a zjednodušených faktúr.
- **Od 1. januára 2027** je elektronická fakturácia **povinná**. Podľa § 85o
  ods. 2 a 3 v znení účinnom od toho dňa platiteľ, ktorý dodá tovar alebo
  službu s miestom dodania v tuzemsku zdaniteľnej osobe so sídlom, miestom
  podnikania, prevádzkarňou alebo bydliskom v tuzemsku alebo nezdaniteľnej
  právnickej osobe so sídlom v tuzemsku, alebo prijme platbu pred takým
  dodaním, je povinný vyhotoviť elektronickú faktúru; neplatí to pri
  plneniach oslobodených podľa § 28 až 43 a 47 a pri zjednodušenej faktúre.
  Vyhotovenie nepodlieha súhlasu príjemcu, zaslanie inak než doručovacou
  službou áno. Elektronickou faktúrou je podľa ods. 4 doklad s náležitosťami
  podľa § 74 ods. 1 vo formáte umožňujúcom automatizované spracovanie a v
  dátovej štruktúre podľa technickej normy pre elektronickú fakturáciu. Doklad,
  ktorý ju mení, musí byť tiež elektronickou faktúrou, uvádzať poradové číslo
  pôvodnej faktúry a ísť rovnakou cestou (ods. 5); lehota na vyhotovenie je
  pätnásť dní (ods. 6). Údaje z faktúry sa oznamujú finančnému riaditeľstvu
  prostredníctvom doručovacej služby a povinnosť je splnená odovzdaním faktúry
  doručovacej službe (ods. 9 až 11). Elektronické faktúry sa uchovávajú desať
  rokov (ods. 15). Tá istá novela dopĺňa **§ 71 ods. 5**: kto je povinný
  vyhotovovať elektronické faktúry, musí ich vedieť zaslať aj prijať
  doručovacou službou, a každý tuzemský príjemca takých plnení ich musí vedieť
  doručovacou službou prijať. Dnes platné úplné znenie tieto ustanovenia ešte
  neobsahuje; odkaz vedie na [§ 85o](law:sk/2004/222#paragraf-85o) v
  súčasnom znení. Podľa § 85o ods. 1 je tento režim prechodný, od
  1. januára 2027 do 30. júna 2030.
- **Doručovaciu službu** poskytuje certifikovaný poskytovateľ zapísaný v
  evidencii, ktorú vedie finančné riaditeľstvo
  ([§ 76a](law:sk/2004/222#paragraf-76a)). Či je ním váš prístupový bod,
  musí potvrdiť poskytovateľ, nie Odoo.

**Česko.** Všeobecná povinnosť elektronickej fakturácie neexistuje; daňový
doklad môže mať elektronickú podobu len so súhlasom odberateľa
([§ 26 odst. 3 zákona o DPH](law:cz/2004/235)). Český národný formát ISDOC
opisuje [module:account_edi_isdoc](module:account_edi_isdoc).

**Európska únia.** Smernica 2014/55/EÚ o elektronickej fakturácii vo verejnom
obstarávaní ukladá verejným obstarávateľom prijímať a spracúvať faktúry podľa
európskej normy elektronickej fakturácie (EN 16931) v niektorej z jej
syntaxí (čl. 7). Peppol BIS Billing 3.0 je špecifikácia normy EN 16931 v
syntaxi UBL.

## Nastavenie {#setup}

1. **Nainštalujte a pripojte poskytovateľa**, napríklad
   [ePošťák](module:edi_epostak_peppol#setup).
2. **Nastavenia spoločnosti.** *Nastavenia → EDI*, blok **Peppol BIS3 (táto
   spoločnosť)**. Všetky nastavenia patria spoločnosti, v ktorej práve pracujete,
   takže slovenská spoločnosť môže fakturovať elektronicky a jej česká sesterská
   nie:

   | Nastavenie | Význam |
   |---|---|
   | Povoliť e-fakturáciu cez Peppol | Povolenie, nie rozhodnutie o smerovaní. Vypnuté: žiadna faktúra ani dobropis tejto spoločnosti neodíde cez Peppol, nech je na kontakte čokoľvek. Prijímanie sa to netýka. |
   | Peppol pre kontakty bez nastaveného odosielania faktúr | Len pre kontakty s prázdnym poľom *Odosielanie faktúr*; voľba na kontakte má vždy prednosť. **Len domácim firmám a verejnej správe (povinnosť od 2027)** alebo **Každému s Peppol adresou** (predvolené). Pozri [smerovanie](#routing). |
   | Automaticky odoslať cez Peppol pri zaúčtovaní faktúry | Každý zaúčtovaný doklad smerovaný na Peppol sa hneď vytvorí a zaradí do frontu. Vypnuté: odošlite ho tlačidlom **Poslať**. |
   | Denník pre prijaté Peppol faktúry | Prijaté dodávateľské faktúry a dobropisy sa tu vytvoria ako koncepty. Prázdne: prvý nákupný denník spoločnosti. |

   **Peppol Transport** v tom istom bloku (pre celú databázu) určí, ktorý
   poskytovateľ prenáša doklady, ak je nainštalovaných viac. Vtedy musí byť
   nastavený: ak je ich viac a nie je zvolený žiadny, cez Peppol neodíde
   nič a každá faktúra ukáže **zablokované** s týmto dôvodom. Pri jedinom
   poskytovateľovi na ňom nezáleží.
3. **Peppol adresa vašej spoločnosti.** Na kontakte spoločnosti, záložka
   *Fakturácia*, skupina *Zákaznícke faktúry*: **Peppol e-adresa (EAS)** a
   vedľa nej koncový bod. Slovenská spoločnosť používa schému **0245** so svojím
   **DIČ** (desať číslic) — nie IČ DPH (schéma 9950) a nie IČO; pozri
   [slovenský identifikátor Peppol](module:l10n_sk_ubl_bis3#participant).
4. **Peppol adresu každého odberateľa a dodávateľa** na rovnakom mieste.
5. **Odosielanie faktúr** na kontakte (tá istá skupina; Odoo ho mimo režimu
   vývojára skrýva, tento modul ho zobrazí) určuje, ako odberateľ faktúry
   dostáva. Voľba **elektronickou faktúrou (Peppol)** pošle cez Peppol každú
   jeho faktúru bez ohľadu na rozsah. Ak spoločnosť pracuje podľa slovenskej
   povinnosti a slovenská spoločnosť má nastavené niečo iné, kontakt zobrazí
   upozornenie, že od 1. 1. 2027 musia byť jej faktúry elektronické.
6. **Prístup.** Tlačidlo **Peppol odpoveď…** vidí
   skupina *EDI User*. Faktúru môže odoslať každý, kto ju smie upravovať:
   zaúčtovanie so zapnutým automatickým odosielaním aj **Odoslať a tlačiť**
   nevyžadujú žiadnu EDI skupinu, EDI správu systém zapíše za používateľa.

## Elektronická faktúra alebo PDF {#routing}

Každá faktúra a dobropis odberateľovi ukazuje, ako odíde: po zaúčtovaní
odznak v hlavičke formulára a hore v záložke *Ďalšie info* polia **Odoslané
ako** a **Dôvod**.

| Odoslané ako | Význam |
|---|---|
| Peppol e-faktúra | odíde cez Peppol |
| PDF | odíde obvyklou cestou (e-mail, tlač); Peppol sa neuplatní |
| Peppol, ale zablokované | mala by ísť cez Peppol, ale nemôže: chýba Peppol adresa |
| Neodoslané | neodchádza nič žiadnym kanálom: faktúru vyhotovuje odberateľ (samofakturácia) |

Pred všetkým, čo nasleduje, sa zisťuje **Výmena faktúr** na kontakte (pozri [EDI Base](module:edi_base#partners)). *Fakturuje odberateľ (samofakturácia)* → **Neodoslané**, bez ohľadu na nastavenie spoločnosti: faktúru vyhotovuje odberateľ vo vašom mene (§ 72 ods. 6 zákona o DPH), takže doklad odtiaľto by bol druhou faktúrou za to isté dodanie. *Len EDI správa* → **PDF**, nikdy elektronická faktúra; slovenský podnikateľ takto nastavený má na kontakte upozornenie, pretože samotná EDI správa povinnosť elektronickej faktúry nespĺňa. *Len elektronická faktúra (Peppol)* a *EDI správa aj elektronická faktúra* → **Peppol** bez ohľadu na rozsah, alebo **zablokované** bez Peppol adresy. Pri faktúre k EDI objednávke otvára **Odoslať** dialóg EDI; elektronická faktúra vtedy odíde spolu s EDI správou.

Rozhodnutie v tomto poradí:

1. Spoločnosť elektronickú fakturáciu nepovoľuje → **PDF**.
2. **Odosielanie faktúr** na kontakte je *elektronickou faktúrou (Peppol)* →
   **Peppol**, alebo **zablokované**, ak vaša spoločnosť či odberateľ nemá
   Peppol adresu.
3. Je to *Peppol* — služba Peppol od Odoo → z pohľadu tohto modulu **PDF**;
   odošle ju služba Odoo, takže faktúra nikdy neodíde cez dva prístupové body.
4. Je to čokoľvek iné, napríklad *e-mailom* → **PDF**.
5. Na kontakte nie je nič zvolené a rozsah je **slovenská povinnosť**:
   spoločnosť, ktorej daňová krajina nie je Slovensko alebo ktorá nemá IČ DPH
   (nie je platiteľom), odberateľ mimo Slovenska alebo odberateľ bez
   akéhokoľvek podnikateľského identifikátora — nie je spoločnosťou a nemá IČ DPH,
   IČO ani DIČ (považuje sa za spotrebiteľa) → **PDF**. Živnostník s IČO
   bez IČ DPH je podnikateľ: povinnosť sa týka každej zdaniteľnej osoby.
   Takisto faktúra, ktorej každý riadok je oslobodené plnenie (dane sú
   oslobodené alebo mimo DPH, pozri nižšie) → **PDF**.
6. Vaša spoločnosť nemá Peppol adresu → **zablokované**. Nemá ju odberateľ →
   pri slovenskej povinnosti **zablokované**, pri *každom odberateľovi s
   Peppol adresou* **PDF**.
7. Je nainštalovaných viac prenosov Peppol a **Peppol Transport** žiadny
   neurčuje → **zablokované**.
8. Inak → **Peppol**.

Pravidlo slovenskej povinnosti sleduje § 85o ods. 2 a 3 tak ďaleko, ako to
údaje kontaktu dovolia: platiteľ dodávajúci zdaniteľnej osobe (akémukoľvek
podnikateľovi, platiteľovi DPH aj neplatiteľovi) alebo nezdaniteľnej
právnickej osobe so sídlom na Slovensku. Oslobodené plnenie (§ 28 až § 43,
§ 47) vylúči podľa daní faktúry: keď sú dane každého riadku oslobodené (UBL
kategória *E*) alebo mimo DPH (*O*), faktúra ide ako PDF. Jediný zdaniteľný
riadok alebo riadok bez dane ju v povinnosti ponechá. Daň pre prenesenie
daňovej povinnosti, ktorú si vytvoríte sami, potrebuje príznak *Reverse
charge* alebo kategóriu *AE*, inak sa javí ako oslobodená. Tuzemský prenos
daňovej povinnosti (§ 69 ods. 12) je zdaniteľné plnenie a zostáva v nej, hoci
má tiež 0 %. Miesto dodania sa nesleduje. Zjednodušené faktúry sú pokladničné doklady, ktoré sa neodosielajú
nikdy. Ak zákon pre niektorého odberateľa vychádza inak, nastavte na jeho
kontakte **Odosielanie faktúr**.

## Odoslanie {#sending}

Zaúčtovaný doklad smerovaný na Peppol sa odošle jedným z dvoch spôsobov:

- **Automaticky pri zaúčtovaní**, ak je zapnuté *Automaticky odoslať cez
  Peppol pri zaúčtovaní faktúry*. Faktúra, ktorá by odišla, ale je
  zablokovaná, dostane v histórii riadok „Neodoslané cez Peppol: …“ s dôvodom;
  faktúra, ktorej súbor neprejde kontrolami Odoo, dostane rovnaký riadok
  s chybami a aktivitu *Peppol e-invoice not sent* pre svojho obchodníka.
  Faktúra zostane zaúčtovaná.
- Tlačidlom **Poslať** (dialóg Odoo na odoslanie). Spôsob **elektronickou
  faktúrou (Peppol)** je ponúknutý a zaškrtnutý; ak kontakt nemá zvolené
  *Odosielanie faktúr*, nahradí predvolený e-mail a spôsob služby Peppol od
  Odoo sa odškrtne. Zlyhanie sa ukáže v dialógu ako „Elektronickú faktúru sa
  nepodarilo odoslať“. Keď je e-faktúra v stave *Queued*, *Sent*
  alebo v produkcii *Done*, spôsob je neaktívny a uvádza „už zadané“ so
  stavom; e-mailom sa faktúra z dialógu dá poslať aj naďalej. Znova sa
  ponúkne po chybe, po stiahnutí e-faktúry a po doručení v testovacom
  prostredí. Hromadné alebo plánované odoslanie už odoslaný doklad preskočí
  a nepošle ho namiesto toho e-mailom.

Odoslanie vytvorí súbor BIS 3.0 generátorom podľa **formátu e-faktúry**
odberateľa, ak ide o formát Peppol, inak podľa formátu, ktorý Odoo pre
odberateľa navrhne — pre slovenského odberateľa s nainštalovaným modulom
[module:l10n_sk_ubl_bis3](module:l10n_sk_ubl_bis3) slovenským. Ak kontroly
pravidiel EN 16931 a Peppol v Odoo zlyhajú, nič sa neodošle a chyby sa
vypíšu. Inak vznikne odchádzajúca EDI správa so súborom, zaradí sa do frontu
poskytovateľa a do histórie sa zapíše riadok „Invoice odoslané cez Peppol:
… (vo fronte)“.

Každý doklad má **jednu** odchádzajúcu správu. Opätovné odoslanie ju použije
znova s novo vytvoreným súborom, cez prenos a v testovacom či produkčnom
režime platnom **teraz** — doklad, ktorý ste najprv skúšali v testovacom
prostredí, po prepnutí odíde do produkcie. Kým je správa v stave *Queued*
alebo *Sent*, opätovné odoslanie sa odmietne („already being sent“), a tiež
keď je v produkcii *Done* („already delivered“): doručená faktúra sa opravuje
dobropisom, nie druhým odoslaním.

**Prílohy.** Súbory, ktoré pridáte v dialógu *Poslať*, idú vo vnútri
elektronickej faktúry, rovnako ako doklady, ktoré modul pridáva ku každej
odoslanej faktúre (napríklad CMR k prepravnej objednávke), nech doklad odíde
ktorýmkoľvek z dvoch spôsobov. Vloží sa len typ súboru, ktorý Peppol
povoľuje — PDF, PNG, JPEG, CSV, XLSX a ODS; riadok v histórii uvedie, čo sa
priložilo a čo nie. Ide aj vlastné PDF faktúry, ako prvé, tak ako ho posiela
Peppol od Odoo; kde ešte neexistuje (odoslanie pri zaúčtovaní), vytlačí sa obvyklou zostavou faktúry a uloží sa k faktúre.
Kontakt bez nastaveného formátu elektronickej faktúry dostane zoznam príloh
v dialógu *Poslať* tiež a súbor, ktorý tam odoberiete, do elektronickej
faktúry nejde, rovnako ako do e-mailu. Doklad väčší, ako prístupový bod prijme (10 MB alebo
limit poskytovateľa — 22 MB pri ePošťáku), sa odmietne so správou, ešte
kým sa dostane k prístupovému bodu.

## Vrátenie do konceptu a zrušenie {#cancelling}

**Vrátiť do konceptu** a **Zrušiť** (aj vymazanie zaúčtovanej faktúry,
ktoré ju najprv vráti do konceptu) sa pozrú na e-faktúru dokladu:

- **Ešte neodišla** (*Ready* alebo *Queued*): stiahne sa — správa prejde do
  stavu *Cancelled* a faktúra to uvedie v chatteri. Fronta odosielania ju
  preskočí, takže odberateľ nedostane faktúru, ktorú ste vzali späť, ani
  verziu spred úpravy. Po opätovnom zaúčtovaní sa vygeneruje nový súbor a
  odošle sa ten.
- **Odovzdaná do siete** (*Sent* alebo *Done*, v produkcii): faktúra
  **zostane zaúčtovaná**: tlačidlo **Vrátiť do konceptu** sa nezobrazí a
  vrátenie iným spôsobom sa odmietne. Peppol nemá spôsob, ako
  doklad odvolať, odberateľ ho má alebo čoskoro mať bude; opravte ho
  **dobropisom**.
- **Zlyhala** (*Error*): vrátenie je povolené. Chyba, ktorá sa k prístupovému
  bodu nedostala (a ktorú by opakovaný pokus ešte mohol odoslať), sa stiahne
  ako zaradená, text chyby zostane; tá, ktorú prístupový bod prevzal a potom
  zlyhala, zostane ako záznam. Po opätovnom zaúčtovaní sa odošle nanovo.
- Doklad odoslaný z **testovacieho** prostredia nikomu neprišiel a nič
  neblokuje. Ak bol ešte v stave *Sent*, vrátenie ho označí ako *Cancelled*,
  takže faktúru možno hneď znova zaúčtovať a odoslať.

Ak sa e-faktúra práve v tej chvíli odosiela, vrátenie sa odmietne so
správou, že sa práve odosiela; skúste to o chvíľu znova. Odosielanie navyše
tesne pred odoslaním faktúru ešte raz skontroluje: e-faktúra, ktorej
faktúra už nie je zaúčtovaná, sa namiesto odoslania zruší.

## Stavy {#messages}

Na faktúre:

| Pole | Ukazuje |
|---|---|
| Peppol stav | stav poslednej odchádzajúcej správy: *Ready*, *Queued*, *Sent*, *Error*, *Done*, *Cancelled* (pozri [stavy](module:edi_base#states)); červený pri *Error*, zelený pri *Done*, modrý, kým je na ceste |
| Peppol odpoveď o doručení | poslednú odpoveď siete na úrovni správy (MLR) v tvare „kód — popis“ |
| Peppol odpoveď na faktúru | poslednú obchodnú odpoveď odberateľa, napríklad *Akceptované* alebo *Zamietnuté* |
| Dôvod Peppol odpovede | dôvod, ktorý k nej odberateľ uviedol |
| Odoslaná Peppol odpoveď | na dodávateľskej faktúre: poslednú odpoveď, ktorú ste poslali dodávateľovi |

Vlastné *Odoslané* faktúry (v Odoo „doklad bol vystavený“) nie je výsledok Peppol: nastaví sa po priložení PDF a zostane aj vtedy, keď doručenie zlyhá, rovnako ako pri vlastnom Peppol modulu Odoo. Výsledok ukazuje Peppol stav, a keď sa správa zmení na *Done* alebo *Error*, chatter faktúry to raz uvedie — doručená do prístupového bodu odberateľa, alebo nedoručená, s dôvodom od poskytovateľa.

Používatelia účtovníctva vidia tieto odznaky aj bez skupiny EDI. Členovia
skupín EDI majú navyše záložku **Peppol EDI správy** so všetkými správami
dokladu — elektronickou faktúrou, prijatými a odoslanými odpoveďami — a
každá správa odkazuje späť cez pole **Peppol doklad**.

Čo dokazujú *Sent* a *Done*, závisí od prístupového bodu. Pri ePošťáku je
*Sent* prevzatie na prenos a *Done* doručenie do prístupového bodu príjemcu —
pozri [stav doručenia](module:edi_epostak_peppol#statuses).

## Prijímanie elektronických faktúr {#receiving}

Poskytovateľ vyzdvihuje doklady adresované na vašu Peppol adresu (spoločné
kroky pozri v [prijímaní](module:edi_base#receiving)). Pri faktúre alebo
dobropise Peppol:

- vznikne **koncept dodávateľskej faktúry** — z dobropisu dodávateľský
  dobropis — v *Denníku pre prijaté Peppol faktúry* alebo v prvom nákupnom denníku
  spoločnosti; dodávateľa, riadky, dane a sumy vyplní štandardný import UBL
  v Odoo;
- súbor XML sa priloží k faktúre;
- faktúra sa **nikdy nezaúčtuje automaticky**; skontrolujte ju ako každú inú;
- dodávateľ je ten, ktorého Odoo nájde podľa IČ DPH, Peppol adresy, bankového
  účtu, e-mailu, telefónu alebo názvu; ak taký nie je, Odoo založí kontakt
  z údajov dokladu. Správa ukazuje dodávateľa z faktúry v poli *Partner*
  a prejde do stavu *Done*;
- čo kontaktu dodávateľa **chýba**, sa doplní z dokladu: adresa (len ak
  kontakt nemá žiadnu), krajina, IČO, Peppol adresa, e-mail, telefón
  a *Spoločnosť*. Nič vyplnené sa nemení a poznámka na kontakte uvedie, čo
  pribudlo. Peppol adresa, ktorú už má iný kontakt, sa neprenesie.

Nič nezostane bez vysvetlenia:

| Čo sa stalo | Čo uvidíte | Čo urobiť |
|---|---|---|
| Dodávateľ sa nerozpoznal a kontakt nevznikol | Faktúra existuje bez dodávateľa; správa je *Done* s upozornením, ktoré dodávateľa pomenuje, a na faktúre je úloha *Vyberte dodávateľa* | Vyberte dodávateľa na faktúre; upozornenie zmizne |
| Odoo nedokázalo doklad načítať | Správa je v stave *Error* s dôvodom; jej koncept faktúry je prázdny | Odstráňte príčinu a stlačte **Reprocess**: doplní sa tá istá faktúra. Faktúra, ktorú ste medzitým vyplnili ručne, zostane, ako je |
| Načítanie sa prerušilo (reštart servera, časový limit) | Správa zostane v stave *Received* | Nič: vyzdvihnutie najskôr o 30 minút ju spracuje znova, najviac trikrát, potom správa prejde do stavu *Error* |
| ePošťák doručil niečo, čo nie je doklad Peppol | Správa je v stave *Error* a povie, čo to je | Stiahnite *XML Attachment* a vybavte ho ručne |

Už prijatý doklad sa preskočí (a potvrdí sa, takže ho poskytovateľ prestane
doručovať) len vtedy, keď sa s uloženou správou zhoduje jeho číslo, druh
(faktúra, dobropis, odpoveď), koncový bod odosielateľa aj koncový bod
príjemcu. Faktúry dvoch dodávateľov s rovnakým číslom, faktúra a dobropis s
rovnakým číslom či faktúry jedného dodávateľa dvom vašim spoločnostiam sú
preto samostatné doklady. Doklad, pri ktorom sa nedá prečítať koncový bod
odosielateľa, sa uloží vždy.

## Obchodné odpovede {#responses}

Peppol prenáša dva druhy odpovedí, obe ako doklad *ApplicationResponse*:

- **odpoveď na úrovni správy (MLR)** — technická: či prijímajúci systém súbor
  prijal;
- **odpoveď na faktúru** (*Invoice Response*) — obchodná: čo s faktúrou robí
  kupujúci.

Kódy stavov:

| Kód | Význam |
|---|---|
| AB | Potvrdené prijatie |
| IP | V spracovaní |
| UQ | Sporné — čaká sa na odpoveď |
| CA | Podmienečne akceptované |
| AP | Akceptované |
| RE | Zamietnuté |
| PD | Zaplatené |

**Odpovede odberateľov.** Prijatá odpoveď sa spáruje s vašou faktúrou alebo
dobropisom podľa čísla dokladu, na ktorý odkazuje, v rámci tej istej
spoločnosti. MLR vyplní *Peppol odpoveď o doručení*; odpoveď na faktúru
vyplní *Peppol odpoveď na faktúru* a *Dôvod Peppol odpovede*; obe zapíšu
riadok do histórie. Odpoveď na doklad, ktorý Odoo nepozná, sa uloží ako
správa, označí sa za vybavenú a s ničím sa neprepojí.

**Vaša odpoveď dodávateľovi.** Na dodávateľskej faktúre, ktorá prišla cez
Peppol (obe strany majú Peppol adresu), otvorí **Peppol odpoveď…** dialóg:

| Pole | Účel |
|---|---|
| Odpoveď | kód stavu z tabuľky; predvolené *Zamietnuté* |
| Dôvody | kódované dôvody, napr. *PRI — Prices incorrect*, *QTY — Quantity incorrect*, *REF — References incorrect* |
| Požadované akcie | čo má dodávateľ urobiť, napr. *NCR — Issue a credit note*, *NIN — Issue a new invoice*, *PIN — Provide additional information* |
| Poznámka | voľný text pre dodávateľa |

Pri *Zamietnuté*, *Sporné* a *Podmienečne akceptované* je dôvod alebo
poznámka povinná. Odpoveď odíde cez poskytovateľa, faktúra ukáže **Odoslaná
Peppol odpoveď** a história ju zaznamená. Nič sa neposiela automaticky — pri
zaúčtovaní ani úhrade faktúry žiadna odpoveď nevznikne.

## Služba Peppol od Odoo {#odoo-peppol}

Od decembra 2026 Odoo inštaluje svoju službu Peppol (`account_peppol`) aj pre
slovenské spoločnosti; potrebuje ju slovenský modul elektronickej fakturácie od
Odoo (`l10n_sk_peppol`). Jej tlačidlo *Aktivovať Peppol* v *Nastavenia →
Fakturácia → Elektronická fakturácia* zaregistruje spoločnosť v Odoo ako jej
prístupovom bode.

Peppol adresa môže byť zaregistrovaná **iba v jednom prístupovom bode**.
Spoločnosť, ktorá má zapnuté *Povoliť e-fakturáciu cez Peppol* a nainštalovaný
prenos, je zaregistrovaná u tohto poskytovateľa. Keď sú nainštalované oba
moduly, nainštaluje sa sám
[module:edi_base_peppol_account_peppol](module:edi_base_peppol_account_peppol)
a pre takú spoločnosť:

- nahradí tlačidlo *Aktivovať Peppol* riadkom s menom poskytovateľa;
- na každú inú cestu do registrácie v Odoo (výzvy v dialógu *Odoslať*,
  opätovnú registráciu) odpovie touto správou namiesto registračného formulára;
- odmietne samotnú registráciu a nedovolí spoločnosti, ktorá už cez Odoo
  posiela, začať tam aj prijímať.

Ak chcete spoločnosť presunúť do služby Odoo, najprv jej vypnite *Povoliť
e-fakturáciu cez Peppol*. Spoločnosť s vypnutým prepínačom necháva modul
úplne na Odoo.

Smerovanie ich drží oddelene aj pri každej faktúre: kontakt, ktorého
*Odosielanie faktúr* je *Peppol* od Odoo, odošle Odoo, nikdy nie tento modul
(pozri [smerovanie](#routing)).

## Obmedzenia {#limitations}

- Prijatý doklad, pri ktorom sa nedá prečítať koncový bod odosielateľa, sa
  uloží pri každom doručení, takže jeho opätovné doručenie sa objaví ako druhá
  správa.
- Pravidlo slovenskej povinnosti je priblížením (pozri
  [smerovanie](#routing)).
- Odosielajú sa len faktúry a dobropisy odberateľom. Prijaté elektronické
  faktúry sú koncepty; Odoo na ne neodpovedá správou MLR.
- Jeden prenos Peppol slúži celej databáze; nemôže sa líšiť podľa
  spoločnosti.

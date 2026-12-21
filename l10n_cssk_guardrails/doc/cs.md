---
title: CZ/SK zákonné kontroly
summary: Najde doklady, partnery a nastavení, kvůli kterým by slovenské nebo české podání k DPH nebo účetnictví vyšlo chybně, dřív než to ukáže samotné podání, a řekne, který záznam a proč.
verified: 19.0.1.7.0
---

## K čemu slouží {#purpose}

Chyba v kmenových údajích nebo v dokladu se obvykle projeví, až když podání
vyjde chybně nebo prázdné. Faktura je tou dobou už zaúčtovaná i odeslaná a nic
neřekne, který záznam chybu způsobil. Typické případy:

- souhrnné hlášení je prázdné, přestože faktur do EU jsou desítky;
- přiznání k DPH vychází nulové, protože daně nemají daňové štítky;
- po přechodu na Odoo 19 se podnikateli z EU účtuje tuzemská DPH.

Modul kontroluje zdroj místo výsledku. Nezávisí na žádném z našich modulů pro
podání: čte vlastní údaje Odoo (daně, daňové štítky, fiskální pozice,
partnery, faktury), takže funguje v každé slovenské nebo české databázi, ať
běží na jakékoli lokalizaci.

## Jak ho používat {#use}

1. **Účetnictví › Zákonné kontroly › Spustit kontroly.** Zvolte období
   (výchozí je minulý měsíc) a chcete-li, jen některá pravidla.
2. Otevře se seznam **Nálezy**, seskupený podle pravidla. Každý nález pojmenuje
   záznam (fakturu, přijatou fakturu, kontakt, daň, fiskální pozici), řekne,
   co je špatně, a uvede předpis. *Otevřít záznam* vás k němu přenese.
3. Záznam opravte, nebo nález **Zamítněte** s důvodem. Důvod je povinný.
   Uchová se s vaším jménem a datem a je vidět v historii nálezu.
4. Kontroly můžete spouštět opakovaně:
   - zamítnutý nález zůstane zamítnutý, dokud se nezmění údaje, které
     posuzoval, a pokud se změní, **znovu se otevře**, protože jste posuzovali
     jiné údaje;
   - nález, jehož záznam byl opraven, se změní na **Vyřešeno**;
   - nález, který stále platí, ale patří do jiného období, si stav ponechá;
     nezobrazí se jako vyřešený jen proto, že jste se podívali na jiný měsíc.

Každé pravidlo je kontrola **DPH**, nebo kontrola **Účetnictví**
(**Kategorie** na pravidle i na zjištění). **Pouze** ve **Spustit kontroly**
spustí jeden druh a seznam zjištění podle něj filtruje a seskupuje.

**Nastavení › Fakturace › Zákonné kontroly:**

- **Zákonná upozornění na dokladech** zobrazí kontroly přímo na faktuře
  (viz níže). Ve výchozím stavu je to **vypnuto**, i po aktualizaci.
- **Plnění předchozího měsíce** je počet prvních dnů měsíce, ve kterých se
  kontrola na fakturu zeptá (viz [pravidlo](#supply-date-mismatch)). Ve výchozím
  stavu 5; 0 ji vypne.
- **Potvrzení z VIES platí** je počet dní, po kterých se potvrzení z VIES
  považuje za neověřené. Výchozí je 365; 0 přijme jakékoli stáří.
- **Pravidla zákonných kontrol** umožní pravidlo pro tuto společnost vypnout.
  Pravidla jsou ve výchozím stavu zapnutá pro země, pro které platí. **Na
  upozornění** pravidlo stáhne z faktur této společnosti a ponechá ho
  v kontrole období.

## Na faktuře {#banner}

Se zapnutými **Zákonnými upozorněními na dokladech** faktura zobrazí nad
formulářem upozornění, když na ní nebo na jejím partnerovi zabere některé
z pravidel **způsobilých pro upozornění**. Pravidlo je způsobilé teprve tehdy,
když byla jeho zjištění ověřena na skutečných údajích a méně než 5 % z nich
byly plané poplachy. Podle měření z 30. 11. 2026 (vlastní data Data Dance,
2023–2026) jsou to:

- Tuzemská DPH účtovaná podnikateli z EU;
- Prefix DIČ neodpovídá zemi;
- DIČ nepotvrzené ve VIES (jen varování: když v databázi neběží žádné
  ověřování ve VIES nebo je potvrzení jen staré, zůstává to v kontrole
  období);
- Partner z EU bez země.

Dne 1. 12. 2026 na upozornění přidal majitel i tato pravidla, ze seznamu
nejčastějších chyb od účetní, ještě před měřením na skutečných datech (pokud
vám některé dělá šum, stáhněte ho přes **Na upozornění**):

- Faktura uhrazená hned po zaúčtování;
- Řádek faktury bez daně;
- Daň se liší od té, kterou navrhuje Odoo;
- s modulem [module:l10n_cssk_guardrails_purchase](module:l10n_cssk_guardrails_purchase):
  Fakturované množství není přijato a Fakturovaná cena se liší od nákupní
  objednávky.

Od 19. 12. 2026 je tam, také z rozhodnutí majitele a bez měření, i pravidlo
DUZP nesedí s ostatními daty. Od 21. 12. 2026 za stejných podmínek i Faktura
zaúčtovaná v pozdějším měsíci než její plnění.

Ostatní pravidla zůstávají v kontrole období. Doklad se znovu posoudí při
každém uložení, zaúčtování či vrácení do konceptu, a to jen tento doklad
a jeho partner. Ve stejné chvíli se aktualizuje i seznam zjištění.

**Zamítnout s důvodem** v upozornění zamítne tato zjištění stejně jako seznam
zjištění: důvod, vaše jméno a datum se uchovají a zjištění se **znovu
otevře**, když se doklad změní. Zjištění o partnerovi (VIES, prefix DIČ,
země) patří partnerovi, takže jeho zamítnutí ho stáhne ze všech dokladů
tohoto partnera. **Zjištění** ukáže vše, co se kdy na dokladu a jeho
partnerovi našlo, včetně zamítnutých a vyřešených.

### Co zkontrolovat {#what-to-check}

Každé zjištění v upozornění uvádí **Co zkontrolovat**: kroky, které vedou k
příčině, nejpravděpodobnější první. Vycházejí z jedné zásady: Odoo má vždy
pravdu. Daň na řádku faktury je ta, kterou Odoo vybralo podle kontaktu,
produktu a fiskální pozice, takže neočekávaná daň znamená chybné nastavení
tam, nebo chybné očekávání (zákazník, jehož DIČ VIES nepotvrdil, tuzemskou
DPH opravdu dostane, a to Vás ušetřilo pokuty). **Daň na řádku nepřepisujte
ručně.** Opravte nastavení a nechte Odoo doklad přepočítat: **Resetovat na
návrh**, zákazníka smažte a vyberte znovu (Odoo tak vybere fiskální pozici
nově), klikněte na **Aktualizovat daně a účty**, uložte a zaúčtujte. Stejné
kroky ukazuje zjištění a první z nich i panely připravenosti podání.

Účetní kontroly vycházejí ze stejné zásady: faktura uhrazená hned po
zaúčtování, platba ponechaná vedle faktury, faktura, která nesedí s nákupní
objednávkou, mají příčinu v nastavení (účet na kontaktu, párovací model,
příjemka nebo zásady kontroly produktu). Kroky vás pošlou tam a potom k
přepočítání dokladu.

## Pravidla {#rules}

Každé pravidlo říká, co záměrně vynechává, protože kontrolu, která hlásí
správné doklady, přestane každý číst.

### Tuzemská DPH účtovaná podnikateli z EU {#sale-domestic-vat-eu}

Prodej zákazníkovi, který uvádí DIČ jiného členského státu, nese tuzemskou
DPH. Zboží odeslané do tohoto státu je osvobozeno
([§ 64 zákona o DPH](law:cz/2004/235) /
[§ 43 zákona o DPH](law:sk/2004/222#paragraf-43)) a služba podnikateli se daní
tam, kde je zákazník (CZ § 9 odst. 1, SK § 15 ods. 1).

Nehlásí se:

- zboží dodané na tuzemskou adresu;
- zákazník s tuzemským DIČ;
- doklad s fiskální pozicí se zahraničním DIČ (OSS nebo registrace v
  zahraničí);
- zákazník bez DIČ;
- zákazník, jehož DIČ VIES k datu dokladu nebo dříve označil za neplatné:
  osvobození nelze uplatnit, tuzemská DPH je tedy správně a číslo hlásí
  pravidlo „DIČ nepotvrzené ve VIES“. Číslo, které ve VIES nikdy ověřeno
  nebylo, se hlásí nadále.

Službu, jejíž místo plnění zůstává podle zvláštního pravidla v tuzemsku
(nemovitost, vstupné na akce, krátkodobý nájem), z údajů rozeznat nelze;
zamítněte ji s tímto důvodem.

Je-li dodací adresa dokladu v tuzemsku, ale zákazník ne, nález uvede i tuto
adresu a fiskální pozici, kterou doklad dostal. Odoo bere fiskální pozici z
dodací adresy, ne od zákazníka, takže dodací kontakt evidovaný v tuzemsku
(pobočka, místo, kde se služba poskytuje) udělá doklad tuzemským, i když
karta zákazníka vypadá správně. Pokud zákazník na této adrese nemá
provozovnu, opravte tuto adresu nebo fiskální pozici dokladu.

### Zboží uvnitř EU za 0 % bez platného DIČ {#sale-eu-goods-no-vat-id}

Od 1. ledna 2020 je registrace pořizovatele k DPH v jiném členském státě
hmotnou podmínkou osvobození (směrnice 2018/1910, „Quick Fixes“). Pravidlo
hlásí dodání **zboží** za 0 % do jiného členského státu, když zákazník má:

- žádné DIČ;
- číslo mimo EU;
- číslo státu, ze kterého se zboží odesílá;
- číslo, které neprojde kontrolou kontrolní číslice;
- číslo, které VIES vyhodnotil jako neplatné.

Pravidlo se týká jen zboží: služba podnikateli v jiném členském státě není
osvobozené plnění. Vývoz do třetích zemí se nehlásí. Číslo, které jen nikdy
nebylo ověřeno ve VIES, hlásí pravidlo VIES níže.

### Prefix DIČ neodpovídá zemi {#partner-vat-prefix}

Prefix DIČ obchodního partnera označuje jiný stát než jeho zemi. Řecko je
**EL**, nikdy GR. **XI** (Severní Irsko) patří jen k zemi Spojené království.
Hlásí se i partner v jiném členském státě, jehož DIČ nemá prefix. Čísla
tuzemských partnerů bez prefixu se nehlásí, stejně jako partner mimo EU s DIČ
z EU: jde o společnost registrovanou k DPH v tom státě.

### DIČ nepotvrzené ve VIES {#partner-vies}

Zákazník nebo dodavatel z EU, se kterým společnost v období obchodovala a
jehož DIČ VIES vyhodnotil jako neplatné, nikdy ho neověřil, nebo ho naposledy
potvrdil dříve, než společnost připouští. S modulem
[module:l10n_cssk_vies](module:l10n_cssk_vies) se použije datovaný záznam
ověření, ověření nejbližší před koncem období. Bez něj je k dispozici jen
příznak platnosti z VIES v Odoo, a pokud žádné ověření VIES neběží, nález to
řekne jako informaci.

### Partner z EU bez země {#partner-eu-no-country}

Obchodní partner s DIČ z EU a bez země. Podání uvádějí partnery podle
členského státu a partnerovi bez země neodpovídá žádná fiskální pozice.

### Faktura dodavatele z EU bez daně v režimu přenesení {#purchase-eu-no-self-assessment}

Přijatá faktura od dodavatele s DIČ jiného členského státu, jejíž řádky
nenesou žádnou daň (CZ § 108 odst. 2 a 3; SK § 69 ods. 2, 3 a 6).

Některé takové nákupy se správně nesamovyměřují: přeprava osob se daní tam,
kde se uskutečňuje (CZ § 10a, SK § 16 ods. 4), a hotel, palivo, dálniční
známka či konference v zahraničí nesou DPH dodavatele. Takové řádky
zaúčtujte s **0 % daní na vstupu** pro plnění nepodléhající tuzemské dani
(v české účtové osnově Odoo „0% NA“) a pravidlo je neposuzuje, stejně jako
osvobozený dovoz nebo pořízení prostřední osobou v třístranném obchodu.
Zaúčtované bez jakékoli daně vypadají přesně jako zapomenuté samovyměření;
zamítněte je s tímto důvodem. Na skutečných datech byly takové nákupy 3 ze 7
zjištění, a proto pravidlo zůstává v kontrole období.

### Daň bez daňových štítků {#tax-no-tags}

Daň použitá v období, jejíž řádky rozdělení nenesou žádný daňový štítek.
Pravidlo hlásí daň bez štítku na fakturách, na dobropisech nebo na obojích.
Daňové výkazy Odoo vybírají položky deníku podle štítku, takže taková daň v
přiznání chybí.

Daň 0 % na nákupu bez štítků se nehlásí: nákupy mimo předmět daně se
oprávněně nevykazují a česká účtová osnova Odoo tak dodává svou daň
„0 % NA“. Po doplnění štítků je třeba přeštítkovat i zaúčtované položky
deníku.

### Fiskální pozice ve špatném pořadí {#fpos-order}

Odoo 19 použije **první** automatickou fiskální pozici, která odpovídá, podle
pořadí; Odoo 18 upřednostňovalo pozici, která vyžaduje DIČ. Dva druhy nálezů:

- pozice, kterou předchozí vždy předběhne. Nejhorší případ je pozice pro
  spotřebitele z EU před pozicí pro podnikatele z EU: každý podnikatel pak
  platí tuzemskou DPH;
- automatická pozice pro EU, která mapuje prodej na 0 % bez požadavku na DIČ,
  čímž osvobození dostanou i spotřebitelé.

### DUZP nesedí s ostatními daty {#supply-date-mismatch}

DUZP určuje období DPH u prodeje. Pravidlo ho porovnává s ostatními daty
vydaných faktur a opravných daňových dokladů; není-li zadáno, platí datum
faktury.

| Co najde | Úroveň |
|---|---|
| DUZP v pozdějším měsíci než datum faktury. Typické pro české společnosti: Odoo doplní dnešní datum i na fakturu zadanou později s dřívějším datem. | Upozornění |
| DUZP v dřívějším měsíci a faktura vystavená více než 15 dnů po konci toho měsíce. | Upozornění |
| Datum dodání v jiném měsíci než DUZP. | Upozornění |
| Faktura vystavená v prvních dnech měsíce (ve výchozím stavu 5, určíte v Nastavení) a nic neukazuje, kdy se plnění uskutečnilo. | Upozornění; po odeslání faktury informace |
| DUZP chybí a datum zaúčtování je v jiném měsíci než datum faktury. | Upozornění |
| Plnění předchozího měsíce fakturované v těchto 15 dnech. Je to běžné; potvrzuje-li ho datum dodání, neuvede se vůbec. | Informace |
| Dodání v jiný den téhož měsíce: období DPH je správné, uvedené datum ne. | Informace |

Datum dodání se neporovnává u opravných daňových dokladů a u daňových dokladů
k přijatým zálohám, jejichž datem je den platby. Přijaté faktury (mají [vlastní kontrolu měsíce](#bill-supply-other-month)) a
doklady s vyplněným polem **Deklarované období DPH** se zde nekontrolují. Objednávka dodaná po částech má na každé faktuře datum první
dodávky, nález na ní proto nemusí být správný: zamítněte ho s
odůvodněním. Pravidlo funguje při kontrole období a na panelech připravenosti
přiznání k DPH a kontrolního hlášení a zobrazuje se i na faktuře.

**První dny měsíce.** Faktura vystavená 3. prosince často účtuje to, co se
dodalo v listopadu. Kontrola se na to zeptá, když je DUZP prázdné nebo ho
doplnilo Odoo. Pokud se plnění uskutečnilo v předchozím měsíci, zadejte jeho
den; pokud ne, zamítněte zjištění s důvodem. Faktur s datem dodání nebo s DUZP,
které někdo zvolil, se netýká.

Upozornění se objeví po **uložení** faktury. Pokud novou fakturu vyplníte a
hned kliknete na *Potvrdit*, uvidíte ho na potvrzené faktuře, ještě před
odesláním.

## Účetní kontroly {#accounting}

Ze seznamu nejčastějších chyb od účetní. Pokazí účetnictví, ne podání k DPH,
kromě dvou kontrol daní na řádcích, které jsou kontrolami DPH a uvádějí je
panely přiznání k DPH a kontrolního hlášení.

### Účet pohledávek nebo závazků nesprávného typu {#partner-account-type}

Kontakt, se kterým společnost v období obchodovala, nebo výchozí účet
společnosti pro kontakty, má účet pohledávek, který není typu **Pohledávky**,
nebo účet závazků, který není typu **Závazky**. Výběr na kontaktu nabízí jen
správný typ, ale import nebo účet, kterému se typ později změnil v účtové
osnově, projde. Odoo 19 pak odmítne uložit novou fakturu pro kontakt se
zprávou, která příčinu nepojmenuje („Jakákoliv účetní položka s pohledávkovým
účtem musí obsahovat datum splatnosti a vice versa.“), a doklady zaúčtované
před změnou jsou uhrazené. Prázdné pole se nehlásí: kontakt přebírá výchozí
účet společnosti. Jen v kontrole období.

### Faktura uhrazená hned po zaúčtování {#invoice-no-receivable}

Faktura nebo přijatá faktura s nenulovou částkou, jejíž částka k úhradě není
na účtu pohledávek ani závazků, nebo která řádek s částkou k úhradě nemá
vůbec. Odoo počítá, co zbývá uhradit, jen na těchto účtech, takže doklad je po
zaúčtování hned **Uhrazený**, a pokud si toho účetní nevšimne, nepůjde k
úhradě ani do upomínek. Vznikne změnou typu účtu po zaúčtování nebo importem.
Na upozornění se kontroluje i návrh.

### Řádek faktury bez daně {#line-no-tax}

Řádek faktury nebo přijaté faktury bez jakékoli daně ve společnosti, která je
plátcem DPH: nedostane se do žádného řádku přiznání k DPH ani kontrolního
hlášení. „Žádná daň na produktu nebo chybná daň na produktu = faktura, která
nejde do přiznání, nebo jde do špatného řádku.“ Plnění, které opravdu
nepodléhá DPH (letenka, hotel nebo palivo v zahraničí, zahraniční DPH
dodavatele), nebo osvobozené plnění má **0% daň** pro takové plnění, ne
prázdné pole daně. Nehlásí se:
řádky s nulovou částkou; rozdíl ze zaokrouhlení zaúčtovaný jako řádek (bez
produktu, nejvýš půl centu na řádek a dva centy, jak ho přidá AI vytěžování
faktur); záloha nebo její odpočet (záporný řádek bez produktu); a řádky na
účtu pohledávek nebo závazků (zápočet); a přijatá faktura od dodavatele,
kterého údaje označují jako neplátce DPH (níže). Společnost se považuje za
plátce, má-li DIČ; s modulem
[module:l10n_sk_vat_registration](module:l10n_sk_vat_registration) nebo
[module:l10n_cz_vat_registration](module:l10n_cz_vat_registration) rozhoduje
zaznamenaná registrace a její datum.

### Dodavatelé, kteří nejsou plátci DPH {#bill-vat-from-non-payer}

Živnostník pod hranicí registrace fakturuje bez DPH: není co odečíst ani co
vykázat. S modulem [module:l10n_cssk_core](module:l10n_cssk_core) lze fiskální
pozici označit jako **Partner není plátce DPH**; při automatickém určení se pak
použije jen pro kontakt **bez** DIČ, takže českému neplátci, který DIČ má, se
přiřadí ručně na kontaktu. Slovenská účtová osnova
([module:l10n_sk_vat_return](module:l10n_sk_vat_return)) přináší pozici
„Tuzemsko – neplatiteľ DPH“, která mapuje každou tuzemskou daň na vstupu na
**0 % NEPL**, 0% daň bez řádků přiznání. Přijatá faktura s touto pozicí nebo od
dodavatele, u kterého státní registr
([module:l10n_cssk_registry_verify](module:l10n_cssk_registry_verify))
nenašel registraci k DPH, se pro řádky bez daně nehlásí. Samotná pravidla
chybějící DIČ nikdy nečtou jako „neplátce“, protože stejně často je to číslo,
které nikdo nezadal. Automatická pozice ano: plátce bez DIČ na kontaktu ji
dostane a přijde o odpočet, proto mějte čísla vyplněná (ověření v registru je
doplní).

**Odpočet DPH od dodavatele, který není plátcem** hlásí takovou fakturu, když
řádek přesto odečítá DPH: odečíst lze jen daň, kterou fakturoval plátce
(CZ § 72 odst. 1, § 73 odst. 1 ZDPH; SK § 49 ods. 1, § 51 ods. 1 písm. a)
ZDPH). Buď je daň špatně, nebo se dodavatel mezitím zaregistroval.

### Faktura od plátce zaúčtovaná jako od neplátce {#bill-non-payer-fpos-vat-payer}

Opačný případ: přijatá faktura s pozicí pro neplátce od dodavatele, kterého
registr ukázal jako registrovaného k DPH (u slovenského kontaktu stačí IČ DPH;
české DIČ má i neplátce, proto u českého rozhoduje jen registr). Pozice byla nastavena ručně
nebo kontakt dostal DIČ později; DPH z faktury se neodečte.

### Daň se liší od té, kterou navrhuje Odoo {#line-tax-overridden}

Řádek s produktem, jehož daně nejsou ty, které Odoo samo vypočítá z produktu
a fiskální pozice dokladu (výpočet za tlačítkem **Aktualizovat daně a
účty**). Buď je chybné nastavení a Odoo bude chybnou daň navrhovat dál, nebo
byla daň přepsána ručně a Odoo mělo pravdu. Posuzuje se jen tam, kde má
produkt vlastní daň pro danou stranu dokladu: produkty bez vlastní nákupní
daně by byly jen šum. Řádky bez produktu, řádky bez jakékoli daně (ty hlásí
pravidlo výše) a řádky záloh se nehlásí. Zaúčtovaný doklad se porovnává s
tím, co Odoo navrhuje dnes, takže změna fiskální pozice nebo daně produktu
po zaúčtování se projeví i na starších dokladech: právě toto nastavení je
třeba prověřit, ale kontrola starého období je proto dlouhá. Daň, která účtuje a vykazuje přesně jako navržená (stejná sazba, účty, daňové štítky i zákonná nastavení, liší se jen názvem nebo rozsahem služba / zboží, například „21%“ a „21% S“), se nehlásí: řádek není chybný.

### Platba nespárovaná s fakturou {#payment-unmatched}

Platba nebo řádek bankovního výpisu ponechaný celý nebo zčásti na účtu
pohledávek nebo závazků (311 / 321), přestože tentýž partner má otevřenou
fakturu, se kterou by se dal spárovat: saldokonto nesedí. Automatické párování
v Odoo 19 to dělá, když platba nepřijde ve 100% výši. Spárovat fakturu
částečně je správně a zbytek zůstane otevřený na faktuře; nechat platbu vedle
ní je chyba. Takový řádek bez partnera se hlásí vždy; platba, ke které není
co spárovat (záloha), ne. Funguje s párováním Odoo i OCA. Jen v kontrole
období.

### Faktura zaúčtovaná v pozdějším měsíci než její plnění {#bill-supply-other-month}

Přijatá faktura nebo dobropis, jejichž datum zaúčtování je v pozdějším měsíci
než DUZP. Není-li DUZP zadáno, platí datum faktury. Hlavní kniha i výkaz zisku
a ztráty se řídí datem zaúčtování, takže listopadová služba fakturovaná
5. prosince je v nich prosincovým nákladem. Na konci roku je náklad ve
špatném roce.

Kontrola datum sama nemění, protože určuje i období odpočtu DPH, pokud
společnost nemá nastaveno, že se řídí DUZP. Další postup závisí na tom, kdy
faktura přišla:

- **Včas pro odpočet DPH v měsíci plnění:** nastavte datum zaúčtování do
  tohoto měsíce. Náklad i odpočet jsou pak v něm.
- **Později:** nastavte datum zaúčtování do měsíce plnění a do pole
  **Deklarované období DPH** zadejte pozdější období. Naše přiznání k DPH a
  kontrolní hlášení se tímto polem řídí, daňové výkazy samotného Odoo ne.
- **Takové částky časově nerozlišujete:** zamítněte zjištění s důvodem.

Je-li měsíc plnění zamčený, faktura se do něj zaúčtovat nedá. Zjištění je pak
jen informací: uvede ho kontrola období a na faktuře se upozornění nezobrazí.
Vynechávají se faktury, na nichž má každý řádek období služby, protože náklad
se rozloží podle něj, a daňové doklady k zaplaceným zálohám.

### Přijaté faktury proti nákupní objednávce {#purchase}

[module:l10n_cssk_guardrails_purchase](module:l10n_cssk_guardrails_purchase)
se nainstaluje sám s moduly Nákup a Sklad a přidá dvě kontroly faktur
vytvořených z nákupní objednávky: vyfakturováno víc, než bylo přijato („po
spárování objednávky a faktury nedosáhne množství a částky na fakturu: zboží
není přijato“), a jednotková cena jiná než na objednávce.

## Adaptéry pro podání {#adapters}

Některé chyby se ukážou jen vůči tomu, kdo podání sestavuje. Adaptér vypíše
doklady, které vypadají, že do podání patří, ale nejsou v něm, i s důvodem:

- [module:l10n_cssk_guardrails_ec_summary](module:l10n_cssk_guardrails_ec_summary)
  pro naše souhrnné hlášení (nainstaluje se samo spolu s ním);
- [module:l10n_cz_reports_guardrails](module:l10n_cz_reports_guardrails) pro
  české výkazy Odoo Enterprise (souhrnné a kontrolní hlášení);
- [module:l10n_cssk_guardrails_3way_match](module:l10n_cssk_guardrails_3way_match),
  aby se kontroly nákupu řídily třícestným párováním Odoo Enterprise.

## Na panelech připravenosti podání {#filing-panels}

Každé pravidlo uvádí podání, která jeho chyba pokazí (**Podání** na pravidle). Panel připravenosti každého našeho podání vypíše po jednom řádku na pravidlo, co tato pravidla najdou ve společnosti a období podání, s počtem dotčených záznamů a odkazem na ně:

| Pravidlo | Přiznání k DPH | Kontrolní hlášení | Souhrnné hlášení |
|---|---|---|---|
| Tuzemská DPH účtovaná podnikateli z EU | ano | ano | |
| Zboží uvnitř EU za 0 % bez platného DIČ | ano | | ano |
| Prefix DIČ neodpovídá zemi | | ano | ano |
| DIČ nepotvrzené ve VIES | | | ano |
| Partner z EU bez země | ano | | ano |
| Faktura dodavatele z EU bez přiznané daně | ano | ano | |
| Daň bez daňových značek | ano | | |
| Fiskální pozice ve špatném pořadí | ano | | ano |
| Řádek faktury bez daně | ano | ano | |
| Daň se liší od té, kterou navrhuje Odoo | ano | ano | |

Ostatní účetní kontroly pokazí účetnictví, ne podání, a žádný panel je neuvádí. Výsledky jsou aktuální; zamítnuté nálezy, pravidla vypnutá pro společnost a poznámky druhu *info* se vynechají. Každý řádek je jen upozornění: export neodmítne nic, co dříve přijal. Práci dělá malý modul pro každé podání a nainstaluje se sám:

- [module:l10n_cssk_guardrails_vat_return](module:l10n_cssk_guardrails_vat_return) pro přiznání k DPH;
- [module:l10n_cssk_guardrails_kv_kh](module:l10n_cssk_guardrails_kv_kh) pro kontrolní hlášení (KV DPH / KH);
- [module:l10n_cssk_guardrails_ec_summary](module:l10n_cssk_guardrails_ec_summary) pro souhrnné hlášení, které tam uvádí i svá dvě pravidla.

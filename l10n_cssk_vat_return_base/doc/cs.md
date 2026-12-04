---
title: Přiznání k DPH CZ/SK — společný základ
summary: Obrazovky a postup, na kterých stojí české i slovenské přiznání k DPH — výpočet řádků z daňových štítků, kontrola proti účetním záznamům, export úředního XML a uchování podané verze.
verified: 19.0.1.18.2
---

## K čemu slouží {#purpose}

Modul je společným jádrem přiznání k DPH (v Česku *přiznání k DPH*, na
Slovensku *daňové priznanie k DPH*). Sám o sobě nic nepodává: samotný
formulář — jeho řádky, úřední XSD schéma a pravidla dané země — dodává modul
[module:l10n_cz_vat_return](module:l10n_cz_vat_return) nebo
[module:l10n_sk_vat_return](module:l10n_sk_vat_return). Tento modul přidává
vše, co mají obě země společné:

- obrazovku **Přiznání k DPH**, kde se přiznání zakládá, počítá, kontroluje,
  exportuje a označuje jako podané;
- **verze formuláře**, které určují, jaké řádky, jaká XML šablona a jaké XSD
  schéma platí pro která období;
- výpočet, který sčítá zaúčtované položky podle **daňových štítků**, takže
  funguje stejně v edici Community i Enterprise bez výkaznického nástroje Odoo;
- proklik z každého řádku na účetní záznamy, ze kterých vznikl;
- uchování podané verze, dodatečná a opravná přiznání a historické sazby daně
  pro import starších dokladů.

## Před prvním přiznáním {#setup}

- **Společnost** musí mít vyplněné DIČ (pole *DIČ*) — bez něj export neproběhne —
  a svůj finanční úřad: *Účetnictví → Konfigurace → Nastavení*, pole **Finanční
  úřad**, případně totéž pole na kartě společnosti. Co chybí, ukáže
  [panel připravenosti](#readiness) na přiznání.
- **Modul země** musí být nainstalovaný. Přináší verze formuláře, bez kterých
  nelze nic vypočítat.
- **Přístupová práva.** Účetní může přiznání zakládat, počítat a exportovat.
  Upravovat verze formuláře a **vrátit podané přiznání do konceptu** může jen
  administrátor účetnictví.

## Příprava přiznání {#usage}

*Účetnictví → Výkazy → Zákonné výkazy → Přiznání k DPH*, potom *Nový*.

| Pole | Co vyplnit |
|---|---|
| Společnost | Společnost, za kterou se podává (výchozí je aktuální). |
| Typ období | *Měsíčně* nebo *Čtvrtletně*. Nové přiznání začíná typem předchozího přiznání společnosti. |
| Období | Měsíc nebo čtvrtletí, vybírá se v jednom poli: klikněte na ně, šipkami přejděte na jiný rok a zvolte měsíc nebo čtvrtletí. Nové přiznání se otevře na posledním uzavřeném období. *Data* pod ním ukazují první a poslední den, které z toho plynou. |
| Verze | Verze formuláře. Vybere se sama podle období; nabízejí se jen verze země společnosti platné v daném období, viz [Verze formuláře](#versions). |
| Druh podání | Řádné, opravné nebo dodatečné — možnosti určuje verze, výchozí je řádné. Modul země ho ukazuje pod názvem z tiskopisu: *Typ daňového přiznání* na českém přiznání, *Druh priznania* na slovenském. |

Po exportu nebo podání už období změnit nelze; přiznání nejprve vraťte do
konceptu. *Reference podání*, potvrzení z portálu, se zobrazí až po exportu
XML.

Potom klikněte na **Vypočítat**. Přiznání přejde do stavu *Náhled* a záložka
**Řádky** se naplní řádky formuláře.

**Které doklady patří do období.** Obě strany přiznání se datují jinak, tak jak
je datuje zákon:

- **Faktury a opravné daňové doklady odběratelům** se zahrnou do období podle
  **DUZP**; pokud ho nemají, rozhoduje datum účetního případu.
- **Přijaté faktury a ostatní doklady** se zahrnou podle **data účetního
  případu**, protože to je obvyklé období uplatnění odpočtu. Interní doklad s
  DUZP se řídí tímto datem.
- Má-li doklad vyplněné **Deklarované období DPH** (pole jádra lokalizace),
  rozhoduje toto pole na obou stranách — u odpočtu uplatněného později než
  plnění nebo u opravy přiznané v období, kdy opravný daňový doklad dorazil.

Čtou se jen zaúčtované záznamy s daňovými štítky.

## Kontrola řádků {#lines}

Každý řádek má kód (kód formuláře, např. `obrat23` nebo `r03`), název a
**Hodnotu**. Řádek je jednoho ze tří druhů:

- **daňové štítky** — součet zůstatků účetních položek se štítky řádku se
  znaménkem. Sloupec ✓ ukazuje, zda proklik dává stejnou částku, a **Doklady**
  otevře tyto položky seskupené podle dokladu;
- **souhrn** — vzorec nad jinými řádky (zobrazený šedě, vzorec je ve sloupci
  *Odvození*);
- **ručně** — údaj, který účetnictví neumí dodat (převáděný nadměrný odpočet,
  koeficient, rozdíl oproti dřívějšímu přiznání). Dokud ho nezadáte, je
  nulový.

Chcete-li údaj zadat nebo opravit, zapněte na řádku **Přepis**, vepište
**Ruční hodnotu** a znovu stiskněte **Vypočítat**. Přepsané řádky jsou
zvýrazněné, při každém přepočtu si hodnotu ponechají a vstupují do souhrnných
řádků, které na nich závisejí.

V záhlaví se zobrazí **Řádky souhlasí**, pokud každý řádek ze štítků souhlasí
se svými položkami, jinak červené tlačítko **Nesouhlasící řádky** se seznamem
těch, které nesouhlasí. Řádek, který bere jen svůj podíl štítku (rozdělení
specifické pro zemi, např. slovenské řádky § 69 ods. 3 před rokem 2021), se
prokliká a porovnává jen s tímto podílem.

## Vypořádání a nadměrný odpočet {#settlement}

Záložka **Vypořádání** sleduje nadměrný odpočet z jednoho období do dalšího:

| Pole | Význam |
|---|---|
| Předchozí období | Přiznání předcházejícího období. |
| Nadměrný odpočet z předchozího období | Co předchozí přiznání převedlo; **Převést nadměrný odpočet** ho (i *Předchozí období*) z něj doplní. |
| Nadměrný odpočet k převodu | Část nadměrného odpočtu tohoto období, kterou si nenecháte vrátit; nesmí převýšit nadměrný odpočet období. |
| K úhradě / (vrácení) | Vlastní daň − nadměrný odpočet − převedeno z minula + převedeno dál; kladná částka je daň k úhradě, záporná vrácení. |

Pole lze měnit, dokud je přiznání v konceptu nebo náhledu. Které řádky jsou
vlastní daň a nadměrný odpočet, určuje verze formuláře dané země; záložka
žádný řádek formuláře nemění.

## Export XML {#export}

**Exportovat XML** (ve stavu *Náhled* nebo *Exportováno*) provede v tomto
pořadí:

1. kontrolu, zda je období celý měsíc nebo čtvrtletí a zda pro ně verze
   platí;
2. kontroly označené *Brání exportu* na [panelu připravenosti](#readiness):
   DIČ společnosti a to, co přidá modul země (například finanční úřad);
3. obsahové kontroly, které definuje modul země; chyba export zastaví a
   pojmenuje porušené pravidlo;
4. vygenerování XML podle šablony verze;
5. ověření proti úřednímu XSD schématu verze. Verze bez schématu export
   odmítne, místo aby vytvořila neověřený soubor.

Soubor se připojí k přiznání (*XML příloha*) a přiznání přejde do stavu
*Exportováno*. Přepočítat a exportovat ho můžete opakovaně, dokud ho
neoznačíte jako podané.

**Upozornění exportu.** Kontroly, které export nezastaví (například sazba DPH,
která neodpovídá žádné zákonné), se zobrazí ve žlutém pruhu nahoře na
formuláři a v chatteru až do dalšího exportu.

## Co společnosti ještě chybí {#readiness}

Žlutý panel nahoře na přiznání vyjmenovává, co společnosti ještě chybí k jeho
podání, každou položku s odkazem na záznam, který je třeba opravit. Položky
označené **Brání exportu** jsou kontroly, které vynucuje export (výše);
položky označené **Zkontrolovat** jsou jen upozornění a export nezastaví.
Panel a jeho souhrn v Nastavení popisuje
[stránka jádra](module:l10n_cssk_core#readiness). U přiznání k DPH navíc
uvádí:

- **daň použitou v období, která nedosáhne na žádný řádek přiznání**: žádný
  z jejích daňových štítků není řádkem verze přiznání, takže její částky v
  přiznání chybějí. Nastavte dani daňové štítky, nebo položku ignorujte u
  plnění mimo předmět DPH. Daň na nákup s 0 % bez štítků (letenka, zahraniční
  mýto) a plnění, které přiznání země ze zákona vynechává (slovenská služba do
  EU, která patří jen do souhrnného hlášení), se neuvádějí;
- **změnu zdaňovacího období**: přiznání je měsíční, ačkoli předchozí
  přiznání k DPH společnosti bylo čtvrtletní, nebo naopak.

Je-li nainstalován [module:l10n_cssk_guardrails](module:l10n_cssk_guardrails),
panel přiznání, které ještě není podané, uvádí i to, co v období našly zákonné
kontroly, jeden řádek upozornění na pravidlo.

## Podání a podaná verze {#submission}

XML podejte na portálu finanční správy, nebo přes modul podacího kanálu, jako
je [module:l10n_cz_epo](module:l10n_cz_epo). Potom:

- **Označit jako podané** zmrazí exportované XML jako podanou verzi, přidá ho
  do **Historie podání**, zaznamená datum a přidá poznámku do chatteru. Zároveň
  založí záznam o doručení ve stavu koncept — místo pro potvrzení z portálu.
  Jeho stav ukazuje záhlaví v poli **Doručení**.
- **Podat** otevře (nebo založí) tento záznam o doručení. Je-li nainstalováno
  víc kanálů, vyberete si; je-li jen ruční kanál, zaznamená, kdo přiznání podal
  na portálu, a uchová potvrzení.
- Podané přiznání je zamčené: nelze ho přepočítat, znovu exportovat ani
  smazat. **Vrátit do konceptu** (jen administrátor) ho znovu otevře; podaná
  verze i historie zůstanou zachovány.

## Uzamčení podaného období {#period-lock}

Je-li zapnuto **Podané přiznání k DPH uzamkne své období** (*Účetnictví →
Konfigurace → Nastavení*, blok **Česká / slovenská lokalizace**; ve výchozím
stavu zapnuto), označení přiznání jako podaného — ručně nebo přes podací
kanál — nastaví společnosti **datum uzamčení daňového přiznání** na poslední
den období, nikdy ne dříve, než už je. Doklady s daněmi datovanými v období
pak nelze zaúčtovat, změnit ani vrátit do konceptu. Uzamkne se jen společnost
samotného přiznání a chatter uvede, co se uzamklo.

- **Uzamknout období při podání** u každého přiznání pod *Druhem podání*
  přebírá výchozí hodnotu z tohoto nastavení a lze ho změnit, dokud přiznání
  není podané; změny se zaznamenávají v chatteru. Není-li zaškrtnuto, podání
  neuzamyká a chatter zaznamená, že období zůstalo záměrně otevřené a kdo
  přiznání podal.
- Zrušení přiznání ani jeho vrácení do konceptu období **neodemkne**.
- **Povolit změny v tomto období** (administrátoři účetnictví) u podaného
  přiznání udělí výjimku z data uzamčení, jakou zná samotné Odoo a pro kterou
  Community nemá jinou obrazovku: pro *Jen já* nebo *Všichni*, na 5 minut až
  24 hodin, s důvodem. Zaznamená se u společnosti i v chatteru přiznání.
  Výjimka posune datum uzamčení na den před obdobím, takže otevře všechna
  období od tohoto po současné datum uzamčení, ne jen toto. Změna podaného
  období se pak uvádí v opravném nebo dodatečném přiznání.
- **Odemknout období** (administrátoři účetnictví, s důvodem) vrátí
  uzamčení, které nastavilo podání tohoto přiznání. Nabízí se jen, dokud je
  toto uzamčení platné; jakmile ho posune pozdější přiznání, tlačítko zmizí.
  Datum uzamčení se vrátí na konec období posledního jiného podaného
  přiznání, které období uzamyká, nebo se zruší, pokud takové není.

**Opravné přiznání** za uzamčené období, které je ještě ve
[lhůtě pro podání](#amendments), ukáže modrý pruh s lhůtou a tlačítko
**Povolit změny v tomto období**, aby šly doklady opravit dříve, než se
opravné přiznání vypočítá. Po lhůtě ho neukáže: podejte místo něj dodatečné
přiznání.

## Uzávěrka DPH {#vat-closing}

Jakmile je přiznání *Exportované* nebo *Podané*, tlačítko **Uzávěrka DPH**
připraví doklad, který zúčtuje účty DPH období (analytické účty 343 podle
sazby, na vstupu i výstupu) na **účet zúčtování DPH**; na něm pak zůstane
vlastní daňová povinnost nebo nadměrný odpočet období. Doklad vznikne jako
**návrh** k poslednímu dni období; zkontrolujete a zaúčtujete ho sami.

- **Které doklady** — přesně ty z přiznání: daň na výstupu podle DUZP, na
  vstupu podle data uplatnění odpočtu. Doklad zaúčtovaný v dalším měsíci, ale
  s plněním v tomto, se uzavře s tímto obdobím.
- **Musí souhlasit s přiznáním.** Doklad převádí vlastní daňovou povinnost
  minus nadměrný odpočet z přiznání. Rozdíl do *tolerance uzávěrky DPH* je
  zaokrouhlení (přiznání se zaokrouhluje po řádcích, v CZ na celé koruny)
  a jde na účty zaokrouhlení; větší rozdíl uzávěrku zastaví a uvede obě
  částky — nejprve zkontrolujte neodsouhlasené řádky.
- **Každý daňový řádek se uzavře jednou.** Opravné nebo dodatečné přiznání
  téhož období uzavře jen to, co předchozí uzávěrka nezahrnula, a souhlasí
  s rozdílem vůči předchozím přiznáním. Smazaná nebo zrušená uzávěrka své
  řádky opět uvolní.
- Převedený nadměrný odpočet v dokladu není: je to zůstatek, který na účtu
  zúčtování nechala předchozí uzávěrka.

Účty se nastavují v *Účetnictví › Konfigurace › Nastavení › Uzávěrka DPH*;
prázdné se nahradí účty 343000 (zúčtování), 548000 a 648000 (zaokrouhlení).

## Opravné a dodatečné přiznání {#amendments}

Na podaném přiznání tlačítko **Dodatečné / opravné** založí nový koncept
propojený s původním (*Opravuje*) a přenese do něj ruční přepisy. Na novém
přiznání:

1. zvolte správný typ přiznání (*Typ daňového přiznání*) — kopie začíná typem původního přiznání;
2. u dodatečného přiznání vyplňte **Den zjištění rozdílu** (výchozí je
   dnešní den). Pole se zobrazí jen u tohoto typu: opravné přiznání takové
   datum neuvádí;
3. opravte účetnictví, **Vypočítejte**, zkontrolujte, exportujte a podejte jako
   obvykle.

Co dále vyžaduje formulář konkrétní země (například české pole *Důvody
zjištěny dne*), popisuje stránka modulu země.

Opravné přiznání nahrazuje podané jen do uplynutí **lhůty pro podání**:
25 dnů po skončení období, a připadne-li tento den na sobotu, neděli nebo
svátek země společnosti, nejblíže následující pracovní den (CZ § 33 odst. 4
daňového řádu, SK § 27 ods. 4 daňového poriadku). Přiznání za listopad 2026
se tak podává do 28. prosince, ne na 1. svátek vánoční. Do té doby přiznání
nabízí výjimku ze zámku, kterou oprava potřebuje (viz
[Uzamčení podaného období](#period-lock)).

## Verze formuláře {#versions}

*Účetnictví → Konfigurace → CZ/SK lokalizace → Verze přiznání k DPH* ukazuje
verze dodané moduly zemí. Každá obsahuje období platnosti, řádky se vzorci
štítků nebo souhrnnými vzorci, typy podání, XML šablonu a XSD schéma. Jsou to
data modulu země: měňte je jen na pokyn účetního. Archivovaná verze se u
přiznání za svá období nabízí dál, archivací se jen zpřehlední seznam.

## Historické sazby DPH {#historic-rates}

Když společnost načte českou nebo slovenskou účtovou osnovu (a při instalaci
modulu země), vytvoří se sazby platné před dnešními jako **archivované** daně,
zkopírované z dnešní daně stejného druhu, aby se vykazovaly ve stejných
řádcích. Slouží k importu starších dokladů; při vystavování nové faktury se
nikdy nenabídnou. Najdete je v *Účetnictví → Konfigurace → Daně* s filtrem
*Archivováno* a **Historická sazba**; formulář daně ukazuje **Sazba platná
od**, **Sazba platná do** a **Odvozeno z**. Které sazby se vytvářejí, uvádí
stránka modulu země. Chcete-li je pro společnost vytvořit znovu (opakování je
bezpečné), otevře správce účetnictví společnost v *Nastavení → Společnosti*
a v nabídce *Akce* spustí **Vytvořit historické sazby DPH**.

Pokud historická sazba existuje, jiné moduly lokalizace podle ní zdaní doklad
sazbou platnou k jeho datu. Historická sazba je propojena s daněmi svého
období (*Nahrazuje* / *Nahrazeno*), takže daňová pozice přiřadí nákupu z roku
2011 se sazbou 20 % samovyměření 20 %, ne dnešní sazbu.

## Historická podání {#legacy}

Přiznání převzaté z předchozího systému je **Historické podání**: záznam o
tom, co bylo podáno, označený stuhou. Nelze ho přepočítat, exportovat ani
podat. Jediná akce, **Porovnat s vypočteným**, přepočítá období z účetnictví a
zaznamená rozdíly v *Účetnictví → Výkazy → Zákonné výkazy → Podané vs
vypočtené*. Je-li třeba takové období opravit, založte z něj dodatečné
přiznání; to už je běžné přiznání.

## Omezení {#limitations}

- Registrované zdaňovací období společnosti nikdo nezná: *Typ období*, který
  se liší od předchozího přiznání, je jen upozorněním na
  [panelu připravenosti](#readiness). Vůči verzi se kontroluje jen podle
  období, která verze připouští (každá dodaná verze připouští obě).
- Sloupec ✓ porovnává absolutní částky, chybu ve znaménku tedy neukáže.
- Dodatečné přiznání převezme *Druh podání* původního; změnit ho musíte
  sami.
- Výpočet ukáže to, co říkají štítky. Daň se špatnými štítky nebo doklad bez
  štítků skončí ve špatném řádku nebo v žádném; před podáním si projděte
  proklik **Doklady**.

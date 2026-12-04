---
title: CZ Daň vybíraná srážkou — vyúčtování, oznámení o příjmech do zahraničí, hlášení o zajištění daně
summary: Roční vyúčtování daně vybírané srážkou podle zvláštní sazby daně (§ 38d odst. 9 zákona o daních z příjmů), po měsících z účtu srážkové daně, exportované jako XML struktury EPO DPSVD2; oznámení o příjmech plynoucích do zahraničí (§ 38da, DPSHL1) a hlášení o provedení srážky zajištění daně (§ 38e, DPSZD1), jedno za poplatníka a úhradu. Každé se ověřuje proti úřednímu XSD.
verified: 19.0.1.2.0
---

## K čemu slouží {#purpose}

Plátce, který sráží daň podle zvláštní sazby (z podílů na zisku, z příjmů
zaměstnanců malého rozsahu a z dohod, z plateb nerezidentům), musí za
kalendářní rok podat vyúčtování této daně:
[§ 38d odst. 9](law:cz/1992/586). Vyúčtování je tabulka dvanácti měsíců:
kolik mělo být sraženo, kolik bylo sraženo a kolik bylo odvedeno.

Modul tabulku vyplní z účtu, na kterém se daň účtuje, umožní kterýkoli údaj
opravit a vytvoří soubor XML pro daňový portál.

Daň nesráží, neúčtuje ani neplatí: to dělají vaše mzdové, dividendové
a platební zápisy jako dosud.

## Právní rámec {#legal}

- **[§ 38d odst. 1 a 2](law:cz/1992/586).** Plátce srazí daň při výplatě
  příjmu; u podílu na zisku nejpozději do konce třetího měsíce
  následujícího po měsíci, v němž bylo o rozdělení zisku rozhodnuto.
- **§ 38d odst. 3.** Sraženou daň plátce odvede správci daně do konce
  kalendářního měsíce následujícího po měsíci, ve kterém byl povinen srážku
  provést.
- **§ 38d odst. 9.** Plátce podává vyúčtování; lhůtu nelze prodloužit.
  Popis struktury tiskopisu uvádí řádnou lhůtu tři měsíce po uplynutí
  kalendářního roku (§ 137 odst. 2 daňového řádu).
- **Tiskopis.** 25 5466 MFin 5466, vzor č. 19; elektronicky se podává jako
  struktura EPO **DPSVD2**, verze 09.04.01 ze dne 21. 10. 2025. Jedno
  vyúčtování za příjmy právnických osob (kód 771) a jedno za příjmy
  fyzických osob (kód 772).

## Nastavení {#setup}

**Každému druhu příjmu dejte vlastní účet.** Vyúčtování čte účet a vše na
něm považuje za srážkovou daň jednoho druhu. Česká osnova účtuje na 342
i jiné přímé daně, mimo jiné zálohy na daň ze mzdy, proto založte
analytické účty, například 342771 pro daň sraženou právnickým osobám
a 342772 pro fyzické osoby, a každý druh účtujte a plaťte tam.

Společnost potřebuje finanční úřad (*Tax authority*), DIČ, adresu
a oprávněnou osobu českých daňových tiskopisů: stejné údaje jako pro
přiznání k DPH, viz [module:l10n_cz_statutory](module:l10n_cz_statutory).

## Příprava vyúčtování {#usage}

*Účetnictví → Výkazy → Zákonné výkazy → Vyúčtování daně vybírané srážkou*,
*Nový*:

| Pole | Význam |
|---|---|
| Druh příjmu | 771 pro právnické osoby, 772 pro fyzické osoby. |
| Zdaňovací období od / do | Kalendářní rok nebo jeho část. |
| Účty srážkové daně | Účet nebo účty tohoto druhu daně. |
| Úhrady do | Platby do tohoto dne se berou jako úhrady daně za období; výchozí je konec měsíce po období, protože tehdy je splatná daň posledního měsíce. |

**Compute** vyplní jeden řádek za měsíc:

| Sloupec | Obsah | Odkud |
|---|---|---|
| sl. 1 Mělo být sraženo | daň, která měla být sražena | navrženo podle sl. 2 |
| sl. 2 Bylo sraženo | daň sražená v měsíci | strana Dal účtu po odečtení částek Má dáti, které nejsou platbou |
| sl. 3 | část splatná ve lhůtě přiznání podaného v průběhu období | zadává se |
| sl. 6 | daň, k níž se váže dodatečné prohlášení (§ 38k); fyzické osoby | zadává se |
| sl. 7 | předepsáno správcem daně k přímé úhradě, s č. j. | zadává se |
| sl. 8a Vyúčtovaná částka | sl. 1 − sl. 7 | vypočteno |
| sl. 9 | rozdíl dodatečného vyúčtování | vypočteno proti původnímu |
| sl. 10 Odvedeno | odvedeno za měsíc | platby přiřazené nejstarší dani |

**Jak se čtou zápisy.** Částka Má dáti na účtu proti odchozím penězům
(bankovní nebo pokladní účet, případně platba čekající na výpis) je platbou
finančnímu úřadu; částka Dal proti příchozím penězům je vratkou. Vše
ostatní je sražení daně nebo oprava srážky, i částka Dal v zápisu, kterým
se příjemci vyplácí čistá částka.

**Za který měsíc platba je,** účetnictví neříká. Modul přiřazuje platby
nejstarší neuhrazené dani: nejprve tomu, co účet dlužil na počátku období
(*Dluh z minulých období*), pak měsíc po měsíci. Lednová platba loňské
prosincové daně se tedy nezapočítá a letošní prosincová daň dostane platbu
z následujícího ledna. Co po úhradě všech měsíců zbude, zůstane na
posledním měsíci jako přeplatek.

**Opravte, co účetnictví vědět nemůže.** Kterýkoli údaj řádku přepište
a zaškrtněte *Ručně*: řádek si pak při novém výpočtu ponechá, co jste
zadali, a částka zadaná jako odvedená se od plateb odečte dřív, než se
zbytek přiřadí. *Withholding Account* otevře zápisy, ze kterých údaje
pocházejí.

**Část II.** ukazuje ř. 1 (úhrn sl. 1), ř. 4 (úhrn sl. 10) a ř. 5, jejich
rozdíl: kladný znamená zaplaceno více, záporný zbývá doplatit.

## Opravy a dodatečné vyúčtování {#amendments}

- **Příloha** (jen fyzické osoby): opravy nesprávně sražené daně podle
  § 38d, každá na jednom řádku, s měsícem a rokem chybné srážky a opravy.
- **Dodatečné vyúčtování.** Tlačítko *Dodatečné vyúčtování* na podaném
  vyúčtování vytvoří jeho kopii s vazbou na původní. Zvolte typ D, zadejte
  den zjištění důvodů a důvody samotné a vypočítejte: sl. 9 je to, co je
  vyúčtováno nyní, minus co vyúčtovalo původní vyúčtování, měsíc po měsíci.

## Export a podání {#filing}

**Exportovat XML** vyúčtování zkontroluje, vytvoří soubor a ověří ho proti
úřednímu `dpsvd2_epo2.xsd`; **Download XML** soubor stáhne pro načtení do
daňového portálu. **Označit jako podané** tento soubor uchová jako podanou
kopii a vyúčtování uzamkne.

Před vytvořením souboru export jmenovitě odmítne: záporný údaj ve sl. 1, 2,
3 nebo 6; sl. 6 nebo přílohu ve vyúčtování za právnické osoby; částku ve
sl. 7 bez č. j.; dodatečné vyúčtování bez dne zjištění důvodů nebo bez
rozdílu ve sl. 9 a rozdíl ve sl. 9 kdekoli jinde; období končící
v budoucnosti.

## Oznámení o příjmech plynoucích do zahraničí (DPSHL1) {#notice}

*Účetnictví → Výkazy → Zákonné výkazy → Oznámení o příjmech do zahraničí*.
Plátce, který vyplácí příjem ze zdrojů na území České republiky daňovému
nerezidentovi a sráží z něj daň zvláštní sazbou, podává o tomto příjmu
oznámení (§ 38da zákona o daních z příjmů; tiskopis 25 5478). Licenční
poplatek, dividenda nebo úrok se oznamují i tehdy, jsou-li osvobozeny nebo
ponechává-li je smlouva ke zdanění druhému státu. Jedno oznámení je jeden
poplatník, jeden druh příjmu a jedna úhrada.

1. Vytvořte oznámení a vyberte **Poplatníka**: kontakt vyplní jméno,
   adresu, stát rezidence a daňové číslo. Podává se to, co je v polích,
   opravujte je tedy tam. Výběr pole **Přijatá faktura** místo toho vyplní
   poplatníka, měnu, částku a datum z dokladu jako zaúčtovaný závazek.
2. Zvolte **Druh příjmu** (ř. 20; kód rozlišení na ř. 21 z něj vyplyne)
   a zadejte **Sazbu daně**, jak ji ponechává smlouva. Sazba 0 znamená pro
   formulář *osvobozený* příjem.
3. Zadejte **Hrubý příjem** v měně platby. Modul navrhne kurz dne, základ
   daně v korunách zaokrouhlený na celé koruny dolů, daň zaokrouhlenou na
   celé koruny dolů (§ 36 odst. 3), ř. 24 (co poplatník dostal po zdanění,
   nebo závazek včetně daně) a splatnost daně, která je i lhůtou oznámení.
   Každý z údajů lze přepsat.
4. U zdaněného příjmu doplňte úhrady daně správci daně na záložce
   *Informace o úhradě* (ř. 32 až 34).
5. **Zkontrolovat** vyjmenuje, co by formulář odmítl; **Exportovat XML**
   zkontroluje, ověří proti úřednímu XSD a soubor přiloží. Načtěte jej do
   daňového portálu a zvolte **Označit jako podané**.

| Příjem | Lhůta | Co formulář nese |
|---|---|---|
| zdaněný | s daní: do konce měsíce následujícího po měsíci, v němž měla být sražena | datum úhrady, daň, ř. 29 a 29a, úhrady |
| osvobozený licenční poplatek, dividenda, úrok | do 31. ledna následujícího roku | jen rok, sazbu 0, žádnou daň ani úhrady |

Připadne-li lhůta na sobotu, neděli nebo svátek, je jejím posledním dnem
nejblíže následující pracovní den (§ 33 odst. 4 daňového řádu): osvobozený
příjem roku 2025 se oznamoval do pondělí 2. února 2026. Posouvá se zobrazená
lhůta; ř. 29a nese splatnost tak, jak ji stanoví § 38d odst. 3.

Osvobozené úroky se oznamují jen za měsíce, ve kterých u poplatníka
přesáhnou 300 000 Kč (§ 38da odst. 5 písm. a); formulář to připomene,
měsíc nesčítá. **Následné oznámení** se vytvoří z podaného oznámení: je to
kopie typu N, která potřebuje den zjištění důvodů a v poznámce údaj, ke
kterému oznámení se vztahuje.

## Hlášení o provedení srážky zajištění daně (DPSZD1) {#securing}

*Účetnictví → Výkazy → Zákonné výkazy → Hlášení o zajištění daně*. Není-li
příjem nerezidenta ze státu mimo Evropskou unii a Evropský hospodářský
prostor zdaněn srážkou, plátce z něj sráží zajištění daně (§ 38e) a každou
srážku hlásí současně s platbou (odst. 6; tiskopis 25 5477).

1. Vyberte poplatníka, nebo přijatou fakturu, jako výše.
2. Druh příjmu uveďte odkazem na ustanovení § 22 (ř. 06) a zvolte sazbu:
   **A** 1 %, **B** 10 %, **C** a **D** sazby podle § 16 a § 21 u společníka
   v. o. s. nebo komplementáře k. s.
3. Zadejte příjem v korunách (ř. 08). U sazeb A a B se zajištění (ř. 09)
   navrhne, zaokrouhlené na celé koruny NAHORU (§ 38e odst. 5); u C a D je
   zadejte.
4. Vyplňte den účetního případu (ř. 10), den rozhodný pro srážku (ř. 11)
   a po zaplacení den odvodu (ř. 12). Zobrazená lhůta je konec měsíce
   následujícího po rozhodném dni, z dne pracovního klidu posunutý na
   nejbližší pracovní den.
5. **Zkontrolovat**, **Exportovat XML**, načíst, **Označit jako podané**.

Řádné hlášení za rezidenta Unie nebo EHP se odmítne. Sazba **E** (0 %) je
určena pro **Následné hlášení**, které ruší nesprávně provedené zajištění,
a jen pro ně.

## Připravenost k podání {#readiness}

Vyúčtování i oba dokumenty ukazují nad listem, co společnosti pro ně ještě
chybí. Nastavení → Účetnictví → Připravenost k podání ukazuje jeden
řádek za každý tiskopis.

- Brání exportu: chybí místně příslušný finanční úřad (c_ufo_cil) nebo jej
  nelze podat, a chybí DIČ. Export je odmítal už dříve; kontrola dokumentů teď
  uvádí tytéž položky doslova, místo druhého testu finančního úřadu.
- Zkontrolovat: není nastaveno, kdo podává (právnická nebo fyzická osoba), a
  chybí jméno fyzické osoby nebo oprávněné osoby, stejně jako u tiskopisů DPH,
  protože všechny tři nesou stejnou větu P.
- Zkontrolovat, jen u vyúčtování: účetní zápisy ve stavu návrhu na jeho účtech
  srážkové daně od začátku období do data „Úhrady do“, které výpočet vynechá; a
  účet sdílený s vyúčtováním druhého druhu příjmů za týž rok, které by stejnou
  daň započetlo v obou.

## Omezení {#limitations}

- **Jeden druh daně na účet.** Na společném účtu vyúčtování nerozezná daň
  sraženou společnosti od daně sražené fyzické osobě, ani jednu z nich od
  záloh na daň ze mzdy.
- **Přiřazení plateb je návrh.** Nejstarší daň nejdříve je způsob, jakým
  se vyrovnává daňový účet; o vašich platbách to neříká tiskopis ani zákon.
  Platba v prvním měsíci po období na daň tohoto měsíce se vezme jako úhrada
  za období: zkraťte *Úhrady do*, nebo řádek zadejte ručně.
- **Oprava zaúčtovaná v pozdějším měsíci snižuje daň toho měsíce**, ne
  měsíce, který opravuje; přesuňte ji ručním zadáním obou řádků.
- **Kontrola portálu, ne podání.** Roční vyúčtování, oznámení a hlášení
  o zajištění byly 26. listopadu 2026 načteny do formuláře daňového
  portálu a jeho *Protokol chyb* v nich nenašel kritickou ani závažnou
  chybu. Upozorňuje dál, nemá-li společnost územní pracoviště,
  nesouhlasí-li úhrady v oznámení (ř. 32 až 34) se sraženou daní a chybí-li
  v hlášení o zajištění úplná adresa poplatníka nebo stálá provozovna
  v ČR. Nic nebylo podáno.
- **Oznámení a hlášení o zajištění se vyplňují, nepočítají.** Navrhují
  částky z toho, co zadáte, nebo z dokladu; nečtou účet srážkové daně,
  neznají sazbu podle smlouvy a nesčítají osvobozené úroky za měsíc. Ani
  nevstupují do ročního vyúčtování, které čte účet.
- **Dividenda z podílu představovaného cenným papírem** má základ daně
  zaokrouhlený na haléře, ne na koruny: základ přepište.
- **Dobropis se neoznamuje záporným oznámením.** Portál záporné částky
  odmítá; popište jej v poznámce následného oznámení.
- **Nezahrnuto:** tabulka bankovních účtů ročního vyúčtování (od roku 2012
  se nevyplňuje), textová příloha oznámení, plátce, který převzal
  povinnosti podle § 38c odst. 3, a vyúčtování daně ze závislé činnosti,
  které je jiným tiskopisem.

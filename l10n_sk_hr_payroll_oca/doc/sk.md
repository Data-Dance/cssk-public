---
title: Slovenské mzdy (OCA)
summary: Slovenská mesačná výplatná páska pre aplikáciu OCA payroll v Odoo Community — úplná mzdová štruktúra pre pracovný pomer a tri dohody.
verified: 19.0.1.31.0
family: l10n_sk_hr_payroll_base#engines
---

Úplná slovenská mzdová štruktúra pre aplikáciu OCA `payroll`: štyri štruktúry, jedna na každú formu zamestnania, so spoločnými pravidlami — sociálne a zdravotné poistenie, základ dane, nezdaniteľná časť základu dane na daňovníka, progresívna daň z príjmu, daňový bonus na dieťa, náhrada mzdy za dovolenku a pri prekážkach v sume priemerného zárobku, náhrada príjmu pri PN, exekučné zrážky a stravné. Dodáva aj datované parametre, z ktorých pravidlá čítajú, slovenské typy voľna so *Slovenským mzdovým kódom* a plánmi nárokov a ročné zúčtovanie dane. Slovenské polia sú na karte zamestnanca v záložke mzdy a na šablónach zmlúv; parametre pravidiel sú v *Mzdy → Konfigurácia → Parametre pravidiel*.

Inštaluje sa zámerne, vyžaduje modul OCA `payroll` a funguje v Odoo Community. Na zaúčtovanie do hlavnej knihy pridajte účtovný mostík pre OCA, na mzdové zvýhodnenia skupinu modulov príplatkov.

Daňovo relevantný dôchodok poberaný k 1. januáru ovplyvňuje aj mesačný nárok na NČZD. Pole *Poberá daňovo relevantný dôchodok* zaznamenajte na natívnej verzii účinnej od priznania dôchodku podľa uchovaného vyhlásenia daňovníka. Mesačný výpočet číta verziu platnú k 1. januáru svojho roka. Januárový dôchodca nemá mesačnú NČZD ani pri podpísanom vyhlásení a nízkom dôchodku. Priznanie v máji 2026 zachová mesačnú NČZD za rok 2026 a od januára 2027 ju odníme bez úpravy májovej verzie či zablokovania prepočtu decembra 2026. Samotný invalidný, vdovský alebo sirotský dôchodok príznak nenastavuje. Relevantný poistný dôchodok bez príznaku na januárovej verzii zastaví mesačné uplatnenie zrozumiteľnou správou pred pravidlami. Pri skutočnom nástupe počas roka bez januárovej verzie, alebo pri opätovnom prijatí po pracovnom pomere skončenom pred 1. januárom, zaznamenajte januárový dôchodkový status z vyhlásenia pri nástupe na prvej verzii nového pracovného pomeru. Nástup spätne nedatujte; neskoršie priznanie zostáva neskorším údajom. Verzia po mzdovom období alebo z ďalšieho roka status nepreukazuje. Zákonné parametre a pásma sa nemenia.

Ročný rozdiel pri nízkom dôchodku sa uplatňuje v RZD alebo osobnom priznaní. Ročnú sumu vrátane 13. dôchodku overte pre každé RZD. Pole *Dôchodok k 1. januáru (ročne)* poskytne predvolenú sumu z januárovej verzie; overená oprava sumy priamo v RZD sa zachová. Kladná suma na verzii bez príznaku sa odmietne. Výpočet RZD odmietne aj januárový príznak bez kladnej overenej ročnej sumy alebo sumu bez príznaku. Ročné zníženie upravuje [§ 11 ods. 6](law:sk/2003/595#paragraf-11). Mesačný nárok vychádza z [§ 35](law:sk/2003/595#paragraf-35) a [§ 36](law:sk/2003/595#paragraf-36) spolu s [FAQ Finančnej správy, otázky 3, 7, 9](https://podpora.financnasprava.sk/260857-Nezdanite%C4%BEn%C3%A1-%C4%8Das%C5%A5-z%C3%A1kladu-dane-na-da%C5%88ovn%C3%ADka-za-rok-2026). Spätné priznanie potrebuje historický údaj a príslušný opravný postup; zaúčtované pásky sa potichu neprepisujú.

## Hodinová mzda a schválená absencia

Pri hodinovej mzde zahŕňa BASIC odpracované hodiny po odpočítaní schválených
absencií. Za platenú dovolenku patrí samostatná náhrada z priemerného zárobku
podľa [§116](law:sk/2001/311#paragraf-116); tie isté hodiny sa preto nezaplatia
aj ako bežná práca. Obe podporované znamienka absencií dávajú rovnakú sumu.
Napríklad 176 plánovaných hodín pri 20 EUR/h a 8 h dovolenky znamená BASIC 3360
a náhradu 160, ak overený priemer je 20 EUR/h.

Viac typov voľna môže mať ten istý *Slovenský mzdový kód*: dodané typy majú dva pre neplatené voľno, dva pre práceneschopnosť a osem pre platenú prekážku v práci a vlastný typ dostane kód absencie, ktorou je. Každý typ má na výplatnej páske vlastný riadok odpracovaných dní a pravidlá počítajú kód zo všetkých jeho riadkov spolu, vrátane riadku zadaného ručne. Jún 2026 pri 2 000 € s jedným dňom neplateného voľna a jedným dňom neplateného študijného voľna: 2 000 × 160 / 176 = 1 818,19 €.

Hodinová sadzba má štyri desatinné miesta, keďže minimálna hodinová mzda a minimálne mzdové nároky majú tri ([§ 2 ods. 2](law:sk/2007/663#paragraf-2)): 176 hodín pri 5,259 € je 925,59 €. Bez výplatných pások z predchádzajúceho štvrťroka je pravdepodobným zárobkom pri hodinovej mzde samotná sadzba.

V ročnom zúčtovaní dane sa daňový nedoplatok 5 € alebo nižší nezráža: započíta sa s daňovým bonusom na dieťa, ktorý sa má ešte vyplatiť, a zvyšok sa zrazí len vtedy, keď je zaškrtnuté *Poukazuje podiel zaplatenej dane* ([§ 38 ods. 7](law:sk/2003/595#paragraf-38)). Daňový bonus na dieťa priznaný počas roka 2024 alebo skôr zamestnancovi zostáva, aj keď ročné zúčtovanie vypočíta menej; od zdaňovacieho obdobia 2025 sa rozdiel vyberie späť ([§ 33](law:sk/2003/595#paragraf-33)).

Za január 2023 až december 2024 patrí na vyživované dieťa od 18 rokov daňový bonus 50 € mesačne a dieťa sa počíta do percentuálneho limitu ([§ 52zzp ods. 4](law:sk/2003/595#paragraf-52zzp)); takéto deti zadajte do poľa *Deti od 18 rokov (daňový bonus do roku 2024)*. Od januára 2025 sa tento počet neberie do úvahy.

## Jednorazová odmena {#bonus}

Odmenu alebo prémiu zadajte ako vstup výplatnej pásky *Odmena* (kód `BONUS`) so sumou a podľa potreby s popisom, napríklad *Vianočná odmena*. Na páske je z nej riadok *Odmena* v hrubej mzde: je to mzda ([§ 118 ods. 1](law:sk/2001/311#paragraf-118.odsek-1)), preto z nej ide sociálne poistenie do maximálneho vymeriavacieho základu mesiaca ([§ 138 ods. 9](law:sk/2003/461#paragraf-138.odsek-9)), zdravotné poistenie aj preddavok na daň, zvyšuje čistú mzdu a účtuje sa spolu so mzdou (521). Neprítomnosť ju neznižuje. Páska ponúka prázdny vstup *Odmena*; prázdny nevytvorí riadok. Viac vstupov *Odmena* sa vyplatí jedným riadkom s popismi, ktoré sú na nich zadané.

Odmena sa započíta do priemerného zárobku nasledujúceho štvrťroka, ktorý vychádza z hrubej mzdy štvrťroka bez náhrad ([§ 134 ods. 1](law:sk/2001/311#paragraf-134.odsek-1)): 2 000 mesačne a odmena 600 v marci 2026 dávajú na druhý štvrťrok priemer (6 000 + 600) / 512 hodín = 12,8906. S nainštalovanými mzdovými zvýhodneniami sa započíta aj do mzdy porovnávanej s minimálnym mzdovým nárokom ([§ 120 ods. 2](law:sk/2001/311#paragraf-120.odsek-2)).

Odmena za obdobie dlhšie ako štvrťrok, napríklad ročná, sa nezapočíta celá do jedného priemeru: každý štvrťrok započíta len svoj podiel ([§ 134 ods. 6](law:sk/2001/311#paragraf-134.odsek-6)). Na vstupe zadajte *Počet štvrťrokov*, za ktoré sa odmena poskytuje: 2 pri polročnej, 4 pri ročnej odmene a pri odmene k pracovnému alebo životnému výročiu; 1 je odmena najviac za štvrťrok. Prvý podiel započíta štvrťrok, v ktorom sa odmena vyplatí, ostatné nasledujúce štvrťroky. Každý podiel sa kráti na odpracovanú časť fondu pracovného času štvrťroka; čo sa skráti pre neprítomnosť, sa ďalej neprenáša, a nadčas ho nezvyšuje. Ročná odmena 1 200 vyplatená v marci 2026 pri mzde 2 000 mesačne: na druhý štvrťrok (6 000 + 300) / 512 = 12,3047 a ďalších 300 v každom z troch nasledujúcich priemerov. Mzda, poistenie ani daň od počtu nezávisia.

Počet na potvrdenej páske opravíte jej dobropisom a novou páskou. Odmena vyplatená pred vedením miezd v Odoo tu nie je známa. Ak sa namiesto priemerného použije pravdepodobný zárobok, podiely doň nevstupujú.

## Podklady ročného zúčtovania

Preberajú sa potvrdené pásky (`done`) príslušnej firmy a zamestnanca podľa
konca mzdového obdobia vo zvolenom roku. Rozpracované, čakajúce a zrušené
pásky aj zvolená páska vysporiadania sa vynechajú. Toto zjednotenie výberu
s výkazmi samo nepreukazuje úhradu, zákonné priradenie príjmu do daňového
roka ani splnenie podmienok RZD. Rozšírenie uchovávajúce nahradené finančné
verzie musí navyše vynechať nahradené originály.

## Podklady priemerného zárobku {#average-sources}

Skutočný priemerný hodinový zárobok z rozhodujúceho štvrťroka sa použije po
odpracovaní aspoň **21 dní alebo 168 hodín**. Krátke pracovné dni pri kratšom
úväzku sa počítajú ako dni; nerozhodujú iba hodiny. Pri nesplnení oboch hraníc
zostáva existujúci výpočet pravdepodobného zárobku. Započítajú sa iba potvrdené
pásky rovnakej firmy a začiatku pracovného vzťahu. Zmena mzdovej verzie počas
vzťahu históriu zachová, nový nástup nepreberá priemer predošlého vzťahu.
Súbežné vzťahy používa natívny HR model na samostatných kartách zamestnanca.

Natívne dobropisové pásky odčítajú mzdu aj odpracovaný čas. Po storne a náhrade
preto zostanú správne sumy a čas náhradnej pásky. Potvrdenie mzdy nepreukazuje
bankovú úhradu.

Predvolená mzda pre priemer zostáva GROSS mínus existujúce kódy náhrad mzdy.
Rozšírenia môžu spresniť `_l10n_sk_average_counted_wage`, vybrať účinné podklady
cez `_l10n_sk_average_payslips` a doplniť čas cez `_l10n_sk_average_worked_time`.
Daňový a odvodový GROSS sám neurčuje pracovnoprávne zaradenie benefitu.
Táto oprava ešte neimplementuje rozdelenie odmien za obdobie dlhšie než štvrťrok
podľa § 134 ods. 6, všetky stupne minimálnych nárokov ani osobitný overovaný
vstup pravdepodobnej mzdy.

Zdroj: [Zákonník práce § 134](https://static.slov-lex.sk/static/SK/ZZ/2001/311/20261202.html),
vrátane odsekov 1–7, overené v publikovanom znení od 2. decembra 2026.
Pri skutočnom mzdovom období preveriť ďalšie novelizácie.

## Nárok na náhradu príjmu počas PN {#sickness-entitlement}

Dátumy schválenej PN určujú kalendárne dni jednotlivých pásiem; nárok určuje spoločné natívne pravidlo `SICKNESS_COMPENSATION`. Samotná absencia alebo zadaný DVZ nezakladajú nemocenské poistenie. Pri pravidelnom pracovnom pomere zostáva nárok aj starobnému dôchodcovi. Pri nepravidelných dohodách, študentskej dohode a dôchodkových DoVP/DoPČ sa náhrada neposkytuje. Právny základ: [462/2003](law:sk/2003/462) a [461/2003](law:sk/2003/461). Zákonná náhrada je podľa § 5 ods. 7 písm. f) zákona 595/2003 oslobodená od dane, čo potvrdzuje [Finančná správa](https://podpora.financnasprava.sk/589698-N%C3%A1hrada-pr%C3%ADjmu-a-pr%C3%ADplatok-k-n%C3%A1hrade-pr%C3%ADjmu-pri-do%C4%8Dasnej-PN). Jej vylúčenie zo zdaniteľného GROSS zostáva zachované. Určenie DVZ, chýbajúce či prekrývajúce sa lekárske podklady a ručne zadané pokračovanie vyžadujú samostatné overenie.

## Skutočne odpracovaný čas pri priemere {#average-worked-time}

WORK100 obsahuje plánovaný čas. Pred overením hranice21 dní alebo168 hodín a delením mzdy hodinami sa odpočítajú absolútne dni a hodiny samostatne evidovaných absencií. Používa sa rovnaký zoznam kódov ako pri BASIC; obe nastavenia znamienok absencie majú rovnaký výsledok. Znamienko refundu naďalej uplatní volajúci iba raz. Neuložený náhľad pásky z histórie vylučuje svoj uložený originál namiesto dočasného NewId.

## Dátumové hranice náhrady PN {#sickness-dates}

Náhrada zamestnávateľa končí skončením poisteného vzťahu, aj keď schválená PN
pokračuje. Pri ohraničení plateného obdobia sa zachová skutočný začiatok PN;
prvá sadzba sa nezačína znova v ďalšom mesiaci. Každá natívna PN používa počet
dní zamestnávateľa, sadzby a strop DVZ platné pri jej vzniku. PN začatá v roku 2025
zostáva v desaťdňovom režime aj v roku 2026.

DVZ zamestnávateľa sa zaokrúhli na štyri desatinné miesta nadol. Výsledná mesačná
náhrada sa podľa § 10 ods. 2 zákona 462/2003 zaokrúhli na eurocenty nahor.
Desiatková aritmetika nepridáva cent spôsobený binárnou nepresnosťou. Rovnaké
peňažné zaokrúhlenie používa pôvodný manuálny vstup. Bez vstupu DVZ sa základ
pri voľne PN určí z potvrdených pások rozhodujúceho obdobia, ako opisuje
[spoločná príručka](module:l10n_sk_hr_payroll_base), a len vtedy, keď ho
pokrývajú úplne. Pokračovanie ručného zadania a zadaný DVZ naďalej vyžadujú
overenie; samotný počet dní nenahrádza dátumy PN.

Podklady: [prechodové pravidlá SP](https://www.socpoist.sk/node/6844),
[DVZ podľa MPSVR](https://www.employment.gov.sk/sk/socialne-poistenie-dochodkovy-system/nahrada-prijmu-pri-pracovnej-neschopnosti/denny-vymeriavaci-zaklad.html)
a [zákon 462/2003](law:sk/2003/462).

## Predvolené typy absencií pri aktualizácii {#leave-upgrade}

Dodané slovenské typy absencií sú počiatočné nastavenia. Aktualizácia modulu zachová firemné nastavenia aj dátumy schválených absencií. Opätovný zápis rovnakej jednotky žiadosti môže spustiť prepočet dátumov a natívnu ochranu schválenej absencie. Preto XML používa štandardné noupdate. Budúca zmena existujúcej predvolenej hodnoty vyžaduje výslovnú migráciu s posúdením existujúcich absencií; bežný update nevracia firemné nastavenie potichu späť. Test načíta skutočný dátový súbor so schválenou PN aj dovolenkou a overí dátumy, stav, trvanie a firemný názov typu.

## Stravné od decembra 2026 {#meal-2026-12}

[Oznámenie 255/2026 Z. z.](https://employment.gov.sk/showdoc.do?docid=60223) zvyšuje stravné pre pásmo 5–12 hodín na 9,80 € od 1. 12. 2026. Dátumový mzdový parameter platí aj v januári 2027 až do ďalšej účinnej zmeny. Pri 20 dňoch a predvolenom 55 % príspevku je náklad zamestnávateľa 107,80 €; pri minimálnom 75 % lístku je podiel zamestnanca 39,20 €. November 2026 zachová 9,30 € a príspevok 102,40 €. Výslovné zmluvné príspevky majú pôvodnú prioritu. Cestovné sadzby samostatne dodáva modul pracovných ciest.

## Poistné základy uchované pri páske {#recorded-funds}

Pri výpočte pásky sa uchovajú skutočne použité základy, sadzby a odvody
jednotlivých poistení vrátane nulových súm: zamestnávateľ oslobodený od
garančného poistenia má nulový základ garančného poistenia, rovnako ako
zamestnanec oslobodený od zdravotného poistenia nulový základ zdravotného
poistenia. Neskoršia zmena karty zamestnanca nedopĺňa údaje do starých miezd.

Upozornenie v poistnom výkaze vymenuje pásky s chýbajúcimi alebo nezhodnými
podkladmi. Pred opravou staršieho mesiaca porovnajte archivované mzdy a podanie.
Ak presné údaje nie sú dostupné, zapíšte do opravného výkazu overený dôvod
a použite **Potvrdiť pôvodný výpočet z hrubej odmeny**. Potvrdenie aj jeho autor
zostanú v histórii komunikácie. Zmena overených podkladov vyžaduje nové
potvrdenie; pôvodne podaná kópia zostáva dostupná.

## OOP dohody pred maximom {#social-oop-order}

Pri oprávnenej dohode s uplatnenou dôchodkovou OOP sa najprv zníži príjem a až
potom použije maximum zamestnanca alebo zamestnávateľa. Oprava sa týka starobného
a invalidného poistenia na oboch stranách a rezervného fondu zamestnávateľa.
Garančné a úrazové poistné sa o túto OOP neznižujú; maximum garančného základu
zostáva. V roku 2026 pri príjme 17 100 €, OOP 200 € a maxime 16 764 € je správny
dôchodkový základ 16 764 € namiesto 16 564 €. Podklad:
[§ 138](law:sk/2003/461#paragraf-138) a dátumovaná položka podľa
[§ 138a](law:sk/2003/461#paragraf-138a).

Rovnaké poradie číta existujúce parametre pre rok 2027 (OOP 300 € a maximum 17 820 €).

Zmenené odvody zamestnanca ovplyvnia aj základ dane TAXBASE, zrazenú daň
INCOMETAX a čistú odmenu NET. Pri inak nezmenenej páske 2026 v pásme 35 %:

| Dohoda a hrubý príjem | Odvody zamestnanca | TAXBASE | Zrazená daň | NET |
|---|---:|---:|---:|---:|
| Starobný dôchodca DoPČ, 17 100 € | +8,00 | -8,00 | -2,80 | -5,20 |
| Študent DoBPŠ, 19 000 € | +14,00 | -14,00 | -4,90 | -9,10 |

Záporný riadok zrážky dane je teda menej záporný; hrubý príjem sa nemení.
Príklady nenahrádzajú skutočný daňový profil zamestnanca.

Nemenia sa sadzby, zaokrúhľovanie, záznamy parametrov ani zdravotné pravidlá. Zaúčtovaná
suma potrebuje príslušný opravný postup; zmena spätne neprepočítava mzdy ani
nepredstavuje vyriešenú kumuláciu nezávislých pások.

## Rozporné definície parametra

Parameter používa posledný dátum účinnosti, ktorý nie je neskorší ako dátum
pásky. Ak má tento dátum viac definícií, zhodné vyhodnotené hodnoty zostávajú
použiteľné; celé a desatinné číslo s rovnakou hodnotou (`1` a `1.0`) sa zhodujú,
logická hodnota a číslo (`True` a `1`) nie. Rozporné hodnoty vyvolajú chybu pred použitím parametra; poradie
riadkov databázy nerozhoduje. Po overení pôvodu a dátumu opravte rozpornú
definíciu v *Konfigurácia → Parametre pravidiel* aplikácie miezd. Staršie a novšie dátumy
sa posudzujú samostatne. Čítanie nemení definície ani neprepočítava uchované
pásky. Kontrola platí pre model parametrov OCA. Enterprise ju nepotrebuje:
hodnoty parametrov tam majú jedinečný kľúč na parameter a dátum, takže druhú
definíciu s rovnakým dátumom odmietne už pri zadaní.


## Maximum náhrady príjmu pri PN u zamestnávateľa

Maximálny denný vymeriavací základ podľa § 8 ods. 7–8 zákona 462/2003 sa
zaokrúhľuje nadol na štyri desatinné miesta. Strop nemocenskej dávky Sociálnej
poisťovne má iné zaokrúhlenie a nesmie ho nahrádzať. Maximá zamestnávateľa:
2024 = 85,7424; 2025 = 94,0273; 2026 = 100,2082; 2027 = 106,5205 eura.
V roku 2027 predstavuje maximum za prvých 14 kalendárnych dní 724,34 eura po
samostatnom zaokrúhlení výslednej náhrady nahor na centy. Platí pre evidovanú PN
aj manuálny PN vstup. Maximum 2024 vychádza zo všeobecného vymeriavacieho základu 2022 = 15 648 eur.
Podklad: https://static.slov-lex.sk/static/SK/ZZ/2003/462/20260101.html a
https://www.socpoist.sk/nastroje-sluzby/tabulky/tabulka-vseobecneho-vymeriavacieho-zakladu
Uchované mzdy sa opravujú riadnym opravným postupom; aktualizácia parametrov
spätne nepotvrdzuje ani nepreúčtováva staré pásky.

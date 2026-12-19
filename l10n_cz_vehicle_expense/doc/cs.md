---
title: CZ Vybraný osobní automobil — limit odpočtu DPH a odpisů
summary: Limit 420 000 Kč pro daň na vstupu u osobního automobilu kategorie M1 a jeho technických zhodnocení (§ 72 odst. 3 a 4 zákona o DPH) jako daně na přijaté faktuře, které doklad samy rozdělí, a limit 2 000 000 Kč pro daňové odpisy (§ 30e zákona o daních z příjmů) předaný evidenci daňových odpisů.
verified: 19.0.1.3.0
---

## K čemu slouží {#purpose}

Od 1. ledna 2024 je osobní automobil, který je dlouhodobým majetkem,
v českých daních omezen dvakrát, a ani jedno omezení není procento, které
by daň jednoduše nesla:

- **DPH.** Daň na vstupu při pořízení se počítá jen do **420 000 Kč**
  a každé pozdější technické zhodnocení téhož automobilu tento jeden limit
  sdílí.
- **Daň z příjmů.** Daňovým výdajem je jen ta část odpisu, která odpovídá
  poměru **2 000 000 Kč** ke vstupní ceně.

Modul přidává daně pro nákup takového automobilu. Na každém dokladu
odpočtou to, co z limitu automobilu zbývá, a zbytek daně zahrnou do ceny
automobilu; přiznání k DPH i kontrolní hlášení pak doklad vykážou tak, jak
žádá finanční správa: základ daně v plné výši, daň do výše limitu. Evidenci
daňových odpisů modul předá limit 2 000 000 Kč.

Je určen českým plátcům DPH, kteří osobní automobily pořizují nebo
zhodnocují. Automobil pořízený k dalšímu prodeji, operativní leasing
u nájemce a vozidlo jiné kategorie než M1 omezeny nejsou; tam použijte
běžné daně.

## Právní rámec {#legal}

- **[§ 72 odst. 3 zákona o DPH](law:cz/2004/235).** U pořízení vybraného
  osobního automobilu, který je dlouhodobým majetkem plátce, se za daň na
  vstupu považuje 420 000 Kč, je-li daň na vstupu alespoň v této výši,
  jinak daň na vstupu.
- **§ 72 odst. 4.** U technického zhodnocení se sčítá daň na vstupu
  u pořízení a u předchozích technických zhodnocení: nic, pokud součet již
  dosáhl 420 000 Kč; celá daň, pokud se součet včetně tohoto zhodnocení do
  limitu vejde; daň snížená o překročení, pokud limit překročí právě toto
  zhodnocení.
- **§ 72 odst. 10.** Vybraným osobním automobilem je vozidlo kategorie M1,
  které není sanitním ani pohřebním automobilem, nebylo pořízeno
  k provozování silniční motorové dopravy na základě koncese (taxislužba)
  a od roku 2025 není sportovním vozidlem.
- **Vykazování.** Informace GFŘ k uplatňování DPH u vybraného osobního
  automobilu (č. j. 2032/24/7100-30116-010207, bod 8) uvádí v části IV
  přiznání **základ daně v plné výši a odpočet nejvýše do limitu** a totéž
  v oddílu B.2 kontrolního hlášení. Příklad z informace: automobil za
  10 000 000 Kč s daní 2 100 000 Kč je na ř. 40 se základem 10 000 000
  a daní 420 000, shodně na ř. 47.
- **Finanční leasing.** Limit se týká nájemce, pro něhož je automobil
  dlouhodobým majetkem; u operativního leasingu se týká leasingové
  společnosti a daň z nájemného u nájemce omezena není (tamtéž, bod 6).
- **[§ 30e zákona o daních z příjmů](law:cz/1992/586).** Z odpisu vozidla
  kategorie M1 je daňovým výdajem jen část v poměru 2 000 000 Kč ke vstupní
  ceně; technické zhodnocení oba údaje přenastaví podle odst. 3.

## Nastavení {#setup}

Instalace vytvoří pět daní na vstupu v každé společnosti s českou účtovou
osnovou; společnost, která osnovu načte později, je dostane při načtení:

| Daň | Pro |
|---|---|
| 21% G M1 (§ 72 odst. 3) | automobil koupený v tuzemsku |
| 21% EU G M1 (§ 72 odst. 3) | automobil pořízený z jiného členského státu, s přiznáním daně |
| 21% EX G M1 (§ 72 odst. 3) | dovezený automobil, daň přiznaná v přiznání (§ 23 odst. 3) |
| 21% Vozidlo M1 (§ 72 odst. 3) | nový automobil pořízený od osoby neregistrované k dani v jiném členském státě (§ 19), s přiznáním daně na ř. 9 |
| 21% EX G.Zvyk M1 (§ 72 odst. 3) | dovoz, u něhož daň vyměřil celní úřad; daň se platí úřadu a odpočítává na ř. 42 |

Každá z prvních tří je kopií daně pro dlouhodobý majetek z modulu
[module:l10n_cz_vat_return](module:l10n_cz_vat_return) pro stejný nákup,
takže se vykazuje na stejných řádcích (ř. 40 nebo ř. 43 a ř. 47), s jednou
částí navíc pro daň, která se neodpočte. Fiskální pozice pro pořízení z EU
převádí první na druhou a pozice pro dovoz ze třetích zemí na třetí.
Poslední dvě jsou druhá a první s řádky svého pořízení a žádná fiskální
pozice k nim nevede: vyberte je ručně. Části daně neměňte.

Je-li nainstalována evidence daňových odpisů
([module:account_asset_tax](module:account_asset_tax)) a společnost nemá
nastaven *Tax Vehicle Depreciation Cap*, nastaví se na 2 000 000 Kč.
Nastavený limit se nemění.

## Nákup automobilu {#acquisition}

Na přijaté faktuře zaúčtujte automobil řádkem na účet pořízení majetku
a zvolte **21% G M1 (§ 72 odst. 3)**. Celková částka dokladu i saldo
dodavatele odpovídají dokladu dodavatele. Mění se jen to, kam jde daň:

- do 420 000 Kč na účet daně na vstupu, s odpočtem;
- zbytek na účet řádku faktury, jako součást ceny automobilu.

Doklad na 10 000 000 Kč + 2 100 000 Kč odpočte 420 000 Kč a 1 680 000 Kč
přidá k ceně automobilu. Doklad pod limitem odpočte vše a vypadá jako každý
jiný. Více řádků s touto daní na jednom dokladu limit sdílí a řádek se
slevou snižuje daň, vůči které se limit měří.

Neodpočtená daň je součástí vstupní ceny, je tedy v hodnotě, se kterou se
majetek zařadí, a z ní se počítá poměr podle § 30e.

## Technická zhodnocení: jeden limit na automobil {#improvements}

Pozdější doklady potřebují vědět, kolik vyčerpaly dřívější. Založte
automobil v *Účetnictví → Dodavatelé → Vybrané osobní automobily (§ 72)*
(stačí název: SPZ, VIN, model) a nastavte ho na každém dokladu k automobilu,
na záložce *Další informace → Vybraný osobní automobil*, včetně pořízení.

Každý doklad pak odpočte to, co zaúčtované doklady automobilu z 420 000 Kč
ponechaly, počítáno z daně na nich **uvedené**, jak říká odst. 4: automobil
koupený s daní 630 000 Kč limit vyčerpal, třebaže odpočetl 420 000.
Příklady z informace GFŘ:

| Pořízení (daň) | Technické zhodnocení (daň) | Odpočet u zhodnocení |
|---|---|---|
| 2 000 000 (420 000) | 400 000 (84 000) | 0 |
| 1 000 000 (210 000) | 400 000 (84 000), poté 500 000 (105 000) | 84 000, poté 105 000; zbývá 21 000 |
| 1 500 000 (315 000) | 700 000 (147 000) | 105 000 |

Formulář automobilu ukazuje daň podle dokladů, uplatněný odpočet a kolik
zbývá.

Doklad bez automobilu se omezí sám za sebe, což stačí u automobilu
s jediným dokladem. **Dobropis** vrací odpočet jen v rozsahu, v jakém daň
automobilu klesne pod limit; bez automobilu vrátí celou svou daň do výše
limitu, takže dobropis k automobilu koupenému nad limit automobil
potřebuje.

**Když rozdělení přestane platit.** Daň se rozdělí při výpočtu dokladu.
Je-li mezitím zaúčtován jiný doklad téhož automobilu, nebo je automobil
nastaven až dodatečně, zaúčtování se odmítne; **Přepočítat limit § 72** na
dokladu daň spočte znovu (nastavení automobilu to udělá samo). Zaúčtovaný
doklad automobilu nelze vrátit do konceptu, dokud jsou zaúčtovány pozdější
doklady téhož automobilu: nejprve vraťte ty.

## V přiznání a kontrolním hlášení {#reporting}

- **DPHDP3:** základ daně v plné výši a odpočtená daň na ř. 40 (ř. 43
  u pořízení z jiného členského státu a u dovozu) a na ř. 47. Přiznaná
  daň zůstává v plné výši na ř. 3, ř. 7 nebo ř. 9. Dovoz, u něhož daň
  vyměřil celní úřad, má základ v plné výši a odpočtenou daň na ř. 42
  a ř. 47 a do kontrolního hlášení se neuvádí.
- **Kontrolní hlášení:** doklad je řádkem oddílu B.2 se základem v plné
  výši a daní do výše limitu.
- Doklad, který neodpočte nic, protože limit byl vyčerpán, na těchto
  řádcích základ nemá a řádkem B.2 není.
- **Faktura za automobil po splatnosti**
  ([§ 74b](module:l10n_cz_vat_return#par74b)): oprava vrací tu část
  neuhrazené daně, kterou faktura odpočetla, ve stejném poměru jako faktura,
  nikoli celou daň z neuhrazené části.
- **DPPO:** evidence daňových odpisů počítá odpisový plán automobilu
  z 2 000 000 Kč, je-li na majetku zaškrtnuto *Apply Vehicle Depreciation
  Cap*; viz [evidence](module:account_asset_tax#usage).

## Od roku 2027: limit se ruší {#repeal-2027}

Zákon č. 180/2026 Sb. (část třetí, bod 9) ruší § 72 odst. 3, 4 a 10
s účinností od **1. ledna 2027**. Limit 2 000 000 Kč pro daňové odpisy
podle § 30e zákona o daních z příjmů zůstává, tentýž zákon jej nemění.
Modul se řídí přechodnými ustanoveními zákona (§ 33 odst. 4 až 6) podle
dvou dat na každé faktuře: dne uskutečnění plnění a dne, kdy byl automobil
nebo technické zhodnocení, za které faktura je, uveden do stavu způsobilého
k užívání (pole *Uvedeno do stavu způsobilého k užívání* na záložce *Další
informace* vedle automobilu).

- **Plnění uskutečněné od 1. ledna 2027** se odpočítá celé. Zrušená
  ustanovení se na ně nevztahují a z limitu automobilu nic nespotřebuje.
- **Plnění uskutečněné od 1. ledna 2024 pro automobil nebo zhodnocení
  uvedené do stavu způsobilého k užívání od 1. ledna 2027** se také
  odpočítá celé (§ 33 odst. 5), například záloha zaplacená v roce 2026 za
  automobil dodaný v roce 2027. Den uvedení do užívání vyplňte před
  zaúčtováním.
- **Automobil nebo zhodnocení uvedené do užívání před rokem 2027** zůstává
  v limitu pro to, co se pod ním odpočetlo, a pozdější změna odpočtu,
  například dobropis v roce 2027, k limitu přihlédne (§ 33 odst. 4).
- Není-li den uvedení do užívání vyplněn, bere se den uskutečnění plnění.

**Navýšení odpočtu uplatněného v limitu (§ 33 odst. 6).** U faktury, jejíž
odpočet byl před rokem 2027 krácen limitem, za automobil nebo zhodnocení
uvedené do užívání od 1. ledna 2027, lze odpočet zvýšit až do plné výše
daně v dodatečném daňovém přiznání za období původního odpočtu, **nejpozději
do 31. ledna 2027**. Vyplňte den uvedení do užívání na zaúčtované faktuře:
faktura pak ukáže upozornění a najdete ji pod filtrem *Navýšení odpočtu
u automobilu*. Faktura sama se nemění. Daň, která šla do ceny automobilu,
přeúčtujte zpět na 343 a dodatečné přiznání podejte sami.

## Omezení {#limitations}

- **Které vozidlo je omezeno, rozhodujete vy.** Modul nezná kategorii
  vozidla, výjimky § 72 odst. 10 ani to, zda je leasing finanční; omezuje
  doklady, na které daň pro automobil použijete.
- **Jen sazba 21 %**: automobil ani jeho technické zhodnocení se
  sníženou sazbou nedodává. V tuzemsku, z jiného členského státu a při
  dovozu. Služba ze zahraničí a tuzemské přenesení daňové povinnosti daň
  pro automobil nemají.
- **Základ daně při dovozu zadáváte sami.** Daň při dovozu se počítá
  z celní hodnoty včetně cla, ne z ceny na faktuře dodavatele; daň pro
  dovezený automobil použijte na dokladu, kterým tento základ účtujete.
  Na dokladu celního úřadu, kterému dlužíte jen daň, zadejte základ s daní
  *21% EX G.Zvyk M1* a druhým řádkem na stejném účtu bez daně jej zase
  odečtěte.
- **Bez poměrného a kráceného odpočtu.** Automobil užívaný zčásti mimo
  ekonomickou činnost (§ 75) se vykazuje s poměrným základem a plátce
  s koeficientem (§ 76) odpočte ještě méně; ani jedno se nepočítá. Stejně
  tak oprava podle § 77a u automobilu, který se stane dlouhodobým majetkem
  později (ř. 45; od roku 2027 zrušena, u automobilu pořízeného dříve ji
  však § 33 odst. 7 zákona č. 180/2026 Sb. ponechává).
- **Jeden automobil na doklad.** Doklad na dva omezené automobily by jim
  dal jeden limit; zadejte je jako dva doklady.
- **Doklady se počítají podle zaúčtování, ne podle data.** Dodatečně zadaný
  doklad dřívějšího zhodnocení dostane to, co pozdější ponechaly.
- **Nevykázání dokladu, který neodpočte nic,** je náš výklad informace GFŘ,
  která popisuje odpočet nižší než daň na dokladu.
- **Zálohy** na automobil jsou doklady automobilu jako každé jiné: nastavte
  na nich automobil.

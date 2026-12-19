---
title: Zákonné platby SK
summary: Slovenské pravidlá rozpoznania platieb daní, sociálneho a zdravotného poistenia, miezd a dane z finančných transakcií na bankových výpisoch.
verified: 19.0.1.0.0
---

## Na čo slúži {#purpose}

Slovenské pravidlá pre [Zákonné platby CZ/SK](module:l10n_cssk_statutory_payment):
podľa čoho slovenský bankový pohyb prezradí, že platí daň, sociálne alebo
zdravotné poistenie, mzdu alebo daň z finančných transakcií, za aké obdobie,
a či ho možno zaúčtovať bez kontroly človekom.

## Dane: druh dane určuje účet {#taxes}

Daň sa platí na vlastný účet daňovníka v Štátnej pokladnici (kód banky 8180).
Číslo účtu tvorí šesťmiestne **predčíslie, ktoré určuje druh dane**, a desať
číslic **osobného účtu daňovníka (OÚD)**
([vyhláška č. 378/2011 Z. z.](law:sk/2011/378)):

| Predčíslie | Daň | Druh platby |
|---|---|---|
| 500240 | daň z pridanej hodnoty | DPH |
| 500259 | preddavky na daň zo závislej činnosti | Preddavky na daň zo závislej činnosti |
| 500267 | daň vyberaná zrážkou | Daň vyberaná zrážkou |
| 500224, 500232 | daň z príjmov právnických osôb | Daň z príjmov |
| 500208, 500216 | daň z príjmov fyzických osôb | Daň z príjmov |
| 501120, 501139 | zabezpečenie dane (§ 44) | Zabezpečenie dane (§ 44) |
| 501163 | daň z motorových vozidiel | Daň z motorových vozidiel |
| 501403 | daň z finančných transakcií | Daň z finančných transakcií |
| 501219, 501382, 501390, 501411 | daň z poistenia, osobitný odvod, daň zo sladených nápojov, dorovnávacia daň | Ostatné dane (návrh, nezaúčtuje sa automaticky) |

**Variabilný symbol** určuje obdobie, nie daň: `1100` (preddavok alebo
zabezpečenie), `1700` (daň z priznania alebo zrážková) či `8100` (preddavok,
ktorý platí zamestnanec) a za ním `MMRRRR`, kde MM je mesiac (01–12),
štvrťrok (41–44) alebo celý rok (00, 99). DPH za jún, preddavok na daň zo
závislej činnosti za jún aj preddavok na daň z motorových vozidiel za jún majú
rovnaký symbol `1100062026`; rozlíši ich len predčíslie účtu, a preto sa tieto
pravidlá pozerajú na účet.

**Daň za niekoho iného.** Desať číslic za predčíslím určuje daňovníka.
Ak v **Účtovníctvo → Nastavenia → Banka a hotovosť** zadáte OÚD firmy, daň
zaplatená na účet iného daňovníka (napríklad daň z príjmov konateľa zaplatená
z účtu firmy) sa stále rozpozná, ale nikdy sa nezaúčtuje automaticky, pretože
nie je daňou firmy.

## Sociálne a zdravotné poistenie {#insurance}

- **Sociálna poisťovňa** ([zákon č. 461/2003 Z. z.](law:sk/2003/461)): účet
  v Štátnej pokladnici s konštantným symbolom `3118` (`3114` pri platbe na
  základe rozhodnutia); špecifický symbol nesie obdobie `MMRRRR`. Konštantný
  symbol `1118` sú sankcie: rozpoznajú sa ako *pokuty a penále* a nikdy sa
  nezaúčtujú automaticky.
- **Zdravotné poisťovne** ([zákon č. 580/2004 Z. z.](law:sk/2004/580)):
  VšZP, Dôvera a Union podľa názvu na účte v Štátnej pokladnici; špecifický
  symbol nesie obdobie.

## Mzdy a daň z finančných transakcií {#other}

- **Mzdy**: konštantný symbol `0038` alebo `0138`, bankový zvyk z čias
  Československa pre výplatu mzdy (zvyk, nie zákon: je taký spoľahlivý ako
  mzdový program, ktorý ho nastavil); mzdové programy dávajú mesiac zvyčajne
  do variabilného symbolu v tvare `0000MMRRRR`.
- **Daň z finančných transakcií**, ktorú zráža banka
  ([zákon č. 279/2024 Z. z.](law:sk/2024/279)): variabilný symbol `999`,
  konštantný symbol `8148`, špecifický symbol `RRRRMM`, alebo text banky
  „Transakčná daň …“. Účtuje sa do nákladov (538), nie ako záväzok.

## Len návrhy {#suggestions}

Tieto pravidlá určia druh, ale samy nikdy nezaúčtujú, pretože názov ani slovo
nie sú dôkazom:

- príjemca s názvom Sociálna poisťovňa, zdravotná poisťovňa alebo Finančná
  správa bez jeho účtu (staršie výpisy číslo účtu protistrany často nemajú);
- „Cestná daň“ alebo „daň z motorových vozidiel“ v texte;
- poplatok banky („Poplatok …“, „Vedenie účtu …“) bez účtu protistrany;
- platba na bankový účet zamestnanca (môže ísť o náhradu výdavkov, nie mzdu)
  alebo „mzda“ / „výplata“ v texte.

Vyberte ich v zozname **Zákonné platby**, skontrolujte a použite **Zaúčtovať
zákonné platby**.

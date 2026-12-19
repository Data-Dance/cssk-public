---
title: CZ/SK Přehled DPH
summary: DPH otevřeného období ještě před přiznáním - zaúčtované doklady, koncepty, očekávané faktury, platba a její splatnost.
verified: 19.0.1.0.0
---

## K čemu slouží {#purpose}

Přiznání k DPH se počítá až po uzavření období. Do té doby otázka „kolik
DPH zaplatíme 25.?“ v Odoo odpověď nemá, a přitom na ní záleží: jsou to
peníze, které musí být na účtu, a částka daleko od minulého měsíce
obvykle znamená, že nějaký doklad chybí nebo je špatně.

**Účetnictví → Výkaznictví → Přehled DPH** na ni odpovídá pro libovolný
měsíc nebo čtvrtletí z dokladů, které už v Odoo jsou. Pracuje se
[společným základem přiznání k DPH](module:l10n_cssk_vat_return_base) a
přiznáním dané země ([SK](module:l10n_sk_vat_return),
[CZ](module:l10n_cz_vat_return)): čísla pocházejí z vlastní verze
tiskopisu a vlastního výpočtu přiznání, takže přehled a přiznání se
nemohou rozcházet v tom, co řádek znamená, jen v tom, které doklady už
existují.

Nic se neúčtuje ani nepodává.

## Co ukazuje {#shows}

Otevře se na období, za které se přiznání podává nejblíže: předchozí
měsíc (nebo čtvrtletí), dokud jeho přiznání ještě není exportováno a
lhůta neuplynula, jinak aktuální. Jiné období vyberete v poli *Období*.

| Údaj | Význam |
|---|---|
| Zaúčtováno dosud | DPH k úhradě (kladná) nebo nadměrný odpočet (záporný) jen ze zaúčtovaných dokladů období |
| S koncepty | totéž včetně konceptů faktur a dokladů období tak, jak jsou |
| Očekávané faktury | DPH na vstupu z faktur, které přicházejí každé období a ještě nepřišly (viz níže) |
| Očekávaná platba | *S koncepty* minus *Očekávané faktury* |
| Převedený nadměrný odpočet | co předchozí přiznání převedlo do tohoto období; platbu snižuje |
| Splatnost | 25. den po skončení období, posunutý na nejbližší pracovní den, připadne-li na víkend nebo svátek |
| Zůstatek na účtech | zaúčtovaný zůstatek bankovních účtů společnosti dnes; je-li očekávaná platba vyšší, zobrazí se upozornění |

Doklady patří do období podle stejného pravidla jako v přiznání: prodej
podle DUZP, přijatá faktura podle data odpočtu, je-li zadáno, jinak podle
data účtování. Koncepty podle téhož pravidla.

Karty níže:

- **Řádky přiznání**: každý řádek tiskopisu, který má hodnotu,
  zaúčtováno, z konceptů a celkem; řádky daně a nadměrného odpočtu tučně.
- **Očekávané faktury**: dodavatelé s fakturou alespoň ve třech ze čtyř
  posledních období a bez faktury (zaúčtované ani konceptu) v tomto, s
  poslední fakturou a průměrnou DPH jejich faktur. Typicky telekomunikace,
  hosting, nájem a leasing, dokud se jejich faktura nezadá.
- **Odpočet v jiném období**: faktury zaúčtované v tomto období s datem
  odpočtu v pozdějším a faktury zaúčtované dříve s odpočtem v tomto.
- **Připravenost**: co společnosti ještě chybí k přiznání, tak jak to
  ukazuje samo přiznání.

Tlačítko *Koncepty* otevře započítané koncepty a *Otevřít přiznání* /
*Vytvořit přiznání* vedou na přiznání za období.

## Týdenní přehled {#digest}

V **Účetnictví → Nastavení → Daně → Týdenní přehled DPH** vyberte kanál v
Diskuzi. Každé pondělí ráno do něj OdooBot pošle přehled otevřeného
období: čísla uvedená výše, splatnost a to, co je třeba řešit:

- očekávaná platba je vyšší než zůstatek na účtech;
- přiznání ještě není exportováno a lhůta je do týdne;
- pravidelní dodavatelé, jejichž faktura za období ještě nepřišla;
- společnosti chybí údaje potřebné k přiznání;
- kolik konceptů je v čísle započteno.

Tlačítko *Poslat do kanálu* pošle zobrazené období hned. Bez kanálu se nic
neposílá.

## Omezení {#limits}

- Očekávané faktury jsou odhad: průměr předchozích faktur dodavatele.
- Ručně zadané hodnoty na přiznání (opravy, převáděné částky) se nečtou;
  jen nadměrný odpočet převedený z předchozího přiznání.
- I po exportu či podání přiznání čísla sledují účetnictví, takže ukážou,
  co by změnila oprava.

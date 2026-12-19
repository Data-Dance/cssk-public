---
title: CZ/SK Prehľad DPH
summary: DPH otvoreného obdobia ešte pred priznaním - zaúčtované doklady, koncepty, očakávané faktúry, platba a jej splatnosť.
verified: 19.0.1.0.0
---

## Na čo slúži {#purpose}

Daňové priznanie k DPH sa počíta až po uzavretí obdobia. Dovtedy otázka
„koľko DPH zaplatíme 25.?“ v Odoo odpoveď nemá, a pritom na nej záleží: sú
to peniaze, ktoré musia byť na účte, a suma ďaleko od minulého mesiaca
zvyčajne znamená, že nejaký doklad chýba alebo je zlý.

**Účtovníctvo → Výkazníctvo → Prehľad DPH** na ňu odpovedá pre ktorýkoľvek
mesiac alebo štvrťrok z dokladov, ktoré už v Odoo sú. Pracuje so
[spoločným základom priznania k DPH](module:l10n_cssk_vat_return_base) a
priznaním danej krajiny ([SK](module:l10n_sk_vat_return),
[CZ](module:l10n_cz_vat_return)): čísla pochádzajú z vlastnej verzie
tlačiva a vlastného výpočtu priznania, takže prehľad a priznanie sa
nemôžu rozchádzať v tom, čo riadok znamená, len v tom, ktoré doklady už
existujú.

Nič sa neúčtuje ani nepodáva.

## Čo ukazuje {#shows}

Otvorí sa na obdobie, za ktoré sa priznanie podáva najbližšie:
predchádzajúci mesiac (alebo štvrťrok), kým jeho priznanie ešte nie je
exportované a lehota neuplynula, inak aktuálne. Iné obdobie vyberiete v
poli *Obdobie*.

| Údaj | Význam |
|---|---|
| Zaúčtované doteraz | DPH na úhradu (kladná) alebo nadmerný odpočet (záporný) len zo zaúčtovaných dokladov obdobia |
| S konceptmi | to isté vrátane konceptov faktúr a dokladov obdobia tak, ako sú |
| Očakávané faktúry | DPH na vstupe z faktúr, ktoré prichádzajú každé obdobie a ešte neprišli (pozri nižšie) |
| Očakávaná platba | *S konceptmi* mínus *Očakávané faktúry* |
| Prenesený nadmerný odpočet | čo predchádzajúce priznanie prenieslo do tohto obdobia; platbu znižuje |
| Splatnosť | 25. deň po skončení obdobia, posunutý na najbližší pracovný deň, ak pripadne na víkend alebo deň pracovného pokoja |
| Zostatok na účtoch | zaúčtovaný zostatok bankových účtov spoločnosti dnes; ak je očakávaná platba vyššia, zobrazí sa upozornenie |

Doklady patria do obdobia podľa rovnakého pravidla ako v priznaní: predaj
podľa dňa dodania, prijatá faktúra podľa dátumu odpočtu, ak je zadaný,
inak podľa dátumu účtovania. Koncepty podľa toho istého pravidla.

Karty nižšie:

- **Riadky priznania**: každý riadok tlačiva, ktorý má hodnotu,
  zaúčtované, z konceptov a spolu; riadky dane a nadmerného odpočtu tučne.
- **Očakávané faktúry**: dodávatelia s faktúrou aspoň v troch zo
  štyroch posledných období a bez faktúry (zaúčtovanej ani konceptu) v
  tomto, s poslednou faktúrou a priemernou DPH ich faktúr. Typicky
  telekomunikácie, hosting, nájom a leasing, kým sa ich faktúra nezadá.
- **Odpočet v inom období**: faktúry zaúčtované v tomto období s dátumom
  odpočtu v neskoršom a faktúry zaúčtované skôr s odpočtom v tomto.
- **Pripravenosť**: čo spoločnosti ešte chýba na priznanie, tak ako to
  ukazuje samotné priznanie.

Tlačidlo *Koncepty* otvorí započítané koncepty a *Otvoriť priznanie* /
*Vytvoriť priznanie* vedú na priznanie za obdobie.

## Týždenný prehľad {#digest}

V **Účtovníctvo → Nastavenia → Dane → Týždenný prehľad DPH** vyberte kanál
v Diskusii. Každý pondelok ráno doň OdooBot pošle prehľad otvoreného
obdobia: čísla uvedené vyššie, splatnosť a to, čo treba riešiť:

- očakávaná platba je vyššia ako zostatok na účtoch;
- priznanie ešte nie je exportované a lehota je do týždňa;
- pravidelní dodávatelia, ktorých faktúra za obdobie ešte neprišla;
- spoločnosti chýbajú údaje potrebné na priznanie;
- koľko konceptov je v čísle započítaných.

Tlačidlo *Poslať do kanála* pošle zobrazené obdobie hneď. Bez kanála sa
nič neposiela.

## Obmedzenia {#limits}

- Očakávané faktúry sú odhad: priemer predchádzajúcich faktúr dodávateľa.
- Ručne zadané hodnoty na priznaní (opravy, prenášané sumy) sa nečítajú;
  len nadmerný odpočet prenesený z predchádzajúceho priznania.
- Aj po exporte či podaní priznania čísla sledujú účtovníctvo, takže
  ukážu, čo by zmenila oprava.

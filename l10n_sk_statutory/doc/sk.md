---
title: SK statutárne číselníky
summary: Slovenské daňové úrady, aby spoločnosť mohla určiť daňový úrad, ktorému posiela elektronické podania.
verified: 19.0.1.1.2
---

## Na čo slúži {#purpose}

Slovenské elektronické podania finančnej správe — medzi nimi daňové
priznanie k DPH a súhrnný výkaz — uvádzajú daňový úrad, ktorému sú určené.
Modul plní číselník daňových úradov modulu
[module:l10n_cssk_core](module:l10n_cssk_core) slovenskými údajmi:

- **slovenské daňové úrady**: osem krajských úradov — Daňový úrad
  Bratislava, Trnava, Trenčín, Nitra, Žilina, Banská Bystrica, Prešov a
  Košice — a Daňový úrad pre vybrané daňové subjekty, každý s adresou a
  telefónnym číslom ústredne.

Typy daňových subjektov *Fyzická osoba* a *Právnická osoba*, ktoré kedysi
prinášal tento modul, sú priamo súčasťou
[module:l10n_cssk_core](module:l10n_cssk_core), aby ich slovenské aj české
kontakty mali v každej databáze.

Keďže sú tieto údaje v slovenskom module, do českej databázy sa nenačítajú.

## Nastavenie {#setup}

*Nastavenia → Užívatelia & spoločnosti → Spoločnosti*, otvorte spoločnosť a
vyplňte:

| Pole | Čo zadať |
|---|---|
| Daňový úrad | Daňový úrad, u ktorého je spoločnosť registrovaná. |
| Typ subjektu | *Právnická osoba* alebo *Fyzická osoba*. |

Daňový úrad sa dá nastaviť aj v *Účtovníctvo → Konfigurácia → Nastavenia*,
blok *Česká / slovenská lokalizácia*, pole *Predvolený správca dane*. Zoznam
úradov je v *Účtovníctvo → Konfigurácia → CZ/SK lokalizácia → Daňové úrady*.

## Ako ho podania používajú {#usage}

Slovenské XML schémy podaní nemajú pre daňové úrady číselník: úrad je
voľný text (prvok `danovyUrad`). Formulár finančnej správy však úrady ponúka
ako zoznam, text s ním porovnáva a krajské úrady v ňom uvádza len sídlom.
*Kód podania* každého krajského úradu preto obsahuje jeho sídlo, napríklad
*Žilina*, a práve tento text zapíšu do súboru moduly
[module:l10n_sk_vat_return](module:l10n_sk_vat_return) a
[module:l10n_sk_ec_sales](module:l10n_sk_ec_sales). Pri inom znení formulár
načíta súbor s prázdnym poľom *Daňový úrad*. Jedinou výnimkou zo sídla je úrad pre
vybrané subjekty: formulár ho uvádza ako *Úrad pre vybrané hospodárske
subjekty* a taký je aj jeho kód.

## Obmedzenia {#limitations}

- Zoznam úradov je zostavený ručne; v Odoo nie je oficiálny zoznam, z ktorého
  by sa dal načítať. Ak sa úrady zlúčia alebo premenujú, upravte záznamy.
- Adresy a telefónne čísla sa automaticky neaktualizujú; ak ich používate,
  overte ich.
- *Typ subjektu* zatiaľ nezapisuje do súboru žiadne slovenské podanie. Panel
  pripravenosti účtovnej závierky a daňového priznania k dani z príjmov ho
  pri prázdnom poli pripomenie ako upozornenie.
- Záznamy sa načítajú raz a pri aktualizácii modulu sa neprepisujú, takže
  vaše úpravy zostanú — ale ani opravy z novšej verzie sa do existujúcej
  databázy nedostanú.

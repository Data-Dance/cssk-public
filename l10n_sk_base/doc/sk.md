---
title: Slovenská základná lokalizácia (DIČ)
summary: Nainštaluje vlastné pole Odoo pre slovenské DIČ a prenesie doň DIČ zo starších polí, aby všetky slovenské moduly čítali jedno číslo.
verified: 19.0.3.0.0
---

## Na čo slúži {#purpose}

Slovenský podnikateľ má až tri identifikátory a každý je iné číslo:

| Identifikátor | Význam | Pole v Odoo |
|---|---|---|
| **IČO** | identifikačné číslo organizácie | *IČO* (`company_registry`) |
| **DIČ** | daňové identifikačné číslo pridelené pri registrácii na daň z príjmov, desať číslic | **DIČ** |
| **IČ DPH** | identifikačné číslo pre daň, spravidla `SK` a DIČ | pole DPH (`vat`) |

Kto je registrovaný na daň z príjmov, ale nie je platiteľom DPH, má DIČ a
**nemá IČ DPH**, preto DIČ potrebuje vlastné pole.

Od decembra 2026 má toto pole priamo Odoo, v module *Slovak - E-Invoicing
(Peppol)* (`l10n_sk_peppol`): **DIČ** na každom kontakte a **DIČ**
spoločnosti ako tú istú hodnotu na jej vlastnom kontakte. Tento modul obe polia
kedysi pridával; teraz namiesto toho nainštaluje modul Odoo, takže všetky naše
slovenské moduly čítajú to isté pole, ktoré používa aj Peppol v Odoo: slovenská
faktúra ho tlačí a daňové priznania k dani z príjmov, účtovná závierka, mzdové
výkazy a ďalšie slovenské podania ho uvádzajú v XML. S modulom
[module:partner_autocomplete_orsf_sk](module:partner_autocomplete_orsf_sk)
sa vyplní z verejných registrov.

V Česku takéto pole netreba: tam je *DIČ* priamo číslo pre DPH, ktoré už drží
pole DPH v Odoo.

## Právny rámec {#legal}

DIČ prideľuje správca dane pri registrácii daňového subjektu a daňový subjekt
je povinný ho uvádzať pri styku so správcom dane —
[§ 67 ods. 7 daňového poriadku](law:sk/2009/563#paragraf-67.odsek-7).

## Kam ho zadať {#usage}

- **Kontakty.** Pri kontakte s krajinou Slovensko sa pole **DIČ** zobrazí
  pri poli DPH. Patrí spoločnosti, nie jej jednotlivým kontaktným osobám:
  osoba pod spoločnosťou zobrazuje a používa DIČ spoločnosti, rovnako ako Odoo
  zaobchádza s IČ DPH.
- **Vaša spoločnosť.** *Nastavenia → Spoločnosti → vaša spoločnosť*: pole
  **DIČ**, ak je krajinou spoločnosti Slovensko. Je to DIČ kontaktu
  spoločnosti, takže zmena na jednom mieste sa prejaví na oboch.

**Prázdne DIČ Odoo doplní z IČ DPH**, teda z čísla pre DPH bez predpony `SK`.
Pri takmer každom platiteľovi DPH je to správne, no tam, kde na tom záleží,
číslo skontrolujte — na vlastnej spoločnosti a na kontaktoch, ktorým
fakturujete cez Peppol, kde je DIČ adresou doručenia faktúry. DIČ, ktoré
zadáte, sa nikdy nenahradí.

Pole sa nekontroluje; zadajte desať číslic tak, ako boli pridelené.

## Prechod zo starších verzií {#upgrade}

Aktualizácia tohto modulu nainštaluje modul Odoo `l10n_sk_peppol`, ktorý
vyžaduje Odoo 19.0 zo 4. decembra 2026 alebo novšie; najprv aktualizujte
zdrojový kód Odoo. Už zadané DIČ zostanú, kde sú, lebo pole Odoo má rovnaký
názov ako to naše.

Pri prvej inštalácii modul navyše zozbiera DIČ zo starších miest — zo
spoločného poľa starého jadra CZ/SK alebo z poľa spoločnosti, ktoré si viedli
niektoré slovenské mzdové moduly — a presunie ho do poľa DIČ. Nahradí prázdne
DIČ alebo také, ktoré Odoo práve doplnilo z IČ DPH; ručne zadanú hodnotu nikdy
neprepíše. Ručne netreba robiť nič.

## Obmedzenia {#limitations}

- Formát sa nekontroluje: neoveruje sa dĺžka, číslice ani zhoda s IČ DPH.
- Pole sa zobrazuje len pri kontaktoch a spoločnostiach s krajinou Slovensko.
- Vlastný slovenský preklad Odoo na niektorých obrazovkách označuje ako *DIČ*
  aj pole DPH. Nezameňte ich: pole DPH obsahuje IČ DPH s predponou `SK`.

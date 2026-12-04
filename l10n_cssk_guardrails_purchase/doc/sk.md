---
title: CZ/SK zákonné kontroly — nákup
summary: Upozorní na prijatú faktúru, ktorá fakturuje viac, než bolo na nákupnej objednávke prijaté, alebo za inú cenu, než bolo objednané, a povie, čo skontrolovať.
verified: 19.0.1.0.0
family: l10n_cssk_guardrails#purchase
---

Tento modul sa nainštaluje sám, keď sú nainštalované zákonné kontroly ([module:l10n_cssk_guardrails](module:l10n_cssk_guardrails)) aj Nákup so Skladom (`purchase_stock`). Pridá dve účtovné kontroly prijatých faktúr vytvorených z nákupnej objednávky. Obe sa ukážu v upozornení na faktúre, keď spoločnosť zapne **Zákonné upozornenia na dokladoch**, a v kontrole obdobia.

### Fakturované množstvo nie je prijaté {#bill-qty-not-received}

Riadok faktúry za tovar, ktorého riadok nákupnej objednávky je vyfakturovaný na viac, než bolo prijaté. Slovami účtovníčky: po spárovaní PO a faktúry nedosiahne množstvo a čiastky na faktúru, lebo tovar nie je prijatý.

Množstvá sa porovnávajú v jednotke riadku objednávky, za túto faktúru spolu s predchádzajúcimi faktúrami riadku, takže sa hlási tá faktúra, ktorá prijaté množstvo prekročí. Služby a riadky objednávky, ktorých prijaté množstvo sa zadáva ručne, sa nehlásia.

Čo skontrolovať:

- **Sklad**: je príjemka potvrdená? Potvrďte ju so skutočne prijatým množstvom.
- Ak bolo dodané menej, než je vyfakturované, faktúra má obsahovať len prijaté množstvo: obnovte návrh a opravte množstvo, alebo si od dodávateľa vyžiadajte dobropis.
- **Produkt › Nákup › Kontrolná politika**: pri *Podľa prijatého množstva* Odoo navrhne na faktúru len to, čo bolo prijaté.

### Fakturovaná cena sa líši od nákupnej objednávky {#bill-price-not-po}

Riadok faktúry, ktorého jednotková cena po zľave sa od ceny riadku nákupnej objednávky líši o viac než zaokrúhlenie meny. Cena objednávky sa prepočíta na jednotku faktúry. Faktúra v inej mene než objednávka sa nehlási.

Čo skontrolovať: ktorá cena je správna? Ak cena dodávateľa, opravte nákupnú objednávku (a pre ďalšie objednávky cenník dodávateľa na produkte) a vytvorte faktúru z objednávky znova. Ak cena objednávky, vyžiadajte si od dodávateľa opravenú faktúru alebo dobropis.

Tieto kontroly pokazia účtovníctvo a ocenenie zásob, nie podanie k DPH, takže ich žiadny panel pripravenosti podaní neuvádza.

Kde je nainštalované trojcestné párovanie Odoo Enterprise (*Uvoľniť na úhradu*), obe kontroly sa namiesto toho riadia jeho verdiktom na každom riadku faktúry: pozri [module:l10n_cssk_guardrails_3way_match](module:l10n_cssk_guardrails_3way_match).

---
title: CZ/SK zákonné kontroly — nákup
summary: Upozorní na přijatou fakturu, která fakturuje víc, než bylo na nákupní objednávce přijato, nebo za jinou cenu, než bylo objednáno, a řekne, co zkontrolovat.
verified: 19.0.1.0.0
family: l10n_cssk_guardrails#purchase
---

Tento modul se nainstaluje sám, jsou-li nainstalované zákonné kontroly ([module:l10n_cssk_guardrails](module:l10n_cssk_guardrails)) i Nákup se Skladem (`purchase_stock`). Přidá dvě účetní kontroly přijatých faktur vytvořených z nákupní objednávky. Obě se ukážou v upozornění na faktuře, když společnost zapne **Zákonná upozornění na dokladech**, a v kontrole období.

### Fakturované množství není přijato {#bill-qty-not-received}

Řádek faktury za zboží, jehož řádek nákupní objednávky je vyfakturovaný na víc, než bylo přijato. Slovy účetní: po spárování objednávky a faktury nedosáhne množství a částky na fakturu, protože zboží není přijato.

Množství se porovnávají v jednotce řádku objednávky, za tuto fakturu spolu s předchozími fakturami řádku, takže se hlásí ta faktura, která přijaté množství překročí. Služby a řádky objednávky, jejichž přijaté množství se zadává ručně, se nehlásí.

Co zkontrolovat:

- **Sklad**: je příjemka potvrzená? Potvrďte ji se skutečně přijatým množstvím.
- Bylo-li dodáno méně, než je vyfakturováno, faktura má obsahovat jen přijaté množství: resetujte ji na návrh a opravte množství, nebo si od dodavatele vyžádejte dobropis.
- **Produkt › Nákup › Zásady kontroly**: při *Na přijatém množství* Odoo navrhne na fakturu jen to, co bylo přijato.

### Fakturovaná cena se liší od nákupní objednávky {#bill-price-not-po}

Řádek faktury, jehož jednotková cena po slevě se od ceny řádku nákupní objednávky liší o víc než zaokrouhlení měny. Cena objednávky se přepočítá na jednotku faktury. Faktura v jiné měně než objednávka se nehlásí.

Co zkontrolovat: která cena je správná? Je-li to cena dodavatele, opravte nákupní objednávku (a pro další objednávky dodavatelský ceník na produktu) a vytvořte fakturu z objednávky znovu. Je-li to cena objednávky, vyžádejte si od dodavatele opravenou fakturu nebo dobropis.

Tyto kontroly pokazí účetnictví a ocenění zásob, ne podání k DPH, takže je žádný panel připravenosti podání neuvádí.

Kde je nainstalované třícestné párování Odoo Enterprise (*Uvolnit k platbě*), obě kontroly se místo toho řídí jeho verdiktem na každém řádku faktury: viz [module:l10n_cssk_guardrails_3way_match](module:l10n_cssk_guardrails_3way_match).

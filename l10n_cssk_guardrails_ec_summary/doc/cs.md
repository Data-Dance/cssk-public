---
title: CZ/SK zákonné kontroly — souhrnné hlášení
summary: Proč tato faktura není v souhrnném hlášení? Vypíše doklady období, které vypadají jako plnění uvnitř EU, ale v hlášení chybí nebo jsou v chybném řádku, každý s důvodem.
verified: 19.0.1.3.0
family: l10n_cssk_guardrails#adapters
---

Naše souhrnné hlášení ([module:l10n_cssk_ec_summary_base](module:l10n_cssk_ec_summary_base)) vykáže řádek jen tehdy, když jeho daň nese **kód pro souhrnné hlášení**. Prodej, který vypadá jako plnění uvnitř EU, ale jeho daně kód nemají, se potichu vynechá a hlášení vyjde neúplné nebo prázdné. Tento modul se nainstaluje sám se souhrnným hlášením a přidá do zákonných kontrol dvě pravidla a na formulář hlášení tlačítko **Doklady s problémem**. Tlačítko spustí obě pravidla za období hlášení a otevře nálezy. Období je stejné jako v hlášení, takže se posuzují přesně ty doklady, které hlášení bere v úvahu.

### Není v souhrnném hlášení {#ec-not-in-statement}

Prodej zákazníkovi v jiném členském státě nebo zákazníkovi, který uvádí jeho DIČ, s řádky, které hlášení vynechá. Každý řádek má svůj důvod:

- daň 0 % bez kódu pro souhrnné hlášení (nejčastější chyba nastavení);
- DPH účtovaná zákazníkovi se zahraničním DIČ z EU;
- žádná daň.

DPH účtovaná zákazníkovi bez DIČ je prodej spotřebiteli, který do hlášení oprávněně nepatří, a nehlásí se. Plnění osvobozené podle tuzemského osvobození je oprávněně za 0 % a v hlášení není; zamítněte ho s tímto důvodem.

### Chybný řádek v souhrnném hlášení {#ec-row-wrong}

Doklad, který hlášení obsahuje, v řádku, který bude chybný nebo zablokovaný:

- zákazník nemá DIČ, takže kontrola VIES při exportu odmítne celé hlášení;
- zákazník nemá zemi;
- zákazník je tuzemský nebo mimo EU.

### Na panelu připravenosti {#panel}

Panel připravenosti hlášení také vypíše po jednom řádku na pravidlo, co zákonné kontroly týkající se souhrnného hlášení najdou v jeho období: dvě pravidla výše, zboží uvnitř EU za 0 % bez platného DIČ, DIČ odběratelů (prefix vůči zemi, nepotvrzené ve VIES, bez země) a fiskální pozice ve špatném pořadí. Partner, od kterého se v období jen nakupovalo, se neuvádí. Zamítnuté nálezy a pravidla vypnutá pro společnost se vynechají, každý řádek je jen upozornění a na podaném hlášení se nic nezobrazí. **Otevřít nálezy** otevře nálezy období seskupené podle pravidla.

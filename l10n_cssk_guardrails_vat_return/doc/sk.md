---
title: CZ/SK zákonné kontroly — daňové priznanie k DPH
summary: Panel pripravenosti daňového priznania k DPH vypíše, čo zákonné kontroly našli v jeho období, po pravidlách, s dokladmi na opravu.
verified: 19.0.1.0.1
family: l10n_cssk_guardrails#filing-panels
---

Tento modul sa nainštaluje sám, keď sú nainštalované zákonné kontroly ([module:l10n_cssk_guardrails](module:l10n_cssk_guardrails)) aj naše daňové priznanie k DPH ([module:l10n_cssk_vat_return_base](module:l10n_cssk_vat_return_base)). Panel pripravenosti priznania potom pre každú kontrolu, ktorá v spoločnosti a období priznania niečo našla, ukáže jeden riadok:

- tuzemská DPH fakturovaná podnikateľovi z EÚ;
- tovar v rámci EÚ za 0 % bez platného IČ DPH;
- partner z EÚ bez krajiny;
- faktúra dodávateľa z EÚ bez samozdanenej DPH;
- daň bez daňových značiek (ak tú daň už nemenuje vlastná kontrola priznania);
- fiškálne pozície v nesprávnom poradí;
- riadok faktúry bez dane a daň, ktorá sa líši od tej, ktorú Odoo navrhuje z produktu a fiškálnej pozície.

Každý riadok uvedie, koľkých dokladov (partnerov, daní, …) sa týka, vymenuje prvé z nich a povie, ako ich opraviť. Pri jednom zázname ho odkaz otvorí; pri viacerých **Otvoriť zistenia** zaktualizuje zistenia obdobia a otvorí ich zoskupené podľa pravidla, kde sa dá každé opraviť alebo zamietnuť s dôvodom.

### Čo panel vynechá {#left-out}

- zistenia zamietnuté s dôvodom, kým sa údaje, ktoré posudzovali, nezmenia;
- pravidlá vypnuté pre spoločnosť (**Zákonné kontroly › Pravidlá zákonných kontrol**) a pravidlá, ktoré v období neplatia;
- poznámky druhu *info* (napríklad keď v databáze vôbec nebeží kontrola vo VIES).

### Nikdy neblokuje {#advisory}

Každý riadok je označený **Skontrolovať**. Export odmietne presne to, čo odmietal predtým; zákonné kontroly informujú, nerozhodujú. Riadky sa zobrazujú, kým sa na priznaní pracuje (návrh, náhľad, exportované). Obdobie podaného priznania je uzamknuté, takže jeho doklady sa opravujú dodatočným priznaním, kde sa riadky ukážu znova.

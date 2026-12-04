---
title: CZ/SK zákonné kontroly — kontrolný výkaz
summary: Panel pripravenosti kontrolného výkazu (KV DPH / KH) vypíše, čo zákonné kontroly našli v jeho období, po pravidlách, s dokladmi na opravu.
verified: 19.0.1.0.1
family: l10n_cssk_guardrails#filing-panels
---

Tento modul sa nainštaluje sám, keď sú nainštalované zákonné kontroly ([module:l10n_cssk_guardrails](module:l10n_cssk_guardrails)) aj náš kontrolný výkaz ([module:l10n_cssk_kv_kh_base](module:l10n_cssk_kv_kh_base): slovenský kontrolný výkaz DPH a české kontrolní hlášení). Panel pripravenosti výkazu potom pre každú kontrolu, ktorá v spoločnosti a období výkazu niečo našla, ukáže jeden riadok:

- tuzemská DPH fakturovaná podnikateľovi z EÚ: doklad sa dostane do oddielu tuzemských dodaní, kam nepatrí;
- faktúra dodávateľa z EÚ bez samozdanenej DPH: chýba v oddieloch prenesenia daňovej povinnosti (SK B.1, CZ A.2);
- prefix IČ DPH nezodpovedá krajine partnera: tieto oddiely uvádzajú IČ DPH protistrany;
- riadok faktúry bez dane: nedostane sa do žiadneho oddielu výkazu;
- daň, ktorá sa líši od tej, ktorú Odoo navrhuje z produktu a fiškálnej pozície: doklad sa môže dostať do zlého oddielu.

Výkaz vyberá podľa nastavenia daní, nie podľa daňových značiek, takže kontrola daní bez značiek sa ho netýka, a dodania v rámci EÚ neobsahuje, takže ani kontroly oslobodenia.

Každý riadok uvedie, koľkých dokladov alebo partnerov sa týka, vymenuje prvé z nich a povie, ako ich opraviť. Pri jednom zázname ho odkaz otvorí; pri viacerých **Otvoriť zistenia** zaktualizuje zistenia obdobia a otvorí ich zoskupené podľa pravidla.

### Čo panel vynechá {#left-out}

- zistenia zamietnuté s dôvodom, kým sa údaje, ktoré posudzovali, nezmenia;
- pravidlá vypnuté pre spoločnosť (**Zákonné kontroly › Pravidlá zákonných kontrol**) a pravidlá, ktoré v období neplatia;
- poznámky druhu *info*.

### Nikdy neblokuje {#advisory}

Každý riadok je označený **Skontrolovať**: export odmietne presne to, čo odmietal predtým. Riadky sa zobrazujú, kým sa na výkaze pracuje (návrh, náhľad, exportované), nie na podanom; oprava sa podáva ako nový výkaz, kde sa ukážu znova.

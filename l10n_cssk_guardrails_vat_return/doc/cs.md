---
title: CZ/SK zákonné kontroly — přiznání k DPH
summary: Panel připravenosti přiznání k DPH vypíše, co zákonné kontroly našly v jeho období, po pravidlech, s doklady k opravě.
verified: 19.0.1.0.1
family: l10n_cssk_guardrails#filing-panels
---

Tento modul se nainstaluje sám, když jsou nainstalované zákonné kontroly ([module:l10n_cssk_guardrails](module:l10n_cssk_guardrails)) i naše přiznání k DPH ([module:l10n_cssk_vat_return_base](module:l10n_cssk_vat_return_base)). Panel připravenosti přiznání pak pro každou kontrolu, která ve společnosti a období přiznání něco našla, ukáže jeden řádek:

- tuzemská DPH účtovaná podnikateli z EU;
- zboží uvnitř EU za 0 % bez platného DIČ;
- partner z EU bez země;
- faktura dodavatele z EU bez přiznané daně;
- daň bez daňových značek (pokud tu daň už nejmenuje vlastní kontrola přiznání);
- fiskální pozice ve špatném pořadí;
- řádek faktury bez daně a daň, která se liší od té, kterou Odoo navrhuje z produktu a fiskální pozice.

Každý řádek uvede, kolika dokladů (partnerů, daní, …) se týká, vyjmenuje první z nich a řekne, jak je opravit. U jednoho záznamu ho odkaz otevře; u více **Otevřít nálezy** zaktualizuje nálezy období a otevře je seskupené podle pravidla, kde lze každý opravit nebo zamítnout s důvodem.

### Co panel vynechá {#left-out}

- nálezy zamítnuté s důvodem, dokud se údaje, které posuzovaly, nezmění;
- pravidla vypnutá pro společnost (**Zákonné kontroly › Pravidla zákonných kontrol**) a pravidla, která v období neplatí;
- poznámky druhu *info* (například když v databázi vůbec neběží kontrola ve VIES).

### Nikdy neblokuje {#advisory}

Každý řádek je označen **Zkontrolovat**. Export odmítne přesně to, co odmítal dříve; zákonné kontroly informují, nerozhodují. Řádky se zobrazují, dokud se na přiznání pracuje (návrh, náhled, exportováno). Období podaného přiznání je uzamčené, takže jeho doklady se opravují dodatečným přiznáním, kde se řádky ukážou znovu.

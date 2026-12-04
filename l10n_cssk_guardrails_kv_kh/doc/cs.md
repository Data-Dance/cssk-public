---
title: CZ/SK zákonné kontroly — kontrolní hlášení
summary: Panel připravenosti kontrolního hlášení (KV DPH / KH) vypíše, co zákonné kontroly našly v jeho období, po pravidlech, s doklady k opravě.
verified: 19.0.1.0.1
family: l10n_cssk_guardrails#filing-panels
---

Tento modul se nainstaluje sám, když jsou nainstalované zákonné kontroly ([module:l10n_cssk_guardrails](module:l10n_cssk_guardrails)) i naše kontrolní hlášení ([module:l10n_cssk_kv_kh_base](module:l10n_cssk_kv_kh_base): slovenský kontrolný výkaz DPH a české kontrolní hlášení). Panel připravenosti hlášení pak pro každou kontrolu, která ve společnosti a období hlášení něco našla, ukáže jeden řádek:

- tuzemská DPH účtovaná podnikateli z EU: doklad se dostane do oddílu tuzemských plnění, kam nepatří;
- faktura dodavatele z EU bez přiznané daně: chybí v oddílech přenesené daňové povinnosti (SK B.1, CZ A.2);
- prefix DIČ neodpovídá zemi partnera: tyto oddíly uvádějí DIČ protistrany;
- řádek faktury bez daně: nedostane se do žádného oddílu hlášení;
- daň, která se liší od té, kterou Odoo navrhuje z produktu a fiskální pozice: doklad se může dostat do špatného oddílu.

Hlášení vybírá podle nastavení daní, ne podle daňových značek, takže kontrola daní bez značek se ho netýká, a plnění uvnitř EU neobsahuje, takže ani kontroly osvobození.

Každý řádek uvede, kolika dokladů nebo partnerů se týká, vyjmenuje první z nich a řekne, jak je opravit. U jednoho záznamu ho odkaz otevře; u více **Otevřít nálezy** zaktualizuje nálezy období a otevře je seskupené podle pravidla.

### Co panel vynechá {#left-out}

- nálezy zamítnuté s důvodem, dokud se údaje, které posuzovaly, nezmění;
- pravidla vypnutá pro společnost (**Zákonné kontroly › Pravidla zákonných kontrol**) a pravidla, která v období neplatí;
- poznámky druhu *info*.

### Nikdy neblokuje {#advisory}

Každý řádek je označen **Zkontrolovat**: export odmítne přesně to, co odmítal dříve. Řádky se zobrazují, dokud se na hlášení pracuje (návrh, náhled, exportováno), ne na podaném; oprava se podává jako nové hlášení, kde se ukážou znovu.

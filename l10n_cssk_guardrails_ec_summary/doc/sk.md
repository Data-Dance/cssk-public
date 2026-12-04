---
title: CZ/SK zákonné kontroly — súhrnný výkaz
summary: Prečo táto faktúra nie je v súhrnnom výkaze? Vypíše doklady obdobia, ktoré vyzerajú ako dodania v rámci EÚ, ale vo výkaze chýbajú alebo sú v nesprávnom riadku, každý s dôvodom.
verified: 19.0.1.3.0
family: l10n_cssk_guardrails#adapters
---

Náš súhrnný výkaz ([module:l10n_cssk_ec_summary_base](module:l10n_cssk_ec_summary_base)) vykáže riadok len vtedy, keď jeho daň nesie **kód pre súhrnný výkaz**. Predaj, ktorý vyzerá ako dodanie v rámci EÚ, ale jeho dane kód nemajú, sa potichu vynechá a výkaz vyjde neúplný alebo prázdny. Tento modul sa nainštaluje sám so súhrnným výkazom a pridá do zákonných kontrol dve pravidlá a na formulár výkazu tlačidlo **Doklady s problémom**. Tlačidlo spustí obe pravidlá za obdobie výkazu a otvorí zistenia. Obdobie je to isté ako vo výkaze, takže sa posudzujú presne tie doklady, ktoré výkaz berie do úvahy.

### Nie je v súhrnnom výkaze {#ec-not-in-statement}

Predaj zákazníkovi v inom členskom štáte alebo zákazníkovi, ktorý uvádza jeho IČ DPH, s riadkami, ktoré výkaz vynechá. Každý riadok má svoj dôvod:

- daň 0 % bez kódu pre súhrnný výkaz (najčastejšia chyba nastavenia);
- DPH fakturovaná zákazníkovi so zahraničným IČ DPH z EÚ;
- žiadna daň.

DPH fakturovaná zákazníkovi bez IČ DPH je predaj spotrebiteľovi, ktorý do výkazu oprávnene nepatrí, a nehlási sa. Dodanie oslobodené podľa tuzemského oslobodenia je oprávnene za 0 % a vo výkaze nie je; zamietnite ho s týmto dôvodom.

### Nesprávny riadok v súhrnnom výkaze {#ec-row-wrong}

Doklad, ktorý výkaz obsahuje, v riadku, ktorý bude nesprávny alebo zablokovaný:

- zákazník nemá IČ DPH, takže kontrola VIES pri exporte odmietne celý výkaz;
- zákazník nemá krajinu;
- zákazník je tuzemský alebo mimo EÚ.

### Na paneli pripravenosti {#panel}

Panel pripravenosti výkazu tiež vypíše po jednom riadku na pravidlo, čo zákonné kontroly týkajúce sa súhrnného výkazu nájdu v jeho období: dve pravidlá vyššie, tovar v rámci EÚ za 0 % bez platného IČ DPH, IČ DPH odberateľov (prefix voči krajine, nepotvrdené vo VIES, bez krajiny) a fiškálne pozície v nesprávnom poradí. Partner, od ktorého sa v období len nakupovalo, sa neuvádza. Zamietnuté zistenia a pravidlá vypnuté pre spoločnosť sa vynechajú, každý riadok je len upozornenie a na podanom výkaze sa nič nezobrazí. **Otvoriť zistenia** otvorí zistenia obdobia zoskupené podľa pravidla.

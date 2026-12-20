---
title: Výdavky — pôvodné doklady v jednom PDF
summary: Vytlačí pôvodné doklady vybraných výdavkov ako jedno PDF, na každej strane s označením výdavku, ku ktorému patrí.
verified: 19.0.1.1.0
---

V zozname označte výdavky a zvoľte *Tlačiť → Pôvodné doklady*. PDF obsahuje iba priložené súbory, PDF aj fotografie, bez strany so zostavou, ktorú pred každý výdavok vkladá zostava výdavkov v Odoo. Slúži na odovzdanie dokladov za mesiac účtovníkovi.

- Výdavky sú zoradené podľa dátumu a potom podľa poradia zadania. Vytlačia sa všetky súbory výdavku, nielen hlavný; ten istý súbor priložený k jednému výdavku dvakrát sa vytlačí raz.
- Každá strana má nad dokladom pás s dátumom, popisom, sumou, zamestnancom a názvom súboru. Za sumou v cudzej mene je suma v mene spoločnosti. Pás sa k strane pridáva, takže nič nezakrýva.
- Fotografia sa otočí tak, ako bol držaný telefón.
- Ak výdavok nemá súbor alebo sa súbor nedá vytlačiť (je poškodený, chránený heslom, nie je to PDF ani obrázok), prvá strana PDF ho uvedie aj s dôvodom.

Súbory sa čítajú z výdavku. Kópie, ktoré Odoo prikladá k účtovnému zápisu, sa netlačia znova.

## Zoznam dokladov v Exceli

*Tlačiť → Zoznam dokladov (XLSX)* vytvorí z tých istých výdavkov tabuľku v rovnakom poradí ako PDF, jeden riadok na výdavok. Je určená účtovníkovi, ktorý ich zadáva do iného programu.

- Dodávateľ, jeho krajina a IČ DPH, kategória, účet, zamestnanec a kto platil.
- Suma a mena na doklade, výmenný kurz (počet jednotiek cudzej meny za jednotku meny spoločnosti) a celková suma, suma bez DPH a DPH v mene spoločnosti. Posledný riadok sčíta stĺpce v mene spoločnosti.
- Počet priložených súborov. Nula je zvýraznená: taký doklad chýba aj v PDF.

DPH je taká, aká je na výdavku v Odoo; zoznam nerozhoduje o tom, či sa dá odpočítať. Výdavok s viacerými sadzbami DPH má jeden riadok so súčtom DPH a s názvami daní.

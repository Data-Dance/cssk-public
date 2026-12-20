---
title: Výdaje — původní doklady v jednom PDF
summary: Vytiskne původní doklady vybraných výdajů jako jedno PDF, na každé straně s označením výdaje, ke kterému patří.
verified: 19.0.1.1.0
---

V seznamu označte výdaje a zvolte *Tisk → Původní doklady*. PDF obsahuje jen přiložené soubory, PDF i fotografie, bez strany se sestavou, kterou před každý výdaj vkládá sestava výdajů v Odoo. Slouží k předání dokladů za měsíc účetní.

- Výdaje jsou seřazeny podle data a pak podle pořadí zadání. Vytisknou se všechny soubory výdaje, nejen hlavní; tentýž soubor přiložený k jednomu výdaji dvakrát se vytiskne jednou.
- Každá strana má nad dokladem pruh s datem, popisem, částkou, zaměstnancem a názvem souboru. Za částkou v cizí měně je částka v měně společnosti. Pruh se ke straně přidává, takže nic nezakrývá.
- Fotografie se otočí tak, jak byl držen telefon.
- Pokud výdaj nemá soubor nebo soubor nelze vytisknout (je poškozený, chráněný heslem, není to PDF ani obrázek), první strana PDF ho uvede i s důvodem.

Soubory se čtou z výdaje. Kopie, které Odoo přikládá k účetnímu zápisu, se netisknou znovu.

## Seznam dokladů v Excelu

*Tisk → Seznam dokladů (XLSX)* vytvoří z týchž výdajů tabulku ve stejném pořadí jako PDF, jeden řádek na výdaj. Je určena účetní, která je zadává do jiného programu.

- Dodavatel, jeho země a DIČ, kategorie, účet, zaměstnanec a kdo platil.
- Částka a měna na dokladu, směnný kurz (počet jednotek cizí měny za jednotku měny společnosti) a celková částka, částka bez DPH a DPH v měně společnosti. Poslední řádek sčítá sloupce v měně společnosti.
- Počet přiložených souborů. Nula je zvýrazněna: takový doklad chybí i v PDF.

DPH je taková, jaká je na výdaji v Odoo; seznam nerozhoduje o tom, zda ji lze odečíst. Výdaj s více sazbami DPH má jeden řádek se součtem DPH a s názvy daní.

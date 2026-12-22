---
title: CZ/SK mzdy — datované parametre pravidiel (OCA Payroll)
summary: Datované zákonné hodnoty (sadzby, stropy, limity), ktoré čítajú české a slovenské mzdové pravidlá v module OCA Payroll.
verified: 19.0.1.0.0
---

České a slovenské mzdové pravidlá čítajú zákonné hodnoty, napríklad maximálny vymeriavací základ, daňové hranice alebo limit stravného, z datovaných *parametrov pravidiel*. Mzdy Odoo Enterprise ich majú samy; aplikácia OCA Payroll nie, preto ich pridáva tento modul, raz pre obe krajiny. Inštaluje sa s českými alebo slovenskými mzdami pre OCA Payroll a nemá žiadne nastavenia.

Parameter má kód a hodnoty s dátumom, od ktorého každá platí; výplatná páska použije poslednú hodnotu platnú k jej poslednému dňu. Dve hodnoty jedného parametra s rovnakým dátumom sa musia zhodovať, inak sa páska nevypočíta, namiesto toho, aby sa jedna vybrala. České mzdy od roku 2027 navyše odmietnu hodnotu vyhlasovanú na každý rok, ak je zadaná len tá z minulého roka.

Mzdoví manažéri hodnoty upravujú v *Mzdy → Konfigurácia → Parametre pravidiel*; mzdoví používatelia ich môžu čítať. Hodnoty nového roka zvyčajne prídu s aktualizáciou modulov.

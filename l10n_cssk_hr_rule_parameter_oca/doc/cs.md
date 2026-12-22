---
title: CZ/SK mzdy — datované parametry pravidel (OCA Payroll)
summary: Datované zákonné hodnoty (sazby, stropy, limity), které čtou česká a slovenská mzdová pravidla v modulu OCA Payroll.
verified: 19.0.1.0.0
---

Česká a slovenská mzdová pravidla čtou zákonné hodnoty, například maximální vyměřovací základ, daňové hranice nebo limit stravného, z datovaných *parametrů pravidel*. Mzdy Odoo Enterprise je mají samy; aplikace OCA Payroll ne, proto je přidává tento modul, jednou pro obě země. Instaluje se s českými nebo slovenskými mzdami pro OCA Payroll a nemá žádná nastavení.

Parametr má kód a hodnoty s datem, od kterého každá platí; výplatní páska použije poslední hodnotu platnou k jejímu poslednímu dni. Dvě hodnoty jednoho parametru se stejným datem se musí shodovat, jinak se páska nespočítá, místo aby se jedna vybrala. České mzdy od roku 2027 navíc odmítnou hodnotu vyhlašovanou na každý rok, pokud je zadána jen ta z minulého roku.

Mzdoví manažeři hodnoty upravují v *Mzdy → Konfigurace → Parametry pravidel*; mzdoví uživatelé je mohou číst. Hodnoty nového roku obvykle přijdou s aktualizací modulů.

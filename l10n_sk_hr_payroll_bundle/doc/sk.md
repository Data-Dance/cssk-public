---
title: Slovenské mzdy — kompletná sada pre Community
summary: Nainštaluje celé slovenské mzdy na Community engine jedným krokom — mzdové pravidlá, príplatky, exekučné zrážky a všetky mesačné aj ročné výkazy.
verified: 19.0.1.0.0
---

## Na čo slúži {#purpose}

Slovenské mzdy sú rozdelené do viac ako desiatky modulov: mzdové pravidlá pre
jeden engine, príplatky, exekučné zrážky a jeden modul na každý
výkaz. Tento modul ich nainštaluje naraz, pre spoločnosť, ktorá spracúva mzdy
na Community engine (OCA *payroll*). Vlastné obrazovky, pravidlá ani dáta
nemá.

Najjednoduchšie sa inštaluje prepínačom **Mzdy** v *Účtovníctvo → Konfigurácia
→ Nastavenia*, blok **Česká / slovenská lokalizácia**, ktorý pridáva
[module:l10n_sk_datadance](module:l10n_sk_datadance). Zaškrtnite ho a uložte.

## Čo nainštaluje {#contents}

| Oblasť | Modul |
|---|---|
| Mzdové pravidlá a štruktúry | [module:l10n_sk_hr_payroll_oca](module:l10n_sk_hr_payroll_oca) |
| Príplatky ku mzde | [module:l10n_sk_hr_payroll_surcharges_oca](module:l10n_sk_hr_payroll_surcharges_oca) |
| Mesačný výkaz poistného a príspevkov (MVP) | [module:l10n_sk_hr_payroll_mvp](module:l10n_sk_hr_payroll_mvp) |
| Výkaz poistného pri dohodách (VPP) | [module:l10n_sk_hr_payroll_vpp](module:l10n_sk_hr_payroll_vpp) |
| Výkazy zdravotného poistenia | [module:l10n_sk_hr_payroll_health](module:l10n_sk_hr_payroll_health) |
| Mesačný prehľad o dani | [module:l10n_sk_hr_payroll_monthly_tax_overview](module:l10n_sk_hr_payroll_monthly_tax_overview) |
| Ročné hlásenie o dani | [module:l10n_sk_hr_payroll_annual_tax_report](module:l10n_sk_hr_payroll_annual_tax_report) |
| Evidenčný list dôchodkového poistenia (ELDP) | [module:l10n_sk_hr_payroll_eldp](module:l10n_sk_hr_payroll_eldp) |
| Registračný list fyzickej osoby (RLFO) | [module:l10n_sk_hr_payroll_rlfo](module:l10n_sk_hr_payroll_rlfo) |
| Exekučné zrážky zo mzdy | [module:l10n_cssk_hr_payroll_garnishment_oca](module:l10n_cssk_hr_payroll_garnishment_oca), [module:l10n_cssk_hr_payroll_garnishment_account](module:l10n_cssk_hr_payroll_garnishment_account) |

Všetko, čo tieto moduly potrebujú — mzdový engine OCA, spoločný základ
slovenských miezd a rámec výkazov — sa nainštaluje s nimi. Samotné nastavenie
popisuje [príručka slovenských miezd](module:l10n_sk_hr_payroll_base).

## Čo nenainštaluje {#scope}

- **Mzdy Odoo Enterprise.** Enterprise má vlastný engine; slovenské
  prepojenia naň sa nainštalujú samy vedľa slovenských miezd od Odoo. Na
  Enterprise tento modul neinštalujte.
- **Účtovanie výplatných pások**,
  [module:l10n_sk_hr_payroll_account_oca](module:l10n_sk_hr_payroll_account_oca),
  zatiaľ nie. Potrebuje modul OCA *payroll_account*, ktorý pre Odoo 19 ešte
  nevyšiel. Kde je k dispozícii, nainštalujte účtovací modul samostatne; sada
  ho zahrnie, keď vyjde.
- **Porovnávací modul** (`l10n_sk_hr_payroll_parity`), ktorý porovnáva oba
  engine a slúži na testovanie.

Odškrtnutie prepínača odinštaluje len tento modul; mzdové moduly, ktoré
priniesol, zostanú nainštalované spolu s výplatnými páskami.

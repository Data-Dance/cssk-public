=========
Changelog
=========

All notable changes to **l10n_cssk_translation_override** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[19.0.1.7.1] — 2026-12-28
-------------------------

Fixed
~~~~~
- Slovak country names that Odoo's catalogue stores in English (Čierna Hora,
  Kirgizsko, Turkménsko, Južný Sudán, Východný Timor, Pobrežie Slonoviny,
  Hongkong, Ostrov Man and four more). Countries are records Odoo leaves for
  you to edit, so the English copy was kept; a country name equal to the
  English is now replaced, while a name you changed yourself stays.

[19.0.1.7.0] — 2026-12-28
-------------------------

Added
~~~~~
- Slovak and Czech for terms that showed in English on everyday screens,
  found by rendering every menu's views in English, Slovak and Czech and
  keeping what came out identical (some 400 entries over 54 modules):

  - **Maintenance** throughout: Odoo's Slovak catalogue had copied the
    English for most of the module ("Priority", "Equipment Category",
    "Maintenance Team"…). Equipment is *Vybavenie* / *Zařízení*, as the rest
    of each catalogue already had it.
  - **Web client and chatter messages** Odoo left untranslated (dialogs,
    widget names, call settings, editor commands), and the remaining field
    labels and filters of ``base``, ``mail``, ``account``, ``stock``, ``hr``,
    ``project``, ``purchase`` and the Peppol modules.
  - Words that read the same in both languages (Partner, Model, PDF, brand
    names, technical values) are deliberately not overridden.

Removed
~~~~~~~
- OCA ``dms`` (document management): it serves neither accounting nor
  payroll, so its catalogues moved to ``l10n_cssk_translation_override_dms``
  in the odoo-modules-playground repository, with this release's additions.

Fixed
~~~~~
- Czech: the task's Project field read *Projekty* and the task filter
  "Open" read *Volný*; now *Projekt* and *Otevřené*.

[19.0.1.6.0] — 2026-12-27
-------------------------

Added
~~~~~
- Slovak and Czech for Odoo's manufacturing: ``mrp``, ``mrp_account`` and
  ``purchase_mrp``. About 660 Slovak and 400 Czech terms of ``mrp`` showed in
  English (the manufacturing order form alone: *Component Status*, *Produce
  All*, *Unplan*, *Real Duration*). The OCA manufacturing modules are covered
  by ``l10n_cssk_translation_override_mrp`` in the odoo-modules-playground
  repository, since they serve neither accounting nor payroll.

Changed
~~~~~~~
- Odoo's own Slovak and Czech manufacturing terms where they contradict each
  other or mean something else, about 90 Slovak and 140 Czech. In Czech a
  work center is *Pracoviště* (not *výrobní/pracovní středisko*), a
  manufacturing order *Výrobní příkaz* (not *zakázka*), a work order
  *Pracovní příkaz*, by-products *Vedlejší produkty* (not *Po produktech* or
  *Polotovary*), and *Total Credit* / *Total Debit* are no longer swapped. In
  Slovak *Duration* is *Trvanie* (not *Obdobie*), *State* is *Stav* (not
  *Štát*), stock moves are *pohyby* (not *ťahy*), and the bill of materials is
  *Kusovník* throughout. *Backorder* stays *backorder* in both. The wording
  matches the shop-floor modules (``mrp_dd_*``).

[19.0.1.5.0] — 2026-12-02
-------------------------

Added
~~~~~
- Slovak and Czech for OCA ``web_dark_mode``, which ships neither: the
  preference reads *Tmavý režim podľa zariadenia* / *Tmavý režim podle
  zařízení* instead of the English "Device Dependent Dark Mode".
- "Shortcuts" in the user menu: *Skratky* / *Klávesové zkratky*. Odoo's
  ``web`` template lacked the term until its 2026-10-26 re-export, so a
  server with an older core showed it in English whatever its catalogue said.

[19.0.1.4.0] — 2026-11-30
-------------------------

Added
~~~~~
- Slovak and Czech for the OCA contact anonymisation
  (``privacy_partner_to_be_forgotten``), which ships neither: the
  **Anonymizovať (GDPR)** / **Anonymizovat (GDPR)** action, the confirmation
  dialog, the access group and the messages.

[19.0.1.3.1] — 2026-11-10
-------------------------

Fixed
~~~~~
- The Slovak Peppol schemes read alike in Slovak and Czech: **Slovensko – DIČ**
  (0245) and **Slovensko – IČ DPH** (9950), where Odoo's own names began one
  with "SK" and the other with "Slovensko" and the DIČ one was cut off on the
  form. "Peppol Address" in Slovak is "Peppol adresa".

[19.0.1.3.0] — 2026-11-06
-------------------------

Fixed
~~~~~

- Accounting terms in Czech and Slovak follow the accounting and VAT acts
  rather than Odoo's community translation, which used cash-basis words
  for a double-entry ledger:

  - an account type is *Výnosy* / *Náklady*, never *Příjem* / *Výdaj*
    (Slovak *Príjem* / *Výdavky*), and "Other Income" is *Ostatní výnosy*
    (*Ostatné výnosy*), not the bare *Ostatní* Czech had;
  - the tax type is *Výstup* / *Vstup* (daň na výstupu / na vstupu,
    § 72 ZDPH, § 49 of the Slovak act), not *Prodej* / *Nákup*;
  - the income account is *Účet výnosů* (on products, the company, journals,
    the cash difference accounts, the early-payment discount and the
    invoice analysis). The account groups offered in spreadsheets and the
    invoicing dashboard's income KPI follow too. So do the point-of-sale
    message about a missing income account (Czech) and the stock location's
    expense-account help (Slovak).

  Only the tax-type selection is retranslated. Sales journals, sale orders
  and the Sales menu keep *Prodej* / *Predaj*. The single-entry cash journal
  (*daňová evidence*), where *příjem* / *výdaj* is the statutory term, and
  *výdaje / příjmy příštích období* (accounts 383 and 385) are unchanged.

[19.0.1.2.0] — 2026-11-05
-------------------------

Added
~~~~~

- Slovak and Czech catalogues for OCA ``stock_picking_invoice_link``,
  ``sale_stock_picking_invoice_link``, ``purchase_product_template_tags`` and
  ``account_sale_stock_report_non_billed`` (built against its 19.0 migration,
  OCA/account-financial-reporting#1558, not merged yet), which had none.

Fixed
~~~~~

- Slovak *Purchase Orders* is *Nákupné objednávky*: Odoo's ``purchase``,
  ``purchase_stock`` and ``purchase_requisition`` had *Nakupné*.
- A chart's tax groups named "VAT 21%" get *DPH 21%* in Slovak and Czech where
  they have no name in that language. A chart translates them from its own
  columns only, so a Czech company's groups had Czech and no Slovak, and a
  Slovak user saw English in every order and invoice total.

[19.0.1.1.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- A journal's payment methods are named in the company's language. Odoo
  copies the method's name into each journal in the language of whoever
  created it, usually English, and builds every payment's label from that
  copy, so a Slovak company's bank lines read "Manual Payment: …" however
  complete the catalogues are. A name still equal to the English one is
  replaced when the override is installed or upgraded, when a language is
  loaded, and daily for journals created since; a name someone chose is
  kept. Payments already posted keep their label.
- On a new database the pass ran before account loaded the chart (account's
  ``_register_hook`` comes after ours), so the journals did not exist yet; it
  now runs just before the commit.

[19.0.1.1.0] — 2026-11-05
-------------------------

Added
~~~~~

- Catalogues for 61 more Community and OCA modules that a Czech or Slovak
  company commonly installs, though none of our modules depends on them:
  attendance (with the kiosk), skills and résumé, timesheets and OCA timesheet
  sheets, home working, public holidays, project and to-dos, credit control,
  Peppol responses, document management (OCA ``dms``), wiki
  (``document_page``), SMS and letters by post, two-factor login, passkeys,
  the inactivity lock, the dashboards, ratings, privacy lookup and the OCA
  web add-ons. 2,825 Slovak and 2,484 Czech terms that had no translation.
  OCA ``hr_timesheet_sheet`` is built against its 19.0 migration
  (OCA/timesheet#941), which is not merged yet.

Fixed
~~~~~

- ``hr_attendance``: Czech *Check in / Check out* is *Příchod / Odchod*, not
  *Přihlásit se / Odhlásit se* (log in / log out), on the kiosk, in the PIN
  prompt and in the messages.
- ``hr_skills``: *Resume* (the CV) is *Životopis* in both languages, not
  *Shrnutí* (summary) or *Pokračovať* (continue); Czech *Certifikace* was
  misspelt.
- ``account_statement_import_file``: the journal dashboard's *Import (OCA)*
  is *Import výpisu* in both languages. l10n_cssk's own copy of the module
  already said so; OCA's copy, when it is the one loaded, left it English.
- ``hr_attendance``: Slovak *Management* is *Správa* (as the Czech), not
  *Manažment*; ``account_credit_control``: *Policies* on a run is *Pravidlá* /
  *Politiky*, as the policy itself is named.

[19.0.1.0.5] — 2026-11-05
-------------------------

Fixed
~~~~~

- Slovak and Czech override catalogues: filled terms that were still English
  in Odoo's and OCA's own catalogues (chiefly the Czech website builder and CRM).
- New catalogues for ``hr_work_entry`` and ``hr_work_entry_holidays``, which the
  payroll modules depend on: Odoo ships no Slovak for them and only part of the
  Czech, so work entry types and their forms were English.

[19.0.1.0.4] — 2026-11-05
-------------------------

Changed
~~~~~~~

- ``account``: the Slovak *To Validate* counter on the journal dashboard is
  *na schválenie* (as the Czech *ke schválení*), not *na zaúčtovanie*.

[19.0.1.0.3] — 2026-11-05
-------------------------

Changed
~~~~~~~

- ``account``: the counters on the journal dashboard follow a number, so they
  start lower-case (*1 na zaúčtovanie*, *14 nezaplatené*, *3 k úhrade*,
  *2 na kontrolu*; Czech likewise). *Late* is *po splatnosti*, which agrees
  with any number. Only the dashboard view is affected; filters keep their
  capitals.
- ``account``: Czech *Payment Reference* is *Reference platby*, not
  *Variabilní symbol*. It is a free-text field; the variable symbol is the
  separate digits-only field of ``l10n_cssk_payment_symbols``.

[19.0.1.0.2] — 2026-11-04
-------------------------

Added
~~~~~

- Catalogue for OCA ``account_lock_date_update`` (its wizard was English in
  both languages; upstream Slovak and Czech had 8 of 26 terms).

Changed
~~~~~~~

- Lock dates follow one pattern, as the company fields and the OCA wizard:
  *Globálny dátum uzamknutia* (Odoo's *Globálne* was a grammar error),
  *Dátum uzamknutia DPH* / *Datum uzamčení DPH* for the tax return lock date
  (was *Termín uzávierky daňového priznania*, which reads as a filing
  deadline, and *Datum uzamčení zúčtování daně*), and the help texts and
  messages that name them (*dátum daňového zámku*, *pevného zámku*, "Nové
  dátum" and a Czech message that lost its meaning).
- ``account``: *Reverse Entry* → *Stornovať* (was *Záznam storna*),
  *Change Period* → *Zmeniť obdobie* (was *Obdobie zmeny*); the company's
  fiscal year end fields say *účtovné obdobie / účetní období*, and Slovak
  *Last Month* no longer reads as "previous month".
- ``account_usability``: the *Fiscal Year Last Day* setting of OCA
  19.0.1.1.0 is translated. That version aliases ``account.menu_finance`` as
  ``account_usability.menu_finance``; the *Accounting* entry carries both, and
  ``catalogue_check`` accepts an alias the target's template carries.

[19.0.1.0.1] — 2026-11-04
-------------------------

Fixed
~~~~~

- A record field's translation (menu, group, category name) is written only
  while the record's English equals the entry's msgid. Odoo's importer writes
  these by xmlid without looking at the source, so with OCA
  ``account_usability`` installed the main menu read "Accounting" in English
  but "Fakturácia" / "Fakturace" in Slovak / Czech, and a reload of
  ``account``'s terms would have put the old name back. Candidates are kept
  per source text and the current English picks one, in any load order.
- Records that a module renames in English but does not own
  (``account_usability``: ``account.menu_finance``,
  ``account.group_account_user`` / ``_manager`` / ``_readonly``,
  ``base.module_category_accounting_accounting``) now get Slovak and Czech
  names. Odoo exports them under an xmlid that does not exist, so no template
  can carry them; the override targets the real xmlid, ``catalogue_check``
  verifies the msgid against the target's XML, and the entry is written even
  on a ``noupdate`` record, whose old translation belongs to the old English.
- ``mis_builder``: "Template" → Šablóna / Šablona (as in the menus),
  "Duration" → Počet období, Czech "To" → Do, "Widget" translated.

[19.0.1.0.0] — 2026-11-02
-------------------------

Added
~~~~~

- Override catalogues ``i18n_override/<module>/{sk,cs}.po`` for other
  modules' terms. Field, selection, menu, action and view terms are re-applied
  with overwrite after every load of module terms (install, upgrade, language
  activation or reload), so they survive Odoo's own catalogue and
  ``--i18n-overwrite``; ``noupdate`` records are left alone.
- Code terms (``_()``, ``_lt``, JS) merged over the target module's own, by
  wrapping ``CodeTranslations._get_code_translations``; process-wide, and a
  changed catalogue needs a restart.
- ``catalogue_check``: every override must match a msgid and occurrence in the
  target's template, so an override gone stale upstream fails a test instead
  of silently showing Odoo's text.
- Records named from code messages (warehouse operation types, routes and
  rules, code-created journals, POS payment methods) get their Slovak / Czech
  name from the code translations when a database was set up in English:
  after every load of module terms, deferred to the end of a module install,
  and daily for records created since. A name already translated or edited by
  hand is kept. Written as a jsonb merge: where en_US is not an active
  language Odoo's ORM writes en_US along with the other language, which
  replaced the English source and left the second language untranslatable.
- The catalogues: Slovak and Czech for the 102 Community and OCA modules the
  CZ/SK modules depend on (Odoo 19.0 upstream as of 2026-11-02, OCA 19.0
  branches as of the same day): 13,859 SK and 6,526 CS terms that had no
  translation, and 1,204 SK and 758 CS existing translations corrected
  against one glossary (wrong terms, untranslated text, the same source
  translated differently in different modules). Built and validated with the
  pipeline in the repository's docs/translation-audit/.
- Re-applies only the catalogues of the modules whose terms were just loaded
  (all of them on its own install and on a language install), so installing
  N modules no longer parses every catalogue N times.

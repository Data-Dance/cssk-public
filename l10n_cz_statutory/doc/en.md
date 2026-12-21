---
title: CZ Statutory Reference Data
summary: The Czech tax offices and filer details that every Czech electronic filing (EPO) needs, and the bad-debt correction flag on invoices.
verified: 19.0.1.6.0
---

## What it is for {#purpose}

Every Czech filing sent through the tax administration's EPO portal — the VAT
return (DPHDP3), the control statement (*kontrolní hlášení*), the EC sales
list (*souhrnné hlášení*), the corporate income tax return (DPPO) — carries
the same header: which tax office it goes to, who the taxpayer is, who signs
it and who prepared it. This module supplies that data once, for all of
those forms:

- **the Czech tax offices** (*finanční úřady*) with their codes;
- **the filer details** on the company: the authorised signatory, who
  prepared the filing, and a representative such as a tax adviser;
- a **check before export** that the company's tax office can be filed,
  shown in advance on each form's readiness panel;
- the **bad-debt correction flag** on invoices and credit notes, which the
  VAT return and the control statement read.

It also installs `partner_nace`, from which the VAT return and the DPPO take
the company's main economic activity (NACE code).

The registers themselves (*Tax Authorities*, *Person / Entity Types*) come
from [module:l10n_cssk_core](module:l10n_cssk_core); this module fills the
tax offices with Czech data so that none of it loads on a Slovak database.
The taxpayer types *Natural person* and *Legal entity* (*Fyzická osoba* and
*Právnická osoba* in Slovak and Czech) are part of
[module:l10n_cssk_core](module:l10n_cssk_core) itself, because a Slovak
database has Czech customers too.

## Legal background {#legal}

- **Bad-debt correction.** A creditor may correct the tax base when a
  receivable becomes unrecoverable under the conditions of
  [§ 46 and following of the VAT Act](law:cz/2004/235) (enforcement or
  insolvency proceedings, among others). A debtor who is a VAT payer must
  then reduce the input tax it deducted —
  [§ 74b of the VAT Act](law:cz/2004/235). Neither is an ordinary credit
  note: the VAT return reports them on separate rows as well and the control
  statement lists them whatever their amount, which is why the document has
  to say so.

## Setting it up {#setup}

**Company.** *Settings → Users & Companies → Companies*, open the company:

| Field | What to enter |
|---|---|
| Tax Authority (*Finanční úřad*) | The **regional** tax office the company files to, e.g. *Finanční úřad pro Jihomoravský kraj*. Its code is filed as `c_ufo`. |
| Tax Office (CZ) (*Finanční Úřad (CZ)*) | Odoo's own field: the **territorial workplace** (*územní pracoviště*). Its code is filed as `c_pracufo`. Optional. |
| Entity Type (*Typ subjektu*) | *Legal entity* or *Natural person*. Decides whether filings are made as a legal entity (`typ_ds` P) or a natural person (F). Empty counts as a legal entity. |
| NACE (main activity) | On the company's contact. Filed as the activity code in the form EPO's code list (*číselník Činnosti*) expects: six digits, the CZ-NACE code filled up with zeros on the right (62.10.1 is filed as 621010). |

Both tax-office fields show as *Finanční úřad* in Czech, which is easy to
mix up: the first is the regional office, the second the workplace. The
default tax office can also be set under *Accounting → Configuration →
Settings*, block *Czech / Slovak Localization*, field *Default tax authority*.

**Page *EPO podání*** on the company form, shown only for Czech companies.
The labels are in Czech in every language:

| Group | Fields | When |
|---|---|---|
| Fyzická osoba | Titul, Jméno, Příjmení | the company is a natural person |
| Oprávněná osoba | jméno, příjmení, vztah k právnické osobě (e.g. *jednatel*) | the company is a legal entity |
| Sestavil | jméno, příjmení, telefon | who prepared the filing |
| Zástupce | Zástupce, Typ zástupce, Evidenční číslo zástupce, Datum narození zástupce | someone files on the company's behalf |

The address, telephone and e-mail in the filings come from the company's own
contact details. The street is split into street name, *číslo popisné* and
*číslo orientační* (from `Street 1141/11`); a street that does not end in a
number is filed whole, without a house number.

For a **representative**, choose the contact and the *Typ zástupce* (required
once a representative is set), from the EPO code list — for example *4b –
daňový poradce nebo advokát (fyzická osoba)* or *4c – právnická osoba
vykonávající daňové poradenství*. A company contact is filed as a legal
entity with its name and IČO (*Company ID*); a person is filed as a natural
person, the name split at the last space into first name and surname, and
needs either the *Evidenční číslo zástupce* (for a tax adviser, the Chamber
of Tax Advisers number) or the date of birth.

**Tax offices.** *Accounting → Configuration → CZ/SK Localization → Tax
Authorities* lists the 14 regional offices and the *Specializovaný finanční
úřad*, with addresses, and under each regional office its territorial
workplaces. The codes come from Odoo's official Czech tax office list, so a
new office appears there when Odoo updates that list. Installing or upgrading
the module adds missing offices and never overwrites ones you edited.

## Before export: the tax office check {#export-check}

When a Czech filing is exported, the company's tax office is checked first,
and the export stops with an explanation if:

- no tax office is set on the company;
- the tax office is not a Czech one;
- the office has no *Submission Code* (*Kód podání*);
- the code has more than three digits — typically because a territorial
  workplace was chosen instead of the regional office; the message then names
  the regional office to choose.

The check applies to companies whose fiscal country is the Czech Republic,
and not to the OSS return or the financial statements, which carry no tax
office.

The same checks are shown before you export, on the readiness panel at the
top of each form (see [what the company still lacks](module:l10n_cssk_core#readiness)),
marked *Blocks export* and linked to the company or the office to fix. For
the VAT return, the control statement and the EC sales list the panel also
asks, as advisory items that never stop the export, who files:

- the company's **Entity Type**, when it is empty (empty is filed as a legal
  entity);
- for a natural person, **Jméno** and **Příjmení** on page *EPO podání*;
- for a legal entity, the **Oprávněná osoba** (first name and surname).

## Bad-debt corrections on invoices {#bad-debt}

On a customer or vendor invoice or credit note of a Czech company, tab
*Další informace*, the field **Oprava u nedobytné pohledávky** marks a
correction of tax on an unrecoverable receivable:

| Value | Use |
|---|---|
| Oprava u nedobytné pohledávky (§ 46 / § 74b) | the creditor's correction (§ 46 and following) or the debtor's (§ 74b) |
| Drobná pohledávka (§ 46 odst. 1 písm. i)) / pohledávka po splatnosti (§ 74b odst. 3 a 4) | the small receivable, or the debtor's overdue bill. With [module:l10n_cz_vat_return](module:l10n_cz_vat_return) you need not choose it: it is found from the ground of the credit note and from the § 74b document |
| Oprava věřitele, který přestal být plátcem (§ 46fa) | the creditor's correction after the registration ended; customer documents only |
| Oprava osoby, která přestala být plátcem (§ 42a / § 74a) | an ordinary correction of the tax base or the deduction after the registration ended. It is no bad debt: it is not shown on row 33 / 34 |
| Oprava podle § 44 ve znění do 31. 3. 2019 | the old § 44 procedure, only for supplies made up to 31 March 2019 |

Use the ordinary taxes on the document; the flag is what moves it to the
right rows. With [module:l10n_cz_vat_return](module:l10n_cz_vat_return) the
document stays on its ordinary rows of the VAT return and its tax is also
shown on row 33 (creditor) or row 34 (debtor), and with [module:l10n_cz_kh](module:l10n_cz_kh) the
document is reported in section A.4 or B.2 of the control statement whatever
its amount. The control statement tells the kinds apart for periods from
January 2027 only ([details](module:l10n_cz_kh#corrections)).

The field can be changed only while the document is a draft, and changes are
logged in the chatter. Odoo refuses the old § 44 value when the corrected
invoice (the one the credit note reverses) is dated after 31 March 2019, and
refuses the flag altogether on a company that does not file Czech VAT.

## Printing a filing {#epo-print}

The Czech VAT return, kontrolní hlášení and souhrnné hlášení each get
**Print → … (PDF)**: a readable copy of the filing **read from the XML that
was filed** (*Filed XML*), not from the lines Odoo computes now, which after
a reset or a recompute need not be what went to the finanční úřad. The first
page names the file and its **SHA-256**, so the paper can be matched to the
file kept by the portal. Each section of the XML (Údaje o podání, Daňový
subjekt, the form's own sections) follows: rows the form repeats as a table,
anything else as a list of captioned values. An attribute without a caption
prints under its EPO name, so nothing in the file is left off the paper.

Before the filing is marked submitted the printout shows the last exported
XML under the banner **Neodesláno**. With no export at all there is nothing
to print, and the action says so. The entry appears only on records of Czech
companies.

## Limitations {#limitations}

- The tax office addresses are included for convenience and are not
  maintained automatically; check them if you print them.
- A natural-person representative's name is split at the last space, so a
  double surname must be checked in the filing.
- The house number is split only from a street that ends in a number.
- The VAT payer type in the VAT return is always *plátce* (P) unless
  [module:l10n_cz_vat_status](module:l10n_cz_vat_status) records otherwise.
- The bad-debt flag does not check the § 46 conditions themselves (time
  limits, proceedings); it only records which procedure the document follows.

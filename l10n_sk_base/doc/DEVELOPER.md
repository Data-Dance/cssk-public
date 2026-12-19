# l10n_sk_base: developer notes

Not user documentation: this file is not rendered into a page.

## Field history

This is not a hypothetical. The field previously lived in `l10n_cssk_core`,
the shared CZ/SK base, and `l10n_cz_invoice` printed a second DIČ line from
it — the same identifier twice, disguised only by the second copy lacking its
country prefix. That line is gone.

Installing this module carries existing `l10n_cssk_dic` values over
automatically. The carry-over runs in `post_init_hook` rather than as a
migration script, because a migration in a brand-new module never fires;
removing a field does not drop its column, so the old values are still there on
arrival. Only rows where the new field is empty are filled, so a value entered
after the upgrade wins. The old column is left untouched.

Consumers repointed at the same time: `l10n_sk_invoice`, `l10n_sk_dppo`
(both DPPO XML templates), `partner_autocomplete_orsf_sk`, and
`l10n_cssk_income_tax_base` — that last one through `getattr`, since it is
the shared CZ/SK base and a Czech-only deployment installs it with no Slovak
module.

## Handed to upstream (19.0.3.0.0, 2026-12)

Odoo's `l10n_sk_peppol` (odoo/odoo#275798, merged to 18.0/19.0/20.0 on
2026-12-04) defines `res.partner.l10n_sk_dic` under the same name and makes
`res.company.income_tax_id` a stored related on it — the same two definitions
this module had. They are deleted here and this module depends on
`l10n_sk_peppol`; our second company name for the value,
`res.company.l10n_sk_dic`, went too, and every reader moved to
`income_tax_id`.

The hand-over is safe on upgrade because `-u l10n_sk_base` installs the new
dependency first, and `ir.model.data._process_end` removes only our xmlid
from a field that another module's xmlid still names; the column and its
values stay.

Upstream differs from what we had in one respect: its compute fills an empty
DIČ from `vat` minus `SK`. `l10n_sk_ubl_bis3` withdrew exactly that guess once
(the ePošťák sandbox firms carry a synthetic IČ DPH); it is upstream's field
now, and the compute never touches a DIČ that is set.

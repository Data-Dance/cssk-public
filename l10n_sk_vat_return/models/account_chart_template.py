# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo import models

from odoo.addons.account.models.chart_template import template

#: Received EU services — self-assessed under § 69 ods. 3, reported in
#: r09/r09a/r09b of the return and in KV oddiel B.1.
_logger = logging.getLogger(__name__)

SK_EU_SERVICE_TAXES = ("vs_eu_s_23", "vs_eu_s_19", "vs_eu_s_5")

#: Purchases outside the scope of Slovak VAT: passenger transport abroad
#: (place of supply where the transport takes place, § 16 ods. 4), a foreign
#: toll or vignette carrying the foreign state's VAT (§ 16 ods. 1), and the
#: like. 0 %, NO tax tags on purpose: such a purchase is on no row of the
#: return, in no section of KV DPH and not on the súhrnný výkaz. It exists so
#: the line says "outside the scope" instead of carrying no tax at all, which
#: reads the same as a forgotten self-assessment; the guardrails leave a 0 %
#: purchase tax alone for exactly that reason.
SK_OUT_OF_SCOPE_TAX = "vs_mimo_0"

#: Input VAT deducted in proportion (§ 50): goods and services used both for
#: supplies with and without the right to deduct. The deductible repartition
#: line carries the coefficient, the account-less one the rest, which Odoo adds
#: to the cost of the purchase. Shipped at 100 / 0; the coefficient record
#: (``l10n.sk.vat.coefficient``) writes the year's percentage onto them.
SK_PAR50_TAXES = ("vs_tuz_23_k", "vs_tuz_19_k", "vs_tuz_5_k")

#: A bill from a supplier who is not a VAT payer (neplatiteľ DPH, typically a
#: živnostník below the § 4 threshold). His invoice carries no VAT, so there is
#: nothing to deduct (§ 49 ods. 1 gives the right only for VAT charged by a
#: platiteľ) and nothing to report: no row of the return, no section of KV DPH
#: (§ 73 covers invoices from platitelia only). The fiscal position below
#: applies on its own to a Slovak contact WITHOUT a VAT number
#: (``cssk_vat_non_payer``, ``l10n_cssk_core``) and maps every domestic
#: purchase tax to this 0 % one, which carries no tag, so the bill comes out
#: right from the product's ordinary purchase tax and says why it is untaxed.
SK_NON_PAYER_POSITION = "fp_sk_non_payer"
SK_NON_PAYER_TAX = "vs_neplatitel_0"

#: Stock ``l10n_sk`` taxes that carry tag ``14`` and must not.
#:
#: r14 is "základ dane za dodané tovary oslobodené od dane podľa § 43 ods. 1
#: a 4" — GOODS only (DPHv25 poučenie bod 31, the same wording in every vzor
#: since 2012, where it is r16). A B2B service to another member state is not
#: exempt at all: its place of supply is abroad (§ 15 ods. 1), so it is on no
#: row of the return and only on the súhrnný výkaz. The first buyer of a
#: trojstranný obchod is excluded in so many words: "prvý odberateľ neuvádza do
#: riadkov 13 a 14 hodnotu tovaru fakturovanú druhému odberateľovi". Stock
#: tags both ``14``, which put every EU service on r14 — measured on a POHODA
#: SK agenda as 23–57 k€ a month on r14 against 0.00 in all nine filed returns.
SK_NOT_ON_R14 = ("vy_eu_s", "vy_eu_t")


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    def _load(self, template_code, company, install_demo, force_create=True):
        result = super()._load(
            template_code, company, install_demo, force_create=force_create)
        if template_code == "sk":
            # sudo: core loads the chart as superuser in the new company, but the
            # caller's own companies do not include it, and the record rules on
            # taxes would refuse the read (or a search would find nothing).
            loader = self.sudo()
            # After super(): a reload rewrites the taxes from the template and
            # brings tag 14 back with them.
            loader._cssk_sk_drop_r14_tag(company or self.env.company)
            # ... and ships the § 25a bad-debt taxes with r26/r27 on the
            # invoice legs only, which leaves the relief document untagged.
            loader._cssk_sk_tag_bad_debt_refund_legs(company or self.env.company)
        return result

    def _cssk_sk_drop_r14_tag(self, companies):
        """Take tag 14 off ``SK_NOT_ON_R14``, on the taxes and on posted lines.

        A post-load step rather than a template override: it leaves the rest
        of the stock repartition alone, so an upstream change to these taxes
        still arrives.

        The taxes alone would fix new documents only: a move line keeps the
        tags it was posted with, so every service invoice already booked would
        stay on r14. Those lines are retagged from the taxes' CURRENT
        repartition — a base line of one of these taxes keeps 14 only if one
        of its taxes still has it — which makes this idempotent and independent
        of how the chart got here. Written with SQL because ``tax_tag_ids`` is
        lock-date protected, and a company with a tax lock date would otherwise
        abort the upgrade or come out half-retagged. Draft lines are included
        on purpose: they would otherwise post with the stale tag.

        Returns the number of move lines retagged.
        """
        sk = self.env.ref("base.sk")
        tags = self.env["account.account.tag"]._get_tax_tags("14", sk.id)
        if not tags:
            return 0
        retagged = 0
        for company in companies:
            loader = self.with_company(company)
            taxes = self.env["account.tax"]
            for xmlid in SK_NOT_ON_R14:
                tax = loader.ref(xmlid, raise_if_not_found=False)
                if tax:
                    taxes |= tax
            if not taxes:
                continue
            reps = (taxes.invoice_repartition_line_ids
                    | taxes.refund_repartition_line_ids).filtered(
                        lambda r: r.tag_ids & tags)
            for rep in reps:
                rep.tag_ids -= tags
            self.env.flush_all()
            self.env.cr.execute(
                """
                DELETE FROM account_account_tag_account_move_line_rel rel
                 USING account_move_line aml
                 WHERE rel.account_move_line_id = aml.id
                   AND rel.account_account_tag_id = ANY(%(tags)s)
                   AND aml.company_id = %(company)s
                   AND aml.tax_repartition_line_id IS NULL
                   AND EXISTS (
                       SELECT 1 FROM account_move_line_account_tax_rel lt
                        WHERE lt.account_move_line_id = aml.id
                          AND lt.account_tax_id = ANY(%(taxes)s))
                   AND NOT EXISTS (
                       SELECT 1
                         FROM account_move_line_account_tax_rel lt
                         JOIN account_tax_repartition_line r
                           ON r.tax_id = lt.account_tax_id
                          AND r.repartition_type = 'base'
                         JOIN account_account_tag_account_tax_repartition_line_rel rt
                           ON rt.account_tax_repartition_line_id = r.id
                        WHERE lt.account_move_line_id = aml.id
                          AND rt.account_account_tag_id = ANY(%(tags)s))
             RETURNING aml.date
                """,
                {"tags": tags.ids, "company": company.id, "taxes": taxes.ids},
            )
            dates = [row[0] for row in self.env.cr.fetchall()]
            if dates:
                retagged += len(dates)
                _logger.info(
                    "l10n_sk_vat_return: tag 14 (r14) taken off %s posted "
                    "line(s) of %s dated %s to %s — EU services and the first "
                    "buyer's trojstranný obchod are not § 43 goods; returns "
                    "for those periods now recompute without them",
                    len(dates), company.display_name, min(dates), max(dates))
        if retagged:
            self.env["account.move.line"].invalidate_model(["tax_tag_ids"])
        return retagged

    def _cssk_sk_tag_bad_debt_refund_legs(self, companies):
        """Carry r26/r27 onto the REFUND legs of the § 25a bad-debt taxes.

        Stock ``l10n_sk`` ships ``vy_bad_debt_*`` (type ``sale``, § 25a oprava
        základu dane pri nevymožiteľnej pohľadávke) with the return tags on the
        **invoice** repartition only — base → r26, tax → r27 — because core CE
        has no kontrolný výkaz and only ever reports the ODS. 8 re-increase
        (a positive invoice). The relief itself, § 25a ods. 1–7, is a *reduction*
        issued as an opravný doklad / dobropis, which Odoo books as an
        ``out_refund``: the refund legs carry the amount, and stock leaves them
        untagged, so the credit note lands on no row of the DP DPH. KVDPHv17
        meanwhile puts the opravný doklad in oddiel C.1 (identified payer) or
        D.2 (debtor ceased / not a platiteľ) — and our KV resolver already
        routes an outbound correction there — so only the return side is short.

        Mirrors ``_cssk_sk_drop_r14_tag``: a post-load step, idempotent, found
        by shape (a sale tax whose invoice base leg carries r26) rather than by
        xmlid, so a chart that renamed or added a rate is still covered, and an
        upstream fix that tags the legs itself is a no-op here. Posted and draft
        refund-side lines booked before the fix are backfilled — tax lines from
        their repartition line, base lines through their taxes (they have no
        repartition line) — in SQL, because ``tax_tag_ids`` is lock-date
        protected and a company with a tax lock date would otherwise abort the
        upgrade. The backfill runs on every refund leg each time, so a run that
        stopped half-way is repaired by the next.

        Returns the number of move lines backfilled.
        """
        sk = self.env.ref("base.sk")
        Tag = self.env["account.account.tag"]
        tag26 = Tag._get_tax_tags("26", sk.id)
        tag27 = Tag._get_tax_tags("27", sk.id)
        if not (tag26 and tag27):
            return 0
        backfilled = 0
        for company in companies:
            # active_test=False on purpose: the archived historical-rate clones
            # (vy_bad_debt_20 / _10 …) carry r26 on their invoice base leg too,
            # and were copied from the current tax BEFORE this step tagged its
            # refund legs — so they would keep an untagged refund leg and report
            # a § 25a relief booked in a 20 % period onto no row.
            # The exact § 25a shape, not merely "a sale tax that touches r26":
            # base invoice leg → r26 AND tax invoice leg → r27. A tax carrying
            # only one of the two is some other correction and is left alone.
            def _is_bad_debt(tax):
                inv = tax.invoice_repartition_line_ids
                base = inv.filtered(lambda r: r.repartition_type == "base")
                vat = inv.filtered(lambda r: r.repartition_type == "tax")
                return bool(base.tag_ids & tag26) and bool(vat.tag_ids & tag27)

            taxes = self.env["account.tax"].with_context(
                active_test=False).search([
                    ("company_id", "=", company.id),
                    ("type_tax_use", "=", "sale"),
                ]).filtered(_is_bad_debt)
            if not taxes:
                continue
            for rep in taxes.refund_repartition_line_ids:
                if rep.repartition_type == "base":
                    want = tag26
                elif rep.repartition_type == "tax":
                    want = tag27
                else:
                    continue
                missing = want - rep.tag_ids
                if missing:
                    rep.tag_ids |= missing
            self.env.flush_all()
            # Backfill from every refund leg, not only the legs changed in
            # this run: a run that tagged the legs and stopped before the
            # lines would otherwise never be repaired.
            # Tax lines point at their repartition line. Base lines do not
            # (tax_repartition_line_id is NULL): they take the base leg's tags
            # through tax_ids, on the refund side under core's is_refund rule
            # (account.move.line._compute_is_refund) — a refund move, or a
            # journal entry whose sale-tax base line is a debit, flipped on a
            # reversal entry.
            self.env.cr.execute(
                """
                WITH wanted AS (
                    SELECT aml.id AS line_id, rt.account_account_tag_id AS tag_id
                      FROM account_move_line aml
                      JOIN account_account_tag_account_tax_repartition_line_rel rt
                        ON rt.account_tax_repartition_line_id
                           = aml.tax_repartition_line_id
                     WHERE aml.tax_repartition_line_id = ANY(%(legs)s)
                    UNION
                    SELECT aml.id, rt.account_account_tag_id
                      FROM account_move_line aml
                      JOIN account_move m ON m.id = aml.move_id
                      JOIN account_move_line_account_tax_rel lt
                        ON lt.account_move_line_id = aml.id
                      JOIN account_tax_repartition_line r
                        ON r.tax_id = lt.account_tax_id
                       AND r.document_type = 'refund'
                       AND r.repartition_type = 'base'
                      JOIN account_account_tag_account_tax_repartition_line_rel rt
                        ON rt.account_tax_repartition_line_id = r.id
                     WHERE aml.tax_repartition_line_id IS NULL
                       AND lt.account_tax_id = ANY(%(taxes)s)
                       AND (m.move_type IN ('out_refund', 'in_refund')
                            OR (m.move_type = 'entry'
                                AND ((COALESCE(aml.credit, 0) = 0)
                                     <> (m.reversed_entry_id IS NOT NULL))))
                )
                INSERT INTO account_account_tag_account_move_line_rel
                            (account_move_line_id, account_account_tag_id)
                SELECT w.line_id, w.tag_id
                  FROM wanted w
                  JOIN account_move_line aml ON aml.id = w.line_id
                 WHERE aml.company_id = %(company)s
                   AND w.tag_id = ANY(%(tags)s)
                   AND NOT EXISTS (
                       SELECT 1
                         FROM account_account_tag_account_move_line_rel x
                        WHERE x.account_move_line_id = w.line_id
                          AND x.account_account_tag_id = w.tag_id)
             RETURNING account_move_line_id
                """,
                {
                    "legs": taxes.refund_repartition_line_ids.filtered(
                        lambda r: r.repartition_type == "tax").ids,
                    "taxes": taxes.ids,
                    "company": company.id,
                    "tags": (tag26 | tag27).ids,
                },
            )
            rows = self.env.cr.fetchall()
            if rows:
                backfilled += len(rows)
                _logger.info(
                    "l10n_sk_vat_return: r26/r27 added to the § 25a bad-debt "
                    "refund legs of %s and backfilled onto %s existing "
                    "correction line(s) — § 25a opravné doklady now reach the "
                    "DP DPH",
                    company.display_name, len(rows))
        if backfilled:
            self.env["account.move.line"].invalidate_model(["tax_tag_ids"])
        return backfilled

    @template("sk", "account.tax")
    def _get_sk_vat_return_account_tax(self):
        """Received EU services, and the domestic taxes they are mapped from.

        Stock ``l10n_sk`` maps every domestic purchase tax, under the "Eu
        intra" fiscal position, to the ``vs_nad_eu_*`` taxes — the acquisition
        of GOODS from another member state, row 07/08 of the return. A service
        bought from an EU supplier is not an acquisition of goods: the place of
        supply is Slovakia and the recipient self-assesses under § 69 ods. 3,
        row 09/10. It was filed in the wrong row, and Odoo's mapping cannot
        tell the two apart, because a fiscal position maps a tax to a tax and
        never looks at the product.

        The chart already solves this on the SALE side by splitting the source:
        ``23% S`` (services) maps to ``0% EÚ S`` and ``23% T`` to ``0% EÚ T``.
        This does the same for purchases: domestic ``23% S`` / ``19% S`` /
        ``5% S`` purchase taxes with the Services scope, mapped under "Eu intra"
        to ``23% EÚ S`` / ``19% EÚ S`` / ``5% EÚ S``, which carry the
        repartition of the chart's own ``vs_rc_*`` (r09b/r10b, r09/r10,
        r09a/r10a). A service product gets the ``S`` tax as its vendor tax;
        goods keep the plain one and still map to the acquisition of goods.

        Reported by an external accountant: "Base odoo chýba nastavenie
        fiškálnej pozície na RC."

        Also the § 50 proportional-deduction taxes ``23% K`` / ``19% K`` /
        ``5% K`` (``SK_PAR50_TAXES``), and ``0% OUT``
        (``SK_OUT_OF_SCOPE_TAX``), the purchase outside the
        scope of Slovak VAT: no fiscal position maps to or from it, and it
        carries no tag. And ``0% NP`` (``SK_NON_PAYER_TAX``), the bill of a
        supplier who is not a VAT payer, which every domestic purchase tax
        maps to under "Domestic, not a VAT payer"; no tag either.
        """
        data = self._parse_csv("sk", "account.tax", module="l10n_sk_vat_return")
        self._deref_account_tags("sk", data)
        # The control statement routes self-assessment by this flag; set it
        # where the control statement is installed, and leave the field alone
        # where it is not (it belongs to l10n_cssk_kv_kh_base, which the VAT
        # return does not depend on). The KV module flags the same xmlids on
        # its own install, for the opposite installation order.
        for xmlid in SK_PAR50_TAXES:
            if xmlid in data:
                data[xmlid]["l10n_sk_par50_proportional"] = True
        if "cssk_control_is_reverse_charge" in self.env["account.tax"]._fields:
            for xmlid in SK_EU_SERVICE_TAXES:
                if xmlid in data:
                    data[xmlid]["cssk_control_is_reverse_charge"] = True
        return data

    @template("sk", "account.fiscal.position")
    def _get_sk_vat_return_account_fiscal_position(self):
        """The domestic position for contacts who are not VAT payers
        (``SK_NON_PAYER_POSITION``), just BEFORE the stock "Domestic": that
        one ships without ``vat_required`` and would otherwise take every
        Slovak contact, and both must come before the EU positions, whose
        country group includes Slovakia. Being first is safe because this
        one never matches a contact with a VAT number."""
        return {
            SK_NON_PAYER_POSITION: {
                "name": "Domestic, not a VAT payer",
                "name@sk": "Tuzemsko – neplatiteľ DPH",
                "sequence": 9,
                "auto_apply": True,
                "vat_required": False,
                "country_id": "base.sk",
                "cssk_vat_non_payer": True,
            },
        }

    def _cssk_load_sk_non_payer_position(self, company):
        """Create ``SK_NON_PAYER_POSITION`` in an existing company that lacks
        it; True when created. Placed one below the company's own domestic
        position, not at the template's 9: a company that renumbered its
        positions (1, 2, 3 …) would otherwise have it after "Eu private",
        which would take every Slovak contact without a VAT number first."""
        loader = self.sudo().with_company(company)
        if loader.ref(SK_NON_PAYER_POSITION, raise_if_not_found=False):
            return False
        data = loader._get_sk_vat_return_account_fiscal_position()
        domestic = loader.ref("fiscal_position_template_1",
                              raise_if_not_found=False)
        if domestic:
            data[SK_NON_PAYER_POSITION]["sequence"] = domestic.sequence - 1
        loader._load_data({"account.fiscal.position": data})
        return True

    def _cssk_sk_fit_tax_to_chart(self, loader, xmlid, vals, company):
        """Take out of ``vals`` what this company's chart does not have, where
        the tax is still right without it.

        A company whose Slovak chart was loaded before the 23 % rate has no
        ``vs_tuz_23`` and no 23 % tax group, and a company may have deleted a
        rate it never uses. Two references can go without making the tax
        wrong:

        * a **domestic tax the fiscal position maps from**
          (``original_tax_ids``): a tax the company does not have is on none
          of its documents, so there is nothing to map;
        * the **tax group**: the chart loader itself falls back to the
          default group, with a warning.

        Everything else — the fiscal position, the tax accounts — stays, and
        the tax is refused if it is missing, as before.

        Said at INFO, not as a warning with a traceback: it is the state of
        that company's chart, known and harmless, and an upgrade that logs a
        traceback is reported as failed by a hosting platform that reads the
        log, which rolls the whole upgrade back.
        """
        original = vals.get("original_tax_ids")
        if original and isinstance(original, str):
            refs = [ref for ref in original.split(",") if ref]
            known = [ref for ref in refs
                     if loader.ref(ref, raise_if_not_found=False)]
            if len(known) != len(refs):
                _logger.info(
                    "Tax %s for %s: not mapped from %s, which its chart lacks",
                    xmlid, company.display_name,
                    ", ".join(ref for ref in refs if ref not in known))
                vals["original_tax_ids"] = ",".join(known)
        group = vals.get("tax_group_id")
        if group and isinstance(group, str) \
                and not loader.ref(group, raise_if_not_found=False):
            _logger.info(
                "Tax %s for %s: tax group %s is not in its chart, the "
                "default group is used", xmlid, company.display_name, group)
            del vals["tax_group_id"]
        return vals

    def _cssk_load_sk_eu_service_taxes(self, companies):
        """Load the taxes above into companies that already have the chart:
        the received EU services and, since 19.0.1.19.0, ``0% OUT``; since
        19.0.1.23.0 also ``0% NP`` with its fiscal position "Domestic, not a
        VAT payer" (``_cssk_load_sk_non_payer_position``).

        ``@template`` data only materialises when a chart is loaded, so an
        existing company would never get them. Reuses the chart loader for the
        same xmlids, company prefixing and tag/account dereferencing a fresh
        load produces — but ONLY for the taxes the company lacks: ``_load_data``
        rewrites an existing record and appends repartition lines to it, and a
        full ``try_loading`` duplicates nine stock ``l10n_sk`` taxes per run.
        """
        loaded = 0
        for company in companies:
            loader = self.sudo().with_company(company)
            # Parsed per company: the loader consumes the dicts it is given.
            data = loader._get_sk_vat_return_account_tax()
            missing = {
                xmlid: vals for xmlid, vals in data.items()
                if not loader.ref(xmlid, raise_if_not_found=False)
            }
            if not missing:
                continue
            if SK_NON_PAYER_TAX in missing:
                # The position the tax belongs to, first. Its failure costs
                # the non-payer tax only (below), like a missing "Eu intra"
                # costs the EU-service taxes.
                try:
                    with self.env.cr.savepoint():
                        self._cssk_load_sk_non_payer_position(company)
                except Exception:
                    _logger.warning(
                        "Fiscal position %s not loaded for %s",
                        SK_NON_PAYER_POSITION, company.display_name,
                        exc_info=True)
            # A company that deleted "Eu intra" or a VAT tax group cannot take
            # these taxes as shipped. That must cost it those taxes, not cost
            # every company the module: this runs in the install hook and the
            # upgrade, where one raise aborts the whole operation. One tax at
            # a time, in file order (a domestic ``S`` tax before the EU tax
            # mapped from it), so a missing "Eu intra" does not also withhold
            # the out-of-scope tax, which refers to no fiscal position.
            for xmlid, vals in missing.items():
                self._cssk_sk_fit_tax_to_chart(loader, xmlid, vals, company)
                try:
                    with self.env.cr.savepoint():
                        loader._load_data({"account.tax": {xmlid: vals}})
                except Exception:
                    _logger.warning(
                        "Tax %s not loaded for %s — its chart lacks something "
                        "it refers to (fiscal position \"Eu intra\", a VAT "
                        "tax group, a tax account or the domestic tax it is "
                        "mapped from); create it by hand",
                        xmlid, company.display_name, exc_info=True)
                    continue
                loaded += 1
        return loaded

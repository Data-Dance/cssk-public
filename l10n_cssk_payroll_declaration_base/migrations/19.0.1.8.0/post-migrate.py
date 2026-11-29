"""Let the renamed field label be translated anew.

correction_type was labelled 'Correction Type' (sk_SK 'Typ opravy', cs_CZ 'Typ opravy');
it is now "Filing Type" on the shared mixin and the form's own name (Druh prehľadu, Typ podání, ...) on the forms that accept amendments. Reflecting the field rewrites only the English label,
and an upgrade loads the catalogues without overwriting, so the old Slovak
and Czech labels would stay. Where a field still carries exactly those old
translations they are dropped here; the catalogues loaded right after this
script fill the new ones in. A label somebody changed is left alone.
"""

FIELD = 'correction_type'
MODELS = ('l10n.sk.prehlad', 'l10n.sk.hlasenie', 'l10n.sk.vpp', 'l10n.sk.mvp', 'l10n.sk.rlfo', 'l10n.sk.health', 'l10n.sk.eldp', 'l10n.cz.pppz', 'l10n.cz.hoz', 'l10n.cz.jmhz.mh', 'l10n.cz.regzec', 'l10n.cz.pvpoj', 'l10n.cz.onz', 'l10n.cz.eldp', 'l10n.cz.vyuctovani')
OLD = {"sk_SK": 'Typ opravy', "cs_CZ": 'Typ opravy'}


def migrate(cr, version):
    if not version:
        return
    cr.execute(
        """
        UPDATE ir_model_fields
           SET field_description = jsonb_build_object(
                   'en_US', field_description->>'en_US')
         WHERE name = %s
           AND model IN %s
           AND (field_description->>'sk_SK' = %s
                OR field_description->>'cs_CZ' = %s)
        """,
        (FIELD, MODELS, OLD["sk_SK"], OLD["cs_CZ"]),
    )

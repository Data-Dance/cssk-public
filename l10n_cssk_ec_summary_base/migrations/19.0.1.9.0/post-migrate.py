"""Let the renamed field label be translated anew.

statement_type_id was labelled 'Statement Type' (sk_SK 'Typ výkazu', cs_CZ 'Typ výkazu');
it is now "Filing Type". Reflecting the field rewrites only the English label,
and an upgrade loads the catalogues without overwriting, so the old Slovak
and Czech labels would stay. Where a field still carries exactly those old
translations they are dropped here; the catalogues loaded right after this
script fill the new ones in. A label somebody changed is left alone.
"""

FIELD = 'statement_type_id'
MODELS = ('cssk.ec.summary.statement',)
OLD = {"sk_SK": 'Typ výkazu', "cs_CZ": 'Typ výkazu'}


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

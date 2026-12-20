# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Give an installed DPPDP9 version the rows of Příloha č. 1 tabulka B
(19.0.1.9.0).

The version and its rows are ``noupdate`` data, so an upgrade does not add
rows. This script does, by row code; a row that exists is left as it is, so
a second or an interrupted run changes nothing more. No existing row and no
return is touched: the table is new rows that feed no row of the II. oddíl.
"""
from odoo import SUPERUSER_ID, api

NEW_ROWS = [{'code': 'b01',
  'kind': 'asset_diff',
  'sequence': 200,
  'name': 'Příloha č. 1, tab. B ř.1 Odpisy hmotného a nehmotného majetku '
          'zařazeného do odpisové skupiny 1',
  'account_formula': 'tax_group_1'},
 {'code': 'b03',
  'kind': 'asset_diff',
  'sequence': 210,
  'name': 'Příloha č. 1, tab. B ř.3 Odpisy hmotného a nehmotného majetku '
          'zařazeného do odpisové skupiny 2',
  'account_formula': 'tax_group_2'},
 {'code': 'b04',
  'kind': 'asset_diff',
  'sequence': 220,
  'name': 'Příloha č. 1, tab. B ř.4 Odpisy hmotného a nehmotného majetku '
          'zařazeného do odpisové skupiny 3',
  'account_formula': 'tax_group_3'},
 {'code': 'b05',
  'kind': 'asset_diff',
  'sequence': 230,
  'name': 'Příloha č. 1, tab. B ř.5 Odpisy hmotného majetku zařazeného do '
          'odpisové skupiny 4',
  'account_formula': 'tax_group_4'},
 {'code': 'b06',
  'kind': 'asset_diff',
  'sequence': 240,
  'name': 'Příloha č. 1, tab. B ř.6 Odpisy hmotného majetku zařazeného do '
          'odpisové skupiny 5',
  'account_formula': 'tax_group_5'},
 {'code': 'b07',
  'kind': 'asset_diff',
  'sequence': 250,
  'name': 'Příloha č. 1, tab. B ř.7 Odpisy hmotného majetku zařazeného do '
          'odpisové skupiny 6',
  'account_formula': 'tax_group_6'},
 {'code': 'b08',
  'kind': 'manual',
  'sequence': 260,
  'name': 'Příloha č. 1, tab. B ř.8 Odpisy hmotného majetku podle § 30 odst. '
          '4 zákona, ve znění účinném do 31. prosince 2007 (zadává se '
          'ručně)'},
 {'code': 'b09',
  'kind': 'manual',
  'sequence': 270,
  'name': 'Příloha č. 1, tab. B ř.9 Odpisy hmotného majetku podle § 30 odst. '
          '4 až 6 a § 30b zákona (zadává se ručně)'},
 {'code': 'b10',
  'kind': 'manual',
  'sequence': 280,
  'name': 'Příloha č. 1, tab. B ř.10 Odpisy nehmotného majetku podle § 32a '
          'zákona, ve znění účinném do 31. prosince 2020 (zadává se ručně)'},
 {'code': 'b11',
  'kind': 'aggregate',
  'sequence': 290,
  'name': 'Příloha č. 1, tab. B ř.11 Daňové odpisy hmotného a nehmotného '
          'majetku celkem',
  'aggregate_formula': ('b01 + b03 + b04 + b05 + b06 + b07 '
                        '+ int(b08 + 0.5) + int(b09 + 0.5) '
                        '+ int(b10 + 0.5)')},
 {'code': 'b12',
  'kind': 'manual',
  'sequence': 300,
  'name': 'Příloha č. 1, tab. B ř.12 Účetní odpisy uplatněné podle § 24 '
          'odst. 2 písm. v) zákona (zadává se ručně)'}]


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    ver = env.ref("l10n_cz_dppo.cz_dppo_version_2025", raise_if_not_found=False)
    if not ver:
        return
    codes = set(ver.line_def_ids.mapped("code"))
    LineDef = env["cssk.income.tax.line.def"]
    for row in NEW_ROWS:
        if row["code"] not in codes:
            LineDef.create(dict(row, version_id=ver.id))

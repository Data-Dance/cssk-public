---
title: Peppol vedle služby Peppol od Odoo
summary: Drží registraci do služby Peppol od Odoo mimo společnost, která posílá e-faktury přes poskytovatele EDI, takže její Peppol adresa zůstane v jednom přístupovém bodu.
verified: 19.0.1.0.0
family: edi_base_peppol#odoo-peppol
---

Nainstaluje se sám, je-li nainstalován [module:edi_base_peppol](module:edi_base_peppol) i služba Peppol od Odoo (`account_peppol`). Pro společnost se zapnutým *Povolit e-fakturaci přes Peppol* a nainstalovaným přenosem nahradí tlačítko *Aktivovat Peppol* řádkem se jménem poskytovatele, na výzvy k aktivaci v dialogu *Odeslat* odpoví touto zprávou a registraci v Odoo odmítne. Chcete-li společnost předat službě Odoo, vypněte jí přepínač.

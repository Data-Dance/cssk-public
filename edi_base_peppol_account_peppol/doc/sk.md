---
title: Peppol popri službe Peppol od Odoo
summary: Drží registráciu do služby Peppol od Odoo mimo spoločnosti, ktorá posiela elektronické faktúry cez poskytovateľa EDI, takže jej Peppol adresa ostane v jednom prístupovom bode.
verified: 19.0.1.0.0
family: edi_base_peppol#odoo-peppol
---

Nainštaluje sa sám, keď je nainštalovaný [module:edi_base_peppol](module:edi_base_peppol) aj služba Peppol od Odoo (`account_peppol`). Pre spoločnosť so zapnutým *Povoliť e-fakturáciu cez Peppol* a nainštalovaným prenosom nahradí tlačidlo *Aktivovať Peppol* riadkom s menom poskytovateľa, na výzvy na aktiváciu v dialógu *Odoslať* odpovie touto správou a registráciu v Odoo odmietne. Ak chcete spoločnosť odovzdať službe Odoo, vypnite jej prepínač.

---
title: ePošťák — konektor (SAPI-SK 1.0)
summary: Pripojenie k prístupovému bodu ePošťák — prihlasovacie údaje, odosielanie, vyzdvihovanie prijatých dokladov, stav doručenia a kontrola dosiahnuteľnosti v sieti Peppol.
verified: 19.0.1.3.0
family: edi_epostak_peppol#statuses
---

Komunikuje s ePošťákom cez rozhranie SAPI-SK 1.0: prihlási sa pomocou vlastného **Client ID** a **Client Secret** spoločnosti pre aktívne prostredie, odošle každý doklad Peppol (*Sent* znamená prevzatý na prenos, nie doručený), vyzdvihne doklady čakajúce na vašu Peppol adresu a potvrdí ich až po uložení a každých 30 minút sa ePošťáka pýta, či boli odoslané doklady doručené (*Done*) alebo zlyhali (*Error*). Pridáva tlačidlo **Test Connection**, riadok **Last inbound poll** s tlačidlom **Poll inbound now**, aktivitu To-Do po opakovanom zlyhaní vyzdvihovania, nastavenia *Transfer Tuning* a tlačidlo **Check Peppol reachability** na kontaktoch.

Spolu s ním sa nainštaluje [module:edi_epostak_peppol](module:edi_epostak_peppol), ktorý z prijatých dokladov vytvára faktúry; celé nastavenie opisuje [návod k ePošťáku](module:edi_epostak_peppol#setup).

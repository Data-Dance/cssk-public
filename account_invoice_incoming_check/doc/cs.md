---
title: Kontrola došlých faktur
summary: Dodavatelské faktury, které přijdou e-mailem, jako elektronická faktura nebo přes vytěžení pomocí AI, čekají před zaúčtováním na kontrolu člověkem.
verified: 19.0.1.0.0
---

## K čemu slouží {#purpose}

Fakturu, kterou někdo zadá ručně, ten člověk při zadávání viděl. Fakturu, která přijde sama, neviděl nikdo: přišla na e-mailovou adresu pro faktury, jako elektronická faktura přes Peppol, nebo ji z PDF přečetlo vytěžení pomocí AI. Dodavatel, datum splatnosti, bankovní účet i částka jsou na ní takové, jaké je uvedl odesílatel nebo jaké je přečetl stroj.

Tento modul každou takovou fakturu označí **Ke kontrole** a označení ponechá, dokud ji někdo neporovná s dokladem. Ručně zadaných faktur se netýká.

Závisí pouze na modulu `account`, takže funguje v edici Community i Enterprise a i bez zbytku české a slovenské lokalizace.

## Které faktury se označí {#channels}

| Způsob doručení | Kdy |
|---|---|
| E-mail | faktura vznikla ze zprávy poslané na e-mailový alias nákupního deníku |
| Elektronická faktura (Peppol) | faktura vznikla z přijatého dokumentu Peppol, přes [naše moduly Peppol](module:edi_base_peppol) nebo přes Peppol přímo v Odoo |
| Vytěžení pomocí AI | fakturu vyplnilo [vytěžení pomocí AI](module:account_invoice_ai_extract), i když jste ji nahráli sami |

Faktura, která přišla e-mailem a poté ji přečetla AI, zůstává *E-mail*. Pokud AI přečte fakturu znovu poté, co ji někdo zkontroloval, faktura se označí znovu, protože čtení nahradilo řádky, které ten člověk viděl.

Odběratelské faktury se neoznačují nikdy. Neoznačí se ani faktura, kterou vytvoříte nebo nahrajete ručně bez vytěžení pomocí AI.

## Kontrola faktury {#checking}

Označená faktura má nad formulářem žlutý pruh se způsobem doručení a s body, na které se vyplatí podívat:

- **dodavatele se nepodařilo rozpoznat**, nebo jde o **první fakturu** od dodavatele;
- **bankovní účet je u dodavatele nový**: není na žádné jeho dříve zaúčtované faktuře a nikdo jej neoznačil jako důvěryhodný. Změněný bankovní účet na jinak běžné faktuře je obvyklá podoba fakturačního podvodu, proto si jej ověřte u dodavatele přes kontakt, který už máte, ne přes ten na faktuře;
- **datum splatnosti již uplynulo**, liší se od data, které uvádí **samotný doklad** (elektronické faktury), nebo od data podle **platebních podmínek dodavatele**;
- **částka uvedená na dokladu** se liší od součtu řádků faktury (elektronické faktury a vytěžení pomocí AI);
- faktura **nemá řádky**, nebo má řádky **bez daně**.

Duplicitní číslo dodavatelské faktury hlásí Odoo vlastním pruhem jako u každé faktury.

Opravte, co je třeba, a poté udělejte jednu ze tří věcí; každá označení zruší:

- **Označit jako zkontrolované** ponechá fakturu v konceptu pro toho, kdo ji zaúčtuje;
- **Potvrdit** ji zaúčtuje;
- **Zrušit** ji zruší.

Kdo a kdy označení zrušil, je v historii faktury. Vrácení zaúčtované faktury do konceptu ji znovu neoznačí.

## Kde najít faktury ke kontrole {#finding}

- Karta nákupního deníku na přehledu Účetnictví ukazuje **N Ke kontrole**; odkaz je otevře.
- Seznam faktur má filtry **Ke kontrole** a **Doručeno automaticky** a lze jej seskupit podle **Způsobu doručení**.
- V seznamu lze zapnout sloupce *Ke kontrole* a *Způsob doručení*.

## Automatické účtování {#autopost}

Odoo umí faktury dodavatele účtovat samo (*Automaticky účtovat faktury* na kontaktu nastavené na *Vždy*). Označená faktura se takto **nezaúčtuje**: zaúčtování označení ruší, takže by byla zaúčtována, aniž by ji někdo viděl. Faktura to uvede ve své historii a po kontrole se zaúčtuje běžným způsobem.

## Omezení {#limitations}

- Body v pruhu jsou upozornění, ne ověření. I fakturu bez bodů je třeba porovnat s dokladem.
- Částka a datum splatnosti z dokladu se čtou z elektronických faktur UBL a CII a z vytěžení pomocí AI. U PDF, které přišlo e-mailem a AI je nečetla, není s čím porovnávat.
- Označení ruší pro celou fakturu jeden člověk; druhý schvalovací krok zde není. Vlastní *Kontrola* zaúčtovaných záznamů v Odoo je samostatná a zůstává k dispozici.

---
title: Kontrola došlých faktúr
summary: Dodávateľské faktúry, ktoré prídu e-mailom, ako elektronická faktúra alebo cez vyťaženie pomocou AI, čakajú pred zaúčtovaním na kontrolu človekom.
verified: 19.0.1.0.0
---

## Na čo slúži {#purpose}

Faktúru, ktorú niekto zadá ručne, ten človek pri zadávaní videl. Faktúru, ktorá príde sama, nevidel nikto: prišla na e-mailovú adresu pre faktúry, ako elektronická faktúra cez Peppol, alebo ju z PDF prečítalo vyťaženie pomocou AI. Dodávateľ, dátum splatnosti, bankový účet aj suma sú na nej také, aké ich uviedol odosielateľ alebo aké ich prečítal stroj.

Tento modul každú takú faktúru označí **Na kontrolu** a označenie ponechá, kým ju niekto neporovná s dokladom. Ručne zadaných faktúr sa netýka.

Závisí iba od modulu `account`, takže funguje v edícii Community aj Enterprise a aj bez zvyšku českej a slovenskej lokalizácie.

## Ktoré faktúry sa označia {#channels}

| Spôsob doručenia | Kedy |
|---|---|
| E-mail | faktúra vznikla zo správy poslanej na e-mailový alias nákupného denníka |
| Elektronická faktúra (Peppol) | faktúra vznikla z prijatého dokumentu Peppol, cez [naše moduly Peppol](module:edi_base_peppol) alebo cez Peppol priamo v Odoo |
| Vyťaženie pomocou AI | faktúru vyplnilo [vyťaženie pomocou AI](module:account_invoice_ai_extract), aj keď ste ju nahrali sami |

Faktúra, ktorá prišla e-mailom a potom ju prečítala AI, zostáva *E-mail*. Ak AI prečíta faktúru znova po tom, čo ju niekto skontroloval, faktúra sa označí znova, pretože čítanie nahradilo riadky, ktoré ten človek videl.

Odberateľské faktúry sa neoznačujú nikdy. Neoznačí sa ani faktúra, ktorú vytvoríte alebo nahráte ručne bez vyťaženia pomocou AI.

## Kontrola faktúry {#checking}

Označená faktúra má nad formulárom žltý pruh so spôsobom doručenia a s bodmi, na ktoré sa oplatí pozrieť:

- **dodávateľa sa nepodarilo rozpoznať**, alebo ide o **prvú faktúru** od dodávateľa;
- **bankový účet je u dodávateľa nový**: nie je na žiadnej jeho skôr zaúčtovanej faktúre a nikto ho neoznačil ako dôveryhodný. Zmenený bankový účet na inak bežnej faktúre je obvyklá podoba fakturačného podvodu, preto si ho overte u dodávateľa cez kontakt, ktorý už máte, nie cez ten na faktúre;
- **dátum splatnosti už uplynul**, líši sa od dátumu, ktorý uvádza **samotný doklad** (elektronické faktúry), alebo od dátumu podľa **platobných podmienok dodávateľa**;
- **suma uvedená na doklade** sa líši od súčtu riadkov faktúry (elektronické faktúry a vyťaženie pomocou AI);
- faktúra **nemá riadky**, alebo má riadky **bez dane**.

Duplicitné číslo dodávateľskej faktúry hlási Odoo vlastným pruhom ako pri každej faktúre.

Opravte, čo treba, a potom urobte jednu z troch vecí; každá označenie zruší:

- **Označiť ako skontrolované** ponechá faktúru v koncepte pre toho, kto ju zaúčtuje;
- **Potvrdiť** ju zaúčtuje;
- **Zrušiť** ju zruší.

Kto a kedy označenie zrušil, je v histórii faktúry. Vrátenie zaúčtovanej faktúry do konceptu ju znova neoznačí.

## Kde nájsť faktúry na kontrolu {#finding}

- Karta nákupného denníka na prehľade Účtovníctva ukazuje **N Na kontrolu**; odkaz ich otvorí.
- Zoznam faktúr má filtre **Na kontrolu** a **Doručené automaticky** a dá sa zoskupiť podľa **Spôsobu doručenia**.
- V zozname sa dajú zapnúť stĺpce *Na kontrolu* a *Spôsob doručenia*.

## Automatické účtovanie {#autopost}

Odoo vie faktúry dodávateľa účtovať samo (*Automaticky účtovať faktúry* na kontakte nastavené na *Vždy*). Označená faktúra sa takto **nezaúčtuje**: zaúčtovanie označenie ruší, takže by bola zaúčtovaná bez toho, aby ju niekto videl. Faktúra to uvedie vo svojej histórii a po kontrole sa zaúčtuje bežným spôsobom.

## Obmedzenia {#limitations}

- Body v pruhu sú upozornenia, nie overenie. Aj faktúru bez bodov treba porovnať s dokladom.
- Suma a dátum splatnosti z dokladu sa čítajú z elektronických faktúr UBL a CII a z vyťaženia pomocou AI. Pri PDF, ktoré prišlo e-mailom a AI ho nečítala, nie je s čím porovnávať.
- Označenie ruší pre celú faktúru jeden človek; druhý schvaľovací krok tu nie je. Vlastná *Kontrola* zaúčtovaných zápisov v Odoo je samostatná a zostáva k dispozícii.

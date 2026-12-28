---
title: Postúpené dodávateľské faktúry
summary: Zaplaťte faktúru dodávateľa faktoringovej spoločnosti, ktorej ju postúpil; faktúra, jej DPH aj záväzok zostávajú na dodávateľovi.
verified: 19.0.1.0.0
---

## Na čo slúži {#purpose}

Dodávateľ, ktorý predáva svoje faktúry faktoringovej spoločnosti (faktoring, *postúpenie pohľadávky*), vám pošle oznámenie o postúpení a požiada vás, aby ste odteraz platili na účet faktoringovej spoločnosti. Po oznámení vás platba dodávateľovi zo záväzku nezbavuje, zbaví vás len platba faktoringovej spoločnosti ([§ 526 ods. 1 Občianskeho zákonníka](law:sk/1964/40#paragraf-526.odsek-1); v Česku platia rovnako pravidlá [občanského zákoníku](law:cz/2012/89) o *postoupení pohledávky*).

Nič iné sa nemení. Plnenie dodal dodávateľ, preto zostáva partnerom faktúry: odpočet DPH, daňové priznanie a kontrolný výkaz aj záväzok zostávajú dodávateľovi. Iný je len účet, na ktorý idú peniaze.

Samotné Odoo ponúka na faktúre len vlastné bankové účty dodávateľa. Obvyklé obídenie, skopírovať IBAN faktoringovej spoločnosti ku každému dodávateľovi, ktorého financuje, zakryje, komu účet patrí, a keď ho faktoringová spoločnosť zmení, treba ho opraviť v každej kópii. Tento modul preto zaznamená faktoring tam, kam patrí.

Závisí len od modulu `account` z Odoo.

## Nastavenie {#setup}

1. Otvorte faktoringovú spoločnosť ako kontakt a na záložke *Fakturácia* (Predaj a nákup) zaškrtnite **Faktoringová spoločnosť**. Pridajte k nej jej bankový účet a ak to vaše platby vyžadujú, označte ho ako dôveryhodný.
2. Voliteľne pri dodávateľovi, ktorý postupuje všetky svoje faktúry, nastavte **Postupuje pohľadávky** na faktoringovú spoločnosť a **Postupuje od** na dátum z oznámenia. Nové faktúry od tohto dodávateľa potom začnú ako postúpené.

## Na faktúre {#bill}

Dodávateľská faktúra má vedľa bankového účtu príjemcu políčko **Postúpená**.

- Ak je zaškrtnuté, faktúra vyžaduje **Faktoringovú spoločnosť** a bankový účet príjemcu sa vyberá z účtov tejto spoločnosti namiesto účtov dodávateľa.
- Modrý pruh na postúpenej faktúre hovorí, komu a na ktorý účet platiť.
- Faktúra od dodávateľa s predvolenou hodnotou *Postupuje pohľadávky* začne zaškrtnutá, ak dátum faktúry nie je skôr ako *Postupuje od*. Na každej jednotlivej faktúre, ktorú dodávateľ nepostúpil, ho môžete odškrtnúť, a zaškrtnúť ho na jednotlivej faktúre dodávateľa bez predvolenej hodnoty.
- Zmena predvolenej hodnoty pri dodávateľovi nikdy nezmení existujúce faktúry: každá si ponechá to, s čím bola potvrdená.
- Duplikovaná faktúra si postúpenie ponechá, rovnako ako účet príjemcu.

Dobropisy a odberateľské faktúry sa nemenia.

## Čo sa kontroluje {#checks}

- Postúpenú faktúru **nemožno potvrdiť** bez faktoringovej spoločnosti ani s účtom príjemcu, ktorý jej nepatrí. To isté platí pri zmene účtu na už potvrdenej postúpenej faktúre a postúpenie potvrdenej faktúry možno zmeniť len po jej vrátení do konceptu.
- Faktúra, ktorej účet príjemcu nepatrí dodávateľovi ani jej faktoringovej spoločnosti, zobrazí **žlté upozornenie** s majiteľom účtu. Ak dodávateľ faktúru postúpil, označte ju ako postúpenú; inak účet pred platbou overte: zmenený IBAN na faktúre je známy spôsob podvodu.

## Platenie {#paying}

- **Zaregistrovať platbu** navrhne účet z faktúry, takže postúpená faktúra sa zaplatí faktoringovej spoločnosti. Partnerom platby zostáva dodávateľ a jej referenciou číslo faktúry dodávateľa, podľa ktorého si ju faktoringová spoločnosť páruje.
- Pri spoločnej platbe viacerých faktúr jedného dodávateľa zostanú postúpené a nepostúpené faktúry v samostatných platbách, lebo idú na rôzne účty.
- Na ručne zadanej platbe možno pri dodávateľovi vybrať okrem jeho vlastného účtu aj účet ktorejkoľvek faktoringovej spoločnosti.
- Platobné príkazy a hromadné platby berú účet z faktúry alebo z platby, takže sa riadia tým istým pravidlom.

## S vyťažovaním pomocou AI {#ai}

S [vyťažovaním faktúr pomocou AI](module:account_invoice_ai_extract) sa faktúra, na ktorej doklade je vytlačený účet faktoringovej spoločnosti, automaticky označí ako postúpená tejto spoločnosti. Účet sa ku dodávateľovi nekopíruje a dodávateľ sa podľa neho nikdy nerozpoznáva. Ak je faktúra dodávateľa postúpená podľa predvoľby, ale na doklade nie je žiadny účet faktoringovej spoločnosti, faktúra si jej účet ponechá a chatter vás požiada overiť, či bola táto faktúra postúpená.

## Dobré vedieť {#notes}

- **Česko:** platba platiteľovi DPH prevodom na iný účet, než je jeho účet zverejnený správcom dane, je jedným z dôvodov, pre ktoré môže príjemca ručiť za nezaplatenú daň dodávateľa ([§ 109 ZDPH](law:cz/2004/235#p109)). Účet faktoringovej spoločnosti nie je zverejnený účet dodávateľa, preto majte oznámenie o postúpení pri faktúre a postup si dohodnite so svojím účtovníkom.
- Oznámenie o postúpení priložte k dodávateľovi alebo k faktúre; modul ho nevyžaduje.

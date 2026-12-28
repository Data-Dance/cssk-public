---
title: Postoupené přijaté faktury
summary: Zaplaťte fakturu dodavatele faktoringové společnosti, které ji postoupil; faktura, její DPH i závazek zůstávají u dodavatele.
verified: 19.0.1.0.0
---

## K čemu slouží {#purpose}

Dodavatel, který prodává své faktury faktoringové společnosti (faktoring, *postoupení pohledávky*), vám pošle oznámení o postoupení a požádá vás, abyste od té doby platili na účet faktoringové společnosti. Po oznámení vás platba dodavateli dluhu nezprostí, zprostí vás jen platba faktoringové společnosti (pravidla [občanského zákoníku](law:cz/2012/89) o *postoupení pohledávky*; na Slovensku [§ 526 ods. 1 Občianskeho zákonníka](law:sk/1964/40#paragraf-526.odsek-1)).

Nic jiného se nemění. Plnění dodal dodavatel, proto zůstává partnerem faktury: odpočet DPH, daňové přiznání a kontrolní hlášení i závazek zůstávají dodavateli. Jiný je jen účet, na který jdou peníze.

Samotné Odoo nabízí na faktuře jen vlastní bankovní účty dodavatele. Obvyklé obejití, zkopírovat IBAN faktoringové společnosti ke každému dodavateli, kterého financuje, zakryje, komu účet patří, a když ho faktoringová společnost změní, je třeba ho opravit v každé kopii. Tento modul proto zaznamená faktoring tam, kam patří.

Závisí jen na modulu `account` z Odoo.

## Nastavení {#setup}

1. Otevřete faktoringovou společnost jako kontakt a na záložce *Fakturace* (Prodej a nákup) zaškrtněte **Faktoringová společnost**. Přidejte k ní její bankovní účet a vyžadují-li to vaše platby, označte ho jako důvěryhodný.
2. Volitelně u dodavatele, který postupuje všechny své faktury, nastavte **Postupuje pohledávky** na faktoringovou společnost a **Postupuje od** na datum z oznámení. Nové faktury od tohoto dodavatele pak začnou jako postoupené.

## Na faktuře {#bill}

Přijatá faktura má vedle bankovního účtu příjemce políčko **Postoupená**.

- Je-li zaškrtnuté, faktura vyžaduje **Faktoringovou společnost** a bankovní účet příjemce se vybírá z účtů této společnosti místo účtů dodavatele.
- Modrý pruh na postoupené faktuře říká, komu a na který účet platit.
- Faktura od dodavatele s výchozí hodnotou *Postupuje pohledávky* začne zaškrtnutá, není-li datum faktury dříve než *Postupuje od*. Na každé jednotlivé faktuře, kterou dodavatel nepostoupil, ho můžete odškrtnout, a zaškrtnout ho na jednotlivé faktuře dodavatele bez výchozí hodnoty.
- Změna výchozí hodnoty u dodavatele nikdy nezmění existující faktury: každá si ponechá to, s čím byla potvrzena.
- Duplikovaná faktura si postoupení ponechá, stejně jako účet příjemce.

Dobropisy a vydané faktury se nemění.

## Co se kontroluje {#checks}

- Postoupenou fakturu **nelze potvrdit** bez faktoringové společnosti ani s účtem příjemce, který jí nepatří. Totéž platí při změně účtu na již potvrzené postoupené faktuře a postoupení potvrzené faktury lze změnit jen po jejím vrácení do konceptu.
- Faktura, jejíž účet příjemce nepatří dodavateli ani její faktoringové společnosti, zobrazí **žluté upozornění** s majitelem účtu. Pokud dodavatel fakturu postoupil, označte ji jako postoupenou; jinak účet před platbou ověřte: změněný IBAN na faktuře je známý způsob podvodu.

## Placení {#paying}

- **Zaregistrovat platbu** navrhne účet z faktury, takže postoupená faktura se zaplatí faktoringové společnosti. Partnerem platby zůstává dodavatel a její referencí číslo faktury dodavatele, podle kterého si ji faktoringová společnost páruje.
- Při společné platbě více faktur jednoho dodavatele zůstanou postoupené a nepostoupené faktury v samostatných platbách, protože jdou na různé účty.
- Na ručně zadané platbě lze u dodavatele vybrat kromě jeho vlastního účtu i účet kterékoli faktoringové společnosti.
- Platební příkazy a hromadné platby berou účet z faktury nebo z platby, takže se řídí stejným pravidlem.

## S vytěžováním pomocí AI {#ai}

S [vytěžováním faktur pomocí AI](module:account_invoice_ai_extract) se faktura, na jejímž dokladu je vytištěn účet faktoringové společnosti, automaticky označí jako postoupená této společnosti. Účet se k dodavateli nekopíruje a dodavatel se podle něj nikdy nerozpoznává. Je-li faktura dodavatele postoupená podle předvolby, ale na dokladu není žádný účet faktoringové společnosti, faktura si její účet ponechá a chatter vás požádá ověřit, zda byla tato faktura postoupena.

## Dobré vědět {#notes}

- **Česko:** platba plátci DPH převodem na jiný účet, než je jeho účet zveřejněný správcem daně, je jedním z důvodů, pro které může příjemce ručit za nezaplacenou daň dodavatele ([§ 109 ZDPH](law:cz/2004/235#p109)). Účet faktoringové společnosti není zveřejněný účet dodavatele, proto mějte oznámení o postoupení u faktury a postup si dohodněte se svým účetním.
- Oznámení o postoupení přiložte k dodavateli nebo k faktuře; modul ho nevyžaduje.

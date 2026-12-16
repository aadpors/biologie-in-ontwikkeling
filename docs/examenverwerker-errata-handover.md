# Handover — Examenverwerker: errata als examendocument

## Doel

Een erratum kan samen met de overige PDF's van een nieuw examen worden geüpload. De bestaande import-, controle-, synchronisatie- en publicatieroute blijft de enige verwerkingsroute.

## Gecontroleerde broncasus

Bronbestand: `VW-1018-a-19-1-o-E.pdf` (vwo biologie 2019, tijdvak 1).

De tekstlaag van het originele bestand bevat:
> Op pagina 13 moet vraag 22 worden overgeslagen. Streep deze vraag door.

De eerste instructiezin is bepalend: vraag 22 moet worden overgeslagen. De tweede zin herhaalt dit als kandidaat-instructie om de vraag door te strepen.

## Implementatie in deze wijziging

- Officiële suffix `-o-E` wordt als documenttype `erratum` herkend.
- De importbundel herkent `VW-1018-a-19-1-o-E.pdf` als behorend bij hetzelfde examen als `VW-1018-a-19-1-o.pdf`.
- De PDF blijft byte-voor-byte als bronbestand opgeslagen; het erratum wordt niet als tweede opgavenboekje verwerkt.
- Na de definitieve vraag- en contextfragmentselecties (stap `snippets`) volgt een afzonderlijke stap **Erratum verwerken**.
- De applicatie leest de PDF-tekstlaag, herkent expliciete vraaguitsluitingen en toont de gevonden bronpassage. Herkende nummers worden vooraf geselecteerd, maar worden pas toegepast na expliciete bevestiging.
- Als er geen eenduidige instructie wordt herkend, worden geen vragen automatisch uitgesloten; de docent kan de bestaande vraagfragmenten handmatig selecteren.
- De bevestiging bewaart de uitgesloten vraagnummers, bronbestandsnaam, SHA-256 en de herkende bronpassages als workflowbewijs.
- De publicatiebouwer laat bevestigde vragen weg uit de oefendataset en verwijdert contextgroepen die daardoor geen resterende vragen meer bevatten. De oorspronkelijke vraag, fragmenten en bronbestanden blijven in de examenadministratie behouden.

## Veiligheids- en compatibiliteitsregels

- Een uitsluiting moet verwijzen naar een vraagnummer dat daadwerkelijk in de goedgekeurde opgavenfragmenten voorkomt.
- De bevestiging moet bij de SHA-256 van het actuele erratumdocument horen.
- Er mag maximaal één erratumdocument aan een examen zijn toegewezen.
- Bestaande examens zonder erratum slaan de nieuwe stap automatisch over.
- Wijziging of heropening van de erratumstap maakt de eindcontrole en publicatie opnieuw controleplichtig.
- Geen wijziging aan vraagdetectie, bestaande antwoordherkenning of de bron-PDF.

## Testdekking

- Officiële bestandsnaamherkenning.
- Importbundeling van `-o` en `-o-E`.
- Uitlezen van de exacte CvTE-formulering uit een PDF.
- API-integratie voor import, metadata, uitlezing en bevestiging.
- Afwijzing van uitsluiting van een niet-bestaande vraag.
- Frontendcontracten voor workflowvolgorde en publicatiefilter.
- Examenverwerker Linux-/Windows-CI en websitevalidatie/browserproef moeten op de definitieve PR-head slagen voordat deze wijziging wordt vrijgegeven.

## Versie, branch en rollback

- Pakketversie: `0.19.49`.
- Werkbranch: `feature/examenverwerker-errata`.
- Basis: `main`.
- Geen directe wijziging aan `main`; integratie uitsluitend via pull request.
- Geen database-schemawijziging en geen wijziging aan bestaande examenbestanden.
- Rollback: revert de mergecommit van de pull request. De eerdere programmaversie negeert de nieuwe erratum-evidence; de bron-PDF blijft onaangetast.

## Status

- Pull request: [#68](https://github.com/aadpors/biologie-in-ontwikkeling/pull/68), nog als concept en niet samengevoegd.
- Gevalideerde PR-head: \`e46118939e6067421b39dc7453269d7e8f09586c\`.
- Examenverwerker-CI: run \`49784713769\` geslaagd. De volledige Python-testsuite, JavaScript-syntaxcontrole, diagnose op een bestaand vwo-examen, Windows-startcontrole en opbouw/upload van het portable pakket zijn geslaagd.
- Websitevalidatie: run \`49784713636\` geslaagd. Validatie, oefenmodulebrowserproef, beheeromgeving, homepage en praktische Chromium-proef zijn geslaagd.
- De gerichte parser-, import-, API- en publicatiefiltertests zijn onderdeel van de geslaagde controles.
- De Windows-package-artifact is door de workflow aangemaakt; de wijziging is nog niet in \`main\` opgenomen en is dus nog geen reguliere update voor de lokale installatie.
- Geen database-schemawijziging en geen directe wijziging aan \`main\`. Samenvoegen blijft wachten op expliciete toestemming.

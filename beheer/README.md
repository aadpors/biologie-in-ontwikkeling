# BioScope-beheeromgeving

## Doel en afbakening

De beheerpagina heeft twee functies:

1. De actuele portable Windows-download van de Examenverwerker aanbieden.
2. Een afgeschermd dashboard tonen met geaggregeerde gebruiksstatistieken en de omvang van de gepubliceerde examendatabase.

De beheerpagina is nadrukkelijk geen tweede examenverwerkingsroute. Er is geen upload, inventarisatie, analyse, correctie, rubricering, exportpakket of publicatieactie op deze pagina.

## Enige verwerkingsroute

De Examenverwerker is de enige plek waar examens worden:
- geïmporteerd;
- geanalyseerd en handmatig gecorrigeerd;
- gerubriceerd en gecontroleerd;
- gepubliceerd en gesynchroniseerd.

De vaste databron blijft de synchronisatiebranch bouw/examenverwerker-0.19-voorzichtig. De bestaande workflow bouwt uit die gegevens exam-data/bioscope-examenoefenen.json en publiceert alleen na validatie. Synchroniseer de databronbranch nooit naar main.

De Examenverwerker krijgt in versie 0.19.48 een korte verduidelijking in de interface. De bestaande import-, analyse-, leer- en synchronisatiefuncties blijven intact. Het onderdeel Analyseer en synchroniseer automatisch is uitsluitend een analyse van correctie-/leerpatronen voor het verbeteren van de software; het is geen tweede route voor het verwerken van examens.

## Download

De beheerpagina zoekt via de openbare GitHub Actions API de nieuwste geslaagde portable build op main en controleert of het artifact nog beschikbaar is. De downloadlink opent de bijbehorende workflowrun. GitHub-aanmelding is vereist. Workflow-artifacts verlopen; de beheerpagina valt bij een API-storing terug op de workflowpagina.

De portable build bevat programmabestanden, maar geen lokale examendatabase, examendocumenten, synchronisatietokens of gebruikersinstellingen. De bestaande installatie en gegevensmap worden niet overschreven.

## Dashboard

- Geregistreerde paginaweergaven van de afgelopen 30 dagen en vandaag.
- Dagelijkse gebruiksgrafiek en verdeling over start-, leerling- en docentomgeving.
- Aantallen examens, examenvragen, contextgroepen, gerubriceerde vragen en vraagafbeeldingen uit de gepubliceerde examendataset.

De gebruiksmeting registreert alleen toegestane eventtypen en paginacategorieën. De eventtabel slaat geen gebruikers-ID's, sessie-ID's, IP-adressen, cookies of apparaat-ID's op; de registratie verstuurt alleen eventtype en paginacategorie. De statistiek telt paginaweergaven, geen unieke bezoekers. Herhaald openen of verversen telt opnieuw.

De migratie 20261215195000_site_usage_analytics.sql moet nog gecontroleerd en toegepast worden voordat de gebruiksgrafieken gegevens ontvangen. Tot die tijd toont de beheerpagina de inhoudsstatistieken en een melding dat de gebruiksregistratie nog niet actief is.

## Beveiliging

- Supabase Auth-login zonder openbare registratie.
- Alleen een permanente gebruiker met server-beheerde app_metadata.role = admin ziet het dashboard.
- RLS laat publieke clients uitsluitend toegestane gebruiksevents toevoegen.
- Alleen permanente admins mogen gebruiksevents lezen.
- Er staat geen service-role key in de frontend.

Supabase-project: xhlkjruauimxrjyvqiac.

## Historische exam-invoer

De oude tabellen exam_ingest_jobs, exam_ingest_events, de private bucket exam-inbox en de Edge Function inventory-exam-upload worden niet meer vanuit de beheerpagina gebruikt. Bestaande records, policies, bucket en functie worden niet verwijderd of opnieuw uitgerold; ze blijven behouden voor herstel/audit totdat afzonderlijk is vastgesteld dat opruimen veilig is.

## Validatie en vrijgave

De beheerpagina wordt pas live na:
- geslaagde websitevalidatie;
- geslaagde Chromium-adminbrowserproef;
- controle dat upload-, inventarisatie- en ChatGPT-verwerkingsfuncties ontbreken;
- controle van admin-, gewone en anonieme rolweergave;
- een echte logincontrole en downloadtest door de eigenaar;
- toepassing en controle van de gebruiksstatistiek-migratie.

main en de live website blijven ongewijzigd totdat de eigenaar de PR na controle laat samenvoegen.

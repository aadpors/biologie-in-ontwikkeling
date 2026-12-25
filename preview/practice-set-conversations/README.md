# BioScope lokale preview – leerling-docentgesprekken

## Starten op Windows

1. Download de ZIP van de featurebranch in pull request #180 en pak die volledig uit.
2. Open de map preview/practice-set-conversations.
3. Klik met rechts op Start-BioScope-Preview.ps1 en kies Uitvoeren met PowerShell. Bij een blokkade kun je vanuit PowerShell in die map het commando powershell -ExecutionPolicy Bypass -File .\Start-BioScope-Preview.ps1 uitvoeren.
4. De starter herkent de standaardbrowser en opent de preview automatisch in een privévenster: Edge InPrivate, Chrome Incognito of Firefox Privénavigatie. Je normale BioScope-sessies, cookies en aangemelde testaccounts worden niet gebruikt.
5. De lokale preview opent op http://127.0.0.1:8765/preview/practice-set-conversations/. De leerling- en docentrol zijn fictieve previewrollen; je hebt geen echte testaccounts nodig.
6. Laat het PowerShell-venster open zolang je test. Druk op Enter om de lokale server te stoppen.

Vereist: Python 3 en een ondersteunde installatie van Microsoft Edge, Google Chrome of Mozilla Firefox. Er worden geen packages geïnstalleerd.

## Inhoud van de oefenset

De demo gebruikt twee volledige contextgroepen uit HAVO 2021 tijdvak 1:

- **Pas op voor tekenbeten!** – vragen 1 tot en met 7.
- **Groenten telen op Mars** – vragen 8 tot en met 12.

De twaalf examenvragen, contextfragmenten en vraagafbeeldingen worden rechtstreeks uit exam-data/bioscope-examenoefenen.json geladen. De preview kopieert of vervangt deze examendata niet.

## Testscenario

1. Open de leerlingomgeving. Controleer of de eerste contextgroep zeven vragen bevat.
2. Controleer bij vraag 3 of het chatpictogram rechts naast 'Jouw antwoord' staat, binnen het antwoordkader. Open het zwevende chatvenster. Controleer of de pagina op dezelfde scrollpositie blijft en dat alleen berichten en het invoerveld zichtbaar zijn. Enter maakt een nieuwe regel; onder het veld staat 'Ctrl + Enter om te verzenden'. Minimaliseer het venster en laat de docent een bericht sturen: het chaticoontje krijgt een stip en er verschijnt een afzonderlijke melding rechtsonder op de pagina. Open het gesprek vanuit die melding.
3. Navigeer naar de tweede contextgroep. Controleer of deze vijf vragen bevat en open bij vraag 10 het tweede gesprek.
4. Open de docentomgeving en de rapportage. Controleer of vraag 3 en vraag 10 als afzonderlijke gesprekken zichtbaar zijn.
5. Open beide gesprekken als docent, bekijk het CV en het opgeslagen leerlingantwoord en stuur een reactie.
6. Open de leerlingomgeving opnieuw. Controleer dat reacties bij vraag 3 en vraag 10 tegelijk als twee aparte meldingen zichtbaar zijn. Open eerst vraag 3; de melding voor vraag 10 moet blijven staan. Open daarna vraag 10 en controleer dat beide reacties in het juiste gesprek staan en dat het CV niet zichtbaar is.

De demo bewaart fictieve gesprekken per vraag in de lokale browseropslag. Met **Wis demo en begin opnieuw** wordt alleen de mockopslag verwijderd.

## Wat deze preview wel en niet test

De vier BioScope-pagina's gebruiken in deze lokale preview een lokale Supabase-mock. De preview gebruikt geen live database, geen productieaccounts, geen Mailjet en geen externe AI. Daardoor worden er geen berichten, e-mails of kosten buiten de browser aangemaakt.

De preview test de vormgeving, de vraagkoppeling, het zwevende chatvenster, de meldingen bij geminimaliseerde chats, de plaatsing van het chaticoontje na contextwisselingen, de rapportagefilters en de gebruikersroute. De lokale browserproef simuleert live updates tussen twee open browserpagina's. De daadwerkelijke autorisatie, databasebeperkingen, privékanalen en tweerichtingsaflevering via Supabase Realtime worden aanvullend getest met de disposable lokale Supabase-stack in GitHub Actions. Dat is geen productieomgeving.

De lokale preview simuleert docent- en leerlingrollen in twee afzonderlijke browsertabs. De rol wordt per tab in sessieopslag bijgehouden; de gedeelde fictieve gesprekken staan in de lokale browseropslag. Daardoor kan een leerlingtab de docentrol van een gelijktijdig open rapportage- of gesprekstab niet overschrijven. De rapportage wordt tijdens de preview bijgewerkt na een nieuwe opslagactie. De Realtime-integratietest controleert daarnaast echte Broadcast-aflevering. Browser-pushmeldingen wanneer de website volledig gesloten is worden niet getest.

De live site, main, productie-Supabase en Mailjet-configuratie worden door deze preview niet aangepast.

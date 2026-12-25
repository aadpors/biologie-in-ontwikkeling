# BioScope lokale preview – leerling-docentgesprekken

## Starten op Windows

1. Download de ZIP van de featurebranch in pull request #180 en pak die volledig uit.
2. Open de map preview/practice-set-conversations.
3. Klik met rechts op Start-BioScope-Preview.ps1 en kies Uitvoeren met PowerShell. Bij een blokkade kun je vanuit PowerShell in die map het commando powershell -ExecutionPolicy Bypass -File .\Start-BioScope-Preview.ps1 uitvoeren.
4. De browser opent automatisch de lokale preview op http://127.0.0.1:8765/preview/practice-set-conversations/.
5. Laat het PowerShell-venster open zolang je test. Druk op Enter om de lokale server te stoppen.

Vereist: Python 3 en een moderne browser. Er worden geen packages geïnstalleerd.

## Inhoud van de oefenset

De demo gebruikt twee volledige contextgroepen uit HAVO 2021 tijdvak 1:

- **Pas op voor tekenbeten!** – vragen 1 tot en met 7.
- **Groenten telen op Mars** – vragen 8 tot en met 12.

De twaalf examenvragen, contextfragmenten en vraagafbeeldingen worden rechtstreeks uit exam-data/bioscope-examenoefenen.json geladen. De preview kopieert of vervangt deze examendata niet.

## Testscenario

1. Open de leerlingomgeving. Controleer of de eerste contextgroep zeven vragen bevat.
2. Open bij vraag 3 het zwevende chatvenster. Controleer of de pagina op dezelfde scrollpositie blijft en dat alleen berichten en het invoerveld zichtbaar zijn. Enter maakt een nieuwe regel; Ctrl+Enter verstuurt. Minimaliseer het venster, open het opnieuw en sluit het.
3. Navigeer naar de tweede contextgroep. Controleer of deze vijf vragen bevat en open bij vraag 10 het tweede gesprek.
4. Open de docentomgeving en de rapportage. Controleer of vraag 3 en vraag 10 als afzonderlijke gesprekken zichtbaar zijn.
5. Open beide gesprekken als docent, bekijk het CV en het opgeslagen leerlingantwoord en stuur een reactie.
6. Open beide vraaggesprekken opnieuw als leerling. Controleer dat de reacties in het juiste gesprek staan en dat het CV niet zichtbaar is.

De demo bewaart fictieve gesprekken per vraag in de lokale browseropslag. Met **Wis demo en begin opnieuw** wordt alleen de mockopslag verwijderd.

## Wat deze preview wel en niet test

De vier BioScope-pagina's gebruiken in deze lokale preview een lokale Supabase-mock. De preview gebruikt geen live database, geen productieaccounts, geen Mailjet en geen externe AI. Daardoor worden er geen berichten, e-mails of kosten buiten de browser aangemaakt.

De preview test de vormgeving, de vraagkoppeling, het zwevende chatvenster en de gebruikersroute. De lokale browserproef simuleert live updates tussen twee open browserpagina's. De daadwerkelijke autorisatie, databasebeperkingen, privékanalen en tweerichtingsaflevering via Supabase Realtime worden aanvullend getest met de disposable lokale Supabase-stack in GitHub Actions. Dat is geen productieomgeving.

De lokale preview simuleert docent- en leerlingrollen in twee open pagina's in dezelfde browser. De Realtime-integratietest controleert daarnaast echte Broadcast-aflevering. Browser-pushmeldingen wanneer de website volledig gesloten is worden niet getest.

De live site, main, productie-Supabase en Mailjet-configuratie worden door deze preview niet aangepast.

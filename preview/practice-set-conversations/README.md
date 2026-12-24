# BioScope lokale preview – leerling-docentgesprekken

## Starten op Windows

1. Download de ZIP van de featurebranch in pull request #180 en pak die volledig uit.
2. Open de map preview/practice-set-conversations.
3. Klik met rechts op Start-BioScope-Preview.ps1 en kies Uitvoeren met PowerShell. Bij een blokkade kun je vanuit PowerShell in die map het commando powershell -ExecutionPolicy Bypass -File .\Start-BioScope-Preview.ps1 uitvoeren.
4. De browser opent automatisch de lokale preview op http://127.0.0.1:8765/preview/practice-set-conversations/.
5. Laat het PowerShell-venster open tijdens het testen. Druk op Enter om de lokale server te stoppen.

Vereist: Python 3 en een moderne browser. Er worden geen packages geïnstalleerd.

## Testscenario

- Open de leerlingomgeving en stuur bij HAVO 2023 tijdvak 1, vraag 23 een bericht.
- Keer terug naar de startpagina, open de docentomgeving of voorbeeldrapportage en reageer.
- Keer terug naar de startpagina en open het gesprek als leerling om het antwoord te bekijken.
- Probeer in de docentomgeving ook een nieuwe oefenset te maken en de instelling Leerlingen mogen vragen stellen aan de docent aan/uit te zetten.

De demo bewaart de fictieve gespreksstatus in de lokale browseropslag. Met Wis demo en begin opnieuw wordt alleen die demo-opslag gewist.

## Wat deze preview wel en niet test

De vier BioScope-pagina's gebruiken in deze lokale preview een lokale Supabase-mock. De preview gebruikt geen live database, geen productieaccounts, geen Mailjet en geen externe AI. Daardoor worden er geen berichten, e-mails of kosten buiten de browser aangemaakt.

De preview test de vormgeving en de gebruikersroute. De daadwerkelijke autorisatie, databasebeperkingen en berichtopslag worden aanvullend getest met de disposable lokale Supabase-stack in GitHub Actions. Dat is geen productieomgeving.

De live site, main, productie-Supabase en Mailjet-configuratie worden door deze preview niet aangepast.

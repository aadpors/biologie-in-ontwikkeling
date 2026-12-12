# BioScope — lokale preview examenoefenen

Deze preview bevat de examenoefenmodule van de afzonderlijke reviewbranch. De live website en `main` worden hiermee niet gewijzigd.

## Starten op Windows 11

1. Pak de volledige ZIP uit in een eigen map.
2. Zorg dat Python 3 is geïnstalleerd.
3. Rechtsklik op `Start-BioScope-Examenoefenen.ps1` en kies **Uitvoeren met PowerShell**. Als Windows het script blokkeert, open PowerShell in deze map en voer `powershell -ExecutionPolicy Bypass -File .\Start-BioScope-Examenoefenen.ps1` uit.
4. De preview opent op http://127.0.0.1:8765/examenoefenen.html.
5. Laat het PowerShell-venster open tijdens het testen. Druk op Enter om de lokale server te stoppen.

De module laadt de vastgezette examendatabase en de bijbehorende bronafbeeldingen vanaf GitHub. Een internetverbinding is daarom nodig.

## Afbakening

Dit is een testpreview, geen definitieve release. Antwoorden en voortgang worden lokaal in de browser opgeslagen. Gebruik bij voorkeur een apart browserprofiel of wis na afloop de sitegegevens als je de bestaande lokale voortgang niet wilt vermengen met testantwoorden.

# Privé BiNaS 7-bron voor BioScope

## Doel en toegangsmodel

De BiNaS 7e editie is een interne bron voor BioScope. Het PDF-bestand wordt niet opgenomen in GitHub, GitHub Pages, de oefendataset, AI-bronbundels of een publieke website. Leerlingen krijgen geen bestandslink en geen toegang tot R2.

De beoogde toegang is:
- de eigenaar/beheerder van het Cloudflare-account kan het bestand via R2-beheer beheren;
- uitsluitend de productie-BioScope Worker krijgt programmatische toegang via de binding `BINAS_PRIVATE`;
- de evaluatie-Worker krijgt geen R2-binding;
- er wordt geen publiek R2-domein, r2.dev-URL of downloadendpoint geconfigureerd;
- er komt geen route waarmee een browser of leerling een object-key kan opgeven of het PDF-bestand kan downloaden.

Een R2-binding geeft de Worker toegang tot het bucketobject. Die toegang is niet hetzelfde als een directe verbinding met ChatGPT. ChatGPT heeft in deze sessie toegang tot het door de gebruiker geüploade bronbestand; de Cloudflare Worker kan het object na deployment via de binding lezen. Er is geen permanente rechtstreekse ChatGPT-verbinding met R2.

## Bronbestand

- Bestand: `BiNaS 7e editie.pdf`
- Omvang: 80.147.652 bytes
- SHA-256: `3cc3083cc4a8f6b11f55cba870b00947d771d3bd0a5e9f5a89e13b68b37bf5c3`
- ChatGPT Library: `/BioScope/Privébronnen/BiNaS 7e editie.pdf`
- R2-bucket: `bioscope-private-binas`
- R2-object key: `sources/binas-7e-editie.pdf`
- R2-jurisdictie: `eu`
- Worker-binding: `BINAS_PRIVATE`

De uploadprocedure controleert de exacte SHA-256 van het bronbestand vóór upload en leest het bestand na upload terug om de hash opnieuw te controleren. Een afwijkend bestand wordt geweigerd.

## Opslagbeveiliging

De bucket wordt aangemaakt met EU-jurisdictie. Cloudflare documenteert dat de EU-jurisdictie objecten in de Europese Unie opslaat; de jurisdictie kan na aanmaak niet worden gewijzigd. De bucket is standaard niet publiek. De setupprocedure schakelt daarnaast expliciet publieke toegang via het Cloudflare-`r2.dev`-adres uit. Er wordt geen custom domain toegevoegd.

De objectmetadata gebruikt:
- `Content-Type: application/pdf`
- `Content-Disposition: attachment`
- `Cache-Control: private, no-store`

De Worker ontvangt alleen een expliciete R2-binding in `wrangler.jsonc`. De evaluatieconfiguratie `wrangler.eval.jsonc` bevat deze binding bewust niet. De huidige Worker blijft uitgeschakeld (`AI_ENABLED: false)); de frontendflag blijft eveneens uitgeschakeld. De setupprocedure voert uitsluitend een dry-run uit en deployt de Worker niet.

## Eenmalige upload op Windows

Gebruik de lokale BioScope-repository en het originele PDF-bestand op de eigen computer.

1. Open PowerShell in de hoofdmap van de repository.
2. Meld Wrangler aan bij het juiste Cloudflare-account:
   ```powershell
   Set-Location .\cloudflare\ai-exam-coach
   npx wrangler login
   Set-Location ..\..
   ```
3. Voer de gecontroleerde upload uit:
   ```powershell
   .\scripts\setup-private-binas-r2.ps1 -PdfPath "C:\pad\naar\BiNaS 7e editie.pdf"
   ```

Het script:
1. controleert bestandstype, bestandsgrootte en de vastgelegde SHA-256;
2. maakt de bucket aan met EU-jurisdictie als die nog niet bestaat;
3. weigert verder te gaan als de EU-jurisdictie niet aantoonbaar is;
4. schakelt de publieke r2.dev-toegang uit;
5. uploadt het PDF-bestand met private/no-store metadata;
6. leest het R2-object terug en vergelijkt de volledige SHA-256;
7. valideert de productie-Workerconfiguratie met `wrangler deploy --dry-run`;
8. voert geen deployment uit en wijzigt `AI_ENABLED` niet.

Wrangler-authenticatie verloopt lokaal in de eigen browser/account. Deel geen Cloudflare API-token, R2-sleutel of andere geheime waarde in GitHub of in deze chat.

## BiNaS-gebruik in leerlingantwoorden

De afgesproken inhoudelijke grens is strikt:
- geen afbeeldingen, scans, screenshots of paginaweergaven van BiNaS delen;
- geen complete of gedeeltelijke tabelweergaven reconstrueren;
- uitsluitend schriftelijke hulp in eigen bewoordingen;
- waar onderbouwd verwijzen naar tabelnummer en pagina;
- uitleggen hoe relevante rijen, kolommen, eenheden en grootheden moeten worden gelezen;
- geen lange passages, tabelcellen of cijferreeksen overnemen;
- geen bewering doen dat de volledige PDF is geraadpleegd wanneer de benodigde broninformatie niet intern beschikbaar is.

De standaardeditie is de 7e editie totdat de 8e editie verschijnt.

## Nog niet uitgevoerd

Deze repositorywijziging configureert de binding en voegt een lokale uploadprocedure toe. De daadwerkelijke Cloudflare-bucket en upload kunnen pas worden aangemaakt vanuit een ingelogde Wrangler-sessie in het Cloudflare-account. Vanuit deze ChatGPT-sessie is geen Cloudflare-accountactie beschikbaar en er zijn geen Cloudflare-credentials aanwezig.

Na de upload is een afzonderlijke, gecontroleerde implementatiestap nodig om de Worker te deployen met de binding. Die stap blijft geblokkeerd totdat de bestaande AI-vrijgavevoorwaarden zijn vervuld. De opslag op R2 maakt de AI-coach niet actief.

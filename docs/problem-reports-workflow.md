# BioScope — verwerking van gebruikersmeldingen

## Doel

De tabel `public.bioscope_problem_reports` is de centrale inbox voor inhoudelijke en technische meldingen uit BioScope. De meldingen zijn bedoeld als input voor periodieke kwaliteits- en ontwikkelrondes.

## Vaste werkwijze bij een verbeterronde

1. Haal de meldingen op uit Supabase via de bestaande beheerverbinding. Selecteer minimaal `id`, `category`, `description`, `page_key`, `page_path`, `page_title`, `report_origin`, `question_id`, `exam_level`, `exam_year`, `exam_period`, `context_label`, `status`, `admin_note` en `created_at`.
2. Begin met meldingen met status `new` en `in_progress`. Groepeer examenvraagmeldingen op `question_id` en inhoudelijke/technische meldingen op categorie en pagina.
3. Behandel een melding als een te onderzoeken signaal, niet automatisch als bewijs van een fout. Controleer de oorspronkelijke vraag, de officiële correctievoorschriften, de actuele code of de betrokken pagina.
4. Maak pas een wijziging nadat de oorzaak is vastgesteld. Behoud examendata en handmatige correcties; meldingen mogen nooit zelfstandig inhoudelijke antwoorden overschrijven.
5. Registreer de uitkomst in `admin_note`. Zet de status op `resolved` wanneer de fout aantoonbaar is verholpen of de melding gemotiveerd is afgehandeld. Laat onopgeloste of onduidelijke meldingen open.

## Privacy en toegang

- Bezoekers kunnen alleen via de publieke Edge Function een melding indienen nadat de Turnstile-token server-side is goedgekeurd. De browser heeft geen rechtstreeks INSERT-recht op de meldingentabel.
- Alleen een permanente BioScope-admin met server-beheerde `app_metadata.role=admin` mag meldingen lezen en bijwerken.
- De meldingstabel slaat geen leerlingnaam, e-mailadres, account-ID, onversleuteld IP-adres, apparaat-ID, browser-user-agent, leerlingantwoord, chatbericht of URL-query/hash op. Voor de tijdelijke snelheidslimiet wordt apart een HMAC-hash van het door Cloudflare aangeleverde publieke IP-adres bewaard. De limiter reserveert vóór Siteverify een plaats voor iedere goed gevormde inzendpoging; ook een ongeldige of verlopen Turnstile-token telt dus mee, zodat ongeldige verzoeken de externe Siteverify-dienst niet onbegrensd kunnen aanroepen. Bij een gedeeld schoolnetwerk identificeert de hash in eerste instantie het uitgaande netwerkadres, niet een individuele leerling; of koppeling naar een persoon mogelijk is, hangt af van aanvullende netwerkregistraties en de concrete toegang daartoe. Een cronjob verwijdert IP-HMAC-records zodra ze ouder zijn dan 24 uur (bij tijdige cronuitvoering feitelijk circa 24 uur en 5 minuten; bij uitval of vertraging kan de werkelijke bewaartijd langer zijn) en een aparte tokenclaim-cronjob verwijdert tokenhashes zodra ze ouder zijn dan tien minuten (bij tijdige cronuitvoering feitelijk circa vijftien minuten; bij uitval of vertraging kan de werkelijke bewaartijd langer zijn); beide draaien elke vijf minuten nadat de migratie bewust op een omgeving is toegepast.
- Dit zegt niet dat de totale verwerking anoniem is: Supabase documenteert dat API Gateway-logs onder meer `cf-connecting-ip` en `user-agent` kunnen bevatten en dat Edge Function-invocationlogs onder meer `user-agent` kunnen bevatten. Controleer welke logbronnen de Functions-route vastleggen en welke bewaartermijn daarop geldt; de actuele Free-retentie voor API-/databaselogs is één dag. Zie het privacyreviewdocument voor de exacte afbakening.
- Bij oefensets wordt alleen het pad van de pagina opgeslagen; toegangscodes en andere queryparameters worden uitgesloten.
- De meldfunctie ondersteunt geen bestanden of screenshots. Vraag melders geen persoonsgegevens in het vrije tekstveld op te nemen.

## Belangrijke beperking

De tabel wordt bij een verbeterronde geraadpleegd; meldingen starten geen automatische of achtergrondmatige codewijzigingen. Iedere melding moet inhoudelijk worden beoordeeld voordat er iets wordt aangepast.

## Interpretatie van herhaalde meldingen

Het aantal meldingen bij een vraag telt inzendingen, niet unieke leerlingen. Omdat de melding bewust geen melder-ID opslaat, kan BioScope niet vaststellen of meldingen van verschillende personen afkomstig zijn. Gebruik herhaling daarom als prioriteitssignaal, niet als bewijs van onafhankelijke bevestiging. De beheerinbox laadt maximaal de 500 nieuwste meldingen; de herhaaltelling wordt binnen die selectie berekend en kan oudere meldingen dus missen. De badge in de beheerinbox noemt dit daarom expliciet een recente telling.

## Spam- en misbruikbeveiliging

Meldingen lopen niet rechtstreeks via de browser naar de databasetabel. De browser roept de publieke Edge Function `bioscope-submit-problem-report` aan. Die function:

- weigert Origins buiten de expliciete BioScope-hostnamen;
- gebruikt het door de Cloudflare-edge aangeleverde `CF-Connecting-IP` voor de limiter; caller-supplied `X-Forwarded-For` wordt niet vertrouwd;
- bewaart alleen een HMAC-SHA-256-hash van dat adres, nooit het ruwe IP-adres;
- reserveert vóór Siteverify een netwerkbrede rate-limitplaats; ook ongeldige of verlopen Turnstile-tokens tellen mee, zodat ongeldige verzoeken de externe Siteverify-dienst niet onbegrensd kunnen aanroepen;
- staat maximaal 40 goed gevormde inzendpogingen per 15 minuten en 200 per 24 uur per verbinding toe;
- eist daarna een geldige Cloudflare Turnstile-token en controleert server-side de Siteverify-uitkomst, hostname en action `problem_report`;
- claimt na een geslaagde Siteverify de SHA-256-hash van het token atomisch in een aparte private tabel. Ruwe tokens worden niet opgeslagen; tokenhashes worden na tien minuten verwijderd (uiterlijk circa vijftien minuten door de vijfminuten-cron).

De aparte limiettabel staat in het niet-blootgestelde schema `bioscope_private`. Alleen de service role mag de limiter gebruiken. Anonieme en aangemelde browserrollen hebben geen INSERT-recht op de meldingentabel en kunnen de limiter niet aanroepen.

## Vrijgavevoorwaarden

De Cloudflare Turnstile-widget `BioScope meldingen` is aangemaakt in modus `managed` voor `bioscope.edu.eu.org`, `aadpors.github.io`, `localhost` en `127.0.0.1`. De publieke sitekey staat op deze previewbranch in `assets/problem-reports-config.js`. De gebruiker bevestigt dat de bijbehorende geheime sleutel rechtstreeks als Supabase Function Secret `CLOUDFLARE_TURNSTILE_SECRET_KEY` is opgeslagen; deze verbinding kan de geheime waarde niet uitlezen of onafhankelijk verifiëren. Gebruik nooit de officiële testkeys in productie. De live BioScope-site gebruikt de widget nog niet.

Zolang de geheime sleutel in de omgeving waar de functie draait ontbreekt, weigert de Edge Function de inzending (fail closed). De testsecret en testmodus worden uitsluitend in de tijdelijke omgeving van de lokale CI-test geladen. De database-migraties en Edge Function in deze PR zijn alleen bronbestanden; ze zijn niet op productie toegepast of gedeployed. Er is dus nog geen echte gehoste Siteverify-aanroep met deze geheime sleutel uitgevoerd.

## Aanvullende vrijgavevoorwaarden

- Laat vóór publieke activering de voorsteltermijn van 180 dagen voor meldinginhoud en de dagelijkse uitvoeringsmarge (bij tijdige cronuitvoering feitelijk bijna 181 dagen; bij uitval of vertraging langer) goedkeuren of aanpassen. De automatische verwijdertaak staat in de conceptmigratie, maar draait pas nadat die migratie bewust op een omgeving is toegepast. IP-HMAC-attemptrecords worden elke vijf minuten verwijderd zodra ze ouder zijn dan 24 uur (bij tijdige cronuitvoering feitelijk circa 24 uur en 5 minuten; bij uitval of vertraging kan de werkelijke bewaartijd langer zijn); tokenclaimhashes worden elke vijf minuten verwijderd zodra ze ouder zijn dan tien minuten (bij tijdige cronuitvoering feitelijk circa vijftien minuten; bij uitval of vertraging kan de werkelijke bewaartijd langer zijn).
- Werk vóór activering de algemene privacyverklaring bij en laat deze goedkeuren. Er staat nu een conceptpagina privacyverklaring.html met placeholders en noindex; beschrijf daarin de gegevens in de melding, het doel, de beperkte beheerderstoegang, de goedgekeurde bewaartermijn, de tijdelijke HMAC-hash en de korte tokenclaimhash. De invoer waarschuwt gebruikers om geen persoonsgegevens te vermelden, maar kan dat niet technisch afdwingen.
- Controleer bij de eerste gehoste test dat `CF-Connecting-IP` niet door een aanroeper kan worden vervalst. De lokale CI draait zonder de publieke Supabase/Cloudflare-ingangslaag en bewijst die netwerk-eigenschap dus niet.
- Voer na het veilig configureren van de Supabase Function Secret een echte gehoste Turnstile-test uit: één verse token moet slagen en hergebruik van dezelfde token moet worden geweigerd. Die test is nog niet uitgevoerd.

## Privacyreview

Lees vóór vrijgave ook het [privacyreviewdocument](problem-reports-privacy-review.md). Daarin staan de gegevensinventaris, de externe gegevensstromen en de besluiten die door de privacyverantwoordelijke moeten worden bevestigd. Dit document is een concept en vervangt geen formele privacybeoordeling.

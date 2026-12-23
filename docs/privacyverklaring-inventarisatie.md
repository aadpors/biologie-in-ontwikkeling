# BioScope — privacy-inventarisatie (intern werkdocument)

**Status:** interne inventarisatie, niet publiceren als privacyverklaring  
**Bijgewerkt:** 23 december 2026  
**Scope:** BioScope op GitHub Pages en het gekoppelde Supabase-project `biologie-in-ontwikkeling` (`eu-north-1`).

Dit document legt vast welke gegevens de huidige implementatie verwerkt. Het is de feitelijke basis voor een latere, openbare privacyverklaring. Het is nadrukkelijk nog geen juridisch afgeronde verklaring.

## 1. Websitebezoekers en browseropslag

### Lokale opslag

De huidige bibliotheek gebruikt browseropslag voor:
- de gekozen doelgroep: Havo, Vwo of Beide (`bioAudience`);
- de laatst gebruikte bibliotheekpagina en filter-/zoekinstellingen (`bioUiPreferencesV1`).

De docentomgeving bewaart een lokale herstelkopie van een oefensetbewerking. Deze bevat onder meer de docent-ID, het set-ID, titel, instructie, instellingen, geselecteerde vraag-ID's en het tijdstip van opslaan. Er staan geen leerlingantwoorden in deze herstelkopie.

De leerlingomgeving gebruikt lokale opslag voor:
- de persistente Supabase-aanmeldsessie (storage key `bioscope-learner-auth`);
- tijdelijke/offline antwoorden, zelfbeoordelingen en de status of het antwoordmodel is geopend;
- nog niet gesynchroniseerde voortgang en eerste pogingen;
- een tijdelijke gastkopie van antwoorden, scores en geopende antwoordmodellen.

De leerlingomgeving gebruikt daarnaast `sessionStorage` voor enkele sessiegebonden waarden, waaronder de zoomstand van een contextfragment en de bevestiging dat de leerling de toelichting bij de AI-hulp heeft gelezen. Die laatste bevestiging is een sessiegebonden UI-keuze, geen AVG-toestemming voor een actieve AI-verwerking.

De Supabase-client van de docentomgeving gebruikt `persistSession: true`, `autoRefreshToken: true` en `detectSessionInUrl: true`. De Supabase-client bewaart de aanmeldsessie in `localStorage`; dit is geen cookie. De leerlingomgeving gebruikt eveneens persistente opslag, met een eigen storage key.

### Online aanwezigheid

De bibliotheek toont een actuele online teller via Supabase Realtime Presence. De browser maakt daarvoor een willekeurige tijdelijke presence-ID en stuurt een tijdstip mee. De functie toont alleen het actuele aantal aanwezige browsers; de eigen implementatie koppelt deze presence-ID niet aan een naam of e-mailadres en schrijft de aanwezigheid niet naar de eigen gebruiksstatistiekentabel.

### Gebruiksstatistieken

De tabel `public.site_usage_events` bevat uitsluitend:
- eventtype (paginaweergave en enkele algemene interacties);
- paginacategorie (startpagina, leerlingomgeving of bibliotheek);
- tijdstip.

De eigen tabel bevat geen account-ID, sessie-ID, IP-adres, cookie-ID of apparaat-ID. Bezoekers kunnen de toegestane events aanleveren; alleen een permanente beheerder kan de records uitlezen. De database bevatte bij deze inventarisatie ongeveer drieduizend events. Er is nog geen vastgelegde, periodieke bewaartermijn of opschoontaak aangetroffen.

## 2. Docenten en beheerders

### Auth en accountgegevens

De docentlogin gebruikt Supabase Auth met e-mailadres en een eenmalige magic link. De bestaande loginpagina's gebruiken op dit moment nog `shouldCreateUser: false`; de openbare registratie-interface is nog niet gebouwd. Op 23 december 2026 is wel een server-side database-trigger toegevoegd: nieuwe permanente e-mailaccounts krijgen automatisch `app_metadata.role = teacher`. Anonieme accounts, leerlingaccounts met `app_metadata.bioscope_account_type = learner` en het synthetische domein `learners.bioscope.invalid` worden uitgesloten. Bestaande `admin`- en `teacher`-rollen worden behouden. De rol kan niet door browsercode worden ingesteld. Een nieuwe account kan pas inloggen nadat de e-mailbevestiging via de magic link is voltooid.

De relevante gegevens zijn:
- e-mailadres in Supabase Auth;
- interne Auth-gebruikers-ID;
- serverbeheerde rol;
- sessie- en authenticatiegegevens die nodig zijn om ingelogd te blijven.

De bestaande docentpagina's gebruiken persistente Supabase-sessies in browseropslag. De beheeromgeving controleert afzonderlijk de rol `admin`.

### Stemmen op publicaties

De tabel `public.publication_feedback` bewaart:
- gebruikers-ID;
- publicatie-ID;
- doelgroep (Havo, Vwo of Beide);
- stem (Interessant of Niet interessant);
- aanmaak- en wijzigdatum.

De huidige bibliotheek maakt hiervoor anonieme Supabase Auth-sessies aan. De bestaande RLS-policies laten alleen anonieme accounts hun eigen stem lezen, invoegen, wijzigen en verwijderen. Gezamenlijke totalen worden via een databasefunctie getoond.

Voor de nieuwe docentomgeving moet dit worden omgezet naar stemmen die aan een geverifieerd docentaccount zijn gekoppeld. De bestaande anonieme stemmen kunnen niet betrouwbaar aan latere docentaccounts worden gekoppeld. Ze mogen niet stilzwijgend worden verwijderd; de behandeling van oude stemmen moet bij de migratie expliciet worden gekozen.

### Oefensets en rapportage

Een docent kan oefensets opslaan en delen. De database bewaart:
- eigenaar-ID;
- titel en instructie;
- gekozen vraag-ID's en volgorde;
- instellingen;
- status (concept/gedeeld/gearchiveerd);
- toegangscode voor een gedeelde set;
- aanmaak-, wijzig- en publicatietijd.

Een gedeelde set is via de toegangscode beschikbaar aan leerlingen die de link gebruiken. Docenten kunnen voor hun eigen sets een rapportage bekijken. Eigenaarschap wordt ook in databasefuncties en RLS gecontroleerd; het is niet uitsluitend een controle in de browser.

## 3. Leerlingen

### Leerlingaccount

Leerlingen kunnen zelf een account aanmaken met een pincode. De server genereert een willekeurige leerlingcode. Voor Supabase Auth wordt een technisch e-mailadres in het domein `learners.bioscope.invalid` opgebouwd uit die code. Er wordt voor deze accountaanmaak geen echt e-mailadres, naam of school gevraagd.

De leerling gebruikt de leerlingcode en pincode om op een ander apparaat opnieuw in te loggen. De Auth-sessie wordt lokaal in de browser bewaard. Een leerling kan het eigen profiel via de leerlingomgeving verwijderen; de verwijderfunctie verwijdert het Auth-account en de gekoppelde gegevens.

### Antwoorden, voortgang en scores

De volgende gegevens kunnen online aan het leerlingaccount worden gekoppeld:
- antwoorden op oefenvragen;
- zelfbeoordelingen;
- of het antwoordmodel is geopend;
- datum/tijd van de laatste wijziging;
- eerste beoordeelde poging per vraag, met behaalde en maximaal haalbare punten en datum/tijd.

Bij een gedeelde oefenset bewaart BioScope daarnaast:
- dat een leerling aan die set is begonnen en de laatste activiteit;
- antwoorden en voortgang per vraag;
- zelfbeoordelingen en of het antwoordmodel is geopend;
- de eerste poging, het gegeven antwoord, behaalde punten en maximaal haalbare punten;
- een indicatie of AI-hulp vóór de eerste beoordeelde poging is gebruikt.

De rapportage toont de docent de voortgang van leerlingen in diens eigen gedeelde set, met een leerlingcode in plaats van een naam of e-mailadres. Het leerlingaccount zelf is via de interne Auth-ID gekoppeld aan de voortgang. De docent krijgt geen toegang tot leerlinggegevens buiten de eigen set via de rapportagefunctie.

Antwoorden en scores kunnen ook tijdelijk lokaal worden bewaard om offline verder te kunnen werken of synchronisatie na verbindingsverlies te herstellen.

### Misbruikbeperking

De leerlingaccount-Edge Functions lezen het bron-IP uit de platformheader om misbruik van accountaanmaak en inloggen te beperken. De eigen database bewaart geen onversleuteld bron-IP voor deze limieten, maar een HMAC-SHA-256-hash:
- accountaanmaaklimiet per gehashte IP: maximaal 24 uur aan pogingen;
- mislukte loginlimiet per combinatie van IP en leerlingcode: maximaal 15 minuten aan pogingen.

Oude records worden bij een volgende relevante aanvraag opgeschoond. Er is geen afzonderlijke periodieke opschoontaak aangetroffen. Deze hashes zijn pseudonieme beveiligingsgegevens en moeten in de privacyverklaring worden meegenomen.

## 4. AI-functies en externe links

De database bevat tabellen om uitsluitend metadata over succesvol AI-gebruik vast te leggen: leerling-ID, vraag-ID, eerste/laatste succesvolle tijdstip en aantal succesvolle antwoorden. De tabellen zijn bedoeld om aan te geven of AI vóór of na de eerste beoordeelde poging is gebruikt. Zij slaan geen prompts, chatgeschiedenis of leerlingantwoorden op.

**Stand van 23 december 2026:** de BioScope AI-Worker voor leerlinghulp is nog niet uitgerold en de AI-gebruiksmetadatatabel bevatte geen records. Deze toekomstige verwerking mag pas als actieve verwerking worden beschreven nadat de AI-dienst en de betrokken verwerkers, gegevensdoorgifte en bewaartermijnen zijn vastgesteld.

De bibliotheek bevat een link die ChatGPT opent met een vooraf ingevulde vraag op basis van openbare publicatiegegevens (titel, bronlink, samenvatting en inhoudelijke aansluiting). De gebruiker verlaat daarbij BioScope. Een eigen BioScope-account of leerlingantwoord wordt door de huidige link niet in die vooraf ingevulde tekst opgenomen. De verwerking bij ChatGPT valt onder de voorwaarden en privacyverklaring van die externe dienst.

## 5. Beheerfunctie en exameninvoer

De afgeschermde beheerfunctie gebruikt een afzonderlijk beheerdersaccount. De historische Supabase-invoerfunctie voor examenbestanden kan metadata opslaan zoals bestandsnaam, bestandsgrootte, MIME-type, opslagpad, status, voortgang, gedetecteerde metadata en technische gebeurtenis-/foutmeldingen. De opslagbucket is privé en de invoerfunctie is beperkt tot permanente beheerders.

Deze gegevens zijn niet nodig voor de normale docent- of leerlingomgeving, maar horen in de volledige privacy-inventarisatie van BioScope te blijven staan zolang de functie, tabellen of bestanden bestaan.

## 6. Ontvangers en technische dienstverleners

- **Supabase:** Auth, PostgreSQL-database, Realtime en Edge Functions. Het Supabase-project is ingericht in regio `eu-north-1`. Dit bevestigt de gekozen projectregio, maar is op zichzelf geen volledige beoordeling van alle support-, logging- en subverwerkersstromen.
- **GitHub Pages / GitHub:** hosting van de statische website en GitHub Actions voor bouw- en publicatieprocessen.
- **Externe websites:** wetenschappelijke uitgevers, DOI-resolvers, Examenblad, SLO en andere links die bezoekers zelf openen.
- **ChatGPT:** alleen wanneer een bezoeker de externe link opent; de vooraf ingevulde tekst is gebaseerd op openbare publicatiegegevens.

Voor publicatie van de privacyverklaring moeten de actuele verwerkersvoorwaarden, subverwerkers, internationale doorgiften en toepasselijke waarborgen van GitHub en Supabase worden gecontroleerd. Noem geen AI-aanbieder als actieve verwerker zolang de BioScope AI-Worker niet is geactiveerd.

## 7. Juridische en organisatorische gegevens die nog ontbreken

De volgende onderdelen moeten worden ingevuld of vastgesteld voordat een openbare privacyverklaring compleet is:

1. **Verwerkingsverantwoordelijke:** is BioScope een zelfstandig initiatief van de beheerder, een dienst van Calvijn College Goes, of wordt het onder een andere rechtspersoon aangeboden? De partij die doel en middelen bepaalt moet worden genoemd.
2. **Contactgegevens:** naam/rechtspersoon, postadres en een functioneel privacycontactadres. Vaststellen of een Functionaris Gegevensbescherming van toepassing is.
3. **Rechtsgronden per verwerking:** onder meer docentaccounts, leerlingaccounts, antwoorden/scores, publicatiestemmen, beveiligingslogs en gebruiksstatistieken. Dit kan niet betrouwbaar worden ingevuld zonder de verantwoordelijke en de onderwijscontext vast te stellen.
4. **Bewaartermijnen:** accounts, stemmen, oefensets, leerlingvoortgang, gebruiksstatistieken, exameninvoer en beveiligingslogs. Alleen noemen wat technisch en organisatorisch ook wordt uitgevoerd.
5. **Accountregistratie:** de eigenaar heeft besloten dat iedere nieuwe permanente e-mailregistratie automatisch docenttoegang krijgt. De roltoekenning is server-side geïmplementeerd, maar de frontendregistratie ontbreekt nog. De rol blijft altijd server-/beheerbeheerd.
6. **Oude stemmen:** kiezen hoe de bestaande anonieme stemmen na de omzetting worden behouden en getoond.
7. **Rechten en verzoeken:** proces en contactpunt voor inzage, correctie, verwijdering, bezwaar, beperking en dataportabiliteit; het leerlingprofiel heeft al een selfservice-verwijderfunctie, maar de docentomgeving nog niet.
8. **Leerlingen en minderjarigen:** de informatie moet begrijpelijk zijn voor leerlingen. De verantwoordelijke moet bepalen welke informatie/maatregelen nodig zijn voor de concrete onderwijscontext en leeftijdsgroep.
9. **Verwerkersafspraken:** controleren en documenteren van de afspraken en eventuele doorgiften met GitHub en Supabase.
10. **AI-toekomst:** vóór activering de AI-aanbieder, gegevensstromen, bewaartermijnen, beveiliging en informatie aan leerlingen vaststellen.

## 8. Juridische referenties

- AVG, in het bijzonder artikelen 5, 6, 12, 13, 15–22, 28 en 30: https://eur-lex.europa.eu/eli/reg/2016/679/oj
- Autoriteit Persoonsgegevens — recht op informatie: https://autoriteitpersoonsgegevens.nl/nl/zelf-doen/gebruik-uw-privacyrechten/recht-op-informatie
- Autoriteit Persoonsgegevens — verantwoordingsplicht en privacyverklaring: https://autoriteitpersoonsgegevens.nl/themas/basis-avg/avg-algemeen/verantwoordingsplicht
- ACM — cookies en vergelijkbare technieken: https://www.acm.nl/nl/verkoop-aan-consumenten/reclame-en-verleiden/online-beinvloeden/cookies-plaatsen

De privacyverklaring moet concreet beschrijven wat BioScope feitelijk doet. Het enkele opnemen van juridische standaardteksten is niet voldoende.


## Aanvulling — centrale docentlandingspagina (23 december 2026)

Op de feature-branch `feature/docentomgeving-auth-privacy` is een centrale docentlandingspagina gebouwd. De registratie en login gebruiken dezelfde Supabase Auth-client, projectconfiguratie en persistente sessieopslag als de bestaande docentomgeving. Een nieuwe accountaanmaak wordt via de magic-linkflow gestart; de registratie wordt pas voltooid wanneer de gebruiker de ontvangen e-mail bevestigt. De server kent dan de docentrol toe via de trigger uit de migratie `20261223202448_auto_assign_teacher_role`.

De sessie wordt door Supabase JS in de browseropslag bewaard (`localStorage`), niet in een cookie. De sessie bevat tokens die nodig zijn om de docent op hetzelfde browserprofiel ingelogd te houden en automatisch te vernieuwen. De nieuwe pagina controleert de sessie vervolgens met Supabase Auth (`getUser`) en vertrouwt de serverbeheerde `app_metadata.role`, niet zelf ingevoerde browsergegevens.

**Implementatiestatus:** de code staat op een niet-gemergede feature-branch en is nog niet op de publieke website actief. De Supabase-e-mailtemplates, URL-allowlist en overige docentpagina's zijn nog niet aangepast. Deze aanvulling beschrijft dus de beoogde branchimplementatie, niet een al live verwerkingsproces.


## Aanvulling — centrale docenttoegang en accountgebonden publicatiestemmen (23 december 2026)

Deze paragraaf beschrijft de implementatie op de nog niet gemergede feature-branch `feature/docentomgeving-auth-privacy`. De voorgaande inventarisatie beschrijft waar nodig de bestaande productie-implementatie van vóór vrijgave van deze branch. De onderstaande wijzigingen zijn dus nog niet actief op de publieke website of in de productie-Supabase.

### Centrale docenttoegang
- De docentlandingspagina `docentomgeving.html` biedt inloggen en accountaanmaak met een eenmalige magic link. Een wachtwoord wordt niet gevraagd.
- De aanmeldsessie wordt door Supabase JS in `localStorage` bewaard en automatisch vernieuwd. De sessie is browser-/apparaatgebonden; op een nieuw apparaat vraagt de docent opnieuw een link aan met hetzelfde account-e-mailadres.
- Een sessie wordt met Supabase Auth `getUser()` gecontroleerd. De docentrol wordt uitsluitend gelezen uit serverbeheerde `app_metadata.role`.
- De docentbouwer en oefensetrapportage gebruiken de centrale aanmeldroute. De eigen loginformulieren op die twee pagina's zijn op de branch verwijderd. Rapportage en oefensetdata blijven daarnaast door bestaande database-RLS en SECURITY DEFINER-RPC's op rol en eigenaarschap gecontroleerd.
- De bibliotheekinhoud blijft openbaar; het lezen van publicaties vereist geen account.

### Publicatiestemmen na de voorgenomen omschakeling
- De bibliotheek maakt niet langer een anoniem Auth-account aan wanneer een bezoeker de pagina opent.
- Alleen een geverifieerd, niet-anoniem account met de serverbeheerde rol `teacher` of `admin` kan een publicatiestem toevoegen, lezen, wijzigen of intrekken.
- De stem wordt opgeslagen met de Auth-gebruikers-ID, publicatie-ID, doelgroep en keuze. De stem is daarmee aan het docentaccount gekoppeld en kan op andere apparaten met hetzelfde account worden opgehaald.
- Leerlingaccounts, anonieme bezoekers en niet-geautoriseerde accounts krijgen geen toegang tot individuele stemrijen.
- De openbare bibliotheek ontvangt uitsluitend aggregate totals per publicatie en doelgroep. De RPC geeft geen Auth-ID, e-mailadres of individuele stem terug.
- Bij de read-only controle van de productiegegevens vóór de migratie waren er vijf bestaande stemmen en alle vijf hoorden bij anonieme Auth-sessies. De nieuwe branchmigratie verwijdert die rijen niet en koppelt ze niet aan willekeurige docentaccounts. Ze blijven uitsluitend als historische bijdragen in de aggregate totals meetellen.

### Databasewijziging en status
- Nieuw op de branch: `supabase/migrations/20261223213000_publication_feedback_teacher_votes.sql`.
- De migratie vervangt de anonymous-only RLS-policies door eigen-stem policies voor niet-anonieme docent-/beheeraccounts.
- De private aggregate-helper telt alle bestaande en nieuwe stemmen op, maar levert uitsluitend totalen. De publieke RPC-wrapper blijft SECURITY INVOKER.
- De migratie is niet op productie toegepast. Totdat de branch afzonderlijk is beoordeeld, gemerged en uitgerold, blijft productie de oude stemarchitectuur gebruiken.
- Er zijn tijdens deze implementatiestap geen productieaccounts, sessies, stemmen, oefensets of leerlinggegevens gewijzigd. Er zijn geen echte testaccounts in productie aangemaakt.

### Testaanpak
- De browserproef gebruikt gemockte Auth-sessies om openbare bibliotheektoegang, geweigerde bezoekersstemmen en accountgekoppelde docentstemmen te testen.
- De oefensetbrowserproef test de centrale aanmeldredirects en het behoud van de gevraagde bestemming voor bouwer en rapportage. Een leerlingaccount mag de docentbouwer niet openen.
- Een afzonderlijke lokale Supabase-e2e-test dekt docentroltoekenning, leerlinguitsluiting, eigen-stem-RLS, openbare aggregate totals en het blokkeren van individuele stemrijen af. Deze test gebruikt een geïsoleerde lokale testdatabase en ruimt de tijdelijke testaccounts op.


### Overgang vanaf oude anonieme bibliotheeksessies
De oude bibliotheekversie gebruikte een anonieme Supabase Auth-sessie in de standaard browseropslag. De branchimplementatie beëindigt zo'n bestaande anonieme sessie automatisch wanneer de bibliotheek of centrale docentpagina wordt geopend. Er wordt geen Auth-account verwijderd en er worden geen historische stemrijen aangepast. De vijf bestaande anonieme stemmen blijven als historische records bewaard en tellen mee in de aggregate totals. Een bestaand permanent leerlingaccount wordt niet automatisch uitgelogd of als docent behandeld.

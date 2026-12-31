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

- Publieke bezoekers mogen uitsluitend een nieuwe melding invoegen.
- Alleen een permanente BioScope-admin met server-beheerde `app_metadata.role=admin` mag meldingen lezen en bijwerken.
- De database slaat geen leerlingnaam, e-mailadres, account-ID, IP-adres, apparaat-ID, browser-user-agent, leerlingantwoord, chatbericht of URL-query/hash op.
- Bij oefensets wordt alleen het pad van de pagina opgeslagen; toegangscodes en andere queryparameters worden uitgesloten.
- De meldfunctie ondersteunt geen bestanden of screenshots. Vraag melders geen persoonsgegevens in het vrije tekstveld op te nemen.

## Belangrijke beperking

De tabel wordt bij een verbeterronde geraadpleegd; meldingen starten geen automatische of achtergrondmatige codewijzigingen. Iedere melding moet inhoudelijk worden beoordeeld voordat er iets wordt aangepast.

## Interpretatie van herhaalde meldingen

Het aantal meldingen bij een vraag telt inzendingen, niet unieke leerlingen. Omdat de melding bewust geen melder-ID opslaat, kan BioScope niet vaststellen of meldingen van verschillende personen afkomstig zijn. Gebruik herhaling daarom als prioriteitssignaal, niet als bewijs van onafhankelijke bevestiging.

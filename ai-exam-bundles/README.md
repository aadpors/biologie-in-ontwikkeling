# AI-examenbundels voor BioScope

Deze map bevat de door BioScope samengestelde bronbundels voor de AI-begeleider. De Examenverwerker wordt hiervoor niet aangepast.

## Publicatieproces

1. De bestaande, definitief gepubliceerde examendataset wordt als bron gebruikt.
2. `scripts/build-ai-exam-bundles.mjs` koppelt per vraag alle contextfragmenten die die vraag daadwerkelijk bevatten, het vraagfragment en het officiële CV-fragment.
3. Het script maakt per bundel een SHA-256-fingerprint over vraag, rubricering, context en afbeeldingsbestanden.
4. Alleen een record in `reviewed-question-ids.json` met dezelfde fingerprint maakt een bundel beschikbaar. Verandert de inhoud, dan vervalt de goedkeuring vanzelf.
5. Cloudflare Workers AI mag alleen bundels gebruiken die in `manifest.json` als `available: true` staan en zelf `review.status: approved` hebben.

De definitieve reviewlijst is de verantwoordelijkheid van BioScope. De AI kan kandidaatbundels en voorlopige observaties voorbereiden, maar mag nooit zelf een bronbundel definitief goedkeuren. Een voorlopige AI-observatie is alleen een aandachtspunt en geldt niet als inhoudelijke goedkeuring. De BioScope-docent controleert zelfstandig de oorspronkelijke opgave, alle toepasselijke contextfragmenten, het officiële correctievoorschrift en eventuele aanvulling. Pas daarna vult de docent zelf de actuele `sourceFingerprint`, `reviewedBy` en `reviewedAt` in. Een ontbrekende of verouderde fingerprint, of een ontbrekend reviewveld, houdt de bundel `pending`; de Worker en leerlingen krijgen die bron dan niet aangeboden.

## Privacy

De bestanden bevatten examenvraag- en correctievoorschriftinformatie. Ze bevatten geen leerlingnamen, leerlingantwoorden, profielen of gesprekshistorie.


## Afbeeldingsbudget

Een kandidaatbundel is alleen volledig als elke afbeelding maximaal 1 MB is en alle afbeeldingen samen maximaal 1 MB innemen. De Worker controleert dezelfde grenzen én vergelijkt de opgegeven bestandsgrootte met de werkelijk opgehaalde bytes. Grotere bundels worden niet beschikbaar gemaakt voor AI-hulp. Dit houdt de beeldverwerking binnen de CPU-marge van het gratis Cloudflare Workers-plan.

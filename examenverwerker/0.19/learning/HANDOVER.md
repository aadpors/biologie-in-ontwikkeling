# HANDOVER — Examenverwerker (0.19.38 → doelrelease 1.0)

> **Actuele status 22 december 2026 — vervangt de historische branchinstructies hieronder.** Examenverwerker 1.0.1 gebruikt `main` voor zowel programma-updates als gegevenssynchronisatie. De gesynchroniseerde gegevens staan onder `examenverwerker/0.19/synced-data/`; de volledige bronbranch-snapshot is overgezet. De oude operationele branch `bouw/examenverwerker-0.19-voorzichtig` is niet langer de schrijfbestemming. De historische head `af572c753057da60c3102a87dc7cceb444f14e02` blijft via `archief/examenverwerker-sync-2026-12-21` bereikbaar voor bestaande bronlinks.
>
> De instructies verderop die adviseren om niet op `main` te werken of gegevens uitsluitend naar de oude branch te synchroniseren, zijn vervallen. Gebruik voor nieuwe synchronisaties en actuele broncontrole `main`. Bestaande lokale installaties worden door Examenverwerker 1.0.1 automatisch naar deze bestemming gemigreerd; tokens blijven in Windows Credential Manager en de lokale SQLite-database blijft lokaal.

## Actuele bronstand na synchronisatiemigratie

- Synchronisatiebranch: `main`.
- Datapad: `examenverwerker/0.19/synced-data/`.
- Snapshot overgezet uit oude branch-head: `af572c753057da60c3102a87dc7cceb444f14e02`.
- Actueel manifest: `examenverwerker/0.19/synced-data/sync-manifest.json`; 8.084 manifestbestanden.
- Gecomprimeerde SQLite-back-up: `examenverwerker/0.19/synced-data/database-snapshot.sqlite3.gz`; controleer de SHA-256 in het manifest vóór herstel.
- Deze historische handover hieronder beschrijft de analyse- en leerdataset per 9–10 december 2026. De aantallen daarin zijn geen actuele branch- of workflowstatus; raadpleeg voor actuele aantallen de manifest- en leerdatasetbestanden.

---

> **Lees dit bestand aan het begin van iedere ontwikkelsessie.** Dit is het centrale overdrachtspunt voor de exameninventaris, brondata, programmastatus en het release-/opschoningstraject. **§31 bevat de gecontroleerde basisinventaris per 9 december 2026; §32 bevat de aanvullende audits en actuele vervolgstatus per 10 december 2026 (laatste aanvulling: §32.24).** Oudere paragrafen zijn historisch werklog; neem daaruit geen aantallen of statussen over wanneer een latere paragraaf ze heeft bijgewerkt.

## 1. Actieve repository, branch en synchronisatie

- Repository: aadpors/biologie-in-ontwikkeling
- Werkbranch: bouw/examenverwerker-0.19-voorzichtig
- Actuele programmaversie op de branch: **Examenverwerker 0.19.38**. De volledige Linux- en Windows-CI is geslaagd in run #3044 (run-ID `48005712616`); 0.19.38 is daarmee de huidige gevalideerde basis voor de definitieve 1.0-release. De 1.0-release zelf is nog niet aangemaakt.
- Versiecommit 0.19.34: `6023189c33a1ffb3113f6dcb5f7d8e4a4438f19e`, 6 december 2026 21:49:28 UTC.
- 0.19.35-codecommit: `5ca37983ceaf26dd8100b85e246c4e0a449e2b8c`; definitieve contracttestcommit: `f16f3dbc042d5dbb9dbb6144f3fbb31e177d8cab`.
- Herstel van de Windows-versiecontrole: 81814823076e28eacc429d0396cdd9ff073b751f; correctie van de versiecontracttest: 2b63bf4c7f72e6adcfdf04d51bfffbec00fcda20.
- De eerste stap-3-paginagrenscorrectie (f7b3ceee03e2598de66342b55583390b333c46c9) is tijdens diagnose aangescherpt. De definitieve overlapcorrectie staat in commit 0f42a941a1a7f2b867e06bc9caa58298f108a337; vier gerichte regressietests staan in commit 9fcd8205f8112f5bf00a2645fdcbd5033f3cc952; de productie-equivalente diagnose staat in commit f9d45f0fff66b8a2f3dfa19a81fca305f498b154.
- Inhoudelijke code- en databasiscontrole op 9 december 2026 uitgevoerd op branch-head `2e0f07d6f035a25103dcaba2c8186da2c8e08ef5`; deze handover is daarna vastgelegd in commit `5d97a346394848f0079e6dd48cc83abf8022c629` (actuele branch-head).
- Actueel manifest op die branch-head: blob SHA `9e8605f23d9a7695b87469f627eada61f5aef3e4`, **4.772 bestanden**. Dit vervangt de oudere momentopname van 4.481 bestanden hieronder in het historische werklog.
- Actuele leerdata-export: blob SHA `86f01fa55a15afcf2be469359794d9efa4c75244`; 16 gepubliceerde examens en 230 historische feedbackrecords.
- SQLite-snapshot: `synced-data/database-snapshot.sqlite3.gz`; gecomprimeerde SHA-256 `1e1b7110977bd6284f88a3faed144ecf4cd5025b6fb669e1c276506ee7c250d9`; ongecomprimeerde database-SHA-256 `175d3b94ec50b968750e63c09d176c6641cc11cb6c2d66cf16885d70845bf46e`.
- Laatste volledig beschreven handmatige analysepakket in de bestaande overdracht: `analysis-20261207T215437496422Z.json` uit §30; de inhoudelijke bevindingen en de actuele leerdata staan in §5 en §31.
- PR #44 blijft open en draft; er is niets naar main samengevoegd of uitgerold. PR #48 (nieuwe examenoefenmodule) blijft eveneens open en draft, met expliciete pauzestatus totdat de nieuwe databank 2023–2026 correct wordt aangesloten.

Werk voor deze taak niet stilzwijgend op main of een oude synchronisatiebranch. De synchronisatiecode stelt bouw/examenverwerker-0.19-voorzichtig expliciet in als standaardbestemming en hoort niet terug te vallen op main als die branch ontbreekt.

## 2. De actuele stand — 16 gepubliceerde en volledig verwerkte examens

De nieuwste bevestigde leerdata-export bevat **16 beoordeelde examens**. Alle 16 zijn volledig verwerkt en gepubliceerd. De eerdere vermelding dat HAVO 2023 tijdvak 2 nog gedeeltelijk verwerkt zou zijn, is onjuist en wordt hieronder gecorrigeerd.

| Onderdeel | Aantal | Betekenis |
|---|---:|---|
| Examenrecords in de leerdataset | **16** | Alle 16 records hebben inhoudelijke workflowdata |
| Volledig verwerkte examens | **16** | Alle vereiste workflowstappen hebben status complete |
| Gepubliceerde examens | **16** | publicatie.status = complete en evidence.published = true |
| Reviewed/training eligible | **16** | Alle 16 examens zijn inhoudelijk beoordeeld en geschikt voor training |
| Gedeeltelijk verwerkt | **0** | Geen onvolledig examen in de bevestigde export |
| Holdout/source-only buiten de export | **12** | Afzonderlijke bronexamens in de analysepopulatie; geen gepubliceerde trainingsrecords |
| Historische feedbackrecords | **230** | Inclusief eerdere revisies; geen aantal onafhankelijke voorbeelden |

De meest recente analyse-export bestrijkt **28 examens in totaal**: 16 reviewed/training eligible en 12 holdout-kandidaten. Dat is een ruimere analysepopulatie dan de 16 gepubliceerde examens in de leerdataset. De 12 holdout-kandidaten mogen dus niet worden verward met ontbrekende publicaties of gedeeltelijk verwerkte examens.

### 2.1 De 16 volledig verwerkte en gepubliceerde examens

Volledig verwerkt betekent dat de metadata en alle 15 inhoudelijke workflowstappen de status complete hebben. De publicatiestap bevat bovendien expliciet published = true.

| Examen | exam_key |
|---|---|
| HAVO 2023 tijdvak 1 | 02bc2c7b77e88f1a4a02 |
| **HAVO 2023 tijdvak 2** | **7460367b61ceebaac46b** |
| HAVO 2024 tijdvak 1 | 0f7289667395649db252 |
| HAVO 2024 tijdvak 2 | fbb8b2b8145b9e89f6a4 |
| HAVO 2025 tijdvak 1 | a48e776ab50b1fb414a3 |
| HAVO 2025 tijdvak 2 | 6c725b2b6305bb4deb8d |
| HAVO 2026 tijdvak 1 — met aanvulling CV | b2fdee7aa9f3e3a51f34 |
| HAVO 2026 tijdvak 2 | 6ff10e6da5b33b42cac2 |
| VWO 2023 tijdvak 1 | 17d02f9047462a871354 |
| VWO 2023 tijdvak 2 | 7f26bfa4f9c0d327c232 |
| VWO 2024 tijdvak 1 — met aanvulling CV | aabc9d111d7b4b5ba4fc |
| VWO 2024 tijdvak 2 | 7bb76280054b93554797 |
| VWO 2025 tijdvak 1 | 9ef3ccfcdb1a06722ecb |
| VWO 2025 tijdvak 2 | f525a72f519f8e8d725a |
| VWO 2026 tijdvak 1 | 564b6b3a936efeb7cc0b |
| VWO 2026 tijdvak 2 — met uitwerkbijlage | dec33635fcfd2ac1562f |

### 2.2 Gedeeltelijk verwerkt

Geen. In alle 16 records zijn de vereiste workflowvelden, waaronder metadata, antwoorden, vraagstarts, fragmenten, relaties, eindcontrole en publicatie, volledig.

De vier records waarin metadata_draft nog pending staat, zijn daarmee niet gedeeltelijk verwerkt: metadata zelf heeft status complete. metadata_draft is een afzonderlijk conceptveld en blokkeert de afgeronde workflow niet.

### 2.3 Holdout/source-only

De analysepopulatie bevat naast de 16 gepubliceerde examens nog 12 holdout-kandidaten. Deze staan buiten de leerdataset-export van 16 reviewed examens. De bijbehorende bronmappen bevatten bronbestanden en bronvermeldingen, maar geen afgerond workflowbewijs. Ze worden apart gehouden en niet als gepubliceerde of volledig verwerkte examens meegeteld.

De analyse-export rapporteert hiervoor:
- exam_count = 28
- reviewed_exam_count = 16
- holdout_candidate_count = 12

De leerdataset-export zelf rapporteert holdout_candidate_count = 0, omdat die export de 16 reviewed/training-eligible examens bevat. Dit verschil in scope is bewust en moet bij toekomstige tellingen expliciet blijven.

## 3. Waar staat welke informatie?

| Bestand/map | Gebruik |
|---|---|
| examenverwerker/0.19/synced-data/sync-manifest.json | Inventaris van de bestanden en hashes van de laatste synchronisatie |
| examenverwerker/0.19/synced-data/database-snapshot.sqlite3.gz | Overdraagbare, consistente momentopname van de SQLite-brondatabase |
| examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json | Bevestigde examens, bronhashes, workflowstatussen en opgeslagen workflow-evidence |
| examenverwerker/0.19/synced-data/learning/diagnostics.json | Inhoudsvrije samenvatting van aantallen, correctiepatronen en onafhankelijke examendekking |
| examenverwerker/0.19/synced-data/learning-analysis/ | Handmatige analysepakketten en bijbehorende visuele grensoverlays |
| examenverwerker/0.19/learning/HANDOVER.md | Dit overdrachtspunt |
| examenverwerker/0.19/learning/PIXEL-PLACEMENT-AUDIT-2026-12-05-0.19.31.md | Historische pixelplaatsingsaudit van 5 december |
| examenverwerker/0.19/examenverwerker/ | Actuele broncode |
| examenverwerker/0.19/tests/ | Regressie- en unittests |

## 4. Belangrijke valkuil: reviewed betekent niet volledig verwerkt

reviewed_exam_count op zichzelf is geen maat voor volledige verwerking. Controleer altijd de afzonderlijke workflowstappen en de publicatie-evidence.

De bevestigde export op de huidige branch bevat:
- exam_count = 16
- reviewed_exam_count = 16
- alle 16 examens hebben alle vereiste workflowstappen op complete
- alle 16 hebben publicatie.status = complete en evidence.published = true
- holdout_candidate_count = 0 binnen deze export
- feedback_record_count = 230

De afzonderlijke analyse-export heeft een bredere scope:
- 28 examens in de totale analysepopulatie
- 16 reviewed/training-eligible examens
- 12 holdout-kandidaten buiten de gepubliceerde export

Een detail in de JSON-export kan anders gelezen worden dan de workflowstatus: reviewed_step_count is bij de examenrecords 15, omdat de lijst reviewed_steps de 15 inhoudelijke reviewstappen telt en metadata apart wordt vastgelegd. De afzonderlijke steps-map bevat daarnaast metadata.status = complete. De metadata_draft-status is een conceptveld en is niet een ontbrekende verplichte workflowstap.

Gebruik dus niet reviewed_step_count of een oude momentopname om te bepalen of een examen onvolledig is. De gezaghebbende toets is de actuele status van elk vereist veld in steps, plus publicatie-evidence.

De 230 feedbackrecords tellen historische feedback inclusief eerdere revisies. Gebruik voor onafhankelijke voorbeelden uitsluitend de laatste review per examen, taak en bronbestand; historische revisies tellen niet opnieuw als onafhankelijke examens.

## 5. Huidige leerdata voor vraagstarts, antwoordanalyse en visuele grenzen

De nieuwste gesynchroniseerde analyse is analysis-20261207T215437496422Z.json, gegenereerd op **7 december 2026 om 21:54:37 UTC** met appversie 0.19.36. Zij bevat 230 historische feedbackrecords en analyseert de 16 gepubliceerde examens; de analysepopulatie omvat daarnaast 12 holdout-kandidaten.

### Workflow- en correctiepatronen
- Vraaganalyse: **438 vragen** uit 16 examens. In de opgeslagen correcties zijn de velden options 100 keer, closed_answer_form 20 keer, question_type 9 keer en max_points 1 keer gewijzigd.
- Vraagstartreview opgaven: **1.102 kandidaten**, waarvan **691 geaccepteerd** en **411 afgewezen**, uit 16 examens.
- Vraagstartreview correctievoorschriften: **698 kandidaten**, waarvan **691 geaccepteerd** en **7 afgewezen**, uit 16 examens.
- Fragmentreview: **1.037 geselecteerde opgavenfragmenten** en **691 CV-fragmenten**, uit 16 examens.
- Antwoordreview: **691 vragen**; geen scorepuntverschillen.
- In het laatst verwerkte HAVO 2023 tijdvak 2 zijn vraag 21 en 40 expliciet als gesloten beoordeeld met closed_answer_form = juist / onjuist; beide hebben geen meerkeuze-opties. Dit onderscheid moet behouden blijven: gesloten antwoordvormen zijn niet automatisch gewone A/B/C-meerkeuzevragen.
- Relatiereview: geen scoremismatches, geen niet-geverifieerde scores, geen ontbrekende CV-vragen en geen extra CV-vragen.
- Contextreview: **346 contextfragmenten**; alle 346 zijn beoordeeld.

De correctieanalyse bevat 230 records, waarvan 134 laatste reviews. Voor vraaganalyse opgaven zijn 52 historische records en 10 laatste reviewrecords beschikbaar; in 7 van die laatste records zijn inhoudelijke correcties vastgelegd. Dit is relevant voor de verdere verbetering van gesloten-vraagherkenning en antwoordalternatieven: leer uit de opgeslagen vraagtypen, gesloten antwoordvormen en opties, maar behoud de docentbevestiging als beslissend bewijs.

### Visuele grenscontrole
De nieuwste audit registreert:
- 36 lange afbeeldingen en 36 overlays;
- 3.470 grensregistraties;
- 15 afbeeldingen met een automatische-versus-docentvergelijking en een vastgelegde, daadwerkelijk getoonde nulmeting;
- 97 paginamismatches in fragmentgrenzen; 0 niet-geverifieerde paginacoördinaten;
- mediane top- en onderranddelta 0 pixels;
- 1 afbeelding met verouderde opgeslagen coördinaten en 0 afbeeldingen met niet-geverifieerde coördinaten.

Een paginamismatch is een auditwaarschuwing dat een handmatige grens op een andere bronpagina terechtkomt dan de opgeslagen automatische nulmeting. Dat is niet automatisch een fout, maar moet altijd op de volledige gestitchte afbeelding worden gecontroleerd. De bronafbeelding en absolute y-coördinaat blijven leidend.

### Laatst verwerkte examen: HAVO 2023 tijdvak 2
Examenkey 7460367b61ceebaac46b is volledig verwerkt, beoordeeld en gepubliceerd. De workflowstatussen zijn allemaal complete. De antwoordenstap bevat 46 beoordeelde vragen: 30 open, 14 meerkeuze en 2 gesloten (vraag 21 en 40). De relaties zijn voor alle 46 vragen beoordeeld, zonder scoremismatches of ontbrekende CV-vragen.

De grensvergelijking voor de opgaven gebruikt de vastgelegde automatische nulmeting en dezelfde lange bronafbeelding:
- lange afbeelding: 745 × 17.046 pixels, 21 bronpagina's;
- 66 automatische voorstellen tegenover 69 definitieve docentfragmenten;
- 49 fragmenten gematcht en 20 definitieve fragmenten niet één-op-één gematcht;
- 25 grenscoördinaten verschillen tussen automatische en definitieve grenzen;
- 2 fragmenten hebben een paginamismatch.

De grootste vastgelegde verschuivingen in de opgaven zijn onder meer vraag 46 (bovenrand −463 px), vraag 36 (bovenrand −398 px), vraag 39 (onderrand −395 px), de context vóór vraag 40 (bovenrand −372 px) en vraag 14 (bovenrand −376 px). Dit zijn concrete leer- en controlevoorbeelden, geen automatische opdracht om de detector met vaste offsets te corrigeren.

Voor het correctievoorschrift:
- lange afbeelding: 745 × 7.908 pixels, 10 bronpagina's;
- 46 automatische en 46 definitieve fragmenten;
- 45 fragmenten gematcht en 1 definitief fragment niet één-op-één gematcht;
- 4 grenscoördinaten verschillen;
- bij vraag 46 loopt de automatische onderrand over bronpagina 13 en 14, terwijl de definitieve onderrand op pagina 13 ligt.

Gebruik dit examen als actuele leercasus voor stap 3, de scheiding tussen vraag- en contextfragmenten en de plaatsing van grenzen in de volledige lange afbeelding. Houd rekening met de werkelijke docentgrenzen; leid geen universele pixeloffset af uit één examen.

Belangrijk:
- Leer top- en onderrand afzonderlijk; gebruik geen universele pixeloffset.
- Een vraag kan werkelijk over een bronpaginagrens lopen. Een paginawissel alleen is geen reden om de vraag af te kappen.
- De combinatie van vraagnummer, bronpagina, absolute y-positie in de volledige lange afbeelding en een eventueel afzonderlijk contextvoorstel voor de volgende vraag is relevant.
- De opgeslagen docentselecties blijven leidend. Automatische herkenning mag voorstellen verbeteren, niet automatisch goedkeuren of bestaande handmatige grenzen overschrijven.
- Een vergelijking telt alleen wanneer de automatische nulmeting destijds werkelijk aan de docent is getoond en de bronafbeelding hetzelfde is.

## 6. Historische handmatige analysepakketten en pixelplaatsing (5 december 2026)

Nieuwste analysepakket:
examenverwerker/0.19/synced-data/learning-analysis/analysis-20261205T124556858607Z.json

- Gegenereerd: 5 december 2026 om 12:45:56.858607 UTC.
- Applicatieversie bij export: 0.19.31.
- SHA-256 volgens manifest: 0255d8bca39ddb3ee5c693abf2e8891979aa32f38cf297443956d11125eceb4f.
- Manifest: 3.816 bestanden; manifestblob SHA ca16a64cd4f6561d8d4df96f971859541c206223.
- Synchronisatiecommit: d764b861b3701273339861ee21b5bc03eee30e11, batch 12/12, 5 december 2026 12:49:11 UTC.
- Visual audit: 30 lange afbeeldingen, 29 overlays, 2.762 grensregistraties, 8 vergeleken afbeeldingen en 8 betrouwbare vastgelegde automatische baselines; 1 afbeelding heeft verouderde opgeslagen coördinaten en 6 afbeeldingen ontbreken.

De pixelplaatsingsaudit staat in PIXEL-PLACEMENT-AUDIT-2026-12-05-0.19.31.md. De vier onafhankelijke examens met betrouwbare automatische vergelijkingen zijn VWO 2023 tijdvak 1, HAVO 2024 tijdvak 1, HAVO 2024 tijdvak 2 en HAVO 2025 tijdvak 2.

Vraagfragmenten opgaven vertonen duidelijke verbetering in de drie pixelindicatoren. Correctievoorschriften laten vooral bij onderranden verbetering zien. Contextfragmenten geven een ander en gemengd beeld:
- De huidige audit koppelt 25 contextgroepen op fragmenttype en exacte vraagnummerverzameling. Een aanvullende bronpagina-controle vond daarin één ongeldige pixelvergelijking: HAVO 2024 tijdvak 1, contextvragen 24–25, automatische grens op pagina 13 en docentgrens op pagina 12. Na uitsluiting blijven 24 pagina-uitgelijnde contextparen over.
- 65 handmatige contextgroepen konden niet exact aan een automatische groep met dezelfde vraagnummerverzameling worden gekoppeld.
- Bij de 24 pagina-uitgelijnde contextgroepen verbetert de witte scheiding vooral aan de onderrand, maar de afstand tot de benodigde binnenste tekst verslechtert daar; bij de bovenrand zijn de witte scheiding en buitenste scheiding juist minder gunstig.
- De auditcode is inmiddels aangepast: de boven- en onderrandpagina's worden afzonderlijk gecontroleerd en pagina-ongelijke paren tellen niet mee als pixelvergelijking. De nieuwe controle is op 5 december door de vijf gerichte regressietests gevalideerd; de huidige analyse-export is nog niet opnieuw gegenereerd om de aangepaste audit op de volledige dataset te laten rapporteren.
- De 65 niet-gematchte groepen zijn geen bewijs dat een fragment ontbreekt of fout is. Groepssplitsingen en -samenvoegingen vragen eerst een afzonderlijke matching op bronpagina, vraagnummer-overlap en visuele inhoud.

Deze pixelindicatoren bewijzen geen volledige inhoudelijke uitsnijdkwaliteit en leveren geen universele pixeloffset op. De minimumdrempel van vijf voorbeelden uit minimaal drie onafhankelijke examens blijft gehandhaafd. Er zijn geen grensdetectorregels, visuele gewichten, drempels of offsetprofielen aangepast.

De analyseactie maakt het analysepakket aan en start bij een ingestelde GitHub-verbinding automatisch de synchronisatie. Loopt er al een upload, dan plant de synchronisatielaag een vervolgronde in. De nieuwe API/UI maakt nu expliciet onderscheid tussen direct gestart, ingepland en niet gestart.

## 7. Verouderde bronnen die niet als actuele waarheid mogen dienen

- `examenverwerker/0.19/learning/archive/LEERANALYSE-2026-12-02-examen-data-branch.md` is expliciet historisch en gebaseerd op de oude branch `examen-data`; de aantallen 7/16 en 9 holdouts zijn niet actueel.
- De paragraaf “Geconstateerde dekking in de eerste praktijkexport” in `learning/DIAGNOSTIEK.md` is een historische analyse, geen actuele momentopname.
- Een export op `main` of een oudere branch is niet leidend voor 0.19 op de actieve ontwikkelbranch.
- De handmatige analysebestanden en de actuele leerdata-export kunnen verschillende synchronisatiemomenten vertegenwoordigen.

## 8. Startprotocol voor iedere volgende werksessie

1. Controleer repository en branch: `aadpors/biologie-in-ontwikkeling`, `bouw/examenverwerker-0.19-voorzichtig`.
2. Lees dit bestand, daarna `synced-data/README.md` en `learning/README.md`.
3. Controleer de nieuwste branch-head en bepaal of `sync-manifest.json`, de SQLite-snapshot, de leerdata-export of diagnostiek sinds de hier vermelde synchronisatie zijn gewijzigd.
4. Wanneer de synchronisatie nieuwer is: bouw de inventaris opnieuw op uit de 16-achtige mapstructuur in het manifest en de daadwerkelijke stapstatussen in de leerdata-export. Neem de aantallen uit dit document niet blind over.
5. Rapporteer voortaan steeds drie aparte cijfers: **aantal imports**, **aantal examens in de bevestigde export**, **aantal volledig verwerkte examens**. Noem daarnaast gedeeltelijke examens en bron-only imports afzonderlijk.
6. Gebruik bij leeranalyse uitsluitend de nieuwste review per examen, taak en bronbestand; houd historische revisies wel beschikbaar voor audit, maar tel ze niet als extra onafhankelijke voorbeelden.
7. Vergelijk automatische grenzen alleen met de oorspronkelijke, verifieerbare automatische nulmeting. Zonder die nulmeting blijft het eindresultaat een handmatige referentie.
8. Wijzig geen detectoren op basis van alleen aantallen of een dashboarddiagnose. Maak reproduceerbare regressietests, houd examens als geheel gescheiden tussen ontwikkeling en validatie en laat docentbeslissingen leidend blijven.
9. Werk dit bestand bij wanneer een synchronisatie het aantal imports, de verwerkingsstatus, beschikbare bewijslast, branch of relevante beperkingen verandert. Vermeld dan ook de exacte commit of manifesthash waarop de momentopname is gebaseerd.

## 9. Veiligheids- en privacygrenzen

De repository kan openbaar zijn en bevat originele examen-PDF's, afgeleide afbeeldingen en mogelijk geëxtraheerde vraag- en antwoordinhoud. Voeg geen leerlinggegevens, persoonsgegevens, tokens, configuratie of absolute lokale bestandspaden toe. De SQLite-snapshot is een genormaliseerde, overdraagbare back-up; wijzig of vervang de lokale brondatabase niet vanuit deze overdrachtsdocumentatie.


## 10. Werklog — controle leeropbrengst 12 examens (4 december 2026)

### Uitgevoerde controles
- Ontwikkelbranch gecontroleerd: `bouw/examenverwerker-0.19-voorzichtig`, branch-head bij start van deze controle: `6b37199af3f7f797403d12e380e8a13ed59cd64d`.
- Centrale handover, leerdata-README, diagnostiek en bronmodules voor leren, visuele grenscontrole, vraagdetectie, fragmentdetectie en antwoorddetectie geraadpleegd.
- Nieuwste handmatige analysepakket vastgesteld: `synced-data/learning-analysis/analysis-20261204T201617898468Z.json`, gegenereerd op 2026-12-04 20:16:17 UTC, appversie 0.19.27.
- Dit pakket bevat 189 feedbackrecords en 98 actuele reviews. De handover vermeldde op enkele plaatsen nog 188; dit is hierboven gecorrigeerd.
- Analyse bevestigt 12 volledig verwerkte examens, 13 examens in de leerdata-export en 16 imports in totaal. De drie bron-only imports blijven uitgesloten van beoordeelde leerdata.
- In de vraaganalyse zijn 252 vragen uit 12 examens beoordeeld; 4 wijzigingen in vraagtype en 71 wijzigingen in antwoordopties zijn geregistreerd; geen wijzigingen in maximumscore.
- Vraagstartreviews: opgaven 859 kandidaten (551 geaccepteerd, 308 afgewezen) over 13 examens; CV 512 kandidaten (505 geaccepteerd, 7 afgewezen) over 12 examens.
- Fragmentreview: 761 opgaven-selecties en 505 CV-selecties over 12 examens. De analyse telt geen handmatige grensoverschrijvingen in deze geaggregeerde samenvatting; dat is geen bewijs dat alle automatische grenzen exact goed waren.
- Antwoordreview omvat 505 vragen uit 12 examens; geen scoreverschillen gemeld. Relatiecontrole meldt geen scoreverschillen, niet-geverifieerde scores, ontbrekende of extra CV-koppelingen.
- Alle 256 contexten in de export zijn als beoordeeld geregistreerd.
- De broncode bevat al een uitlegbare leerlaag met minimumdrempels en een visuele grens-audit. Deze infrastructuur kan feedback rangschikken/diagnosticeren, maar de diagnostiek en analyse tonen niet aan dat de detectoren al door alle 12 examens zijn aangepast. Er is dus geen grond om te melden dat het leerwerk volledig is toegepast.

### Voorlopige conclusie — niet afvinken als afgerond
De 12 examens leveren omvangrijk bewijsmateriaal, maar de analyse-export is hoofdzakelijk een inventaris van feedback en workflowbeslissingen. De belangrijkste volgende stap blijft een inhoudelijke, examengerichte vergelijking van:
1. de oorspronkelijke automatische vraagstarts met de definitief geaccepteerde starts;
2. de oorspronkelijke automatische grenzen met de laatste handmatige grenzen, afzonderlijk voor opgaven, context, CV, CV-aanvulling en uitwerkbijlage;
3. de automatische vraagtype-/punten-/optievoorstellen met de definitieve docentbeslissingen;
4. de herkenning van antwoorden en de koppeling met CV-fragmenten.

Gebruik alleen de opgeslagen oorspronkelijke automatische baseline als die aantoonbaar bij dezelfde bron- en gestitchte afbeelding hoort. Wanneer die ontbreekt, beoordeel uitsluitend het handmatige eindresultaat visueel en label de automatische vergelijking als niet beschikbaar. Reconstrueer nooit achteraf een baseline door de huidige detector opnieuw te draaien.

### Wijzigingen aan scripts
Tijdens deze controle zijn **geen detectieregels gewijzigd** en zijn **geen scripts als verbeterd of gevalideerd aangemerkt**. Dit is bewust: eerst moeten concrete fout-/succespatronen uit de 12 examens worden vastgesteld en in regressietests worden vastgelegd. De docentbeslissing blijft leidend.

### Vervolgprotocol
- Maak per detectietaak een tabel met exam_key, documenttype, bron-/beeldhash, baseline beschikbaar ja/nee, aantal automatische voorstellen, definitieve selecties en afwijkingen.
- Analyseer de overlays visueel; gebruik niet alleen geaggregeerde aantallen of pixelcoördinaten.
- Cluster fouten op herkenbare lay-outkenmerken (witregels, kaders, koppen, headers/footers, paginawissels en doorlopende fragmenten).
- Vertaal alleen herhaalbare patronen naar beperkte detectorwijzigingen.
- Voeg voor elke wijziging positieve én negatieve regressietests toe en valideer op examens die niet voor het afleiden van de regel zijn gebruikt.
- Log iedere vervolgstap, wijziging, testuitslag en resterende onzekerheid in dit bestand.


## 11. Werklog vervolg — gesloten antwoordvormen bewaren (4 december 2026)

### Nieuwe codeversie
- Actieve branch blijft `bouw/examenverwerker-0.19-voorzichtig`.
- Nieuwe programmaversie: **0.19.29**.
- Laatste applicatie-/testcommit vóór deze handover-update: `35d0bc9d9cb43038df89571829b606bc6c673cb7`.
- De wijziging is beperkt tot de keten voor gesloten antwoordvormen en de bijbehorende privacyveilige leerdiagnostiek. De vraagstart- en visuele grensdetectie zijn in deze iteratie niet aangepast.

### Gevonden fout in de keten
De herkenning van gesloten antwoordvormen bestond al in `question_analysis.py`, met onder andere labels voor:
- periode a / periode b;
- aangeboren / verworven;
- stimulering (+) / remming (−).

De informatie ging vervolgens op verschillende plaatsen verloren:
1. `validate_question_analysis()` nam `closed_answer_form` niet mee naar de opgeslagen review.
2. De API-route voor herdetectie na een handmatige keuze voor vraagtype 'gesloten' retourneerde alleen alternatieven en niet het concrete antwoordvormlabel.
3. De browserinterface liet een eerder label alleen als initiële uitkomst zien, werkte het niet bij na een handmatige typekeuze en stuurde het veld niet mee bij opslaan.
4. Bij heropenen werd het label niet uit de opgeslagen review hersteld; oudere reviews bevatten het veld bovendien nog niet.
5. De leerfeedback registreerde deze specifieke wijziging niet.

De bronafbeeldingen van VWO 2023 tijdvak 1 vragen 17, 18 en 20 bevestigen de drie hierboven genoemde antwoordvormen. De oorspronkelijke automatische baseline voor deze drie vragen had het vraagtype als 'open' vastgelegd; de docent veranderde dit in de review naar 'gesloten'. De bronafbeeldingen zijn afzonderlijk bekeken.

### Correctie op een voorlopige interpretatie
Een eerdere werknotitie legde een verband tussen de vraagtypen aan de opgavenkant en `answer_kind` aan de CV-kant. Dat is geen geldige gelijkstelling: een gesloten antwoordvorm in de opgave kan in het correctievoorschrift nog steeds als een open beoordelings-/antwoordtekst worden geregistreerd. Voor VWO 2023 tijdvak 1 zijn de CV-antwoorden van vragen 17, 18 en 20 door de docent als 'open' geaccepteerd. Deze CV-classificaties zijn daarom **niet** als detectiefout behandeld en `answer_detection.py` is hiervoor niet aangepast.

### Wijzigingen in versie 0.19.29
- `question_analysis.py`: validatie bewaart `closed_answer_form` uitsluitend bij vraagtype `gesloten`; ongeldige types en labels langer dan 240 tekens worden afgewezen.
- `main.py`: de automatische nulmeting neemt het veld mee; opgeslagen docentkeuzes behouden het label; bij het heropenen wordt een ontbrekend label opnieuw herkend uit de PDF-tekst en zo nodig via lokale OCR; de herdetectieroute retourneert nu ook `closed_answer_form`.
- `static/app.js`: de review toont het label bij de gesloten vraag, actualiseert het bij herdetectie en stuurt het mee in de opgeslagen review.
- `learning_diagnostics.py`: leerfeedback vergelijkt de aanwezigheid/wijziging van het label, maar exporteert de letterlijke antwoordvormtekst niet. Ook de inhoudsvrije aggregatie telt deze correcties als apart veld.
- `tests/test_question_analysis_regressions.py`: tests voor validatie, het privacyveilige feedbackrecord en de verbinding tussen API en reviewinterface.
- `tests/test_manual_analysis.py`: aggregatietest controleert dat een gewijzigd label alleen als telling wordt gerapporteerd.

### Belangrijkste implementatie-commits
- `question_analysis.py`: `2f1eed57e45ee935da43df3b8b08f2420ea8aed7`
- `main.py`: `20af2e747899ce2b2c89be6e91ac2b4fc33110cd`
- `static/app.js`: `847f837e677347a763cc5d9890761255c86f60fe`
- `learning_diagnostics.py`: `b56306cb1d3c6bd31688373468b18b05d3d7fd04`
- Regressietests vraaganalyse: `2af3634597f087e471f50447fbe84a33c61ad64e`
- Privacy-/aggregatietest: `8fdb2e79d1793be788dcf65d1500fc182fc958ed`
- Versie, changelog, README en CI-artifactnaam: commits `af44d3bc50b9c968c5f8c0122df7b690223c0e54`, `64ed3a215e11b6ae6d7388a5a67693452764b93d`, `70f766d50166eae9e90ac3d46f7e06a99231a226` en `07e0e60ddec43b9f5a2a10f7cee23a4dc88d02ef`.

### Teststatus
- Volledige eindrun: GitHub Actions-run 47428303647; commit `35d0bc9d9cb43038df89571829b606bc6c673cb7`; conclusie **success** op 4 december 2026 om 21:27:35 UTC.
- Linux-job 145374529843: **391 Python-tests geslaagd** (6,73 seconden), JavaScript-syntaxis geslaagd, diagnose op een echt VWO-examen geslaagd en diagnostiek-artifact geüpload.
- Windows-job 145375259724: Windows-starttest geslaagd; schoon draagbaar testpakket opgebouwd en geüpload.
- Tussenrun 47427790209: Linux-controles slaagden, maar Windows stopte omdat `tools/repair-analysis-ui.ps1` nog versie 0.19.28 verwachtte. De versiecontrole en de bijbehorende contracttests zijn bijgewerkt in commits `0233905fffa70551cab928a131a7fb41c4098b2f` en `35d0bc9d9cb43038df89571829b606bc6c673cb7`; de daaropvolgende volledige run slaagde.
- Testpakket (geen productie-release): [examenverwerker-0.19.29-test.zip](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47428303647/artifacts/15893105064), artifact-ID 15893105064, 878.119 bytes.
- Diagnosepakket: [examenverwerker-019-diagnostics.zip](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47428303647/artifacts/15890601972), artifact-ID 15890601972, 6.298.545 bytes.
- Niet-blokkerende waarschuwingen: de diagnose gebruikt nog de verouderende PyMuPDF-importnaam `fitz` en Pillow meldt een toekomstige wijziging aan `Image.getdata`; GitHub Actions meldde tevens de overgang van Node.js 20 naar 24.

### Vervolg
1. Voer op de eigen Windows-installatie een praktijktest uit met het 0.19.29-testpakket. Dit pakket is CI-getest, maar nog niet door de docent op de eigen computer getest.
2. Controleer bij VWO 2023 tijdvak 1 vragen 17, 18 en 20 of de antwoordvorm zichtbaar blijft na handmatige keuze voor 'gesloten', na opslaan en na heropenen. Controleer daarnaast een antwoordvorm die uitsluitend via lokale OCR gevonden wordt.
3. Synchroniseer na die praktijktest de nieuwe feedback. Controleer dat de letterlijke antwoordvorm niet in de leerexport staat en dat de nieuwe telling voor gesloten antwoordvormen wel zichtbaar is.
4. Controleer in de vraagstartreview of de bestaande leerhints zichtbaar zijn op de nieuwe kandidaatvoorstellen. Houd de hints uitsluitend adviserend; wijzig de harde selectie niet op basis van gecorreleerde kenmerken.
5. Hervat daarna de vergelijking van vraagstarts, vraagtype-/optieherkenning en fragmentgrenzen. Houd automatische nulmetingen en handmatige eindresultaten strikt gescheiden; de strenge visuele audit uit het analysepakket van 20:16 uur bevatte 28 afbeeldingen maar slechts 6 geldige automatische vergelijkingen uit 3 examens.
6. Laat grens- en contextdetectoren ongemoeid zolang er geen herhaalbare foutpatronen met betrouwbare automatische baseline zijn gevonden.

### Openstaande beperkingen
- De wijziging is nog niet door de docent op de eigen Windows-installatie getest.
- De gesynchroniseerde dataset bevat nog de eerdere handmatige beoordelingen; versie 0.19.29 heeft nog geen nieuwe reviewrecords uit een praktijktest.
- De handmatige analyse-export van 20:16 uur is appversie 0.19.27. Zij beschrijft de eerdere toestand en valideert de codewijzigingen van 0.19.29 niet.
- De CI-run bewijst dat de code en het draagbare pakket technisch bouwen en starten; zij bewijst niet dat de herkenning op elk examen inhoudelijk juist is. De vergelijking met de door de docent bevestigde eindresultaten blijft noodzakelijk.


## 12. Werklog vervolg — vraagstartleren en ruis uit optiefeedback (4 december 2026)

### Controle van vraagstartbeoordelingen over de examens
- De dataset heeft 13 examenrecords: 12 volledig verwerkte examens en één gedeeltelijk verwerkt examen (HAVO 2023 tijdvak 2).
- Voor `question_starts:opgaven` zijn 12 laatste feedbackrecords beschikbaar: 11 van volledig verwerkte examens en één van het gedeeltelijke HAVO 2023 tijdvak 2. De opgaven-startreview van volledig verwerkt VWO 2026 tijdvak 2 (`dec33635fcfd2ac1562f`) ontbreekt nog in deze feedbackreeks.
- Die 12 feedbackrecords bevatten 802 beoordeelde automatische kandidaten: 512 geaccepteerd en 290 afgewezen.
- Voor `question_starts:correctievoorschrift` zijn 12 laatste feedbackrecords beschikbaar voor de 12 volledig verwerkte examens: 512 kandidaten, waarvan 505 geaccepteerd en 7 afgewezen. Daarin zijn 51 handmatig toegevoegde kandidaten uit 6 examens opgenomen; alle 51 zijn geaccepteerd.

### Gevonden patronen in de opgaven-starts
- `standalone_number`: 499 van 500 kandidaten geaccepteerd (99,8%), verspreid over 12 examens.
- `number_with_text`: 0 van 12 kandidaten geaccepteerd, verspreid over 6 examens.
- `sequence_warning`: 13 van 290 kandidaten uiteindelijk geaccepteerd; 277 afgewezen. De waarschuwing is dus zeer sterk negatief, maar niet absoluut.
- `duplicate=no`: 455 van 455 geaccepteerd. `duplicate=yes`: 57 van 347 geaccepteerd (16,4%). Deze kenmerken overlappen met de sequentiewaarschuwing en zijn geen onafhankelijke harde regels.
- De oude feedback bevat numerieke x-posities zowel als `0.15` als `0.15000000000000002`. `learning.py` normaliseert deze voor profielopbouw naar dezelfde band; behandel dit niet als twee verschillende lay-outpatronen.

### Wat de bestaande leerlaag hiermee doet
- `main.py` bouwt voor elk documenttype een profiel op uit de laatste feedbacksnapshot per examen en bronbestand.
- De leerlaag vereist minimaal 5 voorbeelden en 3 onafhankelijke examens per kenmerk. Voor een sterke reviewhint zijn minimaal 10 voorbeelden uit 5 examens en een acceptatiepercentage van hoogstens 10% of minstens 90% vereist.
- De scoreaanpassing is begrensd tot maximaal ±0,15 en rangschikt kandidaten alleen. Leren accepteert of verwijdert nooit automatisch een vraagstart en verandert de bestaande sequentie- en visuele controles niet.
- De twaalf reviews ondersteunen dus al bruikbare rangschikkingssignalen, onder meer voor `number_with_text` en `sequence_warning`. De 13 door de docent alsnog geaccepteerde sequence-warning-kandidaten laten zien waarom deze signalen adviserend moeten blijven.
- Er is in deze iteratie geen nieuwe harde vraagstartregel toegevoegd. De huidige feedback bewijst vooral dat de leerlaag betekenisvolle reviewhints kan geven; handmatige controle blijft leidend.

### Normalisatie van de vraagoptiefeedback
- In de zes laatste vraaganalyse-reviews waren 40 ruwe optieverschillen geregistreerd. Vijftien daarvan waren geen inhoudelijke correcties: er was alleen `option_type=tekst` toegevoegd aan een leeg optieobject zonder tekst of afbeelding.
- Na inhoudelijke normalisatie blijven 25 betekenisvolle optieverschillen over. De 25 bevatten tekstcorrecties; binnen deze groep veranderden bij 3 ook het aantal opties en bij 1 de afbeeldingsstatus (categorieën kunnen overlappen).
- `question_analysis.py` normaliseert optie-inhoud voordat het feedback vergelijkt. Een leeg optieobject met alleen standaardlabel `tekst` telt niet als docentcorrectie.
- `learning_diagnostics.py` past dezelfde normalisatie toe in de privacyveilige feedbackexport en in `question_analysis_changed_paths()`. Cosmetische metadata wordt zo ook niet meer als terugkerend leerpatroon geteld.
- Regressietests controleren zowel het feedbackrecord als de geaggregeerde gewijzigde-veldenanalyse. De letterlijke optie-inhoud blijft uit de inhoudsvrije leerexport.
- De historische feedbackrecords en analyse-export van 20:16 uur zijn niet achteraf gewijzigd. De normalisatie werkt bij nieuwe feedback en een volgende analyse-export; herbereken historische tellingen alleen via de nieuwe analysetool, zonder docentdata te overschrijven.

### Relevante commits na versie 0.19.29
- Optiefeedback normaliseren in `question_analysis.py`: `ce20de0189e7f70f892359f26369a1cfc60a0cc1`.
- Optiefeedback en gewijzigde-veldenanalyse normaliseren in `learning_diagnostics.py`: `f68862ae61878c75c59334c0cd9f1ed0a48431e9` en `4b7ea3fdd0f50218d189d54780aec9fead8b4107`.
- Regressietests voor normalisatie: `482a612bfcb1eff0fd0fdf957a864b75d4dd58c1`, `e29ba1e6dcf737b0379742aa5d332e0e647ba35a` en `c2b1268e83928443df6422ccca71a3c39079a8e6`.
- Windows-herstelhulpscript en contracttests afgestemd op 0.19.29: `0233905fffa70551cab928a131a7fb41c4098b2f` en `35d0bc9d9cb43038df89571829b606bc6c673cb7`.

### Status van het vorige startprotocol
Het onderstaande vervolg is inmiddels uitgevoerd en ingehaald door de analyse en codewijziging in §13. Gebruik §13 als actuele start- en overdrachtsinformatie.

## 13. Werklog vervolg — leerdata-audit en gelijk gewogen grensoffsets (4 december 2026)

### Actuele branch- en data-stand
- Laatste codecommit vóór deze overdrachtsupdate: `a25b6f5704c21e8c818445270811a31a73925ccd` — `Release Examenverwerker 0.19.30 with exam-balanced boundary learning`.
- Actuele werkbranch blijft `bouw/examenverwerker-0.19-voorzichtig`; werk niet op `main`.
- Laatste datasynchronisatie: `fe7e0e6278a9f713d44c4285f203f82f6741f48c`, batch 11/11 op 4 december 2026 om 20:19:20 UTC.
- Manifest SHA: `920540009d44bea425ed3ec604acd43be10689f0`; manifest telt **3.538 bestanden** en **16 examenmappen**.
- Snapshot van SQLite: SHA-256 `37fd942d0d56c4c9cb594d44a0ba36de96d0764962d1607d53abb2c8605eecfc`.
- Bevestigde leerdata-export: `synced-data/learning/examenverwerker-leerdataset.json`, blob SHA `e37e9846e82562cf1b6bb9ed72d9472692505416`.
- Laatste handmatige analysepakket: `synced-data/learning-analysis/analysis-20261204T201617898468Z.json`, blob SHA `b8f615f7b0e7b0ab77bd5ddcbdcd39a3f0256b96`. Het is gegenereerd op 20:16:17 UTC met appversie 0.19.27; het pakket is ouder dan de synchronisatiebatch 11/11 en valideert de codewijziging van 0.19.30 niet.
- De inventaris blijft: **16 imports**, **13 examens in de bevestigde export**, **12 volledig verwerkte examens**, **1 gedeeltelijk verwerkt examen** (HAVO 2023 tijdvak 2) en **3 bron-only imports** (HAVO 2023 tijdvak 1, HAVO 2025 tijdvak 1 en HAVO 2025 tijdvak 2). Gebruik `reviewed_exam_count` niet als maat voor volledige verwerking.

### Antwoord- en vraaganalyse: gecontroleerd, niet onnodig aangepast
- De twaalf volledig verwerkte examens bevatten samen **505 beoordeelde antwoorden**. Alle 505 zijn als nagekeken gemarkeerd; er zijn geen verschillen tussen de maximale scores uit de opgaven en het correctievoorschrift.
- HAVO 2026 tijdvak 2 bevat 46 beoordeelde antwoorden; vragen 1 en 2 staan als meerkeuze geregistreerd. De CV-classificatie `answer_kind` mag niet worden gelijkgesteld aan het vraagtype van de opgaven.
- Er is op basis van deze audit geen reden gevonden om `answer_detection.py` aan te passen. De bestaande correctie van gesloten antwoordvormen in 0.19.29 blijft staan; de docent blijft beslisser.

### Vraagstartleren: daadwerkelijk toegepast en afzonderlijk gecontroleerd
- In het gedeeltelijk verwerkte HAVO 2023 tijdvak 2 (`7460367b61ceebaac46b`) zijn **58** kandidaatstarts opgeslagen: **46 geaccepteerd** en **12 afgewezen**. Bij alle 58 staat `learning_active = true`; de opgeslagen `learning_evidence` verwijst naar profielen uit **11 onafhankelijke examens**. Dit toont aan dat de leerlaag niet alleen feedback inventariseert, maar ook tijdens de vraagstartdetectie scoreaanpassingen en reviewhints toevoegt.
- De 46 geaccepteerde kandidaten hebben positieve scoreaanpassingen (tussen **+0,051 en +0,113**) en de hint dat vergelijkbare kandidaten vaak werden geaccepteerd. De 12 afgewezen kandidaten zijn allemaal `sequence_warning`-kandidaten; ze hebben negatieve aanpassingen (tussen **−0,051 en −0,063**), `learning_suspect = true` en de hint dat vergelijkbare kandidaten vaak werden afgewezen. In deze ene gedeeltelijke examenreview waren er geen geaccepteerde suspects en geen afgewezen niet-suspects.
- Dit is een nuttige onafhankelijke controle van de adviserend werkende leerlaag, maar geen grond om van `sequence_warning` een harde regel te maken: in de volledige feedbackpopulatie zijn ook 13 sequence-warning-kandidaten door de docent geaccepteerd. De docentbeslissing blijft leidend.
- **Verklaring van twee verschillende vraagstarttotalen:** de workflowdiagnose telt afgeronde `opgaven_starts`-stappen uit **13 examens**: 859 kandidaten, 551 geaccepteerd en 308 afgewezen. Dat totaal bevat VWO 2026 tijdvak 2 (`dec33635fcfd2ac1562f`), met 57 kandidaten (39 geaccepteerd, 18 afgewezen). De reeks met laatste feedbacksnapshots bevat **12 examens**: 802 kandidaten, 512 geaccepteerd en 290 afgewezen. Daarin ontbreekt juist de feedbackreview van VWO 2026 tijdvak 2; HAVO 2023 tijdvak 2 is wel opgenomen. De aantallen beantwoorden dus verschillende vragen en mogen niet als tegenstrijdige tellingen of als extra onafhankelijke trainingsvoorbeelden worden opgeteld.

- De bestaande vraagstartleerlaag heeft al bruikbare, uitsluitend adviserende patronen uit de laatste reviews. Er zijn geen nieuwe harde vraagstartregels toegevoegd; correlaties tussen `sequence_warning`, `duplicate` en andere kenmerken rechtvaardigen geen automatische acceptatie of afwijzing.

### Audit van vraagstartprofielweging
- `build_learning_profile()` in `learning.py` berekent de acceptatiegraad per kandidaat, maar activeert een feature pas bij minimaal 5 voorbeelden uit minimaal 3 onafhankelijke examens. `learned_adjustment()` middelt de beschikbare featurepercentages en begrenst de uiteindelijke rangschikkingscorrectie op ±0,15; het wijzigt nooit rechtstreeks de acceptatiebeslissing.
- De actuele opgavenfeedback laat de grootste afwijking tussen kandidaatweging en een macro-gemiddelde per examen zien bij `y_zone=bottom`: 40/52 = **76,9%** tegenover **85,3%** (maximaal 11/52 = 21% van één examen). Bij `y_zone=top` is dat 29/36 = **80,6%** tegenover **87,1%** (maximaal 6/36 = 17% van één examen).
- Voor de overige opgavenkenmerken is het verschil maximaal **0,7 procentpunt**; bij het correctievoorschrift maximaal **0,6 procentpunt**. De verschillen bij boven-/onderzones leveren door de middeling over meerdere feature-signalen slechts een kleine verschuiving in de uiteindelijke scorecorrectie op (maximaal ongeveer 0,005).
- Besluit: de kandidaatweging van de vraagstartprofielen is in 0.19.30 niet aangepast. De huidige aantallen geven geen overtuigend bewijs dat het macro-gemiddelde per examen de voorspelling verbetert; een macro-gemiddelde zou kleine examengroepen zwaarder laten meetellen. Behoud de huidige begrenzing en heroverweeg dit pas bij onafhankelijke holdoutresultaten die een daadwerkelijke rangschikkingsfout aantonen.

### VWO 2023 tijdvak 1 — gesloten antwoordvormen
- In de leerdata zijn vragen **17, 18 en 20** automatisch als `open` voorgesteld en door de docent als `gesloten` bevestigd.
- De actuele `question_analysis.py` bevat concrete herkenning voor de drie antwoordparen: **periode a / periode b**, **aangeboren / verworven** en **stimulering (+) / remming (−)**. Deze paren worden als gesloten antwoordopties herkend en de concrete vorm wordt bewaard in `closed_answer_form`.
- De test `test_vwo_2023_period_1_closed_answer_categories_are_detected` in `tests/test_question_analysis_regressions.py` doorloopt voor alle drie de woordparen zowel `detect_closed_answer_options()`, `detect_closed_answer_form()`, `detect_question_type()` als `analyse_questions()`. De test controleert dus dat het voorstel `gesloten` is en de juiste labels en antwoordvorm door de analyse heen behouden blijven.
- De opgeslagen historische stap voor deze drie vragen bevat geen `closed_answer_form`-veld; de regressietest bewijst de huidige detectorroute op de drie concrete vraagformuleringen, maar niet dat de oorspronkelijke historische analyse al die labels had opgeslagen. Er is op basis hiervan geen extra codewijziging nodig.

### Audit van automatische en handmatige fragmentgrenzen
- Het analysepakket bevat een strenge visuele audit van **28 gestitchte afbeeldingen** en **2.540 grensregistraties**.
- Slechts **6 afbeeldingen** hebben een verifieerbare vergelijking tussen de oorspronkelijk getoonde automatische grenzen en de laatste docentgrenzen; die komen uit **3 onafhankelijke examens**: VWO 2023 tijdvak 1, HAVO 2024 tijdvak 1 en HAVO 2024 tijdvak 2.
- Er zijn in deze audit **6 vastgelegde automatische baselines**, **0 historische baselines** en **0 achteraf gereconstrueerde baselines**. De overige handmatige eindresultaten mogen niet alsnog als automatische offsets worden geïnterpreteerd.
- De analyse bevat **85 actieve handmatige visuele referentiefamilies** en **26 actieve families met automatische offsetvergelijkingen**. Handmatige referenties zijn positief visueel bewijsmateriaal, geen exacte pixelcorrecties.
- De bestaande handmatige referentieroute blijft begrensd: zij kan een nieuw voorstel alleen binnen de lokale zoekstraal van 40 pixels naar een beter passende volledige witte scheidingsrij verplaatsen, binnen dezelfde bronpagina en zonder fragmentoverlap. Opgeslagen docentselecties worden nooit door deze helper aangepast.

### Gevonden probleem: examenaantallen kregen niet overal gelijk gewicht
De code beschikte al over een per-examen samenvatting in de vergelijkbare-visuele-profielroute, maar documentbrede offsetprofielen, legacy-lay-outprofielen en exacte/kernachtige visuele grensfamilies namen nog de mediaan van alle afzonderlijke vraagvoorbeelden. Daardoor kon een examen met veel fragmenten zwaarder tellen dan een ander onafhankelijk examen.

De gecontroleerde leerdata liet concrete verschillen zien:
- Opgaven, onderrand, kernfamilie: 7 voorbeelden uit 3 examens. De mediaan over alle vragen was **−158 px**; de mediaan van de drie examenmedianen is **−233,5 px**.
- Opgaven, bovenrand, kernfamilie: 5 voorbeelden uit 3 examens. De mediaan over alle vragen was **−75 px**; examengelijk gewogen is dat **−150 px**.
- Correctievoorschrift, onderrand, kernfamilie: 11 voorbeelden uit 3 examens. De mediaan over alle vragen was **−90 px**; examengelijk gewogen is dat **−156 px**.

Dit zijn afzonderlijke visuele families, geen algemene correctie voor alle examens of alle pagina's. De cijfers onderbouwen uitsluitend dat ieder onafhankelijk examen even zwaar moet meetellen wanneer een offsetprofiel wordt opgebouwd.

### Codewijziging in versie 0.19.30
- In `learning.py` is `_exam_balanced_median()` toegevoegd. Deze helper berekent eerst de mediaan binnen elk examen en daarna de mediaan over die examenmedianen. Voorbeelden zonder aantoonbare examenidentiteit tellen niet mee in de offsetmediaan.
- Deze weging wordt gebruikt voor documentbrede boven-/onderrandoffsets, legacy-lay-outprofielen en exacte/kernachtige visuele grensfamilies. Boven- en onderrand blijven onafhankelijk.
- Handmatige eindresultaten zonder betrouwbare automatische nulmeting blijven uitsluitend visuele referenties; er worden geen offsets uit afgeleid of baselines gereconstrueerd.
- De regressietest `test_boundary_offset_profiles_weight_independent_exams_equally` gebruikt tien voorbeelden uit één examen met offset −10 px en één voorbeeld uit elk van twee andere examens met −100 px. De test verwacht −100 px voor de bovenrand en −200 px voor de onderrand, zowel in document-, lay-out- als visuele profielen.
- De vraagstart-, vraagtype-, optie- en antwoorddetectoren zijn in deze wijziging niet aangepast. De opgeslagen handmatige grenzen, bron-PDF's en examendata zijn niet gewijzigd.

### Versie, herstelprocedure en CI
- Applicatieversie is verhoogd naar **0.19.30**. README, changelog, startbestanden, Windows-rooktest en GitHub Actions-testartifact zijn gelijkgetrokken op deze versie.
- `tools/repair-analysis-ui.ps1` neemt nu ook `examenverwerker/learning.py` mee en controleert vóór en na installatie of `_exam_balanced_median` aanwezig is. De herstelprocedure controleert daarnaast de exacte programmaversie en maakt eerst terugvalkopieën; examendata en gedeelde gegevensmappen worden niet aangepast.
- Codecommit `92eaf24823dfc3afcc9f86d836211c3d7dc6dc55`: examengelijk gewogen offsetprofielen.
- Testcommit `27921ce5ff17299b8a371f1fe9a29ac6af455856`: regressietest voor één examen met veel voorbeelden tegenover twee onafhankelijke examens.
- Release-/versiecommit `a25b6f5704c21e8c818445270811a31a73925ccd`: versie 0.19.30, changelog, herstelprocedure, Windows-contracts en artifactnaam.
- Herstelcorrectiecommit `a34df7881c655b95466c9e9046247e357dc80596`: twee achtergebleven escaped versievergelijkingen in `repair-analysis-ui.ps1` zijn aangepast van 0.19.29 naar 0.19.30.
- Contracttestcommit `3dad4a7556ad62ac7ef901e2749b57c8ca84fbdc`: de versieassertion voor de herstelregex in `test_frontend_bugfix_contracts.py` is aangepast naar 0.19.30.
- Contracttestcommit `9b60f1724a8e6b3affec685a07a7cf6f050be637`: ook de tweede, oudere herstelregex-assertion in dezelfde testmodule is aangepast naar 0.19.30. Dit is de actuele codebranch-head vóór deze handover-update.
- Tussenliggende Windows-run `47431863025` faalde omdat het herstelbestand nog de regexversie 0.19.29 controleerde; de herstelprocedure had toen nog geen programmabestanden gewijzigd. Run `47432669053` faalde vervolgens in twee tests die nog 0.19.29 verwachtten. Beide oorzaken zijn hierboven gecorrigeerd; baseer de eindstatus uitsluitend op de laatste volledige run.
- Laatste volledige GitHub Actions-run: **47432968289**, commit `9b60f1724a8e6b3affec685a07a7cf6f050be637`, conclusie **success** op 4 december 2026 om 21:57:26 UTC.
- Linux-job `145390749861`: **392 Python-tests geslaagd**, JavaScript-syntaxis geslaagd en diagnose op een echt VWO-examen geslaagd. Het inhoudsvrije diagnose-artifact is geüpload.
- Windows-job `145391545121`: de eenmalige herstelprocedure meldde **HERSTEL GESLAAGD**; Windows-starttest geslaagd op `http://127.0.0.1:8000`, met versie **0.19.30** en een lege, geïsoleerde bibliotheek. Het schone draagbare testpakket is opgebouwd en geüpload.
- Testpakket: artifact **`examenverwerker-0.19.30-test`**, ID `15895530208`, **884.148 bytes**, SHA-256 `bb3fb7cb45702675570e470d914b817ede519534f95f47f5728c7c10c70e5522`. Download: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47432968289/artifacts/15895530208
- Diagnosepakket: artifact **`examenverwerker-019-diagnostics`**, ID `15894635653`, **6.298.542 bytes**, SHA-256 `ef9f348f37fdf13e0806195820d74ade00e8699fbb108a3507b21c197ccc0279`. Download: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47432968289/artifacts/15894635653
- De gebruiker heeft versie 0.19.30 nog niet op de eigen Windows-installatie getest. De geslaagde CI-rooktest bewijst dat de herstelprocedure, Windows-start en testpakket technisch werken; zij vervangt de praktijktest op de eigen computer niet.

### Vervolgprotocol
1. Laat de docent het artifact `examenverwerker-0.19.30-test` op Windows testen in een eigen testmap en gebruik uitsluitend `start-test.bat`. De testbibliotheek is geïsoleerd; behandel dit niet als productie-update.
2. Controleer na de praktijktest de gesloten antwoordvormen bij VWO 2023 tijdvak 1 vragen 17, 18 en 20, inclusief opslaan en heropenen. Controleer daarnaast een herkenning die lokale OCR nodig heeft.
3. Synchroniseer nieuwe feedback pas na die praktijktest; overschrijf geen bestaande handmatige selecties.
4. Hervat de examengerichte audit van vraagstarts, vraagtype-/optieherkenning en fragmentgrenzen. Houd de 12 volledige examens gescheiden van het gedeeltelijke examen en de 3 bron-only imports.
5. Voeg alleen detectorwijzigingen toe wanneer een terugkerend patroon uit meerdere onafhankelijke examens met betrouwbare bron-/beeldidentiteit is onderbouwd. Gebruik per-examenweging en positieve én negatieve regressietests. Laat automatische nulmetingen en handmatige eindresultaten strikt gescheiden.

## 14. Werklog vervolg — 0.19.31 en onafhankelijke controle van grensleren (5 december 2026)

### Actuele branch-, code- en CI-status
- Repository: `aadpors/biologie-in-ontwikkeling`; actieve werkbranch: `bouw/examenverwerker-0.19-voorzichtig`. Niet op `main werken.
- Codebranch-head bij deze controle: `017b1ff2cc9fa8f3b2b9417d99b636c0ea955270`.
- Actuele applicatieversie: **0.19.31**. De handoverkop (§1) is hierop bijgewerkt; §13 blijft bewust de historische beschrijving van versie 0.19.30.
- Versie 0.19.31 bevat een gerichte correctie in de analyse van gesloten combinatievragen. Bij HAVO 2024 tijdvak 2, vraag 26, blijven de zes expliciet gedetecteerde tabelopties A–F behouden naast de herkende antwoordvorm **aangeboren / verworven**. De automatische antwoordvormherkenning mag expliciete antwoordopties niet opnieuw vervangen of versmallen.
- Regressietest: `test_closed_table_preserves_explicit_combination_options`. Deze controleert zes opties, de gesloten classificatie en de bewaarde `closed_answer_form`.
- GitHub Actions-run **47435904357** op de actuele 0.19.31-code is volledig geslaagd op Linux en Windows. Testartifact: `examenverwerker-0.19.31-test`, artifact-ID `15894352526`, 887.009 bytes. Download: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47435904357/artifacts/15894352526
- De CI-rooktest op Windows is geen praktijktest op de computer van de docent. De gebruiker moet het pakket nog in een geïsoleerde testmap starten met `start-test.bat`; voer geen productie-update uit op basis van alleen CI.
- PR **#44** is nog open en draft: https://github.com/aadpors/biologie-in-ontwikkeling/pull/44. Niet mergen of publiceren zonder expliciete toestemming van de gebruiker.
- De wijziging naar 0.19.31 bevat geen aanpassing aan opgeslagen examenbestanden, de gesynchroniseerde dataset of de handmatige docentselecties.

### Datasynchronisatie: sinds §13 ongewijzigd
- Laatste synchronisatiecommit blijft `fe7e0e6278a9f713d44c4285f203f82f6741f48c`, batch 11/11, 4 december 2026 om 20:19:20 UTC.
- Manifest `synced-data/sync-manifest.json`: blob SHA `920540009d44bea425ed3ec604acd43be10689f0`; **3.538 bestanden** in **16 examenmappen**.
- Leerdata-export `synced-data/learning/examenverwerker-leerdataset.json`: blob SHA `e37e9846e82562cf1b6bb9ed72d9472692505416`; schema 2.1, **13 examens** en **189 historische feedbackrecords**.
- De inventaris blijft **16 imports**, **13 examens in de bevestigde export**, **12 volledig verwerkte examens**, **1 gedeeltelijk verwerkt examen** (HAVO 2023 tijdvak 2) en **3 bron-only imports** (HAVO 2023 tijdvak 1, HAVO 2025 tijdvak 1 en HAVO 2025 tijdvak 2). De twaalf volledige examens staan met exam_key in §2.1.
- De analyse-export `analysis-20261204T201617898468Z.json` is nog steeds het nieuwste opgeslagen handmatige analysepakket; blob SHA `b8f615f7b0e7b0ab77bd5ddcbdcd39a3f0256b96`. Het pakket is gegenereerd met **appversie 0.19.27**, dus vóór de codeversies 0.19.30 en 0.19.31. Gebruik het niet alsof het een nieuwe 0.19.31-run is.
- Er is in deze werksessie geen nieuwe synchronisatie uitgevoerd. De bron-PDF's, lokale SQLite-database, export, manifest en bestaande docentgrenzen zijn niet gewijzigd.

### Herbeoordeling van de beschikbare automatische grensvergelijkingen
- De opgeslagen analyse bevat 28 gestitchte afbeeldingen, 2.540 grensregistraties en 27 overlays.
- Er zijn slechts **6 betrouwbare automatische-versus-handmatige beeldvergelijkingen**, afkomstig uit **3 onafhankelijke examens**: VWO 2023 tijdvak 1, HAVO 2024 tijdvak 1 en HAVO 2024 tijdvak 2. Per examen zijn opgaven en correctievoorschrift afzonderlijk vergeleken.
- Er zijn 6 vastgelegde automatische baselines; er zijn geen achteraf gereconstrueerde baselines en geen historische baselines gebruikt.
- Bij de opgaven zijn de automatische grenzen relatief vaak substantieel verplaatst. De mediane boven-/onderrandverschillen per examen zijn:
  - VWO 2023 tijdvak 1: opgaven −28,5 / −154,5 px.
  - HAVO 2024 tijdvak 2: opgaven −38 / −108 px.
  - HAVO 2024 tijdvak 1: opgaven −75 / −114,5 px.
- Bij de drie correctievoorschriften zijn respectievelijk 39, 48 en 45 grenzen één-op-één vergelijkbaar. De geaggregeerde medianen zijn 0 px voor boven- en onderrand, maar dit verbergt individuele grote verplaatsingen. Een documentgemiddelde of één generieke offset is daarom geen verantwoorde correctie.
- De overlays van de drie correctievoorschriften zijn visueel gecontroleerd. De opgavenverschillen zijn numeriek vergeleken; de grote opgavenoverlays zijn in deze sessie niet allemaal op hoge resolutie visueel nagekeken.
- De analyse vermeldt 26 actieve automatische-vergelijkingsfamilies (297 voorbeelden uit 3 examens) en 85 actieve families uit uitsluitend handmatige referenties (1.564 voorbeelden). Dit zijn diagnostische groepen op basis van de beperktere visuele samenvatting; ze mogen niet worden verward met alle exacte/kernachtige profielen die de runtime uit de leerrecords opbouwt.
- De code houdt automatische offsets en handmatige eindresultaten terecht gescheiden. Automatische offsets kunnen alleen uit echte, identificeerbare nulmetingen worden afgeleid. Een handmatig resultaat zonder nulmeting mag wel een positieve visuele referentie vormen, maar nooit een automatische offset of achteraf gereconstrueerde baseline.
- De bestaande grensleerroute corrigeert uitsluitend nieuwe voorstellen. Zij zoekt naar een vergelijkbare volledige witte rij in dezelfde bronpagina en binnen een straal van 40 pixels; minimale fragmenthoogte en overlapbeveiliging blijven actief. Bestaande, opgeslagen docentselecties worden niet automatisch overschreven.

### Verouderde beeldcoördinaten: VWO 2026 tijdvak 2, correctievoorschrift
- De audit markeert één afbeelding als `stale_coordinates`: examen `dec33635fcfd2ac1562f`, correctievoorschrift. Er zijn 39 opgeslagen handmatige vraagfragmenten en 78 grensregistraties.
- De huidige gestitchte afbeelding is 745 × 6.806 pixels; de metadata heeft dezelfde afmetingen. De SHA-256 van de huidige afbeelding verschilt echter van de opgeslagen afbeeldingshash bij de docentselectie.
- Dit is bewijs van een afbeeldingsversieverschil, niet bewijs dat de oorspronkelijke PDF-coördinaten inhoudelijk fout zijn. De huidige grensaudit weigert daarom de oude pixelgrenzen als betrouwbare vergelijking te gebruiken. De test `test_stale_saved_pixel_coordinates_are_never_backfilled` borgt dat verouderde grenzen niet alsnog worden opgenomen in de offsetleerdata.
- De 39 handmatige selecties blijven bewaard. Niet verwijderen, niet automatisch corrigeren en niet als gepaarde offsetdata gebruiken. Alleen een nieuwe, expliciete controle op de actuele gestitchte afbeelding kan de coördinaten opnieuw bevestigen.

### Onafhankelijke controle van de visuele referentieherkenning
- De leerdata-export bevat 189 historische feedbackrecords. Na terugbrengen tot de laatste registratie per examen, taak en bronbestand blijven **98 actuele reviews** over. Voor de grensreviews zijn er **12 onafhankelijke examens**.
- Er is een aanvullende leave-one-exam-out-controle uitgevoerd: telkens is één volledig examen buiten de profielopbouw gehouden; de herkenningsfamilies zijn opgebouwd uit de overige examens. De controle gebruikt de bestaande exacte-, kern- en vergelijkbare-visuele matchlogica, met de huidige drempels (minimaal 5 voorbeelden uit 3 onafhankelijke examens; overeenkomst ≥0,72 en dekking ≥0,68 voor vergelijkbare families).
- Resultaten voor handmatig bevestigde grenskenmerken:

| Document / rand | Herkende grenzen | Aantal beoordeeld | Dekking |
|---|---:|---:|---:|
| Correctievoorschrift bovenrand | 466 | 468 | 99,6% |
| Correctievoorschrift onderrand | 466 | 468 | 99,6% |
| Opgaven vraagfragment bovenrand | 484 | 505 | 95,8% |
| Opgaven vraagfragment onderrand | 502 | 505 | 99,4% |
| Opgaven contextfragment bovenrand | 246 | 256 | 96,1% |
| Opgaven contextfragment onderrand | 227 | 256 | 88,7% |

- Dit meet uitsluitend of de kenmerken van een door de docent bevestigde grens een passende familie in de overige examens vinden. Het meet **niet** of de uiteindelijk gekozen witte pixelrij de inhoud optimaal afbakent. De percentages zijn dus geen pixelnauwkeurigheid, geen recall op automatische voorstellen en geen bewijs dat alle nieuwe grenzen correct worden geplaatst.
- De zwakste herkenning zit bij de onderrand van contextfragmenten. In de leave-one-exam-out-controle waren de laagste dekkingen: VWO 2026 tijdvak 1 20/28 (71,4%), VWO 2023 tijdvak 1 21/28 (75,0%) en HAVO 2024 tijdvak 1 14/17 (82,4%). Bij de bovenrand van opgavenfragmenten was VWO 2026 tijdvak 2 de laagste groep: 34/39 (87,2%).
- Nader onderzoek van alle 29 niet-herkende context-onderranden laat zien dat er **geen enkel geval zonder vergelijkbaar voorbeeld** was. Bij 19 gevallen bestonden er vergelijkbare kandidaten, maar haalden ze de huidige combinatie van overeenkomst-/dekkingsdrempels of de minimumaantallen niet. Bij 10 gevallen was de beste visuele overeenkomst zelfs 1,00, maar waren er slechts 1–3 geselecteerde voorbeelden uit 1–3 onafhankelijke examens; de grens van minimaal 5 voorbeelden uit 3 examens werd dus bewust niet gehaald.
- Dit wijst bij context-onderranden vooral op te weinig onafhankelijke steun voor sommige patronen en in mindere mate op de strenge similariteitsselectie, niet op een volledig ontbrekende visuele feature. De veilige keuze is de drempels niet te verlagen: laat deze gevallen voorlopig zonder geleerde verplaatsing en behoud de docentcontrole. Verzamel extra onafhankelijke examens en controleer daarna of dezelfde familie standhoudt.
- Aanvulling CV heeft slechts 2 voorbeelden per rand uit 2 examens; uitwerkbijlage slechts 2 voorbeelden per rand uit 1 examen. Voor deze documenttypen is nog geen onderbouwde onafhankelijke grensfamilie beschikbaar. Houd de bestaande handmatige controle leidend.
- De leave-one-exam-out-resultaten zijn in deze werksessie opnieuw berekend met de huidige profiel-/matchregels en de bestaande export. Ze zijn nog niet opgenomen in het historische analyse-JSON-bestand. Een volgende analyse-export mag deze resultaten alleen overnemen wanneer de berekening reproduceerbaar in de diagnosecode en tests is vastgelegd.

### Wat nog niet gevalideerd is
- De offsetprofielen zijn examengelijk gewogen sinds versie 0.19.30: per examen eerst de mediaan, daarna de mediaan over examenmedianen. Dit voorkomt dat één examen met veel fragmenten domineert.
- De gepaarde automatische nulmetingen komen echter uit slechts 3 examens. Wanneer één van die examens wordt weggelaten, blijven er maar 2 over; dat is minder dan de drempel van 3 onafhankelijke examens. Daarom is een betrouwbare leave-one-exam-out-validatie van de automatische pixeloffsets met de huidige dataset nog niet mogelijk.
- De hoge dekking bij handmatige referentiekenmerken mag dus niet worden gebruikt als argument om de offsetdrempel te verlagen of grotere offsetcorrecties automatisch toe te passen.
- Er zijn in deze sessie geen detectorregels, visuele gewichten of drempels aangepast op basis van de gevonden dekking. Eerst zijn extra onafhankelijke vergelijkingen en een toets op de feitelijke pixelplaatsing nodig.

### Vervolg — eerstvolgende ontwikkelstappen
1. Laat versie 0.19.31 in een geïsoleerde Windows-testmap testen via `start-test.bat`. Controleer in elk geval HAVO 2024 tijdvak 2 vraag 26 (zes A–F-opties plus antwoordvorm) en VWO 2023 tijdvak 1 vragen 17, 18 en 20, inclusief opslaan en opnieuw openen.
2. Verzamel bij volgende nieuw verwerkte examens de oorspronkelijke getoonde automatische nulmeting én de uiteindelijke docentgrenzen, met exacte hash van de gestitchte afbeelding. Gebruik alleen nieuwe, betrouwbaar gekoppelde reviews; reconstrueer geen oude nulmetingen met de actuele detector.
3. Onderzoek de gemiste context-onderranden van VWO 2026 tijdvak 1, VWO 2023 tijdvak 1 en HAVO 2024 tijdvak 1. Bekijk de betreffende witte stroken, kaders, lijnen, koppen en herhaalde headers/footers. Pas visuele kenmerken pas aan wanneer een terugkerend, inhoudelijk verklaarbaar verschil is vastgesteld en maak zowel positieve als negatieve regressietests.
4. Ontwikkel een aparte validatie van de uiteindelijke pixelplaatsing: houd volledige examens als onafhankelijke testeenheid, rapporteer boven- en onderrand apart, en controleer ook oversnijding van tekst/figuren, onnodige witruimte, paginaovergangen en context-/vraagoverlap.
5. Houd vraagstart-, vraagtype-, optie- en antwoordleren gescheiden van grensleren. Verander de gesloten combinatiecorrectie niet zonder nieuwe regressie-evidence. Laat bestaande docentselecties leidend.
6. Laat PR #44 draft en ongefuseerd totdat de gebruiker de relevante praktijktest heeft uitgevoerd en expliciet besluit over samenvoegen.



## 15. Werklog vervolg — pixelafgeleide controle van zes betrouwbare grensvergelijkingen (5 december 2026)

### Uitgangspunt en bron
- Deze controle voert de eerstvolgende stap uit §14 uit: toetsen of de docentgrenzen op de feitelijke afbeelding betere scheidingen opleveren dan de oorspronkelijk getoonde automatische grenzen.
- Gebruikte export: `synced-data/learning-analysis/analysis-20261204T201617898468Z.json`, gegenereerd 4 december 2026 om 20:16:17.898468 UTC met appversie **0.19.27**. Blob SHA: `b8f615f7b0e7b0ab77bd5ddcbdcd39a3f0256b96`.
- De zes betrouwbare vergelijkingen zijn ongewijzigd: VWO 2023 tijdvak 1, HAVO 2024 tijdvak 1 en HAVO 2024 tijdvak 2, telkens opgaven en correctievoorschrift.
- Alle zes gebruiken een destijds vastgelegde automatische nulmeting (`captured_displayed_proposal`) met overeenkomende gestitchte afbeeldingshash. Geen historische of gereconstrueerde nulmetingen gebruikt.
- De analyse is vastgelegd in `examenverwerker/0.19/learning/PIXEL-PLACEMENT-AUDIT-2026-12-05.md`; rapportcommit: `0685a1c0b34b7dfe59b37bcf659f834d60a0ef51`.

### Methode
- Automatische en handmatige grenzen zijn per fragment gekoppeld op exact fragmenttype en vraagnummer(s). Er zijn 151 gepaarde opgavenfragmenten en 132 gepaarde CV-fragmenten (283 totaal).
- De audit gebruikt de al opgeslagen pixelafgeleide kenmerken uit `boundary_visual_features()`: breedte van de witte strook, afstand tot de dichtstbijzijnde tekstregel aan de binnenzijde en afstand tot tekst aan de buitenzijde.
- Definitie indicatoren: brede witte scheiding = `white_band=broad` (>10 px); binnenste tekst dichtbij = `near|touching` (maximaal 2,5% van de bronpaginahoogte); buitenste tekst gescheiden = `mid|far|none` (minimaal 2,5% of geen tekst aan die zijde).
- Alle 646 automatische en 666 handmatige grensposities vallen in een opgeslagen witte-rijrange. In deze zes afbeeldingen is geen grens als paginaovergang geregistreerd.
- De indicatoren worden afzonderlijk gerapporteerd; er is geen samengestelde kwaliteitsscore gemaakt.

### Resultaten
- Opgaven, bovenrand: brede witte scheiding **35,1% → 91,4%**; binnenste tekst dichtbij **96,0% → 97,4%**; buitenste tekst gescheiden **33,1% → 91,4%**.
- Opgaven, onderrand: brede witte scheiding **22,5% → 86,1%**; binnenste tekst dichtbij **89,4% → 93,4%**; buitenste tekst gescheiden **15,2% → 90,1%**.
- CV, bovenrand: brede witte scheiding **97,7% → 100%**; binnenste tekst dichtbij en buitenste tekst gescheiden bleven **100%**.
- CV, onderrand: brede witte scheiding **97,0% → 97,7%**; binnenste tekst dichtbij **76,5% → 100%**; buitenste tekst gescheiden **75,8% → 100%**.
- De verbetering bij opgaven is in dezelfde richting zichtbaar in elk van de drie examens. Bij CV zitten de bovenranden al dicht bij het plafond; de duidelijkste winst zit bij de onderranden.
- De mediane absolute verschuivingen van opgavenfragmenten zijn per examen 38–75 px voor de bovenrand en 113–154,5 px voor de onderrand. CV-medianen zijn 0 px, maar de grootste afzonderlijke verschuivingen zijn 224 px (boven) en 205 px (onder). Een mediaan verbergt dus uitzonderingen.
- De gepaarde dekking is niet volledig: bij opgaven zijn 39 automatische en 50 handmatige fragmenten niet gematcht; bij CV is één automatische fragmentselectie niet gematcht. Trek de pixelindicatoren niet door naar niet-gematchte fragmenten.

### Voorlopige conclusie en beperkingen
- De pixelafgeleide kenmerken ondersteunen dat de definitieve docentgrenzen in deze drie examens de opgavenfragmenten veel strakker afbakenen dan de oorspronkelijke automatische voorstellen, zonder dat de eerste benodigde tekst verder van de grens komt te liggen.
- Bij CV waren de bovenranden al sterk; de docentgrenzen verbeteren vooral de onderrandafstand tot de eigen en aangrenzende tekst.
- Dit levert geen universele pixeloffset op en is geen onafhankelijke validatie van de automatische correctieroute: er zijn slechts drie onafhankelijke examens.
- De export is gemaakt met appversie 0.19.27, vóór 0.19.30 en 0.19.31. De opgeslagen kenmerken zijn dus niet opnieuw berekend met de huidige applicatieversie. Herhaal deze audit met een nieuwe analyse-export uit 0.19.31.
- Dit is een pixelafgeleide kenmerkentoets, geen volledige handmatige pixel-voor-pixel inspectie van iedere pagina. Tekstafstand gebruikt mede PDF-tekstregels; figuren, kaders en de inhoudelijke betekenis vragen zo nodig nog visuele controle.
- Geen detectorregels, visuele gewichten, drempels of offsetprofielen gewijzigd. Geen docentselecties, bronbestanden, synchronisatiegegevens of database-inhoud gewijzigd.

### Vervolg
1. Genereer na de praktijktest een nieuwe analyse-export met appversie 0.19.31 en herhaal exact dezelfde indicatorberekening op de zes betrouwbare vergelijkingen. Controleer eerst of de beeldhashes ongewijzigd zijn.
2. Bekijk daarna op hoge resolutie de grootste resterende afwijkingen, met prioriteit voor opgavenfragmenten met grote onderrandverschillen en de niet-gematchte contextgroepen. Beoordeel expliciet afsnijding van tekst/figuren, onnodige witruimte, paginawisselingen en overlap tussen context en vraag.
3. Verzamel bij nieuwe examens opnieuw de oorspronkelijke getoonde nulmeting én de definitieve docentgrenzen. Houd volledige examens als onafhankelijke testeenheid.
4. Houd de minimumdrempel van vijf voorbeelden uit drie onafhankelijke examens ongewijzigd. Pas geen automatische offsets toe op basis van deze drie examens.
5. PR #44 blijft draft en ongefuseerd totdat de gebruiker de relevante praktijktest heeft uitgevoerd en expliciet over samenvoegen besluit.


## 16. Historische werklog — controle beschikbaarheid 0.19.31-analyse-export in de ochtend (5 december 2026)

> Deze ochtendcontrole is ingehaald door de nieuwe synchronisatie van 5 december 2026 om 12:49 UTC; de actuele gegevens staan in §1–§6 en §17.

### Uitgevoerde controles
- De centrale handover en de leerdata-README zijn opnieuw gelezen op de actieve branch.
- De actuele `synced-data/sync-manifest.json` is gecontroleerd. De manifestblob is `920540009d44bea425ed3ec604acd43be10689f0`; het manifest vermeldt 3.538 bestanden.
- De manifestinventaris bevat als nieuwste handmatige analysepakket `analysis-20261204T201617898468Z.json` (bestandsgrootte 8.098.650 bytes; SHA-256 volgens manifest `ab352253f279c859adb98fedaaf292e581d43fd5400198466759a49c30fc82db`). De JSON is rechtstreeks gecontroleerd: `generated_at = 2026-12-04T20:16:17.898468+00:00` en `app_version = 0.19.27`.
- De bijbehorende leerdata-export heeft volgens hetzelfde manifest SHA-256 `f77202b35873d47f97cac9c65097e3eb4e609819416f8f6c86165519025c2253`. De diagnostiek bevestigt 13 examens in de export, 12 examens met alle inhoudelijke stappen afgerond en 189 historische feedbackrecords.
- Er staat geen analyse-export uit versie 0.19.31 in de manifestinventaris. De bestaande export is dus niet geschikt om de pixelplaatsingsaudit als actuele 0.19.31-meting te herhalen.
- De eerder vastgelegde pixelplaatsingsaudit blijft inhoudelijk bruikbaar als historische nulmeting/vergelijking, maar niet als validatie van de huidige 0.19.31-runtime.

### Besluit en ongewijzigde grenzen
- Geen automatische grensberekening herhaald met de oude export; daarmee zou ten onrechte de indruk kunnen ontstaan dat de kenmerken opnieuw door 0.19.31 zijn berekend.
- Geen detectorregels, visuele gewichten, drempels of offsetprofielen gewijzigd.
- Geen docentselecties, bronbestanden, synchronisatiegegevens, manifest, leerdata-export of database gewijzigd.
- De minimumdrempel van vijf voorbeelden uit minimaal drie onafhankelijke examens blijft ongewijzigd.
- PR #44 blijft draft en ongefuseerd.

### Eerstvolgende noodzakelijke stap
1. Voer de geïsoleerde Windows-praktijktest van versie 0.19.31 uit met `start-test.bat`.
2. Laat daarna vanuit die versie een nieuwe analyse-export genereren en synchroniseer die naar de actieve branch.
3. Controleer bij ontvangst eerst exporttijdstip, `app_version`, bron-/beeldhashes en volledigheid van de zes betrouwbare gepaarde vergelijkingen.
4. Herhaal pas daarna de pixelindicatoren. Ga vervolgens door met hoge-resolutiecontrole van de grootste afwijkingen en het afzonderlijke onderzoek van niet-gematchte contextfragmenten.

Deze registratie legt uitsluitend de controle van de beschikbare GitHub-data vast. Zij vervangt de Windows-praktijktest niet.


## 17. Werklog vervolg — nieuwe 0.19.31-leerdata, wel/niet-opties en gekoppelde analyse/synchronisatie (5 december 2026)

### Nieuwe synchronisatie en leerdata
- De gebruiker heeft een examen afgerond in versie 0.19.31, daarna de handmatige analyse uitgevoerd en de bestanden gesynchroniseerd.
- Nieuwe synchronisatie: batch 12/12, commit d764b861b3701273339861ee21b5bc03eee30e11, 5 december 2026 12:49:11 UTC.
- Nieuw analysepakket: analysis-20261205T124556858607Z.json, aangemaakt 12:45:56.858607 UTC met applicatieversie 0.19.31.
- De export bevat 199 historische feedbackrecords en 107 actuele reviews. De bevestigde dataset bevat 14 examens: 13 volledig en 1 gedeeltelijk (HAVO 2023 tijdvak 2). De synchronisatie bevat 16 imports; HAVO 2023 tijdvak 1 en HAVO 2025 tijdvak 1 zijn nog bron-only.
- Nieuw volledig verwerkt examen ten opzichte van de vorige handover: HAVO 2025 tijdvak 2, exam_key 6c725b2b6305bb4deb8d.

### Gevonden fout — gesloten wel/niet-vragen kregen kunstmatige A/B-opties
- In HAVO 2025 tijdvak 2, vragen 32 en 36, liet de analyse de vragen correct als gesloten classificeren en herkende zij gesloten antwoordvorm wel / niet.
- Het automatische voorstel bevatte daarnaast twee lege optieobjecten A en B. De docent heeft deze opties verwijderd; de definitieve opgeslagen review bevat daarom options = [].
- De oorzaak zat in detect_closed_answer_options(): het bekende paar wel/niet werd als een lijst antwoordalternatieven A/B teruggegeven, terwijl het alleen een gesloten antwoordvorm is.
- Dit is een deterministische interpretatiefout, geen patroon waarop de minimumdrempel voor statistisch grensleren van toepassing is. De twee voorbeelden komen bovendien uit één examen en gelden niet als twee onafhankelijke examens.

### Correctie in kandidaatversie 0.19.32
- detect_closed_answer_options() geeft voor wel / niet, wel/niet en wel of niet geen antwoordopties meer terug.
- detect_closed_answer_form() behoudt de antwoordvorm wel / niet; detect_question_type() blijft de vraag als gesloten classificeren.
- Expliciet aanwezige opties worden niet verwijderd. Bestaande tests voor echte A/B-meerkeuze en de zes A–F-combinaties bij HAVO 2024 tijdvak 2 vraag 26 blijven staan.
- Regressietests toegevoegd voor drie schrijfwijzen en de volledige analyse-uitkomst (gesloten, label bewaard, options = []).
- De codeversie is verhoogd naar 0.19.32. Windows-praktijktest voor deze kandidaatversie is nog niet uitgevoerd.

### Analyse en synchronisatie standaard gekoppeld
- De analyse-endpoint riep in 0.19.31 al start_background_sync() aan zodra GitHub is ingesteld. De synchronisatielaag plant bij een reeds lopende upload al een vervolgronde in via _sync_requested_again.
- De analyse-endpoint negeerde echter de boolean die start_background_sync() teruggeeft en rapporteerde onterecht altijd sync_started = true. De gebruiker kreeg daardoor geen onderscheid tussen direct gestart en in de wachtrij geplaatst.
- In 0.19.32 wordt de uitkomst expliciet gerapporteerd als sync_started, sync_queued, sync_scheduled en sync_error. De browser toont welk scenario plaatsvindt. Er wordt geen tweede parallelle upload gestart.
- De analyse blijft een expliciete gebruikersactie; zij wordt niet na iedere afzonderlijke examinstap automatisch opnieuw gedraaid. Zodra de gebruiker de analyse start, wordt de resulterende export bij een ingestelde GitHub-verbinding automatisch gesynchroniseerd.

### Nieuwe pixelplaatsingsanalyse uit 0.19.31
- De herhaling omvat 8 betrouwbare automatische-versus-handmatige afbeeldingen uit 4 onafhankelijke examens: VWO 2023 t1, HAVO 2024 t1, HAVO 2024 t2 en HAVO 2025 t2.
- Er zijn 377 exact gepaarde fragmenten: 201 opgaven en 176 CV. De nieuwe audit is vastgelegd in PIXEL-PLACEMENT-AUDIT-2026-12-05-0.19.31.md.
- Vraagfragmenten opgaven verbeteren sterk op brede witte scheiding, nabijheid van de eigen tekst en scheiding van tekst buiten het fragment. CV-vraagfragmenten waren aan de bovenrand al sterk; de onderranden verbeteren in tekstnabijheid en scheiding.
- Contextgroepen zijn afzonderlijk geanalyseerd: 25 exacte vraagnummermatches, waarvan 1 pagina-ongelijk en dus uitgesloten. De 24 pagina-uitgelijnde paren geven gemengde resultaten; 65 handmatige contextgroepen blijven zonder exacte automatische partner. De auditcode moet nog bronpaginamatches expliciet valideren.
- Hoogste prioriteit voor inhoudelijke controle: opgaven VWO 2023 t1 vraag 15 onderrand (−895 px), HAVO 2025 t2 vraag 23 onderrand (−831 px), HAVO 2024 t2 vraag 7 onderrand (−739 px), HAVO 2024 t1 vraag 13 onderrand (−925 px), en CV HAVO 2025 t2 vraag 44 onderrand (−918 px).
- Een delta is uitsluitend het verschil tussen automatische en docentgrens; de richting of grootte is geen inhoudelijk oordeel. Hoge-resolutiecontrole van tekst, figuren, kaders en de niet-gematchte contextgroepen is nog niet afgerond.
- Geen grensdetectorregels, visuele gewichten, drempels of offsetprofielen gewijzigd. De vijf-voorbeelden/ drie-examens-drempel blijft intact.

### CI-validatie en herstel van de Windows-rooktest (5 december 2026)
- Eerste CI-iteratie 47523335709: 396 Python-tests gedraaid; drie problemen gevonden in de nieuwe tests en de versiecontracten. De testproblemen zijn hersteld.
- Tweede CI-iteratie 47523503592: 396 Python-tests geslaagd; JavaScript-syntaxiscontrole en diagnose op het echte VWO-examen geslaagd. De Windows-starttest faalde daarna in `tools/repair-analysis-ui.ps1`: de procedure downloadde de actuele 0.19.32-bestanden, maar controleerde nog op versie 0.19.31 en de oude analyseknoptekst. De procedure stopte vóór het wijzigen van programmabestanden; er werd geen testpakket gebouwd.
- De herstelprocedure is daarna bijgewerkt om versie 0.19.32 en de nieuwe knoptekst te controleren en na installatie versie 0.19.32 te rapporteren. README en regressiecontracten zijn hiermee gelijkgetrokken.
- Definitieve CI-run **47523742395** op codecommit `06120c77800ad64bcb6c6fc6e2321738bd653bde`: volledig geslaagd.
  - **396 Python-tests:** geslaagd.
  - JavaScript-syntaxiscontrole: geslaagd.
  - Diagnose op VWO 2026 tijdvak 2: opgaven herkende alle **39 vraagstarts** en voerde 39 positieve vraagnummerpixelcontroles uit; voor het CV is de afzonderlijke pixelcontrole van vraag 28 positief. De diagnose-uitvoer claimt in deze run geen volledige 39/39-CV-startcontrole.
  - Windows-herstelprocedure: `HERSTEL GESLAAGD`, versie 0.19.32.
  - Windows-starttest: `start-test.bat` startte de echte applicatie op de geïsoleerde testbibliotheek; versiecontrole, OpenAPI-versie, lege bibliotheek, lokale analyse-API en download van het analysepakket geslaagd.
  - Draagbaar testpakket gebouwd en geüpload.
- Artifact: **`examenverwerker-0.19.32-test`**, ID `15934631405`, 904.471 bytes, SHA-256 `39d4fae7a20dfc0e448d8542a7918ff2cf05197af7d40eed8efd6454f3a16f45`. Download: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47523742395/artifacts/15934631405
- De Windows-rooktest gebruikte bewust geen GitHub-synchronisatieconfiguratie; ze controleert de geïsoleerde lokale analyseketen. De bestaande automatische analyse→GitHub-synchronisatie en wachtrij bij een lopende upload zijn apart met regressietests afgedekt. Een echte synchronisatie naar de gedeelde dataset is niet vanuit deze wegwerp-testbibliotheek uitgevoerd.

### Behoud en vervolg
- Geen bestaande docentselecties, bron-PDF's, synchronisatiebestanden, manifest of SQLite-brondatabase gewijzigd door de code-/documentatiewijzigingen.
- De nieuwste analyse-export en bestaande gesynchroniseerde dataset zijn alleen gelezen; zij zijn niet overschreven.
- PR #44 blijft open, draft en ongefuseerd. Niet mergen of publiceren zonder expliciete toestemming van de gebruiker.
- Eerstvolgende stap is de praktijktest van artifact 0.19.32 op de Windows-computer in een afzonderlijke testmap met `start-test.bat`. Configureer in deze wegwerp-testmap niet de GitHub-synchronisatie naar de gedeelde dataset: de lege testbibliotheek mag nooit de gedeelde examenbibliotheek overschrijven.
- Controleer HAVO 2025 tijdvak 2 vragen 32 en 36: vraagtype blijft gesloten, antwoordvorm `wel / niet`, en er verschijnen geen kunstmatige A/B-opties. Sla op, sluit de vraaganalyse, open opnieuw en controleer of de situatie behouden blijft.
- Controleer daarnaast een echte A/B-meerkeuzevraag en HAVO 2024 tijdvak 2 vraag 26: de zes expliciete A–F-opties plus antwoordvorm `aangeboren / verworven` moeten behouden blijven. Sla ook deze op en heropen ze.
- De CI bevestigt niet dat de programmaversie op de Windows-computer van de docent onafhankelijk is gevalideerd; die praktijktest blijft noodzakelijk.
- Daarna de grootste grensafwijkingen op hoge resolutie controleren en de 65 niet-gematchte contextgroepen afzonderlijk onderzoeken. De bronpaginacontrole in de contextaudit is nog handmatig; geen context- of vraaggrensregels wijzigen voordat dat onderzoek en de regressietests overtuigend zijn.




## 18. Werklog vervolg — normale gebruikersupdate 0.19.32 (5 december 2026)

- De gebruiker heeft expliciet aangegeven geen afzonderlijk testpakket of testprocedure te willen ontvangen. Gewenst is een normale programmaupdate; de gebruiker beoordeelt de werking tijdens het gewone gebruik en meldt eventuele problemen.
- De functionele correcties uit 0.19.32 blijven ongewijzigd: wel/niet blijft een gesloten antwoordvorm zonder kunstmatige A/B-opties; expliciete meerkeuzeopties blijven behouden; de analyseactie start of plant de synchronisatie automatisch in en rapporteert de werkelijke status.
- De CI-workflow is aangepast om na dezelfde technische controles een normale portable update aan te bieden als artifact **examenverwerker-0.19.32** in plaats van **examenverwerker-0.19.32-test**.
- Het updatepakket bevat de programmabestanden en de gewone `start.bat`; de aparte `start-test.bat` wordt niet opgenomen. Examenbestanden, `synced-data`, lokale database-/runtimegegevens en persoonlijke GitHub-synchronisatie-instellingen blijven buiten het pakket.
- De README beschrijft dat de applicatie eerst gesloten moet worden, dat de programmabestanden in de bestaande programmamap worden bijgewerkt en dat lokale data- en synchronisatiebestanden ongemoeid blijven. De gewone startprocedure blijft `start.bat`.
- De startmelding is verduidelijkt: 0.19.32 is de portable Windows-versie en niet uitsluitend een testversie.
- De eerste CI-run na de omschakeling vond één verouderde contracttest die nog expliciet de oude naam `examenverwerker-0.19.32-test` verwachtte. De README en deze regressieasserties zijn aangepast aan de normale artifactnaam en de uitsluiting van `start-test.bat`; dit was een documentatie-/packagingcontract, geen fout in de applicatielogica. De nieuwe CI-run moet deze correctie nog bevestigen.
- Tijdens controle van de workflow is een achtergebleven artifact-pad met de oude naam `examenverwerker-0.19.32-test` gevonden. Dit is vóór de nieuwe build gecorrigeerd naar dezelfde normale mapnaam `examenverwerker-0.19.32`; de uploadstap wijst nu naar die map.
- De wijziging is uitsluitend packaging/documentatie; er zijn geen detectoren, leeralgoritmen, examens, docentselecties, gesynchroniseerde leerdata of databases gewijzigd.
- De CI-workflow wordt door de commits op deze branch opnieuw uitgevoerd. Het normale update-artifact is pas beschikbaar nadat de nieuwe workflowrun succesvol is afgerond; tot dat moment mag geen downloadlink als gereed worden gepresenteerd.
- PR #44 blijft open, draft en ongefuseerd. Er is niets naar `main` samengevoegd of uitgerold.

### Vervolg
1. Controleer de nieuwe workflowrun op de branch en bevestig dat het artifact `examenverwerker-0.19.32` is aangemaakt.
2. Geef de gebruiker uitsluitend de normale update en de korte bijwerkstappen; vraag niet om een aparte testprocedure.
3. Wacht op gebruikservaring. Onderzoek eventuele gemelde fouten op basis van de normale gebruiksdata en de gesynchroniseerde leerdata, zonder bestaande docentbeslissingen te overschrijven.



## 19. Werklog vervolg — leerverbeteringen uit HAVO 2025 tijdvak 2 (5 december 2026)

### Bron en controle van de nieuwste leerdata
- De actuele branch is opnieuw gecontroleerd aan de hand van `synced-data/sync-manifest.json`, blob SHA `ca16a64cd4f6561d8d4df96f971859541c206223`, met 3.816 bestanden en 16 examenmappen.
- De leidende synchronisatie blijft commit `d764b861b3701273339861ee21b5bc03eee30e11`, batch 12/12, 5 december 2026 12:49:11 UTC.
- De bevestigde leerdata-export is `synced-data/learning/examenverwerker-leerdataset.json`, 14 examens en 199 historische feedbackrecords.
- De nieuwste analyse-export is `synced-data/learning-analysis/analysis-20261205T124556858607Z.json`, gegenereerd op 5 december 2026 12:45:56 UTC met appversie 0.19.31. De analyse-export is bewijsmateriaal uit de vorige applicatieversie; hij wordt niet voorgesteld als een 0.19.32-meting.
- Het nieuwste volledig verwerkte examen in deze dataset is **HAVO 2025 tijdvak 2**, exam_key `6c725b2b6305bb4deb8d`, 44 vragen, opgaven-PDF SHA-256 `d06cfba3a29127517b63bf855c36e0156b819d115cfb58b39fcb983750a03da9`, CV-PDF SHA-256 `5198bb0b2df5053f68bc4d8c406d135d0b1da830e2a8ad834c25ec3b74d01dbc`.

### Wat dit examen leert over de bestaande herkenning
- Vraaganalyse: alle 44 vragen zijn door de docent beoordeeld. De opgeslagen feedback telt 2 vraagtypecorrecties, 5 optiecorrecties/optietekstcorrecties, 0 maximumscorecorrecties en 0 correcties op de aanwezigheid van een gesloten antwoordvorm.
- **Vraag 4:** de automatische analyse stelde `open` voor en vond geen opties. De docent stelde `meerkeuze` vast met vier afbeeldingsopties A–D. De bronafbeelding toont vier schema's bij de vraagformulering "Welke afbeelding ...?". Dit is een herhaalbaar structureel signaal voor visuele optiedetectie.
- **Vraag 7:** de automatische analyse stelde `open` voor en vond geen opties. De docent stelde `meerkeuze` vast met vijf breukopties: A 1/4, B 1/3, C 1/2, D 2/3 en E 3/4. In de bronafbeelding staan teller en noemer verticaal boven/onder de breukstreep. De PDF-tekstextractie kan deze als afzonderlijke regels teruggeven.
- **Vraag 17:** er is een optie-/optietekstcorrectie vastgelegd bij een antwoordtabel met twee kolommen (diffusie-afstand en factor). De bewaarde leerexport bevat om privacy- en omvangredenen alleen de wijzigingsvlaggen en structuur, niet de automatische of definitieve antwoordteksten. Dit is daarom een vervolgcasus voor visuele/PDF-tekstcontrole; er is nog geen algemene tabelregel aangepast.
- **Vragen 32 en 36:** de oude 0.19.31-baseline classificeerde beide correct als gesloten, maar leverde kunstmatige lege A/B-opties naast antwoordvorm `wel / niet`. De definitieve docentbeslissing had geen A/B-opties. De reeds ontwikkelde correctie in 0.19.32 laat deze antwoordvorm gesloten en levert geen kunstmatige opties.
- Vragen 5, 29 en 39 bevestigen dat een herhaalde juist/onjuist-beoordeling een gesloten vraagvorm is. Vraag 41 bevestigt dat een gesloten antwoordvorm zoals `meer / minder` naast echte A–D-combinatieopties kan bestaan. Verwijder expliciete combinatieopties dus niet alleen omdat een gesloten label is herkend.
- De antwoordcontrole omvat 44 vragen; de opgeslagen controle meldt geen vraagtypecorrecties, antwoordtekstcorrecties of scoreverschillen in de CV-antwoorden. De relaties/scorekoppelingen zijn zonder ontbrekende of extra CV-koppelingen en zonder scoremismatches afgerond.

### Vraagstartleren: positieve onafhankelijke bevestiging
- HAVO 2025 tijdvak 2 leverde 74 kandidaat-vraagstarts op: 44 geaccepteerd en 30 afgewezen.
- Bij alle 74 kandidaten was het bestaande leerprofiel actief. De kandidaten bevatten bewijs uit 500 voorbeelden en 12 onafhankelijke examens; dit examen fungeert dus als een nieuwe, dertiende onafhankelijke controle voor die rangschikking.
- Alle 30 afgewezen kandidaten kregen `learning_suspect=true`; geen van de 44 geaccepteerde kandidaten kreeg die markering. Alle 30 afgewezen kandidaten hadden ook een sequence warning. Er waren 4 geaccepteerde kandidaten met een duplicate-number-indicator, maar geen sequence warning.
- Dit is een sterke bevestiging dat de bestaande leerlaag verdachte subvragen/nummerherhalingen goed lager rangschikt zonder ze automatisch te verwijderen of vraagstarts automatisch goed te keuren. Geen drempel of detectorregel aangepast.

### Fragment- en contextfeedback uit dit examen
- Opgaven: 44 vraaggrenzen beoordeeld; 67 definitieve stitched selecties tegenover 66 in de getoonde automatische baseline. De betrouwbare automatische baseline en de definitieve review verwijzen naar dezelfde lange afbeeldinghash.
- Correctievoorschrift: 44 vraaggrenzen beoordeeld; 44 automatische en 44 definitieve selecties, met dezelfde lange afbeeldinghash.
- Contexten: 23 definitieve contextgroepen; slechts 6 daarvan hebben een exact gekoppelde automatische baseline. De overige 17 zijn handmatige referenties en mogen niet als automatische grenscorrecties worden geteld.
- De opgaven-vraaggrenzen bevatten enkele grote individuele verschuivingen (onder meer vraag 2 bovenrand +371 px en vraag 6 onderrand −464 px). Dit bevestigt dat gemiddelden of een universele offset ongeschikt zijn. Bekijk zulke uitschieters inhoudelijk, maar gebruik één examen niet om een algemeen profiel te wijzigen.
- De minimumdrempel van vijf vergelijkbare voorbeelden uit ten minste drie onafhankelijke examens blijft ongewijzigd. Contextgroepen zonder aantoonbaar vergelijkbare automatische baseline blijven uitsluitend handmatige visuele referenties.

### Codeverbeteringen aangebracht op basis van deze bevindingen
- In `examenverwerker/0.19/examenverwerker/question_analysis.py` is herkenning van gestapelde breukopties toegevoegd. Alleen wanneer minimaal twee opeenvolgende labels vanaf A aanwezig zijn en ieder labelblok precies twee geldige teller/noemer-getallen bevat, wordt de breukoptie samengevoegd (bijvoorbeeld `1/4`). Dit voorkomt dat willekeurige losse getallen als breuken worden geïnterpreteerd.
- `_should_run_option_ocr()` herkent nu ook meerdere opeenvolgende losse A–F-labels op eigen regels als OCR-aanwijzing. Dit dekt PDF-layouts waarin de letter en de optie-inhoud als aparte tekstobjecten zijn opgeslagen.
- De vraagformuleringen "welke afbeelding", "welke grafiek", "welke tekening", "welk schema" en "welk diagram" gelden als meerkeuzesignaal.
- Wanneer zo'n expliciete visuele vraag nog geen twee tekstopties heeft, gebruikt de analyse de bestaande `detect_visual_answer_options()` als voorstel. Alleen 2–6 gevonden uitsneden worden als afbeeldingsopties A–F toegevoegd. De reden meldt expliciet dat de volgorde moet worden gecontroleerd. De docent blijft iedere optie en de volgorde beoordelen; niets wordt automatisch goedgekeurd.
- Nieuwe regressietests: `tests/test_question_analysis_exam_cases.py` met vier gevallen: gestapelde breuken, OCR-trigger bij losse A–E-labels, afbeeldingsopties bij "Welke afbeelding ...?" en behoud van wel/niet als gesloten vorm zonder A/B.
- README en CHANGELOG zijn bijgewerkt. De pakketversie blijft voorlopig 0.19.32; de codewijzigingen worden meegenomen in de eerstvolgende geslaagde normale updatebuild. De normale updateworkflow blijft gericht op artifact `examenverwerker-0.19.32`, niet op een afzonderlijk testpakket.
- Codecommit `a167681d99331d5b94a181c9f76bb8d1cff39454`; regressietestcommit `5840bd9ef5af4e26efc99e0bfcb58bb584828a7a`; README-commit `79708b0dfb148a135bc6c9c2fed0c7d04b1a223c`; CHANGELOG-commit `6757b2a0b74b46ffcca16b3780760f4c9019ee5b`. Deze commits staan op de actieve ontwikkelbranch.

### Validatie en grenzen
- De volledige Python-testset (401 tests), JavaScript-syntaxcontrole en diagnose van het bestaande VWO-examen zijn geslaagd in workflowrun 47569566937 op commit `bfad2e52d8c7d3985458aef23bbac589c59143a1`. De Windows-startcontrole en normale updatebuild moeten eveneens succesvol afronden voordat een update als gereed geldt.
- De vorige analyse-export en de gesynchroniseerde examens zijn alleen gelezen. Er zijn geen bron-PDF's, docentselecties, feedbackrecords, stitched afbeeldingen, SQLite-data, sync-manifest of leerdataset gewijzigd.
- Er zijn geen algemene grensoffsets, vraagstartdrempels of automatische goedkeuringsregels aangepast.
- De nieuwe visuele afbeeldingsherkenning is een voorstelgenerator, geen garantie dat ieder gevonden beeld een antwoordoptie is. Controle van aantal, volgorde en inhoud blijft noodzakelijk.
- PR #44 blijft open, draft en ongefuseerd. Niet mergen of publiceren zonder expliciete toestemming van de gebruiker.

### Vervolg
1. Controleer de nieuwe CI-run inclusief de vier regressietests, de bestaande 396 tests, JavaScript-controle, examendiagnose en normale Windows-updatebuild.
2. Als de echte visuele helper op de opgeslagen HAVO 2025-2 vraag 4 niet vier bruikbare uitsneden oplevert, pas dan de segmentatie aan op basis van die bronafbeelding; laat geen ruwe figuurdetector onbegrensd op alle vragen draaien.
3. Onderzoek vraag 17 als aparte tweekoloms-combinatietabelcasus en verzamel vergelijkbare voorbeelden uit andere onafhankelijke examens voordat de optieparser generiek wordt aangepast.
4. Houd de vraagstartleerlaag rangschikkend en niet-autoriseren; behoud de minimumdrempel voor grensprofielen en laat docentbeslissingen altijd leidend.


## 20. Werklog vervolg — visuele optieherkenning op echte vraag 4 gevalideerd (5 december 2026)

- De eerste regressietest op de echte bronafbeelding van HAVO 2025 tijdvak 2 vraag 4 toonde aan dat de bestaande visuele detector vijf uitsneden terug gaf in plaats van de vier door de docent bevestigde antwoordopties.
- De eerste diagnostische run legde de vijf begrenzingen vast: `[126,52,648,114]`, `[66,127,621,171]`, `[126,168,454,318]`, `[126,334,232,407]` en `[291,334,398,407]`. De eerste twee waren brede tekststroken; de bovenste twee diagrammen waren samengevoegd tot één brede uitsnede.
- Een eerste filter op de beeldverhouding verwijderde de twee tekststroken, maar liet drie uitsneden over doordat de bovenste twee diagrammen nog samengevoegd waren.
- De definitieve segmentatieverbetering doet daarom drie dingen: (1) de kolomprojectie gebruikt een iets lager meetvenster bij hoge beeldbanden, zodat de vraagzin boven de antwoordfiguren de x-projectie niet verbindt; (2) een brede regio wordt alleen als mogelijke samenvoeging gesplitst wanneer deze meer dan 2,2 maal de mediane breedte van de andere kandidaten heeft; (3) de splitsing wordt geplaatst op het diepste verticale witdal in het centrale deel van die regio. Brede, gelijkmatige grafieken worden niet op basis van breedte alleen gesplitst.
- De echte bronafbeelding van vraag 4 levert nu precies vier uitsneden op. De integratietest controleert ook dat de analyse die vier uitsneden als afbeeldingsopties A–D voorstelt en expliciet meldt dat de volgorde moet worden gecontroleerd.
- De eerste 4 regressietests draaiden in 400 tests succesvol. De extra echte-afbeeldingstest verhoogde de suite naar 401. Twee tussenruns faalden bewust op de nieuwe regressietest (5 uitsneden, daarna 3 uitsneden); na de segmentatiecorrectie slaagden alle 401 tests en de JavaScript-controle in workflowrun `47569566937` op commit `bfad2e52d8c7d3985458aef23bbac589c59143a1`.
- De teststap, JavaScript-controle en VWO-diagnose zijn alle drie geslaagd in workflowrun `47569566937`. De Windows-startcontrole van die run was bij de laatste controle nog bezig; het normale updateartifact is dus nog niet als gereed bevestigd.
- Relevante codecommits: `9196495f77c7bb4f90a00968ab21a2a1ff79570a` (tekstbanden en kolomprojectie), `c4cf0c922b074c58619f4b0a3d2f8c33e3f73680` (lager projectievenster) en `bfad2e52d8c7d3985458aef23bbac589c59143a1` (splitsen van brede samengevoegde regio's).
- De wijzigingen zijn alleen herkenningsvoorstellen. Er is geen automatische goedkeuring, geen aanpassing aan docentfeedback en geen wijziging aan bestaande examenbestanden. De test gebruikt de reeds gesynchroniseerde originele vraagafbeelding; die is niet aangepast.
- De handover zelf is bijgewerkt nadat de code- en testcommits zijn gemaakt. PR #44 blijft open, draft en ongefuseerd.

### Vervolg
1. Laat de huidige workflowrun afronden en controleer ook de VWO-diagnose, Windows-startcontrole en normale updateartifact.
2. Bekijk bij een toekomstige import of de visuele optievoorstellen op andere diagram-/grafiekvragen correct blijven; deze specifieke layout is nu afgedekt door de echte-afbeeldingstest, maar is geen bewijs voor iedere lay-out.
3. Onderzoek de tweekolomsopties van HAVO 2025 tijdvak 2 vraag 17 apart; pas de tekstparser pas generiek aan wanneer vergelijkbare onafhankelijke voorbeelden zijn gevonden.
4. Houd docentcontrole verplicht voor optie-inhoud en volgorde.

## 21. Werklog vervolg — bronpagina-validatie bij automatische grensvergelijking (5 december 2026)

### Aanleiding en gecontroleerde fout
- De pixelplaatsingsaudit van 5 december 2026 koppelde contextfragmenten op documenttype en exacte vraagnummerverzameling. De bronpagina's waren nog geen voorwaarde voor een automatische-versus-handmatige pixelvergelijking.
- Daardoor werd één van de 25 exact gekoppelde contextgroepen ten onrechte als vergelijkbaar meegeteld: HAVO 2024 tijdvak 1, contextvragen 24–25. De automatische grens lag op bronpagina 13 en de docentgrens op bronpagina 12.
- Dit is een audit-/vergelijkingsfout. Het verandert niets aan de door de docent opgeslagen selectie en is geen aanwijzing dat de fragmentdetectie zelf fout is.

### Aangebrachte wijziging op de actieve branch
- In `examenverwerker/0.19/examenverwerker/visual_boundary_audit.py` is `_selection_page_signature()` toegevoegd. Deze registreert afzonderlijk de bronpagina('s) van de boven- en onderrand.
- `_compare_selections()` controleert nu, wanneer de audit wordt uitgevoerd, of zowel de boven- als de onderrand van automatische en handmatige selectie op dezelfde bronpagina('s) liggen.
- Een fragmentpaar met verschillende bronpagina's wordt niet als pixelvergelijking gebruikt. Een paar waarvan de pagina niet betrouwbaar kan worden vastgesteld, wordt apart als niet-verifieerbaar geregistreerd.
- De audit rapporteert nu ook `page_mismatch_fragment_count`, `page_unverified_fragment_count` en per ongeldige koppeling de automatische en handmatige pagina-indeling.
- De productie-audit geeft de beschikbare pagina-indeling expliciet door. Zonder bruikbare paginametadata ontstaat dus geen schijnbaar geldige pixelvergelijking.
- De exacte fragment-/vraagnummermatching blijft bestaan; deze wijziging introduceert geen ruimere fuzzy matching en verandert geen offset-, similariteits- of minimumdrempels.

### Regressietests toegevoegd
- Verschillende bronpagina's: niet vergelijken en expliciet als mismatch registreren.
- Dezelfde bronpagina's: de vergelijking blijft geldig.
- Fragment dat over twee pagina's loopt: zowel boven- als onderrandpagina moeten overeenkomen.
- Ontbrekende paginametadata: niet vergelijken en als niet-verifieerbaar registreren.
- Aanroep zonder paginametadata behoudt de bestaande compatibiliteit voor eventuele niet-auditgebruikers van de helper.

### Commits en validatiestatus
- Codecommit: `f9eb2e9704d83e5ba180e73888ddeb4ae3bcaa55`.
- Testcommit: `f8bcf5d33259a9ea6709d254eb1aa2cb498d33d0`.
- Beide commits staan op `bouw/examenverwerker-0.19-voorzichtig`; er is niets naar `main` samengevoegd.
- GitHub Actions-run `47571134553` is volledig geslaagd: **406 Python-tests**, JavaScript-syntaxiscontrole, diagnose op het echte VWO-examen, Windows-startcontrole en normale updatebuild zijn allemaal succesvol. Het normale portable updateartifact heet `examenverwerker-0.19.32`, artifact-ID `15954726289` (920.762 bytes). De update is beschikbaar via [de geslaagde workflowrun](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47571134553). Er is geen testpakket aangeboden.

### Ongewijzigd en vervolg
- Geen bron-PDF's, stitched afbeeldingen, docentselecties, feedbackrecords, sync-manifest, leerdata-export of SQLite-brondatabase gewijzigd.
- Geen vraagstart-, vraagtype-, optie-, fragmentdetectie- of offsetprofielen aangepast. Er is uitsluitend een foutieve vergelijking in de analyse/audit afgeschermd.
- De bestaande analyse-export van 5 december 2026 blijft historisch en ongewijzigd. De nieuwe bronpaginacontrole geldt pas voor een volgende analyse-export.
- Na succesvolle CI moet een nieuwe analyse-export deze controle benutten. Controleer dan expliciet of de HAVO 2024 tijdvak 1-contextgroep 24–25 niet langer in de pixelvergelijking meetelt.
- De 65 eerder niet exact gekoppelde contextgroepen en de overige grote uitschieters blijven inhoudelijke vervolgcasussen. Er is nog geen onderbouwing om contextoffsets of detectiedrempels te veranderen.

## 22. Werklog vervolg — contextgroeprelaties buiten exacte matches onderzocht (5 december 2026)

### Read-only vervolgscan van de bestaande pixel-audit
- De scan gebruikt uitsluitend de opgeslagen automatische nulmetingen en docentselecties uit de analyse-export van 5 december 2026. Er zijn alleen de vier opgavenafbeeldingen gebruikt waarvoor een betrouwbare, destijds getoonde automatische baseline met exact overeenkomende stitched-imagehash beschikbaar is: VWO 2023 tijdvak 1, HAVO 2025 tijdvak 2, HAVO 2024 tijdvak 2 en HAVO 2024 tijdvak 1.
- In deze vier examens zijn 80 automatische en 92 handmatige contextgroepen opnieuw gegroepeerd op selectie-ID, vraagnummerverzameling en de afzonderlijke bronpagina's van boven- en onderrand.
- Er zijn 24 exacte contextgroepmatches waarbij zowel de volledige vraagnummerverzameling als de bronpagina-indeling overeenkomt.
- Van de overige 68 handmatige groepen hebben er 56 ten minste één automatische kandidaat met overlappende vraagnummer(s) én dezelfde boven-/onderrandpagina-indeling. Acht handmatige groepen hebben geen enkel overlappend vraagnummer; bij vier andere overlapt de vraagnummerverzameling wel, maar verschilt de bronpagina-indeling.
- Zes handmatige groepen hebben meer dan één automatische kandidaat op dezelfde pagina-indeling. Omgekeerd zijn 17 automatische groepen gekoppeld aan meer dan één handmatige groep. Dat zijn aanwijzingen voor mogelijke splitsingen, samenvoegingen of gedeeltelijke contextgroepen; het zijn nadrukkelijk geen gevalideerde fouten.
- Drie concrete kandidaten voor visuele controle: HAVO 2025 tijdvak 2 handmatige contextvragen 26–27 tegenover automatische groepen 26 en 27; HAVO 2024 tijdvak 2 handmatige contextvragen 6–7 tegenover automatische groepen 6 en 7; HAVO 2024 tijdvak 1 handmatige contextvragen 11–12 tegenover automatische groepen 11 en 12. In die gevallen dekken de automatische deelgroepen samen de volledige handmatige vraagnummergroep.
- Andere relaties zijn gedeeltelijk of dubbelzinnig. Voorbeeld: een automatische contextgroep kan tegelijk overlappen met een brede en een smallere docentgroep. Een simpele overlapmatch mag daarom nooit als pixelpaar of als automatische correctie worden gebruikt.

### Betekenis en vervolg
- De 65 eerder gemelde niet-exact gekoppelde contextgroepen zijn niet één homogene categorie. Een deel heeft geen vraagnummeroverlap, een deel lijkt op een groepssplitsing/samenvoeging, en een deel vraagt om controle van de bronpagina's.
- De bronpagina-validatie uit §21 voorkomt nu dat een exact genummerde maar op een andere bronpagina liggende groep pixelmatig meetelt.
- Volgende inhoudelijke stap: bouw desgewenst een aparte diagnostiek voor contextgroeprelaties met expliciete labels voor exact, mogelijke splitsing, mogelijke samenvoeging, gedeeltelijke overlap, pagina-mismatch en geen overlap. Houd deze relaties gescheiden van grensoffsets; laat de docent de visuele inhoud bevestigen.
- Geen detectieregels, contextindeling, pixeloffsets, drempels of docentselecties gewijzigd. Deze scan is uitsluitend analytisch en read-only.

## 23. Werklog vervolg — genummerde classificatievraag HAVO 2025 tijdvak 1, vraag 19 (6 december 2026)

### Bron en status van de casus
- De gebruiker meldde dat de automatische vraaganalyse deze vraag als `open` voorstelde, terwijl de opdracht een gesloten classificatievraag is.
- De casus is herkenbaar als **HAVO 2025 tijdvak 1, vraag 19**. De gesynchroniseerde afbeelding staat op `synced-data/exams/a48e776ab50b1fb414a3/derived/opgaven_fragments/selected-question-19-04c0534f3a5e.png`, SHA-256 `159b05ff955911774d263cbadd068c7fddf593d66688127626c164dd50c87ad2`.
- De afbeelding vraagt om de kenmerken 1–3 toe te delen aan één van twee categorieën: **geslachtelijke voortplanting** of **ongeslachtelijke voortplanting**. Er zijn dus twee gesloten antwoordcategorieën, geen vrij te formuleren antwoord.
- Het HAVO 2025-tijdvak-1-examen is op dit synchronisatiemoment nog gedeeltelijk verwerkt: metadata, vraagstarts en opgavenfragmenten zijn afgerond; `opgaven_analyse` staat nog op pending. De casus is door de gebruiker gemeld, maar de vraagtypecorrectie staat nog niet als afgeronde docentfeedback in de leerdata-export. Schrijf deze daarom niet als opgeslagen leerfeedback weg.

### Oorzaak in de bestaande detector
- `detect_closed_answer_options()` bevatte vaste vormen zoals juist/onjuist, wel/niet, periode a/periode b en aangeboren/verworven.
- De constructie waarbij de leerling per genummerd kenmerk een categorie achter de vraag moet noteren, werd niet als antwoordvorm herkend wanneer beide categorieën een gedeeld zelfstandig naamwoord gebruiken.
- De huidige vraagtypeherkenning viel daardoor terug op `open`.

### Aangebrachte herkenning in kandidaatversie 0.19.33
- In `question_analysis.py` is `_detect_classification_answer_options()` toegevoegd.
- Deze helper vereist zowel een expliciete genummerde/invulgerichte instructie (bijvoorbeeld `noteer erachter`) als een categorierelatie met `bij ... of bij ... hoort`, `past` of een overeenkomstige vorm.
- Bij een gedeeld zelfstandig naamwoord worden beide volledige categorieën opgebouwd. Voor deze casus zijn dat `geslachtelijke voortplanting` en `ongeslachtelijke voortplanting`.
- De twee categorieën worden als gesloten antwoordopties A en B voorgesteld, zodat de bestaande antwoordvorm- en reviewinterfaceketen ze kan tonen. De detector bepaalt niet welk kenmerk bij welke categorie hoort.
- Gewone beschrijvende teksten over het verschil tussen geslachtelijke en ongeslachtelijke voortplanting worden niet gesloten op basis van alleen die woorden.

### Regressietests
- De echte vraagformulering is als test toegevoegd: verwacht vraagtype `gesloten`, antwoordvorm `geslachtelijke voortplanting / ongeslachtelijke voortplanting` en twee antwoordcategorieën.
- Een tweede genummerde categorieopdracht zonder gedeeld zelfstandig naamwoord (`meiose` tegenover `mitose`) is toegevoegd.
- Drie negatieve voorbeelden controleren dat beschrijvende uitlegvragen over voortplanting open blijven.
- Codecommit: `288115d9b9f14c0f725c0df9bd046af0a4580aed`.
- Testcommit: `6c8885af27f5024e6693378b4d96432101a6a9cc`.

### Releasekoppeling en validatie
- Kandidaatversie verhoogd naar **0.19.33**. De versieaanduiding, Windows-rooktest, startbestanden, herstelprocedure, versiecontracttests, README, changelog en normale updateworkflow zijn mee bijgewerkt.
- Release-/contractcommits: `6cc1303fb6df6a1f5111d9e7af798b68e8b23d41`, `4cb3dabc4146df6638d0586addfd6f603be21b81`, `a632b16311d24b26be5c9b21af1427d9a46efbcf`, `9929da0efc68c5a9c8cbdfcfa36e4cbda4891e4b`, `82405d3308312d79fbdf60a5d206e7da1c60bc78`, `7bb540efec484d962ef2d057e60b086e88217c23`, `562ab80425372abefc6c16fd3d08eaa634d0dee0`, `e3ce4c6f27c0d51d99744cd84908952806cd3a02`, `0e633be54ef81ac4d592cc49f47b1bbe3db38c8a`, codecorrectie `bd05d3b67b401d6533c1fb8b73cdc44ba1caafe8`, versiecontractcorrectie `90eba26618576533acc5c8c23db221ac70fa79bd` en laatste contractcorrectie `ed3b8d6f836102f6545274ed358950025b811104`.
- De eerste CI-runs brachten twee echte testproblemen aan het licht: een optioneel lidwoord kon als tweede categorie worden gelezen (bij meiose/mitose), en twee versiecontractasserties bevatten nog de oude 0.19.32-regex. De helper is aangepast zodat `de`, `het` en `een` nooit als categorie worden opgevoerd; de versieasserties zijn bijgewerkt naar 0.19.33.
- Definitieve GitHub Actions-run **47698248328** is volledig geslaagd:
  - **409 Python-tests** geslaagd in 9,509 seconden; de drie nieuwe classificatieregressietests zijn alle geslaagd.
  - JavaScript-syntaxiscontrole: geslaagd.
  - Diagnose op het echte VWO 2026 tijdvak 2-examen: geslaagd, inclusief 39 vraagstarts en 39 positieve vraagnummer-pixelcontroles.
  - Windows-startcontrole: geslaagd; de herstelprocedure, versie 0.19.33, geïsoleerde lokale analyse-API, OpenAPI-versie en lege testbibliotheek zijn gecontroleerd.
  - Normale Windows-update gebouwd en gepubliceerd als artifact **`examenverwerker-0.19.33`**, ID `16008476332`, **927.447 bytes**. Download via [de geslaagde workflowrun](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47698248328).
- Op verzoek is geen afzonderlijk testpakket gemaakt. Het normale updatepakket bevat programmabestanden en `start.bat`, maar geen examens, gesynchroniseerde leerdata, lokale database of persoonlijke synchronisatie-instellingen.
- PR #44 blijft open, draft en ongefuseerd. De werkbranch-head bij deze release is `ed3b8d6f836102f6545274ed358950025b811104`; er is niets naar `main` samengevoegd.
- Geen bron-PDF, opgeslagen docentselectie, bestaande feedbackrecord, SQLite-database of gesynchroniseerde examenafbeelding is aangepast. De nieuwe helper verandert alleen herkenningsvoorstellen; de docent blijft de classificatie en alle antwoordkeuzes controleren.


## 24. Werklog vervolg — stap 3 vraagfragmenten, HAVO 2025 tijdvak 1 en definitieve paginagrensbewaking (6 december 2026)

### Nieuwe verwerking en bronbeeld
- De nieuwste verwerking is **HAVO 2025 tijdvak 1**, exam_key `a48e776ab50b1fb414a3`. Dit examen is volledig verwerkt met alle 15 inhoudelijke workflowstappen afgerond.
- De lange opgavenafbeelding is **745 × 16.389 pixels**, met 19 bronpagina's (zichtbare stitched-paginanummers 2 t/m 20; de voorpagina zit niet in de stitch).
- Bronbestand: `synced-data/exams/a48e776ab50b1fb414a3/derived/opgaven_stitched/exam-long.png`.
- SHA-256: `df7c8362237bf80f038ef1709acaa7538652cf95121afaada465455812dfdb06`.
- De docentreview bevat 48 vraagfragmenten en 21 contextfragmenten. Van die contextfragmenten waren er 8 gekoppeld aan een getoonde automatische nulmeting; 13 zijn uitsluitend handmatige visuele referenties.
- Alle grensposities zijn beoordeeld in het coördinatenstelsel van de volledige lange afbeelding, met afzonderlijke mapping terug naar de oorspronkelijke bronpagina. Gebruik geen losse paginacoördinaten alsof het absolute stitchposities zijn.

### Bevinding bij de zeven problematische automatische vraagfragmenten
De audit laat 72 automatische fragmenten tegenover 69 docentfragmenten zien (48 vragen + 21 contexten). Er zijn 49 vergelijkbare fragmenten, 20 niet exact gekoppelde docentfragmenten en 7 bronpaginamismatches.

In alle zeven mismatches stond de automatische bovenrand op dezelfde bronpagina als de docentgrens, maar liep de automatische onderrand door naar de volgende bronpagina:
- Vraag 4: automatische onderrand p4; docentonderrand p3.
- Vraag 7: automatisch p5; docent p4.
- Vraag 10: automatisch p6; docent p5.
- Vraag 25: automatisch p12; docent p11.
- Vraag 34: automatisch p15; docent p14.
- Vraag 35: automatisch p16; docent p15.
- Vraag 45: automatisch p20; docent p19.

Op de volgende pagina stond bij alle zeven een afzonderlijk contextvoorstel voor de volgende vraag(groep), bijvoorbeeld context vóór vraag 5 na vraag 4 en context vóór vraag 46 na vraag 45. Het verlengde automatische vraagfragment liep door dat contextblok heen.

De gematchte, bronpagina-gelijke fragmenten hebben in dit examen een mediane topdelta van -37 pixels en een mediane bottomdelta van 0 pixels. Dit is geen universele pixelcorrectie: de zeven pagin mismatches zijn niet in die mediaan opgenomen en individuele grenzen verschillen. Gebruik deze mediaan niet als globale offset.

### Controle over meerdere onafhankelijke examens
Dezelfde foutvorm is gevonden in vijf onafhankelijke examenbestanden:
- VWO 2023 tijdvak 1: 18 automatische vraagfragmenten.
- HAVO 2025 tijdvak 2: 9.
- HAVO 2025 tijdvak 1: 7.
- HAVO 2024 tijdvak 2: 15.
- HAVO 2024 tijdvak 1: 18.
- Totaal: **67 automatische vraagfragmenten** met een onderrand op een volgende bronpagina.
- In **59 van de 67** gevallen is op de volgende pagina ook een afzonderlijk contextvoorstel gevonden dat de volgende vraag bevat.
- In 8 gevallen ontbrak dat specifieke contextbewijs; alleen de paginawissel rechtvaardigt daar dus geen automatische afkap.
- Er zijn twee door de docent goedgekeurde vragen die werkelijk over een bronpaginagrens lopen: VWO 2024 tijdvak 2 vraag 11 en VWO 2024 tijdvak 1 vraag 7.

Een algemene regel die elk vraagfragment op een paginagrens afkapt, is dus onjuist. De volledige afbeelding, vraagstarts, contextpositie en bronpaginamapping moeten samen worden gebruikt.

### Definitieve correctie in stap 3 (0.19.34)
De eerste codeversie controleerde alleen de resterende ruimte ná de opgeschoonde onderrand van de vorige vraag. De echte diagnose liet zien dat de context op de volgende bronpagina soms al **binnen de automatische uitsnede van die vorige vraag** lag. Die eerste correctie was te beperkt en is vervangen.

De definitieve logica in `examenverwerker/question_fragments.py`:
1. Sorteert de vraagvoorstellen op hun absolute verticale positie in de lange afbeelding en gebruikt de bronpagina van de vraagstart als anker.
2. Zoekt op de volgende bronpagina een afzonderlijk contextvoorstel dat bij de volgende vraag hoort.
3. Vergelijkt dit contextblok met de **volledige eerder opgeschoonde uitsnede** van de vorige vraag, niet alleen met de resterende tussenruimte.
4. Wanneer het contextblok binnen die vraaguitsnede valt, verplaatst het de vraagondergrens naar de laatste volledige witte pixelrij vóór het contextblok (`snap_before`). Zichtbare voortzetting van de vraag vóór die context blijft dus in het vraagfragment.
5. Als het contextblok al ná de huidige vraaggrens begint, blijft de vraaggrens staan; het contextblok wordt niet achteraf aan de vraag toegevoegd.
6. Als er geen afzonderlijk contextbewijs is, wordt een vraag niet alleen vanwege een paginawissel afgekapt. Een echte meerpagina-vraag kan doorlopen.
7. Top- en ondergrens worden afzonderlijk gecontroleerd; er wordt geen universele pixeloffset toegepast.

Het contextfragment blijft een eigen fragment, ook wanneer het inhoudelijk bij meerdere vragen gedeeld wordt. Daardoor wordt dezelfde context niet dubbel in de vraaguitsnede opgenomen. Ontbrekende bronpaginametadata blijft een conservatieve terugval activeren.

### Regressietests
Bestand: `tests/test_step3_page_transition_context_guard.py`. Vier tests:
1. Afzonderlijke volgende-pagina-context die ná de huidige vraaggrens begint, wordt niet bij de vorige vraag gevoegd.
2. Context die al binnen de vorige vraaguitsnede valt, wordt op de laatste veilige witte rij vóór de context afgesplitst; voorafgaande vraaginhoud blijft behouden.
3. Gedeelde context blijft als zelfstandig contextfragment gescheiden van de voorafgaande vraaguitsnede.
4. Zonder contextbewijs blijft een mogelijke meerpagina-vraag intact.

Belangrijke commits:
- Eerste tussenstap, later aangescherpt: `f7b3ceee03e2598de66342b55583390b333c46c9`.
- Definitieve grenslogica: `0f42a941a1a7f2b867e06bc9caa58298f108a337`.
- Uitgebreide vier regressietests: `9fcd8205f8112f5bf00a2645fdcbd5033f3cc952`.
- Productie-equivalente echte-examendiagnose: `f9d45f0fff66b8a2f3dfa19a81fca305f498b154`.

### Productie-equivalente diagnose en validatie
De CI-diagnose gebruikte aanvankelijk niet dezelfde instelling als de productie-API. Daardoor was de eerste context-overlapuitvoer niet representatief voor stap 3. Dit is gecorrigeerd in `tools/diagnose_real_exam.py`: de diagnose gebruikt nu expliciet `context_candidates_only=True`, zoals de echte stap-3-aanroep in `main.py`, en faalt wanneer vraag- en contextfragmenten elkaar overlappen.

Definitieve GitHub Actions-run **47707994536** (run #2614), op branchhead `f9d45f0fff66b8a2f3dfa19a81fca305f498b154`, is volledig geslaagd:
- **413 Python-tests** geslaagd.
- JavaScript-syntaxiscontrole geslaagd.
- Echte VWO 2026 tijdvak 2-diagnose geslaagd: **39 vraagfragmenten**, **24 contextfragmenten** en **0 overlap** tussen vraag- en contextfragmenten.
- Alle **39 herkende vraagnummer-pixelcontroles** op de lange afbeelding zijn geslaagd.
- Windows-startcontrole geslaagd: de herstelprocedure meldde `HERSTEL GESLAAGD`; `start-test.bat` startte de echte applicatie als **0.19.34**, de analyse-API maakte een analysepakket, de OpenAPI-versie klopte en de geïsoleerde testbibliotheek bleef leeg.
- Normale portable update gebouwd en geüpload als artifact **`examenverwerker-0.19.34`**, ID `16012096655`, **934.518 bytes**, SHA-256 `5a68d8bf311d2a5f269e53227b3914a7c523cdb5b79a07fc8d4eaadd37cd8a0e`. Download via [de geslaagde workflowrun](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47707994536).
- Het pakket bevat programma- en startbestanden, geen examens, gesynchroniseerde leerdata, lokale database of persoonlijke synchronisatie-instellingen.
- Eerdere 0.19.34-artifacts uit tussenliggende commits zijn achterhaald; gebruik uitsluitend artifact ID `16012096655` uit run `47707994536`.

De foutmeldingen tijdens eerdere CI-runs zijn opgelost:
- Eerst waren in de Windows-herstelprocedure twee regexcontroles nog op 0.19.33 ingesteld; deze zijn naar 0.19.34 bijgewerkt.
- Daarna bevatte één versiecontracttest nog de oude 0.19.33-verwachting; ook die is bijgewerkt.
- De definitieve run hierboven bevat alle herstelde controles en is volledig groen.

### Grenzen van de controle en vervolg
- De numerieke vergelijking is gebaseerd op de absolute y-posities, bronpaginamapping, imagehash en handmatig opgeslagen grenzen in de volledige lange afbeelding. De overlay-PNG is tijdens deze sessie niet rechtstreeks als afbeelding gerenderd; beweer dus niet dat elke rand visueel pixel voor pixel op de overlay is geïnspecteerd.
- De 67 historische gevallen zijn als leerpatroon onderzocht; ze zijn niet achteraf automatisch opnieuw verwerkt en geen docentselectie is gewijzigd.
- De echte CI-diagnose bevestigt op een onafhankelijke VWO 2026 TV2-bron dat de productie-equivalente detector 39 vraagfragmenten en 24 contextfragmenten genereert zonder vraag/context-overlap. Dat is een regressiecontrole, geen bewijs dat alle 67 historische gevallen nu exact gelijk zijn aan de docentgrenzen.
- Blijf de nieuwe handmatige grenzen in de volgende examens vergelijken op absolute stitchpositie, bronpagina, top-/bottom-rand en relatie met een contextblok. Verlaag de minimumdrempel voor visuele leerfamilies niet.
- PR #44 blijft open, draft en ongefuseerd. Er is niets naar `main` samengevoegd of uitgerold.



## 25. Historische momentopname — synchronisatie na stap-3-correctie (7 december 2026)

> Dit werklogdeel beschrijft de eerdere synchronisatie van 07:10 UTC. De latere synchronisatie van 14:20 UTC, de nieuwe examenstatus en de actuele overlap-audit staan in §26; gebruik §26 als leidend.

### Nieuwe synchronisatie gecontroleerd
- De branch is gecontroleerd op de nieuwste synchronisatie na de afronding van 0.19.34. Batch 1/3: `0da697be755485138f218a80fea33a8879c6d4a1`; batch 2/3: `ae32be864eb765c83cbc11d90e0e95871752422b`; batch 3/3 en branch-head: `2eeffd76a463fcc6b74da29e6d19942d84809ae1`.
- De laatste batch is aangemaakt op 7 december 2026 om 07:10:36 UTC. Manifest: 4.180 bestanden; manifestblob `f03a1b708a188bbd75446373758687c1b51bad83`.
- Leerdata-exportblob: `f49c56a44434bf721eee820830d44c34ea665c65`; diagnostiekblob: `8cd46e8903b9d8211dc8439c4670aa48a3451b14`.
- SQLite-snapshot is vernieuwd. De laatste batch voegde voor HAVO 2023 tijdvak 1 de gestitchte opgavenafbeelding en bijbehorende metadata toe, naast de bijgewerkte leerdata, diagnostiek en databasesnapshot.
- Er is geen nieuw handmatig analysepakket aangemaakt: het nieuwste blijft `analysis-20261206T212236669240Z.json`, gegenereerd met appversie 0.19.33. Dit pakket valideert de 0.19.34-stap-3-correctie niet.

### Gecorrigeerde exameninventaris
- De export bevat 16 examens, 16 reviewed records, 0 holdouts en 215 historische feedbackrecords.
- **14 examens zijn volledig verwerkt** (alle 15 inhoudelijke workflowstappen).
- **2 examens zijn gedeeltelijk verwerkt**: HAVO 2023 tijdvak 1 (`02bc2c7b77e88f1a4a02`) en HAVO 2023 tijdvak 2 (`7460367b61ceebaac46b`). Bij beide zijn metadata en opgaven_starts afgerond; de overige inhoudelijke stappen ontbreken nog.
- HAVO 2023 tijdvak 1 is dus niet langer source-only/holdout. Dit is een statuswijziging, geen volledig nieuw verwerkt examen.

### Wat is er inhoudelijk nieuw voor het leren?
- Vraagstarts opgaven: 1.045 observaties in de laatste reviews uit 15 onafhankelijke examens; 16 examens hebben de workflowstap afgerond. De oudere handoverstand van 859 kandidaten uit 13 examens is achterhaald.
- Vraagfragmentgrenzen opgaven blijven 927 observaties uit 14 onafhankelijke examens.
- Contextgrenzen opgaven blijven 362 observaties uit 14 onafhankelijke examens.
- De synchronisatie heeft geen nieuwe vraagfragment- of contextfragmentreviews toegevoegd. De nieuwe HAVO 2023 tijdvak 1-stitch bevat nog geen afgeronde stap-3-review.
- De 223 feedbackrecords en 128 laatste reviewrecords zijn historische/actuele reviewtellingen volgens de diagnostiek; gebruik uitsluitend de laatste review per examen, taak en bronbestand als onafhankelijke leerwaarneming.

### Besluit en vervolg
- De 0.19.34-correctie voor stap 3 is technisch gevalideerd door CI (413 Python-tests, productie-equivalente VWO 2026 tijdvak 2-diagnose met 39 vraagfragmenten, 24 contextfragmenten en nul overlap, plus Windows-startcontrole). Het normale updateartifact is `examenverwerker-0.19.34`, artifact-ID `16012096655`, uit workflowrun `47707994536`.
- De synchronisatie van 7 december levert nog geen praktijkbewijs voor de nieuwe stap-3-logica: er zijn geen nieuwe opgaven_fragments-reviews sinds de correctie. Claim dus niet dat de correctie al op een nieuw docentverwerkt examen is bevestigd.
- Eerstvolgende inhoudelijke leeractie: zodra een volgend examen met 0.19.34 volledig door stap 3 is beoordeeld en gesynchroniseerd, vergelijk de oorspronkelijke getoonde automatische grenzen met de definitieve docentgrenzen op de volledige stitched-afbeelding. Controleer absolute y-posities, bronpaginamapping, top- en onderrand afzonderlijk en vooral de overlap met context op de volgende bronpagina.
- Tot die praktijkvergelijking zijn geen verdere detectorwijzigingen gerechtvaardigd. De docentgrenzen blijven leidend; geen historische docentselecties of bronbestanden zijn aangepast.
- PR #44 blijft open, draft en ongefuseerd.


## 26. Werklog vervolg — overlap tussen automatische vraag- en contextfragmenten (7 december 2026)

### Nieuwe verwerking en synchronisatie
- Nieuw volledig verwerkt examen: **HAVO 2023 tijdvak 1**, exam_key `02bc2c7b77e88f1a4a02`. Dit brengt het aantal volledig verwerkte examens op 15; HAVO 2023 tijdvak 2 blijft het enige gedeeltelijk verwerkte examen.
- Synchronisatiebranch-head: `99d38322323b90cbaaff9bbe9cd2fe36769bfa30`, 7 december 2026 14:20:04 UTC. Manifest telt 4.481 bestanden; leerdata-export bevat 16 examens en 223 historische feedbackrecords.
- Nieuw analysepakket: `analysis-20261207T141531756999Z.json`, gegenereerd met appversie 0.19.34 op 7 december om 14:15:31.756999 UTC.

### Reproduceerbare overlap-audit
- De stitched-opgavenafbeelding van HAVO 2023 tijdvak 1 is 745 × 18.119 pixels, met SHA-256 `dd32745a7b49b47ea2859e1f02f7fc55183bc555a4e646695c37baf1b0965d0a`.
- De bewaarde oorspronkelijke `detector_stitched_selections` bevatten 76 voorstellen en **0 vraag/context-overlaps**.
- De aan de gebruiker getoonde/bewaarde `automatic_stitched_selections` bevatten eveneens 76 voorstellen, maar **11 vraag/context-overlaps**. De grootste is 235 pixels (vraag 18 en de context vóór vraag 18); andere overlaps zijn onder meer 150 pixels bij vraag 45 en 93 pixels bij vraag 9.
- De automatische baselines en de huidige stitched-afbeelding hebben dezelfde bron-/beeldhash. De vergelijking gebruikt dus geen achteraf gereconstrueerde nulmeting.
- De 71 docentfragmenten zijn uitsluitend gelezen. Er zijn geen handmatige grensselecties, PDF's of synchronisatiebestanden gewijzigd.

### Oorzaak
- De geometrische detector en `normalise_stitched_selections()` leveren in de onderzochte casus een overlapvrije nulmeting.
- Daarna worden vraaggrensleren, contextgrensleren en handmatige visuele referenties afzonderlijk toegepast. De helpers bewaken elk hun eigen fragmenttype; de laatste helper controleert nog alleen vraag-vraag-overlap en niet de onderlinge vraag-contextscheiding.
- Daardoor kan een geleerde verschuiving een vraagfragment in een contextfragment trekken, terwijl de oorspronkelijke detectorvoorstellen wel gescheiden waren. Dit is een fout in de combinatie/nabewerking, niet een reden om de oorspronkelijke docentgrenzen te veranderen of de detector-basisregels grofweg strenger te maken.

### Correctie in kandidaatversie 0.19.35
- Na alle leer- en referentiecorrecties wordt een laatste controle uitgevoerd op iedere positieve overlap tussen een vraag- en contextfragment.
- Alleen de betrokken fragmenten worden teruggezet naar hun oorspronkelijke, genormaliseerde automatische grenzen. Niet-betrokken leerverbeteringen blijven intact.
- De controle herhaalt zich wanneer het terugzetten van één fragment een tweede conflict blootlegt. Een ongeldige of ontbrekende nulmeting wordt niet stilzwijgend als herstelbasis gebruikt.
- De beveiliging wordt alleen toegepast op nieuw gegenereerde automatische voorstellen. Bestaande, opgeslagen docentselecties blijven buiten deze route.
- Nieuwe regressietests dekken de 235-pixelcasus, kettingeffecten, meerdere onafhankelijke conflicten, ontbrekende/ongeldige nulmetingen en behoud van niet-betrokken leerverbeteringen.

### Validatie en resterende stap
- Definitieve GitHub Actions-run: **47844634561**, volledig geslaagd op commit `f16f3dbc042d5dbb9dbb6144f3fbb31e177d8cab`.
- **419 Python-tests** geslaagd, inclusief de zes nieuwe overlapregressietests; JavaScript-syntaxiscontrole geslaagd; productie-equivalente echte VWO 2026 tijdvak 2-diagnose geslaagd; Windows-starttest en herstelprocedure geslaagd.
- Normale portable Windows-update: artifact **`examenverwerker-0.19.35`**, ID **`16069993607`**, 942.945 bytes, SHA-256 `91240f945c8c3392796104e071a6d4c7ac85dd6efa1d5adf936bd554261d77f8`. Download via [de geslaagde workflowrun](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47844634561).
- Het artifact bevat alleen programmabestanden en `start.bat`; geen examens, gesynchroniseerde leerdata, lokale database of persoonlijke synchronisatie-instellingen. Er is geen afzonderlijk testpakket gebouwd.
- De praktijkbevestiging blijft noodzakelijk: bij het volgende automatisch gegenereerde stap-3-voorstel moeten vraag en context ook ná leer-/referentiecorrecties volledig gescheiden blijven. Een eventuele terugval naar automatische nulgrenzen is bewust lokaal tot de betrokken fragmenten beperkt.
- Er is niets naar `main` samengevoegd; PR #44 blijft open, draft en ongefuseerd.


## 27. Werklog vervolg — genummerde classificatievragen en ontbrekende antwoordcategorieën (7 december 2026)

### Aanleiding uit de nieuwe praktijktest
De docent meldde twee vraagfragmenten die automatisch als open vraag werden geclassificeerd en waarvan de vetgedrukte antwoordcategorieën niet als antwoordalternatieven verschenen:

1. **Longvolumes bij tuberculose (vraag 7 in het screenshot):** de opdracht vraagt om de nummers 1, 2 en 3 te noteren en per volume aan te geven of het groter of kleiner is geworden, of gelijk is gebleven. Dit is een gesloten classificatieopdracht met drie categorieën: 'groter', 'kleiner' en 'gelijk gebleven'.
2. **Gevolgen van waterstofsulfide (vraag 35 in het screenshot):** de opdracht vraagt om vier genummerde gevolgen elk op molecuul-, cel-, orgaan- of organisme-niveau in te delen. Dit is een gesloten classificatieopdracht met vier categorieën: 'molecuul-niveau', 'cel-niveau', 'orgaan-niveau' en 'organisme-niveau'.

De twee screenshots bevatten geen examenmetadata of bronbestandsnaam. Koppel deze voorbeelden daarom niet zonder verificatie aan een exam_key. De tekst hierboven is uitsluitend overgenomen uit de zichtbare screenshots.

### Oorzaakanalyse van versie 0.19.35
- De herkenning in _detect_classification_answer_options() was bedoeld voor een genummerde indeling in een paar categorieën, zoals meiose tegenover mitose of geslachtelijke tegenover ongeslachtelijke voortplanting.
- Die herkenning kon de drieledige formulering van grotere/kleinere/gelijk gebleven volumes niet interpreteren.
- De vier niveaulabels zijn in de examenformulering afgekort geschreven met een gedeeld achtervoegsel: 'molecuul-, cel-, orgaan- of organisme-niveau'. De bestaande tweecategorieherkenning kon deze reeks niet reconstrueren.
- De OCR-terugval werd niet gestart bij een gewone genummerde classificatie-instructie zonder expliciete A–F-optielabels of vaste meerkeuzeformulering. Als de PDF-tekstlaag de vetgedrukte labels oversloeg, bleef daardoor ook na het openen van de vraaganalyse onvoldoende tekst beschikbaar.
- Bij handmatige keuze van het vraagtype 'gesloten' riep de interface al de serverroute voor herdetectie aan. De bestaande lijstbescherming is bewust behouden: zodra de docent zelf antwoordopties heeft aangepast, worden die niet overschreven door nieuwe herkenning.

### Correctie voorbereid in 0.19.36
- Breid genummerde classificatieherkenning uit naar drie categorieën voor de volgorde groter, kleiner en gelijk gebleven.
- Reconstrueer categorieën met een gedeeld achtervoegsel als volledige labels; de niveaulabels worden zo vier afzonderlijke alternatieven.
- Start lokale OCR als een genummerde per-item-classificatie wordt herkend maar de PDF-tekstlaag nog geen antwoordalternatieven bevat.
- Gebruik dezelfde herkenning bij automatische vraaganalyse en bij het handmatig wijzigen van het vraagtype naar 'gesloten'.
- Laat alle gevonden categorieën voorstel blijven. De interface markeert geen juist antwoord en de docent blijft ieder alternatief controleren.
- Voeg negatieve regressiegevallen toe: dezelfde termen in gewone beschrijvende tekst zonder genummerde per-item-instructie blijven open.

### Versie-, synchronisatie- en validatiestatus bij deze overdracht
- Werkbranch blijft 'bouw/examenverwerker-0.19-voorzichtig'; werk niet op 'main'.
- Branch-head vóór deze codewijziging: '198baa33faf87f03622d65794dc43c0476f941cb', synchronisatiecommit van 7 december 2026 16:10:01 UTC.
- Die laatste sync-commit wijzigde de SQLite-snapshot en het synchronisatiemanifest; de bevestigde leerdata-export is niet mee gewijzigd. De meest recente bevestigde export blijft daarom die van 14:20 UTC uit §26: 16 examenrecords, 15 volledig verwerkt en HAVO 2023 tijdvak 2 als enige gedeeltelijk verwerkt. Herbereken deze aantallen pas wanneer een nieuwere leerdata-export beschikbaar is.
- De screenshotvoorbeelden zijn vertaald naar nieuwe tests voor drie en vier categorieën, OCR-terugval en de handmatige herdetectieroute.
- Codecommit met de herkenningswijziging: `59df15c0c25b6cdf3e7ef2f7d38c51cf2d5752c5`.
- Aanvullende versie-/contractcorrectie: `744585a66f446741343b646d4aeac5f4b1bc6022`. De Windows-herstelprocedure controleert nu beide versie-regexen op 0.19.36, neemt `question_analysis.py` mee in het herstelpakket en de contracttest verwacht dezelfde versie.
- Laatste handmatige controle: de twee screenshotformuleringen leveren in een geïsoleerde controle respectievelijk drie en vier verwachte categorieën op. Dit is geen vervanging van de volledige unittests.
- **Definitieve GitHub Actions-run 47905316341 (run #2870) is volledig geslaagd** op codecommit `edfecc644467215151e8b9ebcf0dc383fbb1ca12`, branch `bouw/examenverwerker-0.19-voorzichtig`.
- Linux-job `Python-, JavaScript- en examendiagnose`: **424 Python-tests geslaagd** in 10,663 seconden; expliciet alle vijf nieuwe tests voor de drie-/vierledige classificaties, OCR-terugval, handmatige herdetectie en negatieve gevallen geslaagd. JavaScript-syntaxiscontrole en importbundeltests ook geslaagd.
- De productie-equivalente echte-examendiagnose op VWO 2026 tijdvak 2 is geslaagd: **39 vraagstarts herkend en 39 vraagnummer-pixelcontroles geslaagd**. De diagnostiek gebruikte de echte examen-PDF en genereerde de automatische vraag-/contextvoorstellen; de bronbestanden zijn niet gewijzigd.
- Afbakening van de nieuwe classificatietests: de exacte zichtbare opdrachtteksten zijn getest; de OCR-terugval is getest met gecontroleerde OCR-uitvoer. De twee screenshots zelf zijn niet aan een bron-PDF/exam_key gekoppeld en hun daadwerkelijke beeld-OCR is daarom nog niet als afzonderlijke praktijktest gemeten. Controleer die twee vraagvormen opnieuw in 0.19.36 nadat de docent de update lokaal heeft toegepast. Dit verandert niets aan de geslaagde CI; het is de resterende praktijkbevestiging.
- Windows-job `Windows-startcontrole en normale update`: volledig geslaagd. De herstelprocedure meldde `HERSTEL GESLAAGD` en bevestigde versie **0.19.36**. De Windows-startcontrole, packagevoorbereiding en upload van het normale updateartifact zijn alle geslaagd.
- Normale portable update beschikbaar als artifact **`examenverwerker-0.19.36`**, artifact-ID **16098755915**, **948.633 bytes**, SHA-256 `122f8855a50fb4c116c40f17e43b1444bc1774c3e6beb57c3e209669a269b7e1`. Download via [de geslaagde workflowrun](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47905316341) of rechtstreeks [het updateartifact](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/47905316341/artifacts/16098755915). Artifact verloopt op 6 januari 2027 19:58:50 UTC.
- Het updateartifact bevat de programmabestanden en `start.bat`, maar geen examens, gesynchroniseerde leerdata, lokale database of persoonlijke synchronisatie-instellingen. Sluit de applicatie, pak de inhoud uit in de bestaande programmamap en overschrijf alleen de programmabestanden; laat lokale data en synchronisatie-instellingen ongemoeid.
- PR #44 blijft open, draft en ongefuseerd. Er is niets naar `main` samengevoegd of uitgerold. De update is beschikbaar op de ontwikkelbranch; de docent moet deze zelf op de Windows-installatie toepassen.

- PR #44 blijft open, draft en ongefuseerd; er is niets naar 'main' samengevoegd.


## 28. Werklog — serverstart en automatisch afsluiten via browsertabs (7 december 2026)

### Aanleiding
De browser werd eerder geopend voordat Uvicorn volledig gereed was. Dat gaf een race waarbij de eerste browseraanvraag de lokale server soms nog niet kon bereiken. De docent vroeg daarnaast of de console automatisch kan sluiten wanneer de laatste Examenverwerker-browsertab wordt gesloten, in plaats van dat Ctrl+C nodig blijft.

### Wijzigingen op de ontwikkelbranch — kandidaat 0.19.37
- `start.bat` en `start.ps1` starten nu `python -m examenverwerker.launcher`; ze openen de webpagina niet langer zelf vóór de serverstart.
- De launcher wacht op Uvicorns `server.started`, wat betekent dat de socket luistert en de FastAPI-startup is afgerond. Pas daarna wordt de browser geopend.
- Nieuwe module `browser_sessions.py` houdt per document/tabblad een eigen UUID bij. De frontend meldt een tabblad aan bij openen, stuurt elke 15 seconden een heartbeat en verstuurt bij `pagehide` een kleine `sendBeacon`-afmelding.
- De server sluit 15 seconden nadat de laatste tab is afgemeld. Die marge voorkomt dat een normale paginavernieuwing de server uitschakelt. Een ander geopend Examenverwerker-tabblad houdt de server actief.
- Als een browser onverwacht verdwijnt en de afsluitmelding niet aankomt, wordt het tabblad na 300 seconden zonder heartbeat als verdwenen beschouwd; daarna volgt de sluitmarge van 15 seconden. De ruimere timeout voorkomt dat een achtergrondtab of een tijdelijk slapende computer te snel als gesloten wordt beschouwd.
- Bij normale serverafsluiting eindigt het consoleproces vanzelf. Ctrl+C blijft beschikbaar als noodstop.
- De nieuwe runtime-modules zijn aan `ROLLBACK_BOOTSTRAP_FILES` toegevoegd; ook de handmatige herstelprocedure neemt ze mee en controleert ze.

### Regressie- en Windows-controles
- Nieuwe unit-tests dekken readiness, serverafsluiting na het laatste tabblad, meerdere tabs, heropenen/vernieuwen, heartbeat-timeout en late berichten van een al gesloten tab.
- De statische frontendcontracttests bewaken dat browseropening pas na `server.started` gebeurt en dat de lifecycle-API en `pagehide`-melding aanwezig zijn.
- De Windows-rooktest start de echte `start-test.bat`, registreert één testtab via de lokale API, meldt die af en wacht tot het gestartte consoleproces vanzelf eindigt. Alleen bij een mislukte/time-outtest wordt het testproces als opruimactie beëindigd.
- GitHub Actions-run 47929446781 (run #2976) is volledig geslaagd op commit 9749715763fdcc2744a9d3d4590350a12252a300: 437 Python-tests, JavaScript-controle en echte-examendiagnose geslaagd. De Windows-rooktest bevestigde expliciet dat de browser pas na volledige startup opende en dat de server/console na het afmelden van het laatste tabblad automatisch eindigden.
- De normale 0.19.37-update is gepubliceerd als artifact `examenverwerker-0.19.37`, ID `16108688587`, 964.589 bytes, SHA-256 `5913e7930c180bc75ce8ffb7792df2deb2d936e17948acbd6fde8083bc1b5045`. Dit artifact hoort bij de hierboven genoemde geslaagde run; het is de gevalideerde implementatie van de start-/tabafsluitcyclus, niet de latere 0.19.38-cachefunctie.

### Nieuw door de docent gemeld examen
De docent heeft tijdens deze ontwikkelronde opnieuw een examen volledig verwerkt. De vorige expliciet gedocumenteerde inventaris telt 15 volledig verwerkte examens; die telling is een momentopname van de eerdere synchronisatie en mag nog niet automatisch als 16 worden vastgelegd.
- Controleer bij de eerstvolgende leersessie eerst of de nieuwe examenbestanden en feedback/analyses inmiddels op de GitHub-gegevensbranch of in de gesynchroniseerde dataset aanwezig zijn.
- Bepaal vak, niveau, jaar en tijdvak uit de daadwerkelijk opgeslagen documenten en metadata; leid deze niet af uit de melding alleen.
- Inspecteer de oorspronkelijke PDF, de lange gestitchte afbeeldingen en alle door de docent vastgestelde vraag- en contextgrenzen. Beoordeel overlap op de volledige afbeelding, niet alleen losse fragmentbestanden.
- Vergelijk de automatische voorstellen met de goedgekeurde docentgrenzen. Analyseer vooral stap 3 (vraagfragmenten opgaven), maar controleer ook of contextfragmenten ten onrechte doorlopen of in vraagfragmenten vallen.
- Voeg het examen pas na verificatie toe aan de actuele inventaris en leersteekproef. Houd de aantallen volledig verwerkt, gedeeltelijk verwerkt en source-only afzonderlijk.
- Zet geen detectorwijziging automatisch door op basis van één voorbeeld. Maak eerst een reproduceerbare casus en voeg een regressietest toe als er een werkelijk terugkerende fout zichtbaar is.

### Status en veiligheidsgrens
- Werkbranch blijft `bouw/examenverwerker-0.19-voorzichtig`; werk niet rechtstreeks op `main`.
- De start-/tabafsluitlogica van 0.19.37 is gevalideerd zoals hierboven beschreven. De branch is sindsdien doorontwikkeld naar 0.19.38; installeer het 0.19.37-artifact niet als nieuwste versie zolang 0.19.38 nog niet volledig is getest.
- De laatste eerder beschikbare portable update vóór deze reeks was 0.19.36 (artifact-ID 16098755915). De 0.19.37-build is inmiddels eveneens beschikbaar en gevalideerd; 0.19.38 is nog niet vrijgegeven.
- PR #44 blijft open, draft en ongefuseerd. Geen wijzigingen zijn naar `main` uitgerold.


## 29. Werklog — incrementele visuele leeranalyse 0.19.38 en actuele leerdataset (8 december 2026)

### Nieuwe codefunctie
- De branch is doorontwikkeld naar **0.19.38**.
- De leeranalyse bewaart de volledige actuele dataset en totaalanalyse, maar kan de dure visuele grensanalyse per document hergebruiken wanneer de invoer exact gelijk is aan die van het vorige volledige analysepakket.
- De invoerhandtekening controleert onder meer bron-PDF, gestitchte afbeelding, stitchmetadata, docentselecties en relevante feedback. Bij een wijziging, ontbrekende cache of ongeldige cache wordt de betrokken analyse opnieuw uitgevoerd.
- Voor ongewijzigde documenten kunnen PDF-rendering, visuele index/kenmerkberekening en overlay-rendering worden overgeslagen. Bestaande overlays blijven in het nieuwe rapport aanwezig; er worden geen kunstmatige feedbackrecords aan de leerdata toegevoegd.
- De interface meldt hoeveel visuele controles zijn hergebruikt en hoeveel opnieuw zijn berekend.
- De nieuwe regressietests richten zich op exact cachehergebruik en correcte invalidatie na gewijzigde bron, docentgrenzen of feedback.

### CI van 0.19.38
- Eerste CI-run op de nieuwe functionaliteit, run 47932516537 (#3030), faalde op commit 9af4490c393b414c1e28f92f94eccbe5ab25acc2.
- Er waren twee testproblemen: de test voor de herstelprocedure verwachtte nog versie 0.19.37, terwijl de herstelprocedure al op 0.19.38 stond; daarnaast ontbrak unittest.mock.patch in een visuele-audittest.
- Beide testproblemen zijn gecorrigeerd: importfix commit 5a5b871490ba1faab7710e3d247febe47db7ca5a; versiecontractfix commit 6b0c4163086fa986be3613ee695c2494c624f3ad.
- Run 47998593195 (#3032) bevestigde dat de Linux-suite **441 tests**, JavaScript-syntaxiscontrole en de productie-equivalente VWO 2026 tijdvak 2-diagnose slaagden. De Windows-job faalde daarna bij de rooktest op POST /api/learning/analyse met HTTP 500. De voorafgaande herstelprocedure meldde HERSTEL GESLAAGD en de echte start-test.bat serveerde de juiste versie; de fout zat in de analyse-API, niet in de browser-startprocedure.
- Oorzaak vastgesteld in de code: main.py maakte de analysetijdstempel met strftime-formaat %Y%m%dT%H%M%fZ, terwijl visual_boundary_audit.py een tijdstempel met 12 cijfers na T valideert. Het ontbreken van %S leverde een te korte tijdstempel op en veroorzaakte de interne fout.
- Correctie: main.py gebruikt nu %Y%m%dT%H%M%S%fZ (commit f550c4f907191bb9b782dfa1c29ca5ddc10cb25f). Een regressiecontract controleert zowel de tijdstempelopmaak als de validator (commit caa8498150439d49f50709cdb2ac020b43dd820e). De Windows-rooktest toont voortaan stdout/stderr wanneer de analyse-API faalt (commit d724a754f063e76f2630ac1c54a73c5cc215ce49). De commentaarversie van start-test.bat is afgestemd op 0.19.38 (commit 39cacca51c0d1ccd8468324ada30f79da69a73f9).
- Nieuwe volledige push-run 48005595935 (#3042) draait op branch-head 39cacca51c0d1ccd8468324ada30f79da69a73f9. Bij deze update is de run nog bezig; 0.19.38 blijft kandidaatcode. Er is nog geen normaal Windows-updateartifact vrijgegeven.
### Gecontroleerde actuele exameninventaris
- De actuele leerdataset bevat **16 examens, alle 16 volledig verwerkt en alle 16 gepubliceerd**. Er is geen gedeeltelijk verwerkt examen.
- Het laatst verwerkte examen is **HAVO 2023 tijdvak 2**, exam_key 7460367b61ceebaac46b. De antwoorden, CV, vraagstarts, fragmenten, relaties, snippets, eindcontrole en publicatie zijn volledig afgerond.
- De antwoordenstap bevat 46 beoordeelde vragen; de relatiecontrole geeft 0 scoremismatches en 0 ontbrekende CV-vragen.
- De analyse-export van 7 december 2026 21:54:37 UTC registreert 230 feedbackrecords. De analysepopulatie telt 28 examens: 16 reviewed en 12 holdout-kandidaten. Die 12 kandidaten staan buiten de 16 gepubliceerde trainingsrecords.
- De eerdere bewering dat HAVO 2023 tijdvak 2 nog gedeeltelijk verwerkt was, kwam uit een verouderde handovermomentopname en is in §30 gecorrigeerd. De actuele JSON-stapstatussen en publicatie-evidence zijn leidend.
- De analyse van dit laatste examen is beschikbaar en wordt als leerbron gebruikt. De opgavenaudit vergelijkt 66 automatische met 69 docentfragmenten; de CV-audit vergelijkt 46 met 46. De concrete grensverschillen en paginamismatches staan in §5.

### Actuele vervolgstappen
1. Eerst de nieuwe bevestigde synchronisatie vinden; geen examenidentiteit afleiden uit de melding alleen.
2. Rond de 0.19.38-CI af; pas na geslaagde Linux- en Windows-jobs mag de nieuwe portable update als beschikbaar worden gemeld.
3. Behoud 0.19.37 als apart gevalideerde start-/afsluitimplementatie en 0.19.38 als kandidaat met incrementele leeranalyse.
4. Houd de branch bouw/examenverwerker-0.19-voorzichtig; geen merge naar main uitvoeren.



## 30. Correctie — actuele telling en laatste publicatie bevestigd (8 december 2026)

### Correctie op de vorige overdracht
De vorige versie van deze handover vermeldde ten onrechte 15 volledig verwerkte examens en HAVO 2023 tijdvak 2 als enig gedeeltelijk verwerkt examen. Ook werd ten onrechte geconcludeerd dat het door de docent genoemde examen niet in de synchronisatie terug te vinden was. Die conclusie was gebaseerd op een verouderde passage in de handover en niet op een controle van de actuele workflowstatussen.

### Bronnen opnieuw rechtstreeks gecontroleerd
- Leerdataset: examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json, 16 examenrecords, 16 reviewed_exam_count en 230 feedbackrecords. Git-blob SHA: 86f01fa55a15afcf2be469359794d9efa4c75244.
- Laatste analysepakket: examenverwerker/0.19/synced-data/learning-analysis/analysis-20261207T215437496422Z.json, gegenereerd 7 december 2026 21:54:37.496422 UTC met appversie 0.19.36. Git-blob SHA: d8e73729a66159e0291aafd4a9728259a717612a.
- Analysedekking: 28 examens in totaal, waarvan 16 reviewed en 12 holdout-kandidaten. Alle 16 vereiste workflowstappen hebben voor elk van de 16 reviewed examens de status complete. Alle 16 publicatiestappen hebben evidence.published = true.
- HAVO 2023 tijdvak 2 staat als exam_key 7460367b61ceebaac46b in de export. Het record is training_eligible, heeft 46 beoordeelde vragen en publicatie version 1 met published = true.
- De waarde reviewed_step_count = 15 is geen bewijs van een ontbrekende stap: de reviewed_steps-lijst telt de 15 inhoudelijke reviewstappen; metadata wordt apart in steps bijgehouden en heeft eveneens status complete.
- De 12 holdout-kandidaten zijn niet hetzelfde als de 16 gepubliceerde examens en mogen niet als gedeeltelijk verwerkte examens worden geteld.

### Gevolg voor het leerwerk
- De leerset bevat 16 volledige examens, niet 15.
- HAVO 2023 tijdvak 2 is het meest recent verwerkte en gesynchroniseerde examen en moet in alle vervolganalyses als volledige, gepubliceerde leercasus worden gebruikt.
- De inhoudelijke details van deze casus zijn in §5 vastgelegd: 46 antwoorden beoordeeld, 30 open, 14 meerkeuze en 2 gesloten; opgavenfragmenten 66 automatisch versus 69 definitief; CV-fragmenten 46 versus 46.
- Gebruik voor volgende verbeteringen de 230 feedbackrecords en de 16-examenanalyse. Scheid historische revisies van laatste onafhankelijke reviews. Pas geen detectorregel toe zonder een reproduceerbare test en controle tegen de docentgrenzen.

### Procesafspraak
Bij een volgende overdracht eerst de actuele leerdataset, het nieuwste analysepakket en de stapstatussen controleren. Een eerder geschreven paragraaf in de handover is een historisch log, geen gezaghebbende bron wanneer nieuwere gesynchroniseerde data beschikbaar zijn. Maak steeds expliciet onderscheid tussen:
1. gepubliceerde/reviewed examens;
2. holdout/source-only kandidaten;
3. gedeeltelijk verwerkte examens;
4. historische feedbackrecords en onafhankelijke laatste reviews.



## 31. Actuele overdracht — correcte examenbank 2023–2026 en afronding naar versie 1.0 (9 december 2026)

> **Leidend voor alle vervolgsessies.** Deze sectie is gebaseerd op een nieuwe rechtstreekse controle van de actuele branch-head, het volledige synchronisatiemanifest en de leerdata-export. Oudere aantallen, synchronisatiehashes of conclusies in het historische werklog zijn alleen nog relevant als historische context.

### 31.1 De juiste databank voor BioScope is gevonden

De databank die eerder niet werd herkend, staat niet in `exam-data/claude-2024-2026`. De volledige bron staat in de actieve Examenverwerker-branch:

- Repository: `aadpors/biologie-in-ontwikkeling`
- Branch: `bouw/examenverwerker-0.19-voorzichtig`
- Inhoudelijke controle uitgevoerd op branch-head `2e0f07d6f035a25103dcaba2c8186da2c8e08ef5`; de documentatie is bijgewerkt in commit `5d97a346394848f0079e6dd48cc83abf8022c629`
- Primaire, consistente databron: `examenverwerker/0.19/synced-data/database-snapshot.sqlite3.gz`
- Bevestigde leerdata-export: `examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json`
- Synchronisatiemanifest: `examenverwerker/0.19/synced-data/sync-manifest.json`
- Gedeelde context- en vraagfragmenten: `examenverwerker/0.19/synced-data/exams/<exam_key>/derived/`

De SQLite-snapshot is de gezaghebbende opslag voor de examenworkflow, metadata, definitieve docentbeslissingen, publicaties en leerfeedback. De JSON-leerdata-export is een gestructureerde export van de bevestigde workflow-evidence; het is niet hetzelfde als een kant-en-klare, voor leerlingen genormaliseerde oefendatabase.

Gecontroleerde hashes en omvang:

| Onderdeel | Waarde |
|---|---|
| Manifest blob SHA | `9e8605f23d9a7695b87469f627eada61f5aef3e4` |
| Manifestbestandenaantal | **4.772** |
| Leerdata-export blob SHA | `86f01fa55a15afcf2be469359794d9efa4c75244` |
| Leerdata schema | `2.1` |
| SQLite-snapshot gecomprimeerde SHA-256 | `1e1b7110977bd6284f88a3faed144ecf4cd5025b6fb669e1c276506ee7c250d9` |
| SQLite-snapshot ongecomprimeerde SHA-256 | `175d3b94ec50b968750e63c09d176c6641cc11cb6c2d66cf16885d70845bf46e` |
| SQLite-snapshot omvang | 28.246.016 bytes ongecomprimeerd; 2.036.204 bytes gecomprimeerd |

De structuur van de bevestigde export is als volgt:

- `steps.antwoorden.evidence.questions`: per vraag het vraagnummer, het beoordeelde antwoordtype, antwoord-/correctietekst, scores en reviewstatus.
- `steps.snippets.evidence.contexts`: de beoordeelde contextgroepen, met onder meer context-ID, titel en bereik `from_question`–`to_question`.
- `steps.opgaven_fragments.evidence.stitched_selections`: de geselecteerde vraag- en contextfragmenten op de volledige gestitchte opgavenafbeelding, met type, vraagkoppeling en absolute boven-/ondergrens.
- `synced-data/exams/<exam_key>/derived/contexts/`: gegenereerde contextafbeeldingen.
- `synced-data/exams/<exam_key>/derived/opgaven_fragments/`: definitieve vraagafbeeldingen en andere afgeleide opgavenfragmenten.

Gebruik de contextgroep-ID's, vraagkoppelingen, bronhashes en selectiemetadata om de juiste afbeeldingen te koppelen. Leid de koppeling niet uitsluitend af uit bestandsvolgorde of aantallen: het manifest bevat 420 context-PNG's en 773 geselecteerde vraag-PNG's, terwijl de logische dataset respectievelijk 346 contextgroepen en 691 vragen bevat. Fysieke afbeeldingsbestanden en logische records zijn dus niet één-op-één gelijk.

**Belangrijke correctie op het eerdere werk aan PR #48:** de bestanden `exam-open.json`, `exam-mcq.json`, `exam-contexts.json` en de export `exam-data/claude-2024-2026` beschrijven de oudere gestructureerde set 2024–2026. Die set bevat 519 vragen/contextrecords (373 open en 146 meerkeuze) en is niet de nieuwe volledige databank. De oefenmodule in PR #48 is daarmee aan een verkeerde bron gekoppeld en mag niet worden samengevoegd of gepubliceerd. Gebruik deze oude export niet als bron voor de 2023–2026-module.

De nieuwe bron bevat wel de antwoordtypen en antwoord-/correctieteksten en de volledige context- en vraagfragmenten. Voor de leerlingweergave moet hieruit een afzonderlijke, stabiele oefendataset worden opgebouwd. De leerlingweergave toont de vraagafbeelding samen met de bijbehorende contextafbeelding(en); antwoord- en correctievoorschriftinformatie blijft achter de antwoordcontrole. Thematische en conceptuele koppelingen moeten opnieuw voor alle vier jaren worden gecontroleerd. De oude rubricering voor de 519 vragen uit 2024–2026 mag niet zonder validatie worden doorgetrokken naar 2023.

### 31.2 Bevestigde inhoudelijke dekking

De actuele export bevat 16 examens: acht havo en acht vwo. Er zijn vier examens per jaar, over 2023 tot en met 2026. Alle 16 records hebben alle vereiste inhoudelijke workflowstappen op `complete`, de publicatiestap heeft `published = true` en alle contextreviewstappen bevestigen dat de contexten zijn beoordeeld.

| Onderdeel | Aantal |
|---|---:|
| Volledig verwerkte en gepubliceerde examens | **16** |
| Havo-examens | 8 |
| Vwo-examens | 8 |
| Vraagrecords | **691** |
| Open vragen | 405 |
| Meerkeuzevragen | 201 |
| Overige gesloten antwoordvormen | 85 |
| Beoordeelde contextgroepen | **346** |
| Historische feedbackrecords | 230 |

Gesloten antwoordvormen zijn een zelfstandige categorie naast gewone meerkeuze. Zet bijvoorbeeld juist/onjuist, wel/niet of genummerde classificatievragen niet automatisch om in A/B/C-meerkeuzeopties.

Dekking per jaar:

| Jaar | Examens | Vragen | Contextgroepen |
|---|---:|---:|---:|
| 2023 | 4 | 172 | 95 |
| 2024 | 4 | 176 | 82 |
| 2025 | 4 | 174 | 83 |
| 2026 | 4 | 169 | 86 |
| **Totaal** | **16** | **691** | **346** |

Dekking per examen:

| Examen | Vragen | Contextgroepen |
|---|---:|---:|
| HAVO 2023 tijdvak 1 | 48 | 23 |
| HAVO 2023 tijdvak 2 | 46 | 23 |
| VWO 2023 tijdvak 1 | 39 | 28 |
| VWO 2023 tijdvak 2 | 39 | 21 |
| HAVO 2024 tijdvak 1 | 45 | 17 |
| HAVO 2024 tijdvak 2 | 48 | 24 |
| VWO 2024 tijdvak 1 | 42 | 19 |
| VWO 2024 tijdvak 2 | 41 | 22 |
| HAVO 2025 tijdvak 1 | 48 | 21 |
| HAVO 2025 tijdvak 2 | 44 | 23 |
| VWO 2025 tijdvak 1 | 40 | 16 |
| VWO 2025 tijdvak 2 | 42 | 23 |
| HAVO 2026 tijdvak 1 | 43 | 19 |
| HAVO 2026 tijdvak 2 | 46 | 18 |
| VWO 2026 tijdvak 1 | 41 | 28 |
| VWO 2026 tijdvak 2 | 39 | 21 |

De export telt 230 feedbackrecords, inclusief historische revisies. Gebruik voor leer- en kwaliteitsanalyses uitsluitend de laatste review per examen, taak en bronbestand als onafhankelijke observatie. Historische revisies blijven beschikbaar voor audit, maar tellen niet als nieuwe onafhankelijke voorbeelden.

### 31.3 Versie 0.19.38 is volledig gevalideerd

De eerdere vermelding dat de CI van 0.19.38 nog liep of nog kandidaatcode was, is achterhaald. De volledige workflowrun is afgerond:

- GitHub Actions-run: **#3044**, ID `48005712616`.
- Linux-job `Python-, JavaScript- en examendiagnose`: geslaagd.
  - **441 Python-tests** geslaagd.
  - JavaScript-syntaxiscontrole geslaagd.
  - Productie-equivalente diagnose op VWO 2026 tijdvak 2 geslaagd.
  - Alle 39 herkende vraagnummers hadden een geslaagde pixelcontrole op de originele examenafbeelding.
- Windows-job `Windows-startcontrole en normale update`: geslaagd.
  - Windows-starttest bevestigde versie **0.19.38**.
  - De server startte vóór het openen van de browser.
  - Serverproces en console sloten automatisch nadat het laatste browsertabblad was afgemeld.
  - Het normale portable updatepakket is zonder lokale examen- of databasebestanden gebouwd.

Beschikbaar artifact:

- Naam: `examenverwerker-0.19.38`
- Artifact-ID: `16144100021`
- Omvang: 980.926 bytes
- SHA-256: `f31f723b0491bed8a0fc7accffc3322b04afb0c937d7396cc126b9f3bb092f94`
- Workflowrun: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/48005712616
- Artifact: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/48005712616/artifacts/16144100021
- Verloopdatum artifact: 7 januari 2027 06:55:48 UTC.

Het aparte diagnose-artifact `examenverwerker-019-diagnostics` heeft ID `16142932118` en is tijdelijk beschikbaar tot 15 december 2026. De 0.19.38-build is de gevalideerde normale update, maar is nog geen formele versie-1.0-release. Er is geen reden om de geslaagde 0.19.38-tests opnieuw als onvoltooid te beschrijven.

### 31.4 Besluit: Examenverwerker afronden als versie 1.0

De gebruiker heeft aangegeven de Examenverwerker als geheel nu definitief te willen maken en als **versie 1.0** te willen benoemen. Daarbij hoort een opgeschoonde repository zonder dubbele oude applicaties of achtergebleven ontwikkelbestanden.

Uitgangspunt:

- **0.19.38 is de technische basis** voor de definitieve release.
- Het 1.0-label wordt pas aangebracht nadat de releasecontrole, versieconsistentie, update-/herstelcontrole en repositoryopschoning afgerond zijn.
- Maak geen vrijblijvende testbuild; lever na een geslaagde controle een normale portable Windows-update en een formeel releasepakket.
- De normale update mag nooit lokale examenbestanden, de lokale SQLite-database, synchronisatie-instellingen, tokens of DATA-mappen overschrijven of verwijderen.

Minimale 1.0-vrijgavecriteria:

1. Eén definitieve versieaanduiding `1.0` in applicatie, start-/herstelbestanden, updatecontrole, diagnostics, README, changelog, workflow en artifactnaam. Geen achtergebleven contracttests of updaterlogica die 0.19.38 als nieuwste versie afdwingt.
2. Een volledig schone installatie én upgrade vanaf de bestaande 0.19.38-installatie controleren. Bestaande database, originele examen-PDF's, fragmenten, leerdata en persoonlijke synchronisatie-instellingen moeten behouden blijven.
3. Herstel/rollback blijven testen. Bij een mislukte update mag de applicatie niet in een half bijgewerkte toestand achterblijven.
4. De volledige CI opnieuw uitvoeren: Python-tests, JavaScript-controle, echte-examendiagnose, Windows-start-/afsluitrooktest en productie-equivalente portable packagebuild.
5. Het gegenereerde pakket inspecteren: programmabestanden en startbestanden moeten aanwezig zijn; lokale database, examens, DATA-map, tokens en gebruikersinstellingen mogen niet in het updatepakket zitten.
6. README, installatie-/update-instructies, changelog en overdracht bijwerken. Daarna pas een formele GitHub-release/tag `1.0` aanmaken en de definitieve PR afronden.

### 31.5 Repository opschonen — aangetroffen structuur en veiligheidsgrenzen

De actuele Examenverwerker-branch bevat naast de huidige versie nog oudere applicatiekopieën. De volgende oude mappen zijn aangetroffen:

- `examenverwerker/0.13/`
- `examenverwerker/0.14/`
- `examenverwerker/0.15/`
- `examenverwerker/0.16/`
- `examenverwerker/0.18/`
- De oudere, direct onder `examenverwerker/` geplaatste applicatiebestanden en mappen: `examenverwerker/`, `static/`, `templates/`, `tests/`, `requirements.txt`, `start.bat` en `start.ps1`.
- Verouderde documentatie op dat niveau: `examenverwerker/README.md`, `examenverwerker/CHANGELOG.md` en `Implementatie Nog Niet Afgerond.txt`.

De actieve versie 0.19 staat nu onder `examenverwerker/0.19/` en bevat onder meer de huidige broncode, tests, tools, documentatie, start-/herstelbestanden, leerdata en gesynchroniseerde examenbestanden.

De tree-scan vond geen gebruikelijke tijdelijke buildrommel zoals `__pycache__`, `.pyc`, `.pytest_cache`, `node_modules`, tijdelijke bestanden of logbestanden. De belangrijkste opschoningskans is dus het verwijderen of archiveren van dubbele legacy-code en verouderde documentatie, niet het verwijderen van de actuele examenbestanden.

**Niet verwijderen als clutter:**

- `examenverwerker/0.19/synced-data/`, inclusief de SQLite-snapshot, manifest, originele PDF's, gestitchte afbeeldingen, vraag-/contextfragmenten en de leerdata-export.
- De actuele leeranalyse, diagnostiek, noodzakelijke historische auditbewijzen en regressietests.
- De originele bron-PDF's, docentselecties, opgeslagen automatische baselines en hashes. Deze gegevens zijn nodig voor herstel, reproduceerbaarheid en het leerproces.
- De BioScope-sitebestanden op repository-root. Dat is een afzonderlijk productonderdeel.
- De rootbestanden `exam-open.json`, `exam-mcq.json`, `exam-contexts.json` en de bijbehorende snippets niet verwijderen tijdens deze Examenverwerker-opschoning. Ze horen bij de bestaande BioScope-oefenmodule en mogen pas worden vervangen nadat de nieuwe 2023–2026-module correct is opgebouwd en getest.

Opschoningsmethode:

1. Werk eerst op een aparte releasebranch vanaf de gecontroleerde 0.19.38-head; meng de grote opschoning niet met BioScope-ontwikkeling.
2. Kies één canonieke locatie voor de 1.0-applicatie en verplaats de huidige code daarnaartoe. Voorkeur: `examenverwerker/1.0/`, tenzij de audit van workflows en updater aantoont dat een versie-neutrale map veiliger is.
3. Doorzoek vóór iedere verplaatsing/verwijdering alle workflowbestanden, start-/update-/rollbackbestanden, tests, documentatie, synchronisatiepaden en relatieve imports op verwijzingen naar oude versiemappen.
4. Verwijder dubbele oude applicatiekopieën pas nadat de 1.0-code op de nieuwe locatie volledig bouwt en de CI slaagt. Git-geschiedenis blijft behouden; maak waar nodig een duidelijke historische tag of archiveer alleen documentatie die nog waarde heeft.
5. Houd de synchronisatiedataset op een stabiele, expliciet gedocumenteerde locatie. Verplaats of hernoem de gedeelde data niet als bijeffect van het verplaatsen van programmabestanden.
6. Controleer de uiteindelijke repository-tree op één actieve applicatie, één set start-/update-/herstelbestanden, één actuele README en changelog, geen dubbele test-/bronmappen en geen tijdelijke gegenereerde bestanden.
7. Verwijder oude branches alleen na een afzonderlijke controle op open PR's, unieke commits, synchronisatiedata en herstelwaarde. Geen bulkverwijdering van branches.

### 31.6 Huidige PR-status en eerstvolgende acties

- PR #44 `Examenverwerker 0.19 — doorontwikkeling en automatische synchronisatie`: open, draft, niet samengevoegd. Dit is de bestaande ontwikkel-PR; herzie titel, basis en inhoud bij het opzetten van de formele 1.0-release.
- PR #48 `PAUZE — examenoefenen op databank 2023–2026 vereist`: open, draft, niet samengevoegd. Houd gepauzeerd tot de nieuwe oefendataset is afgeleid uit de hierboven gevonden Examenverwerker-bron.
- Er is bij het bijwerken van deze handover geen applicatiecode, SQLite-database, bron-PDF, docentselectie of gesynchroniseerd examenbestand gewijzigd. Alleen dit overdrachtsdocument wordt bijgewerkt.

Volgorde voor het vervolg:

1. Maak de releasebranch vanaf de gevalideerde 0.19.38-branch-head.
2. Voer de pad-/afhankelijkhedenaudit uit en maak één canonieke applicatiestructuur.
3. Breng versieaanduidingen, update-/rollbacklogica en documentatie consistent naar 1.0.
4. Voer de volledige Linux- en Windows-validatie op die opgeschoonde 1.0-code uit.
5. Controleer upgrade, databescherming en het uiteindelijke normale portable updatepakket.
6. Maak de formele versie-1.0-release en rond de bijbehorende PR af.
7. Hervat daarna PR #48 met een nieuw leerlinggericht datamodel uit de volledige 2023–2026-bron, met contextgroepen als navigatie-eenheid.


## 32. Bioscope exam practice rebuild — source verification and data contract (2026-12-10)

### 32.1 Source-branch reconciliation

The separate branch \`examen-data\` is confirmed to contain **2,095 files**, as previously reported. Its root \`sync-manifest.json\` and \`bronnenregister.json\` both identify only **7 exams**:
- VWO 2024-I and 2024-II;
- VWO 2025-I;
- HAVO 2026-I and 2026-II;
- VWO 2026-I and 2026-II.

This is a useful synchronized subset, but it does not cover havo and vwo 2023–2026 and therefore cannot be the sole publication source.

The active Examenverwerker branch \`bouw/examenverwerker-0.19-voorzichtig\` contains a manifest with **4,772 files** and a reviewed learning dataset with **16 fully processed exams**. It also contains twelve additional source/holdout directories; those twelve are not published as complete exams. The full sixteen-exam source set is the source used for the Bioscope rebuild.

The source snapshot is pinned to commit:

\`5d97a346394848f0079e6dd48cc83abf8022c629\`

Manifest: \`examenverwerker/0.19/synced-data/sync-manifest.json\`  
Learning data: \`examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json\`

### 32.2 New Bioscope implementation branch

A clean implementation branch was created from \`ontwikkeling/bioscope-v11-geintegreerd\`:

\`bouw/examenoefenen-v13-brondata-clean\`

This clean branch is intentionally based on v11 rather than the v12 staging branch. The v12 branch contains the rejected Claude export; that export is not copied into the clean branch and is not referenced by the rebuilt module.

PR #48 remains paused and is not used as the implementation source. No merge or publication has taken place.

### 32.3 Normalized module dataset

The new runtime dataset is:

\`exam-data/bioscope-2023-2026.json\`

It is generated from the pinned Examenverwerker source and contains:
- 16 exams: havo and vwo, 2023–2026;
- 691 question records with answer models;
- 346 reviewed context fragments;
- 97 logical context groups;
- 691 final selected question-fragment images;
- 16 original opgaven PDFs and 16 correction-scheme PDFs;
- 2 correction-scheme supplements;
- 2 full answer/working appendices.

The module groups context fragments that share one or more question numbers into a single logical context group. Every question is assigned to exactly one group; every original fragment image remains available within that group. The module uses the final \`selected-question\` image for each question. Two duplicate image variants in VWO 2026-I (questions 3 and 5) were visually compared and explicit file overrides were recorded in the builder and dataset audit.

The full source images and PDFs are linked to the immutable source commit. The Bioscope repository therefore does not duplicate the full multi-hundred-megabyte Examenverwerker asset collection.

### 32.4 Classification and answer-type safeguards

The existing theme/concept rubric has **519 exact question-key matches** for 2024–2026. The crosswalk was checked by level, year, period and question number: no missing, duplicate or extra keys. Only this classification metadata is reused; no question text, answer model, image or exam record from the rejected Claude export is reused.

The **172 questions from 2023** remain available for practice but are explicitly marked as not yet thematically classified. No theme or concept is inferred for them.

There are **19 disagreements** between the reviewed question-type field and the answer-extraction answer-kind field. Both source values are retained. The module interaction type is derived from explicit options, closed-answer form and answer kind. Automatic checking is enabled only when the answer model contains one unambiguous answer letter. Open and closed responses are not automatically marked right or wrong.

### 32.5 Files added or changed in the clean Bioscope branch

- \`examenoefenen.html\`: standalone rebuild; no iframe and no old export loader.
- \`exam-data/bioscope-2023-2026.json\`: normalized 16-exam dataset.
- \`scripts/build-examenoefenen-data.mjs\`: reproducible builder from a local checkout of the pinned source branch.
- \`docs/examenoefenen-brondata.md\`: source inventory, crosswalk and rebuild instructions.
- \`scripts/validate-site.mjs\`: validates new dataset totals, question/context membership, images, documents and classification coverage while retaining separate legacy checks.
- \`tests/examenoefenen-browser-test.cjs\`: Chromium coverage for the new data, context rendering, filters, open/closed/MCQ interaction, answer persistence, source PDFs and mobile layout.
- \`.github/workflows/validate-site.yml\`: includes the new dataset and supports running browser checks on the isolated implementation branch.

### 32.6 Current status and next actions

The data extraction and normalization are complete. The clean implementation branch is not yet merged or live. The remaining work is to run the full GitHub Actions validation, resolve any failures, inspect the rendered module, and only then prepare a review PR.

Do not switch the module back to \`exam-open.json\`, \`exam-mcq.json\`, the seven-exam \`examen-data\` snapshot, or the rejected Claude export. The pinned sixteen-exam Examenverwerker source and the normalized Bioscope dataset above remain the current data contract.


### 32.7 Full-page context access and PR validation

The rebuilt context view retains every selected context-fragment image and now also exposes direct links to the corresponding **full pages in the original opgaven PDF**. Each link uses the reviewed source-page number from the Examenverwerker context selection. The crop is therefore supplementary; it does not replace the full-page source.

A draft review PR has been opened: **PR #49**, head \`bouw/examenoefenen-v13-brondata-clean\`. The first validation run passed the data/frontend validator, legacy exam-asset checks, hidden exam-management JavaScript check and homepage browser check. The practice-module browser test exposed two test-only assumptions:
- the page renders one context group at a time, so the 172 unclassified questions must be counted through the module state, not the current DOM;
- GitHub raw serves the PDF with \`application/octet-stream\` rather than a PDF-specific content type, so the test now verifies the actual \`%PDF-\` file signature.

Both test assumptions have been corrected. The latest changes also test the direct full-page context PDF links and add a syntax check for the reproducible data builder. A fresh complete run is still required before the PR is considered validated.


### 32.8 Final validation result (2026-12-10)

The source-page audit found page numbers for **327 of the 346 context fragments**. This gives **90 context groups** direct page-anchored links to the full original PDF page. The remaining **7 groups** have no reliable page number in the reviewed selection and therefore show a direct link to the complete opgaven PDF instead. The fragment crops never replace the original full-page source.

The final PR validation run is **#3143** on head commit \`1fccb469abdf4aded81e04384a435912acfdd733\`. All applicable jobs completed successfully:
- publication/frontend validation;
- reproducible builder syntax check;
- checkout of the pinned Examenverwerker source manifest and learning dataset;
- exact rebuild and byte-for-byte comparison of \`exam-data/bioscope-2023-2026.json\`;
- existing exam asset/image validation;
- Bioscope library relevance audit;
- hidden exam-management JavaScript validation;
- homepage Chromium test;
- rebuilt exam practice Chromium test.

The browser test confirmed 691 questions, 97 context groups, 346 context fragments, 519 classified questions and 172 unclassified 2023 questions. It also loaded the selected context/question images, opened an original PDF successfully (HTTP 200), tested full-page links and the no-page-number PDF fallback, exercised open/closed/multiple-choice answers and persistence, and found no browser errors or horizontal overflow at 390 px.

PR #49 remains a **draft** and is now targeted at \`ontwikkeling/bioscope-v11-geintegreerd\`. It contains seven files only. It has not been merged or published. PR #48 remains paused.


### 32.9 Hercontrole na verbindingsonderbreking (2026-12-10)

De actuele handover is opnieuw gelezen en de status van PR #49 is rechtstreeks op GitHub gecontroleerd. De implementatie staat nog op `bouw/examenoefenen-v13-brondata-clean`, head `1fccb469abdf4aded81e04384a435912acfdd733`, basis `ontwikkeling/bioscope-v11-geintegreerd`. PR #49 is open, draft, mergeable en niet samengevoegd. PR #48 blijft gepauzeerd.

De nieuwste workflowrun voor deze head is **#3144**, run-ID `48515993918`. Alle relevante jobs zijn afgerond met `success`:
- `validate`
- `homepage-browser`
- `changes`
- `browser-practical`
- `reprocess` is overgeslagen omdat deze wijziging geen brondata-reprocess vereist.

De browserjob is opnieuw daadwerkelijk uitgevoerd en rapporteerde:
- 691 vragen, 97 contextgroepen en 346 contextfragmenten;
- 519 geclassificeerde vragen en 172 expliciet niet-ingedeelde vragen uit 2023;
- context- en vraagafbeeldingen succesvol geladen vanaf de vastgezette Examenverwerker-commit;
- originele opgaven-PDF bereikbaar met HTTP 200 en geldige `%PDF-`-signatuur;
- contextpagina-links en fallback naar het volledige opgavenboekje gecontroleerd;
- open, gesloten en meerkeuze-interacties, antwoordmodelweergave en opslag na verversen gecontroleerd;
- uitwerkbijlage HAVO 2025-I en aanvulling correctievoorschrift HAVO 2026-I aanwezig;
- mobiele viewport van 390 px zonder horizontale overflow;
- geen browserconsolefouten.

De brondata is opnieuw steekproefsgewijs inhoudelijk gecontroleerd. De zestien examendossiers omvatten havo en vwo, elk jaar 2023–2026 en tijdvak 1 en 2. Het genormaliseerde bestand bevat per examen de opgaven-PDF en het correctievoorschrift; aanvullingen en uitwerkbijlagen zijn als afzonderlijke documenttypen gekoppeld. De 19 vraagtype-/antwoordtypeverschillen blijven in de audit bewaard. De module laadt alleen `exam-data/bioscope-2023-2026.json`; de oude exports en de afgekeurde Claude-export worden niet als runtimebron gebruikt.

**Beoordeling:** de technische en functionele CI-validatie van de herbouw is geslaagd. Dit is nog geen publicatiebesluit. PR #49 blijft bewust draft totdat de visuele beoordeling van de daadwerkelijke pagina en de laatste inhoudelijke controle zijn afgerond. Niet samenvoegen en niet publiceren zonder die review.

Eerstvolgende werkzaamheden:
1. Voer een gerichte visuele review uit van de oefenpagina op desktop en mobiel, met bijzondere aandacht voor de grootte/leesbaarheid van lange context- en vraagfragmenten, de volgorde van meerdere contextfragmenten, de contextnavigatie en de antwoordpanelen.
2. Controleer in die review ook of de contextgroepen in de praktijk begrijpelijk blijven wanneer verschillende fragmenten één gedeelde vraagnummerreeks hebben en wanneer een contextgroep meerdere vragen bevat.
3. Controleer de 16 examenmetadata en documentkoppelingen tegen de broninventaris; de huidige geautomatiseerde tests controleren documenttypen/aantallen en testen een representatieve PDF plus de bijzondere bijlagen, maar downloaden niet elk van de 36 PDF's afzonderlijk.
4. Noteer eventuele visuele of inhoudelijke correcties op de clean branch, voer daarna de volledige workflow opnieuw uit en werk deze handover bij.
5. Pas na geslaagde review PR #49 uit draft halen en ter samenvoeging aanbieden. PR #48 blijft gepauzeerd totdat PR #49 de juiste herbouw heeft vervangen en de oude implementatie veilig kan worden opgeruimd.

Bij deze hercontrole zijn geen applicatiebestanden, databestanden, afbeeldingen of PDF's gewijzigd. Alleen deze handover is aangevuld.



### 32.10 Visuele verfijning en uitgebreidere broncontrole (2026-12-10)

Tijdens de vervolgreview van PR #49 is een concreet afbeeldingsprobleem vastgesteld: context- en vraagfragmenten werden op brede schermen geforceerd op 100% van de beschikbare kolombreedte gezet. Daardoor konden bronafbeeldingen met een kleinere intrinsieke breedte onnodig worden opgeschaald. In `examenoefenen.html` is dit aangepast: afbeeldingen behouden hun intrinsieke breedte en worden alleen verkleind wanneer de beschikbare schermbreedte dat vereist. Dit voorkomt kunstmatige vergroting en houdt de bronpixels zo scherp mogelijk.

De browsercontrole is uitgebreid met twee aanvullende controles:
- de gerenderde breedte van context- en vraagfragmenten mag op desktop niet groter zijn dan de intrinsieke bronbreedte;
- alle 36 PDF-koppelingen in de zestien examenrecords worden gecontroleerd met een HTTP HEAD-verzoek. De verwachte documentinventaris is expliciet vastgelegd: 16 opgavenboekjes, 16 correctievoorschriften, 2 aanvullingen en 2 uitwerkbijlagen. De bestaande inhoudscontrole blijft daarnaast een representatieve PDF daadwerkelijk ophalen en de `%PDF-`-signatuur controleren.

Bij deze uitbreiding bleek dat wijzigingen aan `tests/examenoefenen-browser-test.cjs` niet in de push-pathfilter van `.github/workflows/validate-site.yml` stonden. Daardoor zou een volgende wijziging van uitsluitend deze test niet automatisch een workflow starten. De test is nu aan de push-pathfilter toegevoegd.

De drie wijzigingen staan op PR-branch `bouw/examenoefenen-v13-brondata-clean`. Workflowrun **#3147** controleerde de CSS-wijziging en slaagde; die run gebruikte nog de vorige versie van de browser-test. De volledige nieuwe controle wordt uitgevoerd in workflowrun **#3148**, gestart op commit `ef41d3587f480b018cedfd2af8b5b19b9c277b1e`. Op het moment van deze handover-aanvulling is de dataset-/frontendvalidatie geslaagd en lopen de twee Chromium-jobs nog. De definitieve uitkomst van run #3148 moet hierna nog worden toegevoegd.

PR #49 blijft draft en wordt niet samengevoegd of gepubliceerd voordat run #3148 is geslaagd en de resterende visuele/inhoudelijke beoordeling is afgerond.



### 32.11 Uitkomst uitgebreide visuele en bron-PDF-controle

Workflowrun **#3148** is op commit `ef41d3587f480b018cedfd2af8b5b19b9c277b1e` volledig geslaagd. Alle toepasselijke jobs zijn `success`: `validate`, `browser-practical` en `homepage-browser`; `changes` en `reprocess` zijn terecht overgeslagen.

De bijgewerkte Chromium-test heeft nu daadwerkelijk bevestigd:
- contextafbeelding: bron 745 px breed, gerenderd 745 px;
- vraagafbeelding: bron 745 px breed, gerenderd 745 px;
- alle **36 van de 36** officiële PDF-koppelingen geven HTTP 200 via HEAD;
- documenttypen kloppen: 16 opgavenboekjes, 16 correctievoorschriften, 2 aanvullingen en 2 uitwerkbijlagen;
- een representatief opgavenboekje is daarnaast volledig opgehaald en heeft de geldige PDF-signatuur;
- de volledige bestaande oefenproef blijft slagen: 691 vragen, 97 contextgroepen, 346 contextfragmenten, 519 geclassificeerd en 172 ongeclassificeerd;
- mobiele viewport 390 px: documentbreedte exact 390 px, geen horizontale overflow;
- geen browserconsolefouten.

Ook is de workflow aangepast zodat wijzigingen aan `tests/examenoefenen-browser-test.cjs` voortaan zelf de push-validatie starten. De eerdere CSS-commit is daarmee niet alleen technisch gecontroleerd; ook de nieuwe broncontrole is op de actuele PR-head uitgevoerd.

**Status:** de technische CI en de uitgebreide PDF-/resolutiecontroles zijn geslaagd. De resterende beoordeling betreft nog de menselijke inhoudelijke/visuele review van verschillende contextgroepen en de vraag of de samenhang en volgorde van meerdere fragmenten overal logisch en goed leesbaar zijn. De bestaande CI controleert niet alle 97 groepen visueel. PR #49 blijft draft en wordt niet samengevoegd of gepubliceerd voordat die review is afgerond.



### 32.12 Screenshots voor menselijke review beschikbaar

Om de resterende visuele review concreet te maken, maakt de Chromium-test nu twee screenshots van de oefenmodule:
- desktop (1440 px);
- mobiel (390 px).

Voorafgaand aan de screenshots worden alle context- en vraagafbeeldingen van de eerste contextgroep expliciet geladen en gedecodeerd. Zo bevat de voorbeeldweergave niet alleen het eerste lazy-loaded fragment, maar de volledige voorbeeldgroep met de twee contextfragmenten en de bijbehorende vragen.

De workflow uploadt deze afbeeldingen als artifact **`exam-practice-browser-review`**. De artifact is aangemaakt in run **#3152**, ID `16398249132`, en blijft beschikbaar tot **2026-12-17**. De run is volledig geslaagd op actuele PR-head `b751a511b7c7807384528e3ace1c6c1e0e9827ed`: `validate`, `browser-practical` en `homepage-browser` zijn alle drie `success`. De browserproef bevestigt opnieuw de 36 bereikbare PDF's, de afbeeldingsresoluties, de mobiele breedte en alle bestaande functionele interacties.

De screenshots maken een gerichte visuele controle mogelijk, maar vervangen de inhoudelijke beoordeling van de overige contextgroepen niet. Nog te beoordelen: representatieve contextgroepen met drie of meer fragmenten, gedeelde vraagnummerreeksen, lange fragmenten en de visuele aansluiting tussen context en vraagkaarten. PR #49 blijft draft.



### 32.13 Handmatige screenshotinspectie en vergroting op mobiel

De artifacts van workflowrun #3152 zijn daadwerkelijk geopend en visueel beoordeeld. De eerste contextgroep (twee afzonderlijke contextfragmenten en vier bijbehorende vragen) is op desktop logisch opgebouwd: contextfragmenten staan in volgorde, de vraagkaarten volgen daar direct op en de antwoordpanelen zijn goed van elkaar te onderscheiden. De bronafbeeldingen blijven op desktop op hun intrinsieke breedte van 745 px staan; er is geen kunstmatige vergroting meer.

Op mobiel blijft de hele groep binnen de 390 px viewport en is er geen horizontale overflow. De afbeeldingen worden daardoor uiteraard kleiner weergegeven; de tekst in sommige examenfragmenten is op een telefoonscherm niet comfortabel op normale schaal te lezen. Daarom zijn de context- en vraagafbeeldingen nu rechtstreeks aanklikbaar en openen ze in een nieuw tabblad op hun oorspronkelijke afbeeldingsgrootte. Ook staat er een expliciete link in het onderschrift. De browser-test controleert dat de linkbestemming exact gelijk is aan de bronafbeelding.

Deze laatste wijziging staat op de PR-branch als commits `374ca80bb0cb1c6951514b24e6e7ed1e1e01dd53` en `c224da5823f7e53262bcd5b6e1967bfc29406282`. De dataset-/frontendvalidatie is in workflowrun #3154 al geslaagd; de Chromium-proef en screenshotupload liepen tijdens het schrijven van deze handover nog. De run moet worden gecontroleerd voordat de nieuwe klikbare afbeeldingen als gevalideerd worden beschouwd.

De menselijke review is vooralsnog gebaseerd op één representatieve groep. Nog nodig: meerdere andere groepen, met nadruk op drie of meer contextfragmenten, herhaalde bronpagina's, gedeelde vraagnummerreeksen en zeer lange vraagfragmenten. PR #49 blijft draft.



### 32.14 Review van complexe contextgroepen en schone screenshots (2026-12-10)

De mobiele screenshot werd bij de eerste implementatie pas na de interactietests gemaakt. Daardoor konden eerder ingevulde antwoorden en geopende antwoordmodellen in de afbeelding terechtkomen. Dit is gecorrigeerd: desktop- en mobiele screenshots van de eerste contextgroep worden nu direct na het laden gemaakt, vóórdat de browserproef antwoordvelden, meerkeuzeopties of antwoordmodellen bedient. De mobiele screenshot toont daarmee de ongewijzigde beginsituatie.

De browserproef is daarna inhoudelijk uitgebreid. De module geeft voor de testinterface ook het aantal contextfragmenten, vraagfragmenten en de vraagnummerreeks per contextgroep terug. De test kiest automatisch de contextgroep met de meeste contextfragmenten (met minimaal drie fragmenten), laadt alle context- en vraagafbeeldingen, controleert dat alle afbeeldingen geladen zijn en niet boven hun bronresolutie worden opgeschaald, en maakt desktop- én mobiele screenshots. Ook wordt op mobiel expliciet gecontroleerd dat deze complexe groep geen horizontale overflow veroorzaakt.

De automatisch geselecteerde complexe groep is:
- examen: **havo 2024 tijdvak 2**;
- context: **Context bij vragen 26–36**;
- **7 contextfragmenten**;
- **11 vragen**, doorlopend genummerd 26 t/m 36;
- **18 afbeeldingen** in totaal voor context en vragen;
- mobiel: viewport 390 px en documentbreedte 390 px, dus geen horizontale overflow.

De screenshots zijn handmatig bekeken. De zeven contextfragmenten staan in volgorde boven de elf bijbehorende vraagkaarten. De verschillende vraagtypen, waaronder open en meerkeuzevragen, zijn herkenbaar en blijven binnen dezelfde contextgroep. Ook op mobiel blijft de groep als geheel bruikbaar; de bronafbeeldingen zijn klein weergegeven om binnen de viewport te passen, maar zijn via de afbeeldinglinks op ware grootte te openen. De eerste groep heeft bovendien een schone mobiele beginscreenshot zonder ingevulde antwoorden of geopende antwoordmodellen.

De aanvullende controles staan in workflowrun **#3160**, op commit `43ad57ee01753980211f3a1d014a768611107718`. Alle toepasselijke jobs zijn geslaagd: `validate`, `homepage-browser` en `browser-practical`. De browserproef bevestigde opnieuw de 36 bereikbare officiële PDF's, 691 vragen, 97 contextgroepen, 346 contextfragmenten, geen browserconsolefouten en geen mobiele overflow. De reviewbeelden zijn als artifact `exam-practice-browser-review` opgeslagen (artifact ID `16402371606`, beschikbaar tot 17 december 2026).

**Resterende review:** de automatische visuele proef dekt nu zowel een gewone contextgroep als de groep met de meeste contextfragmenten. Een aanvullende steekproef van contextgroepen met afwijkende opbouw (bijvoorbeeld één contextfragment met veel vragen, of een context met lange samengestelde vraagafbeeldingen) blijft nuttig. PR #49 blijft draft; er is niet samengevoegd of gepubliceerd.


### 32.15 Contrasterende contextgroep: datasetcontrole en testcorrectie (2026-12-10)

Workflowrun **#3161** (run-ID `48538683615`) is afgerond. De dataset-/frontendvalidatie en homepage-Chromium-test zijn geslaagd, maar de aanvullende browserproef faalde op een onjuiste testaanname: de test eiste een contextgroep met precies één contextfragment. Een rechtstreekse telling in de vastgezette dataset `exam-data/bioscope-2023-2026.json` laat zien dat geen van de 97 contextgroepen één fragment heeft. De verdeling is: 26 groepen met 2 fragmenten, 26 met 3, 19 met 4, 19 met 5, 4 met 6 en 3 met 7 fragmenten.

De test is daarom niet aangepast door de brondata te veranderen. De contrasterende steekproef is gecorrigeerd naar een bestaande groep met het kleinste aanwezige aantal fragmenten (2) en minimaal 8 vragen. De kandidaat met de meeste vragen binnen die selectie wordt gebruikt. De test controleert opnieuw de daadwerkelijke fragmenttelling, alle afbeeldingslading en bronresolutie, plus de mobiele breedte zonder horizontale overflow. Screenshotbestanden zijn hernoemd naar `examenoefenen-twee-fragmenten.png` en `examenoefenen-twee-fragmenten-mobiel.png`; er wordt niet langer een niet-bestaande één-fragmentgroep gesuggereerd.

De testcorrectie staat op de PR-branch in commit `97e8726886f3591b8800c72cfdcd5471d340d77e`. De daaropvolgende push-validatie is gestart als workflowrun **#3163**, run-ID `48540352128`. Op het moment van deze aanvulling lopen de jobs `validate`, `browser-practical` en `homepage-browser`; de definitieve uitkomst en de visuele beoordeling van de twee-fragmentgroep moeten nog worden toegevoegd zodra de run is afgerond.

PR #49 blijft draft en niet samengevoegd. De dataset zelf is ongewijzigd gebleven.


### 32.16 Succesvolle contrasterende contextgroep-review (2026-12-10)

Workflowrun **#3163** (run-ID `48540352128`) is volledig geslaagd op PR-head `97e8726886f3591b8800c72cfdcd5471d340d77e`. De toepasselijke jobs `validate`, `browser-practical` en `homepage-browser` zijn alle drie `success`; `changes` en `reprocess` zijn terecht overgeslagen.

De browserproef bevestigt opnieuw:
- 691 vragen, 97 contextgroepen en 346 contextfragmenten;
- 519 geclassificeerde vragen en 172 expliciet ongeclassificeerde vragen uit 2023;
- bronafbeeldingen geladen en niet opgeschaald boven hun intrinsieke breedte (745 px in de representatieve controle);
- alle **36 officiële PDF-bronverwijzingen** gecontroleerd; representatief opgavenboekje HTTP 200;
- geen browserconsolefouten;
- mobiel 390 px: documentbreedte exact 390 px, geen horizontale overflow.

De contrasterende steekproef is nu daadwerkelijk uitgevoerd op **HAVO 2024 tijdvak 1 – Context bij vragen 36–45**: 2 contextfragmenten, 10 vragen en 12 context-/vraagafbeeldingen. Alle afbeeldingen zijn geladen en op bronresolutie gecontroleerd. De complexe steekproef blijft **HAVO 2024 tijdvak 2 – Context bij vragen 26–36**: 7 contextfragmenten, 11 vragen en 18 afbeeldingen. Ook deze groep blijft zonder mobiele overflow.

De desktop- en mobiele screenshots van beide groepen zijn handmatig geopend en bekeken. De twee contextfragmenten van de compacte groep staan vóór de bijbehorende vraagkaarten; de lange reeks vragen blijft in één logische groep. Op mobiel past de gehele pagina binnen de 390 px breedte. De tekst in de afbeeldingsfragmenten is op de kleine weergave vanzelfsprekend beperkt leesbaar; de afbeeldingen kunnen rechtstreeks op ware grootte worden geopend. Dit is een bewuste leesbaarheidsvoorziening, geen reden om de bronafbeeldingen op mobiel te forceren naar een bredere pagina.

Reviewartifact **exam-practice-browser-review**, ID `16403505052`, bevat zes screenshots: desktop en mobiel van de beginsituatie, de zeven-fragmentgroep en de twee-fragmentgroep. Beschikbaar tot **17 december 2026**. [Artifact in workflowrun #3163](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/48540352128/artifacts/16403505052).

**Beoordeling:** de technische validatie en de aanvullende visuele steekproef van zowel een compacte als een complexe contextgroep zijn geslaagd. De dekking blijft een steekproef, geen handmatige inspectie van alle 97 groepen. De data is ongewijzigd. PR #49 blijft draft en is niet samengevoegd of gepubliceerd; voor een volgende stap resteert een bredere inhoudelijke controle van de contextindeling en een besluit over het review-/integratiemoment.


### 32.17 Volledige structurele audit van alle contextgroepen (2026-12-10)

Naast de visuele steekproef is de volledige genormaliseerde dataset `exam-data/bioscope-2023-2026.json` op de PR-branch structureel doorgelicht. Resultaat:
- alle **97 contextgroepen** bevatten samen exact **691 vraag-ID's**;
- alle **691 vragen** komen precies één keer in een contextgroep voor;
- geen ontbrekende of onbekende vraag-ID's;
- geen contextgroep met een onderbroken vraagnummerreeks;
- geen contextfragment dat vraag­nummers buiten de eigen contextgroep claimt;
- fragmentverdeling: 26 groepen met 2 fragmenten, 26 met 3, 19 met 4, 19 met 5, 4 met 6 en 3 met 7 fragmenten.

Deze controle bevestigt de relationele consistentie van de groepsindeling, niet de semantische juistheid van iedere contextgrens. Daarvoor blijft de oorspronkelijke examenpagina en inhoudelijke beoordeling leidend. De visuele steekproef uit §32.16 vormt aanvullend bewijs voor twee uiteenlopende groepsgroottes.

De handover-update van §32.16 triggert ook de reguliere Examenverwerker-bronworkflow **#3068** (run-ID `48541803234`). Deze workflow controleert de Examenverwerker-bronbranch; hij is gescheiden van de geslaagde Bioscope-validatie #3163. De status van #3068 moet afzonderlijk worden gevolgd.


### 32.18 Examenverwerker-bronworkflow en diagnose VWO-examen (2026-12-10)

De afzonderlijke Examenverwerker-workflow **#3068** (run-ID `48541803234`, bronbranch `bouw/examenverwerker-0.19-voorzichtig`, commit `325892103596effc0887b5d5b7187a10fc1f7a21`) is volledig geslaagd. Beide jobs zijn `success`:
- Python-testset, JavaScript-syntaxcontrole en diagnose van een echt vwo-examen;
- Windows-startcontrole en opbouw van de normale, schone update.

De geïsoleerde Windows-starttest startte versie **0.19.38** op `127.0.0.1:8000`. De server en console sloten automatisch nadat het laatste browsertabblad werd gesloten. De normale update bevat 97 bestanden en is als artifact `examenverwerker-0.19.38` (ID `16403602662`) beschikbaar tot 9 januari 2027. De diagnosebestanden zijn artifact `examenverwerker-019-diagnostics` (ID `16404755115`), beschikbaar tot 17 december 2026. De update is gebouwd en getest; dit betekent niet dat deze al op de lokale computer is geïnstalleerd.

De diagnose betreft `vw-1018-a-26-2-o.pdf` (18 PDF-pagina's; samengevoegde afbeelding 745 × 15.136 px). De diagnose herkende de vraagstarts **1 t/m 39**. Er zijn 63 automatische fragmentvoorstellen en **0 vraag/context-overlaps** gerapporteerd. De voorstellen omvatten 24 contextfragmenten en de bijbehorende vraagfragmenten. De contextvoorstellen zijn gebaseerd op inhoud vóór de eerste vraag op een pagina of op inhoud tussen twee vraagstarts.

Aandachtspunt voor het leerwerk: enkele automatische contextvoorstellen zijn erg smal (onder meer 29, 66, 75, 77, 82 en 84 px). Dat kan een korte inleiding of figuur zijn, maar alleen de afmeting bewijst niet of de contextgrens inhoudelijk goed ligt. De lange afbeelding is daarom niet als volledig semantisch gevalideerd aangemerkt. Deze diagnose bevestigt wel dat de overlapbeveiliging voor dit examen geen overlap opleverde en dat alle 39 vraagstarts zijn gevonden. De brondata en de Bioscope-dataset zijn niet gewijzigd.

[Workflow #3068](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/48541803234) · [Diagnose-artifact](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/48541803234/artifacts/16404755115) · [Normale update 0.19.38](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/48541803234/artifacts/16403602662).


### 32.19 Verdiepte audit van contextselecties in de vastgezette leerdata (2026-12-10)

De volledige leerdata op de vastgezette broncommit `5d97a346394848f0079e6dd48cc83abf8022c629` is aanvullend doorgelicht op selectie- en contextmetadata. Dit is een audit van de 16 examens die de Bioscope-dataset voeden, niet alleen van één diagnose-examen.

Resultaten over alle **346 contextselecties** en **691 vraagselecties**:
- alle 346 contextrecords hebben een corresponderende selectie met dezelfde ID;
- alle 346 contextrecords staan op `reviewed: true`;
- 80 contextselecties zijn handmatig aangemaakt en 266 zijn automatisch voorgesteld;
- bij alle 346 selecties vallen de toegewezen vraagnummers binnen de opgeslagen `from_question`–`to_question`-reeks;
- geen lege vraagnummertoewijzing of ongeldige verticale selectiegrens;
- geen geometrische overlap tussen context- en vraagselecties;
- geen geometrische overlap tussen twee contextselecties onderling;
- geen geometrische overlap tussen twee vraagselecties onderling.

Daarmee is nu niet alleen de 691-vragen-toewijzing structureel gecontroleerd (§32.17), maar ook de geometrische onderlinge scheiding van alle geselecteerde context- en vraagfragmenten. De audit bevestigt dat de bronselecties geen context/vraag-overlap bevatten. Dit bewijst niet zelfstandig dat iedere afbeelding inhoudelijk de juiste context toont of dat elk contextfragment didactisch bij de bedoelde vragen hoort; daarvoor blijft visuele broncontrole nodig. De brondata en de gegenereerde Bioscope-JSON zijn niet gewijzigd.

### 32.20 Visuele steekproef van twee complexe contextgroepen (2026-12-10)

Als vervolg op de structurele audits (§32.17 en §32.19) zijn de daadwerkelijk geselecteerde context-PNG's van twee complexe groepen afzonderlijk geopend en visueel beoordeeld. Dit is een controle van de gepubliceerde uitsneden, niet een volledige vergelijking met iedere oorspronkelijke PDF-pagina.

**VWO 2026 tijdvak 1 — context bij vragen 28–36**
- 7 opeenvolgende contextfragmenten, bronpagina's 12–15.
- De fragmenten vormen inhoudelijk een herkenbare doorlopende context over CRISPR en bruin/beige vetweefsel: introductie, beeldmateriaal, UCP1-mechanisme, CRISPR-aanpak, muizenonderzoek en resultaatgrafiek.
- De afbeeldingen en tekst zijn zichtbaar in de uitsneden; in deze steekproef is geen evidente afgekapt tekstregel of ontbrekend fragment geconstateerd.
- De fragmentvolgorde sluit aan op de oplopende bronpagina's en de vraagbereiken in de metadata.

**HAVO 2026 tijdvak 1 — context bij vragen 36–43**
- 4 opeenvolgende contextfragmenten; de bronpagina's ontbreken in de opgeslagen selectiemetadata.
- De fragmenten vormen een herkenbare context over mastitisbestrijding zonder antibiotica: introductie en melkklierwerking, onderzoeksachtergrond, toediening van antistoffen en het effect daarvan.
- De inhoud is in de uitsneden leesbaar en de volgorde is logisch. Er is geen evidente afkapping of ontbrekend fragment geconstateerd.
- Omdat de bronpaginanummers ontbreken, kan deze controle de fragmenten niet zelfstandig terugplaatsen op specifieke PDF-pagina's. De module moet daarom de bestaande fallback naar het volledige opgavenboekje blijven aanbieden; er zijn geen paginanummers afgeleid of ingevuld.

**Beoordeling en vervolg**
- Beide groepen zijn bruikbaar als visuele voorbeelden van meerfragment-contexten; de geselecteerde uitsneden tonen een samenhangende inhoudelijke opbouw.
- Dit blijft een beperkte steekproef. Het bewijst niet dat alle 346 contextfragmenten inhoudelijk juist zijn afgebakend of dat alle 97 groepen semantisch zijn gecontroleerd.
- Geen bronselecties, vraag-/contextkoppelingen, afbeeldingen, datasetbestanden of detectorregels zijn gewijzigd.
- De resterende inhoudelijke review kan zich richten op contextgroepen met afwijkende vraagbereiken, ontbrekende paginametadata en meerdere opeenvolgende fragmenten op dezelfde bronpagina.

### 32.21 Visuele controle van contextfragmenten op dezelfde bronpagina (2026-12-10)

Aanvullend op de steekproeven in §32.16 en §32.20 is de VWO 2026 tijdvak 1-contextgroep bij vragen 28–36 opnieuw op fragmentniveau bekeken, met speciale aandacht voor meerdere selecties op dezelfde bronpagina.

**Gecontroleerde fragmenten**
- Bronpagina 12: fragment 17 (y=8796–9171) en fragment 18 (y=9226–9635).
- Bronpagina 13: fragment 19 (y=9818–9929) en fragment 20 (y=10264–10416).
- Bronpagina 14: fragment 21 (y=10480–10924) en fragment 22 (y=10990–11218).
- Bronpagina 15: fragment 23 (y=11365–11658).

**Visuele bevindingen**
- Fragment 17 bevat de introductie over CRISPR en de drie typen vetcellen; fragment 18 vervolgt met de beschrijving en PET-afbeeldingen van bruin vetweefsel. De twee selecties op pagina 12 zijn dus opeenvolgende, inhoudelijk aanvullende delen, geen dubbele uitsneden.
- Op pagina 13 vervolgt fragment 19 met de UCP1-eiwitfunctie; fragment 20 bevat de onderzoeksaanpak om witte vetcellen met CRISPR te veranderen. De uitsneden tonen verschillende opeenvolgende onderdelen.
- Op pagina 14 bevat fragment 21 de CRISPR-/Cas-aanpak met schema; fragment 22 beschrijft de muizenproef. Ook dit zijn afzonderlijke delen van de context.
- Pagina 15 bevat in fragment 23 de grafiek met de uitkomsten van de muizenproef. De volgorde van tekst, schema, onderzoeksopzet en resultaten is inhoudelijk logisch.
- De geselecteerde grenzen laten tussen opeenvolgende uitsneden op dezelfde pagina een positieve verticale tussenruimte zien (55 px op pagina 12, 93 px op pagina 13 en 66 px op pagina 14). Er is dus geen geometrische overlap; de fragmenten sluiten ook visueel niet dubbel op elkaar aan.

**Beoordeling**
- Deze groep is een bruikbaar positief voorbeeld van meerdere contextselecties op één bronpagina: fragmenten zijn aanvullend en volgen de leesvolgorde.
- De visuele controle ondersteunt de bestaande groepering van vragen 28–36. Er is geen reden om de bronselecties, vraagkoppelingen of builder te wijzigen.
- Dit is een gerichte steekproef van één groep en geen bewijs dat alle selecties op dezelfde pagina inhoudelijk juist zijn.
- Dataset, bronafbeeldingen, builder en rubricering zijn ongewijzigd gebleven.

### 32.22 CI-scheiding legacy-herbouw en v13-oefendatabase (2026-12-10)

Bij de PR-validatie van de bronbranch werd workflowrun #3168 (run-ID `48576410059`) onderzocht. De hoofdvalidatie en homepage-browsercontrole slaagden, maar de aparte job `reprocess` faalde in `scripts/validate-exam-snippets.py` nadat de oude PDF-/snippet-pipeline de legacy-export `exam-mcq.json` opnieuw had opgebouwd. De foutmeldingen betroffen ontbrekende of afwijkende theme-, concept- en end-rubriceringen in die legacy-export. Dit is niet de validatie van de nieuwe genormaliseerde databundel `exam-data/bioscope-2023-2026.json`; die controle is in dezelfde run geslaagd.

De oorzaak van de onnodige koppeling is de brede CI-filter `exam_processing`, die ieder bestand onder `examenverwerker/**` als reden zag om de oude snippet-herbouw te starten. De oude render-/extractiescripts lezen de PDF's uit `examens/**` en gebruiken de gesynchroniseerde Examenverwerker-bronbestanden niet rechtstreeks. De nieuwe v13-builder gebruikt juist de vastgezette Examenverwerker-synchronisatie.

Daarom is op de afzonderlijke v13-herbouwbranch `bouw/examenoefenen-v13-brondata-clean` de workflowfilter aangepast: `examenverwerker/**` blijft onderdeel van de bredere exam-/browsercontrole, maar triggert niet langer de legacy `exam_processing`-job. De onderbouwing is toegevoegd aan `docs/examenoefenen-brondata.md`. Commit op die branch: `367d8046f13814d8077f722a720bfe1da05f7731`; documentatiecommit: `934694e77837bfc5c25f061b245b7237b99b0113`.

**Begrenzing:** dit verandert geen examendata, legacy-export, rubricering, vraagfragment of bronbestand. Het voorkomt uitsluitend dat wijzigingen in de nieuwe Examenverwerker-bron automatisch de afzonderlijke legacy-herbouw starten. De nieuwe dataset-builder, volledige datasetvalidatie en browserproef blijven actief. De wijziging staat in PR #49 (draft) en is nog niet geïntegreerd. De daaropvolgende PR-validatie moet bevestigen dat de workflowconfiguratie correct werkt.


### 32.23 Workflowfilter bevestigd en volledige v13-CI geslaagd (2026-12-10)

Na de aanpassing van de workflowfilter op PR-branch `bouw/examenoefenen-v13-brondata-clean` (§32.22) is de nieuwe branchcommit ook via de push-trigger volledig gevalideerd. Workflowrun **#3171** (run-ID `48579426181`) is volledig geslaagd:
- `validate`: geslaagd; de gepinde Examenverwerker-brondata is opnieuw verwerkt en de gegenereerde `exam-data/bioscope-2023-2026.json` is byte-voor-byte gelijk aan de ingecheckte dataset; de 691 vragen en fragmenten zijn gevalideerd.
- `browser-practical`: geslaagd; de oefenmodule is in Chromium getest.
- `homepage-browser`: geslaagd.
- `reprocess`: overgeslagen, zoals bedoeld, omdat wijzigingen in `examenverwerker/**` niet langer de oude legacy-PDF-/snippet-herbouw activeren.

De browsercontrole bevestigde opnieuw de volledige inventaris (691 vragen, 97 contextgroepen, 346 contextfragmenten), het laden van 36 officiële PDF-bronverwijzingen en de responsieve weergave zonder horizontale overflow bij 390 px. De complexe HAVO 2026 tijdvak 2-groep bevatte 7 contextfragmenten, 11 vragen en 18 afbeeldingen; de compacte HAVO 2024 tijdvak 1-groep 2 contextfragmenten, 10 vragen en 12 afbeeldingen. Beide groepen zijn door de browsercontrole doorlopen; er waren geen paginafouten. De reviewafbeeldingen staan in artifact [exam-practice-browser-review](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/48579426181/artifacts/16422136008), zeven dagen beschikbaar.

De eerder falende PR-validatie #3168 / run `48579209530` is de oude pull-request-run en gebruikte nog de legacy-herbouw; de foutmeldingen betroffen de oude `exam-mcq.json`-rubriceringen. De daaropvolgende push-run van de bijgewerkte workflow bewijst dat de nieuwe filter werkt: de nieuwe genormaliseerde dataset- en browsercontroles draaien wel, de legacy-herbouw wordt overgeslagen. Er is geen reden om rubriceringen in de nieuwe database aan te passen om die oude fout te maskeren.

**Status en begrenzing:** de workflowconfiguratie en de v13-datasetvalidatie zijn nu bevestigd op de PR-branch. PR #49 blijft draft en niet samengevoegd; er is niets naar de live site gepubliceerd. De visuele browserproef blijft een gerichte steekproef van compacte en complexe contextgroepen, geen handmatige inhoudelijke controle van alle 97 groepen. Volgende inhoudelijke stap: gerichte controle van vraagtypen, antwoordmodellen en vraag-/contextkoppelingen aan de hand van de originele examenpagina's.


### 32.24 Broncontrole en herstel van drie gesloten antwoordvormen (2026-12-10)

Bij de inhoudelijke controle van de vraagtypen bleek dat VWO 2023 tijdvak 1 vragen 17, 18 en 20 in de nieuwe oefendatabase al correct als **gesloten** zijn ingedeeld, maar dat het veld `closedAnswerForm` leeg bleef. De bronanalyse bevatte geen apart `closed_answer_form`-veld. De definitieve vraagfragmenten zijn daarom afzonderlijk geopend en gecontroleerd:
- vraag 17 vraagt expliciet om de periode a of periode b;
- vraag 18 vraagt om aangeboren of verworven afweersysteem;
- vraag 20 vraagt om stimulering (+) of remming (−).

De officiële antwoordmodellen bevestigen deze antwoordvormen, maar de aanvulling is gebaseerd op de instructie in de originele opgavenfragmenten, niet op een gok uit het antwoordmodel. De bronselecties en Examenverwerker-leerdata zijn niet gewijzigd.

Op PR #49 zijn de drie brongecontroleerde uitzonderingen in de dataset-builder vastgelegd en in `exam-data/bioscope-2023-2026.json` verwerkt. De browserregressietest controleert expliciet dat de antwoordvorm in de invoervelden van alle drie vragen verschijnt. De documentatie is aangevuld. Commits op `bouw/examenoefenen-v13-brondata-clean`:
- builder: `d8301d127b189fa3e50894a94130f3706e7a42e9`;
- dataset: `b3908781daeb3dc8c63e846733e9e64673c8ef2f`;
- browserregressietest: `0a49132cf947a4abf22be1d04402be415b5c2573`;
- documentatie: `f36016f6f6db4273dd0c1b7559f8f34ab07951d0`.

De push-validatie op deze branch is gestart als run `48609191679`. De volledige datasetvalidatie, inclusief het opnieuw uitvoeren van de builder en byte-voor-byte vergelijking met de ingecheckte JSON, is **geslaagd**. De browser- en homepage-jobs waren bij het vastleggen van deze paragraaf nog bezig. De legacy `reprocess`-job is overgeslagen, zoals bedoeld (§32.23). De eindstatus moet na afronding van de twee browserjobs worden aangevuld.

De bredere audit liet daarnaast zien dat er 77 gesloten vragen zonder expliciet antwoordvormveld zijn. Dat is niet automatisch een fout: veel vragen gebruiken meerdere genummerde juist/onjuist- of wel/niet-antwoorden, waarvan de antwoordstructuur al in het antwoordmodel staat. Deze 77 gevallen worden niet automatisch van een antwoordvorm voorzien. Alleen brongecontroleerde, expliciete instructies worden als override toegevoegd.


### 32.25 Afronding CI en audit van gesloten antwoordvormen (2026-12-10)

De push-validatie na de drie brongecontroleerde antwoordvormen (§32.24) is inmiddels volledig afgerond. Workflowrun **#3177** (run-ID `48609191679`, PR-head `f36016f6f6db4273dd0c1b7559f8f34ab07951d0`) is geslaagd:
- `validate`: geslaagd, inclusief herbouw en byte-voor-byte vergelijking van de genormaliseerde dataset;
- `browser-practical`: geslaagd, inclusief de drie regressiecontroles voor VWO 2023 tijdvak 1 vragen 17, 18 en 20;
- `homepage-browser`: geslaagd;
- `reprocess`: overgeslagen volgens de bewuste CI-scheiding uit §32.23.

Een aanvullende inventarisatie van de actuele dataset corrigeert het eerder genoemde aantal van 77 niet ingevulde velden: er zijn **94 vragen met interactietype gesloten**, waarvan **20** een expliciete `closedAnswerForm` hebben en **74** dit veld bewust leeg laten. De 74 zijn niet automatisch een defect. Het antwoordmodel bevat bij veel vragen al een reeks afzonderlijke juist/onjuist- of wel/niet-antwoorden. Bij enkele vragen bevat het antwoordmodel juist een inhoudelijk open geformuleerd beoordelingscriterium, ondanks het gesloten interactietype. Het antwoordmodel alleen is daarom geen betrouwbare bron om een invoerformat te reconstrueren.

De drie nieuw toegevoegde antwoordvormen blijven de enige nieuwe uitzonderingen uit deze controle die rechtstreeks aan de oorspronkelijke vraagfragmenten zijn getoetst:
- VWO 2023-I vraag 17: periode a / periode b;
- VWO 2023-I vraag 18: aangeboren / verworven;
- VWO 2023-I vraag 20: stimulering (+) / remming (−).

Op de PR-branch is aanvullend een validatieguard toegevoegd in commit `506613b962c85957afec93ac5001cc2d7e412d09`. Die controleert dat de inventaris 94 gesloten interacties, 20 expliciete antwoordvormen en 74 niet ingevulde antwoordvormen bevat. Zo wordt voorkomen dat ontbrekende antwoordvormen ongemerkt massaal of automatisch worden ingevuld. Voor deze commit is nog geen afzonderlijke Actions-run zichtbaar; de guard moet dus nog door CI worden uitgevoerd.

**Vervolg:** controleer de resterende 74 gesloten vragen steekproefsgewijs aan de hand van hun originele opgavenfragmenten, met prioriteit voor antwoordmodellen die niet uit een eenvoudige reeks juist/onjuist- of wel/niet-items bestaan. Voeg alleen een antwoordvorm toe als de instructie in het vraagfragment die expliciet bevestigt. Controleer daarnaast de 19 verschillen tussen vraagtype- en antwoordtypevelden afzonderlijk; behoud beide bronvelden en verander de interactievorm niet zonder bronbewijs. PR #49 blijft draft en niet samengevoegd; de live site is niet gewijzigd.

Aanvulling op de CI-status: na het toevoegen van de validatieguard is geen nieuwe push-workflowrun zichtbaar voor commit `506613b962c85957afec93ac5001cc2d7e412d09`. GitHub documenteert dat pushes die met de standaard `GITHUB_TOKEN` worden uitgevoerd geen nieuwe workflowrun starten; `workflow_dispatch` en `repository_dispatch` vormen uitzonderingen. De bestaande geslaagde run #3177 valideert dus de voorafgaande PR-head, niet deze laatste guard. De guard is inhoudelijk eenvoudig en sluit aan op de getelde dataset, maar moet nog via een handmatige workflowstart of een normale push met een daarvoor geschikte token worden gevalideerd. Zie [GitHub-documentatie over workflowtriggers](https://docs.github.com/en/actions/concepts/security/github_token).


### 32.26 Broncontrole typeverschillen en antwoordvormen VWO 2026 (2026-12-11)

De 19 verschillen tussen `questionType` en `answerKind` zijn vraag voor vraag geaudit op basis van de originele definitieve vraagfragmenten en de bijbehorende antwoordmodellen. Het verschil is niet automatisch een fout: de velden registreren verschillende bronwaarnemingen. De oefenmodule gebruikt daarom een afzonderlijk afgeleid `interactionType`, zonder de twee bronvelden stilzwijgend te herschrijven.

Bevindingen:
- Meerkeuzevragen met een gesloten bronvraagtype blijven meerkeuze wanneer het antwoordmodel één antwoordletter bevat en de bronanalyse opties bevat. Dit geldt ook voor combinaties als wel/geen of aangeboren/verworven die als A–D-opties zijn aangeboden.
- HAVO 2026-I vraag 41 heeft in de bronanalyse `question_type=open`, maar het definitieve vraagfragment toont vier expliciete beeldopties A–D en het antwoordmodel bevat alleen B. De bestaande afgeleide interactie `meerkeuze` is dus correct; het bronverschil blijft zichtbaar.
- VWO 2026-I vraag 27 en VWO 2026-II vragen 19 en 23 hebben `question_type=open`, maar de originele vraagfragmenten vragen expliciet om per genummerde stelling aan te geven of iets `wel of geen` effect/informatie/oorzaak heeft. Het antwoordmodel bevat overeenkomstige gesloten wel/geen-antwoorden. Deze drie zijn daarom gesloten interacties.

Voor die drie VWO 2026-vragen zijn in de builder expliciete, aan de originele fragmenten getoetste antwoordvormen toegevoegd:
- VWO 2026-I vraag 27: `wel / geen`;
- VWO 2026-II vraag 19: `wel / geen`;
- VWO 2026-II vraag 23: `wel / geen`.

Een afzonderlijke uitzondering betreft VWO 2025-II vraag 24. Het vraagfragment vraagt of de TSH-concentratie hoger of lager was én vraagt expliciet om toelichting. Het correctievoorschrift beoordeelt een inhoudelijke verklaring (TSH lager doordat een hoge T4-concentratie de afgifte remt). Ondanks `question_type=gesloten` is dit dus een open respons. De builder zet alleen het afgeleide `interactionType` voor deze vraag expliciet op `open`; de oorspronkelijke velden `questionType=gesloten` en `answerKind=open` blijven behouden. Een validatieassertie bewaakt deze uitzondering.

Resultaat van deze gecontroleerde wijzigingen op PR-branch `bouw/examenoefenen-v13-brondata-clean`:
- 23 van de 94 gesloten interacties hebben nu een expliciete antwoordvorm;
- 71 antwoordvormen blijven bewust leeg omdat er geen afzonderlijk invoerformat is bevestigd of de bestaande vraagvorm anderszins volstaat;
- de inventaris van 19 bronverschillen blijft behouden;
- VWO 2025-II vraag 24 wordt als open respons aangeboden;
- geen van de 19 bronvelden is overschreven.

Relevante commits:
- Builder VWO 2026 antwoordvormen: `6f93fff465dc29dd2b908eb02803d7cf31a1ca61`;
- dataset VWO 2026 antwoordvormen: `73608164f1ae724e4f5310e9e07f068d46225aab`;
- validatie aantallen 23/71: `6ff0f70a6c54d3da795b6f12da8d2eeae8373303`;
- builder open-responsuitzondering: `16242cea3a35756a20ecc28f6c43651140cf0ce1`;
- dataset VWO 2025-II vraag 24: `6ca157f904871ab3e2d1df517b7cadd9631dce7e`;
- validatie open-responsuitzondering: `80a60ade924ef8f96cfbc450e386f16fbe0977a0`.

**Validatiebeperking:** deze commits zijn via de GitHub-koppeling geplaatst. Er is nog geen nieuwe Actions-run voor de laatste PR-head zichtbaar; de reeds geslaagde run #3177 betreft een eerdere commit. De GitHub-koppeling biedt hier geen workflow-dispatchactie. Voordat PR #49 uit draft wordt gehaald, moet de actuele branch-head door CI worden gevalideerd en moeten de browserflows voor meerkeuze, gesloten wel/geen en open respons opnieuw slagen. De live website blijft onaangeroerd.


### 32.27 Correctie aantallen na open-responsuitzondering en CI (2026-12-11)

Na de broncontrole van §32.26 is VWO 2025-II vraag 24 expliciet van afgeleide interactie `gesloten` naar `open` gezet. Daardoor is de correcte actuele telling:
- **93** gesloten interacties;
- **23** gesloten interacties met expliciet bevestigde antwoordvorm;
- **70** gesloten interacties zonder apart vastgelegde antwoordvorm;
- **19** verschillen tussen de twee oorspronkelijke bronvelden `questionType` en `answerKind` blijven behouden.

De eerdere validatiepoging op commit `80a60ade924ef8f96cfbc450e386f16fbe0977a0` faalde terecht: de validatie verwachtte nog 94 gesloten interacties, terwijl de afgeleide dataset er door de open-responsuitzondering 93 bevatte. Dit was een verouderde controletelling, geen fout in de dataset. De guard is aangepast in commit `0cd962438e1187d84ca0273ef18f7655f77e6f4f`. De dataset- en builderversie zijn verhoogd naar `2026-12-11-v1` (builder commit `390a6ba9a49b832b8c6d71d20840aa598e1d5820`, dataset commit `81a6027e96ab3b9bb2f680444171657af41f3f40`).

CI-status bij deze handover:
- Workflowrun **#3187** (commit `0cd962438e1187d84ca0273ef18f7655f77e6f4f`): validatiejob geslaagd; browserjobs waren bij de laatste controle nog bezig.
- Workflowruns **#3188** en **#3189** bevatten de versie-update en laatste dataset-head; deze zijn bij het schrijven van deze paragraaf nog bezig.
- De eerdere runs #3184–#3186 faalden door de verouderde verwachting van 94 gesloten interacties; run #3186 toont expliciet de assertie `93 !== 94`.
- De browserjobs voor de eerdere commits bleven slagen; de laatste versie moet nog volledig groen worden afgewacht.

**Vervolg:** bevestig dat run #3189 volledig slaagt, inclusief homepage- en praktijkbrowser. Controleer daarna de actuele oefenmodule in de browser voor (a) VWO 2025-II vraag 24 als open respons, (b) VWO 2026-I vraag 27 en VWO 2026-II vragen 19/23 als gesloten wel/geen, en (c) HAVO 2026-I vraag 41 als beeld-meerkeuze. Houd PR #49 draft totdat deze regressiecontrole groen is. De live website blijft onaangeroerd.


### 32.28 Regressietests en reproduceerbare datasetversie 2026-12-11-v1 (2026-12-11)

De builder, genormaliseerde dataset, validatie, CI en documentatie zijn nu op elkaar afgestemd:
- datasetversie: `2026-12-11-v1`;
- 16 examens, 691 vragen, 346 contextfragmenten, 97 contextgroepen;
- 93 gesloten interacties, waarvan 23 met expliciete antwoordvorm en 70 zonder apart vastgelegde antwoordvorm;
- 19 bronverschillen tussen `questionType` en `answerKind` blijven behouden;
- VWO 2025-II vraag 24 wordt als open respons aangeboden;
- VWO 2026-I vraag 27 en VWO 2026-II vragen 19 en 23 worden als gesloten `wel / geen`-vragen aangeboden;
- HAVO 2026-I vraag 41 blijft beeld-meerkeuze en gebruikt een antwoordletterinvoer.

De Chromium-browserregressies zijn uitgebreid voor precies deze vier situaties en de drie VWO 2026 antwoordvormen. Workflowrun **#3191** (commit `0ead37816297d725f3862de65077618fabbb50b7`) heeft de volledige praktijkbrowsercontrole succesvol doorlopen: de nieuwe regressies slagen, de volledige dataset wordt geladen en er zijn geen browserconsolefouten. De validatiejob van die run faalde uitsluitend omdat de CI-omgeving nog de oude datasetversie `2026-12-10-v2` verwachtte.

Die CI-versieverwachting is aangepast naar `2026-12-11-v1`. Workflowrun **#3192** (commit `d36c8162e3fefdfb7bf0b4a8b62b2ba0d16d73ca`) is daarna volledig geslaagd:
- datasetherbouw en byte-voor-byte vergelijking: geslaagd;
- validatie van alle 691 vragen, contexten, afbeeldingen en bronkoppelingen: geslaagd;
- homepage-browser: geslaagd;
- praktijkbrowser: geslaagd;
- legacy `reprocess`: overgeslagen, zoals bedoeld.

De documentatie `docs/examenoefenen-brondata.md` is daarna bijgewerkt in commit `2892b0f4edd57b3b6eeda24bd80f8330257cba93`. De daaropvolgende workflowrun **#3193** voor de actuele PR-head was bij de laatste controle nog bezig. Run #3192 valideert dus al de volledige functionele code en dataset; #3193 moet nog afronden voor de exacte huidige head.

**Vervolg:** controleer de eindstatus van run #3193. Als die volledig slaagt, kan de audit van de vraagtypen en antwoordvormen als afgerond worden beschouwd. PR #49 blijft draft totdat de volledige review van de nieuwe oefenmodule is afgerond; niet samenvoegen en niets naar de live website publiceren zonder expliciete vervolgstap.


### 32.29 Afronding brondata-audit en CI op actuele PR-head (2026-12-11)

De eerder openstaande workflowrun **#3193** is afgerond met conclusie **success** op de actuele PR-head `2892b0f4edd57b3b6eeda24bd80f8330257cba93`. Alle relevante jobs zijn gecontroleerd:
- `validate`: geslaagd;
- `homepage-browser`: geslaagd;
- `browser-practical`: geslaagd;
- `reprocess`: overgeslagen, zoals bedoeld;
- `changes`: overgeslagen.

Daarmee is de reproduceerbare datasetbuild, de datasetvalidatie, de homepage-browsercontrole en de praktijkbrowsercontrole ook op de exacte huidige head groen. De inhoudelijke brondata-audit uit §32.25–§32.28 is hiermee afgerond. De vastgelegde uitzonderingen en aantallen blijven zoals beschreven in §32.28.

PR **#49** staat nog steeds open als **draft**, is niet samengevoegd en heeft head `2892b0f4edd57b3b6eeda24bd80f8330257cba93`. De PR bevat 7 gewijzigde bestanden. Er is niets naar de live website gepubliceerd.

**Vervolg:** voer een afzonderlijke inhoudelijke en visuele eindbeoordeling van de volledige oefenmodule uit, met nadruk op de contextnavigatie, beeldfragmenten, vraagweergave, filters, antwoordinteractie, correctievoorschriften en mobiele bruikbaarheid. CI-groen is noodzakelijk maar op zichzelf geen reden om de PR uit draft te halen of samen te voegen. Houd de live omgeving onaangeroerd.


### 32.30 Cacheversie van de runtime-dataset gecorrigeerd (2026-12-11)

Tijdens de eerste integrale code-review na de brondata-audit is een runtimeprobleem gevonden dat de eerdere CI niet detecteerde: `examenoefenen.html` vroeg de dataset nog op met cachekey `20261210-v2`, terwijl de JSON-dataset inmiddels `2026-12-11-v1` rapporteert. De lokale browserworkflow testte de functionaliteit, maar controleerde de cachekey niet. Daardoor kon een browser/proxy met een oude gecachte response achterblijven bij de actuele dataset.

Dit is gecorrigeerd op PR-branch `bouw/examenoefenen-v13-brondata-clean`:
- HTML-commit `cc1d4486bca4bbab45a05b6b6a9842226198f470`: één expliciete `DATA_VERSION`, gebruikt als queryparameter; de runtime weigert nu ook een JSON-dataset waarvan `dataVersion` niet overeenkomt.
- Browserregressiecommit `0614e96d5aa4951528575c5e9709f7bc66375c88`: test controleert dat de daadwerkelijk opgevraagde dataset-resource cachekey `2026-12-11-v1` bevat.

De eerdere CI-run #3193 blijft geldig voor de voorgaande head, maar valideert deze twee nieuwe commits nog niet. De nieuwe branch-head moet opnieuw volledig door CI. PR #49 blijft draft en niet samengevoegd; live publicatie blijft uitgesloten.


### 32.31 Cachecorrectie volledig groen en functionele review van antwoordinteractie (2026-12-11)

De nieuwe cacheversiecontrole uit §32.30 is volledig door CI gekomen. Workflowrun **#3197** op commit `0614e96d5aa4951528575c5e9709f7bc66375c88` heeft conclusie **success**:
- `validate`: geslaagd;
- `homepage-browser`: geslaagd;
- `browser-practical`: geslaagd;
- legacy `reprocess`: overgeslagen, zoals bedoeld.

De PR-head is hiermee technisch groen. PR #49 staat nog open als draft en is niet samengevoegd.

Bij de daaropvolgende code-review van de oefeninteractie is vastgesteld:
- 93 vragen hebben afgeleide interactievorm `gesloten`;
- 23 daarvan bevatten een expliciet brongecontroleerd `closedAnswerForm`, 70 bewust niet;
- de huidige interface toont voor alle gesloten vragen een vrije tekst-`textarea`; de antwoordvorm verschijnt als hint/placeholder;
- gesloten antwoorden worden niet automatisch goed/fout gerekend; de gebruiker vergelijkt met het officiële antwoordmodel en kan zichzelf scoren;
- automatische controle is bewust beperkt tot meerkeuzevragen met één eenduidige antwoordletter.

De huidige browserregressietests controleren dit gedrag expliciet. Het is dus geen verborgen fout in de implementatie, maar een bewuste beperkte interactievorm. Wel is het een kwaliteitsvraag voor de volgende ontwerpronde: beoordelen of expliciete, eenvoudige antwoordvormen (bijvoorbeeld één keuze uit periode a/b) als selecteerbare opties aangeboden moeten worden, zonder meerstapsvragen zoals de VWO 2026 wel/geen-stellingen ten onrechte tot één keuze te reduceren. Daarvoor moet eerst per antwoordvorm de originele opgave worden bekeken; niet afleiden uit alleen de antwoordmodeltekst.

**Vervolg:** voer een brongecontroleerde inventaris uit van de 23 gesloten antwoordvormen en onderscheid enkelvoudige keuzes van meervoudige/stellinggebonden antwoorden. Ontwerp daarna pas de passende invoercomponenten. Behoud vrije tekst waar de structuur niet betrouwbaar uit de bron kan worden afgeleid. Voeg regressietests toe voor elke nieuwe component. Houd PR #49 draft; niet mergen of live publiceren.


### 32.32 Gestructureerde invoer voor brongecontroleerde gesloten vragen (2026-12-11)

De review van alle 23 expliciet vastgelegde gesloten antwoordvormen is uitgevoerd aan de hand van de definitieve vraagfragmenten. Het gaat om 23 vragen met drie of vier genummerde onderdelen. Per vraag is het aantal onderdelen handmatig vastgelegd in de builder; er wordt niet gegokt op basis van alleen de antwoordmodeltekst.

De dataset bevat nu `closedAnswerItemCount` voor deze 23 gesloten vragen. De runtime toont per genummerd onderdeel een afzonderlijke keuzelijst met de brongecontroleerde categorieën uit `closedAnswerForm`. Een antwoord telt pas als volledig beantwoord wanneer alle genummerde onderdelen zijn ingevuld. De antwoorden worden lokaal opgeslagen en het officiële antwoordmodel blijft de basis voor zelfcontrole. Er is bewust geen automatische goed/foutbeoordeling toegevoegd. De overige 70 gesloten vragen zonder bevestigde antwoordvorm behouden vrije tekstinvoer.

Brongecontroleerde aantallen:
- HAVO 2023-I: vragen 36, 43 en 44 (elk 3 onderdelen).
- HAVO 2023-II: vragen 7, 21 en 40 (elk 3), vraag 35 (4).
- HAVO 2025-I: vragen 4, 19, 26 en 33 (elk 3), vraag 21 (4).
- HAVO 2025-II: vragen 5, 29, 32, 36 en 39 (elk 3).
- VWO 2023-I: vraag 17 (3), vragen 18 en 20 (elk 4).
- VWO 2026-I: vraag 27 (4).
- VWO 2026-II: vragen 19 en 23 (elk 3).

Commits op `bouw/examenoefenen-v13-brondata-clean`:
- builder item-count overrides: `05b3babcdf550135e7bbcb61ae9bfe918c74942a`;
- datasetvelden en versie `2026-12-11-v2`: `57a285edc38c8d05d4cb5d670742d11caf1df65e`;
- structured controls: `0e762c37f37f00a546bfc3779d2a46065e716d1e` en syntax/markup-correctie `4faec03a551af0bb07e9ee9f9e5d1d704185fad4`;
- browserregressies: `d533a7cfba2bdfe28017a2d95ef488dec2d76c0e` en testformatting/cacheversie `d439e8ae0202cde0ea4b8d143ff9751853d100f1`, `8048a5a46efa965edb4bfc9130db1ddc0b00ceda`;
- validatie, CI-versie en documentatie: validator `43afc86a55deaeeb140d9f2a0329a3ecfc1bf830`, workflow `5eeb86a750240ffbe539835010ce5d32fc0fd9f8`, docs `ab29a9d8925c88cd27c2f54fd4dfd38c38ebd052`.
- builder defaultversie bijgewerkt in `37af8afde7d9121501aba7676c28e63e7a6f426b`; browsercachetest op v2 in `8048a5a46efa965edb4bfc9130db1ddc0b00ceda`.

De datasetversie is nu `2026-12-11-v2`; HTML-cachekey, builderdefault en CI-omgeving zijn hierop afgestemd. De nieuwe browserworkflow moet nog volledig slagen op de nieuwste head. Controleer specifiek de 3/4 selectvelden, de volledigheidsvoorwaarde voor het tonen van het antwoordmodel, opslag/herstel na verversen en mobiele weergave. PR #49 blijft draft; niet samenvoegen en niets live publiceren.


### 32.33 Eerste reproduceerbaarheidscontrole en actuele CI-status structured inputs (2026-12-11)

De eerste CI-run na invoering van `closedAnswerItemCount` vond een verschil tussen builder-output en de handmatig bijgewerkte JSON: de builder schrijft de property voor alle vragen (met `null` waar geen gecontroleerd aantal bestaat) direct na `closedAnswerForm`; de eerste datasetupdate bevatte alleen de 23 niet-lege waarden en had een andere propertyvolgorde. Dit was geen inhoudelijke bronafwijking. De dataset is daarna opnieuw opgebouwd qua structuur: de property staat nu bij alle 691 vragen op de exacte builderpositie, met 23 gecontroleerde aantallen en 668 null-waarden.

Workflowrun **#3211** op commit `f2c43e3ffca83a18e917e332d107ff923a0f8c31` heeft de builder-/dataset-bytevergelijking en validatie inmiddels succesvol doorlopen. Homepage- en praktijkbrowser waren bij de laatste controle nog bezig. Na toevoeging van een extra regressietest voor het volledig invullen en herstellen van vier VWO 2026-I antwoorden is workflowrun **#3212** gestart op commit `48cb8f64d5d4ed77233defc0c30de3dad5e31642`; de validatiejob is ook daar inmiddels geslaagd, terwijl de browserjobs nog liepen.

**Vervolg:** wacht op volledige conclusie van run #3212. Bij een browserfout eerst de exacte joblog beoordelen; geen aannames maken op basis van alleen de validatiejob. Als de browserchecks slagen, noteer de volledige groene status en voer daarna nog een visuele controle uit van een drie- en vier-onderdelen gesloten vraag op desktop en mobiel. PR #49 blijft draft en er wordt niets gepubliceerd.


### 32.34 Structured closed-answer controls volledig groen; mobiele regressie toegevoegd (2026-12-11)

Workflowrun **#3212** op commit `48cb8f64d5d4ed77233defc0c30de3dad5e31642` is inmiddels volledig afgerond met conclusie **success**. Alle relevante jobs zijn groen: `validate`, `homepage-browser` en `browser-practical`. De browserpraktijktest bevestigt dat de vierdelige VWO 2026-I vraag pas na invullen van alle vier keuzes het antwoordmodel ontgrendelt en dat alle vier antwoorden na herladen worden hersteld.

De dataset bevat 691 vragen, waarvan 23 gesloten vragen nu een brongecontroleerd aantal invoeronderdelen hebben: 18 vragen met drie onderdelen en 5 vragen met vier onderdelen. De antwoordcategorieën zijn afzonderlijk opgeslagen als `closedAnswerForm`; het aantal genummerde uitspraken staat los daarvan in `closedAnswerItemCount`. Daardoor blijven bijvoorbeeld de drie antwoordcategorieën bij HAVO 2023-II vraag 7 onderscheiden van het aantal van drie uitspraken. De runtime splitst de antwoordcategorieën op de scheiding ` / ` en bouwt voor elk onderdeel een eigen selectveld.

Na de groene run is een aanvullende mobiele regressietest toegevoegd in commit `2a67013b73831dbf342eec1c92cb23da2b01604b`. Deze controleert op viewport 390 px zowel een drieledige HAVO-vraag met drie antwoordcategorieën als de vierledige VWO 2026-vraag, inclusief begrenzing van de invoer binnen de viewport en afwezigheid van horizontale overflow. Workflowrun **#3214** is voor deze commit gestart en stond bij vastlegging nog queued; controleer de volledige run en eventuele browserlog voordat dit als afgerond wordt beschouwd.

PR #49 blijft draft en niet samengevoegd. Geen live publicatie.


### 32.35 Eerste integrale visuele review en verbetering mobiele antwoordinvoer (2026-12-11)

De mobiele regressie uit §32.34 is volledig groen geworden. Workflowrun **#3214** op PR-head `2a67013b73831dbf342eec1c92cb23da2b01604b` heeft alle relevante jobs succesvol afgerond:
- `validate`: geslaagd;
- `homepage-browser`: geslaagd;
- `browser-practical`: geslaagd;
- `changes` en legacy `reprocess`: overgeslagen, zoals bedoeld.

De browserpraktijktest leverde zes screenshots als artifact `exam-practice-browser-review` (artifact-ID `16526644149`). De desktopweergave en mobiele weergave op 390 px zijn visueel geïnspecteerd, inclusief een compacte en een complexe contextgroep. De fragmenten behouden hun bronresolutie en de mobiele pagina heeft geen horizontale overflow. De algemene structuur is rustig en consistent. De mobiele bedieningselementen waren echter relatief klein: filters en antwoordvelden gebruikten 12–13 px tekst en meerdere knoppen/selectvelden hadden een beperkte hoogte.

Daarom zijn op PR-branch `bouw/examenoefenen-v13-brondata-clean` twee gerichte verbeteringen aangebracht:
- HTML-commit `3de4e747077db30954bd3d744785af46a1831b52`: op smalle schermen krijgen interactieve tekstvelden 16 px tekst om onnodige browserzoom bij focus te voorkomen; selectvelden voor gesloten antwoorden en de belangrijkste bedieningsknoppen krijgen minimaal 44 px hoogte.
- Browserregressiecommit `734d68c7860f6405688a813f3faab34fffd68038`: aparte desktop- en mobiele screenshots voor de brongecontroleerde drieledige HAVO- en vierledige VWO-antwoordinvoer worden opgeslagen in het review-artifact.

Bij het vastleggen van deze handover was workflowrun **#3216** voor de HTML-commit nog queued. De PR-head is inmiddels `734d68c7860f6405688a813f3faab34fffd68038`; de volledige CI op deze laatste head moet nog worden gecontroleerd. De nieuwe screenshots moeten daarna daadwerkelijk visueel worden beoordeeld. De eerdere groene run #3214 valideert deze twee nieuwe commits dus niet.

**Vervolg:** controleer de volledige CI op PR-head `734d68c7860f6405688a813f3faab34fffd68038`. Inspecteer vervolgens de nieuwe screenshots van de drie- en vierledige gesloten antwoordinvoer op desktop en mobiel. Controleer specifiek leesbaarheid, selectbreedte, tikoppervlak, antwoordmodelknop en eventuele horizontale overflow. Houd PR #49 draft; niet samenvoegen en niets live publiceren.


### 32.36 Vier extra brongecontroleerde gesloten antwoordvormen (2026-12-11)

Tijdens de visuele controle van de definitieve vraagfragmenten zijn vier aanvullende gesloten vragen gevonden waarvan de antwoordvorm letterlijk in de opgave staat, maar nog niet in de builder als gestructureerde invoer was vastgelegd. Deze vier zijn individueel aan de originele vraagfragmenten gecontroleerd:
- HAVO 2024 tijdvak 1 vraag 8: `juist / onjuist`, drie genummerde uitspraken.
- HAVO 2026 tijdvak 2 vraag 15: `wel een conclusie / geen conclusie`, drie genummerde uitspraken.
- HAVO 2026 tijdvak 2 vraag 30: `juist / onjuist`, drie uitspraken bij Isa, Kate en Mounir.
- VWO 2023 tijdvak 2 vraag 6: `wel / niet`, vier genummerde genotypen.

De vraagfragmenten zijn opgehaald uit de vastgezette Examenverwerker-broncommit `5d97a346394848f0079e6dd48cc83abf8022c629` en visueel beoordeeld. De antwoordmodeltekst is niet gebruikt als enige bron om de opties te reconstrueren. De vier formuleringen zijn toegevoegd aan `closedAnswerFormOverrides` en de onderdeel-aantallen aan `closedAnswerItemCountOverrides` in `scripts/build-examenoefenen-data.mjs`. De JSON-dataset is bijgewerkt naar `2026-12-11-v3`; de runtime-cachekey en browserregressietest zijn mee verhoogd.

De gecontroleerde inventaris groeit daarmee van 23 naar **27 van de 93 gesloten interacties**. De overige 66 blijven bewust vrije tekstinvoer houden totdat hun oorspronkelijke vraagfragment afzonderlijk is beoordeeld. De builder en sitevalidator controleren nu expliciet 27 bevestigde en 66 onbevestigde vormen. De browserregressietest controleert de vier nieuwe vormen en hun aantal selectvelden.

Commits op `bouw/examenoefenen-v13-brondata-clean`:
- builder- en datasetuitbreiding: `341da5971b6f669189e20d1eb2527ad2894622bb`, `ea46567a0bccd8e3c19d14c28147bbddab655880`;
- HTML-cacheversie v3: `ac555a7ddd8a3fc27036c0f66f681a7922cf7c83`;
- browserregressies: `2bfd9732cb49fab8835be27c5c8cbb6997b0bf80`;
- brondata-documentatie: `29a03b1d803a5c49217ff9930860ecab5b1d8ece`;
- validator voor 27/66: `fb9a9e19b4528941e34a039a89dce8bc13a72d6d`;
- builderasserties voor 27/66: `921941c7c040ba2dca662a81da052beb56afe634`;
- workflowdatasetversie v3: `4a7af51e1b721b7acb8b386ad8d059c5176b688e`.

De eerste CI-runs op tussentijdse commits faalden terecht omdat de sitevalidator nog 23/70 verwachtte en de workflow de builder nog met datasetversie v2 uitvoerde. Beide oorzaken zijn gecorrigeerd. Workflowrun **#3226** op de huidige PR-head `4a7af51e1b721b7acb8b386ad8d059c5176b688e` was bij het bijwerken van deze handover nog bezig; de volledige conclusie moet nog worden gecontroleerd. Beoordeel daarna ook de vier nieuwe browsergevallen in het testartifact en bevestig dat de builder-output bytegelijk is aan de vastgelegde v3-dataset.



**Afgeronde CI-controle:** workflowrun **#3226** op de actuele PR-head `4a7af51e1b721b7acb8b386ad8d059c5176b688e` is volledig afgerond met conclusie **success**. Alle relevante jobs zijn groen: `validate`, `homepage-browser` en `browser-practical`. De reproduceerbare builder-output is bytegelijk aan de v3-dataset; de sitevalidator accepteert exact 27 brongecontroleerde en 66 onbevestigde gesloten antwoordvormen; de browserregressietest voor de vier nieuwe vormen is geslaagd. Het artifact `exam-practice-browser-review` (ID `16566232957`) is beschikbaar. De eerdere tussenruns met foutieve validator-/workflowverwachtingen zijn achterhaald door deze volledig groene run.
PR #49 blijft draft; niet samenvoegen en niets live publiceren.


### 32.37 Elf aanvullende brongecontroleerde gesloten antwoordvormen (2026-12-11)

De systematische controle van de resterende gesloten interacties is voortgezet met de originele, definitieve vraagfragmenten uit broncommit `5d97a346394848f0079e6dd48cc83abf8022c629`. Elf HAVO-vragen zijn afzonderlijk visueel beoordeeld. In elk fragment staat expliciet dat per drie genummerde uitspraken juist of onjuist moet worden gekozen:

- HAVO 2024 tijdvak 1: vraag 11, 25 en 44.
- HAVO 2024 tijdvak 2: vraag 14, 17 en 28.
- HAVO 2026 tijdvak 1: vraag 2, 12 en 36.
- HAVO 2026 tijdvak 2: vraag 6 en 19.

De formulering en het aantal van drie invoeronderdelen zijn dus gebaseerd op de opgave zelf, niet afgeleid uit alleen het antwoordmodel. De elf gevallen zijn toegevoegd aan `closedAnswerFormOverrides` en `closedAnswerItemCountOverrides`. De bestaande antwoordmodellen zijn niet gewijzigd.

De dataset is verhoogd naar `2026-12-11-v4`. De telling is nu **38 van de 93 gesloten interacties brongecontroleerd** en **55 nog onbevestigd**. De overige 55 blijven bewust vrije tekstinvoer totdat ook hun originele vraagfragment individueel is gecontroleerd. De browserregressietest bevat elf aanvullende controles; de sitevalidator en builderasserties verwachten 38/55.

Relevante commits op `bouw/examenoefenen-v13-brondata-clean`:
- builder met elf nieuwe vormen en samengevoegde overrides: `1f60debb2b498997f1a0f86af1bfad9f7f9e0daa`;
- dataset v4: `f0a923a0225d331956e21374e4dd5b531d7084e9`;
- browserregressies: `e979c651b9882d2150047a2f8d586ce1e8889a99`;
- sitevalidator: `9dc764a2434ee08a18b2cb6a44f9008c40312e21`;
- brondata-documentatie: `0493a37b10ab033238c033498f3d1887bdaee535`;
- CI-datasetversie v4: `7eaee2f2bf971d2082fe45f2ef6cfc62cfbc1205`.

**Validatiestatus:** de bestanden en aantallen zijn op de branch opnieuw uitgelezen en gecontroleerd. De workflowrun voor de laatste PR-head is nog niet teruggevonden; de builderreproduceerbaarheid en volledige CI moeten dus nog als niet-bevestigd worden beschouwd totdat een run op de actuele PR-head volledig groen is. Controleer daarnaast de browserartifact-screenshots en werk de handover pas daarna bij met de CI-conclusie.

PR #49 blijft draft. Niet samenvoegen, niet publiceren naar main of live.

### 32.38 Zes aanvullende HAVO-vormen uit de vraagfragmenten (2026-12-11)

Een tweede controlebatch bevestigde zes extra vragen. Alle zes tonen expliciet drie genummerde uitspraken met de instructie juist/onjuist:
- HAVO 2024 tijdvak 2: vraag 8.
- HAVO 2026 tijdvak 2: vragen 22, 24, 38, 40 en 45.

De zes zijn gecontroleerd aan de definitieve PNG-vraagfragmenten uit de vastgezette broncommit. De antwoordvorm en het aantal onderdelen zijn letterlijk uit de opgave overgenomen. De dataset kwam daarmee op 44 van 93 bevestigde gesloten interacties en 49 nog onbevestigde.

### 32.39 Zes aanvullende VWO-vormen uit VWO 2023 tijdvak 1 (2026-12-11)

De volgende zes VWO 2023-I-fragmenten zijn visueel gecontroleerd. Alle zes vragen drie juist/onjuist-beoordelingen:
- VWO 2023 tijdvak 1: vragen 5, 9, 10, 16, 29 en 33.

Deze zes zijn opgenomen in de builder, dataset, browserregressietest en sitevalidator. De inventaris kwam hiermee op 50 van 93 bevestigd en 43 onbevestigd.

### 32.40 Zes aanvullende VWO-vormen uit VWO 2023-II en 2024-I (2026-12-11)

Nog zes definitieve vraagfragmenten zijn individueel beoordeeld:
- VWO 2023 tijdvak 2 vraag 3: juist / onjuist, drie onderdelen.
- VWO 2023 tijdvak 2 vraag 7: juist / onjuist, drie onderdelen.
- VWO 2023 tijdvak 2 vraag 25: juist / onjuist, drie onderdelen.
- VWO 2023 tijdvak 2 vraag 29: juist / onjuist, drie onderdelen.
- VWO 2023 tijdvak 2 vraag 35: wel / niet, drie onderdelen.
- VWO 2024 tijdvak 1 vraag 1: juist / onjuist, drie onderdelen.

De datasetversie is verhoogd naar `2026-12-11-v6`. De actuele inventaris telt **56 van de 93 gesloten interacties brongecontroleerd** en **37 onbevestigd**. De overige 37 blijven vrije tekstinvoer totdat hun oorspronkelijke vraagfragment is gecontroleerd. De officiële antwoordmodellen zijn ongewijzigd.

Relevante commits op `bouw/examenoefenen-v13-brondata-clean`:
- VWO 2023-I builder: `10a52464b54dec38ef163ab9f3583cc81388a49b`;
- dataset v5: `8fe3e3131fffa9579605dc24c35b64670846551b`;
- browserregressies v5: `67afd297d37e912bc6239a4f0d161a312f93494e`;
- validator v5: `c131db3df3cf762ed01ae53ea8d40abf2832fd9b`;
- documentatie v5: `1c3258c1a7e107f994b9dddea33095b800f0a174`;
- VWO 2023-II / 2024-I builder: `0622b084c9af085aeebfa834f5585dcb950a45b3`;
- dataset v6: `070506934d091cc68293a764f09a325a25af6d50`;
- browserregressies v6: `a949dd63abf3a487c3dcb477d5b3ba16d77a3ccf`;
- validator v6: `80e328b8701280423a8282abb24f852a446300c3`;
- documentatie v6: `f24e981a40ac9d12ec7a08198acdec8c21c80dfc`;
- CI-cacheversie v6: `b7358c006d46d6d3050f76df20badd7668c5c62b`.

**Validatiestatus:** de v5- en v6-workflows zijn op het moment van deze handover nog bezig. Eerdere tussentijdse runs bevatten achterhaalde verwachtingen en/of een niet-samengevoegde builderoverride; gebruik uitsluitend de nieuwste workflowrun op de uiteindelijke PR-head als releasebewijs. De laatste volledige CI, reproduceerbare buildervergelijking en browserartifact moeten nog worden gecontroleerd. PR #49 blijft draft; niet samenvoegen en niets live publiceren.

### 32.41 Correctie validator en dataset v6-reproduceerbaarheid (2026-12-11)

Bij de eerste CI-runs na de uitbreiding naar 56 gevallen bleek de validator nog 44 bevestigde onderdeel-aantallen te verwachten, terwijl de dataset 56 ingevulde `closedAnswerItemCount`-waarden bevatte. Dit was een onvolledige testverwachting, geen dataprobleem. De validator is gecorrigeerd naar 56 en vastgelegd in commit `94f77183bf273ee86e40c3694addbe90e94d75e7`.

De daaropvolgende workflowrun **#3259** op PR-head `94f77183bf273ee86e40c3694addbe90e94d75e7` heeft inmiddels zowel de algemene sitevalidator als de reproduceerbare buildervergelijking succesvol afgerond. De builderoutput is dus bytegelijk aan de v6-dataset. De resterende Python-/afbeeldingsvalidatie, bibliotheekaudit, homepage-browserproef en browserpraktijktest zijn op het moment van deze aanvulling nog bezig. De run is nog niet als volledig geslaagd te beschouwen.

PR #49 blijft draft. Niet samenvoegen en niets live publiceren.

### 32.42 Zes aanvullende VWO 2024-I-antwoordvormen (2026-12-11)

De visuele broncontrole is voortgezet met zes VWO 2024-I-vraagfragmenten:
- vraag 7: juist / onjuist, drie onderdelen;
- vraag 12: wel / niet, drie onderdelen;
- vragen 14, 16, 21 en 31: juist / onjuist, elk drie onderdelen.

Alle zes instructies en antwoordcategorieën staan expliciet in de originele definitieve vraagfragmenten. De builder, JSON, browserregressietest, sitevalidator en workflowcacheversie zijn verhoogd naar datasetversie `2026-12-11-v7`. De actuele inventaris telt **62 van de 93 gesloten interacties brongecontroleerd** en **31 nog onbevestigd**.

Relevante commits op `bouw/examenoefenen-v13-brondata-clean`: builder `eedc4419fea32c64d2c72b34d7652fdc1f9df65c`; dataset v7 `3d58e53af9d675c976e6f3a3fe1ab5c8dec99795`; browserregressies `77e1279db52090f3487ab2936fae899b58538fe5`; validator `433698e73794327942869e67eabc4db2b2da8914`; documentatie `dd7f46df5dcfb0f1c0fb6c91ad968a6d9c9ad2d9`; CI-versie `830132c20bda688863204d84520f0eeed70e7405`.

**Validatiestatus:** de volledige workflow voor v7 is nog bezig. Eerdere runs voor tussentijdse commits zijn niet leidend. De uiteindelijke PR-head moet de builderbytevergelijking, sitevalidatie, beeld-/bronvalidatie en beide browserjobs succesvol afronden. PR #49 blijft draft; niet samenvoegen en niets live publiceren.

### 32.43 Laatste validatorcorrectie voor dataset v7 (2026-12-11)

De v7-validatorcontrole wees nog één achtergebleven verwachting aan: het aantal vragen met `closedAnswerItemCount` stond op 56, terwijl alle 62 brongecontroleerde antwoordvormen een bevestigd aantal onderdelen hebben. Dit is gecorrigeerd naar 62 in commit `747b949607caf9eaa5b0447e9ba200d37275e7ba`. De dataset zelf bevat 62 formuleringen en 62 itemaantallen; 31 gesloten interacties blijven onbevestigd.

Workflowrun **#3267** op deze validatorcorrectie staat queued. Wacht op de volledige uitkomst van deze nieuwste run en inspecteer de browserartifact voordat de validatiestatus definitief wordt bijgewerkt. PR #49 blijft draft; niet samenvoegen en niets live publiceren.

### 32.44 Correctie examen-ID voor de zes VWO 2024-I-uitzonderingen (2026-12-11)

De buildercontrole op v7 bracht een fout in de zes laatste overrides aan het licht: de vraagvormen waren correct uit de afbeeldingen gelezen, maar de zes waren per ongeluk gekoppeld aan de examen-ID van VWO 2024-II in plaats van VWO 2024-I. De bron-ID is gecorrigeerd naar `aabc9d111d7b4b5ba4fc` en de zes overrides zijn samengevoegd met de bestaande vraag-1-uitzondering. Commit: `25dcb5005a4117a33813235679851812f84fb731`.

Op workflowrun **#3269** is de algemene validator inmiddels geslaagd; de reproduceerbare buildervergelijking loopt nog. Dit is de eerste run waarin de correcte examen-ID is opgenomen. Gebruik alleen deze of een latere run voor de definitieve conclusie. PR #49 blijft draft en niet samengevoegd.

### 32.45 Dataset v8 en runtimecachecorrectie (2026-12-11)

Zes extra VWO 2024-II-vraagfragmenten zijn brongecontroleerd en toegevoegd: vraag 2 (wel/niet, drie onderdelen), vraag 4, 12, 15 en 21 (juist/onjuist, drie onderdelen) en vraag 26 (wel/niet, vier onderdelen). De inventaris staat nu op **68 van de 93 gesloten interacties bevestigd** en **25 nog onbevestigd**. De datasetversie is `2026-12-11-v8`.

De CI op v7 toonde bovendien dat `examenoefenen.html` nog de cache-/dataversie v3 verwachtte. Daardoor kon de browserpraktijktest de dataset niet initialiseren en liep `waitForDataset` uit. Dit is gecorrigeerd naar v8 in commit `eaaf9531e7453567cc638bc2c00beea2bc108ce5`. De eerdere fout was dus een runtimeversie-mismatch; niet een inhoudelijke fout in de browserinteracties.

De builder-, JSON-, test-, validator-, documentatie-, workflow- en runtimebestanden zijn nu op v8 afgestemd. De definitieve CI op de actuele PR-head `eaaf9531e7453567cc638bc2c00beea2bc108ce5` moet nog volledig worden afgewacht. PR #49 blijft draft; niet samenvoegen en niets live publiceren.

### 32.46 V8-validatorverwachting en laatste CI-correctie (2026-12-11)

Na de runtimecachecorrectie bleek de validator nog 62 bevestigde onderdeel-aantallen te verwachten, terwijl de zes VWO 2024-II-vormen de dataset op 68 brengen. Dit is gecorrigeerd naar 68 in commit `9a1a563e89c4785caafa6779037e1208893cc866`. De inhoudelijke telling blijft 68/93 bevestigd en 25/93 onbevestigd.

Workflowrun **#3279** op deze validatorcorrectie is gestart. De validator-, builder- en browserresultaten moeten nog worden afgewacht. De eerdere v7/v8-tussenruns met oude validatorverwachtingen of runtimecacheversie zijn niet leidend. PR #49 blijft draft; niet samenvoegen en niets live publiceren.

**Aanvullende validatorcorrectie:** de daaropvolgende run wees nog de oude verwachting van 31 onbevestigde gevallen aan. Dit is gecorrigeerd naar 25 in commit `b96fe8c33842f6e6258566d58c3e11927950ccf4`. De correcte validatieverwachtingen zijn nu 93 gesloten interacties, 68 ingevulde antwoordvormen, 68 bevestigde itemaantallen en 25 onbevestigde formulieren. Wacht op de CI-run voor deze laatste correctie.

### 32.47 V8-builder en datavalidatie geslaagd (2026-12-11)

Workflowrun **#3281** op PR-head `b96fe8c33842f6e6258566d58c3e11927950ccf4` heeft de volledige `validate`-job succesvol afgerond. Daarmee zijn bevestigd:
- sitevalidatie met 68 expliciete antwoordvormen, 68 bijbehorende aantallen onderdelen en 25 onbevestigde vormen;
- syntaxis van de dataset-builder;
- byte-voor-byte reproduceerbaarheid van `exam-data/bioscope-2023-2026.json` vanuit de vastgezette Examenverwerker-bron;
- validatie van examenfragmenten en bronafbeeldingen;
- bibliotheekrelevantie-audit en syntaxcontrole van de beheerinterface.

De homepage-browser- en browser-practical-jobs zijn nog bezig. De run is daarom nog niet volledig geslaagd; de browserpraktijktest en screenshots moeten nog worden gecontroleerd. PR #49 blijft draft en niet samengevoegd.

**Browserregressiecorrectie:** de run op commit `b96fe8c33842f6e6258566d58c3e11927950ccf4` bevestigde dat de runtime v8 gebruikte, maar de browserregressietest nog cacheversie v3 verwachtte. De testverwachting is nu gelijkgezet op v8 in commit `02e86cdfd1b7ae4df5bdc90920ab264f07184e41`. De inhoudelijke test is nog niet opnieuw groen gevalideerd; wacht op de nieuwste volledige workflow.

### 32.48 V8-datavalidatie opnieuw volledig geslaagd (2026-12-11)

Workflowrun **#3284** op PR-head `02e86cdfd1b7ae4df5bdc90920ab264f07184e41` heeft opnieuw de volledige `validate`-job succesvol afgerond. Dit omvat de sitevalidator, de builder-syntaxis, de byte-voor-byte vergelijking van de v8-dataset met de vastgezette Examenverwerker-bron, de controle van alle vraag-/contextafbeeldingen en bronbestanden, de bibliotheekaudit en de beheerscript-syntaxcontrole.

De homepage-browser- en browser-practical-jobs zijn nog bezig. De cacheversie in de test staat nu op v8, gelijk aan runtime en dataset. Wacht op de browserproef, controleer de screenshots en werk daarna de definitieve CI-conclusie bij. PR #49 blijft draft en niet samengevoegd.

### 32.49 V8 volledig groen en browserbeelden beoordeeld (2026-12-11)

Workflowrun **#3284** op PR-head `02e86cdfd1b7ae4df5bdc90920ab264f07184e41` is volledig **succesvol** afgerond: `validate`, `homepage-browser` en `browser-practical` zijn allemaal groen. De buildervergelijking is bytegelijk; de dataset, bronafbeeldingen, bibliotheekcontrole, beheerscript-syntax en browserinteracties zijn gevalideerd.

De artifact `exam-practice-browser-review` (artifact-ID `16568571464`) is gedownload en visueel beoordeeld. De desktopweergave en mobiele weergave zijn gecontroleerd, waaronder gesloten vragen met drie onderdelen, gesloten vragen met vier onderdelen en contexten met meerdere fragmenten. De vraagfragmenten blijven leesbaar, de invoervelden zijn bruikbaar en de pagina toont geen zichtbare horizontale overflow of layoutbreuk. De aparte homepage-browserartifact is eveneens gegenereerd; de homepage-browserjob is groen.

Definitieve datasetstand: **691 vragen, 97 contextgroepen, 16 examens**; **68 van 93 gesloten interacties brongecontroleerd** en **25 nog onbevestigd**. Die 25 blijven bewust vrije tekstinvoer; er zijn geen antwoordcategorieën afgeleid uit alleen antwoordmodellen. Datasetversie `2026-12-11-v8`.

PR #49: `https://github.com/aadpors/biologie-in-ontwikkeling/pull/49` blijft **open en draft**. Er is niet samengevoegd en niets naar main of live gepubliceerd. Volgende logische taak: de resterende 25 gesloten interacties één voor één aan de definitieve vraagfragmenten toetsen, dezelfde bewijsdrempel handhaven en alleen bevestigde antwoordvormen toevoegen. Houd de datasetbuilder, JSON, validator, browserregressies, runtimecacheversie, documentatie en deze handover steeds synchroon.

### 32.50 Alle resterende gesloten antwoordvormen brongecontroleerd (2026-12-11)

De resterende 25 gesloten interacties in de nieuwe examenoefenmodule zijn één voor één gecontroleerd aan de definitieve vraagfragmenten uit de vastgezette Examenverwerker-broncommit `5d97a346394848f0079e6dd48cc83abf8022c629`. De expliciete instructieregels in de opgaven bevestigen de antwoordcategorieën en het aantal onderdelen:

- VWO 2024-II: vraag 30 — juist / onjuist, 3 onderdelen.
- VWO 2025-I: vragen 1, 7 en 14 — juist / onjuist, 3 onderdelen; vraag 12 — wel / niet, 3 onderdelen; vraag 23 — wel / niet, 4 onderdelen; vraag 25 — wel / niet, 3 onderdelen; vraag 36 — wel / niet, 4 onderdelen.
- VWO 2025-II: vragen 8, 18, 26, 30, 31, 32 en 38 — juist / onjuist, telkens 3 onderdelen.
- VWO 2026-I: vragen 6, 38, 39 en 41 — juist / onjuist, telkens 3 onderdelen.
- VWO 2026-II: vragen 9, 12, 18, 26, 32 en 36 — juist / onjuist, telkens 3 onderdelen.

De inventaris is daarmee **93/93 gesloten interacties brongecontroleerd**; er blijven geen onbevestigde gesloten antwoordvormen over. De antwoordmodellen zijn niet gewijzigd. De 25 aanvullingen zijn synchroon verwerkt in builder, JSON-dataset v9, runtimecacheversie, sitevalidator, browserregressietest en brondata-documentatie op branch `bouw/examenoefenen-v13-brondata-clean`. De bijbehorende commits staan op PR #49; actuele bekende head na de builderassertiecorrectie: `cb56196613622c0ebfa7b53338e53454249db4c0`.

**Aandachtspunt voor inhoudelijke beeldcontrole:** het geselecteerde vraagfragment van VWO 2026-II vraag 32 toont alleen de expliciete instructieregel om drie nummers te noteren en daarachter juist/onjuist te vermelden; de drie inhoudelijke uitspraken zijn niet zichtbaar in dat fragment. De antwoordvorm en het aantal onderdelen zijn daarmee wel rechtstreeks bevestigd, maar de volledigheid van de vraaguitsnede moet apart worden beoordeeld.

**Validatie afgerond:** workflowrun **#3296** op commit `cb56196613622c0ebfa7b53338e53454249db4c0` is volledig succesvol afgerond. De builder heeft de dataset uit de vastgezette Examenverwerker-bron opnieuw opgebouwd en de uitvoer was byte-voor-byte gelijk aan `exam-data/bioscope-2023-2026.json`. De volledige `validate`-job, `homepage-browser` en `browser-practical` zijn groen. De browserproef bevestigde 691 vragen, 97 contextgroepen en 346 contextfragmenten; alle 25 nieuwe antwoordvormen zijn in de Chromium-test doorlopen. De test rapporteerde geen browserfouten of horizontale overflow; de mobiele documentbreedte bleef 390 px. Screenshots zijn opgeslagen in artifact **16569334896** en desktop-/mobiele weergaven van vierledige invoer en meervoudige contextfragmenten zijn visueel gecontroleerd. De volledige run staat op https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/48876131814. Eerdere run #3295 faalde uitsluitend doordat de builderasserties nog 68/25 verwachtten; de correctie naar 93/0 is in #3296 gevalideerd. PR #49 blijft draft. Niet samenvoegen en niets live publiceren.


### 32.51 Visuele hercontrole VWO 2026-II vraag 32 — fragment onvolledig (2026-12-11)

De openstaande beeldcontrole uit §32.50 is uitgevoerd op de vastgezette broncommit `5d97a346394848f0079e6dd48cc83abf8022c629`.

- De door de examenoefenmodule daadwerkelijk gebruikte afbeelding is `derived/opgaven_fragments/selected-question-32.png` (blob SHA `029d783618a687f759c0d45b040d7b0181c19285`). Deze afbeelding is slechts **745 × 35 pixels** en bevat alleen de instructieregel: noteer de nummers 1, 2 en 3 en geef per uitspraak juist/onjuist aan. De drie inhoudelijke uitspraken zijn niet zichtbaar.
- De bronselectie is over bronpagina 16 en 17 geregistreerd. De afzonderlijke fragmentbeelden tonen dat de vraag op pagina 16 onderaan begint en op pagina 17 verdergaat. Het in de dataset gebruikte definitieve selectiebeeld bevat die inhoudelijke voortzetting echter niet.
- In dezelfde map staat ook `selected-question-32-f9ffffbe536a.png` (blob SHA `56262ee7a7cb2f570792fa4f62966eb66c4b7286`), met een grotere uitsnede (745 × 166 pixels) waarop drie uitspraken en de instructieregel zichtbaar zijn. Dit is een hash-gesuffixt alternatief en wordt niet door de datasetreferentie gebruikt. De herkomst en status ervan zijn niet voldoende vastgesteld om het als vervanging te gebruiken.
- De contextgroep `dec33635fcfd2ac1562f-context-04` omvat vragen 23–32. De laatste twee contextfragmenten op pagina 15 en 16 beschrijven expliciet de AON- en crispr-cas-therapie. Daarmee is duidelijk dat de vraaginhoud inhoudelijk bij deze context hoort; dit rechtvaardigt niet dat een niet-gecontroleerd alternatief beeld wordt gepubliceerd.

**Conclusie:** de antwoordvorm `juist / onjuist` met drie onderdelen blijft brongecontroleerd, maar het aan de leerling getoonde vraagfragment is aantoonbaar onvolledig. Dit is een bronselectie-/fragmentgrensprobleem, geen fout in de antwoordvorm of in de examenoefenmodule-builder.

**Vervolg:** corrigeer de definitieve vraagselectie in Examenverwerker op de volledige gestitchte opgavenafbeelding, controleer dat alle drie uitspraken plus de instructie zichtbaar zijn en sla de docentselectie op. Synchroniseer daarna de nieuwe brondata, bouw de examenoefendataset opnieuw en controleer de resulterende afbeelding in desktop- en mobiele browserproeven. Gebruik het hash-gesuffixt alternatief niet zonder expliciete herkomstcontrole. Tot die tijd blijft PR #49 draft; geen datasetbeeld handmatig vervangen en niets samenvoegen of publiceren.

In deze controle zijn geen bronbestanden, docentselecties, databasegegevens, datasetbestanden of runtimecode gewijzigd.


### 32.52 Herkomstcontrole alternatieve uitsnede VWO 2026-II vraag 32 (2026-12-11)

Vervolg op §32.51: de alternatieve afbeelding is inhoudelijk nader beoordeeld en de GitHub-bestandsgeschiedenis is gecontroleerd.

- `selected-question-32-f9ffffbe536a.png` is aanwezig in de synchronisatiebatch van 2 december 2026 (commit `2143ad7c3600eb7313a8a1c69fbfa1c22bd37a89`). De canonieke `selected-question-32.png` is in dezelfde batch toegevoegd. De alternatieve afbeelding is dus geen nieuw door deze controle gegenereerd bestand.
- De alternatieve afbeelding toont de drie genummerde uitspraken over AON-therapie en CRISPR-Cas, gevolgd door de instructie om juist/onjuist aan te geven. Dit sluit inhoudelijk aan op de AON-/CRISPR-Cas-contextfragmenten uit dezelfde examenbron en op de bevestigde antwoordvorm van vraag 32.
- Het afzonderlijke paginabeeld `question-32-32-page-016.png` toont alleen de instructieregel. Het paginabeeld `question-32-32-page-017.png` begint met de nieuwe context **Flamingo's op Bonaire**. De eerdere vermelding dat de vraaginhoud doorloopt op pagina 17 moet daarom niet als bewijs worden gebruikt dat pagina 17 bij vraag 32 hoort: het beschikbare beeld wijst juist op een overgang naar een volgende context.
- De alternatieve afbeelding is inhoudelijk de enige aanwezige uitsnede waarin alle drie uitspraken en de instructie samen zichtbaar zijn. De blobhistorie bevestigt alleen dat het bestand in dezelfde synchronisatiebatch als de canonieke uitsnede is opgeslagen; zij bewijst niet welke docentselectie of grenscoördinaten eraan ten grondslag liggen.

**Aangescherpte conclusie:** de alternatieve uitsnede is een sterke kandidaat voor de bedoelde volledige vraag 32 en lijkt niet willekeurig. Toch is de selectieherkomst niet aantoonbaar uit de opgeslagen bestandsversie. De definitieve dataset blijft daarom ongewijzigd totdat de bijbehorende docentselectie/grenscoördinaten in de Examenverwerker-database of de bronselectiehistorie zijn teruggevonden. Controleer specifiek of de hash-gesuffixt afbeelding overeenkomt met de laatst door de docent opgeslagen selectie; als dat aantoonbaar is, kan de canonieke selectie via de normale Examenverwerker-stap opnieuw worden opgebouwd en gesynchroniseerd.

**CI handovercommit:** de toevoeging §32.51 op commit `857ba7359c6ca0bd97835aa9ccdbded54bb5fa6f` is door workflowrun **#3142** succesvol gevalideerd. Deze aanvulling wijzigt geen programmabestanden, docentselecties, database of examendataset.

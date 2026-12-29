import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { buildContextenbibliotheekEntries } from "../assets/js/contextenbibliotheek.mjs";

const data = JSON.parse(readFileSync(new URL("../assets/data/contextenbibliotheek.json", import.meta.url), "utf8"));

test("de bibliotheek gebruikt eigen onderwijscontexten en geen examencontextgroepen", () => {
  const entries = buildContextenbibliotheekEntries(data);
  assert.equal(entries.length, 100);
  assert.ok(entries.some(entry => entry.origin === "bioscope"));
  assert.ok(entries.some(entry => entry.origin === "source"));
  assert.ok(entries.every(entry => entry.centralQuestion && entry.context));
  assert.ok(entries.every(entry => entry.goalLinks.length > 0 || entry.syllabusLinks.length > 0));
  assert.ok(entries.every(entry => entry.useFor.length > 0));
});

test("alle biologierelevante kerndoelen 29, 32 en 33 zijn inhoudelijk vertegenwoordigd", () => {
  const codes = new Set(buildContextenbibliotheekEntries(data).flatMap(entry =>
    entry.goalLinks.map(goal => goal.code)
  ));
  for (const code of [
    "29A", "29B", "29C", "29D", "29E",
    "32A", "32B", "32C", "32D",
    "33A", "33B", "33C"
  ]) {
    assert.ok(codes.has(code), "Ontbrekende inhoudelijke context voor " + code);
  }
  const underbouwEntries = buildContextenbibliotheekEntries(data).filter(entry => entry.goalLinks.length);
  const linksFor = (id, code) => underbouwEntries.find(entry => entry.id === id)
    ?.goalLinks.some(goal => goal.code === code) || false;
  const scienceNatureLinks = underbouwEntries
    .filter(entry => entry.goalLinks.some(goal => goal.code === "29D"))
    .map(entry => entry.id)
    .sort();
  assert.deepEqual(scienceNatureLinks, [
    "antibioticaresistentie", "fossielen-en-veranderend-leven", "vaccinatie-afweer-geheugen"
  ], "29D is gereserveerd voor contexten die de aard, grenzen of maatschappelijke waarde van wetenschap en technologie expliciet behandelen.");
  assert.equal(linksFor("paddentrek-veilig-oversteken", "29E"), false,
    "29E betreft gevaren voor mensen en passende voorzorg, niet alleen risico's voor trekkende dieren.");
  for (const id of ["paling-trekvis-levenscyclus", "groene-daken-biodiversiteit", "amerikaanse-rivierkreeften-zeeland"]) {
    assert.equal(linksFor(id, "33A"), false, id + ": koppel migratie of ecologische interactie niet automatisch aan fysieke veranderingen in systeem aarde.");
  }
});

test("de eerste set bevat vijftien inhoudelijk verschillende onderbouwcontexten", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const ids = entries.map(entry => entry.id);
  assert.equal(new Set(ids).size, 100, "Context-ID's moeten uniek zijn.");
  for (const id of [
    "blauwalgen-in-zwemwater", "amerikaanse-rivierkreeften-zeeland",
    "darwinvinken-snavels", "koraalbleking-symbiose", "gist-laat-brood-rijzen",
    "boterham-verteren", "hartslag-na-inspanning", "hooikoorts-afweerreactie",
    "regenwormen-bodemleven", "groene-daken-biodiversiteit", "paddentrek-veilig-oversteken",
    "vogeltrek-energie", "zaad-ontkiemen", "metamorfose-rups-vlinder", "helmgras-duinvorming"
  ]) {
    assert.ok(ids.includes(id), "Ontbrekende nieuwe context: " + id);
  }
  for (const id of [
    "blauwalgen-in-zwemwater", "amerikaanse-rivierkreeften-zeeland",
    "darwinvinken-snavels", "koraalbleking-symbiose", "gist-laat-brood-rijzen",
    "boterham-verteren", "hartslag-na-inspanning", "hooikoorts-afweerreactie",
    "regenwormen-bodemleven", "groene-daken-biodiversiteit", "paddentrek-veilig-oversteken",
    "vogeltrek-energie", "zaad-ontkiemen", "metamorfose-rups-vlinder", "helmgras-duinvorming"
  ]) {
    const entry = entries.find(item => item.id === id);
    assert.ok(entry.sources.length > 0, id + ": nieuwe context moet ten minste één bron hebben.");
    assert.ok(entry.assignmentIdea && entry.assessmentIdea, id + ": opdracht en toetsvraag ontbreken.");
  }
});

test("menselijke fysiologie, celbiologie en voortplanting zijn breed vertegenwoordigd", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const addedIds = [
    "cellen-onder-de-microscoop", "longen-en-gaswisseling", "pupilreflex-licht",
    "nieren-water-zoutbalans", "bloedgroepen-en-overerving", "puberteit-ontwikkeling-en-grenzen",
    "bloem-naar-vrucht-en-zaad", "mycorrhiza-planten-schimmels", "oceaanverzuring-schelpdieren",
    "voedselveiligheid-bacteriegroei", "paling-trekvis-levenscyclus", "fossielen-en-veranderend-leven",
    "tandplak-en-zuurstoten", "botten-spieren-bewegen", "camouflage-en-predatie"
  ];
  for (const id of addedIds) {
    const entry = entries.find(item => item.id === id);
    assert.ok(entry, "Ontbrekende tweede uitbreiding: " + id);
    assert.ok(entry.sources.length > 0, id + ": bronverwijzing ontbreekt.");
    assert.ok(entry.lessonIdea && entry.assignmentIdea && entry.assessmentIdea, id + ": lesingang, opdracht of toetsvraag ontbreekt.");
    assert.deepEqual(Object.keys(entry.cohortGuidance).sort(),
      ["havo-1", "havo-2", "havo-3", "vwo-1", "vwo-2", "vwo-3"].sort(),
      id + ": niet alle leerjaarprofielen zijn aanwezig.");
  }
  assert.ok(entries.find(item => item.id === "puberteit-ontwikkeling-en-grenzen")
    .goalLinks.some(goal => goal.code === "32D"), "Relationele en seksuele gezondheid moet inhoudelijk terugkomen.");
});

test("voortplanting, seksuele gezondheid en seizoensbiologie zijn breed vertegenwoordigd", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const addedIds = [
    "menstruatiecyclus-hormonen", "soa-overdracht-en-preventie",
    "vleermuizen-echolocatie", "egel-winterslaap-vetreserves", "natuurkalender-seizoensritme"
  ];
  for (const id of addedIds) {
    const entry = entries.find(item => item.id === id);
    assert.ok(entry, "Ontbrekende derde uitbreiding: " + id);
    assert.ok(entry.sources.length > 0, id + ": bronverwijzing ontbreekt.");
    assert.ok(entry.lessonIdea && entry.assignmentIdea && entry.assessmentIdea, id + ": lesingang, opdracht of toetsvraag ontbreekt.");
    assert.equal(Object.keys(entry.cohortGuidance).length, 6, id + ": niet alle leerjaarprofielen zijn aanwezig.");
  }
  const healthGoals = entries.flatMap(entry => entry.goalLinks.map(goal => goal.code));
  assert.ok(healthGoals.filter(code => code === "32D").length >= 4,
    "Relationele en seksuele gezondheid moet vanuit meerdere contexten benaderd worden.");
});

test("de examendataset vult de bibliotheek niet meer", () => {
  const examDataset = {
    contextGroups: [{ id: "exam-1", title: "Examencontext mag niet verschijnen", fragments: [] }],
    questions: [{ id: "q1", contextGroupId: "exam-1", number: 1 }]
  };
  assert.deepEqual(buildContextenbibliotheekEntries(examDataset), []);
});

test("alleen bekende niveaus, toepassingen en SLO-doelcodes worden geïndexeerd", () => {
  const entries = buildContextenbibliotheekEntries({
    contexts: [{
      id: "valid",
      title: "Testcontext",
      origin: "bioscope",
      levels: ["havo", "onbekend"],
      useFor: ["les", "onbekend"],
      biologyConcepts: ["afweer"],
      goalLinks: [
        { code: "32A", rationale: "Bacteriën en afweer." },
        { code: "999Z", rationale: "Ongeldige code." }
      ],
      sources: [
        { label: "Veilige bron", url: "https://example.org/biologie" },
        { label: "Onveilige bron", url: "javascript:alert(1)" }
      ]
    }]
  });
  assert.equal(entries.length, 1);
  assert.deepEqual(entries[0].levels, ["havo"]);
  assert.deepEqual(entries[0].useFor, ["les"]);
  assert.deepEqual(entries[0].goalLinks.map(goal => goal.code), ["32A"]);
  assert.deepEqual(entries[0].sources.map(source => source.label), ["Veilige bron"]);
  assert.match(entries[0].searchText, /bacteriën en afweer/);
});

test("de contextindex sorteert consequent op titel", () => {
  const entries = buildContextenbibliotheekEntries(data);
  assert.deepEqual(entries.map(entry => entry.title), entries.map(entry => entry.title).slice().sort((a, b) => a.localeCompare(b, "nl")));
});


test("onderbouw- en bovenbouwcontexten hebben passende, volledige leerjaarprofielen", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const lower = ["havo-1", "havo-2", "havo-3", "vwo-1", "vwo-2", "vwo-3"];
  const upper = ["havo-4", "havo-5", "vwo-4", "vwo-5", "vwo-6"];
  for (const entry of entries) {
    const keys = Object.keys(entry.cohortGuidance).sort();
    const isLower = Boolean(entry.cohortGuidance["havo-1"]);
    const expected = isLower ? lower : entry.levels.length === 1 && entry.levels[0] === "vwo"
      ? ["vwo-4", "vwo-5", "vwo-6"] : upper;
    assert.deepEqual(keys, expected.slice().sort(), entry.title);
    for (const cohort of expected) {
      const profile = entry.cohortGuidance[cohort];
      assert.ok(profile.label && profile.expectedLevel, cohort + " mist een label of niveauverwachting");
      assert.ok(profile.priorKnowledge, cohort + " mist een voorkennisuitgangspunt");
      assert.ok(profile.contentFocus, cohort + " mist een inhoudelijke focus");
      assert.ok(profile.lessonApproach, cohort + " mist een lesaanpak");
      assert.ok(profile.assignmentDemand, cohort + " mist een opdrachtniveau");
      assert.ok(profile.assessmentExpectation, cohort + " mist een toetsverwachting");
    }
  }
});

test("onderbouw start zonder veronderstelde voorkennis; bovenbouw groeit naar eindexamenniveau", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const lower = entries.find(entry => entry.id === "teken-in-het-groen");
  assert.match(lower.cohortGuidance["havo-1"].priorKnowledge, /ga uit van alledaagse ervaringen; formele voorkennis.*is niet nodig/i);
  assert.match(lower.cohortGuidance["vwo-1"].priorKnowledge, /start bij concrete waarneming en alledaagse ervaring/i);
  assert.notEqual(lower.cohortGuidance["havo-1"].assessmentExpectation,
    lower.cohortGuidance["havo-3"].assessmentExpectation);
  const upper = entries.find(entry => entry.id === "dna-sporen-forensisch-onderzoek");
  assert.match(upper.cohortGuidance["havo-4"].expectedLevel, /start bovenbouw/i);
  assert.match(upper.cohortGuidance["havo-5"].expectedLevel, /eindexamenniveau havo/i);
  assert.match(upper.cohortGuidance["vwo-4"].expectedLevel, /start bovenbouw vwo/i);
  assert.match(upper.cohortGuidance["vwo-6"].expectedLevel, /eindexamenniveau vwo/i);
  assert.notEqual(upper.cohortGuidance["vwo-4"].assessmentExpectation,
    upper.cohortGuidance["vwo-6"].assessmentExpectation);
});

test("een representatieve selectie van bovenbouwcontexten heeft correcte CE/SE-koppelingen en passende leerjaren", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const addedIds = [
    "dna-sporen-forensisch-onderzoek", "genexpressie-celdifferentiatie",
    "celcommunicatie-hormoonreceptor", "immuuntherapie-kankercellen", "kunstnier-dialyse",
    "diabetes-glucoseregulatie", "sport-energievoorziening", "hoogte-aanpassing-zuurstoftransport",
    "fotosynthese-kasoptimalisatie", "zilte-landbouw-plantenveredeling",
    "pfas-westerschelde-voedselketen", "westerschelde-nutrienten-zuurstof",
    "eiwittransitie-veldboon", "fagen-antibioticaresistentie", "embryonale-ontwikkeling-stamcellen",
    "bijendans-communicatie", "soortvorming-eilandpopulatie", "ontstaan-leven-vwo",
    "voedselmicrobiologie-listeria"
  ];
  for (const id of addedIds) {
    const entry = entries.find(item => item.id === id);
    assert.ok(entry, "Ontbrekende bovenbouwcontext: " + id);
    assert.ok(entry.syllabusLinks.length > 0, id + ": syllabus/examenprogramma-koppeling ontbreekt.");
    assert.ok(entry.examSkills.length > 0, id + ": biologische vaardigheden ontbreken.");
    assert.ok(entry.contextAreas.length > 0, id + ": contextgebied ontbreekt.");
    assert.ok(entry.sources.length > 0, id + ": bronverwijzing ontbreekt.");
    for (const link of entry.syllabusLinks) {
      assert.ok(["havo", "vwo"].includes(link.track), id + ": onbekend examenniveau.");
      assert.ok(["CE", "SE"].includes(link.assessmentPart), id + ": onbekende CE/SE-status.");
      assert.ok(link.newCode && link.oldCode && link.title && link.rationale && link.reference,
        id + ": onvolledige syllabusverwijzing.");
      if (link.assessmentPart === "CE") {
        assert.match(link.reference, /CvTE-syllabus.*2028.*versie 2/i,
          id + ": CE-verwijzing moet naar de syllabus 2028 versie 2 verwijzen.");
      } else {
        assert.match(link.reference, /Examenprogramma.*schoolexamen/i,
          id + ": SE-verwijzing mag niet als CE-syllabuskoppeling worden gepresenteerd.");
      }
    }
  }
  const originLife = entries.find(entry => entry.id === "ontstaan-leven-vwo");
  assert.deepEqual(Object.keys(originLife.cohortGuidance).sort(), ["vwo-4","vwo-5","vwo-6"]);
  assert.ok(originLife.syllabusLinks.every(link => link.track === "vwo" && link.assessmentPart === "SE" && link.oldCode === "F4"),
    "Ontstaan van leven is uitsluitend als vwo-SE-onderdeel opgenomen.");
  assert.equal(addedIds.length, 19);
});


test("aanvullende contexten vullen ontbrekende examenonderdelen en SE-contexten aan", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const addedIds = [
    "lactase-enzymwerking", "precisiefermentatie-micro-organismen",
    "dna-replicatie-foutcorrectie", "celcyclus-controle-celdeling",
    "adrenaline-stressreactie", "netvlies-lichtprikkel",
    "spiercontractie-actine-myosine", "melkvee-fokkerij-selectie",
    "embryotransplantatie-melkvee", "kwelder-successie-westerschelde",
    "stikstofkringloop-zeeuwse-akker", "biologische-plaagbestrijding-kas",
    "biodiversiteit-oeverindex"
  ];
  for (const id of addedIds) {
    const entry = entries.find(item => item.id === id);
    assert.ok(entry, "Ontbrekende vierde uitbreiding: " + id);
    assert.ok(entry.sources.length >= 4, id + ": syllabus- en inhoudelijke bronverwijzingen ontbreken.");
    assert.ok(entry.lessonIdea && entry.assignmentIdea && entry.assessmentIdea, id + ": lesingang, opdracht of toetsvraag ontbreekt.");
    assert.ok(entry.syllabusLinks.length > 0, id + ": syllabus-/examenprogrammakoppeling ontbreekt.");
    assert.ok(entry.contextAreas.length > 0 && entry.examSkills.length > 0,
      id + ": contextgebieden of biologische vaardigheden ontbreken.");
    assert.deepEqual(Object.keys(entry.cohortGuidance).sort(),
      ["havo-4", "havo-5", "vwo-4", "vwo-5", "vwo-6"].sort(),
      id + ": niet alle vijf bovenbouwprofielen zijn aanwezig.");
    for (const [cohort, profile] of Object.entries(entry.cohortGuidance)) {
      assert.ok(profile.priorKnowledge && profile.contentFocus && profile.lessonApproach &&
        profile.assignmentDemand && profile.assessmentExpectation,
        id + ": onvolledig profiel " + cohort);
    }
    for (const source of entry.sources) {
      assert.match(source.url, /^https:\/\//, id + ": onveilige bronlink.");
    }
  }
  const byId = id => entries.find(entry => entry.id === id).syllabusLinks;
  const status = (id, track, code) => byId(id).find(link => link.track === track && link.newCode === code)?.assessmentPart;
  assert.equal(status("precisiefermentatie-micro-organismen", "havo", "M1"), "SE");
  assert.equal(status("precisiefermentatie-micro-organismen", "vwo", "M1"), "CE");
  assert.equal(status("dna-replicatie-foutcorrectie", "havo", "M5"), "SE");
  assert.equal(status("dna-replicatie-foutcorrectie", "vwo", "M5"), "SE");
  assert.equal(status("celcyclus-controle-celdeling", "havo", "M6"), "SE");
  assert.equal(status("celcyclus-controle-celdeling", "vwo", "M6"), "SE");
  assert.equal(status("adrenaline-stressreactie", "havo", "O2"), "CE");
  assert.equal(status("adrenaline-stressreactie", "havo", "M4"), "SE");
  assert.equal(status("adrenaline-stressreactie", "vwo", "M4"), "CE");
  assert.equal(status("netvlies-lichtprikkel", "havo", "O5"), "SE");
  assert.equal(status("spiercontractie-actine-myosine", "vwo", "O4"), "SE");
  assert.equal(status("melkvee-fokkerij-selectie", "havo", "M8"), "CE");
  assert.equal(status("embryotransplantatie-melkvee", "havo", "O9"), "SE");
  assert.equal(status("embryotransplantatie-melkvee", "vwo", "O9"), "CE");
  assert.equal(status("kwelder-successie-westerschelde", "havo", "P2"), "SE");
  assert.equal(status("kwelder-successie-westerschelde", "vwo", "P2"), "CE");
  assert.equal(status("biodiversiteit-oeverindex", "vwo", "P5"), "SE");
});
 
test("genetica, gedrag, gezondheid, ecologie en voedselproductie zijn verder verdiept", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const addedIds = ["mrna-vaccin-eiwitsynthese","mitochondriale-overerving-energie","uv-schade-dna-herstel","biologische-klok-licht-melatonine","scholekster-gedrag-ethogram","seksualiteit-gezondheid-grenzen","botweefsel-remodellering-belasting","mosselkweek-oosterschelde-nutriënten","microalgen-omega3-voedselproductie","influenza-antigene-verandering"];
  for (const id of addedIds) {
    const entry = entries.find(item => item.id === id);
    assert.ok(entry, "Ontbrekende vijfde uitbreiding: " + id);
    assert.ok(entry.sources.length >= 4, id + ": minimaal vier inhoudelijke of officiële bronnen vereist.");
    assert.ok(entry.lessonIdea && entry.assignmentIdea && entry.assessmentIdea, id + ": lesingang, opdracht of toetsvraag ontbreekt.");
    assert.ok(entry.contextAreas.length > 0 && entry.examSkills.length > 0, id + ": contextgebieden of vaardigheden ontbreken.");
    assert.deepEqual(Object.keys(entry.cohortGuidance).sort(),
      ["havo-4", "havo-5", "vwo-4", "vwo-5", "vwo-6"].sort(), id + ": alle vijf bovenbouwprofielen zijn vereist.");
    for (const [cohort, profile] of Object.entries(entry.cohortGuidance)) {
      for (const key of ["priorKnowledge", "contentFocus", "lessonApproach", "assignmentDemand", "assessmentExpectation"]) {
        assert.ok(profile[key], id + ": " + cohort + " mist " + key);
      }
    }
    for (const source of entry.sources) assert.match(source.url, /^https:\/\//, id + ": bron moet HTTPS gebruiken.");
    for (const link of entry.syllabusLinks) {
      assert.ok(["havo", "vwo"].includes(link.track) && ["CE", "SE"].includes(link.assessmentPart));
      assert.ok(link.newCode && link.oldCode && link.title && link.rationale && link.reference);
      if (link.assessmentPart === "CE") assert.match(link.reference, /CvTE-syllabus.*2028.*versie 2/i);
      else assert.match(link.reference, /Examenprogramma.*schoolexamen/i);
    }
  }
  const linkStatus = (id, track, code) => entries.find(item => item.id === id)
    .syllabusLinks.find(link => link.track === track && link.newCode === code)?.assessmentPart;
  assert.equal(linkStatus("mrna-vaccin-eiwitsynthese", "havo", "M1"), "SE");
  assert.equal(linkStatus("mrna-vaccin-eiwitsynthese", "vwo", "M1"), "CE");
  assert.equal(linkStatus("seksualiteit-gezondheid-grenzen", "havo", "O8"), "SE");
  assert.equal(linkStatus("seksualiteit-gezondheid-grenzen", "vwo", "O8"), "SE");
  assert.equal(linkStatus("mosselkweek-oosterschelde-nutriënten", "havo", "P2"), "SE");
  assert.equal(linkStatus("mosselkweek-oosterschelde-nutriënten", "vwo", "P2"), "CE");
  assert.equal(linkStatus("scholekster-gedrag-ethogram", "havo", "O7"), "SE");
  assert.equal(linkStatus("scholekster-gedrag-ethogram", "vwo", "O7"), "SE");
  assert.equal(linkStatus("mitochondriale-overerving-energie", "havo", "M7"), "CE");
  assert.equal(linkStatus("mitochondriale-overerving-energie", "vwo", "M7"), "CE");
  assert.equal(linkStatus("uv-schade-dna-herstel", "havo", "M5"), "SE");
  assert.equal(linkStatus("uv-schade-dna-herstel", "vwo", "M6"), "SE");
  assert.equal(linkStatus("biologische-klok-licht-melatonine", "havo", "O2"), "CE");
  assert.equal(linkStatus("biologische-klok-licht-melatonine", "vwo", "O7"), "SE");
  assert.equal(linkStatus("botweefsel-remodellering-belasting", "havo", "O4"), "SE");
  assert.equal(linkStatus("botweefsel-remodellering-belasting", "vwo", "O4"), "SE");
  assert.equal(linkStatus("microalgen-omega3-voedselproductie", "havo", "O1"), "CE");
  assert.equal(linkStatus("microalgen-omega3-voedselproductie", "vwo", "M2"), "CE");
  assert.equal(linkStatus("influenza-antigene-verandering", "havo", "M8"), "CE");
  assert.equal(linkStatus("influenza-antigene-verandering", "vwo", "O3"), "CE");

  const sexuality = entries.find(item => item.id === "seksualiteit-gezondheid-grenzen");
  assert.match(sexuality.sourceNote, /docentgestuurd/i);
  assert.match(sexuality.sourceNote, /persoonlijke ervaringen/i);
  assert.equal(addedIds.length, 10);
});
 
test("O5, O6 en O9 zijn met drie onderscheidende contexten aangevuld", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const addedIds = ["gehoor-evenwicht-prikkel-verwerking","oesterlarven-broedval-oosterschelde","kuiken-embryonale-ontwikkeling-incubatie"];
  for (const id of addedIds) {
    const entry = entries.find(item => item.id === id);
    assert.ok(entry, "Ontbrekende zesde uitbreiding: " + id);
    assert.ok(entry.sources.length >= 4, id + ": minimaal vier onderbouwende en curriculumbronnen vereist.");
    assert.ok(entry.lessonIdea && entry.assignmentIdea && entry.assessmentIdea, id + ": lesingang, opdracht of toetsvraag ontbreekt.");
    assert.ok(entry.contextAreas.length > 0 && entry.examSkills.length > 0, id + ": contextgebieden of vaardigheden ontbreken.");
    assert.deepEqual(Object.keys(entry.cohortGuidance).sort(),
      ["havo-4", "havo-5", "vwo-4", "vwo-5", "vwo-6"].sort(), id + ": alle vijf bovenbouwprofielen zijn vereist.");
    for (const [cohort, profile] of Object.entries(entry.cohortGuidance)) {
      for (const key of ["priorKnowledge", "contentFocus", "lessonApproach", "assignmentDemand", "assessmentExpectation"]) {
        assert.ok(profile[key], id + ": " + cohort + " mist " + key);
      }
    }
    for (const source of entry.sources) assert.match(source.url, /^https:\/\//, id + ": bron moet HTTPS gebruiken.");
    for (const link of entry.syllabusLinks) {
      assert.ok(["havo", "vwo"].includes(link.track) && ["CE", "SE"].includes(link.assessmentPart));
      assert.ok(link.newCode && link.oldCode && link.title && link.rationale && link.reference);
      if (link.assessmentPart === "CE") assert.match(link.reference, /CvTE-syllabus.*2028.*versie 2/i);
      else assert.match(link.reference, /Examenprogramma.*schoolexamen/i);
    }
  }
  const status = (id, track, code) => entries.find(item => item.id === id)
    .syllabusLinks.find(link => link.track === track && link.newCode === code)?.assessmentPart;
  assert.equal(status("gehoor-evenwicht-prikkel-verwerking", "havo", "O5"), "SE");
  assert.equal(status("gehoor-evenwicht-prikkel-verwerking", "vwo", "O5"), "SE");
  assert.equal(status("oesterlarven-broedval-oosterschelde", "havo", "O9"), "SE");
  assert.equal(status("oesterlarven-broedval-oosterschelde", "vwo", "O9"), "CE");
  assert.equal(status("kuiken-embryonale-ontwikkeling-incubatie", "havo", "O6"), "SE");
  assert.equal(status("kuiken-embryonale-ontwikkeling-incubatie", "vwo", "O6"), "SE");
  assert.equal(status("kuiken-embryonale-ontwikkeling-incubatie", "vwo", "O9"), "CE");
  assert.match(entries.find(item => item.id === "kuiken-embryonale-ontwikkeling-incubatie").sourceNote, /geen eieren uitbroeden/i);
  assert.match(entries.find(item => item.id === "oesterlarven-broedval-oosterschelde").sourceNote, /Japanse oester/i);
  assert.equal(addedIds.length, 3);
});

test("M3 en P4 zijn met twee inhoudelijk verschillende contexten verdiept", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const addedIds = ["stamcel-naar-betacel-diabetes", "cichliden-kleur-partnerkeuze-soortvorming"];
  for (const id of addedIds) {
    const entry = entries.find(item => item.id === id);
    assert.ok(entry, "Ontbrekende zevende uitbreiding: " + id);
    assert.ok(entry.sources.length >= 4, id + ": minimaal vier inhoudelijke of officiële bronnen vereist.");
    assert.ok(entry.lessonIdea && entry.assignmentIdea && entry.assessmentIdea, id + ": lesingang, opdracht of toetsvraag ontbreekt.");
    assert.ok(entry.contextAreas.length > 0 && entry.examSkills.length > 0, id + ": contextgebieden of vaardigheden ontbreken.");
    assert.deepEqual(Object.keys(entry.cohortGuidance).sort(),
      ["havo-4", "havo-5", "vwo-4", "vwo-5", "vwo-6"].sort(), id + ": alle vijf bovenbouwprofielen zijn vereist.");
    for (const [cohort, profile] of Object.entries(entry.cohortGuidance)) {
      for (const key of ["priorKnowledge", "contentFocus", "lessonApproach", "assignmentDemand", "assessmentExpectation"]) {
        assert.ok(profile[key], id + ": " + cohort + " mist " + key);
      }
    }
    for (const source of entry.sources) assert.match(source.url, /^https:\/\//, id + ": bron moet HTTPS gebruiken.");
    for (const link of entry.syllabusLinks) {
      assert.ok(["havo", "vwo"].includes(link.track) && link.assessmentPart === "CE");
      assert.ok(link.newCode && link.oldCode && link.title && link.rationale && link.reference);
      assert.match(link.reference, /CvTE-syllabus.*2028.*versie 2/i);
    }
  }
  const status = (id, track, code) => entries.find(item => item.id === id)
    .syllabusLinks.find(link => link.track === track && link.newCode === code)?.assessmentPart;
  assert.equal(status("stamcel-naar-betacel-diabetes", "havo", "M3"), "CE");
  assert.equal(status("stamcel-naar-betacel-diabetes", "vwo", "M3"), "CE");
  assert.equal(status("cichliden-kleur-partnerkeuze-soortvorming", "havo", "P4"), "CE");
  assert.equal(status("cichliden-kleur-partnerkeuze-soortvorming", "vwo", "P4"), "CE");
  const cichlidContextAreas = data.contexts.find(item => item.id === "cichliden-kleur-partnerkeuze-soortvorming").contextAreas;
  assert.ok(!cichlidContextAreas.includes("Communicatie"));
  assert.ok(cichlidContextAreas.includes("Wereldbeeld"));
  assert.ok(!cichlidContextAreas.includes("Duurzaamheid"));
  assert.match(data.contexts.find(item => item.id === "stamcel-naar-betacel-diabetes").sourceNote, /experimentele onderzoeksbehandeling, geen bewezen algemene genezing/i);
  assert.match(data.contexts.find(item => item.id === "cichliden-kleur-partnerkeuze-soortvorming").sourceNote, /reproductieve isolatie/i);
  const skills = id => entries.find(item => item.id === id).examSkills;
  const hasSkill = (items, code, track, title) => items.some(item =>
    item.code === code && item.track === track && item.title === title
  );
  for (const id of addedIds) {
    const items = skills(id);
    assert.ok(items.some(item => item.code === "A1" && item.title === "Informatievaardigheden"));
    assert.ok(items.some(item => item.code === "A2" && item.title === "Communiceren"));
    assert.ok(hasSkill(items, "A15", "havo", "Contexten"));
    assert.ok(hasSkill(items, "A16", "vwo", "Contexten"));
    assert.ok(hasSkill(items, "A16", "havo", "Kennisontwikkeling en -toepassing"));
    assert.ok(hasSkill(items, "A15", "vwo", "Kennisontwikkeling en -toepassing"));
  }
  assert.match(data.contexts.find(item => item.id === "stamcel-naar-betacel-diabetes").sourceNote, /drie deelnemers/i);
  assert.match(data.contexts.find(item => item.id === "stamcel-naar-betacel-diabetes").sourceNote, /4%/i);
  assert.match(data.contexts.find(item => item.id === "stamcel-naar-betacel-diabetes").sourceNote, /immuunonderdrukking/i);
  assert.match(data.contexts.find(item => item.id === "stamcel-naar-betacel-diabetes").sourceNote, /docentgestuurd/i);
  assert.equal(addedIds.length, 2);
});

test("alle bovenbouwcontexten maken contextrol, conceptuele samenhang en transfer expliciet", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const upper = entries.filter(entry => entry.syllabusLinks.length > 0);
  assert.equal(upper.length, 50);
  const officialAreas = ["Duurzaamheid", "Energie", "Gezondheid of gezondheidszorg", "Sport", "Veiligheid", "Voedselproductie", "Voeding", "Wereldbeeld"];
  const officialSkillTitles = {
    A1: "Informatievaardigheden", A2: "Communiceren", A3: "Reflecteren op leren",
    A4: "Studie en beroep", A5: "Onderzoeken", A6: "Ontwerpen",
    A7: "Modelvorming", A8: "Natuurwetenschappelijke vaardigheden",
    A9: "Waarderen en oordelen", A10: "Beleven", A11: "Vorm-functie denken",
    A12: "Ecologisch denken", A13: "Evolutionair denken", A14: "Systeemdenken"
  };
  for (const entry of upper) {
    assert.ok(entry.learnerRole && entry.learnerRole.length > 50, entry.id + ": wetenschappelijk deelnemersperspectief ontbreekt of is te summier.");
    assert.equal(entry.learnerRole, entry.contextRoles.vwo.role, entry.id + ": learnerRole moet het vwo-deelnemersperspectief weerspiegelen.");
    assert.ok(entry.contextRoles.vwo.role && entry.contextRoles.vwo.type, entry.id + ": vwo-contextsoort ontbreekt.");
    if (entry.cohortGuidance["havo-4"]) {
      assert.ok(entry.contextRoles.havo?.role && ["beroepscontext", "leefwereldcontext"].includes(entry.contextRoles.havo.type),
        entry.id + ": havo-contextsoort moet beroeps- of leefwereldcontext zijn.");
    } else {
      assert.equal(entry.contextRoles.havo, null, entry.id + ": vwo-only-context mag geen havo-context hebben.");
    }
    for (const area of entry.contextAreas) {
      assert.ok(officialAreas.includes(area), entry.id + ": niet-officieel SLO-contextgebied " + area);
    }
    for (const skill of entry.examSkills) {
      if (officialSkillTitles[skill.code]) {
        assert.equal(skill.title, officialSkillTitles[skill.code],
          entry.id + ": onjuiste officiële naam voor " + skill.code);
      }
    }
    for (const [cohort, profile] of Object.entries(entry.cohortGuidance)) {
      const track = cohort.startsWith("havo") ? "havo" : "vwo";
      const year = cohort.split("-")[1];
      const levelLabel = track === "havo" ? "Havo" : "Vwo";
      assert.equal(profile.participantRole, entry.contextRoles[track]?.role || "",
        entry.id + ": deelnemersrol past niet bij " + cohort);
      for (const field of ["priorKnowledge", "lessonApproach", "assignmentDemand", "assessmentExpectation"]) {
        assert.doesNotMatch(profile[field], new RegExp("^" + levelLabel + "\\s+" + year + "\\s*(?:–|:)", "i"),
          entry.id + ": " + cohort + " mag de leerjaarkop niet in " + field + " herhalen.");
      }
    }
    if (entry.cohortGuidance["havo-5"]) {
      const havo5 = entry.cohortGuidance["havo-5"];
      const havo5Task = havo5.assignmentDemand.trim();
      assert.equal(havo5.participantRole, entry.contextRoles.havo.role,
        entry.id + ": de havo-deelnemersrol moet apart in het cohortprofiel staan.");
      assert.ok(havo5.lessonApproach.includes("kernvraag"),
        entry.id + ": havo 5-lesaanpak moet leerlingen de kernvraag laten ontleden.");
      assert.ok(!havo5.lessonApproach.includes(havo5.participantRole),
        entry.id + ": de havo-deelnemersrol mag niet dubbel in de lesaanpak staan.");
      assert.notEqual(havo5.lessonApproach, havo5.assignmentDemand,
        entry.id + ": havo 5-lesaanpak mag niet identiek zijn aan de leerlingopdracht.");
      assert.ok(havo5.lessonApproach.includes("gegevens") && havo5.lessonApproach.includes("biologische begrippen"),
        entry.id + ": havo 5-lesaanpak moet gegevens en biologische begrippen verbinden.");
      assert.doesNotMatch(havo5.lessonApproach, /^Havo 5:/,
        entry.id + ": havo 5-lesaanpak mag de leerjaarkop niet herhalen.");
    }
    assert.ok(entry.conceptualPath && entry.conceptualPath.includes("→"), entry.id + ": conceptuele lijn ontbreekt.");
    assert.ok(entry.transferTask && entry.transferTask.length > 60, entry.id + ": transfer naar een tweede context ontbreekt.");
    const cohorts = Object.keys(entry.cohortGuidance);
    for (const field of ["priorKnowledge", "lessonApproach"]) {
      const values = cohorts.map(cohort => entry.cohortGuidance[cohort][field]);
      assert.equal(new Set(values).size, cohorts.length, entry.id + ": " + field + " is niet per cohort onderscheiden.");
    }
  }
  const life = upper.find(entry => entry.id === "ontstaan-leven-vwo");
  assert.deepEqual(Object.keys(life.cohortGuidance).sort(), ["vwo-4", "vwo-5", "vwo-6"]);
});

test("alle records gebruiken dezelfde datastructuur en de bovenbouw is aan acht officiële CvTE-contextgebieden gekoppeld", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const officialAreas = [
    "Duurzaamheid", "Energie", "Gezondheid of gezondheidszorg", "Sport",
    "Veiligheid", "Voedselproductie", "Voeding", "Wereldbeeld"
  ];
  for (const entry of entries) {
    assert.ok(Array.isArray(entry.contextAreas), entry.id + ": contextAreas moet een array zijn.");
    assert.ok(Array.isArray(entry.syllabusLinks), entry.id + ": syllabusLinks moet een array zijn.");
    assert.ok(Array.isArray(entry.examSkills), entry.id + ": examSkills moet een array zijn.");
    for (const area of entry.contextAreas) {
      assert.ok(officialAreas.includes(area), entry.id + ": onbekend SLO-contextgebied " + area);
    }
  }
  const communicationCases = [
    "adrenaline-stressreactie", "bijendans-communicatie",
    "biologische-klok-licht-melatonine", "celcommunicatie-hormoonreceptor",
    "gehoor-evenwicht-prikkel-verwerking", "immuuntherapie-kankercellen",
    "cichliden-kleur-partnerkeuze-soortvorming", "netvlies-lichtprikkel"
  ];
  for (const id of communicationCases) {
    assert.ok(!entries.find(entry => entry.id === id).contextAreas.includes("Communicatie"),
      id + ": Communicatie is een vaardigheids-/biologiebegrip, geen officieel contextgebied.");
  }
  assert.ok(entries.find(entry => entry.id === "fotosynthese-kasoptimalisatie").contextAreas.includes("Energie"),
    "De fotosynthese-kascontext moet aansluiten op het CvTE-contextgebied Energie.");
  for (const id of ["cichliden-kleur-partnerkeuze-soortvorming", "stamcel-naar-betacel-diabetes"]) {
    assert.ok(entries.find(entry => entry.id === id).examSkills.some(skill =>
      skill.code === "A2" && skill.title === "Communiceren"),
      id + ": de vaardigheid A2 Communiceren moet apart van contextgebieden herkenbaar blijven.");
  }
});

test("leerjaarprofielen differentiëren begeleiding, opdracht en toetsing zonder basisideeën te herhalen", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const lowerCohorts = ["havo-1", "havo-2", "havo-3", "vwo-1", "vwo-2", "vwo-3"];
  const upperCohorts = ["havo-4", "havo-5", "vwo-4", "vwo-5", "vwo-6"];
  for (const entry of entries) {
    const expected = entry.syllabusLinks.length
      ? (entry.id === "ontstaan-leven-vwo" ? ["vwo-4", "vwo-5", "vwo-6"] : upperCohorts)
      : lowerCohorts;
    assert.deepEqual(Object.keys(entry.cohortGuidance).sort(), expected.slice().sort(), entry.id);
    for (const field of ["priorKnowledge", "contentFocus", "lessonApproach", "assignmentDemand", "assessmentExpectation"]) {
      const values = expected.map(cohort => entry.cohortGuidance[cohort][field]);
      assert.ok(values.every(value => typeof value === "string" && value.trim().length > 40),
        entry.id + ": " + field + " moet per leerjaar bruikbare tekst bevatten.");
      assert.equal(new Set(values).size, expected.length,
        entry.id + ": " + field + " moet per leerjaar inhoudelijk onderscheiden zijn.");
    }
    for (const cohort of expected) {
      const profile = entry.cohortGuidance[cohort];
      assert.ok(!profile.assignmentDemand.includes(entry.assignmentIdea),
        entry.id + ": opdracht wordt dubbel weergegeven in " + cohort);
      assert.ok(!profile.assessmentExpectation.includes(entry.assessmentIdea),
        entry.id + ": toetsidee wordt dubbel weergegeven in " + cohort);
    }
  }

  const lower = entries.filter(entry => entry.syllabusLinks.length === 0);
  assert.equal(lower.length, 50);
  for (const cohort of lowerCohorts) {
    for (const field of ["lessonApproach", "assignmentDemand", "assessmentExpectation"]) {
      const values = lower.map(entry => entry.cohortGuidance[cohort][field]);
      assert.equal(new Set(values).size, lower.length,
        cohort + ": " + field + " moet per onderbouwcontext inhoudelijk eigen zijn.");
    }
  }
  const upper = entries.filter(entry => entry.syllabusLinks.length > 0);
  assert.equal(upper.length, 50);
  for (const cohort of upperCohorts) {
    const applicable = upper.filter(entry => entry.cohortGuidance[cohort]);
    for (const field of ["lessonApproach", "assignmentDemand", "assessmentExpectation"]) {
      const values = applicable.map(entry => entry.cohortGuidance[cohort][field]);
      assert.equal(new Set(values).size, applicable.length,
        cohort + ": " + field + " moet per bovenbouwcontext inhoudelijk eigen zijn.");
    }
  }
  for (const entry of upper) {
    for (const cohort of Object.keys(entry.cohortGuidance)) {
      const profile = entry.cohortGuidance[cohort];
      assert.ok(cohort === "havo-5"
        ? /kernvraag/i.test(profile.lessonApproach)
        : profile.lessonApproach.includes(entry.centralQuestion),
        entry.id + ": " + cohort + " lesaanpak moet op de centrale vraag aansluiten.");
      assert.ok(profile.assignmentDemand.includes(entry.biologyConcepts[0]),
        entry.id + ": " + cohort + " opdrachtdemand moet een kernconcept benutten.");
      assert.ok(profile.assessmentExpectation.includes(entry.centralQuestion),
        entry.id + ": " + cohort + " toetsverwachting moet op de centrale vraag aansluiten.");
    }
  }
  for (const entry of lower) {
    for (const cohort of lowerCohorts) {
      const profile = entry.cohortGuidance[cohort];
      assert.ok(profile.lessonApproach.includes(entry.centralQuestion),
        entry.id + ": " + cohort + " lesaanpak moet op de centrale vraag aansluiten.");
      assert.ok(profile.assignmentDemand.includes(entry.biologyConcepts[0]),
        entry.id + ": " + cohort + " opdrachtdemand moet een kernconcept benutten.");
      assert.ok(profile.assessmentExpectation.includes(entry.centralQuestion),
        entry.id + ": " + cohort + " toetsverwachting moet contextgericht zijn.");
    }
  }
  for (const entry of lower.filter(item => /seksualiteit|soa|hpv|menstruatie|puberteit|grenzen/i.test(item.id))) {
    for (const cohort of lowerCohorts) {
      assert.match(entry.cohortGuidance[cohort].lessonApproach, /vraag nooit naar persoonlijke ervaringen/i,
        entry.id + ": docent moet persoonlijke gegevens buiten de les houden.");
    }
  }
});

test("vergelijkbare onderwerpen hebben een duidelijk eigen biologisch leerdoel", () => {
  const lowerGlucose = data.contexts.find(item => item.id === "bloedsuiker-na-maaltijd");
  const diabetes = data.contexts.find(item => item.id === "diabetes-glucoseregulatie");
  assert.match(lowerGlucose.centralQuestion, /na een maaltijd/i);
  assert.match(lowerGlucose.context, /fictieve meetreeks/i);
  assert.match(diabetes.centralQuestion, /diabetes type 1 of type 2/i);
  assert.match(diabetes.context, /doelcellen minder goed op insuline/i);
  assert.match(diabetes.assignmentIdea, /welke schakel in de terugkoppeling verstoord/i);

  const allopatric = data.contexts.find(item => item.id === "soortvorming-eilandpopulatie");
  const sympatric = data.contexts.find(item => item.id === "cichliden-kleur-partnerkeuze-soortvorming");
  assert.match(allopatric.context, /stichterpopulatie/i);
  assert.match(allopatric.context, /genetische drift/i);
  assert.match(allopatric.conceptualPath, /geografische barrière/i);
  assert.match(sympatric.context, /in hetzelfde meer/i);
  assert.match(sympatric.conceptualPath, /kleurwaarneming/i);
  assert.match(sympatric.conceptualPath, /partnerkeuze/i);
  assert.match(allopatric.transferTask, /Victoriameercichliden/i);
  assert.match(sympatric.transferTask, /eilandpopulaties/i);
});

test("havo en vwo gebruiken alle passende SLO-contextsoorten en deelnemersrollen", () => {
  const upper = data.contexts.filter(item => item.syllabusLinks.length > 0);
  assert.equal(upper.length, 50);
  const allowedVwoTypes = [
    "wetenschappelijke context",
    "beroepscontext waarvoor een wetenschappelijke opleiding is vereist",
    "leefwereldcontext"
  ];
  const vwoTypeCounts = Object.fromEntries(allowedVwoTypes.map(type => [
    type, upper.filter(context => context.contextRoles?.vwo?.type === type).length
  ]));
  for (const type of allowedVwoTypes) {
    assert.ok(vwoTypeCounts[type] > 0, "VWO-contextbibliotheek mist contextsoort " + type);
  }
  for (const context of upper) {
    assert.ok(context.contextRoles?.vwo?.role, context.id + ": vwo-deelnemersrol ontbreekt.");
    assert.ok(allowedVwoTypes.includes(context.contextRoles.vwo.type),
      context.id + ": vwo-contextsoort is niet volgens de SLO-indeling.");
    for (const [cohort, profile] of Object.entries(context.cohortGuidance)) {
      const track = cohort.startsWith("havo") ? "havo" : "vwo";
      assert.equal(profile.participantRole, context.contextRoles[track]?.role || "",
        context.id + ": deelnemersrol past niet bij " + cohort);
    }
    if (context.id === "ontstaan-leven-vwo") {
      assert.equal(context.contextRoles.havo, null);
      assert.deepEqual(Object.keys(context.cohortGuidance).sort(), ["vwo-4", "vwo-5", "vwo-6"]);
    } else {
      assert.ok(context.contextRoles.havo?.role, context.id + ": havo-deelnemersrol ontbreekt.");
      assert.ok(["beroepscontext", "leefwereldcontext"].includes(context.contextRoles.havo.type),
        context.id + ": havo mag niet als wetenschappelijke context zijn geclassificeerd.");
    }
  }
});

test("de 2028 syllabi hebben volledige, niveaugebonden dekking van alle M-, O- en P-subdomeinen", () => {
  const upper = data.contexts.filter(context => context.syllabusLinks.length > 0);
  const codesFor = track => new Set(upper.flatMap(context =>
    context.syllabusLinks.filter(link => link.track === track).map(link => link.newCode)));
  const havo = [...Array(8)].map((_, i) => "M" + (i + 1))
    .concat([...Array(9)].map((_, i) => "O" + (i + 1)), [...Array(5)].map((_, i) => "P" + (i + 1)));
  const vwo = [...Array(8)].map((_, i) => "M" + (i + 1))
    .concat([...Array(9)].map((_, i) => "O" + (i + 1)), [...Array(6)].map((_, i) => "P" + (i + 1)));
  assert.deepEqual([...codesFor("havo")].sort(), havo.slice().sort(), "Havo moet alle 22 syllabus-subdomeinen vertegenwoordigen.");
  assert.deepEqual([...codesFor("vwo")].sort(), vwo.slice().sort(), "Vwo moet alle 23 syllabus-subdomeinen vertegenwoordigen.");
});

test("alle 214 individuele CE/SE-koppelingen volgen de officiële SLO-verdeling", () => {
  const expected = {
    havo: {
      M1: "SE", M2: "CE", M3: "CE", M4: "SE", M5: "SE", M6: "SE", M7: "CE", M8: "CE",
      O1: "CE", O2: "CE", O3: "CE", O4: "SE", O5: "SE", O6: "SE", O7: "SE", O8: "SE", O9: "SE",
      P1: "CE", P2: "SE", P3: "CE", P4: "CE", P5: "SE"
    },
    vwo: {
      M1: "CE", M2: "CE", M3: "CE", M4: "CE", M5: "SE", M6: "SE", M7: "CE", M8: "CE",
      O1: "CE", O2: "CE", O3: "CE", O4: "SE", O5: "SE", O6: "SE", O7: "SE", O8: "SE", O9: "CE",
      P1: "CE", P2: "CE", P3: "CE", P4: "CE", P5: "SE", P6: "SE"
    }
  };
  const officialTitles =   {
      "havo": {
          "M1": "Eiwitsynthese",
          "M2": "Stofwisseling van de cel",
          "M3": "Zelforganisatie van cellen",
          "M4": "Moleculaire interactie",
          "M5": "DNA-replicatie",
          "M6": "Levenscyclus van de cel",
          "M7": "Erfelijke eigenschap",
          "M8": "Selectie",
          "O1": "Stofwisseling van het organisme",
          "O2": "Zelfregulatie van het organisme",
          "O3": "Afweer van het organisme",
          "O4": "Beweging van het organisme",
          "O5": "Waarneming door het organisme",
          "O6": "Zelforganisatie van het organisme",
          "O7": "Gedrag en interactie",
          "O8": "Seksualiteit",
          "O9": "Voortplanting van het organisme",
          "P1": "Regulatie van ecosystemen",
          "P2": "Zelforganisatie van ecosystemen",
          "P3": "Interactie in ecosystemen",
          "P4": "Soortvorming",
          "P5": "Biodiversiteit"
      },
      "vwo": {
          "M1": "Eiwitsynthese",
          "M2": "Stofwisseling van de cel",
          "M3": "Zelforganisatie van cellen",
          "M4": "Moleculaire en cellulaire interactie",
          "M5": "DNA-replicatie",
          "M6": "Levenscyclus van de cel",
          "M7": "Reproductie van het organisme",
          "M8": "Selectie",
          "O1": "Stofwisseling van het organisme",
          "O2": "Zelfregulatie van het organisme",
          "O3": "Afweer van het organisme",
          "O4": "Beweging van het organisme",
          "O5": "Waarneming door het organisme",
          "O6": "Zelforganisatie van het organisme",
          "O7": "Gedrag en interactie",
          "O8": "Seksualiteit",
          "O9": "Reproductie van het organisme",
          "P1": "Regulatie van ecosystemen",
          "P2": "Zelforganisatie van ecosystemen",
          "P3": "Interactie in ecosystemen",
          "P4": "Soortvorming",
          "P5": "Biodiversiteit",
          "P6": "Ontstaan van het leven"
      }
  };
  const upper = data.contexts.filter(context => context.syllabusLinks.length > 0);
  let checked = 0;
  for (const context of upper) {
    for (const link of context.syllabusLinks) {
      const expectedPart = expected[link.track]?.[link.newCode];
      assert.ok(expectedPart, context.id + ": onbekend subdomein " + link.track + " " + link.newCode);
      assert.equal(link.assessmentPart, expectedPart,
        context.id + ": onjuiste CE/SE-status voor " + link.track + " " + link.newCode);
      assert.equal(link.title, officialTitles[link.track]?.[link.newCode],
        context.id + ": syllabusnaam wijkt af van de officiële titel voor " + link.track + " " + link.newCode);
      checked += 1;
    }
  }
  assert.equal(checked, 214);
  for (const track of ["havo", "vwo"]) {
    const actual = new Set(upper.flatMap(context =>
      context.syllabusLinks.filter(link => link.track === track).map(link => link.newCode)
    ));
    assert.deepEqual([...actual].sort(), Object.keys(expected[track]).sort(),
      track + ": alle toepasselijke syllabus-subdomeinen moeten vertegenwoordigd zijn.");
  }
});

test("iedere bovenbouwcontext heeft minstens twee inhoudelijke of contextuele bronnen naast syllabus en SLO", () => {
  const upper = data.contexts.filter(context => context.syllabusLinks.length > 0);
  assert.equal(upper.length, 50);
  for (const context of upper) {
    const supportingSources = context.sources.filter(source =>
      !/(examenblad\.nl|slo\.nl)/i.test(source.url)
    );
    assert.ok(supportingSources.length >= 2,
      context.id + ": minimaal twee inhoudelijke of contextuele bronnen naast syllabus en SLO vereist.");
    assert.equal(new Set(context.sources.map(source => source.url)).size, context.sources.length,
      context.id + ": dubbele bron-URL gevonden.");
    for (const source of context.sources) {
      assert.ok(source.label && /^https:\/\//.test(source.url),
        context.id + ": bronlabel of HTTPS-link ontbreekt.");
    }
  }
  assert.doesNotMatch(JSON.stringify(data),
    /Onderzoeksinformatie|Biologische en gezondheidskundige informatie|Natuurwetenschappelijke achtergrond/i,
    "Vage standaardlabels mogen niet als bronvermelding worden gebruikt.");
});

test("iedere context heeft minimaal twee herleidbare bronnen met unieke HTTPS-URL's", () => {
  const entries = buildContextenbibliotheekEntries(data);
  assert.equal(entries.length, 100);
  for (const entry of entries) {
    assert.ok(entry.sources.length >= 2, entry.id + ": minimaal twee inhoudelijke bronnen vereist.");
    assert.equal(new Set(entry.sources.map(source => source.url)).size, entry.sources.length,
      entry.id + ": dubbele bron-URL gevonden.");
    assert.equal(new Set(entry.sources.map(source => source.label)).size, entry.sources.length,
      entry.id + ": elke bron moet een eigen, onderscheidend label hebben.");
    for (const source of entry.sources) {
      assert.ok(source.label && /^https:\/\//.test(source.url),
        entry.id + ": bronlabel of HTTPS-link ontbreekt.");
      assert.doesNotMatch(source.label, /^(bron|achtergrond|informatie|onderzoek|website|artikel)(?:\s|$)/i,
        entry.id + ": te algemeen bronlabel " + source.label);
    }
  }
  const sourcesFor = id => entries.find(entry => entry.id === id).sources;
  assert.ok(sourcesFor("koel-schoolplein").some(source => source.url === "https://www.rivm.nl/ggd-richtlijnen-mmk/ggd-richtlijn-mmk-hitte-gezondheid"),
    "De schoolpleincontext moet een inhoudelijke bron over hitte, schaduw en groen bevatten.");
  assert.ok(sourcesFor("scholekster-gedrag-ethogram").some(source => source.url === "https://www.vogelbescherming.nl/ontdek-vogels/kennis-over-vogels/vogelgids/vogel/scholekster"),
    "De scholekstercontext moet een soortspecifieke bron over territorium en broedgedrag bevatten.");
  assert.ok(sourcesFor("regenwormen-bodemleven").some(source => source.url === "https://research.wur.nl/en/publications/ecological-functions-of-earthworms-in-soil/"),
    "De regenwormcontext moet op een bron over ecologische functies van regenwormen steunen.");
  assert.ok(sourcesFor("mycorrhiza-planten-schimmels").some(source => source.url === "https://edepot.wur.nl/633585"),
    "De mycorrhizacontext moet op onderzoek naar de ecologische werking van mycorrhiza steunen.");
  assert.doesNotMatch(JSON.stringify(data), /Laat hen\s+(analyseer|interpreteer|vergelijk|verklaar|onderzoek|beschrijf|formuleer)\b/i);
});

test("sikkelcelziekte verbindt eiwitsynthese, erfelijkheid, selectie en zuurstoftransport", () => {
  const context = data.contexts.find(item => item.id === "sikkelcelziekte-hemoglobine-selectie");
  assert.ok(context, "De sikkelcelcasus ontbreekt.");
  assert.match(context.centralQuestion, /HBB-gen/);
  assert.match(context.context, /HbAS is meestal dragerschap zonder de ziekte/i);
  assert.match(context.context, /geen volledige bescherming tegen malaria/i);
  assert.deepEqual(context.syllabusLinks.map(link =>
    `${link.track}:${link.newCode}:${link.assessmentPart}`
  ).sort(), [
    "havo:M1:SE", "havo:M7:CE", "havo:M8:CE", "havo:O1:CE",
    "vwo:M1:CE", "vwo:M7:CE", "vwo:M8:CE", "vwo:O1:CE"
  ].sort());
  assert.deepEqual(Object.keys(context.cohortGuidance).sort(),
    ["havo-4", "havo-5", "vwo-4", "vwo-5", "vwo-6"].sort());
  assert.ok(context.sources.some(source => source.url === "https://www.nhlbi.nih.gov/health/sickle-cell-disease/causes"));
  assert.ok(context.sources.some(source => source.url === "https://medlineplus.gov/genetics/gene/hbb/"));
});

test("bruin vet verbindt energieomzetting, receptorwerking en temperatuurregulatie", () => {
  const context = data.contexts.find(item => item.id === "bruine-vetcellen-warmteproductie");
  assert.ok(context, "De context over bruin vet ontbreekt.");
  assert.ok(context.contextAreas.includes("Energie"));
  assert.match(context.centralQuestion, /chemische energie.*warmte/i);
  assert.match(context.context, /UCP1/);
  assert.match(context.context, /hoeveelheid en activiteit verschillen/i);
  assert.deepEqual(context.syllabusLinks.map(link =>
    `${link.track}:${link.newCode}:${link.assessmentPart}`
  ).sort(), [
    "havo:M2:CE", "havo:O2:CE", "havo:M4:SE",
    "vwo:M2:CE", "vwo:O2:CE", "vwo:M4:CE"
  ].sort());
  assert.deepEqual(Object.keys(context.cohortGuidance).sort(),
    ["havo-4", "havo-5", "vwo-4", "vwo-5", "vwo-6"].sort());
  assert.ok(context.sources.some(source => source.url === "https://www.ncbi.nlm.nih.gov/books/NBK543783/"));
  assert.ok(context.sources.some(source => source.url === "https://pmc.ncbi.nlm.nih.gov/articles/PMC6090055/"));
});

test("reukzintuig verbindt waarneming, moleculaire interactie en gasveiligheid", () => {
  const context = data.contexts.find(item => item.id === "reukzintuig-gasodorant");
  assert.ok(context, "De context over het reukzintuig ontbreekt.");
  assert.ok(context.contextAreas.includes("Veiligheid"));
  assert.match(context.context, /THT/);
  assert.match(context.context, /niet alle gevaarlijke gassen zijn te ruiken/i);
  assert.match(context.sourceNote, /koolmonoxide is reukloos/i);
  assert.deepEqual(context.syllabusLinks.map(link =>
    `${link.track}:${link.newCode}:${link.assessmentPart}`
  ).sort(), [
    "havo:O5:SE", "havo:M4:SE", "vwo:O5:SE", "vwo:M4:CE"
  ].sort());
  assert.deepEqual(Object.keys(context.cohortGuidance).sort(),
    ["havo-4", "havo-5", "vwo-4", "vwo-5", "vwo-6"].sort());
  assert.ok(context.sources.some(source => source.url === "https://www.kiwa.com/nl/nl/diensten/consultancy/odorantanalyse/"));
  assert.ok(context.sources.some(source => source.url === "https://www.ncbi.nlm.nih.gov/books/NBK55985/"));
});

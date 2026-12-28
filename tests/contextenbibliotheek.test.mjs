import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { buildContextenbibliotheekEntries } from "../assets/js/contextenbibliotheek.mjs";

const data = JSON.parse(readFileSync(new URL("../assets/data/contextenbibliotheek.json", import.meta.url), "utf8"));

test("de bibliotheek gebruikt eigen onderwijscontexten en geen examencontextgroepen", () => {
  const entries = buildContextenbibliotheekEntries(data);
  assert.equal(entries.length, 45);
  assert.ok(entries.some(entry => entry.origin === "bioscope"));
  assert.ok(entries.some(entry => entry.origin === "source"));
  assert.ok(entries.every(entry => entry.centralQuestion && entry.context));
  assert.ok(entries.every(entry => entry.goalLinks.length > 0));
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
});

test("de uitbreiding voegt vijftien inhoudelijk verschillende contexten toe", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const ids = entries.map(entry => entry.id);
  assert.equal(new Set(ids).size, 50, "Context-ID's moeten uniek zijn.");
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

test("de tweede uitbreiding vult de menselijke fysiologie, celbiologie en voortplanting aan", () => {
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

test("de derde uitbreiding verbreedt voortplanting, seksuele gezondheid en seizoensbiologie", () => {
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


test("alle contexten hebben zes expliciete leerjaarprofielen", () => {
  const entries = buildContextenbibliotheekEntries(data);
  const cohorts = ["havo-1", "havo-2", "havo-3", "vwo-1", "vwo-2", "vwo-3"];
  for (const entry of entries) {
    assert.deepEqual(Object.keys(entry.cohortGuidance).sort(), cohorts.slice().sort(), entry.title);
    for (const cohort of cohorts) {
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

test("leerjaar 1 begint zonder formele voorkennis; leerjaar 3 vraagt om complexere toepassing", () => {
  const entries = buildContextenbibliotheekEntries(data);
  for (const entry of entries) {
    assert.match(entry.cohortGuidance["havo-1"].priorKnowledge, /niet uit van formele voorkennis/i);
    assert.match(entry.cohortGuidance["vwo-1"].priorKnowledge, /niet uit van formele voorkennis/i);
    assert.match(entry.cohortGuidance["havo-3"].assignmentDemand, /twee situaties vergelijken|gegevens selecteren/i);
    assert.match(entry.cohortGuidance["vwo-3"].assessmentExpectation, /meerlagige verklaring|bovenbouw/i);
  }
  assert.notEqual(
    entries[0].cohortGuidance["havo-1"].assessmentExpectation,
    entries[0].cohortGuidance["havo-3"].assessmentExpectation
  );
  assert.notEqual(
    entries[0].cohortGuidance["vwo-1"].assignmentDemand,
    entries[0].cohortGuidance["vwo-3"].assignmentDemand
  );
});

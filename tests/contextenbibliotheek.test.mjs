import test from "node:test";
import assert from "node:assert/strict";
import { buildContextenbibliotheekEntries } from "../assets/js/contextenbibliotheek.mjs";

const goalMatch = (endtermCode, endterm, conceptCode, officialCode, specificationRef, additional = []) => ({
  status: "mapped",
  framework_id: "havo-current-ce-2028",
  endterm_code: endtermCode,
  endterm,
  concept_code: conceptCode,
  official_codes: [officialCode],
  specification_ref: specificationRef,
  additional_matches: additional
});

test("contextindex verzamelt fragmenten, concepten, syllabusonderdelen en SLO-aanknopingspunten", () => {
  const dataset = {
    contextGroups: [{
      id: "ctx-1",
      title: "Voorbeeldcontext",
      examId: "havo-2026-t1",
      level: "havo",
      year: 2026,
      period: 1,
      questionIds: ["q1", "q2"],
      questionNumbers: [1, 2],
      sourcePages: [3, 4],
      fragments: [{ id: "f1", imageUrl: "https://example.test/context.png", order: 1 }]
    }],
    questions: [
      {
        id: "q1", contextGroupId: "ctx-1", level: "havo", number: 1,
        classification: {
          theme: "Stofwisseling en transport",
          concept: "O1.6 Transport",
          programmes: {
            current: goalMatch("O1", "O1 · Stofwisseling van het organisme", "O1.6 Transport", "B3", "O1.6, specificatie 3", [
              {
                status: "mapped",
                framework_id: "havo-current-ce-2028",
                endterm_code: "O3",
                endterm: "O3 · Afweer van het organisme",
                concept_code: "O3.1 Afweer",
                official_codes: ["B5"],
                specification_ref: "O3.1, specificatie 2",
                role: "aanvullende rechtstreekse koppeling"
              }
            ])
          }
        }
      },
      {
        id: "q2", contextGroupId: "ctx-1", level: "havo", number: 2,
        classification: {
          theme: "Stofwisseling en transport",
          concept: "O1.6 Transport",
          programmes: {
            current: goalMatch("O1", "O1 · Stofwisseling van het organisme", "O1.6 Transport", "B3", "O1.6, specificatie 4")
          }
        }
      }
    ]
  };

  const [entry] = buildContextenbibliotheekEntries(dataset);
  assert.equal(entry.id, "ctx-1");
  assert.equal(entry.questionCount, 2);
  assert.equal(entry.fragmentCount, 1);
  assert.deepEqual(entry.sourcePages, [3, 4]);
  assert.deepEqual(entry.themes.map(item => item.label), ["Stofwisseling en transport"]);
  assert.deepEqual(entry.concepts.map(item => item.label), ["O1.6 Transport", "O3.1 Afweer"]);
  assert.ok(entry.syllabusParts.some(item => item.level === "havo" && item.code === "O1" && item.officialCodes.includes("B3")));
  assert.ok(entry.syllabusParts.some(item => item.code === "O3" && item.includesAdditionalMatch));
  assert.ok(entry.kerndoelen.some(item => item.key === "32A"));
  assert.ok(entry.kerndoelen.some(item => item.key === "32C"));
});

test("havo- en vwo-syllabusonderdelen blijven afzonderlijk geïndexeerd", () => {
  const dataset = {
    contextGroups: [
      { id: "h", title: "Havo-context", level: "havo", questionIds: ["qh"], fragments: [] },
      { id: "v", title: "Vwo-context", level: "vwo", questionIds: ["qv"], fragments: [] }
    ],
    questions: [
      {
        id: "qh", contextGroupId: "h", level: "havo", number: 1,
        classification: { programmes: { current: { status: "mapped", framework_id: "havo-current-ce-2028", endterm_code: "M8", endterm: "M8 · Selectie", concept_code: "M8.2 Mutatie", official_codes: ["F1"], additional_matches: [] } } }
      },
      {
        id: "qv", contextGroupId: "v", level: "vwo", number: 1,
        classification: { programmes: { current: { status: "mapped", framework_id: "vwo-current-ce-2028", endterm_code: "M8", endterm: "M8 · Selectie", concept_code: "M8.2 Mutatie", official_codes: ["F1"], additional_matches: [] } } }
      }
    ]
  };

  const entries = buildContextenbibliotheekEntries(dataset);
  assert.equal(entries.length, 2);
  assert.equal(entries.find(item => item.id === "h").syllabusParts[0].frameworkId, "havo-current-ce-2028");
  assert.equal(entries.find(item => item.id === "v").syllabusParts[0].frameworkId, "vwo-current-ce-2028");
  assert.notEqual(entries.find(item => item.id === "h").syllabusParts[0].key, entries.find(item => item.id === "v").syllabusParts[0].key);
  assert.ok(entries.every(item => item.kerndoelen.some(goal => goal.key === "32B")));
});

test("contexten zonder actuele syllabusrubricering blijven vindbaar zonder geforceerde kerndoelkoppeling", () => {
  const dataset = {
    contextGroups: [{ id: "ctx", title: "Niet gerubriceerde context", level: "havo", questionIds: ["q"], fragments: [] }],
    questions: [{
      id: "q", contextGroupId: "ctx", level: "havo", number: 1,
      classification: { concept: "Onderwerp zonder syllabusmatch", programmes: { current: { status: "no_direct_match" } } }
    }]
  };
  const [entry] = buildContextenbibliotheekEntries(dataset);
  assert.equal(entry.title, "Niet gerubriceerde context");
  assert.equal(entry.concepts[0].label, "Onderwerp zonder syllabusmatch");
  assert.equal(entry.syllabusParts.length, 0);
  assert.equal(entry.kerndoelen.length, 0);
});


test("specifieke deelconceptkoppeling gaat vóór de brede syllabuscode", () => {
  const dataset = {
    contextGroups: [{ id: "dna", title: "DNA-context", level: "vwo", questionIds: ["dna-q"], fragments: [] }],
    questions: [{
      id: "dna-q", contextGroupId: "dna", level: "vwo", number: 1,
      classification: {
        theme: "Erfelijkheid en voortplanting",
        programmes: {
          current: {
            status: "mapped", framework_id: "vwo-current-ce-2028",
            endterm_code: "M1", endterm: "M1 · Eiwitsynthese",
            concept_code: "M1.1 DNA", official_codes: ["B1"], additional_matches: []
          }
        }
      }
    }]
  };
  const [entry] = buildContextenbibliotheekEntries(dataset);
  assert.deepEqual(entry.kerndoelen.map(goal => goal.key), ["32B"],
    "DNA als deelconcept moet aan voortbestaan van leven op aarde worden gekoppeld, niet automatisch ook aan 32A.");
  assert.deepEqual(entry.themes.map(theme => theme.label), ["Erfelijkheid en voortplanting"]);
});

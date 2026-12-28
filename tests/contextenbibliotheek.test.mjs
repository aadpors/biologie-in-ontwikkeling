import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { buildContextenbibliotheekEntries } from "../assets/js/contextenbibliotheek.mjs";

const data = JSON.parse(readFileSync(new URL("../assets/data/contextenbibliotheek.json", import.meta.url), "utf8"));

test("de bibliotheek gebruikt eigen onderwijscontexten en geen examencontextgroepen", () => {
  const entries = buildContextenbibliotheekEntries(data);
  assert.equal(entries.length, 15);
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

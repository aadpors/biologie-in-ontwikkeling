const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

const mockModule = `
const savedSets = [];
const savedItems = new Map();
let nextSetId = 0;
export function createClient() {
  const role = localStorage.getItem("mockRole") || "student";
  const isTeacher = role === "teacher";
  const isLearner = role === "learner";
  const currentUser = isTeacher ? { id: "practice-teacher", email: "docent@example.test", app_metadata: { role: "teacher" } } : isLearner ? { id: "practice-learner", email: "ABCDEF1234@learners.bioscope.invalid", app_metadata: { bioscope_account_type: "learner" } } : null;
  return {
    auth: {
      onAuthStateChange: callback => ({ data: { subscription: { unsubscribe() {} } } }),
      getSession: async () => ({ data: { session: currentUser ? { user: currentUser } : null } }),
      // The learner client uses its own auth storage and must not inherit the teacher identity.
      getUser: async () => ({ data: { user: currentUser }, error: null }),
      signInAnonymously: async () => { window.__anonymousSignIn = (window.__anonymousSignIn || 0) + 1; return { data: { session: { user: { id: "practice-student", is_anonymous: true } } }, error: null }; }
    },
    functions: { invoke: async (name,args) => { window.__notificationInvoke = { name, args }; return { data: { sent: true }, error: null }; } },
    rpc: async (name, args) => {
      if (name === "create_teacher_practice_set") {
        window.__practiceCreateArgs = args;
        const id = "practice-set-" + (++nextSetId);
        savedSets.push({ id, title: args.p_title, instructions: args.p_instructions, settings: args.p_settings, status: "draft", access_code: null });
        savedItems.set(id, args.p_items);
        return { data: { id, status: "draft" }, error: null };
      }
      if (name === "update_teacher_practice_set") {
        window.__practiceUpdateArgs = args;
        const set = savedSets.find(x => x.id === args.p_practice_set_id);
        if (!set || !["draft", "published"].includes(set.status)) return { data: null, error: { message: "Set not found" } };
        const status = set.status;
        Object.assign(set, { title: args.p_title, instructions: args.p_instructions, settings: args.p_settings });
        savedItems.set(set.id, args.p_items);
        return { data: { id: set.id, status, question_count: args.p_items.length }, error: null };
      }
      if (name === "publish_teacher_practice_set") {
        const set = savedSets.find(x => x.id === args.p_practice_set_id);
        if (set) { set.status = "published"; set.access_code = "ABCDEF1234567890ABCD"; }
        return { data: { id: args.p_practice_set_id, access_code: "ABCDEF1234567890ABCD", status: "published" }, error: null };
      }
      if (name === "get_public_teacher_practice_set" && args.p_access_code === "ABCDEF1234567890ABCD") return { data: {
        id: "b9c50d3d-116f-4cec-9f62-89bb4ebc82a3",
        title: "Oefenen: tekenbeten", instructions: "Oefen met de examenvragen.", settings: { shuffle: false, allow_teacher_questions: true },
        items: [
          { question_id: localStorage.getItem("mockMissingQuestion") ? "missing-question-id" : "havo-2023-t1-q23", position: 1 }
        ]
      }, error: null };
      if (name === "start_teacher_practice_set") { window.__practiceSetStarted = args; return { data: { started: true }, error: null }; }
      if (name === "get_my_teacher_practice_set_progress") return { data: [], error: null };
      if (name === "get_my_teacher_practice_set_conversations") return { data: JSON.parse(localStorage.getItem("mockPracticeSetConversations") || "[]"), error: null };
      if (name === "send_teacher_practice_set_message") {
        const conversationId = args.p_conversation_id || "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
        const messageId = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
        localStorage.setItem("mockConversationId", conversationId);
        const messages = JSON.parse(localStorage.getItem("mockThreadMessages") || "[]");
        messages.push({ id: messageId, sender_role: isTeacher ? "teacher" : "learner", body: args.p_body, created_at: new Date().toISOString(), is_mine: true });
        localStorage.setItem("mockThreadMessages", JSON.stringify(messages));
        localStorage.setItem("mockPracticeSetConversations", JSON.stringify([{
          conversation_id: conversationId, question_id: args.p_question_id, message_count: messages.length,
          last_sender_role: isTeacher ? "teacher" : "learner", unread_for_learner_count: isLearner ? 0 : 0,
          unread_for_teacher_count: isTeacher ? 0 : 1, last_message_at: new Date().toISOString()
        }]));
        return { data: { conversation_id: conversationId, message_id: messageId, sender_role: isTeacher ? "teacher" : "learner" }, error: null };
      }
      if (name === "get_teacher_practice_set_thread") {
        const conversationId = args.p_conversation_id || localStorage.getItem("mockConversationId") || null;
        return { data: {
          set: { id: args.p_practice_set_id, title: "Oefenen: tekenbeten", instructions: "Oefen met de examenvragen.", settings: { allow_teacher_questions: true } },
          conversation_id: conversationId, question_id: args.p_question_id || "havo-2023-t1-q23",
          learner_code: "ABCDEF1234", learner_answer: { answer: { choice: "C" }, self_score: 2, answered: true },
          can_send: true, messages: JSON.parse(localStorage.getItem("mockThreadMessages") || "[]")
        }, error: null };
      }
      if (name === "record_teacher_practice_set_progress") { window.__practiceSetProgress = (window.__practiceSetProgress || []).concat(args); const stored = JSON.parse(localStorage.getItem("mockPracticeSetProgress") || "[]"); stored.push(args); localStorage.setItem("mockPracticeSetProgress", JSON.stringify(stored)); return { data: true, error: null }; }
      if (name === "record_teacher_practice_set_first_attempt") { window.__practiceSetFirstAttempts = (window.__practiceSetFirstAttempts || []).concat(args); return { data: true, error: null }; }
      if (name === "get_teacher_practice_set_conversation_report") return { data: [{
        conversation_id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", learner_id: "practice-learner",
        learner_code: "ABCDEF1234", question_id: "havo-2023-t1-q23", message_count: 2,
        unread_for_teacher_count: 1, unread_for_learner_count: 0, last_sender_role: "learner", last_message_at: "2026-12-23T10:20:00Z"
      }], error: null };
      if (name === "get_teacher_practice_set_report") return { data: {
        set: { id: args.p_practice_set_id, title: "Oefenen: tekenbeten", instructions: "Oefen met de examenvragen.", question_count: 1 },
        participants: [{ learner_code: "ABCDEF1234", started_at: "2026-12-23T10:00:00Z", last_active_at: "2026-12-23T10:15:00Z", answered_count: 1, scored_count: 1, ai_used_question_count: 1, ai_response_count: 2, earned_points: 2, possible_points: 2, independent_earned_points: 2, independent_possible_points: 2, first_attempts: [{ question_id: "havo-2023-t1-q23", answer: { choice: "C" }, earned_points: 2, max_points: 2, attempted_at: "2026-12-23T10:10:00Z", ai_used: true, ai_used_before_attempt: false }], ai_uses: [{ question_id: "havo-2023-t1-q23", first_used_at: "2026-12-23T10:12:00Z", successful_response_count: 2, has_first_attempt: true, used_before_first_attempt: false }] }]
      }, error: null };
      return { data: null, error: { message: "Invalid test request: " + name } };
    },
    from(table) {
      let practiceSetId = null;
      if (table === "site_usage_events") return { insert: async payload => { window.__siteAnalyticsEvents = (window.__siteAnalyticsEvents || []).concat(payload); return { data: null, error: null }; } };
      const query = {
        maybeSingle: async () => ({ data: table === "bioscope_learner_profiles" && isLearner ? { user_id: currentUser.id } : null, error: null }),
        select() { return query; }, order() { return query; }, limit() { return query; },
        eq(column, value) { if (column === "practice_set_id") practiceSetId = value; return query; },
        then(resolve, reject) {
          let data = [];
          if (table === "bioscope_learner_profiles") { data = isLearner ? [{ user_id: currentUser.id }] : []; }
          else if (table === "teacher_practice_sets") {
            data = savedSets.map(set => ({ ...set, teacher_practice_set_items: (savedItems.get(set.id) || []).map(item => ({ question_id: item.question_id })) }));
          } else if (table === "teacher_practice_set_items") {
            data = (savedItems.get(practiceSetId) || []).map(item => ({ question_id: item.question_id }));
          }
          return Promise.resolve({ data, error: null }).then(resolve, reject);
        }
      };
      return query;
    }
  };
}
`;

async function installMock(page) {
  await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
    status: 200, contentType: "application/javascript",
    headers: { "Access-Control-Allow-Origin": "*" }, body: mockModule
  }));
}

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  try {
    // Shared set links now open the canonical learner module in set-filter mode.
    const studentContext = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    await studentContext.addInitScript(() => localStorage.setItem("mockRole", "learner"));
    const student = await studentContext.newPage();
    student.on("pageerror", e => errors.push("student: " + e.message));
    await installMock(student);
    await student.goto("http://127.0.0.1:8000/gedeelde-oefenset.html?oefenen=ABCDEF1234567890ABCD", { waitUntil: "networkidle" });
    await student.waitForURL(/examenoefenen\.html\?oefenen=ABCDEF1234567890ABCD/);
    await student.locator("#practiceSetIntro").waitFor({ state: "visible" });
    await student.locator('#contextStage [data-question-id="havo-2023-t1-q23"]').waitFor({ state: "visible" });
    assert.equal(await student.locator("#practiceSetTitle").innerText(), "Oefenen: tekenbeten");
    assert.equal(await student.locator("#examFilters").isVisible(), false, "Filters moeten tijdens een docentgestuurde oefenset verborgen zijn");
    const filterControlState = await student.locator("#examFilters select, #examFilters input, #examFilters button").evaluateAll(controls => ({
      total: controls.length,
      enabled: controls.filter(control => !control.disabled).length
    }));
    assert.ok(filterControlState.total > 0 && filterControlState.enabled === 0,
      "Alle aanwezige filtervelden en filteracties moeten ook technisch zijn uitgeschakeld in setmodus");
    assert.equal(await student.locator("#concept").isDisabled(), true,
      "De dynamisch gevulde conceptfilter moet ook na het laden van de examendatabase vergrendeld blijven");
    assert.equal(await student.locator("#contextStage [data-question-id]").count(), 1, "Alleen de vraag-ID uit de gedeelde set mag zichtbaar zijn");
    assert.equal(await student.locator("#contextStage .question-item").count(), 1, "De gedeelde vraag moet met de bestaande normale vraagweergave worden gerenderd");
    assert.equal(await student.locator(".student-question").count(), 0, "De oude aparte gedeelde-setrenderer mag niet meer worden gebruikt");
    assert.equal(await student.locator("#leavePracticeSet").innerText(), "Verlaat deze oefenset");
    const askTeacherSlot = student.locator('#contextStage [data-question-id="havo-2023-t1-q23"] .teacher-question-conversation');
    const askTeacherButton = askTeacherSlot.locator("button.teacher-chat-icon-button");
    await askTeacherButton.waitFor({ state: "visible" });
    assert.match(await askTeacherSlot.locator(".teacher-chat-icon-label").innerText(), /Vraag stellen aan docent/);
    const practiceUrl = student.url();
    await askTeacherButton.click();
    await student.locator("#practiceSetChatWidget").waitFor({ state: "visible" });
    assert.match(await student.locator("#practiceSetChatWidgetTitle").innerText(), /Vraag 23/);
    assert.equal(student.url(), practiceUrl, "Het vraaggebonden gesprek moet in de bestaande oefenpagina openen.");
    assert.equal(await student.locator("#practiceSetChatWidget iframe").count(), 0, "De chat moet rechtstreeks in de oefenpagina staan.");
    assert.equal(await student.locator("#practiceSetChatComposeLabel").innerText(), "Typ hier je vraag voor je docent:");
    assert.equal(await student.locator("#practiceSetChatBody").getByText(/Correctievoorschrift/).count(), 0,
      "De leerlingchat mag geen correctievoorschrift tonen.");
    await student.locator("#practiceSetChatInput").fill("Ik begrijp deze vraag nog niet helemaal.");
    await student.locator("#practiceSetChatInput").press("Control+Enter");
    await student.locator("#practiceSetChatStatus").getByText("Bericht verzonden.").waitFor();
    assert.equal(await student.evaluate(() => window.__notificationInvoke), undefined,
      "De realtime chat mag geen optionele e-mailnotificatie aanvragen.");
    await student.evaluate(() => {
      const messages = JSON.parse(localStorage.getItem("mockThreadMessages") || "[]");
      messages.push({ id: "cccccccc-cccc-4ccc-8ccc-cccccccccccc", sender_role: "teacher", body: "Kijk nog eens naar de context.", created_at: new Date().toISOString(), is_mine: false });
      localStorage.setItem("mockThreadMessages", JSON.stringify(messages));
      const conversations = JSON.parse(localStorage.getItem("mockPracticeSetConversations") || "[]");
      conversations[0].message_count = messages.length;
      conversations[0].unread_for_learner_count = 1;
      conversations[0].last_sender_role = "teacher";
      localStorage.setItem("mockPracticeSetConversations", JSON.stringify(conversations));
    });
    await student.reload({ waitUntil: "domcontentloaded" });
    assert.equal(await student.locator("#practiceSetConversationNotice").count(), 0,
      "Ongelezen docentreacties mogen geen inline banner toevoegen die de examenvragen verschuift.");
    const updatedQuestionLink = student.locator('#contextStage [data-question-id="havo-2023-t1-q23"] .teacher-question-conversation a');
    await student.locator('#contextStage [data-question-id="havo-2023-t1-q23"] .conversation-unread-dot').waitFor({ state: "attached" });
    assert.match(await student.locator('#contextStage [data-question-id="havo-2023-t1-q23"] .teacher-chat-icon-label').innerText(), /Gesprek met docent/,
      "Een ongelezen docentreactie moet bij de betreffende examenvraag als gesprek zichtbaar blijven.");
    await student.locator('#practiceSetChatToastList .practice-set-chat-toast[data-question-id="havo-2023-t1-q23"]').waitFor({ state: "visible" });
    assert.equal(await student.evaluate(() => window.__practiceSetStarted?.p_practice_set_id), "b9c50d3d-116f-4cec-9f62-89bb4ebc82a3", "Startregistratie moet de correcte oefenset gebruiken");
    await student.locator('[data-question-id="havo-2023-t1-q23"] [data-choice-radio][value="C"]').check();
    await student.locator('[data-question-id="havo-2023-t1-q23"] [data-check-answer]').click();
    await student.waitForFunction(() => window.__practiceSetFirstAttempts?.length === 1);
    await student.waitForFunction(() => window.__practiceSetProgress?.length >= 1);
    assert.equal(await student.evaluate(() => window.__practiceSetFirstAttempts[0].p_question_id), "havo-2023-t1-q23");
    assert.equal(await student.evaluate(() => window.__practiceSetFirstAttempts[0].p_earned_points), 2, "De eerste poging moet de bestaande puntberekening gebruiken");
    assert.equal(await student.evaluate(() => window.__practiceSetProgress[0].p_practice_set_id), "b9c50d3d-116f-4cec-9f62-89bb4ebc82a3");
    const progressWritesBeforeLeave = await student.evaluate(() => JSON.parse(localStorage.getItem("mockPracticeSetProgress") || "[]").length);
    await student.locator("#leavePracticeSet").click();
    await student.waitForURL(/examenoefenen\.html$/);
    const progressWritesAfterLeave = await student.evaluate(() => JSON.parse(localStorage.getItem("mockPracticeSetProgress") || "[]").length);
    assert.ok(progressWritesAfterLeave > progressWritesBeforeLeave, "Verlaten moet de laatste setvoortgang nog synchroniseren voordat de leerling teruggaat");
    await student.locator("#examFilters").waitFor({ state: "visible" });
    await student.goto("http://127.0.0.1:8000/gedeelde-oefenset.html", { waitUntil: "networkidle" });
    assert.equal(await student.locator("#code-entry").isVisible(), true, "Zonder code moet de invoerpagina zichtbaar blijven");
    assert.equal(await student.locator("#teacher-view, #teacher-email, #send-link").count(), 0, "Code-invoer mag geen docentlogin tonen");
    await student.locator("#student-code").fill("ABC");
    await student.locator("#open-student-set").click();
    assert.match(await student.locator("#student-code-status").innerText(), /20 tekens/);
    await student.locator("#student-code").fill("ABCDEF1234567890ABCD");
    await student.locator("#open-student-set").click();
    await student.waitForURL(/examenoefenen\.html\?oefenen=ABCDEF1234567890ABCD/);
    await student.locator("#practiceSetIntro").waitFor({ state: "visible" });
    await student.goto("http://127.0.0.1:8000/toetsen.html", { waitUntil: "networkidle" });
    await student.locator("#code-entry").waitFor({ state: "visible" });
    assert.match(student.url(), /gedeelde-oefenset\.html$/, "Oud toetsen-adres zonder code moet naar de leerlingcode-invoer verwijzen");
    await student.goto("http://127.0.0.1:8000/toetsen.html?oefenen=ABCDEF1234567890ABCD", { waitUntil: "networkidle" });
    await student.waitForURL(/examenoefenen\.html\?oefenen=ABCDEF1234567890ABCD/);
    await student.locator("#practiceSetIntro").waitFor({ state: "visible" });
    const desktop = await student.evaluate(() => ({ viewport: innerWidth, width: document.documentElement.scrollWidth }));
    assert.ok(desktop.width <= desktop.viewport, "Desktop-layout van de gedeelde oefenset heeft horizontale overflow");
    await student.screenshot({ path: "artifacts/practice-set-student-desktop.png", fullPage: true });
    await student.setViewportSize({ width: 390, height: 844 });
    const mobile = await student.evaluate(() => ({ viewport: innerWidth, width: document.documentElement.scrollWidth }));
    assert.ok(mobile.width <= mobile.viewport, "Mobiele layout van de gedeelde oefenset heeft horizontale overflow");
    await student.screenshot({ path: "artifacts/practice-set-student-mobile.png", fullPage: true });
    await student.goto("http://127.0.0.1:8000/examenoefenen.html", { waitUntil: "domcontentloaded" });
    assert.equal(await student.locator(".practice-set-entry").getAttribute("href"), "./gedeelde-oefenset.html", "Normale oefenmodule moet de code-invoer voor gedeelde oefensets blijven aanbieden");

    // Teacher composes, saves and publishes a set using the current exam dataset.
    const teacherContext = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    await teacherContext.addInitScript(() => localStorage.setItem("mockRole", "teacher"));
    const teacher = await teacherContext.newPage();
    teacher.on("pageerror", e => errors.push("teacher: " + e.message));
    await installMock(teacher);
    // A teacher session must not divert a learner clicking the shared-set entry to the teacher builder.
    await teacher.goto("http://127.0.0.1:8000/examenoefenen.html", { waitUntil: "domcontentloaded" });
    const sharedSetEntry = teacher.locator(".practice-set-entry");
    assert.equal(await sharedSetEntry.getAttribute("href"), "./gedeelde-oefenset.html", "De leerlinglink mag niet via de docentbouwer lopen");
    await sharedSetEntry.click();
    await teacher.locator("#code-entry").waitFor({ state: "visible" });
    assert.match(teacher.url(), /gedeelde-oefenset\.html$/, "Ook met een actieve docentlogin moet de leerling op de gedeelde-oefensetpagina uitkomen");
    assert.equal(await teacher.locator("#teacher-view, #teacher-email, #send-link").count(), 0, "Een leerlinglink mag nooit de docentomgeving tonen");
    await teacher.goto("http://127.0.0.1:8000/toetsen.html?docent=1", { waitUntil: "networkidle" });
    await teacher.locator("#teacher-view").waitFor({ state: "visible" });
    assert.equal(await teacher.locator("#tab-my-sets").getAttribute("aria-selected"), "true", "Mijn oefensets moet het standaardtabblad zijn");
    assert.equal(await teacher.locator("#tab-new-set").innerText(), "Oefenset maken", "De tweede tab moet standaard Oefenset maken heten");
    assert.equal(await teacher.locator("#my-sets-panel").isVisible(), true, "Mijn oefensets moet direct zichtbaar zijn na docentlogin");
    assert.equal(await teacher.locator("#new-set-panel").isVisible(), false, "Nieuwe oefenset moet bij binnenkomst verborgen zijn");
    await teacher.locator("#my-sets .my-sets-empty").waitFor({ state: "visible" });
    assert.match(await teacher.locator("#my-sets").innerText(), /Je hebt nog geen oefensets opgeslagen/);
    await teacher.locator("#my-sets .my-sets-empty button").click();
    assert.equal(await teacher.locator("#new-set-panel").isVisible(), true, "De lege lijst moet direct naar Nieuwe oefenset kunnen navigeren");
    assert.equal(await teacher.locator("#allowTeacherQuestions").isChecked(), false, "Vragen stellen aan de docent moet standaard uit staan");
    await teacher.locator("#allowTeacherQuestions").check();
    await teacher.locator("#set-title").fill("Hersteltest oefenset");
    await teacher.locator("#autosave-status").getByText(/Herstelkopie lokaal bijgewerkt/).waitFor();
    await teacher.reload({ waitUntil: "networkidle" });
    await teacher.locator("#recovery-notice").waitFor({ state: "visible" });
    await teacher.locator("#restore-recovery").click();
    assert.equal(await teacher.locator("#new-set-panel").isVisible(), true, "Herstellen moet het bewerkvenster opnieuw openen");
    assert.equal(await teacher.locator("#set-title").inputValue(), "Hersteltest oefenset", "Een tussentijds lokaal opgeslagen naam moet na herladen herstelbaar zijn");
    assert.equal(await teacher.locator("#allowTeacherQuestions").isChecked(), true, "De vraagfunctie moet in de lokale herstelkopie behouden blijven");
    assert.equal(await teacher.locator("#tab-new-set").getAttribute("aria-selected"), "true", "Nieuw tabblad moet als geselecteerd worden gemarkeerd");
    const openFilter = async filter => {
      if (!(await filter.locator("details").evaluate(details => details.open))) await filter.locator("summary").click();
    };
    const currentDataset = JSON.parse(fs.readFileSync("exam-data/bioscope-examenoefenen.json", "utf8"));
    const expectedSourceCount = currentDataset.totals.questionCount + " vragen";
    await teacher.locator("#source-count").filter({ hasText: expectedSourceCount }).waitFor({ state: "visible" });
    const expectedYears = [...new Set(currentDataset.questions.map(question => String(question.year)))].sort((a, b) => Number(a) - Number(b));
    const yearFilter = teacher.locator("#filter-year");
    const yearOptions = await yearFilter.locator(".multi-filter-option input").evaluateAll(inputs => inputs.map(input => input.value));
    assert.deepEqual(yearOptions, expectedYears, "Jaartalfilter moet alle examenjaren uit de actuele dataset bevatten");
    const yearMaster = yearFilter.locator(".multi-filter-all input");
    assert.equal(await yearMaster.isChecked(), true, "Alle examenjaren moeten standaard geselecteerd zijn");
    await openFilter(yearFilter);
    await yearMaster.uncheck();
    assert.equal(await teacher.locator("#visible-count").innerText(), "0 vragen zichtbaar", "Deselecteer alles moet de filterselectie leegmaken");
    for (const year of expectedYears) {
      await yearFilter.locator(`.multi-filter-option input[value="${year}"]`).check();
      const matchingQuestions = currentDataset.questions.filter(question => String(question.year) === year).length;
      assert.equal(await teacher.locator("#visible-count").innerText(), `${matchingQuestions} vragen zichtbaar`, `Het jaartalfilter moet alle vragen uit ${year} tonen`);
      await yearMaster.check();
      await yearMaster.uncheck();
    }
    await yearMaster.check();
    assert.equal(await teacher.locator("#visible-count").innerText(), `${currentDataset.questions.length} vragen zichtbaar`, "Selecteer alles moet alle vragen herstellen");
    await yearFilter.locator("summary").click();
    for (const filterId of ["level", "year", "type", "theme", "concept", "end"]) {
      const filter = teacher.locator(`#filter-${filterId}`);
      assert.ok(await filter.locator(".multi-filter-option input").count() > 0, `Filter ${filterId} moet opties uit de dataset bevatten`);
      assert.equal(await filter.locator(".multi-filter-all input").isChecked(), true, `Alle opties van ${filterId} moeten standaard geselecteerd zijn`);
    }
    if (currentDataset.searchIndexVersion === "1") {
      const searchableGroups = new Map(currentDataset.contextGroups.map(group => [group.id, group]));
      const indexedRecords = [
        ...currentDataset.contextGroups.map(group => String(group.searchText || "")),
        ...currentDataset.questions.map(question => String(question.searchText || ""))
      ];
      const findUniqueTerm = sourceText => {
        const tokens = [...new Set((String(sourceText || "").match(/[A-Za-zÀ-ÿ0-9]{5,}/g) || []).map(token => token.toLocaleLowerCase("nl")))];
        return tokens.find(token => indexedRecords.filter(record => record.includes(token)).length === 1) || tokens[0] || "";
      };
      const teacherExpectedCount = term => currentDataset.questions.filter(question => {
        const group = searchableGroups.get(question.contextGroupId);
        return String(group?.searchText || "").includes(term) || String(question.searchText || "").includes(term);
      }).length;
      const amendmentText = currentDataset.questions.find(question => question.cvSupplementText)?.cvSupplementText || "";
      const teacherSearchCases = [
        ["context", findUniqueTerm(currentDataset.contextGroups.find(group => group.contextText)?.contextText)],
        ["vraag", findUniqueTerm(currentDataset.questions.find(question => question.questionText)?.questionText)],
        ["correctievoorschrift", findUniqueTerm(currentDataset.questions.find(question => question.cvText)?.cvText || currentDataset.questions.find(question => question.answerText)?.answerText)],
        ...(amendmentText ? [["CV-aanvulling", findUniqueTerm(amendmentText)]] : [])
      ];
      for (const [kind, term] of teacherSearchCases) {
        assert.ok(term, "De docentdataset moet een zoekterm uit " + kind + " bevatten");
        const expected = teacherExpectedCount(term);
        await teacher.locator("#filter-search").fill(term);
        await teacher.waitForFunction(count => {
          const text = document.querySelector("#visible-count")?.textContent || "";
          return text === count + " vragen zichtbaar";
        }, expected);
        assert.equal(await teacher.locator("#visible-count").innerText(), expected + " vragen zichtbaar",
          "De docentzoekfunctie moet " + kind + " doorzoeken");
      }
    } else {
      console.log("Full-text teacher search assertions run in the exam publication workflow after the search index has been built.");
    }
    await teacher.locator("#filter-search").fill("");

    const themeFilter = teacher.locator("#filter-theme");
    const themeInputs = themeFilter.locator(".multi-filter-option input");
    const themeValues = await themeInputs.evaluateAll(inputs => inputs.map(input => input.value));
    assert.ok(themeValues.length > 1, "De thematest vereist meerdere beschikbare thema's");
    const selectedThemes = themeValues.slice(0, 2);
    const themeMaster = themeFilter.locator(".multi-filter-all input");
    await openFilter(themeFilter);
    await themeMaster.uncheck();
    await themeInputs.nth(0).check();
    await themeInputs.nth(1).check();
    const matchingThemeQuestions = currentDataset.questions.filter(question => selectedThemes.includes(question.classification?.theme)).length;
    assert.equal(await teacher.locator("#visible-count").innerText(), `${matchingThemeQuestions} vragen zichtbaar`, "Meerdere thema's moeten als OF-selectie werken");
    assert.equal(await themeMaster.evaluate(input => input.indeterminate), true, "De bovenste optie moet een gedeeltelijke themaselectie herkenbaar tonen");
    assert.equal(await themeFilter.locator(".multi-filter-summary").innerText(), "2 geselecteerd", "Het themafilter moet het aantal geselecteerde thema's tonen");
    await themeMaster.check();
    assert.equal(await teacher.locator("#visible-count").innerText(), `${currentDataset.questions.length} vragen zichtbaar`, "Deselecteer alles/selecteer alles moet de themaselectie kunnen herstellen");
    await themeMaster.uncheck();
    assert.equal(await teacher.locator("#visible-count").innerText(), "0 vragen zichtbaar", "Deselecteer alles moet alle thema's uitschakelen");
    await themeMaster.check();
    await themeFilter.locator("summary").click();
    assert.equal(await teacher.locator("#login-panel").isVisible(), false, "Docentlogin moet verdwijnen na aanmelding");
    const dropdowns = teacher.locator(".multi-filter-dropdown");
    await dropdowns.first().locator("summary").click();
    assert.equal(await dropdowns.first().evaluate(details => details.open), true, "Filterdropdown moet openen bij klik");
    await teacher.locator("#set-title").click();
    assert.equal(await dropdowns.first().evaluate(details => details.open), false, "Filterdropdown moet sluiten bij klik buiten het menu");
    assert.equal(await teacher.locator("#shuffle").isChecked(), false, "Willekeurige vraagvolgorde moet standaard uit staan");
    assert.equal(await teacher.locator(".set-meta").count(), 1, "Naam, instructie en Oefenset-bediening moeten één bovenste kader vormen");
    assert.equal(await teacher.locator(".set-meta .set-builder").count(), 1, "Oefenset-bediening moet binnen het kader Nieuwe oefenset staan");
    assert.equal(await teacher.locator(".set-builder-heading h2").count(), 0, "De dubbele subtitel Oefenset moet uit het bovenste kader verwijderd zijn");
    assert.ok(await teacher.locator(".set-meta").evaluate(el => el.compareDocumentPosition(document.querySelector(".multi-filter")) & Node.DOCUMENT_POSITION_FOLLOWING), "Gecombineerd oefensetkader moet boven de filters staan");
    assert.equal(await teacher.locator("#source-count").evaluate(el => el.closest(".panel") === document.querySelector("#filter-level").closest(".panel")), true, "Totaal aantal vragen, contexten en examens moet onder de filters staan");
    assert.equal(await teacher.locator(".layout > section:first-child #visible-count").count(), 1, "Aantal zichtbare vragen moet in de linkerkolom bij de vraagbank staan");
    assert.ok(await teacher.locator("#visible-count").evaluate(el => el.previousElementSibling?.textContent.includes("Vragen zijn per examencontext gegroepeerd.") && el.nextElementSibling?.classList.contains("question-selection-actions")), "Zichtbare-vragenteller moet direct bij de uitleg staan, boven de selectieknoppen");
    assert.equal(await teacher.locator(".set-builder-heading #clear-selection").count(), 1, "Wis selectie moet onder de geselecteerde-vragenteller staan");
    assert.equal(await teacher.locator(".question-selection-actions button").nth(0).innerText(), "Selecteer alles");
    assert.equal(await teacher.locator(".question-selection-actions button").nth(1).innerText(), "Deselecteer alles");
    assert.equal(await teacher.locator(".set-builder-actions").evaluate(el => getComputedStyle(el).flexDirection), "column", "Opslaan en delen moeten onder elkaar staan");
    const filteredCount = await teacher.locator("#question-groups .qrow").count();
    await teacher.locator("#select-visible").click();
    assert.equal(await teacher.locator("#selected-count").innerText(), String(filteredCount), "Selecteer alles selecteert alle zichtbare vragen");
    await teacher.locator("#deselect-visible").click();
    assert.equal(await teacher.locator("#selected-count").innerText(), "0", "Deselecteer alles wist alle zichtbare vragen");
    assert.ok(await teacher.locator("#filter-end .multi-filter-option input").count() > 0, "Eindtermfilter moet worden gevuld");
    const firstGroup = teacher.locator("#question-groups .group").first();
    const groupTitle = await firstGroup.locator(".grouphead b").innerText();
    await firstGroup.getByRole("button", { name: "Lees context" }).click();
    const reader = teacher.locator("#context-reader");
    await reader.getByRole("heading", { name: "Contextleesvenster" }).waitFor();
    await reader.locator(".reader-context-name").getByText(groupTitle, { exact: true }).waitFor();
    assert.equal(await reader.locator(".reader-label, .reader-fragment").count(), 0, "Het leesvenster mag geen tekstblokken rond de fragmentafbeeldingen tonen");
    const enlargedImages = reader.locator(".reader-images > .reader-image-link > img");
    assert.ok(await enlargedImages.count() >= 3, "Context- en vraagfragmenten moeten in het leesvenster zichtbaar zijn");
    assert.equal(await reader.locator(".reader-images").innerText(), "", "De fragmentafbeeldingen moeten zonder tekst ertussen onder elkaar staan");
    assert.equal(await reader.locator(".reader-images").evaluate(el => getComputedStyle(el).gap), "12px", "Er moet iets ruimere, vaste witruimte tussen fragmenten staan");
    const linkTitles = await reader.locator(".reader-image-link").evaluateAll(links => links.map(link => link.title));
    assert.ok(linkTitles.length >= 3 && linkTitles.every(title => title.includes("volledige grootte")), "Alle fragmenten moeten op volledige grootte open kunnen");
    const group = currentDataset.contextGroups.find(item => item.id === currentDataset.questions[0].contextGroupId);
    assert.equal(group.title, groupTitle, "Leesvenster moet de eerste zichtbare contextgroep tonen");
    const groupedQuestions = currentDataset.questions.filter(q => q.contextGroupId === group.id).sort((a,b) => Number(a.number)-Number(b.number));
    const contextFragments = group.fragments || [];
    const emittedFragments = new Set();
    const questionSequenceUrls = [];
    for (const question of groupedQuestions) {
      for (const [fragmentIndex, fragment] of contextFragments.entries()) {
        if (emittedFragments.has(fragmentIndex)) continue;
        if ((fragment.questionNumbers || []).map(Number).includes(Number(question.number))) {
          emittedFragments.add(fragmentIndex);
          questionSequenceUrls.push(fragment.imageUrl || fragment.url);
        }
      }
      questionSequenceUrls.push(...(question.questionImages || []).map(image => image.url || image.imageUrl));
    }
    const leadingContextUrls = contextFragments
      .filter((_, index) => !emittedFragments.has(index))
      .map(fragment => fragment.imageUrl || fragment.url);
    const expectedImageUrls = [...leadingContextUrls, ...questionSequenceUrls].filter(Boolean);
    const shownImageUrls = await enlargedImages.evaluateAll(images => images.map(image => image.getAttribute("src")));
    assert.deepEqual(shownImageUrls, expectedImageUrls, "Fragmenten moeten dezelfde context-vraagvolgorde volgen als de oefenmodule");
    const contextQuestionChecks = firstGroup.locator(".qrow input[type=checkbox]");
    const contextQuestionCount = await contextQuestionChecks.count();
    assert.ok(contextQuestionCount > 1, "De contextselectietest heeft meerdere vragen nodig");
    const contextToggle = firstGroup.getByRole("button", { name: "Selecteer context" });
    await contextQuestionChecks.first().check();
    assert.equal(await contextToggle.innerText(), "Selecteer context", "Een gedeeltelijke selectie mag niet als volledig geselecteerde context worden weergegeven");
    await contextToggle.click();
    assert.equal(await firstGroup.getByRole("button", { name: "Deselecteer context" }).count(), 1, "Na selectie van alle contextvragen moet de knop kunnen deselecteren");
    assert.equal(await contextQuestionChecks.evaluateAll(inputs => inputs.filter(input => input.checked).length), contextQuestionCount, "Selecteer context moet alle vragen aanvinken");
    await firstGroup.getByRole("button", { name: "Deselecteer context" }).click();
    assert.equal(await contextQuestionChecks.evaluateAll(inputs => inputs.filter(input => input.checked).length), 0, "Deselecteer context moet alle vragen in één keer uitvinken");
    for (let index = 0; index < contextQuestionCount; index++) await contextQuestionChecks.nth(index).check();
    assert.equal(await firstGroup.getByRole("button", { name: "Deselecteer context" }).count(), 1, "De knoptekst moet ook bij handmatige selectie van alle losse vragen omschakelen");
    await firstGroup.getByRole("button", { name: "Deselecteer context" }).click();
    assert.equal(await contextQuestionChecks.evaluateAll(inputs => inputs.filter(input => input.checked).length), 0, "Ook handmatig volledig geselecteerde context moet met één klik kunnen worden gewist");
    assert.equal(await teacher.locator("#selected-count").innerText(), "0", "De geselecteerde-vragenteller moet na deselecteren teruglopen naar nul");
    const widths = await teacher.evaluate(() => {
      const builder = document.querySelector(".set-builder");
      const layout = document.querySelector(".layout");
      const questionBank = document.querySelector(".layout > section:first-child");
      const reader = document.querySelector("#context-reader");
      return {
        reader: reader.getBoundingClientRect().width,
        questionBank: questionBank.getBoundingClientRect().width,
        layout: layout.getBoundingClientRect().width,
        builder: builder.getBoundingClientRect().width,
        meta: document.querySelector(".set-meta").getBoundingClientRect().width,
        builderBottom: builder.getBoundingClientRect().bottom,
        layoutTop: layout.getBoundingClientRect().top,
        columns: document.querySelectorAll(".layout > *").length,
        builderColumns: getComputedStyle(builder).gridTemplateColumns.split(" ").length
      };
    });
    assert.equal(widths.columns, 2, "Onder de Oefenset-balk moeten alleen vraagbank en contextleesvenster naast elkaar staan");
    assert.equal(widths.builderColumns, 3, "De Oefenset-balk moet teller, shuffle en verticale actieknoppen in drie kolommen verdelen");
    assert.ok(Math.abs(widths.meta - widths.layout) < 1, "Het gecombineerde oefensetkader moet even breed zijn als de volledige inhoudsrij");
    assert.ok(widths.builderBottom < widths.layoutTop, "De Oefenset-balk moet boven de vraagbank en het leesvenster staan");
    assert.ok(widths.reader > widths.questionBank * 1.4, "Het leesvenster moet de vrijgekomen middelste kolomruimte benutten");
    await teacher.setViewportSize({ width: 1024, height: 1000 });
    const tablet = await teacher.evaluate(() => ({
      reader: document.querySelector("#context-reader").getBoundingClientRect().width,
      questionBank: document.querySelector(".layout > section:first-child").getBoundingClientRect().width,
      meta: document.querySelector(".set-meta").getBoundingClientRect().width,
      layout: document.querySelector(".layout").getBoundingClientRect().width,
      viewport: innerWidth,
      document: document.documentElement.scrollWidth
    }));
    assert.ok(tablet.reader > tablet.questionBank, "Op middelgrote schermen moet het leesvenster breder blijven dan de vraagbank");
    assert.ok(Math.abs(tablet.meta - tablet.layout) < 1, "Ook op middelgrote schermen moet het gecombineerde kader de volledige inhoudsbreedte gebruiken");
    assert.ok(tablet.document <= tablet.viewport, "Middelgrote docentlayout mag geen horizontale overflow hebben");
    await teacher.setViewportSize({ width: 390, height: 844 });
    const mobileTeacher = await teacher.evaluate(() => ({
      viewport: innerWidth,
      document: document.documentElement.scrollWidth,
      builderColumns: getComputedStyle(document.querySelector(".set-builder")).gridTemplateColumns.split(" ").length,
      layoutColumns: getComputedStyle(document.querySelector(".layout")).gridTemplateColumns.split(" ").length
    }));
    assert.equal(mobileTeacher.builderColumns, 1, "Op mobiel moet de Oefenset-bediening onder elkaar staan");
    assert.equal(mobileTeacher.layoutColumns, 1, "Op mobiel moeten vraagbank en contextleesvenster onder elkaar staan");
    assert.ok(mobileTeacher.document <= mobileTeacher.viewport, "Mobiele docentlayout mag geen horizontale overflow hebben");
    await teacher.locator("#tab-my-sets").click();
    assert.equal(await teacher.locator("#my-sets-panel").isVisible(), true, "Mijn oefensets moet ook op mobiel toegankelijk zijn");
    await teacher.locator("#tab-new-set").click();
    await teacher.locator("#filter-theme summary").click();
    const mobileFilterMenu = await teacher.locator("#filter-theme .multi-filter-menu").boundingBox();
    assert.ok(mobileFilterMenu && mobileFilterMenu.x >= 0 && mobileFilterMenu.x + mobileFilterMenu.width <= mobileTeacher.viewport, "Mobiele filterdropdown moet binnen het scherm blijven");
    await teacher.locator("#filter-theme summary").click();
    await teacher.setViewportSize({ width: 1440, height: 1000 });
    const typeFilter = teacher.locator("#filter-type");
    await openFilter(typeFilter);
    await typeFilter.locator(".multi-filter-all input").uncheck();
    await typeFilter.locator('.multi-filter-option input[value="meerkeuze"]').check();
    await teacher.locator("#question-groups .qrow input").first().check();
    await teacher.locator("#set-title").fill("Oefenen: testconcept");
    await teacher.locator("#set-instructions").fill("Oefen en bekijk na iedere vraag de feedback.");
    await teacher.locator("#save-draft").click();
    await teacher.locator("#my-sets-status").getByText("Concept opgeslagen.").waitFor();
    assert.equal(await teacher.locator("#my-sets-panel").isVisible(), true, "Na concept opslaan moet Mijn oefensets worden getoond");
    assert.equal(await teacher.locator("#tab-my-sets").getAttribute("aria-selected"), "true", "Opslaan moet terugkeren naar Mijn oefensets");
    const savedRow = teacher.locator("#my-sets .practice-set-row").first();
    assert.equal(await savedRow.locator(".practice-set-title").innerText(), "Oefenen: testconcept", "De opgeslagen oefenset moet direct in Mijn oefensets verschijnen");
    assert.equal(await savedRow.locator(".practice-set-status").innerText(), "Concept", "De lijst moet de status van de oefenset tonen");
    assert.equal(await savedRow.locator(".practice-set-count").innerText(), "1 vragen", "De lijst moet het aantal vragen tonen");
    assert.equal(await savedRow.locator(".practice-set-actions button").innerText(), "Concept bewerken", "De lijst moet de conceptbewerking aanbieden");
    const savedRowLayout = await savedRow.evaluate(el => {
      const selectors = [".practice-set-title", ".practice-set-status", ".practice-set-count", ".practice-set-actions"];
      return {
        columns: getComputedStyle(el).gridTemplateColumns.split(" ").length,
        boxes: selectors.map(selector => { const r = el.querySelector(selector).getBoundingClientRect(); return {left:r.left,right:r.right}; })
      };
    });
    assert.equal(savedRowLayout.columns, 4, "De desktoplijst moet vier kolommen naast elkaar gebruiken");
    assert.ok(savedRowLayout.boxes.every((box,index,boxes) => index===0 || box.left > boxes[index-1].left), "Naam, status, aantal vragen en bewerkknop moeten in die volgorde naast elkaar staan");
    await teacher.setViewportSize({ width: 390, height: 844 });
    await teacher.locator("#tab-my-sets").click();
    const mobileSetRow = teacher.locator("#my-sets .practice-set-row").first();
    assert.equal(await mobileSetRow.isVisible(), true, "De opgeslagen oefenset moet ook op mobiel zichtbaar zijn");
    const mobileRowLayout = await mobileSetRow.evaluate(el => {
      const title=el.querySelector(".practice-set-title").getBoundingClientRect();
      const actions=el.querySelector(".practice-set-actions").getBoundingClientRect();
      const state=el.querySelector(".practice-set-status").getBoundingClientRect();
      const count=el.querySelector(".practice-set-count").getBoundingClientRect();
      return { title, actions, state, count };
    });
    assert.ok(mobileRowLayout.title.x < mobileRowLayout.actions.x, "Mobiele lijst moet de bewerkknop naast de naam houden");
    assert.ok(mobileRowLayout.state.x < mobileRowLayout.count.x, "Mobiele lijst moet status en aantal vragen naast elkaar houden");
    await teacher.setViewportSize({ width: 1440, height: 1000 });
    const storedItems = await teacher.evaluate(() => window.__practiceCreateArgs.p_items);
    assert.equal(storedItems.length, 1, "De oefenset moet de geselecteerde vraag bevatten");
    assert.ok(storedItems[0].question_id, "Een oefensetitem moet een stabiel vraag-ID bevatten");
    assert.equal(Object.hasOwn(storedItems[0], "question"), false, "Een oefenset mag geen vraagkopie opslaan");
    assert.equal(Object.hasOwn(storedItems[0], "feedback"), false, "Een oefenset mag geen feedbackkopie opslaan");
    await teacher.locator("#my-sets").getByRole("button", { name: "Concept bewerken" }).click();
    await teacher.locator("#new-set-panel").waitFor({ state: "visible" });
    assert.equal(await teacher.locator("#new-set-panel").isVisible(), true, "Concept bewerken moet automatisch het tabblad Nieuwe oefenset openen");
    assert.equal(await teacher.locator("#tab-new-set").getAttribute("aria-selected"), "true", "Na Concept bewerken moet Nieuwe oefenset actief zijn");
    assert.equal(await teacher.locator("#tab-new-set").innerText(), "Oefenset bewerken", "Bij het bewerken van een opgeslagen concept moet de tweede tab Oefenset bewerken heten");
    await teacher.locator("#set-title").fill("Oefenset bijgewerkt");
    await teacher.locator("#autosave-status").getByText(/Concept automatisch opgeslagen om/).waitFor();
    assert.equal((await teacher.evaluate(() => window.__practiceUpdateArgs)).p_title, "Oefenset bijgewerkt", "Een bestaand concept moet automatisch op de server worden bijgewerkt");
    await teacher.locator("#save-draft").click();
    await teacher.locator("#my-sets-status").getByText("Concept opgeslagen.").waitFor();
    assert.equal(await teacher.locator("#tab-new-set").innerText(), "Oefenset maken", "Na het opslaan van de bewerkte set moet de tweede tab weer Oefenset maken heten");
    const updateCall = await teacher.evaluate(() => window.__practiceUpdateArgs);
    assert.equal(updateCall.p_title, "Oefenset bijgewerkt", "Concepttitel moet via de update-RPC worden opgeslagen");
    assert.equal(updateCall.p_items.length, 1, "De bijgewerkte vraagselectie moet via de update-RPC worden opgeslagen");
    assert.match(await teacher.locator("#my-sets").innerText(), /Oefenset bijgewerkt/, "Bijgewerkt concept moet opnieuw in Mijn oefensets verschijnen");
    await teacher.setViewportSize({ width: 1440, height: 1000 });
    await teacher.locator("#tab-new-set").click();
    assert.equal(await teacher.locator("#tab-new-set").innerText(), "Oefenset maken", "Bij het samenstellen van een nieuwe set moet de tweede tab Oefenset maken heten");
    await openFilter(typeFilter);
    await typeFilter.locator(".multi-filter-all input").check();
    await teacher.locator("#question-groups .qrow input").first().check();
    await teacher.locator("#allowTeacherQuestions").check();
    await teacher.locator("#set-title").fill("Oefenset voor leerlingen");
    await teacher.locator("#autosave-status").getByText(/Concept automatisch opgeslagen om/).waitFor();
    assert.equal((await teacher.evaluate(() => window.__practiceCreateArgs)).p_title, "Oefenset voor leerlingen", "Een nieuwe set moet na naam en eerste vraag automatisch als concept op de server worden opgeslagen");
    await teacher.locator("#publish-set").evaluate(button => button.click());
    await teacher.getByText("Oefenset is deelbaar.").waitFor();
    assert.equal(await teacher.locator(".code-display").innerText(), "ABCDEF1234567890ABCD");
    assert.equal((await teacher.evaluate(() => window.__practiceCreateArgs)).p_settings.allow_teacher_questions, true, "De docentinstelling moet bij opslaan en publiceren in de oefenset worden bewaard");
    assert.match(await teacher.locator("#share-result").innerText(), /Open oefenset als leerling/);
    assert.ok((await teacher.locator("#share-result a").getAttribute("href")).includes("/examenoefenen.html?oefenen="), "Publiceren moet de leerlinglink direct naar de normale oefenmodule laten wijzen");
    await teacher.locator("#tab-my-sets").click();
    const publishedRow = teacher.locator("#my-sets .practice-set-row").filter({ hasText: "Oefenset voor leerlingen" }).first();
    assert.equal(await publishedRow.locator(".practice-set-status").innerText(), "Gedeeld · code ABCDEF1234567890ABCD", "De gedeelde set moet zichtbaar blijven met zijn deelcode");
    assert.equal(await publishedRow.locator(".practice-set-actions a").filter({ hasText: "Rapportage" }).count(), 1, "Elke gepubliceerde set moet een rapportageknop hebben");
    assert.match(await publishedRow.locator(".practice-set-actions a").filter({ hasText: "Rapportage" }).getAttribute("href"), /oefenset-rapportage\.html\?id=/, "Rapportageknop moet naar de aparte rapportagepagina verwijzen");
    assert.equal(await publishedRow.locator(".practice-set-actions button").innerText(), "Oefenset bewerken", "De rapportageknop mag de bestaande bewerkactie niet vervangen");
    await publishedRow.getByRole("button", { name: "Oefenset bewerken" }).click();
    assert.equal(await teacher.locator("#tab-new-set").innerText(), "Oefenset bewerken", "Een gepubliceerde set moet als bestaande set in de bewerkmodus openen");
    assert.equal(await teacher.locator("#save-draft").innerText(), "Wijzigingen opslaan", "Gepubliceerde sets krijgen een expliciete wijzigingsknop");
    assert.equal(await teacher.locator("#allowTeacherQuestions").isChecked(), true, "Bij bewerken moet de ingestelde vraagfunctie worden teruggezet");
    assert.equal(await teacher.locator("#publish-set").isVisible(), false, "Een al gedeelde set mag niet opnieuw worden gepubliceerd");
    await teacher.locator("#set-title").fill("Gedeelde oefenset aangepast");
    await teacher.locator("#autosave-status").getByText(/Herstelkopie lokaal bijgewerkt/).waitFor();
    assert.notEqual((await teacher.evaluate(() => window.__practiceUpdateArgs)).p_title, "Gedeelde oefenset aangepast", "Een gepubliceerde set mag tijdens automatisch opslaan niet tussentijds live worden bijgewerkt");
    await teacher.locator("#save-draft").click();
    await teacher.locator("#my-sets-status").getByText("Oefenset bijgewerkt. De bestaande leerlinglink blijft geldig.").waitFor();
    const editedPublishedRow = teacher.locator("#my-sets .practice-set-row").filter({ hasText: "Gedeelde oefenset aangepast" }).first();
    assert.equal(await editedPublishedRow.locator(".practice-set-status").innerText(), "Gedeeld · code ABCDEF1234567890ABCD", "Bijwerken moet status en bestaande deelcode behouden");
    assert.ok((await editedPublishedRow.locator(".practice-set-actions a").filter({ hasText: "Open leerlinglink" }).getAttribute("href")).includes("/examenoefenen.html?oefenen=ABCDEF1234567890ABCD"), "De bestaande leerlinglink moet na bewerken direct naar dezelfde set in de normale oefenmodule blijven wijzen");
    assert.equal(await editedPublishedRow.locator(".practice-set-actions a").filter({ hasText: "Rapportage" }).count(), 1, "Rapportageknop moet na bewerken beschikbaar blijven");
    assert.equal((await teacher.evaluate(() => window.__practiceUpdateArgs)).p_title, "Gedeelde oefenset aangepast", "Een gedeelde set moet via de beveiligde update-RPC worden bijgewerkt");
    const reportPage = await teacherContext.newPage();
    reportPage.on("pageerror", e => errors.push("report: " + e.message));
    await installMock(reportPage);
    await reportPage.goto("http://127.0.0.1:8000/oefenset-rapportage.html?id=b9c50d3d-116f-4cec-9f62-89bb4ebc82a3", { waitUntil: "networkidle" });
    await reportPage.locator("#report-content").waitFor({ state: "visible" });
    assert.equal(await reportPage.locator("#report-set-title").innerText(), "Oefenen: tekenbeten");
    assert.equal(await reportPage.locator("#report-participants").innerText(), "1");
    assert.match(await reportPage.locator("#report-participant-rows").innerText(), /ABCDEF1234/);
    assert.ok(await reportPage.locator("#report-participant-rows .report-conversation-link").count() > 0, "De rapportagetabel moet per gesprek een klikbaar vraagicoon tonen");
    assert.ok(await reportPage.locator("#report-learner-details .report-conversation-link").count() > 0, "Ook in de leerlingdetails moet een gesprek rechtstreeks open kunnen");
    assert.match(await reportPage.locator("#report-participant-rows").innerText(), /2 \/ 2/, "De rapportage moet zelfstandige punten apart van het totaal tonen");
    assert.match(await reportPage.locator("#report-content").innerText(), /Punten totaal/);
    assert.match(await reportPage.locator("#report-content").innerText(), /Zelfstandig/);
    await reportPage.locator("#report-learner-details details").first().locator("summary").click();
    assert.match(await reportPage.locator("#report-learner-details").innerText(), /AI na eerste poging/);
    assert.match(await reportPage.locator("#report-learner-details").innerText(), /AI-gebruik per vraag/);
    assert.doesNotMatch(await reportPage.locator("#report-content").innerText(), /docent@example\.test|learners\.bioscope\.invalid/, "Rapportage mag geen e-mailadressen tonen");
    const conversationHref = await reportPage.locator("#report-participant-rows .report-conversation-link").first().getAttribute("href");
    const teacherThreadPage = await teacherContext.newPage();
    teacherThreadPage.on("pageerror", e => errors.push("teacher-thread: " + e.message));
    await installMock(teacherThreadPage);
    await teacherThreadPage.goto(new URL(conversationHref, "http://127.0.0.1:8000").href, { waitUntil: "domcontentloaded" });
    await teacherThreadPage.waitForFunction(() => { const content = document.querySelector("#thread-content"); const error = document.querySelector("#thread-error"); return Boolean((content && !content.hidden) || (error && !error.hidden)); });
    if (await teacherThreadPage.locator("#thread-error").isVisible()) throw new Error("Docentgesprek kon niet worden geladen: " + await teacherThreadPage.locator("#thread-error-message").innerText());
    assert.equal(await teacherThreadPage.locator("#thread-cv-section").isVisible(), true, "Docent moet het correctievoorschrift bij het gesprek kunnen bekijken");
    assert.equal(await teacherThreadPage.locator("#thread-learner-answer-section").isVisible(), true, "Docent moet het opgeslagen leerlingantwoord kunnen bekijken");
    assert.equal(await teacherThreadPage.locator("#thread-compose-label").innerText(), "Typ hier je reactie aan de leerling:");
    await teacherThreadPage.locator("#thread-message").fill("Kijk nog eens naar de gegevens in de context.");
    await teacherThreadPage.locator("#thread-send").click();
    await teacherThreadPage.locator("#thread-send-status").getByText("Bericht verzonden.").waitFor();
    assert.equal(await teacherThreadPage.evaluate(() => window.__notificationInvoke), undefined, "Een docentantwoord mag geen e-mailnotificatie naar de docent zelf aanvragen");
    const reportMetrics = await reportPage.evaluate(() => ({ viewport: innerWidth, document: document.documentElement.scrollWidth }));
    assert.ok(reportMetrics.document <= reportMetrics.viewport, "De rapportage mag geen horizontale overflow veroorzaken");
    await teacher.screenshot({ path: "artifacts/practice-set-teacher-desktop.png" });

    // If canonical exam data no longer contains a stored question ID, refuse to
    // start a partial set or create a misleading participation record.
    const missingContext = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    await missingContext.addInitScript(() => {
      localStorage.setItem("mockRole", "learner");
      localStorage.setItem("mockMissingQuestion", "1");
    });
    const missingStudent = await missingContext.newPage();
    missingStudent.on("pageerror", e => errors.push("missing-question: " + e.message));
    await installMock(missingStudent);
    await missingStudent.goto("http://127.0.0.1:8000/gedeelde-oefenset.html?oefenen=ABCDEF1234567890ABCD", { waitUntil: "networkidle" });
    await missingStudent.locator("#practiceSetGate").waitFor({ state: "visible" });
    assert.match(await missingStudent.locator("#practiceSetGateMessage").innerText(), /niet meer in de actuele examendatabase/);
    assert.equal(await missingStudent.evaluate(() => window.__practiceSetStarted), undefined,
      "An incomplete set must not create learner participation.");
    await missingContext.close();

    assert.deepEqual(errors, [], "JavaScript-fouten: " + errors.join(" | "));
    console.log(JSON.stringify({ result: "PASS", checks: ["student feedback", "anonymous access", "manual code entry", "learner navigation", "teacher filters", "draft save", "publish and share"], desktop, mobile, pageErrors: errors }, null, 2));
    await studentContext.close();
    await teacherContext.close();
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });

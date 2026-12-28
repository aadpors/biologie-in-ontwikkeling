const STORAGE_KEY = "bioscope-practice-conversation-preview-v2";
const SET_ID = "c2f6d5aa-1b7a-4f82-9a2c-7f6d31f4e805";
const ACCESS_CODE = "D4B7A19F2C6E8D0A5B31";
const DEMO_QUESTION_IDS = [
  "havo-2021-t1-q01",
  "havo-2021-t1-q02",
  "havo-2021-t1-q03",
  "havo-2021-t1-q04",
  "havo-2021-t1-q05",
  "havo-2021-t1-q06",
  "havo-2021-t1-q07",
  "havo-2021-t1-q08",
  "havo-2021-t1-q09",
  "havo-2021-t1-q10",
  "havo-2021-t1-q11",
  "havo-2021-t1-q12"
];

const SAMPLE_LEARNER_ANSWERS = {
  "havo-2021-t1-q03": { answer: { choice: "B" }, self_score: 0, answered: true },
  "havo-2021-t1-q10": { answer: { choice: "D" }, self_score: 0, answered: true }
};

function readState() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    if (saved && Array.isArray(saved.sets) && saved.threads && typeof saved.threads === "object") return saved;
  } catch {}
  return {
    sets: [{
      id: SET_ID,
      title: "HAVO 2021 tijdvak 1 · twee contextgroepen",
      instructions: "Deze testset bevat twee volledige contextgroepen: Pas op voor tekenbeten! (vragen 1–7) en Groenten telen op Mars (vragen 8–12). Stel bij vraag 3 en vraag 10 afzonderlijk een vraag aan de docent.",
      settings: { shuffle: false, allow_teacher_questions: true },
      status: "published",
      access_code: ACCESS_CODE,
      items: DEMO_QUESTION_IDS.map((question_id, index) => ({ question_id, position: index + 1 })),
      created_at: "2026-12-25T10:00:00.000Z"
    }],
    threads: {},
    progress: [],
    firstAttempts: []
  };
}
let state = readState();

function saveState() {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }
  catch (error) { console.warn("BioScope-previewopslag is niet beschikbaar:", error); }
}
function currentRole() {
  return sessionStorage.getItem("bioscope-preview-role") === "teacher" ? "teacher" : "learner";
}
function currentUser(role) {
  return role === "teacher"
    ? { id: "preview-teacher", email: "docent@example.test", app_metadata: { role: "teacher" } }
    : { id: "preview-learner", email: "PREVIEW1234@learners.bioscope.invalid", app_metadata: { bioscope_account_type: "learner" } };
}
function findSet(id) { return state.sets.find(item => item.id === id); }
function setItems(item) {
  return (item?.items || []).map((row, index) => ({ question_id: row.question_id, position: row.position || index + 1 }));
}
function asConversations(practiceSetId = SET_ID) {
  return Object.values(state.threads || {})
    .filter(thread => thread.practice_set_id === practiceSetId && thread.conversation_id)
    .map(thread => ({
      conversation_id: thread.conversation_id,
      learner_id: "preview-learner",
      learner_code: "PREVIEW1234",
      question_id: thread.question_id,
      message_count: thread.messages.length,
      unread_for_teacher_count: thread.unread_for_teacher_count || 0,
      unread_for_learner_count: thread.unread_for_learner_count || 0,
      last_sender_role: thread.messages.at(-1)?.sender_role || null,
      last_message_at: thread.last_message_at
    }))
    .sort((a, b) => a.question_id.localeCompare(b.question_id));
}
function findThreadByConversation(conversationId) {
  return Object.values(state.threads || {}).find(thread => thread.conversation_id === conversationId) || null;
}
function makeThread(practiceSetId, questionId) {
  return {
    practice_set_id: practiceSetId,
    question_id: questionId,
    conversation_id: null,
    messages: [],
    unread_for_teacher_count: 0,
    unread_for_learner_count: 0,
    last_message_at: null
  };
}

export function createClient() {
  const role = currentRole();
  const user = currentUser(role);
  const auth = {
    onAuthStateChange: () => ({ data: { subscription: { unsubscribe() {} } } }),
    getSession: async () => ({ data: { session: { user, access_token: "local-preview-token" } }, error: null }),
    getUser: async () => ({ data: { user }, error: null }),
    signInAnonymously: async () => ({ data: { session: { user, access_token: "local-preview-token" } }, error: null }),
    signInWithOtp: async () => ({ data: null, error: { message: "E-mailaanmelding wordt niet gebruikt in de lokale preview." } }),
    setSession: async () => ({ data: { session: { user } }, error: null }),
    signOut: async () => ({ error: null })
  };

  return {
    auth,
    functions: {
      invoke: async () => ({ data: { preview: true }, error: { message: "Lokale preview: er wordt geen e-mail verstuurd." } })
    },
    channel(topic) {
      let handler = null;
      let active = false;
      const parts = String(topic || "").split(":");
      const channelKind = parts[0];
      const learnerId = channelKind === "teacher-practice-set-learner" ? parts[1] : null;
      const practiceSetId = parts.at(-1);
      const seenMessageIds = new Set();
      function relevantThreads() {
        state = readState();
        return Object.values(state.threads || {}).filter(thread =>
          thread.practice_set_id === practiceSetId
          && (channelKind === "teacher-practice-set-owner"
            || (channelKind === "teacher-practice-set-learner" && learnerId === "preview-learner"))
        );
      }
      const onStorage = event => {
        if (!active || event.key !== STORAGE_KEY) return;
        for (const thread of relevantThreads()) {
          for (const message of thread.messages || []) {
            if (seenMessageIds.has(message.id)) continue;
            seenMessageIds.add(message.id);
            handler?.({ payload: {
              practice_set_id: thread.practice_set_id,
              conversation_id: thread.conversation_id,
              message_id: message.id,
              question_id: thread.question_id,
              sender_role: message.sender_role
            } });
          }
        }
      };
      const channelApi = {
        on(type, filter, callback) {
          if (type === "broadcast" && filter?.event === "message_created") handler = callback;
          return channelApi;
        },
        subscribe(callback) {
          active = true;
          for (const thread of relevantThreads()) {
            for (const message of thread.messages || []) seenMessageIds.add(message.id);
          }
          window.addEventListener("storage", onStorage);
          queueMicrotask(() => callback?.("SUBSCRIBED"));
          return channelApi;
        },
        unsubscribe() {
          active = false;
          window.removeEventListener("storage", onStorage);
          return Promise.resolve("ok");
        }
      };
      return channelApi;
    },
    removeChannel(channel) { return channel?.unsubscribe?.() || Promise.resolve("ok"); },
    realtime: { setAuth: async () => {} },
    rpc: async (name, args = {}) => {
      state = readState();
      if (name === "get_public_teacher_practice_set") {
        const item = state.sets.find(entry => entry.access_code === args.p_access_code);
        if (!item) return { data: null, error: { message: "Deze oefenset bestaat niet in de demo." } };
        return { data: { id: item.id, title: item.title, instructions: item.instructions, settings: item.settings, items: setItems(item) }, error: null };
      }
      if (name === "start_teacher_practice_set") return { data: { started: true }, error: null };
      if (name === "get_my_teacher_practice_set_progress") {
        return { data: state.progress.filter(item => item.practice_set_id === args.p_practice_set_id), error: null };
      }
      if (name === "record_teacher_practice_set_progress") {
        state.progress = state.progress.filter(item => !(item.question_id === args.p_question_id && item.practice_set_id === args.p_practice_set_id));
        state.progress.push({
          practice_set_id: args.p_practice_set_id,
          question_id: args.p_question_id,
          answer: args.p_answer,
          self_score: args.p_self_score,
          answer_model_revealed: args.p_answer_model_revealed,
          answered: args.p_answered
        });
        saveState();
        return { data: true, error: null };
      }
      if (name === "record_teacher_practice_set_first_attempt") {
        state.firstAttempts.push(args);
        saveState();
        return { data: true, error: null };
      }
      if (name === "get_my_teacher_practice_set_conversations") {
        window.__bioscopeConversationSyncStarted = Number(window.__bioscopeConversationSyncStarted || 0) + 1;
        try {
          if (window.__bioscopeDelayConversationSync === true) {
            await new Promise(resolve => setTimeout(resolve, 2000));
          }
          return { data: asConversations(args.p_practice_set_id).map(item => ({ ...item })), error: null };
        } finally {
          window.__bioscopeConversationSyncCompleted = Number(window.__bioscopeConversationSyncCompleted || 0) + 1;
        }
      }
      if (name === "get_teacher_practice_set_thread") {
        const item = findSet(args.p_practice_set_id);
        if (!item) return { data: null, error: { message: "Oefenset niet gevonden in de lokale preview." } };

        let thread = args.p_conversation_id ? findThreadByConversation(args.p_conversation_id) : null;
        if (args.p_conversation_id && (!thread || thread.practice_set_id !== item.id)) {
          return { data: null, error: { message: "Gesprek niet gevonden in de lokale preview." } };
        }
        const questionId = thread?.question_id || String(args.p_question_id || "");
        if (!questionId || !item.items.some(row => row.question_id === questionId)) {
          return { data: null, error: { message: "Deze vraag hoort niet bij de oefenset in de lokale preview." } };
        }
        if (!thread) thread = state.threads[questionId] || makeThread(item.id, questionId);
        if (thread.practice_set_id !== item.id || thread.question_id !== questionId) {
          return { data: null, error: { message: "Het gesprek hoort niet bij deze oefenset of examenvraag." } };
        }
        if (state.threads[questionId]) {
          if (role === "teacher") thread.unread_for_teacher_count = 0;
          else thread.unread_for_learner_count = 0;
          saveState();
        }
        const progress = state.progress.find(row => row.practice_set_id === item.id && row.question_id === questionId);
        const learnerAnswer = progress
          ? { answer: progress.answer, self_score: progress.self_score, answered: Boolean(progress.answered) }
          : (SAMPLE_LEARNER_ANSWERS[questionId] || null);

        return { data: {
          set: { id: item.id, title: item.title, instructions: item.instructions, settings: item.settings },
          conversation_id: thread.conversation_id,
          question_id: questionId,
          learner_code: role === "teacher" ? "PREVIEW1234" : null,
          learner_answer: role === "teacher" ? learnerAnswer : null,
          can_send: Boolean(item.settings?.allow_teacher_questions || thread.conversation_id),
          messages: thread.messages.map(message => ({ ...message, is_mine: message.sender_role === role }))
        }, error: null };
      }
      if (name === "send_teacher_practice_set_message") {
        const body = String(args.p_body || "").trim();
        if (!body) return { data: null, error: { message: "Een leeg bericht kan niet worden verstuurd." } };
        const item = findSet(args.p_practice_set_id);
        const questionId = String(args.p_question_id || "");
        if (!item || !item.items.some(row => row.question_id === questionId)) {
          return { data: null, error: { message: "De examenvraag hoort niet bij deze oefenset." } };
        }
        let thread = state.threads[questionId] || null;
        if (args.p_conversation_id && (!thread || thread.conversation_id !== args.p_conversation_id)) {
          return { data: null, error: { message: "De gesprekskoppeling komt niet overeen met deze examenvraag." } };
        }
        if (!thread) thread = state.threads[questionId] = makeThread(item.id, questionId);
        if (thread.practice_set_id !== item.id) {
          return { data: null, error: { message: "Het gesprek hoort niet bij deze oefenset." } };
        }
        if (!thread.conversation_id) thread.conversation_id = crypto.randomUUID();

        const message = {
          id: "preview-message-" + crypto.randomUUID(),
          sender_role: role,
          body,
          created_at: new Date().toISOString(),
          is_mine: true
        };
        thread.messages.push(message);
        thread.last_message_at = message.created_at;
        if (role === "learner") thread.unread_for_teacher_count = (thread.unread_for_teacher_count || 0) + 1;
        else thread.unread_for_learner_count = (thread.unread_for_learner_count || 0) + 1;
        saveState();
        return { data: { conversation_id: thread.conversation_id, message_id: message.id, sender_role: role }, error: null };
      }
      if (name === "get_teacher_practice_set_conversation_report") {
        return { data: asConversations(args.p_practice_set_id), error: null };
      }
      if (name === "get_teacher_practice_set_report") {
        const item = findSet(args.p_practice_set_id);
        if (!item) return { data: null, error: { message: "Oefenset niet gevonden in de lokale preview." } };
        const progress = state.progress.filter(row => row.practice_set_id === item.id);
        const firstAttempts = state.firstAttempts.filter(row => row.p_practice_set_id === item.id);
        const conversations = asConversations(item.id);
        const lastMessageAt = conversations.map(row => row.last_message_at).filter(Boolean).sort().at(-1);
        return { data: {
          set: { id: item.id, title: item.title, instructions: item.instructions, question_count: item.items.length },
          participants: [{
            learner_code: "PREVIEW1234",
            started_at: "2026-12-25T10:00:00.000Z",
            last_active_at: lastMessageAt || "2026-12-25T10:00:00.000Z",
            answered_count: progress.filter(row => row.answered).length,
            scored_count: firstAttempts.length,
            ai_used_question_count: 0,
            ai_response_count: 0,
            earned_points: firstAttempts.reduce((sum, row) => sum + Number(row.p_earned_points || 0), 0),
            possible_points: firstAttempts.reduce((sum, row) => sum + Number(row.p_max_points || 0), 0),
            independent_earned_points: firstAttempts.reduce((sum, row) => sum + Number(row.p_earned_points || 0), 0),
            independent_possible_points: firstAttempts.reduce((sum, row) => sum + Number(row.p_max_points || 0), 0),
            first_attempts: firstAttempts.map(entry => ({
              question_id: entry.p_question_id,
              answer: entry.p_answer,
              earned_points: entry.p_earned_points,
              max_points: entry.p_max_points,
              attempted_at: entry.p_attempted_at,
              ai_used: false,
              ai_used_before_attempt: false
            })),
            ai_uses: []
          }]
        }, error: null };
      }
      if (name === "get_bioscope_learner_stats") {
        return { data: [{ total_attempts: 0, total_points: 0, possible_points: 0, completed_questions: 0, ai_helped_questions: 0 }], error: null };
      }
      if (name === "create_teacher_practice_set") {
        const id = crypto.randomUUID();
        state.sets.push({ id, title: args.p_title, instructions: args.p_instructions, settings: args.p_settings, status: "draft", access_code: null, items: args.p_items || [] });
        saveState();
        return { data: { id, status: "draft" }, error: null };
      }
      if (name === "update_teacher_practice_set") {
        const item = findSet(args.p_practice_set_id);
        if (!item) return { data: null, error: { message: "Oefenset niet gevonden." } };
        item.title = args.p_title;
        item.instructions = args.p_instructions;
        item.settings = args.p_settings;
        item.items = args.p_items || [];
        saveState();
        return { data: { id: item.id, status: item.status, question_count: item.items.length }, error: null };
      }
      if (name === "publish_teacher_practice_set") {
        const item = findSet(args.p_practice_set_id);
        if (!item) return { data: null, error: { message: "Oefenset niet gevonden." } };
        item.status = "published";
        item.access_code = ACCESS_CODE;
        saveState();
        return { data: { id: item.id, access_code: item.access_code, status: "published" }, error: null };
      }
      return { data: null, error: { message: "Niet ondersteunde preview-aanroep: " + name } };
    },
    from(table) {
      state = readState();
      let practiceSetId = null;
      let userId = null;
      const query = {
        select() { return query; },
        order() { return query; },
        limit() { return query; },
        eq(column, value) {
          if (column === "practice_set_id") practiceSetId = value;
          if (column === "user_id") userId = value;
          return query;
        },
        maybeSingle: async () => ({
          data: table === "bioscope_learner_profiles" && role === "learner" ? { user_id: user.id } : null,
          error: null
        }),
        single: async () => {
          const values = await resolve();
          return { data: values[0] || null, error: null };
        },
        insert: async payload => {
          if (table === "bioscope_learner_first_attempts") state.firstAttempts.push(payload);
          saveState();
          return { data: null, error: null };
        },
        then(resolve, reject) { return resolveQuery().then(resolve, reject); }
      };
      async function resolve() {
        if (table === "teacher_practice_sets") return state.sets.map(item => ({
          id: item.id,
          title: item.title,
          instructions: item.instructions,
          settings: item.settings,
          status: item.status,
          access_code: item.access_code,
          teacher_practice_set_items: setItems(item)
        }));
        if (table === "teacher_practice_set_items") return setItems(findSet(practiceSetId));
        if (table === "bioscope_learner_profiles") {
          return role === "learner" && (!userId || userId === user.id) ? [{ user_id: user.id }] : [];
        }
        return [];
      }
      async function resolveQuery() { return { data: await resolve(), error: null }; }
      return query;
    }
  };
}

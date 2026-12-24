const STORAGE_KEY = "bioscope-practice-conversation-preview-v1";
const SET_ID = "b9c50d3d-116f-4cec-9f62-89bb4ebc82a3";
const ACCESS_CODE = "ABCDEF1234567890ABCD";
const QUESTION_ID = "havo-2023-t1-q23";

function readState() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    if (saved && Array.isArray(saved.sets) && saved.thread) return saved;
  } catch {}
  return {
    sets: [{
      id: SET_ID,
      title: "Oefenset: tekenbeten",
      instructions: "Oefen met de examenvraag en stel je docent een vraag wanneer iets onduidelijk is.",
      settings: { shuffle: false, allow_teacher_questions: true },
      status: "published",
      access_code: ACCESS_CODE,
      items: [{ question_id: QUESTION_ID, position: 1 }],
      created_at: "2026-12-24T10:00:00.000Z"
    }],
    thread: {
      conversation_id: null,
      question_id: QUESTION_ID,
      messages: [],
      unread_for_teacher_count: 0,
      unread_for_learner_count: 0,
      last_message_at: null
    },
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
  return localStorage.getItem("bioscope-preview-role") === "teacher" ? "teacher" : "learner";
}
function currentUser(role) {
  return role === "teacher"
    ? { id: "preview-teacher", email: "docent@example.test", app_metadata: { role: "teacher" } }
    : { id: "preview-learner", email: "PREVIEW1234@learners.bioscope.invalid", app_metadata: { bioscope_account_type: "learner" } };
}
function findSet(id) { return state.sets.find(item => item.id === id); }
function setItems(item) { return (item?.items || []).map(row => ({ question_id: row.question_id, position: row.position || 1 })); }
function asConversation() {
  if (!state.thread.conversation_id) return [];
  return [{
    conversation_id: state.thread.conversation_id,
    learner_id: "preview-learner",
    learner_code: "PREVIEW1234",
    question_id: state.thread.question_id || QUESTION_ID,
    message_count: state.thread.messages.length,
    unread_for_teacher_count: state.thread.unread_for_teacher_count || 0,
    unread_for_learner_count: state.thread.unread_for_learner_count || 0,
    last_sender_role: state.thread.messages.at(-1)?.sender_role || null,
    last_message_at: state.thread.last_message_at
  }];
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
    rpc: async (name, args = {}) => {
      if (name === "get_public_teacher_practice_set") {
        const item = state.sets.find(entry => entry.access_code === args.p_access_code);
        if (!item) return { data: null, error: { message: "Deze oefenset bestaat niet in de demo." } };
        return { data: { id: item.id, title: item.title, instructions: item.instructions, settings: item.settings, items: setItems(item) }, error: null };
      }
      if (name === "start_teacher_practice_set") return { data: { started: true }, error: null };
      if (name === "get_my_teacher_practice_set_progress") return { data: state.progress.filter(item => item.practice_set_id === args.p_practice_set_id), error: null };
      if (name === "record_teacher_practice_set_progress") {
        state.progress = state.progress.filter(item => !(item.question_id === args.p_question_id && item.practice_set_id === args.p_practice_set_id));
        state.progress.push({ practice_set_id: args.p_practice_set_id, question_id: args.p_question_id, answer: args.p_answer, self_score: args.p_self_score, answer_model_revealed: args.p_answer_model_revealed });
        saveState();
        return { data: true, error: null };
      }
      if (name === "record_teacher_practice_set_first_attempt") {
        state.firstAttempts.push(args); saveState(); return { data: true, error: null };
      }
      if (name === "get_my_teacher_practice_set_conversations") {
        return { data: asConversation().map(item => ({ ...item })), error: null };
      }
      if (name === "get_teacher_practice_set_thread") {
        const item = findSet(args.p_practice_set_id);
        if (!item) return { data: null, error: { message: "Oefenset niet gevonden in de lokale preview." } };
        if (args.p_conversation_id && args.p_conversation_id !== state.thread.conversation_id) {
          return { data: null, error: { message: "Gesprek niet gevonden in de lokale preview." } };
        }
        if (args.p_question_id && args.p_question_id !== QUESTION_ID) {
          return { data: null, error: { message: "Deze demo bevat één voorbeeldvraag: HAVO 2023 tijdvak 1, vraag 23." } };
        }
        if (role === "teacher") state.thread.unread_for_teacher_count = 0;
        else state.thread.unread_for_learner_count = 0;
        saveState();
        return { data: {
          set: { id: item.id, title: item.title, instructions: item.instructions, settings: item.settings },
          conversation_id: state.thread.conversation_id,
          question_id: state.thread.question_id || QUESTION_ID,
          learner_code: role === "teacher" ? "PREVIEW1234" : null,
          learner_answer: role === "teacher" ? { answer: { choice: "C" }, self_score: 2, answered: true } : null,
          can_send: true,
          messages: state.thread.messages.map(message => ({ ...message, is_mine: message.sender_role === role }))
        }, error: null };
      }
      if (name === "send_teacher_practice_set_message") {
        if (!String(args.p_body || "").trim()) return { data: null, error: { message: "Een leeg bericht kan niet worden verstuurd." } };
        if (!state.thread.conversation_id) state.thread.conversation_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
        const message = {
          id: "preview-message-" + (state.thread.messages.length + 1),
          sender_role: role,
          body: String(args.p_body).trim(),
          created_at: new Date().toISOString(),
          is_mine: true
        };
        state.thread.question_id = args.p_question_id || QUESTION_ID;
        state.thread.messages.push(message);
        state.thread.last_message_at = message.created_at;
        if (role === "learner") state.thread.unread_for_teacher_count = (state.thread.unread_for_teacher_count || 0) + 1;
        else state.thread.unread_for_learner_count = (state.thread.unread_for_learner_count || 0) + 1;
        saveState();
        return { data: { conversation_id: state.thread.conversation_id, message_id: message.id, sender_role: role }, error: null };
      }
      if (name === "get_teacher_practice_set_conversation_report") return { data: asConversation(), error: null };
      if (name === "get_teacher_practice_set_report") {
        const item = findSet(args.p_practice_set_id);
        if (!item) return { data: null, error: { message: "Oefenset niet gevonden in de lokale preview." } };
        return { data: {
          set: { id: item.id, title: item.title, instructions: item.instructions, question_count: item.items.length },
          participants: [{
            learner_code: "PREVIEW1234",
            started_at: "2026-12-24T10:00:00.000Z",
            last_active_at: state.thread.last_message_at || "2026-12-24T10:00:00.000Z",
            answered_count: state.progress.length ? 1 : 0,
            scored_count: state.firstAttempts.length ? 1 : 0,
            ai_used_question_count: 0,
            ai_response_count: 0,
            earned_points: 2,
            possible_points: 2,
            independent_earned_points: 2,
            independent_possible_points: 2,
            first_attempts: state.firstAttempts.map(entry => ({ question_id: entry.p_question_id, answer: entry.p_answer, earned_points: entry.p_earned_points, max_points: entry.p_max_points, attempted_at: entry.p_attempted_at, ai_used: false, ai_used_before_attempt: false })),
            ai_uses: []
          }]
        }, error: null };
      }
      if (name === "get_bioscope_learner_stats") return { data: [{ total_attempts: 0, total_points: 0, possible_points: 0, completed_questions: 0, ai_helped_questions: 0 }], error: null };
      if (name === "create_teacher_practice_set") {
        const id = "preview-set-" + (state.sets.length + 1);
        state.sets.push({ id, title: args.p_title, instructions: args.p_instructions, settings: args.p_settings, status: "draft", access_code: null, items: args.p_items || [] });
        saveState(); return { data: { id, status: "draft" }, error: null };
      }
      if (name === "update_teacher_practice_set") {
        const item = findSet(args.p_practice_set_id);
        if (!item) return { data: null, error: { message: "Oefenset niet gevonden." } };
        item.title = args.p_title; item.instructions = args.p_instructions; item.settings = args.p_settings; item.items = args.p_items || [];
        saveState(); return { data: { id: item.id, status: item.status, question_count: item.items.length }, error: null };
      }
      if (name === "publish_teacher_practice_set") {
        const item = findSet(args.p_practice_set_id);
        if (!item) return { data: null, error: { message: "Oefenset niet gevonden." } };
        item.status = "published"; item.access_code = ACCESS_CODE; saveState();
        return { data: { id: item.id, access_code: item.access_code, status: "published" }, error: null };
      }
      return { data: null, error: { message: "Niet ondersteunde preview-aanroep: " + name } };
    },
    from(table) {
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
        maybeSingle: async () => ({ data: table === "bioscope_learner_profiles" && role === "learner" ? { user_id: user.id } : null, error: null }),
        single: async () => {
          const values = await resolve();
          return { data: values[0] || null, error: null };
        },
        insert: async payload => {
          if (table === "bioscope_learner_first_attempts") state.firstAttempts.push(payload);
          saveState(); return { data: null, error: null };
        },
        then(resolve, reject) { return resolveQuery().then(resolve, reject); }
      };
      async function resolve() {
        if (table === "teacher_practice_sets") return state.sets.map(item => ({
          id: item.id, title: item.title, instructions: item.instructions, settings: item.settings,
          status: item.status, access_code: item.access_code,
          teacher_practice_set_items: setItems(item)
        }));
        if (table === "teacher_practice_set_items") return setItems(findSet(practiceSetId));
        if (table === "bioscope_learner_profiles") return role === "learner" && (!userId || userId === user.id) ? [{ user_id: user.id }] : [];
        return [];
      }
      async function resolveQuery() { return { data: await resolve(), error: null }; }
      return query;
    }
  };
}

import { createClient } from "@supabase/supabase-js";

const base = process.env.API_URL || process.env.SUPABASE_URL;
const anonKey = process.env.ANON_KEY;
const serviceKey = process.env.SERVICE_ROLE_KEY;

if (!base || !anonKey || !serviceKey) {
  throw new Error("Supabase local API_URL, ANON_KEY or SERVICE_ROLE_KEY is missing.");
}

async function request(path, { key = anonKey, token = key, method = "GET", body, headers = {} } = {}) {
  const response = await fetch(new URL(path, base), {
    method,
    headers: {
      apikey: key,
      Authorization: `Bearer ${token}`,
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      ...headers
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) })
  });
  const raw = await response.text();
  let data;
  try { data = raw ? JSON.parse(raw) : null; } catch { data = raw; }
  return { response, data };
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function expectOk(path, options, label) {
  const result = await request(path, options);
  assert(result.response.ok, `${label} failed (HTTP ${result.response.status})`);
  return result.data;
}

const suffix = Date.now();
const email = `bioscope-teacher-${suffix}@example.test`;
const password = `Local-test-${suffix}-Aa9!`;

const createdUser = await expectOk("/auth/v1/admin/users", {
  key: serviceKey,
  token: serviceKey,
  method: "POST",
  body: { email, password, email_confirm: true, app_metadata: { role: "teacher" } }
}, "Create local teacher");
assert(createdUser.id, "Auth did not return a teacher user ID.");

const login = await expectOk("/auth/v1/token?grant_type=password", {
  method: "POST",
  body: { email, password }
}, "Teacher password login");
assert(login.access_token, "Teacher login did not return an access token.");

const createdSet = await expectOk("/rest/v1/rpc/create_teacher_practice_set", {
  token: login.access_token,
  method: "POST",
  body: {
    p_title: "Supabase integratietest",
    p_instructions: "Formatief oefenen",
    p_settings: { shuffle: false, allow_teacher_questions: true },
    p_items: [{ question_id: "havo-2026-t1-q01" }, { question_id: "havo-2026-t1-q02" }]
  }
}, "Create practice set through PostgREST");
assert(createdSet.id, "Create RPC returned no set ID.");

const directInsert = await request("/rest/v1/teacher_practice_sets", {
  token: login.access_token,
  method: "POST",
  body: { owner_id: createdUser.id, title: "Directe insert mag niet" }
});
assert(!directInsert.response.ok,
  "Teacher unexpectedly has direct INSERT privileges on practice-set tables.");

const directUpdate = await request(`/rest/v1/teacher_practice_sets?id=eq.${createdSet.id}`, {
  token: login.access_token,
  method: "PATCH",
  body: { title: "Directe update mag niet" }
});
assert(!directUpdate.response.ok,
  "Teacher unexpectedly has direct UPDATE privileges on practice-set tables.");

const published = await expectOk("/rest/v1/rpc/publish_teacher_practice_set", {
  token: login.access_token,
  method: "POST",
  body: { p_practice_set_id: createdSet.id }
}, "Publish practice set");
assert(typeof published.access_code === "string" && published.access_code.length === 20,
  "Published share code is not 20 characters.");

const anonymous = await expectOk("/auth/v1/signup", {
  method: "POST",
  body: { data: {} }
}, "Anonymous Auth sign-in");
assert(anonymous.access_token && anonymous.user?.is_anonymous === true,
  "Auth did not create an anonymous user session.");

const studentSet = await expectOk("/rest/v1/rpc/get_public_teacher_practice_set", {
  token: anonymous.access_token,
  method: "POST",
  body: { p_access_code: published.access_code }
}, "Student share-code RPC");
assert(studentSet.title === "Supabase integratietest" && studentSet.items?.length === 2,
  "Student did not receive the published set and question.");
assert(studentSet.items[0].question_id === "havo-2026-t1-q01" && !("question" in studentSet.items[0]) && !("feedback" in studentSet.items[0]),
  "Published sets must expose ordered canonical question IDs, not copied question or feedback data.");

const directRead = await expectOk("/rest/v1/teacher_practice_sets?select=id", {
  token: anonymous.access_token
}, "Student direct table read");
assert(Array.isArray(directRead) && directRead.length === 0,
  "Student could read teacher-owned table rows directly.");

const privateSchema = await request("/rest/v1/", {
  headers: { "Accept-Profile": "bioscope_private" }
});
assert(privateSchema.response.status === 406,
  "bioscope_private is exposed through PostgREST (expected HTTP 406).");

const unauthenticatedRpc = await request("/rest/v1/rpc/get_public_teacher_practice_set", {
  method: "POST",
  body: { p_access_code: published.access_code }
});
assert(!unauthenticatedRpc.response.ok,
  "Share-code RPC unexpectedly allowed a request without an Auth session.");

const updatedPublished = await expectOk("/rest/v1/rpc/update_teacher_practice_set", {
  token: login.access_token,
  method: "POST",
  body: {
    p_practice_set_id: createdSet.id,
    p_title: "Supabase integratietest bijgewerkt",
    p_instructions: "Nieuwe instructie",
    p_settings: { shuffle: true, allow_teacher_questions: true },
    p_items: [{ question_id: "havo-2026-t1-q01" }, { question_id: "havo-2026-t1-q02" }]
  }
}, "Update published practice set");
assert(updatedPublished.status === "published",
  "Update RPC must preserve the published status.");

const updatedAnonymous = await expectOk("/auth/v1/signup", {
  method: "POST",
  body: { data: {} }
}, "Anonymous Auth sign-in after update");
assert(updatedAnonymous.access_token && updatedAnonymous.user?.is_anonymous === true,
  "Auth did not create an anonymous user session after update.");

const updatedStudentSet = await expectOk("/rest/v1/rpc/get_public_teacher_practice_set", {
  token: updatedAnonymous.access_token,
  method: "POST",
  body: { p_access_code: published.access_code }
}, "Student reads updated share-code RPC");
assert(updatedStudentSet.title === "Supabase integratietest bijgewerkt" && updatedStudentSet.instructions === "Nieuwe instructie" && updatedStudentSet.items?.length === 2,
  "The existing student share code did not return the updated published set.");
assert(updatedStudentSet.items[0].question_id === "havo-2026-t1-q01" && updatedStudentSet.items[1].question_id === "havo-2026-t1-q02" && !("question" in updatedStudentSet.items[0]),
  "Updated published canonical question IDs were not returned to the student.");

// A permanent learner profile is required for set-bound progress and teacher reporting.
const learnerCode = "A1B2C3D4E5";
const learnerEmail = learnerCode.toLowerCase() + "@learners.bioscope.invalid";
const learnerPassword = "Local-learner-" + suffix + "-Aa9!";
const learner = await expectOk("/auth/v1/admin/users", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: { email: learnerEmail, password: learnerPassword, email_confirm: true, app_metadata: { bioscope_account_type: "learner" } }
}, "Create permanent learner");
const learnerProfile = await request("/rest/v1/bioscope_learner_profiles", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: { user_id: learner.id }, headers: { Prefer: "return=minimal" }
});
assert(learnerProfile.response.ok, "Service role could not create the permanent learner profile.");
const learnerLogin = await expectOk("/auth/v1/token?grant_type=password", {
  method: "POST", body: { email: learnerEmail, password: learnerPassword }
}, "Permanent learner password login");

const anonymousStart = await request("/rest/v1/rpc/start_teacher_practice_set", {
  token: anonymous.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
});
assert(!anonymousStart.response.ok, "Anonymous learners must not create reportable set participation.");

const beforeStartProgress = await request("/rest/v1/rpc/record_teacher_practice_set_progress", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_answer: { choice: "C" }, p_self_score: null, p_answer_model_revealed: false, p_answered: true }
});
assert(!beforeStartProgress.response.ok, "Learners must start the set before writing set progress.");

const start = await expectOk("/rest/v1/rpc/start_teacher_practice_set", {
  token: learnerLogin.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
}, "Start set as a permanent learner");
assert(start.started === true, "Set participation did not start.");
const initialProgress = await expectOk("/rest/v1/rpc/get_my_teacher_practice_set_progress", {
  token: learnerLogin.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
}, "Read own set progress");
assert(Array.isArray(initialProgress) && initialProgress.length === 0, "A new participant should start with empty progress.");

await expectOk("/rest/v1/rpc/record_teacher_practice_set_progress", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_answer: { choice: "C", checked: true }, p_self_score: null, p_answer_model_revealed: false, p_answered: true }
}, "Save set-scoped progress");
await expectOk("/rest/v1/rpc/record_teacher_practice_set_first_attempt", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_answer: { choice: "C", checked: true }, p_earned_points: 1, p_max_points: 1, p_attempted_at: new Date().toISOString() }
}, "Save first independent set attempt");

// A normal-module first attempt on the same question must not count as an attempt in this set.
const globalAttempt = await request("/rest/v1/bioscope_learner_first_attempts", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: { user_id: learner.id, question_id: "havo-2026-t1-q02", earned_points: 1, max_points: 2 },
  headers: { Prefer: "return=minimal" }
});
assert(globalAttempt.response.ok, "Service role could not create the normal-module attempt fixture.");

const aiAfterFirst = await expectOk("/rest/v1/rpc/record_bioscope_ai_assistance", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: { p_user_id: learner.id, p_question_id: "havo-2026-t1-q01", p_practice_set_id: createdSet.id }
}, "Record AI help after first attempt");
assert(aiAfterFirst === false, "AI help after a first attempt must not affect its independent-attempt flag.");
const aiBeforeFirst = await expectOk("/rest/v1/rpc/record_bioscope_ai_assistance", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: { p_user_id: learner.id, p_question_id: "havo-2026-t1-q02", p_practice_set_id: createdSet.id }
}, "Record AI help before first attempt");
assert(aiBeforeFirst === true, "AI help before a first attempt must be marked as affecting independent performance.");

// Backward compatibility: the currently deployed Worker still calls the original
// two-argument RPC for ordinary practice outside a teacher-prepared set.
const legacyAiMarker = await expectOk("/rest/v1/rpc/record_bioscope_ai_assistance", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: { p_user_id: learner.id, p_question_id: "havo-2026-t1-q03" }
}, "Record ordinary AI help through the legacy two-argument RPC");
assert(legacyAiMarker === true, "The old two-argument AI marker must remain callable.");

await expectOk("/rest/v1/rpc/record_teacher_practice_set_first_attempt", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q02", p_answer: { response: "Met AI-hulp" }, p_earned_points: 1, p_max_points: 2, p_attempted_at: new Date().toISOString() }
}, "Save AI-assisted first attempt");

const ownSetProgress = await expectOk("/rest/v1/rpc/get_my_teacher_practice_set_progress", {
  token: learnerLogin.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
}, "Read own set progress after answering");
assert(ownSetProgress.length === 1 && ownSetProgress[0].question_id === "havo-2026-t1-q01" && ownSetProgress[0].first_attempted,
  "Set progress should retain its answer and immutable first-attempt indicator.");
const report = await expectOk("/rest/v1/rpc/get_teacher_practice_set_report", {
  token: login.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
}, "Teacher reads owned set report");
assert(report.participants?.length === 1 && report.participants[0].learner_code === learnerCode,
  "Teacher report should show only the pseudonymous learner code.");
assert(report.participants[0].answered_count === 1 && report.participants[0].scored_count === 2,
  "Teacher report should contain learner progress and first attempts.");
assert(report.participants[0].ai_used_question_count === 2 && report.participants[0].ai_response_count === 2,
  "Teacher report should aggregate set-specific AI use.");
assert(report.participants[0].ai_uses?.length === 2, "Teacher report should identify AI use per question.");
const reportAttempts = report.participants[0].first_attempts;
assert(reportAttempts.find(item => item.question_id === "havo-2026-t1-q01")?.ai_used_before_attempt === false,
  "AI used after an attempt must not retroactively mark it as AI-assisted.");

assert(reportAttempts.find(item => item.question_id === "havo-2026-t1-q02")?.ai_used_before_attempt === true,
  "AI used before an attempt must be visible in the report.");

// A learner and teacher can exchange multiple messages in one question-bound conversation.
const firstMessage = await expectOk("/rest/v1/rpc/send_teacher_practice_set_message", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_conversation_id: null, p_body: "Ik begrijp de eerste stap niet." }
}, "Learner starts a question conversation");
assert(firstMessage.conversation_id && firstMessage.message_id, "The first learner message did not create a conversation.");

// Teacher email notifications are claimed server-side, at most once per learner message.
// The service-role-only RPC must reject replay, including after delivery is marked.
const notificationClaim = await expectOk("/rest/v1/rpc/get_practice_set_message_notification", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: {
    p_conversation_id: firstMessage.conversation_id,
    p_message_id: firstMessage.message_id,
    p_learner_id: learner.id
  }
}, "Claim a learner-message email notification");
assert(notificationClaim?.message_body === "Ik begrijp de eerste stap niet.",
  "The notification claim must return only the verified learner-authored message.");
const duplicateNotificationClaim = await expectOk("/rest/v1/rpc/get_practice_set_message_notification", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: {
    p_conversation_id: firstMessage.conversation_id,
    p_message_id: firstMessage.message_id,
    p_learner_id: learner.id
  }
}, "Reject a replayed notification claim");
assert(duplicateNotificationClaim === null,
  "The same learner message must not be claimed twice within the retry window.");
const notificationMarkedSent = await expectOk("/rest/v1/rpc/mark_practice_set_message_notification_sent", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: {
    p_conversation_id: firstMessage.conversation_id,
    p_message_id: firstMessage.message_id,
    p_learner_id: learner.id
  }
}, "Mark the email notification as sent");
assert(notificationMarkedSent === true, "The notification delivery marker must be persisted.");
const replayAfterDelivery = await expectOk("/rest/v1/rpc/get_practice_set_message_notification", {
  key: serviceKey, token: serviceKey, method: "POST",
  body: {
    p_conversation_id: firstMessage.conversation_id,
    p_message_id: firstMessage.message_id,
    p_learner_id: learner.id
  }
}, "Reject a notification replay after delivery");
assert(replayAfterDelivery === null,
  "A delivered email notification must not be sent again.");
const secondMessage = await expectOk("/rest/v1/rpc/send_teacher_practice_set_message", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_conversation_id: firstMessage.conversation_id, p_body: "Kun je nog een aanwijzing geven?" }
}, "Learner sends a follow-up message");
assert(secondMessage.conversation_id === firstMessage.conversation_id, "A follow-up should reuse the same conversation.");
const learnerConversations = await expectOk("/rest/v1/rpc/get_my_teacher_practice_set_conversations", {
  token: learnerLogin.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
}, "Learner reads own conversation notifications");
assert(learnerConversations.length === 1 && learnerConversations[0].unread_for_learner_count === 0,
  "A learner must not see their own messages as unread.");
const teacherConversations = await expectOk("/rest/v1/rpc/get_teacher_practice_set_conversation_report", {
  token: login.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
}, "Teacher reads conversation icons for the report");
assert(teacherConversations.length === 1 &&
  teacherConversations[0].learner_code === learnerCode &&
  teacherConversations[0].question_id === "havo-2026-t1-q01" &&
  teacherConversations[0].unread_for_teacher_count === 2,
  "Teacher report must show the correct learner, question and unread message count.");
const teacherOpenedThread = await expectOk("/rest/v1/rpc/get_teacher_practice_set_thread", {
  token: login.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: null, p_conversation_id: firstMessage.conversation_id }
}, "Teacher opens the question conversation");
assert(teacherOpenedThread.messages?.length === 2 && teacherOpenedThread.question_id === "havo-2026-t1-q01",
  "Teacher thread did not return the full message history and question.");
const teacherConversationsAfterRead = await expectOk("/rest/v1/rpc/get_teacher_practice_set_conversation_report", {
  token: login.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
}, "Teacher reads conversation after opening it");
assert(teacherConversationsAfterRead[0].unread_for_teacher_count === 0,
  "Opening a conversation must mark incoming learner messages as read.");
const teacherReply = await expectOk("/rest/v1/rpc/send_teacher_practice_set_message", {
  token: login.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_conversation_id: firstMessage.conversation_id, p_body: "Kijk eerst naar de gegevens in de context." }
}, "Teacher replies in the conversation");
assert(teacherReply.sender_role === "teacher", "The reply must be stored as a teacher message.");
const learnerOpenedThread = await expectOk("/rest/v1/rpc/get_teacher_practice_set_thread", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_conversation_id: firstMessage.conversation_id }
}, "Learner opens the teacher reply");
assert(learnerOpenedThread.messages?.length === 3 && learnerOpenedThread.messages[2].sender_role === "teacher",
  "The learner must see the full conversation and the teacher reply.");
const learnerConversationsAfterRead = await expectOk("/rest/v1/rpc/get_my_teacher_practice_set_conversations", {
  token: learnerLogin.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
}, "Learner reads conversation notifications after opening reply");
assert(learnerConversationsAfterRead[0].unread_for_learner_count === 0,
  "Opening the teacher reply must mark it as read.");

// Realtime uses private Broadcast topics. Only the learner in the conversation and
// the owner-teacher may subscribe; the event carries identifiers, not message bodies.
const realtimeOptions = { auth: { autoRefreshToken: false, persistSession: false, detectSessionInUrl: false } };
const realtimeLearner = createClient(base, anonKey, realtimeOptions);
const realtimeTeacher = createClient(base, anonKey, realtimeOptions);
const realtimeOutsider = createClient(base, anonKey, realtimeOptions);
await realtimeLearner.auth.setSession({ access_token: learnerLogin.access_token, refresh_token: learnerLogin.refresh_token });
await realtimeTeacher.auth.setSession({ access_token: login.access_token, refresh_token: login.refresh_token });
await realtimeOutsider.auth.setSession({ access_token: anonymous.access_token, refresh_token: anonymous.refresh_token });
await Promise.all([
  realtimeLearner.realtime.setAuth(),
  realtimeTeacher.realtime.setAuth(),
  realtimeOutsider.realtime.setAuth()
]);

const ownerTopic = "teacher-practice-set-owner:" + createdSet.id;
const learnerTopic = "teacher-practice-set-learner:" + learner.id + ":" + createdSet.id;
const learnerEvents = [];
const teacherEvents = [];
const outsiderEvents = [];
const learnerChannel = realtimeLearner.channel(learnerTopic, { config: { private: true } });
const teacherChannel = realtimeTeacher.channel(ownerTopic, { config: { private: true } });
const outsiderLearnerChannel = realtimeOutsider.channel(learnerTopic, { config: { private: true } });
const outsiderOwnerChannel = realtimeOutsider.channel(ownerTopic, { config: { private: true } });
learnerChannel.on("broadcast", { event: "message_created" }, event => learnerEvents.push(event.payload || event));
teacherChannel.on("broadcast", { event: "message_created" }, event => teacherEvents.push(event.payload || event));
outsiderLearnerChannel.on("broadcast", { event: "message_created" }, event => outsiderEvents.push(event.payload || event));
outsiderOwnerChannel.on("broadcast", { event: "message_created" }, event => outsiderEvents.push(event.payload || event));

function subscribeChannel(channel, label) {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error(label + " Realtime channel subscription timed out.")), 15000);
    channel.subscribe(status => {
      if (status === "SUBSCRIBED") {
        clearTimeout(timeout);
        resolve(status);
      } else if (status === "CHANNEL_ERROR" || status === "TIMED_OUT") {
        clearTimeout(timeout);
        reject(new Error(label + " Realtime channel subscription denied: " + status));
      }
    });
  });
}
function waitForBroadcast(events, messageId, label) {
  return new Promise((resolve, reject) => {
    const started = Date.now();
    const timer = setInterval(() => {
      const match = events.find(event => event?.message_id === messageId);
      if (match) {
        clearInterval(timer);
        resolve(match);
      } else if (Date.now() - started > 15000) {
        clearInterval(timer);
        reject(new Error(label + " did not receive the live message broadcast."));
      }
    }, 50);
  });
}
async function expectPrivateChannelDenied(channel, label) {
  return new Promise((resolve, reject) => {
    let settled = false;
    const timeout = setTimeout(() => {
      if (settled) return;
      settled = true;
      reject(new Error(label + " received no Realtime authorization decision."));
    }, 12000);
    channel.subscribe(status => {
      if (settled) return;
      if (status === "SUBSCRIBED") {
        settled = true;
        clearTimeout(timeout);
        reject(new Error(label + " unexpectedly subscribed to another user's conversation."));
      } else if (status === "CHANNEL_ERROR" || status === "TIMED_OUT") {
        settled = true;
        clearTimeout(timeout);
        resolve(status);
      }
    });
  });
}

await subscribeChannel(learnerChannel, "Learner");
await subscribeChannel(teacherChannel, "Owning teacher");
const deniedLearnerStatus = await expectPrivateChannelDenied(outsiderLearnerChannel, "Anonymous outsider learner topic");
const deniedOwnerStatus = await expectPrivateChannelDenied(outsiderOwnerChannel, "Anonymous outsider teacher topic");
assert(deniedLearnerStatus !== "SUBSCRIBED" && deniedOwnerStatus !== "SUBSCRIBED",
  "An anonymous outsider must not subscribe to either private set topic.");

const liveLearnerMessage = await expectOk("/rest/v1/rpc/send_teacher_practice_set_message", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_conversation_id: firstMessage.conversation_id, p_body: "Dit bericht moet direct bij de docent aankomen." }
}, "Learner sends live Realtime message");
const teacherReceivedLive = await waitForBroadcast(teacherEvents, liveLearnerMessage.message_id, "Teacher");
assert(teacherReceivedLive.conversation_id === firstMessage.conversation_id,
  "The live event must be scoped to the correct question conversation.");

const liveTeacherMessage = await expectOk("/rest/v1/rpc/send_teacher_practice_set_message", {
  token: login.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_conversation_id: firstMessage.conversation_id, p_body: "Ik zie je bericht en reageer meteen." }
}, "Teacher sends live Realtime reply");
const learnerReceivedLive = await waitForBroadcast(learnerEvents, liveTeacherMessage.message_id, "Learner");
assert(learnerReceivedLive.conversation_id === firstMessage.conversation_id,
  "The live reply must be scoped to the correct question conversation.");

const outsiderSawNoMessages = outsiderEvents.length === 0;
assert(outsiderSawNoMessages, "An outsider must not receive conversation broadcasts.");
await Promise.all([
  realtimeLearner.removeChannel(learnerChannel),
  realtimeTeacher.removeChannel(teacherChannel),
  realtimeOutsider.removeChannel(outsiderLearnerChannel),
  realtimeOutsider.removeChannel(outsiderOwnerChannel)
]);
await Promise.all([
  realtimeLearner.auth.signOut(),
  realtimeTeacher.auth.signOut(),
  realtimeOutsider.auth.signOut()
]);

// Turning the option off blocks new conversations but leaves existing conversations available.
await expectOk("/rest/v1/rpc/update_teacher_practice_set", {
  token: login.access_token, method: "POST",
  body: {
    p_practice_set_id: createdSet.id,
    p_title: "Vragenfunctie tijdelijk uit",
    p_instructions: "Instellingstest",
    p_settings: { shuffle: false, allow_teacher_questions: false },
    p_items: [{ question_id: "havo-2026-t1-q01" }, { question_id: "havo-2026-t1-q02" }]
  }
}, "Disable new teacher questions");
const disabledNewConversation = await request("/rest/v1/rpc/send_teacher_practice_set_message", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q02", p_conversation_id: null, p_body: "Deze nieuwe vraag hoort niet toegestaan te zijn." }
});
assert(!disabledNewConversation.response.ok, "A learner could start a conversation while the set option was disabled.");
const existingConversationStillWorks = await expectOk("/rest/v1/rpc/send_teacher_practice_set_message", {
  token: learnerLogin.access_token, method: "POST",
  body: { p_practice_set_id: createdSet.id, p_question_id: "havo-2026-t1-q01", p_conversation_id: firstMessage.conversation_id, p_body: "Bedankt, dat helpt." }
}, "Continue a conversation after the option is disabled");
assert(existingConversationStillWorks.conversation_id === firstMessage.conversation_id,
  "An existing conversation must remain available after the set option is disabled.");

// Metadata edits keep reporting intact after a learner has started; changing the
// ordered question list is rejected so historical attempts cannot be orphaned.
await expectOk("/rest/v1/rpc/update_teacher_practice_set", {
  token: login.access_token, method: "POST",
  body: {
    p_practice_set_id: createdSet.id,
    p_title: "Supabase integratietest hernoemd",
    p_instructions: "Instructie bijgewerkt",
    p_settings: { shuffle: false },
    p_items: [{ question_id: "havo-2026-t1-q01" }, { question_id: "havo-2026-t1-q02" }]
  }
}, "Edit metadata without changing a started set's questions");
const changedSetQuestions = await request("/rest/v1/rpc/update_teacher_practice_set", {
  token: login.access_token, method: "POST",
  body: {
    p_practice_set_id: createdSet.id,
    p_title: "Deze vraagselectie mag niet worden opgeslagen",
    p_instructions: "",
    p_settings: { shuffle: false },
    p_items: [{ question_id: "havo-2026-t1-q03" }]
  }
});
assert(!changedSetQuestions.response.ok, "A started set must reject question-list changes.");
const reportAfterEdit = await expectOk("/rest/v1/rpc/get_teacher_practice_set_report", {
  token: login.access_token, method: "POST", body: { p_practice_set_id: createdSet.id }
}, "Read report after metadata edit");
assert(reportAfterEdit.participants[0].first_attempts.length === 2,
  "Editing set metadata must not remove historical first attempts.");

console.log("PASS: real GoTrue Auth, PostgREST RPCs, question-bound conversations, private learner/owner set-level Realtime topics, two-way live delivery, outsider denial, direct-table RLS and private-schema exposure.");

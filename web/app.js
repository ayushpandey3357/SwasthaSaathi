import {copy, labels, languages} from "./copy.js";
import {createTabReminders} from "./reminders.js";
import {hinglishSpeech, normalizeSpeech, matchingVoices, createSpeechPlayer} from "./speech.js";

const $ = (id) => document.getElementById(id);
const visible = (id, yes) => { $(id).hidden = !yes; };
const keys = Object.keys(labels);
const Recognition = window.isSecureContext && (window.SpeechRecognition || window.webkitSpeechRecognition);
const synth = ("speechSynthesis" in window && "SpeechSynthesisUtterance" in window)
  ? window.speechSynthesis : null;
const canNotify = window.isSecureContext && typeof window.Notification === "function"
  && typeof window.Notification.requestPermission === "function";
const demoBanner = "DEMO — NOT FOR MEDICAL TREATMENT";

let lang = "mix", stage = "start", state = "ready", busy = false;
try {
  const saved = localStorage.getItem("ss-language");
  if (Object.hasOwn(languages, saved)) lang = saved;
} catch { /* Language selection also works when storage is blocked. */ }
let recognition = null, isDemo = false, confirmed = null, misses = 0, previewUrl;
let canRemind = false, pendingTime = "", reminders = null, alertFailed = false;
let rxNote = "", reminderNote = "", audioFailed = false;
let speechError = "", languageVersion = 0;
const diagnosticsEnabled = document.body.dataset.voiceDiagnostics === "on";
let diagnostics = null, playbackObservation = {status:"idle"}, lastDiagnosticError = null;
let understanding = "notStarted", attempts = 0, editingReminderId = null;
let aiState = "loading", statusFailure = "statusError", statusVersion = 0, lastAlertDay = "";
let coverage = {}, uploadState = "";
let currentImageFile = null;
const tabReminders = document.body.dataset.reminderStorage === "session"
  ? createTabReminders({
    getItem: (key) => sessionStorage.getItem(key),
    setItem: (key, value) => sessionStorage.setItem(key, value),
  }) : null;
const noticesSent = new Set();
const reviewFields = {};
const t = (key) => copy[key][languages[lang]];
const label = (key) => labels[key][languages[lang]];
const speechLang = () => lang === "en" ? "en-IN" : "hi-IN";

const chosenVoices = {};
try {
  const saved = JSON.parse(localStorage.getItem("ss-voices") || "{}");
  for (const key of ["hi", "en"]) if (typeof saved?.[key] === "string") chosenVoices[key] = saved[key];
} catch { /* Voice selection works without persistent storage. */ }
const voiceKey = (voice) => voice.voiceURI || voice.name;
function availableVoices(locale = speechLang()) {
  return matchingVoices(synth, locale);
}
function selectedVoice(locale = speechLang()) {
  const voices = availableVoices(locale);
  return voices.find((voice) => voiceKey(voice) === chosenVoices[locale.slice(0, 2)]) || voices[0];
}
function refreshVoiceChoices() {
  const voices = availableVoices(), selected = selectedVoice();
  $("speech-voice").replaceChildren();
  for (const voice of voices) {
    const option = document.createElement("option");
    option.value = voiceKey(voice);
    option.textContent = `${voice.name} · ${voice.lang}`;
    option.selected = voiceKey(voice) === voiceKey(selected);
    $("speech-voice").append(option);
  }
  $("speech-voice").disabled = !voices.length;
  const english = availableVoices("en-IN"), selectedEnglish = selectedVoice("en-IN");
  $("technical-voice").replaceChildren();
  for (const voice of english) {
    const option = document.createElement("option");
    option.value = voiceKey(voice); option.textContent = `${voice.name} · ${voice.lang}`;
    option.selected = voiceKey(voice) === voiceKey(selectedEnglish);
    $("technical-voice").append(option);
  }
  $("technical-voice").disabled = !english.length;
  visible("technical-voice-settings", lang !== "en");
  $("voice-choice-note").textContent = t(!synth ? "noAudio" : voices.length ? "voiceAvailable" : "voiceMissing");
  diagnostics?.refresh();
}
// Preserve mixed-language wording; only the closed authored Hindi lexicon is
// respelled for speech. Source names/quoted unknowns are never transliterated.
function speechCopy(text, mode = lang, medicine = confirmed?.medicine || "") {
  return mode === "mix" ? hinglishSpeech(text, medicine, confirmed ? Object.values(confirmed) : []) : normalizeSpeech(text);
}
const player = synth ? createSpeechPlayer({
  synth, Utterance: window.SpeechSynthesisUtterance, chooseVoice: selectedVoice,
  onState: setState,
  onEvent: (event) => {
    if (!diagnosticsEnabled) return;
    const {error:previousError, ...previous} = playbackObservation;
    playbackObservation = {...previous, ...event};
    if (event.error) lastDiagnosticError = {code:event.error, at:new Date().toISOString()};
    diagnostics?.refresh();
  },
  onWaiting: () => { $("voice-choice-note").textContent = t("voiceWaiting"); },
  onError: (code) => {
    speechError = code;
    $("audio-note").dataset.ttsError = code;
    audioFailed = true;
    $("audio-note").textContent = t(code === "voice-unavailable" ? "voiceMissing"
      : code === "not-allowed" ? "audioBlocked" : "audioError");
  },
}) : null;

for (const key of keys) {
  const box = document.createElement("div");
  box.className = "field";
  const name = document.createElement("label");
  name.htmlFor = `rx-${key}`;
  const input = document.createElement("input");
  input.id = `rx-${key}`;
  input.maxLength = 180;
  input.autocomplete = "off";
  input.readOnly = true;
  input.setAttribute("aria-describedby", `flag-${key}`);
  const note = document.createElement("small");
  note.id = `flag-${key}`;
  input.oninput = () => {
    reviewFields[key].flag = input.value.trim() ? "edited" : "missing";
    note.textContent = t(reviewFields[key].flag);
    $("source-check").checked = false;
  };
  box.append(name, input, note);
  $("fields").append(box);
  reviewFields[key] = {name, input, note, flag: "missing"};
}

function syncControls() {
  const blocked = busy || !!recognition;
  document.querySelectorAll("[data-lock]").forEach((el) => { el.disabled = blocked; });
  document.querySelectorAll("[data-audio]").forEach((el) => { el.disabled = blocked || !synth; });
  for (const id of ["mic", "chat-mic"]) {
    $(id).disabled = !Recognition || busy;
    $(`${id}-label`).textContent = t(recognition ? "stopMic" : "speak");
  }
  $("auto-speak").disabled = !synth;
  $("stop-audio").disabled = !synth;
  diagnostics?.refresh();
}

function setState(next) {
  state = next;
  $("state").dataset.state = next;
  if ($("state").textContent !== t(next)) $("state").textContent = t(next);
  diagnostics?.refresh();
}

function paintLanguage() {
  document.documentElement.lang = {en: "en", hi: "hi", mix: "hi-Latn"}[lang];
  document.querySelectorAll("[data-copy]").forEach((el) => { el.textContent = t(el.dataset.copy); });
  document.querySelectorAll("[data-lang]").forEach((el) => {
    el.setAttribute("aria-pressed", String(el.dataset.lang === lang));
  });
  for (const key of keys) {
    reviewFields[key].name.textContent = label(key);
    reviewFields[key].note.textContent = t(reviewFields[key].flag);
  }
  $("chat-input").placeholder = t("type");
  $("voice-note").textContent = t(Recognition ? "voicePrivacy" : "noMic");
  $("audio-note").textContent = !synth ? t("noAudio") : audioFailed ? t(speechError === "voice-unavailable" ? "voiceMissing" : speechError === "not-allowed" ? "audioBlocked" : "audioError") : "";
  $("rx-note").textContent = rxNote ? t(rxNote) : "";
  $("reminder-status").textContent = reminderNote ? t(reminderNote) : "";
  paintUploadState();
  if (pendingTime) paintPendingTime();
  paintConfirmed();
  paintReminders();
  paintJourney();
  paintAIStatus();
  refreshVoiceChoices();
  setState(state);
  syncControls();
}

function stopAudio() {
  player?.stop();
  if (state === "speaking") setState("ready");
}

async function speak(text, manual = false, locale = speechLang()) {
  if (!player || busy || recognition || (!manual && !$("auto-speak").checked)) return;
  audioFailed = false; speechError = "";
  delete $("audio-note").dataset.ttsError;
  $("audio-note").textContent = "";
  await player.speak(text, locale);
  refreshVoiceChoices();
}

function entry(who, text, source = "rules", playbackText = speechCopy(text)) {
  if (lang === "mix") playbackText = speechCopy(text);
  const row = document.createElement("article");
  row.className = `entry ${who}`;
  row.lang = document.documentElement.lang;
  const name = document.createElement("strong");
  name.textContent = who === "user" ? t("you") : "Swastha Saathi";
  const message = document.createElement("div");
  message.textContent = text;
  row.append(name, message);
  if (who !== "user") {
    const meta = document.createElement("small");
    meta.className = "meta";
    const origin = {rules: "rulesSource", live_intro: "liveSource",
      provider_fallback: "fallbackSource", notice: "noticeSource"};
    meta.textContent = `${isDemo ? "Demo · " : ""}${t(origin[source] || origin.rules)}`;
    const read = document.createElement("button");
    read.type = "button";
    read.textContent = t("read");
    read.dataset.audio = "";
    const locale = speechLang();
    read.onclick = () => speak(playbackText, true, locale);
    row.append(meta, read);
  }
  $("log").append(row);
  $("log").scrollTop = $("log").scrollHeight;
  syncControls();
}

function answer(text, source = "rules", aloud = true, playbackText = speechCopy(text)) {
  entry("assistant", text, source, playbackText);
  if (aloud) speak(lang === "mix" ? speechCopy(text) : playbackText);
}

function begin() {
  stopAudio();
  busy = true;
  setState("processing");
  syncControls();
}
function finish(next = "ready") {
  busy = false;
  setState(next);
  syncControls();
}

async function api(path, options = {}, timeout = 8500) {
  if (tabReminders && /^\/api\/reminders(?:\/|$)/.test(path)) {
    try { return tabReminders.request(path, options); }
    finally { paintReminderScope(); }
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const res = await fetch(path, {...options, signal: controller.signal, cache: "no-store"});
    if (!res.ok) throw Object.assign(new Error(`HTTP ${res.status}`), {status: res.status});
    return res.status === 204 ? null : await res.json();
  } finally {
    clearTimeout(timer);
  }
}
const post = (path, value) => api(path, {
  method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(value),
});

function serviceError() {
  finish("error");
  answer(t("unavailable"), "notice", false);
}

function clearReminderDraft() {
  editingReminderId = null;
  pendingTime = "";
  visible("reminder-form", false);
  visible("reminder-review", false);
  visible("make-reminder", canRemind);
}

function setRxNote(key) {
  rxNote = key;
  $("rx-note").textContent = key ? t(key) : "";
  visible("rx-note", Boolean(key));
}

function openReview(values = {}, flags = {}, raw = "", editing = false) {
  confirmed = null;
  stage = "review";
  misses = 0;
  attempts = 0;
  understanding = "notStarted";
  coverage = {};
  visible("retry-teach", false);
  $("assistance").checked = false;
  visible("help-requested", false);
  paintJourney();
  canRemind = false;
  clearReminderDraft();
  for (const key of keys) {
    const field = reviewFields[key];
    field.input.value = values[key] || "";
    field.input.readOnly = !editing;
    field.flag = flags[key] || (field.input.value ? "edited" : "missing");
    field.note.textContent = t(field.flag);
  }
  $("raw").textContent = raw;
  $("raw-box").open = false;
  visible("raw-box", Boolean(raw));
  $("source-check").checked = false;
  $("source-check").required = !isDemo;
  visible("source-check-box", !isDemo);
  visible("review", true);
  visible("confirmed", false);
  $("log").replaceChildren();
  entry("assistant", t("reviewReply"));
}

function preview({demo = false, file = null, fields = {}} = {}) {
  isDemo = demo;
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = file ? URL.createObjectURL(file) : undefined;
  if (previewUrl) $("preview").src = previewUrl;
  else $("preview").removeAttribute("src");
  visible("preview", !!file);
  visible("demo-banner", demo);
  visible("demo-paper", demo);
  $("demo-paper").textContent = demo ? keys.map((key) => `${label(key)}: ${fields[key]}`).join("\n") : "";
  currentImageFile = file;
  visible("image-tools", !!file);
  setUploadState("");
  setRxNote("");
}

$("demo").onclick = async () => {
  begin();
  try {
    const values = await api("/api/demo");
    preview({demo: true, fields: values});
    openReview(values, Object.fromEntries(keys.map((key) => [key, "fictional"])));
    finish();
    $("confirm").focus();
  } catch { serviceError(); }
};
$("manual").onclick = () => {
  stopAudio();
  preview();
  openReview({}, {}, "", true);
  $("rx-medicine").focus();
};

const chooseImage = () => { $("image").value = ""; $("image").click(); };
$("upload").onclick = chooseImage;
$("upload-again").onclick = chooseImage;
$("image").onchange = () => { void uploadFile($("image").files[0]); };
async function uploadFile(file) {
  if (!file) return;
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > 8 * 1024 * 1024) {
    // Keep the previous verified session intact when a new file is invalid.
    setRxNote("badImage");
    return;
  }
  preview({file});
  begin();
  openReview();
  setUploadState("uploadReading");
  try {
    const result = await api("/api/ocr", {
      method: "POST", headers: {"Content-Type": file.type}, body: file,
    }, 18000);
    openReview(result.fields, result.flags, result.raw, result.outcome !== "candidates");
    if (result.outcome === "empty") setRxNote("ocrEmpty");
    else if (result.outcome === "review" || Object.values(result.flags).some((flag) => flag !== "candidate")) setRxNote("uncertainWarning");
    setUploadState("uploadReady");
    finish();
    $("edit").focus();
  } catch (err) {
    const noteMap = {
      413: "ocrTooBig",
      415: "ocrBadType",
      422: "ocrUnreadable",
      504: "ocrTimeout",
    };
    setUploadState("uploadFailed");
    setRxNote(err.name === "AbortError" ? "ocrTimeout" : (noteMap[err.status] || "ocrDown"));
    editFields();
    finish("error");
    $("rx-medicine").focus();
  }
}

function paintUploadState() {
  $("upload-progress").textContent = uploadState ? t(uploadState) : "";
  $("upload-progress").setAttribute("aria-busy", String(uploadState === "uploadReading"));
  visible("upload-progress", !!uploadState);
}
function setUploadState(value) { uploadState = value; paintUploadState(); }
async function rotateImage(direction) {
  if (!currentImageFile || busy || recognition) return;
  begin();
  setUploadState("uploadReading");
  try {
    const image = new Image();
    image.src = previewUrl;
    await image.decode();
    if (image.naturalWidth * image.naturalHeight > 12000000) throw new Error("Image too large");
    const canvas = document.createElement("canvas");
    canvas.width = image.naturalHeight;
    canvas.height = image.naturalWidth;
    const context = canvas.getContext("2d");
    context.translate(canvas.width / 2, canvas.height / 2);
    context.rotate(direction * Math.PI / 2);
    context.drawImage(image, -image.naturalWidth / 2, -image.naturalHeight / 2);
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
    if (!blob || blob.size > 8 * 1024 * 1024) throw new Error("Could not rotate within upload limit");
    finish();
    await uploadFile(new File([blob], "rotated-prescription.png", {type: "image/png"}));
  } catch { setUploadState("uploadFailed"); finish("error"); setRxNote("rotationError"); }
}
$("rotate-left").onclick = () => { void rotateImage(-1); };
$("rotate-right").onclick = () => { void rotateImage(1); };

function editFields() {
  Object.values(reviewFields).forEach(({input}) => { input.readOnly = false; });
  $("rx-medicine").focus();
}
$("edit").onclick = editFields;
$("edit-confirmed").onclick = () => {
  stopAudio();
  const values = {...confirmed};
  openReview(values, {}, $("raw").textContent, true);
  $("rx-medicine").focus();
};

function paintConfirmed() {
  if (!confirmed) return;
  $("confirmed-values").replaceChildren();
  for (const key of keys) {
    const title = document.createElement("dt");
    const value = document.createElement("dd");
    title.textContent = label(key);
    value.textContent = confirmed[key] || t("missing");
    $("confirmed-values").append(title, value);
  }
}

$("review").onsubmit = async (event) => {
  event.preventDefault();
  const rx = Object.fromEntries(keys.map((key) => [key, reviewFields[key].input.value.trim()]));
  if (!rx.medicine) {
    setRxNote("needName");
    editFields();
    return;
  }
  begin();
  try {
    const result = await post("/api/explain", {rx, lang, demo: isDemo, confirmed: true});
    confirmed = rx;
    setUploadState("");
    stage = result.teach ? "teach" : "chat";
    misses = 0;
    attempts = 0;
    understanding = result.teach ? "awaiting" : "unsupported";
    coverage = {};
    visible("retry-teach", result.teach);
    // A confirmed prescription can have a user-chosen check-in even if the
    // conservative checker abstains. No dose schedule is inferred.
    canRemind = !result.teach;
    visible("make-reminder", canRemind);
    paintJourney();
    paintConfirmed();
    setRxNote("");
    visible("review", false);
    visible("confirmed", true);
    finish();
    answer(result.text, result.source, true, result.speech_text);
    $("chat-input").focus();
  } catch { serviceError(); }
};

async function submitTurn(value) {
  const text = value.trim();
  if (!text || busy || recognition) return;
  stopAudio();
  setState("ready");
  entry("user", text);
  if (text.length > 500) return answer(t("tooLong"), "notice");
  if (stage === "start") return answer(t("startReply"));
  if (stage === "review") return answer(t("reviewReply"));

  begin();
  try {
    const result = await post("/api/reply", {rx: confirmed, lang, phase: stage, text, misses, confirmed: true});
    if (result.understanding) {
      understanding = result.understanding;
      coverage = result.coverage || {};
      attempts++;
    }
    if (result.verdict === "correct") {
      stage = "chat";
      canRemind = true;
      visible("make-reminder", true);
    } else if (["incorrect", "unclear"].includes(result.verdict)) {
      misses = Math.min(20, misses + 1);
    }
    paintJourney();
    finish();
    answer(result.text, result.source || "rules", true, result.speech_text);
  } catch {
    $("chat-input").value = text;
    serviceError();
  }
}

$("chat-form").onsubmit = (event) => {
  event.preventDefault();
  const text = $("chat-input").value;
  $("chat-input").value = "";
  void submitTurn(text);
};

$("mic").onclick = () => {
  if (!Recognition || busy) return;
  if (recognition) {
    try { setState("transcribing"); recognition.stop(); } catch { /* onend/watchdog handles it */ }
    return;
  }
  stopAudio();
  let current;
  try { current = new Recognition(); }
  catch {
    setState("error");
    answer(t("micError"), "notice", false);
    return;
  }
  recognition = current;
  current.lang = speechLang();
  current.continuous = false;
  current.interimResults = true;
  let final = "", errorKey = "micError";
  const done = () => {
    if (recognition !== current) return;
    clearTimeout(watchdog);
    recognition = null;
    $("partial").textContent = "";
    syncControls();
    if (final.trim()) {
      void submitTurn(final);
    } else {
      setState("error");
      answer(t(errorKey), "notice", false);
      $("chat-input").focus();
    }
  };
  const watchdog = setTimeout(() => {
    try { current.abort(); } catch { /* still restore the text controls */ }
    done();
  }, 25000);
  current.onstart = () => { if (recognition === current) setState("listening"); };
  current.onspeechend = () => { if (recognition === current) setState("transcribing"); };
  current.onresult = (event) => {
    if (recognition !== current) return;
    const finals = [], interim = [];
    for (const result of Array.from(event.results)) {
      (result.isFinal ? finals : interim).push(result[0].transcript);
    }
    final = finals.join(" ");
    $("partial").textContent = [...finals, ...interim].join(" ");
    setState("transcribing");
  };
  current.onend = done;
  current.onerror = (event) => {
    final = ""; // Never grade a fragment from a recognition session that failed.
    errorKey = ["not-allowed", "service-not-allowed"].includes(event.error)
      ? "micDenied" : event.error === "network" ? "micNetwork" : "micError";
    done();
  };
  setState("starting");
  syncControls();
  try { current.start(); } catch { done(); }
};

$("chat-mic").onclick = () => $("mic").onclick();

document.querySelectorAll("[data-lang]").forEach((button) => {
  button.onclick = async () => {
    stopAudio();
    const version = ++languageVersion;
    audioFailed = false; speechError = "";
    delete $("audio-note").dataset.ttsError;
    setState("ready");
    lang = button.dataset.lang;
    try { localStorage.setItem("ss-language", lang); } catch { /* optional preference */ }
    paintLanguage();
    if (!confirmed) return speak(speechCopy(t("welcome")));
    begin();
    try {
      const result = await post("/api/explain", {rx: confirmed, lang, demo: isDemo, confirmed: true});
      if (version !== languageVersion) return;
      const text = stage === "chat" && result.teach
        ? result.text.split("\n").slice(0, -1).join("\n") : result.text;
      finish();
      const playback = stage === "chat" && result.teach
        ? result.speech_text?.split("\n").slice(0, -1).join("\n") : result.speech_text;
      answer(text, result.source, true, playback);
    } catch { if (version === languageVersion) serviceError(); }
  };
});
$("read-welcome").onclick = () => speak(speechCopy(t("welcome")), true);
$("test-voice").onclick = () => speak(speechCopy(t("voiceSample")), true);
$("speech-voice").onchange = () => {
  stopAudio();
  chosenVoices[speechLang().slice(0, 2)] = $("speech-voice").value;
  try { localStorage.setItem("ss-voices", JSON.stringify(chosenVoices)); } catch { /* optional */ }
};
$("technical-voice").onchange = () => {
  stopAudio();
  chosenVoices.en = $("technical-voice").value;
  try { localStorage.setItem("ss-voices", JSON.stringify(chosenVoices)); } catch { /* optional */ }
};
synth?.addEventListener?.("voiceschanged", refreshVoiceChoices);
window.addEventListener("pagehide", stopAudio);
$("stop-audio").onclick = stopAudio;
$("auto-speak").onchange = () => { if (!$("auto-speak").checked) stopAudio(); };

function paintPendingTime() {
  const demo = editingReminderId === null ? isDemo
    : reminders?.find((item) => item.id === editingReminderId)?.demo;
  $("pending-reminder").textContent =
    `${t("daily")} · ${pendingTime}${demo ? ` · ${demoBanner}` : ""}`;
}
function paintReminderScope() {
  $("reminder-scope").textContent = t(tabReminders
    ? tabReminders.saved ? "scopeSession" : "scopeMemory" : "scopeServer");
}
function reminderStatus(key) {
  reminderNote = key;
  $("reminder-status").textContent = key ? t(key) : "";
}
function paintReminders() {
  paintReminderScope();
  const list = $("reminder-list");
  list.replaceChildren();
  if (reminders?.length === 0) {
    const item = document.createElement("li");
    item.textContent = t("empty");
    list.append(item);
  }
  for (const reminder of reminders || []) {
    const row = document.createElement("li");
    row.className = "reminder-item";
    row.dataset.reminderId = reminder.id;
    const line = document.createElement("span");
    line.textContent = `${reminder.time} · ${t("daily")}${reminder.demo ? " · DEMO" : ""}`;
    const actions = document.createElement("div");
    actions.className = "buttons";
    const edit = document.createElement("button");
    edit.type = "button";
    edit.dataset.action = "edit";
    edit.dataset.lock = "";
    edit.textContent = t("edit");
    edit.setAttribute("aria-label", `${t("edit")} ${reminder.time}`);
    edit.onclick = () => {
      clearReminderDraft();
      editingReminderId = reminder.id;
      $("time").value = reminder.time;
      visible("make-reminder", false);
      visible("reminder-form", true);
      reminderStatus("editingReminder");
      $("time").focus();
    };
    const completed = reminder.completed_on === localDay();
    const done = document.createElement("button");
    done.type = "button";
    done.dataset.action = "complete";
    done.dataset.lock = "";
    done.textContent = t(completed ? "undo" : "done");
    done.setAttribute("aria-label", `${done.textContent} ${reminder.time}`);
    done.onclick = async () => {
      begin();
      try {
        const updated = await api(`/api/reminders/${reminder.id}`, {
          method: "PATCH", headers: {"Content-Type": "application/json"},
          body: JSON.stringify({completed_on: completed ? null : localDay(), confirmed: true}),
        });
        reminders = reminders.map((item) => item.id === updated.id ? updated : item);
        reminderStatus("updated");
        paintReminders();
        finish();
      } catch { reminderStatus("reminderError"); finish("error"); }
    };
    if (completed) {
      row.classList.add("completed");
      const badge = document.createElement("small");
      badge.textContent = t("completed");
      line.append(document.createElement("br"), badge);
    }
    const del = document.createElement("button");
    del.type = "button";
    del.dataset.action = "delete";
    del.dataset.lock = "";
    del.textContent = t("delete");
    del.setAttribute("aria-label", `${t("delete")} ${reminder.time}`);
    del.onclick = async () => {
      begin();
      try {
        await api(`/api/reminders/${reminder.id}`, {method: "DELETE"});
        reminders = reminders.filter((item) => item.id !== reminder.id);
        if (editingReminderId === reminder.id) clearReminderDraft();
        reminderStatus("deleted");
        paintReminders();
        finish();
      } catch {
        reminderStatus("reminderError");
        finish("error");
      }
    };
    actions.append(edit, done, del);
    row.append(line, actions);
    list.append(row);
  }
  const permission = canNotify ? Notification.permission : "unavailable";
  $("notification-status").textContent = t(
    !canNotify || alertFailed || permission === "denied" ? "alertsUnavailable"
      : permission === "granted" ? "alertsOn" : "alertsOff",
  );
  $("enable-notifications").disabled = !canNotify || permission !== "default";
  syncControls();
}

$("make-reminder").onclick = () => {
  editingReminderId = null;
  visible("make-reminder", false);
  visible("reminder-form", true);
  $("time").focus();
};
$("reminder-form").onsubmit = (event) => {
  event.preventDefault();
  if (!canRemind && editingReminderId === null) return;
  pendingTime = $("time").value;
  paintPendingTime();
  visible("reminder-form", false);
  visible("reminder-review", true);
  $("save-reminder").focus();
};
$("change-time").onclick = () => {
  pendingTime = "";
  visible("reminder-review", false);
  visible("reminder-form", true);
  $("time").focus();
};
$("cancel-reminder").onclick = clearReminderDraft;
$("save-reminder").onclick = async () => {
  if ((!canRemind && editingReminderId === null) || !pendingTime) return;
  begin();
  try {
    const result = editingReminderId === null
      ? await post("/api/reminders", {time: pendingTime, demo: isDemo, confirmed: true})
      : await api(`/api/reminders/${editingReminderId}`, {
        method: "PATCH", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({time: pendingTime, confirmed: true}),
      });
    reminders = [...(reminders || []).filter((item) => item.id !== result.id), result]
      .sort((a, b) => a.time.localeCompare(b.time));
    clearReminderDraft();
    reminderStatus("savedOk");
    paintReminders();
    finish();
  } catch (error) {
    reminderStatus(error.status === 409 ? "duplicateReminder" : "reminderError");
    finish("error");
  }
};

function localDay(now = new Date()) {
  const two = (n) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

function checkAlerts() {
  const today = localDay();
  if (today !== lastAlertDay) { lastAlertDay = today; paintReminders(); }
  if (document.hidden || !canNotify || Notification.permission !== "granted") return;
  const now = new Date();
  const two = (n) => String(n).padStart(2, "0");
  const time = `${two(now.getHours())}:${two(now.getMinutes())}`;
  const day = `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
  for (const item of reminders || []) {
    if (item.time !== time || item.completed_on === day) continue;
    const key = `ss-alert-${item.id}-${item.time}`;
    const marker = `${key}-${day}`;
    let persisted = false;
    try { persisted = localStorage.getItem(key) === day; } catch { /* use in-page deduplication */ }
    if (persisted || noticesSent.has(marker)) continue;
    try {
      new Notification(item.demo ? "Swastha Saathi — DEMO" : "Swastha Saathi", {
        body: t(item.demo ? "demoAlert" : "alertBody"), tag: marker,
      });
      noticesSent.add(marker);
      try { localStorage.setItem(key, day); } catch { /* optional */ }
    } catch {
      alertFailed = true;
      paintReminders();
      return;
    }
  }
}
$("enable-notifications").onclick = async () => {
  if (!canNotify) return;
  try {
    await Notification.requestPermission();
    alertFailed = false;
  } catch { alertFailed = true; }
  paintReminders();
  checkAlerts();
};

function paintJourney() {
  visible("source-status", !!confirmed || stage === "review");
  $("source-status").dataset.state = confirmed ? "confirmed" : "review";
  $("source-status").textContent = t(confirmed ? "sourceConfirmed" : "sourceUnverified");
  $("understanding").textContent = t(understanding);
  $("understanding-panel").dataset.result = understanding;
  $("caregiver-summary").textContent = `${t(understanding)}
${t($("assistance").checked ? "assistanceRequested" : "noAssistance")}`;
  const list = $("coverage-list");
  list.replaceChildren();
  const statusKey = {matched: "matched", partial: "coveragePartial", missing: "coverageMissing", conflict: "coverageConflict", uncheckable: "uncheckable", not_recorded: "not_recorded"};
  for (const [key, value] of Object.entries(coverage)) {
    if (!keys.includes(key) || !statusKey[value]) continue;
    const name = document.createElement("dt"), status = document.createElement("dd");
    name.textContent = label(key);
    status.textContent = t(statusKey[value]);
    status.dataset.coverage = key;
    status.dataset.result = value;
    list.append(name, status);
  }
  $("attempt-count").textContent = String(attempts);
  const current = understanding === "understood" ? "3" : confirmed ? "2" : "1";
  document.querySelectorAll("[data-step]").forEach((item) => {
    if (item.dataset.step === current) item.setAttribute("aria-current", "step");
    else item.removeAttribute("aria-current");
  });
}
function paintAIStatus() {
  const key = {loading: "statusLoading", configured: "configured", keyless: "keyless", error: statusFailure}[aiState];
  $("ai-status").textContent = t(key);
  $("ai-status").dataset.state = aiState;
  $("ai-status").setAttribute("aria-busy", String(aiState === "loading"));
  $("retry-status").disabled = aiState === "loading";
}
async function checkAIStatus() {
  const version = ++statusVersion;
  aiState = "loading";
  paintAIStatus();
  try {
    const result = await api("/api/status");
    if (typeof result?.ai_configured !== "boolean") throw new Error("Invalid configuration response");
    if (version !== statusVersion) return;
    aiState = result.ai_configured ? "configured" : "keyless";
  } catch (error) {
    if (version !== statusVersion) return;
    aiState = "error";
    statusFailure = error.name === "AbortError" ? "statusTimeout" : "statusError";
  }
  paintAIStatus();
}
$("retry-status").onclick = checkAIStatus;
$("retry-teach").onclick = async () => {
  if (!confirmed) return;
  begin();
  try {
    const result = await post("/api/explain", {rx: confirmed, lang, demo: isDemo, confirmed: true});
    stage = result.teach ? "teach" : "chat";
    understanding = result.teach ? "awaiting" : "unsupported";
    coverage = {};
    misses = 0;
    canRemind = !result.teach;
    clearReminderDraft();
    paintJourney();
    finish();
    answer(result.text, result.source, true, result.speech_text);
    $("chat-input").focus();
  } catch { serviceError(); }
};
$("assistance").onchange = () => {
  visible("help-requested", $("assistance").checked);
  paintJourney();
};
$("reset").onclick = () => {
  if (window.confirm(t("resetConfirm"))) { stopAudio(); window.location.reload(); }
};

paintLanguage();
entry("assistant", t("startReply"));
void checkAIStatus();
api("/api/reminders").then((items) => {
  // Don't overwrite a reminder saved while this initial request was pending.
  if (reminders === null) reminders = items;
  paintReminders();
  checkAlerts();
}).catch(() => reminderStatus("reminderError"));
setInterval(checkAlerts, 12000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) checkAlerts(); });

// Explicit server-side development setting, never a public URL parameter.
if (diagnosticsEnabled) {
  import("./voice-diagnostics.js").then(({mountVoiceDiagnostics}) => {
    const voiceData = (voice) => voice ? {name:voice.name, lang:voice.lang,
      voiceURI:voice.voiceURI, localService:voice.localService} : null;
    diagnostics = mountVoiceDiagnostics({
      host: document.getElementById("main"),
      getSnapshot: () => {
        let voices = [], inventoryError = false;
        try { voices = Array.from(window.speechSynthesis?.getVoices() || []); }
        catch { inventoryError = true; }
        return {
          speechSynthesisAvailable:!!window.speechSynthesis,
          utteranceAvailable:typeof window.SpeechSynthesisUtterance === "function",
          voiceCount:voices.length, inventoryError,
          hindiVoices:availableVoices("hi-IN").map(voiceData),
          englishVoices:availableVoices("en-IN").map(voiceData),
          selected:{hi:voiceData(selectedVoice("hi-IN")), en:voiceData(selectedVoice("en-IN"))},
          appLanguage:lang, configuredSpeechLanguage:speechLang(), appStatus:state,
          playback:player ? {...playbackObservation} : {status:"unsupported"},
          lastError:lastDiagnosticError, canTest:!!player && !busy && !recognition,
        };
      },
      testVoice: (text, locale) => { void speak(text, true, locale); },
      stop:stopAudio, refreshVoices:refreshVoiceChoices,
    });
  }).catch(() => {
    const note = document.createElement("p");
    note.setAttribute("role", "alert");
    note.textContent = "Development Voice Diagnostics could not load. The main app remains available.";
    document.getElementById("main").append(note);
  });
}

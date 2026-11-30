import {copy, labels, languages} from "./copy.js";

const $ = (id) => document.getElementById(id);
const visible = (id, yes) => { $(id).hidden = !yes; };
const keys = Object.keys(labels);
const Recognition = window.isSecureContext && (window.SpeechRecognition || window.webkitSpeechRecognition);
const synth = ("speechSynthesis" in window && "SpeechSynthesisUtterance" in window)
  ? window.speechSynthesis : null;
const canNotify = window.isSecureContext && "Notification" in window;
const demoBanner = "DEMO — NOT FOR MEDICAL TREATMENT";

let lang = "mix", stage = "start", state = "ready", busy = false;
let recognition = null, isDemo = false, confirmed = null, misses = 0, previewUrl;
let canRemind = false, pendingTime = "", reminders = null, alertFailed = false;
let rxNote = "", reminderNote = "", audioFailed = false;
let audioVersion = 0, audioTimer, activeUtterance;
const noticesSent = new Set();
const reviewFields = {};
const t = (key) => copy[key][languages[lang]];
const label = (key) => labels[key][languages[lang]];
const speechLang = () => lang === "en" ? "en-IN" : "hi-IN";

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
  $("mic").disabled = !Recognition || busy;
  $("mic-label").textContent = t(recognition ? "stopMic" : "speak");
  $("auto-speak").disabled = !synth;
  $("stop-audio").disabled = !synth;
}

function setState(next) {
  state = next;
  $("state").dataset.state = next;
  if ($("state").textContent !== t(next)) $("state").textContent = t(next);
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
  $("audio-note").textContent = !synth ? t("noAudio") : audioFailed ? t("audioError") : "";
  $("rx-note").textContent = rxNote ? t(rxNote) : "";
  $("reminder-status").textContent = reminderNote ? t(reminderNote) : "";
  if (pendingTime) paintPendingTime();
  paintConfirmed();
  paintReminders();
  setState(state);
  syncControls();
}

function stopAudio() {
  audioVersion++;
  clearTimeout(audioTimer);
  if (synth) synth.cancel();
  activeUtterance = null;
  if (state === "speaking") setState("ready");
}

function speak(text, manual = false, locale = speechLang()) {
  if (!synth || busy || recognition || (!manual && !$("auto-speak").checked)) return;
  stopAudio();
  audioFailed = false;
  $("audio-note").textContent = "";
  const version = audioVersion;
  const chunks = text.split(/\n+/).filter(Boolean);
  const failed = () => {
    if (version !== audioVersion) return;
    stopAudio();
    audioFailed = true;
    $("audio-note").textContent = t("audioError");
    setState("error");
  };
  const next = () => {
    if (version !== audioVersion) return;
    clearTimeout(audioTimer);
    if (!chunks.length) {
      activeUtterance = null;
      setState("ready");
      return;
    }
    const utterance = new SpeechSynthesisUtterance(chunks.shift());
    activeUtterance = utterance;
    utterance.lang = locale;
    utterance.rate = 0.87;
    const voices = synth.getVoices();
    const voice = voices.find((v) => v.lang.toLowerCase() === locale.toLowerCase())
      || voices.find((v) => v.lang.toLowerCase().startsWith(locale.slice(0, 2)));
    if (voice) utterance.voice = voice;
    utterance.onstart = () => {
      if (version !== audioVersion) return;
      setState("speaking");
      clearTimeout(audioTimer);
      audioTimer = setTimeout(failed, 30000);
    };
    utterance.onend = next;
    utterance.onerror = failed;
    audioTimer = setTimeout(failed, 6500);
    try { synth.speak(utterance); } catch { failed(); }
  };
  next();
}

function entry(who, text, source = "rules") {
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
    const origin = {
      rules: "Rule-based • not live AI",
      live_intro: "Live model chose the introduction style • details are rule-based",
      provider_fallback: "Optional model unavailable • rule-based fallback",
      notice: "App notice",
    };
    meta.textContent = `${isDemo ? "Demo · " : ""}${origin[source] || origin.rules}`;
    const read = document.createElement("button");
    read.type = "button";
    read.textContent = t("read");
    read.dataset.audio = "";
    const locale = speechLang();
    read.onclick = () => speak(text, true, locale);
    row.append(meta, read);
  }
  $("log").append(row);
  $("log").scrollTop = $("log").scrollHeight;
  syncControls();
}

function answer(text, source = "rules", aloud = true) {
  entry("assistant", text, source);
  if (aloud) speak(text);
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
$("image").onchange = async () => {
  const file = $("image").files[0];
  if (!file) return;
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > 8 * 1024 * 1024) {
    preview();
    openReview();
    visible("review", false);
    stage = "start";
    setRxNote("badImage");
    return;
  }
  preview({file});
  begin();
  openReview();
  try {
    const result = await api("/api/ocr", {
      method: "POST", headers: {"Content-Type": file.type}, body: file,
    }, 18000);
    openReview(result.fields, result.flags, result.raw, result.outcome !== "candidates");
    if (result.outcome === "empty") setRxNote("ocrEmpty");
    else if (result.outcome === "review") setRxNote("ocrReview");
    finish();
    $("edit").focus();
  } catch (err) {
    const noteMap = {
      413: "ocrTooBig",
      415: "ocrBadType",
      422: "ocrUnreadable",
      504: "ocrTimeout",
    };
    setRxNote(err.name === "AbortError" ? "ocrTimeout" : (noteMap[err.status] || "ocrDown"));
    editFields();
    finish("error");
    $("rx-medicine").focus();
  }
};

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
    stage = result.teach ? "teach" : "chat";
    misses = 0;
    paintConfirmed();
    setRxNote("");
    visible("review", false);
    visible("confirmed", true);
    finish();
    answer(result.text, result.source);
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
    if (result.verdict === "correct") {
      stage = "chat";
      canRemind = true;
      visible("make-reminder", true);
    } else if (["incorrect", "unclear"].includes(result.verdict)) {
      misses = Math.min(20, misses + 1);
    }
    finish();
    answer(result.text, result.source || "rules");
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
    try { recognition.stop(); setState("transcribing"); } catch { /* onend/watchdog handles it */ }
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
  let final = "";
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
      answer(t("micError"), "notice", false);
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
  current.onerror = done;
  setState("starting");
  syncControls();
  try { current.start(); } catch { done(); }
};

document.querySelectorAll("[data-lang]").forEach((button) => {
  button.onclick = () => {
    lang = button.dataset.lang;
    paintLanguage();
    speak(t("welcome"));
  };
});
$("read-welcome").onclick = () => speak(t("welcome"), true);
$("stop-audio").onclick = stopAudio;
$("auto-speak").onchange = () => { if (!$("auto-speak").checked) stopAudio(); };

function paintPendingTime() {
  $("pending-reminder").textContent =
    `${t("daily")} · ${pendingTime}${isDemo ? ` · ${demoBanner}` : ""}`;
}
function reminderStatus(key) {
  reminderNote = key;
  $("reminder-status").textContent = key ? t(key) : "";
}
function paintReminders() {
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
    const del = document.createElement("button");
    del.type = "button";
    del.dataset.lock = "";
    del.textContent = t("delete");
    del.setAttribute("aria-label", `${t("delete")} ${reminder.time}`);
    del.onclick = async () => {
      begin();
      try {
        await api(`/api/reminders/${reminder.id}`, {method: "DELETE"});
        reminders = reminders.filter((item) => item.id !== reminder.id);
        reminderStatus("deleted");
        paintReminders();
        finish();
      } catch {
        reminderStatus("reminderError");
        finish("error");
      }
    };
    row.append(line, del);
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
  visible("make-reminder", false);
  visible("reminder-form", true);
  $("time").focus();
};
$("reminder-form").onsubmit = (event) => {
  event.preventDefault();
  if (!canRemind) return;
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
  if (!canRemind || !pendingTime) return;
  begin();
  try {
    const result = await post("/api/reminders", {time: pendingTime, demo: isDemo, confirmed: true});
    reminders = [...(reminders || []), result].sort((a, b) => a.time.localeCompare(b.time));
    clearReminderDraft();
    reminderStatus("savedOk");
    paintReminders();
    finish();
  } catch {
    reminderStatus("reminderError");
    finish("error");
  }
};

function checkAlerts() {
  if (document.hidden || !canNotify || Notification.permission !== "granted") return;
  const now = new Date();
  const two = (n) => String(n).padStart(2, "0");
  const time = `${two(now.getHours())}:${two(now.getMinutes())}`;
  const day = `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
  for (const item of reminders || []) {
    if (item.time !== time) continue;
    const key = `ss-alert-${item.id}`;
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

paintLanguage();
entry("assistant", t("startReply"));
api("/api/status").then(({ai_configured}) => {
  $("ai-status").textContent = ai_configured
    ? "Optional demo model configured · Prescription details and teach-back remain rule-based"
    : "AI API key not configured · Keyless rule-based demo is available";
}).catch(() => {
  $("ai-status").textContent = "Could not check AI configuration. Try again if the service is unavailable.";
});
api("/api/reminders").then((items) => {
  // Don't overwrite a reminder saved while this initial request was pending.
  if (reminders === null) reminders = items;
  paintReminders();
  checkAlerts();
}).catch(() => reminderStatus("reminderError"));
setInterval(checkAlerts, 12000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) checkAlerts(); });

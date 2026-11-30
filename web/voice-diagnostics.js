// Opt-in developer UI only. It observes the existing native speech player;
// it never creates a substitute synthesizer, uploads data or asserts audibility.
export const VOICE_TESTS = {
  en: {label:"Test English Voice", locale:"en-IN", text:"Hello. This is only a voice test, not medical advice. Please check the pronunciation of prescription, dosage, and the fictional name Demo Tablet A."},
  hi: {label:"Test Hindi Voice", locale:"hi-IN", text:"नमस्ते। यह केवल आवाज़ की जाँच है, दवा लेने की सलाह नहीं है। कृपया सुनकर बताएँ कि हिन्दी के शब्द साफ़ और स्वाभाविक सुनाई दे रहे हैं या नहीं।"},
  mix: {label:"Test Hinglish Voice", locale:"hi-IN", text:"नमस्ते! इस fictional prescription में Demo Tablet A और Sample Capsule B के नाम हैं; dosage units की pronunciation जाँचने के लिए 1 tablet, 5 mg और 0.5 mL सुनिए। यह केवल voice test है, दवा लेने की सलाह नहीं है।"},
};

export function browserEnvironment(nav = navigator) {
  const ua = nav.userAgent || "Unavailable";
  const match = ["Edg", "OPR", "HeadlessChrome", "Chrome", "Firefox", "Version"]
    .map((name) => ua.match(new RegExp(`(${name})/([\\d.]+)`))).find(Boolean);
  const names = {Edg:"Microsoft Edge", OPR:"Opera", HeadlessChrome:"Headless Chromium", Chrome:"Chrome", Firefox:"Firefox", Version:"Safari"};
  const browser = match ? `${names[match[1]]} ${match[2]}` : "Unknown browser";
  const os = /Windows NT/.test(ua) ? "Windows (UA-reported; exact OS version not verified)"
    : /Android/.test(ua) ? "Android" : /iPhone|iPad|iPod/.test(ua) ? "iOS/iPadOS"
    : /Macintosh/.test(ua) ? "macOS or desktop-mode iPadOS" : /Linux/.test(ua) ? "Linux" : "Unknown OS";
  return {browser, os, userAgent:ua, platform:nav.userAgentData?.platform || nav.platform || "Unavailable"};
}

export function mountVoiceDiagnostics({host, getSnapshot, testVoice, stop, refreshVoices}) {
  const element = (tag, text, attrs = {}) => {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
    return el;
  };
  const panel = element("details", "", {id:"voice-diagnostics", class:"card voice-diagnostics", lang:"en"});
  panel.append(element("summary", "Voice Diagnostics — development only"));
  panel.append(element("p", "Native browser synthesis only. Engine start/end events do not prove anyone heard sound. No prescription, conversation or audio is collected by this panel."));
  const environment = browserEnvironment();
  panel.append(element("p", `${environment.browser} · ${environment.os}`, {id:"diagnostic-environment"}));
  const userAgent = element("details");
  userAgent.append(element("summary", "Raw browser identification (may be reduced/spoofed)"), element("p", environment.userAgent));
  panel.append(userAgent);
  const warning = element("p", "", {id:"diagnostic-warning", role:"status", class:"band"});
  const live = element("p", "", {id:"diagnostic-status", role:"status", "aria-live":"polite"});
  const fields = element("dl", "", {id:"diagnostic-fields"});
  panel.append(warning, live, fields);
  const hindi = element("ul", "", {id:"diagnostic-hindi-voices"});
  const english = element("ul", "", {id:"diagnostic-english-voices"});
  panel.append(element("h3", "Available Hindi voices"), hindi, element("h3", "Available English voices"), english);
  panel.append(element("p", "Selections use the existing Playback voice and English technical-term voice controls above. If a saved voice disappeared, the player tries the best available compatible language voice. It never substitutes English for missing Hindi."));
  const buttons = element("div", "", {class:"buttons"});
  const tests = [];
  const listenerFields = {};
  const started = {};
  for (const [mode, sample] of Object.entries(VOICE_TESTS)) {
    const button = element("button", sample.label, {type:"button", id:`diagnostic-test-${mode}`});
    button.onclick = () => {
      if (button.disabled) return;
      started[mode] = {attemptedAt:new Date().toISOString(), selectedVoices:getSnapshot().selected};
      listenerFields[mode].value = "not-verified";
      // Fixed, visible sample through the exact same player as conversation.
      testVoice(sample.text, sample.locale);
    };
    buttons.append(button); tests.push(button);
  }
  const stopButton = element("button", "Stop voice test", {type:"button", id:"diagnostic-stop"});
  stopButton.onclick = stop;
  const refreshButton = element("button", "Refresh voice inventory", {type:"button", id:"diagnostic-refresh"});
  refreshButton.onclick = () => { refreshVoices(); refresh(); };
  buttons.append(stopButton, refreshButton); panel.append(buttons);
  const samples = element("details"); samples.append(element("summary", "Exact test wording — fictional examples, never dosing advice"));
  for (const [mode, sample] of Object.entries(VOICE_TESTS)) {
    samples.append(element("h3", sample.label), element("p", sample.text, {lang:{en:"en",hi:"hi",mix:"hi"}[mode]}));
  }
  panel.append(samples);
  panel.append(element("h3", "Human listening record (not automatically verified)"));
  for (const [mode, sample] of Object.entries(VOICE_TESTS)) {
    const label = element("label", `${sample.label}: what did you actually hear?`, {for:`diagnostic-heard-${mode}`});
    const select = element("select", "", {id:`diagnostic-heard-${mode}`});
    for (const [value, text] of [["not-verified","Not tested / not verified"],["heard","I heard speech (self-report)"],["not-heard","I did not hear speech (self-report)"]]) {
      select.append(element("option", text, {value}));
    }
    listenerFields[mode] = select;
    panel.append(label, select);
  }
  const notes = element("textarea", "", {id:"diagnostic-notes", rows:"3", maxlength:"1500"});
  panel.append(element("label", "Pronunciation problems with the fixed tests only. Never enter patient information.", {for:"diagnostic-notes"}), notes);
  const download = element("button", "Download diagnostics JSON", {id:"diagnostic-download",type:"button"});
  download.onclick = () => {
    const report = {
      capturedAt:new Date().toISOString(), environment, diagnostics:getSnapshot(),
      verification:"Engine events are not audible-playback verification. Listening results below are unverified human self-reports.",
      tests:Object.fromEntries(Object.entries(VOICE_TESTS).map(([mode, sample]) => [mode, {
        sample:sample.text, ...(started[mode] || {attemptedAt:null}), listenerReport:listenerFields[mode].value,
      }])), pronunciationNotes:notes.value,
    };
    const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], {type:"application/json"}));
    const link = element("a", "", {href:url,download:"swastha-voice-diagnostics.json"});
    panel.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  panel.append(download, element("p", "Kept in this page only until you download it. No automatic upload or recording. Review the file before sharing; device voice names and your optional notes are included."));
  host.append(panel);
  const voiceLabel = (voice) => voice ? `${voice.name} [${voice.lang}]` : "None available";
  const list = (node, voices) => {
    node.replaceChildren(...(voices.length ? voices.map((v) => element("li", voiceLabel(v))) : [element("li", "None available")]));
  };
  function refresh() {
    const data = getSnapshot();
    let message = "";
    if (!data.speechSynthesisAvailable || !data.utteranceAvailable) message = "Speech synthesis is not supported here. Text remains available; no playback was attempted.";
    else if (data.inventoryError) message = "The browser voice inventory could not be read. Refresh the inventory or try a supported browser. No audio success is assumed.";
    else if (!data.hindiVoices.length) message = "No compatible Hindi voice is available. Hindi/Hinglish speech cannot proceed yet. Enable a Hindi speech voice in your device speech settings (Windows speech settings on Windows), refresh this inventory and retry. New voices are detected automatically. English is never silently used for Hindi.";
    else if (!data.englishVoices.length) message = "A Hindi voice is available, but no English voice is available for mixed terms. The Hindi-only test can run; Hinglish needs both. Enable English speech, refresh and retry.";
    else message = "Compatible Hindi and English voices are listed. Use the tests and listen; voice availability is not proof of audible playback or pronunciation quality.";
    warning.textContent = message;
    live.textContent = `Playback: ${data.playback.status}. Audibility: not verified by the app.`;
    const values = {
      "Operating system":environment.os,
      "speechSynthesis available":String(data.speechSynthesisAvailable),
      "SpeechSynthesisUtterance available":String(data.utteranceAvailable),
      "Total available voices":String(data.voiceCount),
      "Selected Hindi voice":voiceLabel(data.selected.hi),
      "Selected English voice":voiceLabel(data.selected.en),
      "Selected Hinglish voices":`Hindi: ${voiceLabel(data.selected.hi)}; English: ${voiceLabel(data.selected.en)}`,
      "Current application language":data.appLanguage,
      "Configured speech/STT language":data.configuredSpeechLanguage,
      "Requested playback language":data.playback.requestedLanguage || "No playback requested",
      "Current speech language (last queued/started phrase)":data.playback.lang || "No phrase queued",
      "Current/last phrase voice":voiceLabel(data.playback.voice),
      "Application status":data.appStatus,
      "Last speech error":data.lastError ? `${data.lastError.code} (${data.lastError.at})` : "None recorded",
    };
    fields.replaceChildren(...Object.entries(values).flatMap(([key, value]) => [element("dt", key), element("dd", value)]));
    list(hindi, data.hindiVoices); list(english, data.englishVoices);
    tests.forEach((button) => { button.disabled = !data.canTest; });
    stopButton.disabled = !data.speechSynthesisAvailable;
  }
  refresh();
  return {refresh};
}

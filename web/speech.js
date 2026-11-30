// Browser Web Speech only: no cloud key, fake audio, SSML, or medical inference.
// Closed pronunciation lexicon for the app's authored Roman Hindi scaffolding.
// English words and literal source fields are deliberately not translated.
const HINDI = Object.fromEntries(`
namaste=नमस्ते main=मैं hoon=हूँ aap=आप aapke=आपके aapki=आपकी aapka=आपका aapne=आपने aapko=आपको
ki=की ka=का ke=के ko=को se=से mein=में me=में aur=और ya=या par=पर hai=है hain=हैं nahi=नहीं na=न
yeh=यह yehin=यहीं woh=वह is=इस iski=इसकी iske=इसके isko=इसको ise=इसे in=इन unka=उनका apne=अपने apni=अपनी
ho=हो hui=हुई hua=हुआ hue=हुए hoga=होगा hota=होता hoti=होती karein=करें kar=कर karna=करना karne=करने karta=करता karte=करते
sakta=सकता sakte=सकते sakti=सकती chahiye=चाहिए chahenge=चाहेंगे chahein=चाहें
samajhne=समझने samjha=समझा samajhte=समझते samjhata=समझाता samjhein=समझें samajh=समझ
madad=मदद aasaan=आसान bhasha=भाषा parchi=पर्ची dawa=दवा goli=गोली goliyan=गोलियाँ
har=हर baar=बार matra=मात्रा kitni=कितनी kitne=कितने kab=कब din=दिन tak=तक
nashte=नाश्ते nashta=नाश्ता baad=बाद pehle=पहले raat=रात khane=खाने khaane=खाने khana=खाना
khatam=खत्म hone=होने dein=दें doosri=दूसरी subah=सुबह
jaankari=जानकारी sahi=सही batayi=बताई batayein=बताएँ batao=बताओ baatein=बातें baat=बात
padhte=पढ़ते padh=पढ़ padhna=पढ़ना padhein=पढ़ें padha=पढ़ा padhi=पढ़ी
likhein=लिखें likhiye=लिखिए likha=लिखा likhi=लिखी likhne=लिखने boliye=बोलिए bolein=बोलें
saaf=साफ़ darj=दर्ज jo=जो poochhein=पूछें andaaza=अंदाज़ा lagayen=लगाएँ lagayein=लगाएँ
asli=असली shabd=शब्द shabdon=शब्दों matlab=मतलब kiya=किया gaya=गया gayi=गई gaye=गए
kya=क्या sab=सब bharose=भरोसे saath=साथ agar=अगर ab=अब bhi=भी ruk=रुक
chhooti=छूटी badalne=बदलने kaunsi=कौनसी leni=लेनी salah=सलाह de=दे
jawab=जवाब mila=मिला kuch=कुछ hissa=हिस्सा yaad=याद baaki=बाकी phir=फिर
koi=कोई poore=पूरे paya=पाया karke=करके tulna=तुलना jaanch=जाँच
aaiye=आइए liye=लिए shuru=शुरू karega=करेगा milayein=मिलाएँ milaayein=मिलाएँ
pehli=पहली dobaara=दोबारा dobara=दोबारा lein=लें le=ले lenge=लेंगे
yahaan=यहाँ isse=इससे janchein=जाँचें maine=मैंने abhi=अभी
lambi=लंबी chhota=छोटा chhoti=छोटी bhejein=भेजें pehchaan=पहचान
kripya=कृपया koshish=कोशिश neeche=नीचे band=बंद mujhe=मुझे
sunein=सुनें awaaz=आवाज़ aazmayein=आज़माएँ dekhein=देखें
haan=हाँ theek=ठीक thik=ठीक achha=अच्छा shukriya=शुक्रिया dhanyavaad=धन्यवाद chaliye=चलिए zaroor=ज़रूर
ek=एक naam=नाम zaroorat=ज़रूरत samay=समय sawaal=सवाल to=तो dikhayi=दिखाई
`.trim().split(/\s+/).filter((pair) => pair.includes("=")).map((pair) => pair.split("=")));

function romanHindi(text) {
  return text.replace(/Swastha Saathi/g, "स्वस्थ साथी")
    .replace(/\bek-ek\b/gi, "एक एक")
    .replace(/[A-Za-z]+(?:-[A-Za-z]+)*/g, (word) => HINDI[word.toLowerCase()] || word)
    // A Hindi reduplication such as ek-ek should not create an English dash pause.
    .replace(/(?<=[\u0900-\u097f])-(?=[\u0900-\u097f])/g, " ");
}

export function normalizeSpeech(text) {
  if (typeof text !== "string") return "";
  return text.normalize("NFC").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\u200b\ufeff]/g, "")
    .replace(/\s+/g, " ").trim();
}

export function hinglishSpeech(text, medicine = "", sourceValues = []) {
  if (typeof text !== "string") return "";
  // Preserve the exact medicine name and quoted unknown instructions. Never
  // transliterate arbitrary prescription content, units, decimals or acronyms.
  const protect = (part) => part.split(/(“[^”]*”)/gu)
    .map((piece) => piece.startsWith("“") ? piece : romanHindi(piece)).join("");
  const literals = [medicine, ...sourceValues.filter((value) => typeof value === "string" && value)
    .map((value) => `“${value}”`)].filter(Boolean).sort((a, b) => b.length - a.length);
  // Exact source literals also protect fields containing their own quote marks.
  let parts = [{text, literal:false}];
  for (const literal of literals) {
    parts = parts.flatMap((part) => part.literal ? [part] : part.text.split(literal)
      .flatMap((piece, index) => [...(index ? [{text:literal,literal:true}] : []), {text:piece,literal:false}]));
  }
  return normalizeSpeech(parts.map((part) => part.literal ? part.text : protect(part.text)).join(""));
}

export function speechPlan(text, locale = "hi-IN") {
  const clean = normalizeSpeech(text);
  if (!clean) return [];
  const tokens = clean.match(/[\p{L}\p{M}\p{N}]+(?:[-’'][\p{L}\p{M}\p{N}]+)*|[^\p{L}\p{M}\p{N}]+/gu) || [];
  const language = (token) => /[\u0900-\u097f]/u.test(token) ? "hi-IN" : /[A-Za-z]/.test(token) ? "en-IN" : null;
  const runs = [];
  for (let i = 0; i < tokens.length; i++) {
    let lang = language(tokens[i]);
    // Keep dose numbers with their following unit rather than with the label.
    if (!lang && /[0-9]/.test(tokens[i])) {
      lang = tokens.slice(i + 1).map(language).find(Boolean);
    }
    lang ||= runs.at(-1)?.lang || tokens.slice(i + 1).map(language).find(Boolean) || locale;
    if (runs.at(-1)?.lang === lang) runs.at(-1).text += tokens[i];
    else runs.push({lang, text: tokens[i]});
  }
  // Coalesce phrases, not individual words. Bound utterance length to avoid
  // browser long-utterance stalls without adding arbitrary silence/timers.
  return runs.flatMap((run) => {
    const parts = []; let chunk = "";
    for (const word of run.text.trim().split(/\s+/)) {
      if (chunk && chunk.length + word.length > 220) { parts.push({lang:run.lang,text:chunk}); chunk = ""; }
      chunk += (chunk ? " " : "") + word;
    }
    if (chunk) parts.push({lang:run.lang,text:chunk});
    return parts;
  }).filter((run) => /[\p{L}\p{N}]/u.test(run.text));
}

export function matchingVoices(synth, locale) {
  const normalize = (value) => String(value || "").toLowerCase().replaceAll("_", "-");
  const base = normalize(locale).split("-")[0];
  try {
    return Array.from(synth?.getVoices() || [])
      .filter((voice) => normalize(voice.lang).split("-")[0] === base)
      .sort((a, b) => Number(normalize(b.lang) === normalize(locale)) - Number(normalize(a.lang) === normalize(locale)));
  } catch { return []; }
}

export function createSpeechPlayer({synth, Utterance, chooseVoice, onState, onError, onWaiting,
  voiceWait = 6000, startTimeout = 8000, endTimeout = 45000, onEvent = () => {}}) {
  // Optional metadata-only observation; diagnostics must never affect synthesis.
  const emit = (event) => { try { onEvent(event); } catch { /* observer isolation */ } };
  let version = 0, timer, waitingCancel, active;
  const stop = () => {
    ++version; clearTimeout(timer); waitingCancel?.(); waitingCancel = null;
    active = null;
    try { synth.cancel(); } catch { /* Text and future attempts remain usable. */ }
    emit({status:"stopped"});
  };
  const voicesReady = (locales, token) => new Promise((resolve) => {
    let done = false, waitTimer;
    const finish = (value) => {
      if (done) return;
      done = true; clearTimeout(waitTimer);
      synth.removeEventListener?.("voiceschanged", check);
      if (waitingCancel === cancel) waitingCancel = null;
      resolve(value);
    };
    const check = () => {
      if (token !== version) return finish(false);
      if (locales.every((locale) => chooseVoice(locale))) finish(true);
    };
    const cancel = () => finish(false);
    waitingCancel = cancel;
    synth.addEventListener?.("voiceschanged", check);
    waitTimer = setTimeout(() => finish(locales.every((locale) => !!chooseVoice(locale))), voiceWait);
    check();
  });
  return {
    stop,
    async speak(text, locale) {
      stop(); const token = version;
      emit({status:"preparing", requestedLanguage:locale});
      const queue = speechPlan(text, locale);
      const fail = (code) => {
        if (version !== token) return;
        stop(); emit({status:"error", error:code}); onError(code); onState("error");
      };
      if (!queue.length) { fail("empty-text"); return; }
      const required = [...new Set(queue.map((item) => item.lang))];
      if (required.some((lang) => !chooseVoice(lang))) {
        emit({status:"waiting-for-voices", requiredLanguages:required});
        onWaiting();
        if (!await voicesReady(required, token)) {
          if (version === token) fail("voice-unavailable");
          return;
        }
      }
      if (token !== version) return;
      const next = () => {
        if (token !== version) return;
        clearTimeout(timer);
        const item = queue.shift();
        if (!item) { active = null; emit({status:"engine-ended"}); onState("ready"); return; }
        // Re-resolve for every phrase: selected voices can change/disappear.
        const voice = chooseVoice(item.lang);
        if (!voice) { fail("voice-unavailable"); return; }
        let utterance;
        try { utterance = new Utterance(item.text); } catch { fail("synthesis-failed"); return; }
        active = utterance; // Retain native utterance until end/cancel.
        utterance.lang = item.lang; utterance.voice = voice;
        utterance.rate = 1; utterance.pitch = 1; utterance.volume = 1;
        let settled = false, started = false;
        const current = () => token === version && active === utterance && !settled;
        utterance.onstart = () => {
          if (!current()) return;
          started = true;
          emit({status:"speaking", lang:item.lang, voice:{name:voice.name, lang:voice.lang, voiceURI:voice.voiceURI}});
          onState("speaking"); clearTimeout(timer);
          timer = setTimeout(() => fail("end-timeout"), endTimeout);
        };
        utterance.onend = () => {
          if (!current()) return;
          if (!started) { fail("empty-output"); return; }
          settled = true; next();
        };
        utterance.onerror = (event) => {
          if (!current()) return;
          settled = true; fail(event?.error || "synthesis-failed");
        };
        timer = setTimeout(() => fail("start-timeout"), startTimeout);
        try {
          // A paused global synthesizer otherwise queues indefinitely in silence.
          if (synth.paused) synth.resume();
          emit({status:"queued", lang:item.lang, voice:{name:voice.name, lang:voice.lang, voiceURI:voice.voiceURI}});
          synth.speak(utterance);
        } catch { fail("synthesis-failed"); }
      };
      next();
    },
  };
}

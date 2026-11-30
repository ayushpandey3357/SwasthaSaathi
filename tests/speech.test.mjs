// Deterministic contract tests using a synthetic SpeechSynthesis adapter.
// No generated waveform, audible pronunciation or OS output is certified here.
import test from 'node:test';
import assert from 'node:assert/strict';
import {setTimeout as delay} from 'node:timers/promises';
import {hinglishSpeech, normalizeSpeech, speechPlan, matchingVoices, createSpeechPlayer} from '../web/speech.js';

const voices = [{name:'Hindi',lang:'hi_IN',voiceURI:'hi'}, {name:'English',lang:'en-IN',voiceURI:'en'}];
function fixture(options = {}) {
  const synth = Object.assign(new EventTarget(), {
    list:[...voices], calls:[], canceled:0, resumes:0, paused:false,
    getVoices(){return this.list}, cancel(){this.canceled++}, resume(){this.paused=false;this.resumes++},
    speak(u){this.calls.push(u)},
  });
  const states=[], errors=[], waits=[];
  const player=createSpeechPlayer({synth,Utterance:class {constructor(text){this.text=text}},
    chooseVoice:lang=>matchingVoices(synth,lang)[0],onState:x=>states.push(x),onError:x=>errors.push(x),
    onWaiting:()=>waits.push(true),voiceWait:40,startTimeout:25,endTimeout:30,...options});
  return {synth,states,errors,waits,player};
}
function finish(u) {u.onstart();u.onend();}

test('NFC and whitespace normalization retain Devanagari marks, numbers and meaning',()=>{
  assert.equal(normalizeSpeech('  नमस्ते\n\t1 गोली\u200b\0  '),'नमस्ते 1 गोली');
  assert.equal(normalizeSpeech(null),'');
});
test('mixed Hindi scaffolding is respelled, NOT translated into pure Hindi',()=>{
  const text=hinglishSpeech('Namaste! Main aapki prescription ki instructions ko confirm kar sakta hoon. Doctor ya pharmacist se poochhein.');
  assert.equal(text,'नमस्ते! मैं आपकी prescription की instructions को confirm कर सकता हूँ. Doctor या pharmacist से पूछें.');
  assert(!/[A-Za-z]+/.test(hinglishSpeech('Nashte ke baad aur raat ke khane ke baad 5 din')));
});
test('common conversational Hinglish expressions retain wording with Hindi pronunciation spelling',()=>{
  assert.equal(hinglishSpeech('Theek hai, dobara batayein. Haan, samajh gaya. Shukriya.'),
    'ठीक है, दोबारा बताएँ. हाँ, समझ गया. शुक्रिया.');
});
test('medicine name, unknown quoted instructions, units, decimals and acronyms are preserved',()=>{
  const text=hinglishSpeech('Dawa ka naam: Main IN 5 mg\nKab: “kal 0.5 mL PRN / SOS”', 'Main IN 5 mg');
  assert.equal(text,'दवा का नाम: Main IN 5 mg कब: “kal 0.5 mL PRN / SOS”');
  assert.equal(hinglishSpeech('नमस्ते, dose 0.5 mg'), 'नमस्ते, dose 0.5 mg');
  assert.equal(hinglishSpeech('Kab: “kal” Main in 0.5 mg”', '', ['kal” Main in 0.5 mg']), 'कब: “kal” Main in 0.5 mg”');
});
test('hyphenated English stays English; Hindi reduplication has no dash pause',()=>{
  assert.equal(hinglishSpeech('Confirm ki hui baatein ek-ek karke; optional check-in, rules-based check.'),
    'Confirm की हुई बातें एक एक करके; optional check-in, rules-based check.');
});
test('Hindi and English phrase runs coalesce without word-by-word queueing',()=>{
  assert.deepEqual(speechPlan('आपकी prescription instructions के लिए doctor या pharmacist से पूछें.'),[
    {lang:'hi-IN',text:'आपकी'},{lang:'en-IN',text:'prescription instructions'},
    {lang:'hi-IN',text:'के लिए'},{lang:'en-IN',text:'doctor'},
    {lang:'hi-IN',text:'या'},{lang:'en-IN',text:'pharmacist'}, {lang:'hi-IN',text:'से पूछें.'},
  ]);
});
test('number and unit stay together in the English technical phrase',()=>{
  assert.deepEqual(speechPlan('मात्रा: 1 capsule दिन में 2 बार'),[
    {lang:'hi-IN',text:'मात्रा:'}, {lang:'en-IN',text:'1 capsule'}, {lang:'hi-IN',text:'दिन में 2 बार'},
  ]);
});
test('long phrases bounded, empty and punctuation-only output do not synthesize',()=>{
  assert(speechPlan('word '.repeat(300),'en-IN').every(x=>x.text.length<=220));
  assert.deepEqual(speechPlan(' \n '),[]);assert.deepEqual(speechPlan('...'),[]);
});
test('voice matching accepts hi_IN and never silently substitutes English for Hindi',()=>{
  const {synth}=fixture();assert.equal(matchingVoices(synth,'hi-IN')[0].voiceURI,'hi');
  synth.list=voices.slice(1);assert.deepEqual(matchingVoices(synth,'hi-IN'),[]);
});
test('Hindi reaches native utterance with correct voice, volume, rate and start/end lifecycle',async()=>{
  const f=fixture();await f.player.speak('नमस्ते। आपकी पर्ची यहाँ है।','hi-IN');
  const u=f.synth.calls[0];assert.match(u.text,/नमस्ते/);assert.equal(u.lang,'hi-IN');assert.equal(u.voice.voiceURI,'hi');
  assert.equal(u.volume,1);assert.equal(u.rate,1);finish(u);
  assert.deepEqual(f.states,['speaking','ready']);assert.deepEqual(f.errors,[]);f.player.stop();
});
test('mixed chunks select corresponding voices with no added inter-phrase delay',async()=>{
  const f=fixture();await f.player.speak('नमस्ते doctor जी','hi-IN');
  finish(f.synth.calls[0]);assert.equal(f.synth.calls.length,2);assert.equal(f.synth.calls[1].voice.voiceURI,'en');
  finish(f.synth.calls[1]);assert.equal(f.synth.calls[2].voice.voiceURI,'hi');finish(f.synth.calls[2]);f.player.stop();
});
test('late voiceschanged wakes pending Hindi playback; wait is canceled by stop',async()=>{
  const f=fixture();f.synth.list=[];const pending=f.player.speak('नमस्ते','hi-IN');assert.equal(f.synth.calls.length,0);
  f.synth.list=voices;f.synth.dispatchEvent(new Event('voiceschanged'));await pending;assert.equal(f.synth.calls.length,1);
  f.player.stop();f.synth.list=[];const canceled=f.player.speak('नमस्ते','hi-IN');f.player.stop();
  f.synth.list=voices;f.synth.dispatchEvent(new Event('voiceschanged'));await canceled;assert.equal(f.synth.calls.length,1);
});
test('missing voice fails honestly, no default English fallback',async()=>{
  const f=fixture();f.synth.list=voices.slice(1);await f.player.speak('नमस्ते','hi-IN');
  assert.equal(f.synth.calls.length,0);assert.deepEqual(f.errors,['voice-unavailable']);
});
test('paused speech engine resumes before speaking',async()=>{
  const f=fixture();f.synth.paused=true;await f.player.speak('नमस्ते','hi-IN');assert.equal(f.synth.resumes,1);
  finish(f.synth.calls[0]);f.player.stop();
});
test('empty response is an error, not successful playback',async()=>{
  const f=fixture();await f.player.speak('','hi-IN');assert.deepEqual(f.errors,['empty-text']);assert.equal(f.synth.calls.length,0);
});
test('empty engine lifecycle (end without start) is not accepted as playback',async()=>{
  const f=fixture();await f.player.speak('नमस्ते','hi-IN');f.synth.calls[0].onend();assert.deepEqual(f.errors,['empty-output']);
});
for(const code of ['not-allowed','audio-busy','synthesis-failed','language-unavailable','voice-unavailable','network']) {
  test(`native ${code} error restores error state and allows manual retry`,async()=>{
    const f=fixture();await f.player.speak('नमस्ते','hi-IN');f.synth.calls[0].onerror({error:code});
    assert.deepEqual(f.errors,[code]);await f.player.speak('नमस्ते','hi-IN');finish(f.synth.calls[1]);assert.equal(f.states.at(-1),'ready');f.player.stop();
  });
}
test('synchronous browser speak rejection is handled',async()=>{
  const f=fixture();f.synth.speak=()=>{throw new Error('blocked')};await f.player.speak('नमस्ते','hi-IN');assert.deepEqual(f.errors,['synthesis-failed']);
});
test('no-start and no-end watchdogs restore controls',async()=>{
  const f=fixture();await f.player.speak('नमस्ते','hi-IN');await delay(40);assert.deepEqual(f.errors,['start-timeout']);
  await f.player.speak('नमस्ते','hi-IN');f.synth.calls[1].onstart();await delay(45);assert.equal(f.errors.at(-1),'end-timeout');
});
test('English → Hindi → Hinglish → Hindi → English: old callbacks cannot drain new queue',async()=>{
  const f=fixture();
  for(const [text,locale,voice] of [['Hello','en-IN','en'],['नमस्ते','hi-IN','hi'],['नमस्ते doctor','hi-IN','hi'],['नमस्ते','hi-IN','hi'],['Hello','en-IN','en']]) {
    const old=f.synth.calls.at(-1);await f.player.speak(text,locale);const u=f.synth.calls.at(-1);
    assert.equal(u.voice.voiceURI,voice);const count=f.synth.calls.length;
    old?.onend?.();old?.onerror?.({error:'canceled'});old?.onstart?.();assert.equal(f.synth.calls.length,count);
  }
  finish(f.synth.calls.at(-1));assert.deepEqual(f.errors,[]);f.player.stop();
});
test('duplicate end callbacks never skip or duplicate a phrase',async()=>{
  const f=fixture();await f.player.speak('नमस्ते doctor जी','hi-IN');const first=f.synth.calls[0];finish(first);first.onend();
  assert.equal(f.synth.calls.length,2);finish(f.synth.calls[1]);finish(f.synth.calls[2]);f.player.stop();
});

test('diagnostic observation is metadata-only, with no utterance or prescription text',async()=>{
  const events=[];const f=fixture({onEvent:e=>events.push(e)});
  await f.player.speak('PRIVATE SOURCE TEXT','en-IN');finish(f.synth.calls[0]);
  assert(events.some(e=>e.status==='queued' && e.lang==='en-IN'));
  assert(events.some(e=>e.status==='speaking'));
  assert.equal(events.at(-1).status,'engine-ended');
  assert(!JSON.stringify(events).includes('PRIVATE SOURCE TEXT'));f.player.stop();
});
test('diagnostics observer cannot break the existing speech player',async()=>{
  const f=fixture({onEvent:()=>{throw new Error('diagnostic UI failed')}});
  await f.player.speak('नमस्ते','hi-IN');finish(f.synth.calls[0]);assert.equal(f.states.at(-1),'ready');f.player.stop();
});

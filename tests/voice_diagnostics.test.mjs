// Unit cases use synthetic UA strings; they are NOT Windows execution evidence.
import test from 'node:test';
import assert from 'node:assert/strict';
import {VOICE_TESTS, browserEnvironment} from '../web/voice-diagnostics.js';
import {speechPlan} from '../web/speech.js';
test('browser identification distinguishes Chrome, Edge and headless Linux without inferring Windows version',()=>{
  const windows='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36';
  assert.equal(browserEnvironment({userAgent:windows}).browser,'Chrome 131.0.0.0');
  assert.match(browserEnvironment({userAgent:windows}).os,/Windows/);
  assert.equal(browserEnvironment({userAgent:windows+' Edg/131.0.1.0'}).browser,'Microsoft Edge 131.0.1.0');
  assert.match(browserEnvironment({userAgent:'Linux HeadlessChrome/158.0.0.0'}).browser,/Headless Chromium/);
});
test('Hindi test is genuinely Hindi-only; mixed sample preserves names, terminology and dosage units',()=>{
  assert.deepEqual(new Set(speechPlan(VOICE_TESTS.hi.text).map(x=>x.lang)),new Set(['hi-IN']));
  const mixed=VOICE_TESTS.mix.text;
  for(const text of ['Demo Tablet A','Sample Capsule B','prescription','dosage units','1 tablet','5 mg','0.5 mL']) assert(mixed.includes(text));
  assert.deepEqual(new Set(speechPlan(mixed).map(x=>x.lang)),new Set(['hi-IN','en-IN']));
  assert.match(mixed,/सलाह नहीं/);
});

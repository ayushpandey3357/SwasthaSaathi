"""Unmocked browser capability/playback probe. NOT an audible-quality sign-off.
Run against a running app. Writes browser voice inventory and native event logs.
Requires installed Playwright browser (or CHROMIUM_PATH). No sample audio injected.
"""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_support import launch_browser

BASE = os.getenv('BASE_URL', 'http://localhost:8000')
OUT = Path(__file__).resolve().parents[1] / '.cache/evidence/voice-quality'
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser=launch_browser(p)
    context=browser.new_context()
    # Instrument real native calls without replacing the engine or emitting events.
    context.add_init_script("""
      window.nativeSpeechEvents=[];
      if(window.speechSynthesis){
        const nativeSpeak=speechSynthesis.speak.bind(speechSynthesis);
        speechSynthesis.speak=(u)=>{
          for(const name of ['start','end','error'])u.addEventListener(name,(e)=>{
            window.nativeSpeechEvents.push({event:name,lang:u.lang,error:e.error||null});
          });
          return nativeSpeak(u);
        };
      }
    """)
    page=context.new_page();page.goto(BASE);page.locator('#auto-speak').uncheck()
    page.wait_for_timeout(1800)
    result=page.evaluate("""()=>({user_agent:navigator.userAgent,secure:isSecureContext,
      synthesis_api:!!window.speechSynthesis,utterance_api:!!window.SpeechSynthesisUtterance,
      voices:window.speechSynthesis? speechSynthesis.getVoices().map(v=>({name:v.name,lang:v.lang,local:v.localService})):[]})""")
    result['modes']=[]
    for mode in ('en','hi','mix'):
        page.locator(f'[data-lang="{mode}"]').click()
        page.evaluate('window.nativeSpeechEvents=[]')
        page.locator('#test-voice').click()
        # Bounded observation; a complete native event sequence is still NOT proof
        # that a human heard sound (muted/absent speakers cannot be detected here).
        page.wait_for_timeout(6800)
        result['modes'].append({'mode':mode,'state':page.locator('#state').get_attribute('data-state'),
          'note':page.locator('#audio-note').inner_text(),'native_events':page.evaluate('window.nativeSpeechEvents')})
        page.locator('#stop-audio').click()
    result['audible_playback']='NOT VERIFIED — no human listening or physical audio capture'
    result['blocker']='No installed/enumerated voices' if not result['voices'] else 'Requires real-device listening/sign-off'
    (OUT / 'final-real-browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    browser.close()

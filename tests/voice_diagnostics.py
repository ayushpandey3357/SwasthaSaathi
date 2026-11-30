"""Developer-panel acceptance. Native-event adapter cases are explicitly simulated.
Separately observe the unmodified Linux Chromium voice inventory, never call 112.
Start VOICE_DIAGNOSTICS=1 server on 8002; default server on 8000.
"""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from browser_support import launch_browser

BASE=os.getenv('DIAGNOSTICS_URL','http://localhost:8002')
NORMAL=os.getenv('BASE_URL','http://localhost:8000')
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.cache/evidence/voice-diagnostics';OUT.mkdir(parents=True,exist_ok=True)
ADAPTER="""
localStorage.setItem('ss-language','en');
localStorage.setItem('ss-voices',JSON.stringify({hi:'gone-voice'}));
window.spoken=[];window.fail='';window.voiceThrows=false;
window.voices=[{name:'English Test',lang:'en-IN',voiceURI:'en-test'},
{name:'Compatible Hindi',lang:'hi_IN',voiceURI:'hi-test'}];
window.synth=Object.assign(new EventTarget(),{
 getVoices(){if(window.voiceThrows)throw new Error('unavailable');return window.voices},cancel(){},
 speak(u){window.spoken.push({text:u.text,lang:u.lang,voice:u.voice.voiceURI});queueMicrotask(()=>{
   if(window.fail){u.onerror({error:window.fail});return;}u.onstart();u.onend();
 })}
});
Object.defineProperty(window,'speechSynthesis',{value:window.synth,configurable:true});
Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {constructor(text){this.text=text}},configurable:true});
"""
with sync_playwright() as p:
    browser=launch_browser(p)
    context=browser.new_context();context.add_init_script(ADAPTER)
    page=context.new_page();requests=[]
    page.on('request',lambda r:requests.append(r.url))
    page.goto(NORMAL+'/?voiceDiagnostics=1');page.wait_for_timeout(250)
    expect(page.locator('#voice-diagnostics')).to_have_count(0)
    assert not any('/voice-diagnostics.js' in url for url in requests)
    context.close()
    print('PASS development gate: default/query-string requests have no diagnostics DOM/module loading')

    context=browser.new_context(viewport={'width':390,'height':950})
    context.add_init_script(ADAPTER)
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(BASE);expect(page.locator('#voice-diagnostics')).to_have_count(1)
    page.locator('#voice-diagnostics > summary').click();page.locator('#auto-speak').uncheck()
    fields=page.locator('#diagnostic-fields')
    expect(fields).to_contain_text('Compatible Hindi [hi_IN]')
    expect(fields).to_contain_text('English Test [en-IN]')
    expect(page.locator('#diagnostic-hindi-voices li')).to_have_count(1)
    expect(page.locator('#diagnostic-warning')).to_contain_text('not proof')
    for mode in ('en','hi','mix'):
        page.evaluate('window.spoken=[]')
        page.locator('#diagnostic-test-'+mode).click()
        expect(page.locator('#diagnostic-status')).to_contain_text('engine-ended')
        data=page.evaluate('window.spoken')
        if mode=='en':assert {x['lang'] for x in data}=={'en-IN'}
        elif mode=='hi':assert {x['voice'] for x in data}=={'hi-test'}
        else:
            assert {x['lang'] for x in data}=={'hi-IN','en-IN'}
            rendered=' '.join(x['text'] for x in data)
            assert 'Demo Tablet A' in rendered and '0.5 mL' in rendered and '1 tablet' in rendered
            assert 'dosage units' in rendered and 'दवा लेने की सलाह नहीं' in rendered
        expect(page.locator('#diagnostic-status')).to_contain_text('not verified')
        expect(page.locator('#diagnostic-heard-'+mode)).to_have_value('not-verified')
        assert page.locator('html').get_attribute('lang')=='en'
    print('PASS SIMULATED tests use the existing player; pure Hindi and bilingual voices/units/names routed, no language-state mutation or audible-success claim')

    page.evaluate("window.fail='not-allowed'")
    page.locator('#diagnostic-test-hi').click();expect(fields).to_contain_text('not-allowed')
    expect(page.locator('#diagnostic-status')).to_contain_text('error')
    page.evaluate("window.fail='';window.voices=[];window.synth.dispatchEvent(new Event('voiceschanged'))")
    expect(page.locator('#diagnostic-warning')).to_contain_text('No compatible Hindi voice')
    page.locator('#diagnostic-test-hi').click()
    expect(page.locator('#diagnostic-status')).to_contain_text('waiting-for-voices')
    page.evaluate("window.voices=[{name:'New Hindi',lang:'hi',voiceURI:'hi-new'}];window.synth.dispatchEvent(new Event('voiceschanged'))")
    expect(page.locator('#diagnostic-status')).to_contain_text('engine-ended')
    expect(fields).to_contain_text('New Hindi [hi]')
    expect(page.locator('#diagnostic-warning')).to_contain_text('no English voice')
    # Last error is intentionally retained for diagnosis even after successful engine events.
    expect(fields).to_contain_text('not-allowed')
    page.evaluate('window.voiceThrows=true')
    page.locator('#diagnostic-refresh').click()
    expect(page.locator('#diagnostic-warning')).to_contain_text('inventory could not be read')
    page.evaluate('window.voiceThrows=false')
    page.locator('#diagnostic-refresh').click()
    page.locator('#manual').click();page.locator('#rx-medicine').fill('TEST-PRIVATE-NOT-PATIENT')
    page.locator('#diagnostic-notes').fill('Listen for a gap before dosage units.')
    with page.expect_download() as download:
        page.locator('#diagnostic-download').click()
    download.value.save_as(str(OUT/'synthetic-export.json'))
    export=json.loads((OUT/'synthetic-export.json').read_text())
    assert 'TEST-PRIVATE-NOT-PATIENT' not in json.dumps(export)
    assert export['tests']['hi']['listenerReport']=='not-verified'
    assert export['diagnostics']['lastError']['code']=='not-allowed'
    assert export['tests']['hi']['attemptedAt']
    for width in (320,768,1280):
        page.set_viewport_size({'width':width,'height':950})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors
    context.close()
    print('PASS SIMULATED late compatible Hindi recovery, native error visibility/history, enumeration failure, private-text-free export, responsive layout and optional axe audit')

    context=browser.new_context();context.add_init_script(ADAPTER)
    context.add_init_script("Object.defineProperty(window,'speechSynthesis',{value:undefined,configurable:true})")
    page=context.new_page();page.goto(BASE)
    page.locator('#voice-diagnostics > summary').click()
    expect(page.locator('#diagnostic-warning')).to_contain_text('not supported')
    expect(page.locator('#diagnostic-test-hi')).to_be_disabled()
    expect(page.locator('#chat-input')).to_be_enabled()
    context.close()
    print('PASS unsupported synthesis is explicit; diagnostic tests disabled, main text input usable')

    axe=ROOT/'.cache/qa/node_modules/axe-core/axe.min.js'
    if axe.exists():
        context=browser.new_context(bypass_csp=True);context.add_init_script(ADAPTER)
        page=context.new_page();page.goto(BASE)
        page.locator('#voice-diagnostics > summary').click()
        page.add_script_tag(path=str(axe))
        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})")
        (OUT/'axe.json').write_text(json.dumps(result,indent=2))
        assert not result['violations'],[(v['id'],v['impact']) for v in result['violations']]
        context.close()
        print('PASS development-panel axe audit: zero detected violations (CSP bypass for audit injection only)')

    # Actual Linux browser with real synthesis APIs: no adapter and no UA spoofing.
    context=browser.new_context();page=context.new_page();page.goto(BASE)
    page.locator('#voice-diagnostics > summary').click();page.locator('#auto-speak').uncheck()
    native=page.evaluate("()=>({ua:navigator.userAgent,voices:speechSynthesis.getVoices().map(v=>({name:v.name,lang:v.lang}))})")
    native['platform']='Linux sandbox, NOT Windows validation'
    for mode in ('en','hi','mix'):
        page.locator('#diagnostic-test-'+mode).click()
        page.wait_for_timeout(6800)
        native[mode]={'status':page.locator('#diagnostic-status').inner_text(),'fields':page.locator('#diagnostic-fields').inner_text()}
        page.locator('#diagnostic-stop').click()
    page.locator('#voice-diagnostics').screenshot(path=str(OUT/'real-linux-panel.png'))
    native['audible_result']='NOT VERIFIED: no human listening or physical capture'
    (OUT/'real-linux-browser.json').write_text(json.dumps(native,ensure_ascii=False,indent=2))
    print('OBSERVED real Linux Chromium voices:',native['voices'])
    print('NOT VERIFIED: Windows Chrome, physical Hindi audio and Hinglish naturalness. No emergency calls made.')
    context.close();browser.close()

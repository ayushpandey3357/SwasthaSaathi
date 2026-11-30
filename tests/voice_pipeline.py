"""Real browser + actual API language flows, SYNTHETIC native speech adapter.
These assertions cannot certify audio generation, speakers or pronunciation.
"""
import os
from playwright.sync_api import expect, sync_playwright
from browser_support import launch_browser

BASE = os.getenv('BASE_URL', 'http://localhost:8000')
ADAPTER = """
localStorage.setItem('ss-language','en');
window.spoken=[];window.utterances=[];window.events=[];window.hold=false;window.ttsError='';window.throwTTS=false;
window.voices=[{name:'English',lang:'en-IN',voiceURI:'en-1'},
 {name:'English Two',lang:'en-GB',voiceURI:'en-2'},{name:'Hindi',lang:'hi-IN',voiceURI:'hi-1'}];
const synth=new EventTarget();
Object.assign(synth,{paused:false,resumes:0,cancels:0,
 getVoices(){return window.voices},cancel(){this.cancels++},resume(){this.paused=false;this.resumes++},
 speak(u){
   if(window.throwTTS)throw new Error('browser playback failed');
   window.utterances.push(u);window.spoken.push({text:u.text,lang:u.lang,voice:u.voice.voiceURI});
   queueMicrotask(()=>{
     if(window.ttsError){u.onerror?.({error:window.ttsError});return;}
     window.events.push('start');u.onstart?.();
     if(!window.hold){window.events.push('end');u.onend?.();}
   });
 }
});
window.synth=synth;
Object.defineProperty(window,'speechSynthesis',{value:synth,configurable:true});
Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {constructor(text){this.text=text}},configurable:true});
"""

with sync_playwright() as p:
    browser=launch_browser(p)
    context=browser.new_context(viewport={'width':390,'height':950});context.add_init_script(ADAPTER)
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(BASE);page.locator('#auto-speak').uncheck()
    for mode in ('en','hi','mix','hi','en','mix','en','hi'):
        page.locator(f'[data-lang="{mode}"]').click()
        page.evaluate('window.spoken=[];window.events=[]')
        page.locator('#test-voice').click()
        page.wait_for_function('()=>window.events.includes("end")')
        expect(page.locator('#state')).to_have_attribute('data-state','ready')
        spoken=page.evaluate('window.spoken')
        if mode=='en':
            assert all(x['lang']=='en-IN' and x['voice']=='en-1' for x in spoken)
        elif mode=='hi':
            assert all(x['lang']=='hi-IN' and x['voice']=='hi-1' for x in spoken)
            assert 'नमस्ते' in ''.join(x['text'] for x in spoken)
        else:
            assert {x['lang'] for x in spoken}=={'hi-IN','en-IN'}
            assert 'prescription' in ' '.join(x['text'] for x in spoken)
            assert 'नमस्ते' in ' '.join(x['text'] for x in spoken)
        expect(page.locator('#audio-note')).to_be_empty()
    print('PASS SIMULATED TTS: English → Hindi, Hinglish → Hindi, Hindi → English and repeated switches select fresh language/voices; Hindi utterance start/end events, not audible output')

    # Real Hindi API responses remain readable over consecutive turns.
    page.locator('#demo').click();page.locator('#confirm').click()
    expect(page.locator('#log')).to_contain_text('आपने पर्ची')
    for text in ('कितने दिन','कितनी बार','नाश्ते से पहले','how long'):
        page.locator('#chat-input').fill(text);page.locator('#chat-input').press('Enter')
        expect(page.locator('#chat-input')).to_be_enabled()
        page.evaluate('window.spoken=[]')
        page.locator('#log .entry.assistant').last.locator('button').click()
        page.wait_for_function('()=>window.spoken.length>0')
        expect(page.locator('#state')).to_have_attribute('data-state','ready')
        assert any(x['lang']=='hi-IN' for x in page.evaluate('window.spoken'))
    assert page.locator('#log .entry.assistant').last.get_attribute('lang')=='hi'
    page.locator('[data-lang="mix"]').click();expect(page.locator('#chat-input')).to_be_enabled()
    page.locator('#technical-voice').select_option('en-2')
    page.evaluate('window.spoken=[]')
    page.locator('#log .entry.assistant').last.locator('button').click()
    expect(page.locator('#state')).to_have_attribute('data-state','ready')
    spoken=page.evaluate('window.spoken')
    assert any(x['voice']=='en-2' and 'Demo Tablet A' in x['text'] for x in spoken)
    assert any('नाश्ते के बाद' in x['text'] for x in spoken)
    assert any('Confirm' in x['text'] for x in spoken) # Not pure-Hindi replacement.
    print('PASS real API Hindi multi-turn transcripts + SIMULATED language-aware medicine/English-term routing and independent technical voice preference')

    # Old native callbacks must not resume a canceled mixed-language queue.
    page.evaluate('window.hold=true;window.spoken=[]')
    page.locator('#read-welcome').click()
    expect(page.locator('#state')).to_have_attribute('data-state','speaking')
    page.evaluate('window.stale=window.utterances.at(-1)')
    page.locator('[data-lang="en"]').click();expect(page.locator('#chat-input')).to_be_enabled()
    page.locator('#read-welcome').click()
    before=page.evaluate('window.spoken.length')
    page.evaluate("window.stale.onend();window.stale.onerror({error:'canceled'});window.stale.onstart()")
    assert page.evaluate('window.spoken.length')==before
    expect(page.locator('#state')).to_have_attribute('data-state','speaking')
    page.locator('#stop-audio').click();expect(page.locator('#state')).to_have_attribute('data-state','ready')
    page.evaluate('window.hold=false;window.synth.paused=true')
    page.locator('#read-welcome').click();expect(page.locator('#state')).to_have_attribute('data-state','ready')
    assert page.evaluate('window.synth.resumes')>0
    print('PASS SIMULATED paused-engine recovery and canceled late callback isolation while switching languages')

    for code in ('not-allowed','synthesis-failed','audio-busy','network'):
        page.evaluate('(code)=>window.ttsError=code',code)
        page.locator('#read-welcome').click()
        expect(page.locator('#state')).to_have_attribute('data-state','error')
        expect(page.locator('#audio-note')).not_to_be_empty()
        if code=='not-allowed':expect(page.locator('#audio-note')).to_contain_text('blocked')
        page.evaluate("window.ttsError=''")
        page.locator('#read-welcome').click();expect(page.locator('#state')).to_have_attribute('data-state','ready')
    page.evaluate('window.throwTTS=true');page.locator('#read-welcome').click()
    expect(page.locator('#state')).to_have_attribute('data-state','error')
    expect(page.locator('#chat-input')).to_be_enabled()
    page.evaluate('window.throwTTS=false')
    assert not errors,errors
    context.close()
    print('PASS SIMULATED TTS provider/network/device/autoplay errors, synchronous browser rejection and manual retry; typed flow survives')

    # Exceeds the former fixed 1.2-second voice-list wait, no refresh needed.
    context=browser.new_context();context.add_init_script(ADAPTER)
    context.add_init_script("localStorage.setItem('ss-language','hi');window.voices=[]")
    page=context.new_page();page.goto(BASE);page.locator('#auto-speak').uncheck()
    page.locator('#read-welcome').click();page.wait_for_timeout(1800)
    assert page.evaluate('window.spoken.length')==0
    page.evaluate("window.voices=[{name:'Late Hindi',lang:'hi_IN',voiceURI:'hi-late'}];window.synth.dispatchEvent(new Event('voiceschanged'))")
    page.wait_for_function('()=>window.spoken.length>0')
    assert page.evaluate('window.spoken[0].voice')=='hi-late'
    expect(page.locator('#state')).to_have_attribute('data-state','ready')
    # Do not leak a canceled pending Hindi utterance into the next English mode.
    page.evaluate('window.voices=[];window.spoken=[]')
    page.locator('#read-welcome').click();page.locator('[data-lang="en"]').click()
    page.evaluate("window.voices=[{name:'English',lang:'en-IN',voiceURI:'en-1'}];window.synth.dispatchEvent(new Event('voiceschanged'))")
    page.locator('#read-welcome').click();expect(page.locator('#state')).to_have_attribute('data-state','ready')
    assert all(x['lang']=='en-IN' for x in page.evaluate('window.spoken'))
    context.close();browser.close()
    print('PASS SIMULATED 1.8s late voice discovery and language switch during pending Hindi loading; no stale playback')
    print('NOT VERIFIED: audio waveforms, physical Hindi playback or natural Hinglish prosody. No emergency calls made.')

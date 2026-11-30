"""Product acceptance: real native APIs + local VERCEL=1 mode, not a cloud deployment.
Run normal server on 8000 and VERCEL=1 server on 8001. No emergency calls made.
"""
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from browser_support import launch_browser

BASE = os.getenv("BASE_URL", "http://localhost:8000")
SERVERLESS = os.getenv("SERVERLESS_URL", "http://localhost:8001")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".cache/evidence/improvements"
OUT.mkdir(parents=True, exist_ok=True)
NO_VOICE = """for(const key of ['SpeechRecognition','webkitSpeechRecognition','speechSynthesis'])
Object.defineProperty(window,key,{value:undefined,configurable:true});"""


def confirm_demo(page):
    page.locator("#demo").click();page.locator("#confirm").click()
    expect(page.locator("#source-status")).to_have_attribute("data-state", "confirmed")
    page.locator("#chat-input").fill("1 tablet twice daily after breakfast and dinner for 5 days")
    page.locator("#chat-input").press("Enter")
    expect(page.locator("#make-reminder")).to_be_visible()


def save(page, time):
    page.locator("#make-reminder").click();page.locator("#time").fill(time)
    page.locator('#reminder-form button[type="submit"]').click()
    page.locator("#save-reminder").click()


with sync_playwright() as p:
    browser = launch_browser(p)
    context = browser.new_context(viewport={"width": 390, "height": 900})
    context.add_init_script(NO_VOICE)
    page = context.new_page();errors=[]
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(BASE);page.locator('[data-lang="en"]').click()
    page.locator("#image").set_input_files(ROOT / "web/sample-prescription.png")
    expect(page.locator("#upload-progress")).to_contain_text("finished")
    expect(page.locator("#source-status")).to_have_attribute("data-state", "review")
    expect(page.locator("#source-check")).not_to_be_checked()
    original = page.locator("#preview").evaluate("img=>[img.naturalWidth,img.naturalHeight]")
    page.locator("#source-check").check();page.locator("#confirm").click()
    expect(page.locator("#confirmed")).to_be_visible()
    expect(page.locator("#upload-progress")).to_be_hidden()
    page.locator("#rotate-right").click()
    expect(page.locator("#upload-progress")).to_contain_text("finished")
    expect(page.locator("#confirmed")).to_be_hidden()
    expect(page.locator("#source-check")).not_to_be_checked()
    assert page.locator("#preview").evaluate("img=>[img.naturalWidth,img.naturalHeight]") == list(reversed(original))
    page.locator("#rotate-left").click()
    expect(page.locator("#upload-progress")).to_contain_text("finished")
    expect(page.locator("#rx-medicine")).to_have_value("Demo Tablet A")
    assert page.locator("#preview").evaluate("img=>[img.naturalWidth,img.naturalHeight]") == original
    # Genuine in-flight state, not a cosmetic percentage.
    held=[]
    page.route("**/api/ocr", lambda route: held.append(route))
    page.locator("#image").evaluate("input => { input.value = ''; }")
    page.locator("#image").set_input_files(ROOT / "web/sample-prescription.png")
    expect(page.locator("#upload-progress")).to_have_attribute("aria-busy", "true")
    expect(page.locator("#confirm")).to_be_disabled()
    held[0].fulfill(status=503, json={"detail":"unavailable"})
    expect(page.locator("#upload-progress")).to_contain_text("did not finish")
    expect(page.locator("#rx-medicine")).to_be_editable()
    page.unroute("**/api/ocr")
    assert not errors, errors
    context.close()
    print("PASS native image rotation changes actual upload orientation, restores sample OCR, invalidates prior confirmation; real loading/failure state and editable fallback")

    context = browser.new_context(viewport={"width": 390, "height": 900})
    context.add_init_script(NO_VOICE)
    page = context.new_page();network=[]
    page.on("request", lambda request: network.append(request.url) if "/api/reminders" in request.url else None)
    page.goto(SERVERLESS);page.locator('[data-lang="en"]').click()
    expect(page.locator("body")).to_have_attribute("data-reminder-storage", "session")
    expect(page.locator("#reminder-scope")).to_contain_text("This tab only")
    confirm_demo(page);save(page,"16:27")
    row=page.locator('[data-reminder-id]')
    expect(row).to_have_count(1)
    save(page,"16:27")
    expect(page.locator("#reminder-status")).to_contain_text("already exists")
    expect(row).to_have_count(1)
    page.locator("#cancel-reminder").click()
    row.locator('[data-action="complete"]').click()
    expect(row).to_contain_text("Checked in today")
    page.reload();expect(row).to_have_count(1)
    expect(row).to_contain_text("Checked in today")
    row.locator('[data-action="complete"]').click()
    row.locator('[data-action="edit"]').click();page.locator("#time").fill("16:28")
    page.locator('#reminder-form button[type="submit"]').click();page.locator("#save-reminder").click()
    expect(row).to_contain_text("16:28")
    # Another fresh browser tab context has no access to these check-ins.
    other=browser.new_context();other.add_init_script(NO_VOICE)
    otherpage=other.new_page();otherpage.goto(SERVERLESS)
    expect(otherpage.locator('[data-reminder-id]')).to_have_count(0)
    other.close()
    # Clear prescription session deliberately retains this tab's check-ins.
    page.locator(".caregiver details summary").click();page.once("dialog",lambda dialog:dialog.accept())
    page.locator("#reset").click();expect(row).to_have_count(1)
    for lang in ("hi", "mix", "en"):
        page.locator(f'[data-lang="{lang}"]').click()
        assert page.locator("#reminder-scope").inner_text()
    for width in (320,768,1280):
        page.set_viewport_size({"width":width,"height":950})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width":390,"height":950})
    page.locator('[data-lang="hi"]').click()
    page.screenshot(path=str(OUT / "serverless-mobile.png"),full_page=True)
    row.locator('[data-action="delete"]').click();expect(row).to_have_count(0)
    assert not network, network
    context.close()
    print("PASS local serverless mode: per-tab create/duplicate/edit/complete/undo/delete/reload/reset, separate context isolation, three languages and mobile layout; ZERO reminder API requests")

    context=browser.new_context();context.add_init_script(NO_VOICE)
    context.add_init_script("Storage.prototype.getItem=()=>{throw new Error('blocked')};Storage.prototype.setItem=()=>{throw new Error('blocked')}")
    page=context.new_page();page.goto(SERVERLESS);page.locator('[data-lang="en"]').click()
    expect(page.locator("#reminder-scope")).to_contain_text("storage is unavailable")
    confirm_demo(page);save(page,"16:29")
    expect(page.locator('[data-reminder-id]')).to_have_count(1)
    page.reload();expect(page.locator('[data-reminder-id]')).to_have_count(0)
    context.close()
    print("PASS blocked browser storage: honest memory-only warning, functional check-in, reload clears it")

    # Direct adapter validation; no network or actual notifications involved.
    context=browser.new_context();page=context.new_page();page.goto(SERVERLESS)
    result=page.evaluate("""async()=>{
      const {createTabReminders}=await import('/assets/reminders.js');
      let raw='not json';const store=createTabReminders({getItem:()=>raw,setItem:(_,v)=>raw=v});
      const request=(path,method,body)=>store.request(path,{method,body:JSON.stringify(body)});
      const codes=[];for(const body of [{time:'25:00',confirmed:true},{time:'07:00',confirmed:false},{time:'07:00',confirmed:true,medicine:'never persist'}]){
        try{request('/api/reminders','POST',body)}catch(e){codes.push(e.status)}
      }
      const saved=request('/api/reminders','POST',{time:'07:00',confirmed:true});
      try{request('/api/reminders/'+saved.id,'PATCH',{confirmed:true,completed_on:'2026-02-30'})}catch(e){codes.push(e.status)}
      return {codes,keys:Object.keys(JSON.parse(raw)[0]),items:store.request('/api/reminders')};
    }""")
    assert result["codes"]==[422,422,422,422],result
    assert set(result["keys"])=={"id","time","demo","completed_on"}
    assert len(result["items"])==1
    context.close();browser.close()
    print("PASS tab adapter rejects invalid times/dates/unconfirmed/extra medical fields, recovers corrupt JSON; persisted keys are check-in metadata only")
    print("NOT VERIFIED: actual Vercel cloud build/deployment, real-device speech or notification delivery. No emergency call made.")

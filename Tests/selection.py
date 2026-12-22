"""Browser test for the shipped UI and WebGL plugin using a stand-in Unity receiver."""
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from functools import partial
from threading import Thread
root=Path(__file__).resolve().parents[1]
assets=root/'Assets'
dest=root/'Builds'
dest.mkdir(exist_ok=True)
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(assets/'StreamingAssets')))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/Selection/index.html'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/chromium')
    page=b.new_page(has_touch=True)
    page.set_default_timeout(4500)
    with page.expect_response("**/Selection/vigil.png") as render:
        page.goto(url)
    assert render.value.ok
    assert "Selection/vigil.png" in (assets/'Game/Wanderer.Selection.cs').read_text()
    assert page.locator('.art').evaluate_all("""els => els.length===2 &&
        els.every(e=>getComputedStyle(e).backgroundImage.includes('vigil.png')) &&
        getComputedStyle(els[0]).backgroundPosition!==getComputedStyle(els[1]).backgroundPosition""")
    for w,h in [(1280,720),(844,390),(390,844)]:
        page.set_viewport_size(dict(width=w,height=h))
        page.screenshot(path=str(dest/f'choice-{w}.png'),full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.locator('.go').bounding_box()['y']<h
    page.set_viewport_size(dict(width=1280,height=720))
    url+="?game=1"
    page.evaluate("""() => {document.body.replaceChildren();window.LibraryManager={library:{}};
        window.mergeInto=Object.assign;window.UTF8ToString=s=>s;window.Module={};
        window.SendMessage=(obj,method,payload)=>window.sent=[obj,method,JSON.parse(payload)];}""")
    page.add_script_tag(content=(assets/'Plugins/WebGL/Selection.jslib').read_text())
    page.evaluate("url=>LibraryManager.library.AbyssSelect(url,'')",url)
    f=page.frame_locator('iframe')
    assert f.locator('.go').is_disabled()
    f.locator('#m').tap()
    assert f.locator('#m .status').inner_text()=='✓ 선택됨'
    f.locator('.info').last.tap()
    assert f.locator('dialog').is_visible()
    f.locator('dialog button').tap()
    f.locator('#hero').fill('   ')
    assert f.locator('.go').is_disabled()
    f.locator('#hero').fill('1234567890123')
    assert len(f.locator('#hero').input_value())==12
    f.locator('#hero').fill('  여울  ')
    for w,h,card,value in [(844,390,'#f',1),(1280,720,'#m',0)]:
        page.set_viewport_size(dict(width=w,height=h))
        f.locator(card).tap()
        assert f.locator('.preview').bounding_box()['y']<h
        page.screenshot(path=str(dest/f'embedded-{w}.png'))
        f.locator('.preview').tap()
        page.locator('iframe').wait_for(state='hidden')
        assert page.evaluate('window.sent')==['Abyss','PreviewSelection',value]
        page.evaluate('LibraryManager.library.AbyssResume()')
        assert f.locator('#hero').input_value()=='  여울  '
        assert f.locator(card).get_attribute('aria-pressed')=='true'
    f.locator('.go').tap()
    page.wait_for_function("window.sent[1]==='ConfirmSelection'")
    assert page.evaluate('window.sent')==['Abyss','ConfirmSelection',dict(type='abyss-select',name='여울',silver=False)]
    page.evaluate("url=>LibraryManager.library.AbyssSelect(url+'&edit=1&atk=37&silver=0','여울')",url)
    f.locator('#hero').wait_for()
    page.wait_for_function("document.querySelector('iframe').contentDocument.querySelector('input').value==='여울'")
    assert f.locator('dd').nth(1).inner_text()=='37'
    f.locator('#f').tap()
    f.locator('.go').tap()
    page.wait_for_function("window.sent[2].silver")
    print('Selection UI and plugin checks passed')
    b.close()
server.shutdown()

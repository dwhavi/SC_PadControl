"""Browser + real settings API using a temporary PC folder and synthetic XML."""
import sys,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import sc_pad_control as m
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parents[1]
O=Path('/tmp/previews/sequence-keys-preview');O.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as tmp, patch.object(m,'EXE_DIR',tmp), sync_playwright() as p:
 cfg=dict(m.DEFAULTS,pairing_code='123456')
 client=TestClient(m.create_app(m.ScanState({}, {}, {}, {}),cfg))
 browser=p.chromium.launch(headless=True);page=browser.new_page(viewport={'width':1024,'height':768})
 page.add_init_script("localStorage.setItem('sc_pair','123456')")
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  path=r.request.url.split('deck.test',1)[-1]
  if path.startswith('/api/'):
   res=client.request(r.request.method,path,headers={'X-Pairing-Code':r.request.headers.get('x-pairing-code',''),'Content-Type':'application/json'},content=r.request.post_data)
   return r.fulfill(status=res.status_code,content_type='application/json',body=res.text)
  return r.fulfill(content_type='text/html',body=(D/'control_deck.html').read_text())
 page.route('http://deck.test/**',route);page.goto('http://deck.test/');page.wait_for_selector('#settingsOpen')
 page.locator('#settingsOpen').click();page.wait_for_selector('#keyDialog[open]')
 page.locator('#keySection').select_option('3')
 page.locator('[data-setting-id="launch-seq"]').click()
 assert page.locator('#keySave').is_enabled() # editable even when XML is absent
 rows=page.locator('#seqSteps .step-row')
 assert rows.count()==3
 rows.nth(0).locator('select').select_option('f5')
 rows.nth(0).locator('input[value="lalt"]').check()
 rows.nth(1).locator('select').select_option('space')
 rows.nth(2).locator('select').select_option('f6')
 rows.nth(0).locator('input[data-step]').fill('2500')
 page.locator('#keySave').click()
 page.wait_for_function("document.getElementById('keyMessage').textContent.includes('PC에 시퀀스')")
 b=next(bt for bt in m._deck_buttons(m._resolved_deck_layout(cfg)) if bt['id']=='launch-seq')
 assert not b['unbound']
 assert [st['key'] for st in b['steps']]==['lalt+f5','space','f6']
 assert b['steps'][0]['delay_ms']==2500
 page.screenshot(path=str(O/'tablet-sequence-keys.png'))
 page.locator('#keyClose').click();page.reload();page.locator('#settingsOpen').click()
 page.locator('#keySection').select_option('3');page.locator('[data-setting-id="launch-seq"]').click()
 assert rows.nth(0).locator('select').input_value()=='f5'
 assert rows.nth(0).locator('input[value="lalt"]').is_checked()
 page.set_viewport_size({'width':390,'height':844})
 rows.nth(1).scroll_into_view_if_needed();page.screenshot(path=str(O/'phone-sequence-keys.png'))
 rows.nth(2).locator('.step-reset').click();page.locator('#keySave').click()
 page.wait_for_function("document.getElementById('keyMessage').textContent.includes('PC에 시퀀스')")
 b=next(bt for bt in m._deck_buttons(m._resolved_deck_layout(cfg)) if bt['id']=='launch-seq')
 assert b['unbound'] and b['steps'][2]['key']==''
 assert b['steps'][0]['key']=='lalt+f5' and b['steps'][0]['delay_ms']==2500
 page.locator('#keyReset').click()
 page.wait_for_function("document.getElementById('keyMessage').textContent.includes('전체 단계')")
 assert 'launch-seq' not in m._read_key_overrides()
 # 격납고 요청은 시퀀스가 아니라 단일 입력이다: 단계 편집기가 없고 일반 키 편집기가 보인다.
 page.locator('[data-setting-id="landing-seq"]').click()
 assert 'sequence' not in next(bt for bt in m._deck_buttons(m._resolved_deck_layout(cfg)) if bt['id']=='landing-seq')
 assert page.locator('#seqSteps').is_hidden()
 assert page.locator('#keyMain').is_visible()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert not errors,errors
 browser.close()
print('sequence key browser/API: edit without XML, modifiers, Space exception, save/reload, partial XML reset, full reset, phone editor and hangar-request single input passed')

"""Real browser regression checks; input calls are intercepted, never sent to a game."""
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sc_pad_control as m
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
 # Deliberately small synthetic XML fixture, not the user's profile or game defaults.
 xml=Path(tmp)/'test.xml'
 xml.write_text('<ActionMaps><actionmap name="seat_general"><action name="v_set_mining_mode"><rebind input="kb1_lalt+m"/></action></actionmap><actionmap name="spaceship_radar"><action name="v_invoke_ping"><rebind input="kb1_tab"/></action></actionmap></ActionMaps>')
 text=xml.read_text().replace('</ActionMaps>','<actionmap name="spaceship_power"><action name="v_engineering_assignment_weapons_increase"><rebind input="kb1_f5"/></action></actionmap></ActionMaps>')
 xml.write_text(text)
 layout=[m._resolved_deck_layout({'actionmaps_path':str(xml)})]
 b=p.chromium.launch(headless=True)
 page=b.new_page(viewport={'width':1024,'height':768})
 requests=[]; errors=[]; auth=[200]
 page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  url=r.request.url
  if '/api/layout' in url:return r.fulfill(status=200,content_type='application/json',body=json.dumps(layout[0]))
  if '/api/auth' in url:return r.fulfill(status=auth[0],content_type='application/json',body='{"ok":true}')
  if '/api/' in url:
   requests.append((url,json.loads(r.request.post_data or '{}')))
   return r.fulfill(status=200,content_type='application/json',body='{"ok":true}')
  return r.fulfill(status=200,content_type='text/html',body=(D/'control_deck.html').read_text())
 page.route('http://deck.test/**',route)
 # 채광 정보 API는 실제 서버 데이터로 응답한다 (조회 전용, 입력 없음).
 mining_info=m.mining_info_data()
 orig_route=route
 def route2(r):
  url=r.request.url
  if '/api/mining-info' in url:return r.fulfill(status=200,content_type='application/json',body=json.dumps(mining_info))
  return orig_route(r)
 page.route('http://deck.test/**',route2)
 page.goto('http://deck.test/');page.wait_for_selector('#grid button')
 assert page.locator('#tabs button').count()==6
 assert page.locator('#tabs button').nth(0).text_content()=='채광 정보'
 assert page.locator('#tabs button').nth(1).text_content()=='정제·판매'
 assert page.locator('#tabs button').nth(2).text_content()=='채굴'
 assert page.locator('#common button').count()==4
 assert page.locator('#powerControls button').count()==7
 # 채광 페이지는 채광 전용: 상단 컨트롤 영역(전력 배분·공통 버튼·오버레이 도구)이 숨겨진다.
 assert page.locator('body').evaluate("e=>e.classList.contains('mining-only')")
 assert not page.locator('#powerTop').is_visible()
 assert not page.locator('#common').is_visible()
 assert not page.locator('#utilityRow').is_visible()
 assert page.locator('#miningBar').is_visible()
 for i in range(2,6):
  page.locator('#tabs button').nth(i).click()
  assert page.locator('#powerControls button').count()==7
  if i==2:
   assert page.locator('body').evaluate("e=>e.classList.contains('mining-only')")
   assert not page.locator('#powerTop').is_visible()
  else:
   assert not page.locator('body').evaluate("e=>e.classList.contains('mining-only')")
   assert page.locator('#powerTop').is_visible()
   assert page.locator('#common').is_visible()
   assert page.locator('#utilityRow').is_visible()
   page.locator('[data-id="weapons-increase"]').click();page.wait_for_timeout(50)
   assert requests[-1][1]=={'type':'press','key':'f5','ms':0}
 requests.clear()
 # 채광 정보 탭: 조회 전용, 상단 컨트롤 영역 숨김, 검색·정제 비교 동작
 page.locator('#tabs button').nth(0).click();page.wait_for_timeout(300)
 assert page.locator('body').evaluate("e=>e.classList.contains('mining-only')")
 assert not page.locator('#powerTop').is_visible()
 assert page.locator('#miningInfoPanel').is_visible()
 page.wait_for_selector('.mining-card')
 assert page.locator('.mining-card').count()>0
 assert page.locator('#miningMineralChecks input[type="checkbox"]').count()>0
 assert '확률 합산' in page.locator('.mining-card').first.text_content()
 page.evaluate("document.querySelectorAll('#miningMineralChecks input').forEach(e=>{e.checked=(e.value==='Quantainium'||e.value==='Savrilium');e.dispatchEvent(new Event('change',{bubbles:true}))})")
 page.wait_for_timeout(200)
 assert page.locator('.mining-card').count()>0
 assert 'Savrilium' in page.locator('.mining-card').first.text_content()
 assert 'Quantainium' in page.locator('#miningInfoList').text_content()
 page.locator('#tabs button').nth(1).click();page.wait_for_timeout(300)
 assert page.locator('#refinePanel').is_visible()
 assert page.locator('#refineMineralChecks input[type="checkbox"]').count()>0
 assert '체크하세요' in page.locator('#refineInfoList').text_content()
 page.evaluate("document.querySelectorAll('#refineMineralChecks input').forEach(e=>{e.checked=(e.value==='Quantainium');e.dispatchEvent(new Event('change',{bubbles:true}))})")
 page.wait_for_timeout(150)
 assert '수율' in page.locator('#refineInfoList').text_content() and 'Quantainium' in page.locator('#refineInfoList').text_content()
 before=len(requests)
 page.locator('#tabs button').nth(2).click();page.wait_for_timeout(100)
 assert len(requests)==before, '채광 정보 탭에서는 게임 입력이 전송되지 않아야 한다'
 assert not page.locator('#miningInfoPanel').is_visible()
 page.locator('#tabs button').nth(4).click();page.wait_for_timeout(50)
 page.evaluate('window.scrollTo(0,400)')
 assert page.locator('#powerTop').evaluate("e=>getComputedStyle(e).position")=='sticky'
 assert page.locator('#powerControls button').first.is_visible()
 assert page.locator('[data-id="weapons-increase"]').bounding_box()['y']>=0
 page.locator('#tabs button').nth(2).click()
 page.evaluate('window.scrollTo(0,0)')
 assert 'off' in page.locator('[data-bid="laser"]').get_attribute('class')
 page.locator('[data-bid="mining-mode"]').dispatch_event('pointerdown');page.wait_for_timeout(80)
 assert [x[1]['type'] for x in requests]==['press'],requests
 requests.clear()
 h=page.locator('[data-id="ping"]');h.scroll_into_view_if_needed();box=h.bounding_box()
 page.mouse.move(box['x']+10,box['y']+10);page.mouse.down();page.wait_for_timeout(50)
 page.evaluate('releaseAll()');page.mouse.up();page.wait_for_timeout(80)
 assert [x[1]['type'] for x in requests]==['down','up'],requests
 requests.clear()
 for i in range(10):
  page.get_by_role('button',name='조종·착륙',exact=True).click()
  page.get_by_role('button',name='채굴',exact=True).click()
 assert page.evaluate('S.releases.length')==4
 # No XML means only the literal ESC button is enabled, including after reload.
 layout[0]=m._resolved_deck_layout({})
 page.reload();page.wait_for_selector('#grid button')
 assert page.locator('#powerControls button:not(:disabled)').count()==0
 assert page.locator('#grid button:not(:disabled)').count()==0
 assert page.locator('#common button:not(:disabled)').count()==1
 auth[0]=401;page.reload();page.wait_for_selector('#pairOverlay.show')
 page.locator('#pairCode').fill('123456')
 auth[0]=500;page.locator('#pairGo').click();page.wait_for_timeout(80)
 assert page.locator('#pairOverlay').evaluate("e=>e.classList.contains('show')")
 auth[0]=200;page.locator('#pairGo').click();page.wait_for_timeout(80)
 assert not page.locator('#pairOverlay').evaluate("e=>e.classList.contains('show')")
 assert not errors,errors
 print('frontend checks: mining-only separation (power/common hidden on 채굴, shown on control pages, mining stop bar stays), power tap uses XML key, missing power binds locked, disabled missing binds, single tap, one hold release, bounded listeners, no-XML fail closed, pairing failure/success; JS errors: 0')
 b.close()

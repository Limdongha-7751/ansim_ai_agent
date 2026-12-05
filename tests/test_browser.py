"""실제 Chromium/Gradio 통합 검증. 임시 DB와 별도 서버를 사용한다."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request
import pytest

pytestmark = pytest.mark.integration

@pytest.fixture(scope='module')
def server(tmp_path_factory):
    folder = tmp_path_factory.mktemp('browser')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    with (folder / 'server.log').open('w') as log:
        process = subprocess.Popen([sys.executable, 'app.py', '--port', str(port)],
            cwd=Path(__file__).resolve().parents[1], stdout=log, stderr=log,
            env=os.environ | {'DB_PATH': str(folder / 'db.json'), 'GRADIO_ANALYTICS_ENABLED': 'False'})
        try:
            for _ in range(100):
                try:
                    urllib.request.urlopen(url, timeout=1).close()
                    break
                except OSError:
                    if process.poll() is not None:
                        pytest.fail((folder / 'server.log').read_text())
                    time.sleep(.1)
            else:
                pytest.fail('Gradio server startup timeout')
            yield url
        finally:
            process.terminate()
            process.wait(timeout=10)

@pytest.fixture
def pages(server):
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH', '/usr/bin/chromium'),
            headless=True, args=['--no-sandbox'])
        admin = browser.new_page(viewport={'width':1600,'height':1100})
        elder = browser.new_page(viewport={'width':1600,'height':1100})
        for page in (admin, elder):
            page.goto(server)
            expect(page.get_by_text('등록된 방송이 없습니다.', exact=True).or_(page.locator('.broadcast').first)).to_be_visible()
        admin.get_by_role('button', name='시나리오 초기화', exact=True).click()
        for page in (admin, elder):
            expect(page.get_by_text('등록된 방송이 없습니다.', exact=True)).to_be_visible()
        yield admin, elder
        browser.close()


def preset(page, name):
    page.get_by_role('listbox', name='시연 예시', exact=True).click()
    page.get_by_role('option', name=name, exact=True).click()
    from playwright.sync_api import expect
    expect(page.get_by_label('방송 원고', exact=True)).not_to_have_value('')
    # 예시 선택 이벤트 완료는 원고의 해당 문구로 확인한다.
    text = {'단수':'오늘 오전 10시부터 101동 단수, 복구 시각 미정',
            '한파':'한파 대비 안내 방송입니다. 확인 표시를 남겨 주세요.',
            '화재 훈련':'오후 2시에 화재 대피 훈련을 합니다.',
            '실제 화재':'지금 101동에서 화재가 발생했습니다.'}[name]
    expect(page.get_by_label('방송 원고', exact=True)).to_have_value(text)


def register(page, name):
    preset(page, name)
    page.get_by_role('button', name='방송 등록', exact=True).click()
    from playwright.sync_api import expect
    expect(page.locator('.broadcast')).to_have_count(1)


def test_browser_auto_refresh_and_sessions(pages):
    from playwright.sync_api import expect
    admin, elder = pages
    elder.get_by_role('radio', name='102동 · 이안심', exact=True).check()
    preset(admin, '단수')
    start = time.perf_counter()
    admin.get_by_role('button', name='방송 등록', exact=True).click()
    expect(elder.locator('.broadcast')).to_have_count(1, timeout=5000)
    elapsed = time.perf_counter() - start
    print(f'\n자동 갱신 측정: {elapsed:.3f}초 (등록 클릭→별도 세션 카드)')
    assert elapsed < 2.0
    expect(elder.locator('.broadcast')).to_contain_text('우리 집에는 해당 없음')
    expect(admin.locator('.broadcast')).to_contain_text('우리 집에 해당하는 방송입니다.')
    expect(elder.locator('.broadcast')).to_contain_text('복구 시각: 미정')
    expect(admin.get_by_role('radio', name='101동 · 김안심', exact=True)).to_be_checked()
    elder.get_by_role('button', name='방송을 읽었어요', exact=True).click()
    expect(elder.get_by_label('확인 결과', exact=True)).to_have_value('확인할 방송이 없습니다.')


def test_browser_ack_and_reset(pages):
    from playwright.sync_api import expect
    admin, elder = pages
    register(admin, '한파')
    expect(elder.locator('.broadcast')).to_have_count(1)
    elder.get_by_role('button', name='방송을 읽었어요', exact=True).click()
    expect(elder.get_by_label('확인 결과', exact=True)).to_have_value('확인 표시를 저장했습니다.')
    admin.get_by_role('button', name='+30분', exact=True).click()
    expect(admin.get_by_label('현재 시뮬레이션 시각', exact=True)).to_have_value(__import__('re').compile('.*08:30 KST'))
    expect(elder.get_by_text('모의 알림 0건', exact=True)).to_be_visible()
    admin.get_by_role('button', name='시나리오 초기화', exact=True).click()
    expect(elder.get_by_text('등록된 방송이 없습니다.', exact=True)).to_be_visible()
    expect(admin.get_by_label('현재 시뮬레이션 시각', exact=True)).to_have_value(__import__('re').compile('.*08:00 KST'))


def test_browser_alert_boundary(pages):
    from playwright.sync_api import expect
    admin, elder = pages
    register(admin, '한파')
    admin.get_by_role('button', name='+29분', exact=True).click()
    expect(admin.get_by_label('현재 시뮬레이션 시각', exact=True)).to_have_value(__import__('re').compile('.*08:29 KST'))
    expect(admin.get_by_text('모의 알림 0건', exact=True)).to_be_visible()
    admin.get_by_role('button', name='+1분', exact=True).click()
    expect(elder.get_by_text('모의 알림 1건', exact=True)).to_be_visible()
    admin.get_by_role('button', name='+30분', exact=True).click()
    expect(admin.get_by_label('현재 시뮬레이션 시각', exact=True)).to_have_value(__import__('re').compile('.*09:00 KST'))
    expect(admin.get_by_text('모의 알림 1건', exact=True)).to_be_visible()
    elder.reload()
    expect(elder.get_by_text('모의 알림 1건', exact=True)).to_be_visible()


def test_browser_fire_drill_and_emergency(pages):
    from playwright.sync_api import expect
    admin, elder = pages
    register(admin, '화재 훈련')
    expect(elder.locator('.broadcast')).to_contain_text('0등급 일반')
    expect(elder.locator('.broadcast')).to_contain_text('14:00')
    preset(admin, '실제 화재')
    admin.get_by_role('button', name='방송 등록', exact=True).click()
    expect(elder.get_by_role('heading', name='긴급 안내', exact=True)).to_be_visible()
    expect(elder.locator('.broadcast').first).to_contain_text('3등급 즉각 위험')
    elder.get_by_role('radio', name='우리 집에서 불이 났어요.', exact=True).check()
    # 공식 자료(아파트 입주자 화재 피난행동요령)가 입력된 상태: 상황별 원문과 출처가 표시되어야 한다.
    expect(elder.locator('body')).to_contain_text('화재 사실을 집에 있는 사람에게 알린다.')
    expect(elder.locator('body')).to_contain_text('출처:')
    capture = os.getenv('UI_SCREENSHOT_PATH')
    if capture:
        elder.screenshot(path=capture, full_page=True)


def test_browser_all_buildings(pages):
    from playwright.sync_api import expect
    admin, elder = pages
    preset(admin, '단수')
    admin.get_by_role('radio', name='전체', exact=True).check()
    elder.get_by_role('radio', name='102동 · 이안심', exact=True).check()
    admin.get_by_role('button', name='방송 등록', exact=True).click()
    expect(admin.locator('.broadcast')).to_contain_text('우리 집에 해당하는 방송입니다.')
    expect(elder.locator('.broadcast')).to_contain_text('우리 집에 해당하는 방송입니다.')


def _e2e_capture(page, name, metrics=None):
    """추가 E2E 증거. 기존 시나리오의 스크린샷을 덮어쓰지 않는다."""
    import json
    out = Path(os.getenv('BROWSER_E2E_OUT', 'docs/e2e/automated'))
    out.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(out / f'{name}.png'), full_page=True)
    if metrics is not None:
        (out / f'{name}.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=2))


def test_open_dropdown_includes_new_broadcast(pages):
    from playwright.sync_api import expect
    admin, elder = pages
    register(admin, '단수')
    expect(elder.locator('.broadcast')).to_have_count(1)
    dropdown = elder.get_by_role('listbox', name='확인할 방송', exact=True)
    dropdown.click()
    expect(elder.get_by_role('option')).to_have_count(1)
    preset(admin, '한파')
    admin.get_by_role('button', name='방송 등록', exact=True).click()
    expect(elder.locator('.broadcast')).to_have_count(2)
    try:
        expect(dropdown).to_have_attribute('aria-expanded', 'true')
        expect(elder.get_by_role('option')).to_have_count(2)
        expect(elder.get_by_role('option').filter(has_text='한파 대비')).to_be_visible()
        expect(elder.locator('.toast-body, [data-testid="toast-body"]')).to_have_count(0)
    finally:
        _e2e_capture(elder, '02-open-dropdown', {'expanded': dropdown.get_attribute('aria-expanded'),
            'options': elder.get_by_role('option').all_text_contents()})


def test_precise_refresh_latency(pages):
    from playwright.sync_api import expect
    admin, elder = pages
    samples = []
    for index in range(3):
        preset(admin, '단수')
        elder.evaluate('''expected => {
            window.cardSeen = null;
            const observer = new MutationObserver(() => {
                if (document.querySelectorAll('.broadcast').length === expected) {
                    window.cardSeen = Date.now(); observer.disconnect();
                }
            });
            observer.observe(document.body, {childList:true, subtree:true});
        }''', index + 1)
        button = admin.get_by_role('button', name='방송 등록', exact=True)
        button.evaluate("el => el.addEventListener('click', () => window.clickedAt = Date.now(), {once:true})")
        button.click()
        expect(elder.locator('.broadcast')).to_have_count(index + 1)
        elder.wait_for_function('window.cardSeen !== null')
        samples.append((elder.evaluate('window.cardSeen') - admin.evaluate('window.clickedAt')) / 1000)
    _e2e_capture(elder, '01-refresh-latency', {'seconds': samples, 'method':'browser click event to elder DOM MutationObserver; same host clock'})
    assert all(0 <= value < 2 for value in samples), samples


def test_all_cold_ack_one_alert_and_triple_reset(pages):
    from playwright.sync_api import expect
    admin, elder = pages
    preset(admin, '한파')
    admin.get_by_role('radio', name='전체', exact=True).check()
    admin.get_by_role('button', name='방송 등록', exact=True).click()
    expect(elder.locator('.broadcast')).to_have_count(1)
    elder.get_by_role('button', name='방송을 읽었어요', exact=True).click()
    expect(elder.get_by_label('확인 결과', exact=True)).to_have_value('확인 표시를 저장했습니다.')
    admin.get_by_role('button', name='+30분', exact=True).click()
    expect(elder.get_by_text('모의 알림 1건', exact=True)).to_be_visible()
    alerts = elder.locator('li').filter(has_text='모의 알림')
    expect(alerts).to_have_count(1)
    expect(alerts).to_contain_text('이안심 (102동)')
    _e2e_capture(elder, '05-only-102-alert')
    for _ in range(3):
        admin.get_by_role('button', name='시나리오 초기화', exact=True).click()
    expect(elder.locator('.broadcast')).to_have_count(0)
    expect(elder.get_by_text('모의 알림 0건', exact=True)).to_be_visible()
    expect(elder.locator('li').filter(has_text='모의 알림')).to_have_count(0)
    expect(elder.locator('.toast-body, [data-testid="toast-body"]')).to_have_count(0)
    _e2e_capture(elder, '06-triple-reset')


def test_fire_twelve_combinations_change_text(pages):
    """요구사항을 엄격히 유지: 같은 상황에서 대피 가능 여부별 문구가 달라야 한다."""
    import json
    from playwright.sync_api import expect
    admin, elder = pages
    register(admin, '실제 화재')
    expect(elder.get_by_role('heading', name='긴급 안내', exact=True)).to_be_visible()
    situations = ['우리 집에서 불이 났어요.', '다른 곳에서 불이 났고 연기가 들어와요.',
                  '다른 곳에서 불이 났고 연기가 들어오지 않아요.', '상황을 잘 모르겠어요.']
    # 저장된 공식 원문의 매핑과 화면을 비교하며 모든 조합을 끝까지 관찰한다.
    data = list(json.loads(Path('data/fire_guide.json').read_text()).values())
    records = []
    for i, situation in enumerate(situations):
        elder.get_by_role('radio', name=situation, exact=True).check()
        for j, possible in enumerate(['가능', '불가능', '모름']):
            elder.get_by_role('radio', name=possible, exact=True).check()
            expected = ' '.join(data[i]['escape_options'][possible]['text'].split())
            guide = elder.get_by_test_id('markdown').filter(has_text='출처:').filter(has_text='https://www.safekorea.go.kr')
            expect(guide).to_contain_text(expected)
            text = guide.inner_text()
            assert '미검증' not in text
            records.append({'situation':situation, 'possibility':possible, 'text':text})
            _e2e_capture(elder, f'07-fire-{i+1}-{j+1}')
    _e2e_capture(elder, '07-fire-combinations', records)
    unchanged = [s for s in situations if len({r['text'] for r in records if r['situation']==s}) != 3]
    assert not unchanged, f'대피 가능 여부에 따른 문구가 동일한 상황: {unchanged}'


@pytest.mark.parametrize('width', [1280, 800])
@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_card_colors_and_responsive_buttons(pages, width, theme):
    from playwright.sync_api import expect
    admin, elder = pages
    register(admin, '단수')
    preset(admin, '실제 화재')
    admin.get_by_role('button', name='방송 등록', exact=True).click()
    elder.set_viewport_size({'width': width, 'height': 1100})
    elder.goto(elder.url.split('?')[0] + '?__theme=' + theme)
    expect(elder.locator('.broadcast')).to_have_count(2)
    expect(elder.locator('.broadcast').first).to_contain_text('3등급 즉각 위험')
    metrics = elder.evaluate('''() => ({width:innerWidth, scrollWidth:document.documentElement.scrollWidth,
        dark:!!document.querySelector('.dark'), cards:[...document.querySelectorAll('.broadcast')].map(e=>({
            color:getComputedStyle(e.querySelector('h2')).color, background:getComputedStyle(e).backgroundColor
        })), headings:[...document.querySelectorAll('h2')].filter(e=>['관리사무소','어르신','보호자'].includes(e.textContent.trim())).map(e=>({text:e.textContent.trim(),x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y}))})''')
    assert metrics['dark'] == (theme == 'dark')
    assert metrics['scrollWidth'] <= width
    for name in ['방송 등록', '방송을 읽었어요', '시나리오 초기화']:
        button = elder.get_by_role('button', name=name, exact=True)
        button.scroll_into_view_if_needed()
        button.click(trial=True)
        bounds = button.bounding_box()
        assert bounds['x'] >= 0 and bounds['x'] + bounds['width'] <= width
    def luminance(rgb):
        import re
        vals = [int(v)/255 for v in re.findall(r'\d+', rgb)[:3]]
        vals = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in vals]
        return sum(v*c for v,c in zip(vals, [.2126,.7152,.0722]))
    for card in metrics['cards']:
        a,b = sorted([luminance(card['color']), luminance(card['background'])])
        card['contrast'] = (b+.05)/(a+.05)
        assert card['contrast'] >= 4.5
    _e2e_capture(elder, f'08-09-{theme}-{width}', metrics)

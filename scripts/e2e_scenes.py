"""교수님 요구 시연 3장면 브라우저 종단 점검(AI 비활성화). 실행: CHROMIUM_PATH=... python scripts/e2e_scenes.py"""
import os, re, sys, time, socket, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
REPO = Path(__file__).resolve().parents[1]; OUT = REPO / 'docs' / 'e2e'; OUT.mkdir(parents=True, exist_ok=True); results = []
def check(name, cond, detail=''):
    results.append((name, bool(cond), detail)); print(('PASS ' if cond else 'FAIL ') + name, detail)
sock = socket.socket(); sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]; sock.close()
db = tempfile.mkdtemp()
proc = subprocess.Popen([sys.executable, 'app.py', '--port', str(port)], cwd=REPO,
    env=os.environ | {'DB_PATH': db + '/db.json', 'AI_ENABLED': '0', 'GRADIO_ANALYTICS_ENABLED': 'False'},
    stdout=open(OUT/'server.log','w'), stderr=subprocess.STDOUT)
url = f'http://127.0.0.1:{port}'
for _ in range(60):
    try: socket.create_connection(('127.0.0.1', port), 1).close(); break
    except OSError: time.sleep(0.5)
try:
  with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH', '/usr/bin/chromium'), headless=True, args=['--no-sandbox'])
    admin = b.new_page(viewport={'width':1600,'height':1100}, color_scheme='dark')
    elder = b.new_page(viewport={'width':1600,'height':1100}, color_scheme='dark')
    admin.goto(url); elder.goto(url); time.sleep(3)
    def preset(name):
        admin.get_by_label('시연 예시').click(); admin.get_by_role('option', name=name, exact=True).click(); time.sleep(0.5)
    def register(name):
        preset(name); admin.get_by_role('button', name='방송 등록', exact=True).click(); time.sleep(2.5)
    def toasts(page): return page.locator('.toast-body, [data-testid="toast-body"]').count()
    # 장면 1: 단수
    register('단수')
    card = elder.locator('.broadcast').first
    expect(card).to_contain_text('단수 안내', timeout=5000)
    check('장면1 101동 카드 표시', '우리 집에 해당하는 방송입니다' in card.inner_text())
    check('장면1 복구 시각 미정', '복구 시각: 미정' in card.inner_text())
    # 가독성: 카드 글자색/투명도 (여러 번 샘플링해 깜빡임 확인)
    samples = []
    for _ in range(8):
        samples.append(elder.evaluate("""() => { const c = document.querySelector('.broadcast'); const h = c.querySelector('h2');
          let el = c, op = 1; while (el) { op *= parseFloat(getComputedStyle(el).opacity); el = el.parentElement; }
          return {color: getComputedStyle(h).color, bg: getComputedStyle(c).backgroundColor, opacity: op}; }"""))
        time.sleep(0.4)
    check('카드 글자색 진함(흰 글씨 아님)', all(s['color'] == 'rgb(23, 44, 56)' for s in samples), samples[0]['color'])
    check('카드 흐림/깜빡임 없음(누적 투명도 1)', all(s['opacity'] == 1 for s in samples), str(sorted({s['opacity'] for s in samples})))
    elder.screenshot(path=str(OUT/'1_단수_카드.png'), full_page=False)
    elder.get_by_role('radio', name='102동 · 이안심').check(); time.sleep(2)
    check('장면1 102동 해당 없음', '우리 집에는 해당 없음' in elder.locator('.broadcast').first.inner_text())
    elder.get_by_role('radio', name='101동 · 김안심').check(); time.sleep(2)
    # 장면 2
    register('화재 훈련')
    t = elder.locator('.broadcast').first.inner_text()
    check('장면2 훈련=0등급 일반', '0등급 일반' in t and '화재 대피 훈련' in t)
    register('실제 화재')
    expect(elder.get_by_role('heading', name='긴급 안내', exact=True)).to_be_visible(timeout=5000)
    check('장면2 실제 화재 긴급 화면', True)
    banner = elder.locator('body').inner_text()
    check('장면2 긴급 배너에 "미검증" 문구 없음', '검증된 행동요령은 아직 제공하지 않습니다' not in banner)
    guides = {}
    for sit in ['우리 집에서 불이 났어요.', '다른 곳에서 불이 났고 연기가 들어와요.', '다른 곳에서 불이 났고 연기가 들어오지 않아요.']:
        elder.get_by_role('radio', name=sit, exact=True).check()
        for pos in ['가능', '불가능']:
            elder.get_by_role('radio', name=pos, exact=True).check(); time.sleep(0.8)
            guides[(sit,pos)] = elder.locator('body').inner_text()
    check('장면2 우리집+가능 → ❶ 대피', '❶ 대피' in guides[('우리 집에서 불이 났어요.','가능')])
    check('장면2 우리집+불가능 → ❷ 구조요청', '❷ 구조요청' in guides[('우리 집에서 불이 났어요.','불가능')])
    check('장면2 연기 안 들어옴 → ❸ 대기', '❸ 대기' in guides[('다른 곳에서 불이 났고 연기가 들어오지 않아요.','가능')])
    check('장면2 출처 표시', '출처:' in guides[('우리 집에서 불이 났어요.','가능')])
    elder.screenshot(path=str(OUT/'2_실제화재_긴급.png'), full_page=True)
    # 장면 3-A
    admin.get_by_role('button', name='시나리오 초기화', exact=True).click(); time.sleep(3)
    check('초기화 후 오류 팝업 없음', toasts(elder) == 0 and toasts(admin) == 0, f'elder={toasts(elder)} admin={toasts(admin)}')
    register('한파')
    # 확인할 방송 = 라디오 목록. 자동 갱신 3회 동안 목록이 유지되고 직접 고를 수 있어야 한다.
    time.sleep(3)
    group = elder.locator('fieldset, .block').filter(has_text='확인할 방송').last
    radios = elder.get_by_role('radio', name=re.compile('한파 대비 ·'))
    check('확인할 방송 목록에 한파 표시(자동 갱신 후에도 유지)', radios.count() == 1)
    radios.first.check(); time.sleep(1.5)
    check('라디오 선택이 자동 갱신 후에도 유지', radios.first.is_checked())
    elder.get_by_role('button', name='방송을 읽었어요', exact=True).click(); time.sleep(1.5)
    admin.get_by_role('button', name='+30분', exact=True).click(); time.sleep(2.5)
    reg_before = elder.get_by_role('radio', name=re.compile('·')).count()
    register('단수'); time.sleep(2)
    check('선택 중 다른 창에서 새 방송 등록 → 목록 갱신', elder.get_by_role('radio', name=re.compile('단수 안내 ·')).count() == 1)
    check('장면3-A 확인 후 30분 → 0건', '모의 알림 0건' in elder.locator('body').inner_text())
    # 장면 3-B
    admin.get_by_role('button', name='시나리오 초기화', exact=True).click(); time.sleep(3)
    register('한파')
    admin.get_by_role('button', name='+29분', exact=True).click(); time.sleep(2.5)
    check('장면3-B 미확인 29분 → 0건', '모의 알림 0건' in elder.locator('body').inner_text())
    admin.get_by_role('button', name='+1분', exact=True).click(); time.sleep(2.5)
    check('장면3-B 미확인 30분 → 1건', '모의 알림 1건' in elder.locator('body').inner_text())
    admin.get_by_role('button', name='+30분', exact=True).click(); time.sleep(2.5)
    elder.reload(); time.sleep(3)
    check('장면3-B 추가 경과+새로고침 → 여전히 1건', '모의 알림 1건' in elder.locator('body').inner_text())
    check('보호자 문구', '한파 안내 방송에 아직 확인 표시가 없습니다' in elder.locator('body').inner_text())
    elder.screenshot(path=str(OUT/'3_한파_알림.png'), full_page=True)
    check('전체 과정 오류 팝업 없음', toasts(elder) == 0 and toasts(admin) == 0)
    b.close()
finally:
    proc.terminate()
print(f"\n결과: {sum(r[1] for r in results)}/{len(results)} 통과")

"""ANSIM Phase 2: 기본 방송은 동기 저장, AI 실행은 하지 않는다."""
import argparse
from datetime import datetime
from html import escape
import json
import gradio as gr
import clock
import config
import notification as n
import storage
from safety import TYPE_LEVEL, LEVEL_NAMES

FIRE_SITUATIONS = {
    '우리 집에서 불이 났어요.': 'own_home_fire',
    '다른 곳에서 불이 났고 연기가 들어와요.': 'other_fire_smoke_inside',
    '다른 곳에서 불이 났고 연기가 들어오지 않아요.': 'other_fire_no_smoke',
    '상황을 잘 모르겠어요.': 'unknown_situation',
}
EXAMPLES = {
    '단수': ('단수 안내', '101동', '10:00', '오늘 오전 10시부터 101동 단수, 복구 시각 미정'),
    '폭염': ('폭염 안내', '전체', '10:00', '오늘 폭염 안내 방송입니다.'),
    '화재 훈련': ('화재 대피 훈련', '전체', '14:00', '오후 2시에 화재 대피 훈련을 합니다.'),
    '실제 화재': ('실제 화재', '101동', '08:00', '지금 101동에서 화재가 발생했습니다.'),
    '한파': ('한파 대비', '101동', '08:00', '한파 대비 안내 방송입니다. 확인 표시를 남겨 주세요.'),
}


def example(name):
    kind, target, at, raw = EXAMPLES[name]
    return kind, target, f'{clock.get_sim_time().date()}T{at}:00+09:00', '', raw


def register(kind, target, start, recovery, raw):
    try:
        b = storage.add_broadcast(dict(type=kind, target_dong=target, start_time=start,
            recovery_time=recovery.strip() or None, raw_text=raw))
        return f"등록 완료 · {b['type']} · 기본 방송 저장 완료"
    except (ValueError, TypeError) as exc:
        raise gr.Error(str(exc)) from exc


def fire_guide(situation, escape_possible):
    # 미확인 원문은 절대 행동요령으로 출력하지 않는다. 대피 가능 여부는 후속 자료 분기용.
    guides = json.loads((config.ROOT / 'data/fire_guide.json').read_text(encoding='utf-8'))
    guide = guides[FIRE_SITUATIONS[situation]]
    if not guide['verified'] or not guide['text'] or not guide['source_url']:
        return f'공식 안전자료 미검증 · 행동요령 제공 준비 중\n\n선택한 대피 가능 여부: {escape(escape_possible)}'
    return escape(guide['text']) + '\n\n출처: ' + escape(guide['source_url'])


def time_label(value):
    return datetime.fromisoformat(value).strftime('%m월 %d일 %H:%M') if value else '미정'


def refresh(user_id, selected):
    # Timer는 사용자 입력/질문을 갱신하지 않으며 사용자 선택값은 브라우저별 입력이다.
    with storage.LOCK:
        n.check_all()
        data = storage.snapshot()
        now = clock.get_sim_time()
    user = next(u for u in n.USERS if u['user_id'] == user_id)
    broadcasts = sorted(reversed(data['broadcasts']), key=lambda b: (
        b['final_level'] == 3 and n.target_matches(b, user), b['created_at']), reverse=True)
    cards, eligible = [], []
    emergency = False
    has_fire = False
    for b in broadcasts:
        match = n.target_matches(b, user)
        urgent = match and b['final_level'] == 3
        emergency |= urgent
        has_fire |= urgent and ('화재' in b['type'] or '화재' in b['raw_text'] or '불이 났' in b['raw_text'])
        confirmed = any(a['broadcast_id'] == b['id'] and a['user_id'] == user_id for a in data['acks'])
        if match and b['final_level'] != 3:
            eligible.append((f"{b['type']} · {time_label(b['created_at'])} · {b['id'][-6:]}", b['id']))
        status = '우리 집에 해당하는 방송입니다.' if match else '우리 집에는 해당 없음'
        ai = '쉬운 안내 준비 중' if b.get('ai_status') == 'pending' else 'AI 기능 연동 예정'
        cards.append(f'''<article class="broadcast {'urgent' if urgent else ''}">
          <strong>{'긴급 방송' if urgent else '새로운 방송'} · {b['final_level']}등급 {LEVEL_NAMES[b['final_level']]}</strong>
          <h2>{escape(b['type'])} · {escape(b['target_dong'])}</h2>
          <p><b>{status}</b></p><p>시작 시각: {time_label(b['start_time'])}<br>복구 시각: {time_label(b['recovery_time'])}</p>
          <p class="raw">{escape(b['raw_text'])}</p>
          <p>{'관리자 재확인 필요 · ' if b['needs_review'] else ''}{'확인 완료' if confirmed else '확인 표시 없음'}</p>
          <p>{ai}</p><p>공식 안전자료 미검증</p></article>''')
    choices = [value for _, value in eligible]
    picked = selected if selected in choices else (choices[0] if choices else None)
    alerts = []
    for a in data['alerts']:
        u = next(u for u in n.USERS if u['user_id'] == a['user_id'])
        b = next(b for b in broadcasts if b['id'] == a['broadcast_id'])
        confirmed = any(x['broadcast_id'] == b['id'] and x['user_id'] == u['user_id'] for x in data['acks'])
        alerts.append(f"<li>{escape(u['name'])} ({u['dong']}) · {escape(b['type'])}<br>{escape(a['message'])}<br>{time_label(a['created_at'])} · 현재 {'확인 완료' if confirmed else '미확인'} · 모의 알림</li>")
    return (now.strftime('%Y-%m-%d %H:%M KST'), ''.join(cards) or '<p>등록된 방송이 없습니다.</p>',
            gr.update(choices=eligible, value=picked),
            gr.update(value='## 긴급 안내\n대상 동에 즉각 위험 방송이 등록되었습니다.\n\n공식 안전자료 미검증 · 검증된 행동요령은 아직 제공하지 않습니다.', visible=emergency),
            gr.update(visible=has_fire), f'모의 알림 {len(alerts)}건', '<ul>' + ''.join(alerts) + '</ul>')


def acknowledge(broadcast_id, user_id):
    if not broadcast_id:
        return '확인할 방송이 없습니다.'
    try:
        n.ack(broadcast_id, user_id)
        return '확인 표시를 저장했습니다.'
    except ValueError as exc:
        return str(exc)


def move(minutes):
    with storage.LOCK:
        clock.advance(minutes)
        n.check_all()


def build_app():
    css = '''.gradio-container {max-width:1600px!important} .broadcast {border:3px solid #245c7a;padding:20px;margin:12px 0;border-radius:12px;font-size:20px;background:#fff;color:#172c38} .urgent {border:5px solid #ac1824;background:#fff4f4} .raw {white-space:pre-wrap} button {min-height:48px!important} #elder {font-size:20px}'''
    with gr.Blocks(title='안심이 ANSIM AI', css=css, theme=gr.themes.Default(font=['Arial', 'sans-serif'], font_mono=['monospace'])) as demo:
        gr.Markdown('# 안심이 · ANSIM AI\n청력이 저하된 어르신을 위한 생활방송 시연 · Phase 1·2')
        gr.Markdown('가상 사용자 전용 · 실제 문자·전화·긴급 신고 없음 · 확인 버튼은 실제 읽기나 이해 여부를 보장하지 않습니다.')
        with gr.Row():
            with gr.Column():
                gr.Markdown('## 관리사무소')
                sim_time = gr.Textbox(label='현재 시뮬레이션 시각', interactive=False)
                preset = gr.Dropdown(list(EXAMPLES), value=None, label='시연 예시')
                kind = gr.Dropdown(list(TYPE_LEVEL), value='단수 안내', label='방송 유형')
                target = gr.Radio(['101동', '102동', '전체'], value='101동', label='대상 동')
                start = gr.Textbox(value=f'{clock.get_sim_time().date()}T10:00:00+09:00', label='시작 시각 (시간대 포함 ISO8601)')
                recovery = gr.Textbox(label='복구 시각 (비우면 미정)')
                raw = gr.Textbox(label='방송 원고', lines=4)
                submit = gr.Button('방송 등록', variant='primary')
                message = gr.Textbox(label='등록 결과', interactive=False)
                with gr.Row():
                    moves = [(v, gr.Button(f'+{v}분')) for v in (1, 10, 29, 30)]
                reset = gr.Button('시나리오 초기화', variant='stop')
            with gr.Column(elem_id='elder'):
                gr.Markdown('## 어르신')
                user = gr.Radio([(f"{u['dong']} · {u['name']}", u['user_id']) for u in n.USERS], value='U001', label='가상 사용자')
                urgent = gr.Markdown(visible=False)
                with gr.Group(visible=False) as fire_panel:
                    situation = gr.Radio(list(FIRE_SITUATIONS), value='상황을 잘 모르겠어요.', label='화재 상황')
                    possible = gr.Radio(['가능', '불가능', '모름'], value='모름', label='대피 가능 여부')
                    guide = gr.Markdown(fire_guide('상황을 잘 모르겠어요.', '모름'))
                cards = gr.HTML()
                selected = gr.Dropdown([], label='확인할 방송')
                ack_button = gr.Button('방송을 읽었어요', variant='primary')
                ack_message = gr.Textbox(label='확인 결과', interactive=False)
                question = gr.Textbox(label='질의응답', placeholder='AI 기능 연동 예정', interactive=False)
                gr.Markdown('**AI 기능 연동 예정** · AI 실행 및 도구 호출 기록 없음')
            with gr.Column():
                gr.Markdown('## 보호자')
                count = gr.Markdown('모의 알림 0건')
                alert_list = gr.HTML()
                gr.Markdown('대비 필요(2등급) 방송에 확인 표시가 없고 30분이 경과하면 사용자·방송별 1건 생성됩니다. 모든 가상 사용자의 모의 알림을 표시합니다.')
        outputs = [sim_time, cards, selected, urgent, fire_panel, count, alert_list]
        inputs = [user, selected]
        preset.select(example, preset, [kind, target, start, recovery, raw])
        submit.click(register, [kind, target, start, recovery, raw], message).then(refresh, inputs, outputs)
        ack_button.click(acknowledge, [selected, user], ack_message).then(refresh, inputs, outputs)
        for minutes, button in moves:
            button.click(lambda m=minutes: move(m), inputs=None, outputs=None).then(refresh, inputs, outputs)
        reset.click(storage.reset_all).then(refresh, inputs, outputs).then(lambda: ('', ''), outputs=[message, ack_message])
        user.change(refresh, inputs, outputs)
        situation.change(fire_guide, [situation, possible], guide)
        possible.change(fire_guide, [situation, possible], guide)
        timer = gr.Timer(config.POLL_INTERVAL)
        timer.tick(refresh, inputs, outputs, concurrency_limit=None, show_progress='hidden')
        demo.load(refresh, inputs, outputs)
    return demo


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=7860)
    args = parser.parse_args()
    build_app().queue().launch(server_name=args.host, server_port=args.port, share=False)

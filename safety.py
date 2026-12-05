"""제한된 학습용 규칙이며 실제 재난 감지 정확성을 보장하지 않는다."""
import re
from datetime import datetime, timedelta
from clock import aware
from config import ACK_TIMEOUT_MINUTES

TYPE_LEVEL = {'단수 안내': 0, '시설 점검': 0, '생활 안내': 0, '화재 대피 훈련': 0,
              '폭염 안내': 1, '기타 안전 안내': 1, '한파 대비': 2, '태풍 대비': 2,
              '실제 화재': 3, '실제 가스 누출': 3}
LEVEL_NAMES = ['일반', '주의', '대비 필요', '즉각 위험']
# 문장 경계를 넘어 다른 문장의 단어를 연결하지 않는다.
FIRE_NOW = re.compile(r'화재\s*발생(?=\s*(?:[.!?]|$))|가스\s*누출(?:이|이\s*)?\s*확인(?:되었습니다|됐습니다)|화재[^.!?\n,;]{0,10}?(?:발생했|발생하였|났습니다|났어요|진행 중)|불이 났|가스[^.!?\n,;]{0,8}?누출(?:되었|됐|되고)')
ACTUAL = re.compile(r'실제\s*(?:화재|상황)|훈련(?:이)?\s*아닙|훈련(?:이)?\s*아니(?:다|에요|야)')
# 부정은 바로 앞의 실제 화재/상황에만 적용한다. 본문 전체를 무효화하지 않는다.
NEGATED_ACTUAL = re.compile(
    r'실제\s*(?:화재|상황)(?:이|가|은|는)?\s*(?:아닙니다|아니에요|아니다|아닌|아니고|아니라|아님|아니었)'
)
# '한 가정에서'의 가정(家庭)이나 '훈련 중'을 억제 단어로 쓰지 않는다.
# 발생 신호에 직접 이어지는 인용·가정 구절, 예방교육/훈련 명칭만 제거한다.
EDUCATION = re.compile(
    r'(?:' + FIRE_NOW.pattern + r')(?:습니다|다)?[\s\"“”\'‘’]*'
    r'(?:(?:라는|라고|다고)\s*가정|(?:는|다는)\s*상황을\s*가정)'
    r'|(?:실제\s*)?화재\s*(?:발생\s*시|발생할\s*경우|예방\s*교육|대피\s*훈련)'
)


def classify_level(broadcast_type: str, raw_text: str) -> int:
    base = TYPE_LEVEL.get(broadcast_type, 1)
    # 공백으로 치환하여 서로 떨어져 있던 단어가 붙어 새 신호가 되지 않게 한다.
    text = EDUCATION.sub(lambda match: ' ' * len(match.group()), raw_text)
    text = NEGATED_ACTUAL.sub(lambda match: ' ' * len(match.group()), text)
    emergency = bool(ACTUAL.search(text) or FIRE_NOW.search(text))
    return max(base, 3 if emergency else 0)


def finalize_level(broadcast: dict, new_level: int, now: datetime) -> dict:
    if type(new_level) is not int or new_level not in range(4):
        raise ValueError('위험도는 0~3 정수여야 합니다.')
    result = dict(broadcast)
    result['final_level'] = max(broadcast.get('final_level', 0), new_level)
    result['ack_deadline'] = (broadcast.get('ack_deadline') or
        (aware(now) + timedelta(minutes=ACK_TIMEOUT_MINUTES)).isoformat()) if result['final_level'] == 2 else None
    return result

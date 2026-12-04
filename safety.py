"""제한된 학습용 규칙이며 실제 재난 감지 정확성을 보장하지 않는다."""
import re
from datetime import datetime, timedelta
from clock import aware
from config import ACK_TIMEOUT_MINUTES

TYPE_LEVEL = {'단수 안내': 0, '시설 점검': 0, '생활 안내': 0, '화재 대피 훈련': 0,
              '폭염 안내': 1, '기타 안전 안내': 1, '한파 대비': 2, '태풍 대비': 2,
              '실제 화재': 3, '실제 가스 누출': 3}
LEVEL_NAMES = ['일반', '주의', '대비 필요', '즉각 위험']
FIRE_NOW = re.compile(r'화재.{0,10}(발생했|발생하였|났습니다|진행 중)|불이 났|가스.{0,8}누출(되었|됐|되고)')
ACTUAL = re.compile(r'실제 (화재|상황)|훈련이 아닙')
EDUCATION = re.compile(r'예방|교육|발생 시|발생할 경우|가정|훈련')


def classify_level(broadcast_type: str, raw_text: str) -> int:
    base = TYPE_LEVEL.get(broadcast_type, 1)
    emergency = bool(ACTUAL.search(raw_text)) or (
        bool(FIRE_NOW.search(raw_text)) and not EDUCATION.search(raw_text))
    return max(base, 3 if emergency else 0)


def finalize_level(broadcast: dict, new_level: int, now: datetime) -> dict:
    if type(new_level) is not int or new_level not in range(4):
        raise ValueError('위험도는 0~3 정수여야 합니다.')
    result = dict(broadcast)
    result['final_level'] = max(broadcast.get('final_level', 0), new_level)
    result['ack_deadline'] = (broadcast.get('ack_deadline') or
        (aware(now) + timedelta(minutes=ACK_TIMEOUT_MINUTES)).isoformat()) if result['final_level'] == 2 else None
    return result

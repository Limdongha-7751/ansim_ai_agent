"""환경설정: 모델은 확정값을 사용하고 연결/타임아웃/실행 여부를 설정한다."""
import os
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
KST = ZoneInfo('Asia/Seoul')
DB_PATH = Path(os.getenv('DB_PATH', str(ROOT / 'data/db.json')))
POLL_INTERVAL = float(os.getenv('POLL_INTERVAL', '1.0'))
ACK_TIMEOUT_MINUTES = int(os.getenv('ACK_TIMEOUT_MINUTES', '30'))
OLLAMA_HOST = os.getenv('OLLAMA_HOST', 'http://localhost:11434')
LLM_TIMEOUT = float(os.getenv('LLM_TIMEOUT', '15'))
if POLL_INTERVAL <= 0 or ACK_TIMEOUT_MINUTES <= 0:
    raise ValueError('갱신 주기와 확인 제한 시간은 양수여야 합니다.')

# Colab에서 검증한 모델 설정. 모델명/생성 옵션은 이 단계에서 고정한다.
LLM_MODEL = 'qwen2.5:7b'
EMBEDDING_MODEL = 'bge-m3'
LLM_OPTIONS = {'temperature': 0}
KEEP_ALIVE = -1
WARMUP_TIMEOUT = 300
AI_ENABLED = os.getenv('AI_ENABLED', '1') == '1'
RAG_MIN_SCORE = float(os.getenv('RAG_MIN_SCORE', '0.45'))  # 실측 보정 전 잠정값
GUIDES_PATH = ROOT / 'data/guides'
FIRE_GUIDE_PATH = ROOT / 'data/fire_guide.json'
if LLM_TIMEOUT <= 0 or not 0 <= RAG_MIN_SCORE <= 1:
    raise ValueError('LLM_TIMEOUT은 양수, RAG_MIN_SCORE는 0~1이어야 합니다.')

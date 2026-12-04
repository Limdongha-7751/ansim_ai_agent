"""환경설정: AI 관련 값은 후속 단계용이며 현재 사용하지 않는다."""
import os
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
KST = ZoneInfo('Asia/Seoul')
DB_PATH = Path(os.getenv('DB_PATH', str(ROOT / 'data/db.json')))
POLL_INTERVAL = float(os.getenv('POLL_INTERVAL', '1.0'))
ACK_TIMEOUT_MINUTES = int(os.getenv('ACK_TIMEOUT_MINUTES', '30'))
OLLAMA_HOST = os.getenv('OLLAMA_HOST', 'http://localhost:11434')
LLM_MODEL = os.getenv('LLM_MODEL', 'qwen2.5:7b')
EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', 'bge-m3')
LLM_TIMEOUT = float(os.getenv('LLM_TIMEOUT', '15'))
if POLL_INTERVAL <= 0 or ACK_TIMEOUT_MINUTES <= 0:
    raise ValueError('갱신 주기와 확인 제한 시간은 양수여야 합니다.')

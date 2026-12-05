import os
# 기본/브라우저 테스트에서는 실제 모델 요청 및 AI 작업을 격리한다.
if os.getenv('RUN_LLM_TESTS') != '1':
    os.environ['AI_ENABLED'] = '0'

from datetime import datetime
import pytest
import config
import clock
import storage

@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'DB_PATH', tmp_path / 'db.json')
    clock.reset_clock(datetime.fromisoformat('2026-12-05T08:00:00+09:00'))

@pytest.fixture
def make():
    def create(kind='한파 대비', target='101동', text='한파 대비 안내'):
        return storage.add_broadcast(dict(type=kind, target_dong=target,
            raw_text=text, start_time=clock.get_sim_time().isoformat(), recovery_time=None))
    return create

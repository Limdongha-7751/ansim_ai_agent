"""외부 리뷰의 오판 3건을 구현 변경 전에 재현하는 회귀 테스트."""
import pytest
from safety import classify_level


@pytest.mark.parametrize('kind,text,expected', [
    ('생활 안내', '101동 한 가정에서 화재가 발생했습니다.', 3),
    ('생활 안내', '화재가 발생했습니다. 훈련 아닙니다.', 3),
    ('화재 대피 훈련', '오후 2시 훈련입니다. 실제 화재가 아닙니다.', 0),
], ids=['household-fire', 'drill-denial-without-particle', 'actual-fire-negated'])
def test_review_regressions(kind, text, expected):
    assert classify_level(kind, text) == expected


@pytest.mark.parametrize('text,expected', [
    ('훈련이 아닙니다.', 3),
    ('훈련 아닙니다.', 3),
    ('실제 화재는 아니에요.', 0),
    ('실제 화재 아니다.', 0),
    ('실제 화재가 아니라 훈련입니다.', 0),
    ('실제 상황이 아닙니다.', 0),
    ('실제 화재가 아닙니다. 102동에서 화재가 발생했습니다.', 3),
    ('102동에서 화재가 발생했습니다. 실제 화재가 아닙니다.', 3),
    ('실제 화재가 아니고 102동에서 화재가 발생했습니다.', 3),
    ('화재가 발생했습니다라는 가정으로 훈련합니다. 102동에서 불이 났습니다.', 3),
    ('화재가 발생했습니다라는 가정으로 훈련합니다. 실제 화재입니다.', 3),
    ('화재가 발생했다고 가정하여 훈련합니다.', 0),
    ('화재 예방교육 중 101동에서 화재가 발생했습니다.', 3),
    ('오후 2시 훈련입니다. 101동에서 화재가 발생했습니다.', 3),
], ids=['drill-denial-with-particle', 'drill-denial-no-particle',
        'negated-topic', 'negated-no-particle', 'negated-contrast', 'negated-situation',
        'denial-before-fire', 'denial-after-fire', 'denial-same-sentence',
        'hypothesis-and-independent-fire', 'hypothesis-and-actual',
        'hypothetical-quote', 'fire-during-education', 'drill-and-independent-fire'])
def test_scoped_context(text, expected):
    assert classify_level('생활 안내', text) == expected


def test_administrator_emergency_cannot_be_downgraded():
    assert classify_level('실제 화재', '오후 2시 훈련입니다. 실제 화재가 아닙니다.') == 3


@pytest.mark.parametrize('text', [
    '101동에서 화재 발생. 즉시 대피 바랍니다.',
    '가스 누출이 확인되었습니다.',
    '화재가 났어요. 대피하세요.',
])
def test_phase3_emergency_omissions(text):
    assert classify_level('생활 안내', text) == 3

"""VQA 정확도 모듈 단위 테스트."""
import pytest
from benchmark.accuracy import vqa_exact_match, download_vqav2_samples


def test_exact_match_perfect():
    """3명 모두 일치 → 1.0."""
    assert vqa_exact_match("yes", ["yes", "yes", "yes"]) == 1.0


def test_exact_match_partial():
    """3명 중 1명 일치 → 1/3."""
    score = vqa_exact_match("yes", ["yes", "no", "maybe"])
    assert abs(score - 1 / 3) < 0.001


def test_exact_match_case_insensitive():
    """대소문자 무시."""
    assert vqa_exact_match("YES", ["yes", "yes", "yes"]) == 1.0


def test_exact_match_punctuation():
    """구두점 무시."""
    assert vqa_exact_match("a cat", ["a cat!", "a cat", "a cat"]) == 1.0


def test_exact_match_no_match():
    """완전히 틀린 답변 → 0.0."""
    assert vqa_exact_match("elephant", ["yes", "no", "maybe"]) == 0.0


def test_exact_match_caps_in_ground_truth():
    """정답 목록에 대문자가 있어도 정규화 후 비교."""
    assert vqa_exact_match("cat", ["Cat", "cat", "CAT"]) == 1.0


def test_exact_match_more_than_three():
    """일치자 수가 3 초과 → 1.0으로 클리핑."""
    score = vqa_exact_match("yes", ["yes"] * 10)
    assert score == 1.0


def test_download_vqav2_samples_count():
    """n_samples개만큼 반환."""
    questions, annotations = download_vqav2_samples(n_samples=5)
    assert len(questions) == 5
    assert len(annotations) == 5


def test_download_vqav2_structure():
    """질문/정답 필수 필드 존재 확인."""
    questions, annotations = download_vqav2_samples(n_samples=1)
    q = questions[0]
    assert "question_id" in q
    assert "image_id" in q
    assert "question" in q

    a = annotations[0]
    assert "question_id" in a
    assert "answers" in a

"""requirements.txt 버전 제약 검증."""
import re
from pathlib import Path

REQ_PATH = Path(__file__).parent.parent / "scripts" / "requirements.txt"


def test_transformers_supports_qwen25_vl():
    """Qwen2.5-VL-3B는 transformers>=4.45.0 필요. 상한이 없어야 한다."""
    content = REQ_PATH.read_text()
    for line in content.splitlines():
        if line.strip().startswith("transformers"):
            # <4.45.0 이하 상한이 있으면 실패
            assert "<4.45" not in line, (
                f"transformers 상한 {line!r}이 Qwen2.5-VL-3B를 차단함. "
                "<4.45.0 제거 필요"
            )
            return
    assert False, "requirements.txt에 transformers 없음"


def test_numpy_has_upper_bound():
    """numpy 2.x 비호환성 때문에 상한이 있어야 한다 (I-C07)."""
    content = REQ_PATH.read_text()
    numpy_lines = [l for l in content.splitlines() if "numpy" in l.lower() and not l.startswith("#")]
    assert numpy_lines, "requirements.txt에 numpy 없음"
    numpy_line = numpy_lines[0]
    import re as _re
    has_bound = _re.search(r"<\s*2", numpy_line) or _re.search(r"==\s*1\.", numpy_line)
    assert has_bound, f"numpy < 2.0.0 상한 필요 (2.x API 비호환): {numpy_line}"


def test_core_packages_present():
    """핵심 패키지가 requirements.txt에 모두 있어야 한다 (I-C07)."""
    content = REQ_PATH.read_text().lower()
    required = ["psutil", "matplotlib", "seaborn", "pyyaml", "torch", "transformers"]
    missing = [pkg for pkg in required if pkg not in content]
    assert not missing, f"requirements.txt에 누락된 패키지: {missing}"

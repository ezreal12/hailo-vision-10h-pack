"""문서 내 CLI 명령어 정확성 검증."""
from pathlib import Path

INSTALL_MD = Path(__file__).parent.parent / "docs" / "INSTALL.md"
FRIGATE_README = Path(__file__).parent.parent / "frigate-yaml" / "README.md"

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

import pytest

DOCKER_COMPOSE = Path(__file__).parent.parent / "scripts" / "docker-compose.yml"


def test_install_md_no_wrong_hailo_version_cmd():
    """hailo --version 명령은 존재하지 않음. hailortcli를 사용해야 함."""
    content = INSTALL_MD.read_text()
    assert "hailo --version" not in content, (
        "hailo --version은 잘못된 명령. 올바른 명령: hailortcli fw-control identify"
    )


def test_install_md_correct_import_check():
    """hailo_platform이 올바른 패키지명이어야 한다."""
    import re
    content = INSTALL_MD.read_text()
    # 'import hailo' 뒤에 '_'가 없는 경우만 오류 (hailo_platform, hailo_sdk_client는 허용)
    lines_with_bare_hailo = [
        line for line in content.splitlines()
        if re.search(r'import hailo(?!_)', line)
    ]
    assert not lines_with_bare_hailo, (
        f"잘못된 import: {lines_with_bare_hailo}\n"
        "올바른 패키지명: hailo_platform 또는 hailo_sdk_client"
    )


def test_frigate_readme_no_pip_hailo():
    """hailo-all은 pip 패키지가 아닌 apt 패키지. pip install 사용 금지."""
    content = FRIGATE_README.read_text()
    assert "pip install hailo" not in content, (
        "hailo-all은 apt 패키지. 올바른 명령: sudo apt install hailo-all"
    )


@pytest.mark.skipif(not HAS_YAML, reason="PyYAML 미설치")
def test_docker_compose_service_name_is_converter():
    """docker-compose.yml 서비스명이 README에서 참조하는 'converter'와 일치해야 함."""
    with open(DOCKER_COMPOSE) as f:
        compose = yaml.safe_load(f)
    services = list(compose.get("services", {}).keys())
    assert "converter" in services, (
        f"서비스명 'converter' 없음. 실제: {services}"
    )


def test_no_missing_calibration_dir_referenced():
    """스크립트가 존재하지 않는 data/calibration/ 경로를 참조하지 않아야 한다."""
    scripts_dir = Path(__file__).parent.parent / "scripts"
    for py_file in scripts_dir.glob("convert_*.py"):
        content = py_file.read_text()
        assert "data/calibration/" not in content, (
            f"{py_file.name}에 존재하지 않는 data/calibration/ 참조 있음"
        )


def test_docs_use_module_invocation_not_direct_script():
    """README와 INSTALL.md에서 benchmark를 직접 실행하는 명령어가 없어야 한다 (I-C08).

    'python benchmark/run_benchmark.py'는 상대 임포트로 ImportError 발생.
    올바른 명령은 'python -m benchmark.run_benchmark'이다.
    """
    docs = [
        Path(__file__).parent.parent / "README.md",
        INSTALL_MD,
    ]
    bad_pattern = "python benchmark/run_benchmark.py"
    for doc in docs:
        if doc.exists():
            content = doc.read_text()
            assert bad_pattern not in content, (
                f"{doc.name}: '{bad_pattern}' 발견 — ImportError 발생. "
                f"'python -m benchmark.run_benchmark'으로 교체 필요"
            )

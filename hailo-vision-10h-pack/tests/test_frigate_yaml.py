"""tests/test_frigate_yaml.py — Frigate YAML 파일 유효성 검증."""
from __future__ import annotations

from pathlib import Path
import pytest
import yaml

YAML_DIR = Path(__file__).parent.parent / "frigate-yaml"
YAML_FILES = [
    "01-basic-detection.yaml",
    "02-multi-camera.yaml",
    "03-advanced-zones.yaml",
]


@pytest.mark.parametrize("filename", YAML_FILES)
def test_yaml_is_parseable(filename):
    """모든 YAML 파일이 문법 오류 없이 파싱 가능해야 한다."""
    path = YAML_DIR / filename
    assert path.exists(), f"YAML 파일 없음: {path}"
    content = path.read_text(encoding="utf-8")
    parsed = yaml.safe_load(content)
    assert parsed is not None
    assert isinstance(parsed, dict)


@pytest.mark.parametrize("filename", YAML_FILES)
def test_yaml_has_cameras_key(filename):
    """모든 Frigate YAML은 cameras 섹션을 포함해야 한다."""
    path = YAML_DIR / filename
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert "cameras" in parsed, f"{filename}: cameras 섹션 없음"
    assert len(parsed["cameras"]) >= 1, f"{filename}: cameras가 비어있음"


@pytest.mark.parametrize("filename", YAML_FILES)
def test_yaml_has_detectors_key(filename):
    """모든 Frigate YAML은 detectors 섹션을 포함해야 한다."""
    path = YAML_DIR / filename
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert "detectors" in parsed, f"{filename}: detectors 섹션 없음"


def test_basic_detection_has_one_camera():
    """01-basic-detection.yaml은 카메라 1대를 정의해야 한다."""
    path = YAML_DIR / "01-basic-detection.yaml"
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert len(parsed["cameras"]) == 1


def test_multi_camera_has_multiple_cameras():
    """02-multi-camera.yaml은 카메라 3대를 정의해야 한다 (front_door, back_yard, garage)."""
    path = YAML_DIR / "02-multi-camera.yaml"
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert len(parsed["cameras"]) >= 2
    assert len(parsed["cameras"]) == 3


def test_advanced_zones_has_zone_config():
    """03-advanced-zones.yaml은 zones 설정을 포함해야 한다."""
    path = YAML_DIR / "03-advanced-zones.yaml"
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    cameras = parsed.get("cameras", {})
    has_zones = any(
        "zones" in cam_cfg
        for cam_cfg in cameras.values()
        if isinstance(cam_cfg, dict)
    )
    assert has_zones, "03-advanced-zones.yaml: 어떤 카메라에도 zones 설정이 없음"


@pytest.mark.parametrize("filename", YAML_FILES)
def test_camera_ffmpeg_path_format(filename):
    """모든 카메라 ffmpeg.inputs[].path가 문자열이어야 한다."""
    path = YAML_DIR / filename
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    for cam_name, cam_cfg in parsed.get("cameras", {}).items():
        if not isinstance(cam_cfg, dict):
            continue
        for inp in cam_cfg.get("ffmpeg", {}).get("inputs", []):
            assert isinstance(inp.get("path", ""), str), \
                f"{filename}/{cam_name}: ffmpeg.inputs.path가 문자열이 아님"


@pytest.mark.parametrize("filename", YAML_FILES)
def test_yaml_detectors_has_hailo(filename):
    """detectors에 hailo 또는 hailo10h 항목이 있어야 한다."""
    path = YAML_DIR / filename
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    detectors = parsed.get("detectors", {})
    has_hailo = any(
        "hailo" in k.lower() or (isinstance(v, dict) and "hailo" in str(v).lower())
        for k, v in detectors.items()
    )
    assert has_hailo, f"{filename}: detectors에 hailo 설정 없음"

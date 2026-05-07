"""inference/02-realtime-camera.py CLI 단위 테스트."""
from __future__ import annotations
import importlib.util
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).parent.parent / "inference" / "02-realtime-camera.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("realtime_camera", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_exists():
    """스크립트 파일이 존재해야 한다."""
    assert SCRIPT_PATH.exists(), f"{SCRIPT_PATH} 없음"


def test_module_has_run_camera_inference():
    """run_camera_inference 함수가 정의되어 있어야 한다."""
    mod = _load_module()
    assert hasattr(mod, "run_camera_inference"), "run_camera_inference 함수 없음"


def test_run_camera_inference_raises_without_hef():
    """존재하지 않는 HEF 경로는 FileNotFoundError를 발생시켜야 한다."""
    mod = _load_module()
    with pytest.raises(FileNotFoundError):
        mod.run_camera_inference(hef_path="/no/such.hef", camera_index=0, max_frames=0)


def test_run_camera_inference_returns_none_without_hailo(tmp_path):
    """hailo_platform 또는 cv2 없을 때 None을 반환해야 한다."""
    mod = _load_module()
    fake_hef = tmp_path / "model.hef"
    fake_hef.write_bytes(b"fake")
    result = mod.run_camera_inference(hef_path=str(fake_hef), camera_index=99, max_frames=1)
    assert result is None


def test_module_has_build_argparser():
    """build_argparser 함수가 정의되어 있어야 한다."""
    mod = _load_module()
    assert hasattr(mod, "build_argparser"), "build_argparser 함수 없음"


def test_build_argparser_defaults():
    """argparser의 기본값을 검증한다."""
    mod = _load_module()
    parser = mod.build_argparser()
    args = parser.parse_args(["--hef", "model.hef"])
    assert args.hef == "model.hef"
    assert args.camera == 0
    assert args.interval >= 1

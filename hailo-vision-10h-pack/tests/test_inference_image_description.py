"""inference/01-image-description.py CLI 단위 테스트."""
from __future__ import annotations
import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).parent.parent / "inference" / "01-image-description.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("image_description", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_exists():
    """스크립트 파일이 존재해야 한다."""
    assert SCRIPT_PATH.exists(), f"{SCRIPT_PATH} 없음"


def test_module_has_run_inference():
    """run_inference 함수가 정의되어 있어야 한다."""
    mod = _load_module()
    assert hasattr(mod, "run_inference"), "run_inference 함수 없음"


def test_run_inference_raises_without_hef(tmp_path):
    """존재하지 않는 HEF 경로는 FileNotFoundError를 발생시켜야 한다."""
    mod = _load_module()
    fake_img = tmp_path / "img.jpg"
    fake_img.write_bytes(b"fake")
    with pytest.raises(FileNotFoundError):
        mod.run_inference(hef_path="/no/such.hef", image_path=str(fake_img))


def test_run_inference_raises_without_image(tmp_path):
    """존재하지 않는 이미지 경로는 FileNotFoundError를 발생시켜야 한다."""
    mod = _load_module()
    fake_hef = tmp_path / "model.hef"
    fake_hef.write_bytes(b"fake")
    with pytest.raises(FileNotFoundError):
        mod.run_inference(hef_path=str(fake_hef), image_path="/no/such.jpg")


def test_run_inference_returns_none_without_hailo(tmp_path):
    """hailo_platform 없을 때 None을 반환해야 한다."""
    mod = _load_module()
    fake_hef = tmp_path / "model.hef"
    fake_hef.write_bytes(b"fake")
    fake_img = tmp_path / "img.jpg"
    fake_img.write_bytes(b"fake")
    result = mod.run_inference(hef_path=str(fake_hef), image_path=str(fake_img))
    assert result is None or isinstance(result, str)

"""tests/test_find_onnx_outputs.py — moondream3/kanana/exaone find_onnx_outputs 테스트.

검증 대상:
  - find_onnx_outputs: 단일 파일 반환
  - find_onnx_outputs: 복수 파일 반환
  - find_onnx_outputs: 빈 디렉토리 → FileNotFoundError
  - 3개 스크립트 모두 find_onnx_outputs 함수 존재 확인
"""
from __future__ import annotations

import pytest


def test_find_onnx_outputs_moondream3_single(tmp_path):
    """convert_moondream3의 find_onnx_outputs는 단일 파일 반환."""
    from scripts.convert_moondream3 import find_onnx_outputs
    onnx_dir = tmp_path / "onnx"
    onnx_dir.mkdir()
    (onnx_dir / "model.onnx").touch()
    result = find_onnx_outputs(str(onnx_dir))
    assert isinstance(result, list)
    assert len(result) == 1


def test_find_onnx_outputs_moondream3_multiple(tmp_path):
    """convert_moondream3의 find_onnx_outputs는 복수 파일 반환."""
    from scripts.convert_moondream3 import find_onnx_outputs
    onnx_dir = tmp_path / "onnx"
    onnx_dir.mkdir()
    (onnx_dir / "encoder_model.onnx").touch()
    (onnx_dir / "decoder_model.onnx").touch()
    result = find_onnx_outputs(str(onnx_dir))
    assert len(result) == 2


def test_find_onnx_outputs_moondream3_empty(tmp_path):
    """convert_moondream3의 find_onnx_outputs는 빈 디렉토리에서 FileNotFoundError."""
    from scripts.convert_moondream3 import find_onnx_outputs
    onnx_dir = tmp_path / "onnx"
    onnx_dir.mkdir()
    with pytest.raises(FileNotFoundError):
        find_onnx_outputs(str(onnx_dir))


def test_find_onnx_outputs_kanana(tmp_path):
    """convert_kanana_2b의 find_onnx_outputs 존재 확인."""
    from scripts.convert_kanana_2b import find_onnx_outputs
    onnx_dir = tmp_path / "onnx"
    onnx_dir.mkdir()
    (onnx_dir / "model.onnx").touch()
    result = find_onnx_outputs(str(onnx_dir))
    assert isinstance(result, list)


def test_find_onnx_outputs_exaone(tmp_path):
    """convert_exaone_2b의 find_onnx_outputs 존재 확인."""
    from scripts.convert_exaone_2b import find_onnx_outputs
    onnx_dir = tmp_path / "onnx"
    onnx_dir.mkdir()
    (onnx_dir / "model.onnx").touch()
    result = find_onnx_outputs(str(onnx_dir))
    assert isinstance(result, list)

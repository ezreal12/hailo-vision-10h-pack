"""tests/test_convert_error_paths.py — 5종 변환 스크립트 오류 경로 E2E 테스트.

검증 대상:
  - SUPPORTED_QUANTS: 리스트 타입, 비어 있지 않음, int8 포함
  - compile_to_hef: Hailo DFC 미설치 시 적절한 예외 발생
  - validate_onnx_output: 존재하지 않는 파일 → FileNotFoundError
  - validate_onnx_output: 손상된 ONNX 파일 → 예외 발생

주의:
  - 모든 스크립트의 compile_to_hef 시그니처는 (onnx_path, quant, output_dir)
  - hailo 바이너리 부재 시 subprocess.run이 FileNotFoundError 직접 발생
  - onnx 라이브러리 미설치 시 ImportError 허용
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

# --- 각 변환 스크립트에서 공개 요소 import ---
from scripts.convert_qwen25_vl_3b import SUPPORTED_QUANTS as QWEN_QUANTS
from scripts.convert_qwen25_vl_3b import compile_to_hef as qwen_compile
from scripts.convert_qwen25_vl_3b import validate_onnx_output as qwen_validate

from scripts.convert_llama32_3b import SUPPORTED_QUANTS as LLAMA_QUANTS
from scripts.convert_llama32_3b import compile_to_hef as llama_compile
from scripts.convert_llama32_3b import validate_onnx_output as llama_validate

from scripts.convert_moondream3 import SUPPORTED_QUANTS as MOON_QUANTS
from scripts.convert_moondream3 import compile_to_hef as moon_compile
from scripts.convert_moondream3 import validate_onnx_output as moon_validate

from scripts.convert_kanana_2b import SUPPORTED_QUANTS as KANANA_QUANTS
from scripts.convert_kanana_2b import compile_to_hef as kanana_compile
from scripts.convert_kanana_2b import validate_onnx_output as kanana_validate

from scripts.convert_exaone_2b import SUPPORTED_QUANTS as EXAONE_QUANTS
from scripts.convert_exaone_2b import compile_to_hef as exaone_compile
from scripts.convert_exaone_2b import validate_onnx_output as exaone_validate


# ---------------------------------------------------------------------------
# SUPPORTED_QUANTS 검증
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("quants,name", [
    (QWEN_QUANTS, "qwen"),
    (LLAMA_QUANTS, "llama"),
    (MOON_QUANTS, "moondream"),
    (KANANA_QUANTS, "kanana"),
    (EXAONE_QUANTS, "exaone"),
])
def test_supported_quants_is_list(quants, name):
    """SUPPORTED_QUANTS는 리스트여야 한다."""
    assert isinstance(quants, list), f"{name}: SUPPORTED_QUANTS는 list여야 함"
    assert len(quants) >= 1, f"{name}: SUPPORTED_QUANTS가 비어있음"


@pytest.mark.parametrize("quants,name", [
    (QWEN_QUANTS, "qwen"),
    (LLAMA_QUANTS, "llama"),
    (MOON_QUANTS, "moondream"),
    (KANANA_QUANTS, "kanana"),
    (EXAONE_QUANTS, "exaone"),
])
def test_supported_quants_contains_int8(quants, name):
    """SUPPORTED_QUANTS에는 int8이 반드시 포함되어야 한다."""
    assert "int8" in quants, f"{name}: SUPPORTED_QUANTS에 int8 없음"


# ---------------------------------------------------------------------------
# compile_to_hef: Hailo DFC 미설치 환경에서 오류 발생
# ---------------------------------------------------------------------------
# 실제 시그니처: compile_to_hef(onnx_path: str, quant: str, output_dir: str)
# hailo 바이너리 부재 시 subprocess.run 이 FileNotFoundError 직접 발생
# returncode != 0 경우 RuntimeError 발생
# 따라서 허용 예외: (RuntimeError, FileNotFoundError, OSError)

@pytest.mark.parametrize("compile_fn,name", [
    (qwen_compile, "qwen"),
    (llama_compile, "llama"),
    (moon_compile, "moondream"),
    (kanana_compile, "kanana"),
    (exaone_compile, "exaone"),
])
def test_compile_to_hef_raises_without_hailo(compile_fn, name):
    """Hailo DFC 미설치 환경에서 compile_to_hef()는 오류를 발생시켜야 한다."""
    with tempfile.TemporaryDirectory() as tmp:
        dummy_onnx = str(Path(tmp) / "model.onnx")
        Path(dummy_onnx).write_bytes(b"fake onnx content")
        with pytest.raises((RuntimeError, FileNotFoundError, OSError)):
            compile_fn(dummy_onnx, "int8", tmp)


# ---------------------------------------------------------------------------
# validate_onnx_output 오류 경로
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("validate_fn,name", [
    (qwen_validate, "qwen"),
    (llama_validate, "llama"),
    (moon_validate, "moondream"),
    (kanana_validate, "kanana"),
    (exaone_validate, "exaone"),
])
def test_validate_onnx_file_not_found(validate_fn, name):
    """존재하지 않는 경로는 FileNotFoundError를 발생시켜야 한다."""
    with pytest.raises(FileNotFoundError):
        validate_fn("/nonexistent/path/model.onnx")


@pytest.mark.parametrize("validate_fn,name", [
    (qwen_validate, "qwen"),
    (llama_validate, "llama"),
    (moon_validate, "moondream"),
    (kanana_validate, "kanana"),
    (exaone_validate, "exaone"),
])
def test_validate_onnx_corrupted_file(validate_fn, name):
    """손상된 ONNX 파일은 예외를 발생시켜야 한다 (onnx 설치 시).

    onnx 미설치 환경에서는 ImportError가 발생하며, 이 또한 예외로 허용.
    """
    with tempfile.TemporaryDirectory() as tmp:
        bad_onnx = str(Path(tmp) / "bad.onnx")
        Path(bad_onnx).write_bytes(b"this is not valid onnx content")
        with pytest.raises((FileNotFoundError, ValueError, RuntimeError, ImportError)):
            validate_fn(bad_onnx)


def test_find_onnx_outputs_returns_existing_files(tmp_path):
    """find_onnx_outputs가 존재하는 ONNX 파일 경로 리스트를 반환해야 한다 (I-C05)."""
    from scripts.convert_moondream3 import find_onnx_outputs
    (tmp_path / "model.onnx").touch()
    result = find_onnx_outputs(str(tmp_path))
    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0].endswith("model.onnx")


def test_find_onnx_outputs_multiple_files(tmp_path):
    """find_onnx_outputs가 여러 ONNX 파일을 모두 반환해야 한다 (I-C05)."""
    from scripts.convert_moondream3 import find_onnx_outputs
    (tmp_path / "encoder.onnx").touch()
    (tmp_path / "decoder.onnx").touch()
    result = find_onnx_outputs(str(tmp_path))
    assert len(result) == 2

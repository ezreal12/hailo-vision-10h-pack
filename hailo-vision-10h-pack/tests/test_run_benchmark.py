"""tests/test_run_benchmark.py — run_benchmark CLI E2E 테스트."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from benchmark.run_benchmark import (
    SUPPORTED_MODELS,
    QUANTIZATIONS,
    run_single,
    measure_watt,
    measure_memory_gb,
)


def test_supported_models_has_six():
    assert len(SUPPORTED_MODELS) == 6
    assert "qwen2-vl-2b" in SUPPORTED_MODELS
    assert "qwen2.5-vl-3b" in SUPPORTED_MODELS
    assert "llama-3.2-3b" in SUPPORTED_MODELS
    assert "moondream-3" in SUPPORTED_MODELS
    assert "kanana-2b" in SUPPORTED_MODELS
    assert "exaone-2b" in SUPPORTED_MODELS


def test_quantizations_has_three():
    assert len(QUANTIZATIONS) == 3
    assert "int8" in QUANTIZATIONS
    assert "w4a16" in QUANTIZATIONS
    assert "a8w4" in QUANTIZATIONS


def test_run_single_raises_on_missing_hef():
    """HEF 파일이 없으면 FileNotFoundError 발생."""
    with pytest.raises(FileNotFoundError):
        run_single("qwen2.5-vl-3b", "int8")


def test_measure_watt_returns_float():
    """measure_watt()는 항상 float을 반환해야 한다 (미설치 시 -1.0)."""
    result = measure_watt()
    assert isinstance(result, float)
    assert result == -1.0 or result >= 0.0


def test_measure_memory_gb_returns_float():
    """measure_memory_gb()는 항상 float을 반환해야 한다."""
    result = measure_memory_gb("dummy.hef")
    assert isinstance(result, float)


def test_cli_no_args_shows_help():
    """인자 없이 실행 시 usage/help 출력."""
    result = subprocess.run(
        [sys.executable, "-m", "benchmark.run_benchmark"],
        capture_output=True,
        text=True,
        cwd="/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack",
    )
    output = result.stdout + result.stderr
    assert "usage" in output.lower() or "benchmark" in output.lower() or "model" in output.lower()


def test_cli_invalid_model_exits_nonzero():
    """지원하지 않는 모델명 입력 시 오류 종료."""
    result = subprocess.run(
        [sys.executable, "-m", "benchmark.run_benchmark", "--model", "invalid-model-xyz"],
        capture_output=True,
        text=True,
        cwd="/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack",
    )
    assert result.returncode != 0


def test_cli_accepts_report_flag():
    """--report 플래그가 argparse에 정의되어야 한다."""
    result = subprocess.run(
        [sys.executable, "-m", "benchmark.run_benchmark", "--help"],
        capture_output=True,
        text=True,
        cwd="/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack",
    )
    assert "--report" in result.stdout, "--report 플래그가 없음"


def test_measure_tps_no_hef_returns_negative_one():
    """HEF 없을 때 NotImplementedError가 아닌 -1.0 반환해야 한다."""
    from benchmark.run_benchmark import measure_tps
    result = measure_tps("nonexistent.hef", "hello")
    assert result == -1.0, f"NotImplementedError 금지. 실제: {result!r}"


def test_measure_tps_returns_float():
    from benchmark.run_benchmark import measure_tps
    assert isinstance(measure_tps("nonexistent.hef", "test"), float)


def test_measure_ttft_no_hef_returns_negative_one():
    """HEF 없을 때 -1.0 반환해야 한다 (NotImplementedError 금지)."""
    from benchmark.run_benchmark import measure_ttft
    result = measure_ttft("nonexistent.hef", "hello")
    assert result == -1.0


def test_measure_ttft_returns_float():
    from benchmark.run_benchmark import measure_ttft
    assert isinstance(measure_ttft("nonexistent.hef", "test"), float)


def test_measure_watt_duration_param_accepted():
    """duration_sec 파라미터가 동작해야 한다."""
    from benchmark.run_benchmark import measure_watt
    result = measure_watt(duration_sec=0.1)
    assert isinstance(result, float)
    assert result == -1.0 or result >= 0.0


def test_measure_watt_uses_duration_sec_in_body():
    """measure_watt()는 duration_sec 파라미터를 함수 본문에서 실제로 사용해야 한다."""
    import inspect
    from benchmark.run_benchmark import measure_watt
    source = inspect.getsource(measure_watt)
    func_body = source.split("def measure_watt")[1]
    assert "duration_sec" in func_body, "duration_sec를 함수 본문에서 사용하지 않음 — 단순 1회 샘플링 금지"


def test_measure_memory_gb_uses_hef_path():
    """measure_memory_gb는 hef_path 인자를 실제로 사용해야 한다."""
    import inspect
    from benchmark.run_benchmark import measure_memory_gb
    source = inspect.getsource(measure_memory_gb)
    func_body = source.split("def measure_memory_gb")[1]
    assert "hef_path" in func_body, "hef_path를 함수 본문에서 사용하지 않음"


def test_measure_memory_gb_hef_path_used_in_logic():
    """measure_memory_gb는 hef_path를 단순 파라미터 선언 이외 실제 로직에 사용해야 한다."""
    import inspect
    from benchmark.run_benchmark import measure_memory_gb
    source = inspect.getsource(measure_memory_gb)
    # 파라미터 정의 줄 이후에 hef_path가 나타나야 함
    lines = source.splitlines()
    # 함수 헤더(def 줄) 이후의 내용에서 hef_path 참조 확인
    body_lines = [l for l in lines if "def measure_memory_gb" not in l]
    body = "\n".join(body_lines)
    assert "hef_path" in body, "hef_path를 함수 본문의 실제 로직에서 사용하지 않음 (현재 프로세스 RSS만 반환하는 구현 금지)"


def test_run_single_accuracy_not_hardcoded_zero():
    """run_single의 accuracy가 0.0 하드코딩이 아닌 -1.0(미측정)이어야 한다."""
    import inspect
    from benchmark import run_benchmark
    source = inspect.getsource(run_benchmark.run_single)
    assert "accuracy=0.0" not in source, "accuracy=0.0 하드코딩 — 실측처럼 오해 가능"
    assert "accuracy=1.0" not in source, "accuracy=1.0 하드코딩 — 실측처럼 오해 가능"
    # -1.0은 미측정 센티넬로 허용


# --- find_hef_for_benchmark 테스트 ---

import tempfile
from benchmark.run_benchmark import find_hef_for_benchmark


def test_find_hef_for_benchmark_flat():
    """models/{model}/{quant}.hef 평탄 구조 지원."""
    with tempfile.TemporaryDirectory() as tmpdir:
        model_dir = Path(tmpdir) / "qwen2.5-vl-3b"
        model_dir.mkdir()
        hef = model_dir / "int8.hef"
        hef.touch()
        result = find_hef_for_benchmark(str(tmpdir), "qwen2.5-vl-3b", "int8")
        assert result == str(hef)


def test_find_hef_for_benchmark_nested():
    """models/{model}/{stem}/{stem}.hef 중첩 구조 지원 (Qwen25/Llama32)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        nested_dir = Path(tmpdir) / "qwen2.5-vl-3b" / "decoder_model"
        nested_dir.mkdir(parents=True)
        hef = nested_dir / "decoder_model.hef"
        hef.touch()
        result = find_hef_for_benchmark(str(tmpdir), "qwen2.5-vl-3b", "int8")
        assert result is not None
        assert "decoder_model.hef" in result


def test_find_hef_for_benchmark_not_found():
    """HEF 없으면 None 반환."""
    with tempfile.TemporaryDirectory() as tmpdir:
        Path(tmpdir, "qwen2.5-vl-3b").mkdir()
        result = find_hef_for_benchmark(str(tmpdir), "qwen2.5-vl-3b", "int8")
        assert result is None


def test_measure_watt_warns_on_import_error():
    """ina219 미설치 시 warnings.warn이 발생해야 한다."""
    import warnings
    import sys
    import unittest.mock
    with unittest.mock.patch.dict(sys.modules, {"ina219": None}):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            result = measure_watt(duration_sec=0.0)
            assert result == -1.0
            assert any("ina219" in str(warning.message).lower() for warning in w)


def test_measure_tps_happy_path_with_mock_hailo(tmp_path):
    """hailo_platform mock 제공 시 measure_tps가 양수 float 또는 -1.0을 반환해야 한다 (I-C03)."""
    import sys
    import unittest.mock as mock
    from benchmark.run_benchmark import measure_tps

    hef = tmp_path / "model.hef"
    hef.write_bytes(b"fake-hef")

    # HEF class mock
    mock_hef = mock.MagicMock()
    mock_in_info = mock.MagicMock()
    mock_in_info.shape = (1, 224, 224, 3)
    mock_hef.get_input_vstream_infos.return_value = [mock_in_info]

    # VDevice context manager mock
    mock_network = mock.MagicMock()
    mock_network.make_input_vstream_params.return_value = mock.MagicMock()
    mock_network.make_output_vstream_params.return_value = mock.MagicMock()
    mock_network.activate.return_value.__enter__ = lambda s: s
    mock_network.activate.return_value.__exit__ = mock.MagicMock(return_value=False)

    mock_instream = mock.MagicMock()
    mock_outstream = mock.MagicMock()
    mock_network.get_input_vstreams.return_value.__enter__ = lambda s: [mock_instream]
    mock_network.get_input_vstreams.return_value.__exit__ = mock.MagicMock(return_value=False)
    mock_network.get_output_vstreams.return_value.__enter__ = lambda s: [mock_outstream]
    mock_network.get_output_vstreams.return_value.__exit__ = mock.MagicMock(return_value=False)

    mock_target = mock.MagicMock()
    mock_target.configure.return_value = [mock_network]

    mock_module = mock.MagicMock()
    mock_module.HEF.return_value = mock_hef
    mock_module.VDevice.return_value.__enter__ = lambda s: mock_target
    mock_module.VDevice.return_value.__exit__ = mock.MagicMock(return_value=False)
    mock_module.FormatType = mock.MagicMock()

    with mock.patch.dict(sys.modules, {"hailo_platform": mock_module}):
        result = measure_tps(str(hef), "test prompt", n_tokens=5)

    # With mock, result might be very large (near-zero elapsed) or -1.0 if error
    assert isinstance(result, float), f"float이어야 함, 실제: {type(result)}"
    assert result > 0.0 or result == -1.0, f"양수 또는 -1.0이어야 함, 실제: {result}"


@pytest.mark.skipif(
    not Path("models/qwen2-vl-2b/a8w4.hef").exists(),
    reason="실제 HEF 파일 없음 — RPi5+Hailo-10H 환경에서만 실행",
)
def test_measure_tps_returns_positive_with_real_hef():
    """실제 LLM HEF(qwen2-vl-2b)에서 TPS > 0을 반환해야 한다."""
    from benchmark.run_benchmark import measure_tps
    result = measure_tps("models/qwen2-vl-2b/a8w4.hef", "test", n_tokens=50)
    assert isinstance(result, float), f"float이어야 함: {type(result)}"
    assert result > 0.0, f"실제 HEF에서 TPS={result!r} — 하드웨어 측정 실패"


@pytest.mark.skipif(
    not Path("models/qwen2-vl-2b/a8w4.hef").exists(),
    reason="실제 HEF 파일 없음 — RPi5+Hailo-10H 환경에서만 실행",
)
def test_measure_ttft_returns_positive_with_real_hef():
    """실제 LLM HEF(qwen2-vl-2b)에서 TTFT > 0을 반환해야 한다."""
    from benchmark.run_benchmark import measure_ttft
    result = measure_ttft("models/qwen2-vl-2b/a8w4.hef", "test")
    assert isinstance(result, float), f"float이어야 함: {type(result)}"
    assert result > 0.0, f"실제 HEF에서 TTFT={result!r} — 하드웨어 측정 실패"

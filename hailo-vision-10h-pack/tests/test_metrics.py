import pytest
from benchmark.metrics import BenchmarkResult, Axis


def test_benchmark_result_has_five_axes():
    result = BenchmarkResult(
        model_name="qwen2.5-vl-3b",
        quantization="int8",
        accuracy=0.72,
        fps=7.04,
        memory_gb=2.1,
        watt=2.5,
        ttft_ms=930.0,
    )
    assert result.accuracy == 0.72
    assert result.fps == 7.04
    assert result.memory_gb == 2.1
    assert result.watt == 2.5
    assert result.ttft_ms == 930.0


def test_benchmark_result_to_dict_has_seven_keys():
    result = BenchmarkResult(
        model_name="llama-3.2-3b",
        quantization="w4a16",
        accuracy=0.68,
        fps=3.2,
        memory_gb=1.6,
        watt=2.3,
        ttft_ms=380.0,
    )
    d = result.to_dict()
    assert d["model_name"] == "llama-3.2-3b"
    assert d["quantization"] == "w4a16"
    assert len(d) == 7  # 5축 + model_name + quantization


def test_axis_enum_has_five_values():
    assert len(Axis) == 5
    axis_values = {a.value for a in Axis}
    assert "accuracy" in axis_values
    assert "fps" in axis_values
    assert "memory_gb" in axis_values
    assert "watt" in axis_values
    assert "ttft_ms" in axis_values


def test_benchmark_result_immutable_fields():
    result = BenchmarkResult(
        model_name="moondream-3",
        quantization="a8w4",
        accuracy=0.61,
        fps=12.5,
        memory_gb=0.9,
        watt=1.8,
        ttft_ms=210.0,
    )
    assert result.model_name == "moondream-3"
    assert result.quantization == "a8w4"


def test_benchmark_result_negative_watt_allowed():
    """RPi 미환경에서는 watt=-1.0 반환 허용"""
    result = BenchmarkResult(
        model_name="kanana-2b",
        quantization="int8",
        accuracy=0.0,
        fps=0.0,
        memory_gb=0.0,
        watt=-1.0,
        ttft_ms=0.0,
    )
    assert result.watt == -1.0


def test_benchmark_result_negative_accuracy_allowed_as_sentinel():
    """accuracy=-1.0은 '미측정' 센티넬로 허용되어야 한다 (I-C14)."""
    result = BenchmarkResult(
        model_name="test-model",
        quantization="int8",
        accuracy=-1.0,
        fps=7.0,
        memory_gb=2.5,
        watt=-1.0,
        ttft_ms=142.0,
    )
    assert result.accuracy == -1.0


def test_benchmark_result_accuracy_zero_is_valid_measurement():
    """accuracy=0.0은 실제 측정값(0% 정확도)으로 허용되어야 한다 (I-C14)."""
    result = BenchmarkResult(
        model_name="test-model",
        quantization="int8",
        accuracy=0.0,
        fps=7.0,
        memory_gb=2.5,
        watt=3.0,
        ttft_ms=142.0,
    )
    assert result.accuracy == 0.0

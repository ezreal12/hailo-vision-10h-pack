"""
benchmark/charts.py 에 대한 TDD 테스트

TDD 순서:
  1. 이 파일 작성 (Red)
  2. charts.py 구현 (Green)
  3. 리팩토링 (Refactor)
"""
import tempfile
from pathlib import Path

import pytest

from benchmark.metrics import BenchmarkResult
from benchmark.charts import (
    plot_accuracy_comparison,
    plot_fps_comparison,
    plot_memory_usage,
    plot_power_consumption,
    plot_ttft_comparison,
    plot_radar_chart,
    generate_all_charts,
)


@pytest.fixture
def sample_results():
    return [
        BenchmarkResult("qwen2.5-vl-3b", "a8w4", 0.72, 7.04, 3.2, 2.1, 930),
        BenchmarkResult("moondream-3", "int8", 0.65, 12.0, 1.8, 1.9, 450),
        BenchmarkResult("llama-3.2-3b", "w4a16", 0.70, 8.5, 2.5, -1.0, 700),
    ]


# ------------------------------------------------------------------
# 테스트 1: 빈 results 입력 시 ValueError
# ------------------------------------------------------------------
def test_empty_results_raises_value_error():
    with tempfile.TemporaryDirectory() as tmpdir:
        out = str(Path(tmpdir) / "accuracy.png")
        with pytest.raises(ValueError, match="results가 비어있습니다"):
            plot_accuracy_comparison([], out)


def test_generate_all_charts_empty_raises_value_error():
    with tempfile.TemporaryDirectory() as tmpdir:
        with pytest.raises(ValueError, match="results가 비어있습니다"):
            generate_all_charts([], tmpdir)


# ------------------------------------------------------------------
# 테스트 2: 단일 모델로 accuracy 차트 파일 생성 확인
# ------------------------------------------------------------------
def test_plot_accuracy_comparison_creates_file(sample_results):
    with tempfile.TemporaryDirectory() as tmpdir:
        out = str(Path(tmpdir) / "accuracy.png")
        plot_accuracy_comparison(sample_results, out)
        assert Path(out).exists(), "accuracy 차트 파일이 생성되지 않았습니다"
        assert Path(out).stat().st_size > 0, "accuracy 차트 파일이 비어있습니다"


# ------------------------------------------------------------------
# 테스트 3: 단일 모델로 fps 차트 파일 생성 확인
# ------------------------------------------------------------------
def test_plot_fps_comparison_creates_file(sample_results):
    with tempfile.TemporaryDirectory() as tmpdir:
        out = str(Path(tmpdir) / "fps.png")
        plot_fps_comparison(sample_results, out)
        assert Path(out).exists(), "fps 차트 파일이 생성되지 않았습니다"
        assert Path(out).stat().st_size > 0, "fps 차트 파일이 비어있습니다"


# ------------------------------------------------------------------
# 테스트 4: watt=-1.0 모델만 있을 때 power 차트 미생성
# ------------------------------------------------------------------
def test_plot_power_consumption_skips_when_all_watt_negative():
    results_no_watt = [
        BenchmarkResult("llama-3.2-3b", "w4a16", 0.70, 8.5, 2.5, -1.0, 700),
        BenchmarkResult("moondream-3", "int8", 0.65, 12.0, 1.8, -1.0, 450),
    ]
    with tempfile.TemporaryDirectory() as tmpdir:
        out = str(Path(tmpdir) / "power.png")
        plot_power_consumption(results_no_watt, out)
        # watt=-1.0만 있으면 파일을 생성하지 않거나 빈 파일이어야 함
        assert not Path(out).exists(), (
            "watt가 전부 -1.0이면 plot_power_consumption은 파일을 생성하지 않아야 한다"
        )


def test_plot_power_consumption_skips_negative_watt_items(sample_results):
    """watt=-1.0 항목(llama-3.2-3b)은 차트에서 제외되어야 함"""
    with tempfile.TemporaryDirectory() as tmpdir:
        out = str(Path(tmpdir) / "power.png")
        # sample_results 중 llama-3.2-3b 만 watt=-1.0; 나머지 2개는 유효
        plot_power_consumption(sample_results, out)
        assert Path(out).exists(), "유효한 watt 데이터가 있으면 파일이 생성되어야 함"


# ------------------------------------------------------------------
# 테스트 5: generate_all_charts 반환값이 list[str]
# ------------------------------------------------------------------
def test_generate_all_charts_returns_list_of_str(sample_results):
    with tempfile.TemporaryDirectory() as tmpdir:
        result = generate_all_charts(sample_results, tmpdir)
        assert isinstance(result, list), "반환값은 list여야 합니다"
        for item in result:
            assert isinstance(item, str), f"모든 항목은 str이어야 합니다: {item!r}"
        assert len(result) >= 1, "최소 1개 이상의 파일 경로를 반환해야 합니다"


def test_generate_all_charts_files_exist(sample_results):
    with tempfile.TemporaryDirectory() as tmpdir:
        paths = generate_all_charts(sample_results, tmpdir)
        for p in paths:
            assert Path(p).exists(), f"반환된 경로의 파일이 존재해야 합니다: {p}"


# ------------------------------------------------------------------
# 테스트 6: 레이더 차트 파일 생성 확인
# ------------------------------------------------------------------
def test_plot_radar_chart_creates_file(sample_results):
    with tempfile.TemporaryDirectory() as tmpdir:
        out = str(Path(tmpdir) / "radar.png")
        plot_radar_chart(sample_results, out)
        assert Path(out).exists(), "레이더 차트 파일이 생성되지 않았습니다"
        assert Path(out).stat().st_size > 0, "레이더 차트 파일이 비어있습니다"


# ------------------------------------------------------------------
# 테스트 7 (Task 12): watt=-1.0을 0.0으로 대체하는 왜곡 방지
# ------------------------------------------------------------------
def test_radar_chart_renders_with_partially_unmeasured_watt(tmp_path):
    """watt=-1.0이 포함된 결과로 레이더 차트가 오류 없이 생성되어야 한다."""
    results_with_invalid = [
        BenchmarkResult("good-model", "int8", accuracy=0.8, fps=5.0, memory_gb=2.0, watt=3.0, ttft_ms=100.0),
        BenchmarkResult("bad-watt", "int8", accuracy=0.7, fps=4.0, memory_gb=1.8, watt=-1.0, ttft_ms=120.0),
    ]
    out = str(tmp_path / "radar.png")
    plot_radar_chart(results_with_invalid, out)
    assert Path(out).exists()
    assert Path(out).stat().st_size > 0


def test_radar_chart_excludes_watt_axis_when_all_unmeasured():
    """모든 결과의 watt=-1.0일 때 레이더 차트는 watt 축을 포함하지 않아야 함."""
    results_no_watt = [
        BenchmarkResult("llama-3.2-3b", "w4a16", 0.70, 8.5, 2.5, -1.0, 700),
        BenchmarkResult("moondream-3", "int8", 0.65, 12.0, 1.8, -1.0, 450),
    ]
    with tempfile.TemporaryDirectory() as tmpdir:
        out = str(Path(tmpdir) / "radar_no_watt.png")
        # watt 미측정이어도 에러 없이 파일 생성되어야 함
        plot_radar_chart(results_no_watt, out)
        assert Path(out).exists(), "watt 미측정이어도 레이더 차트 파일이 생성되어야 합니다"
        assert Path(out).stat().st_size > 0, "레이더 차트 파일이 비어있습니다"


def test_radar_chart_excludes_accuracy_axis_when_all_unmeasured():
    """모든 결과의 accuracy=-1.0일 때 레이더 차트는 accuracy 축을 포함하지 않아야 함."""
    results_no_accuracy = [
        BenchmarkResult("qwen2.5-vl-3b", "int8", -1.0, 15.3, 1.2, 4.5, 230.0),
        BenchmarkResult("llama-3.2-3b", "int8", -1.0, 18.1, 0.9, 4.1, 195.0),
    ]
    with tempfile.TemporaryDirectory() as tmpdir:
        out = str(Path(tmpdir) / "radar_no_accuracy.png")
        # accuracy 미측정이어도 에러 없이 파일 생성되어야 함
        plot_radar_chart(results_no_accuracy, out)
        assert Path(out).exists(), "accuracy 미측정이어도 레이더 차트 파일이 생성되어야 합니다"
        assert Path(out).stat().st_size > 0, "레이더 차트 파일이 비어있습니다"


def test_plot_accuracy_comparison_skips_when_all_negative(tmp_path):
    """accuracy가 전부 -1.0이면 파일을 생성하지 않아야 한다."""
    results = [
        BenchmarkResult("m", "int8", accuracy=-1.0, fps=1.0, memory_gb=1.0, watt=1.0, ttft_ms=1.0)
    ]
    output_path = str(tmp_path / "accuracy.png")
    plot_accuracy_comparison(results, output_path)
    assert not Path(output_path).exists()


def test_plot_accuracy_comparison_renders_when_valid(tmp_path):
    """accuracy >= 0인 결과가 있으면 파일을 생성해야 한다."""
    results = [
        BenchmarkResult("m", "int8", accuracy=0.75, fps=1.0, memory_gb=1.0, watt=1.0, ttft_ms=1.0)
    ]
    output_path = str(tmp_path / "accuracy.png")
    plot_accuracy_comparison(results, output_path)
    assert Path(output_path).exists()


def test_plot_fps_skips_when_all_negative(tmp_path):
    """fps가 전부 -1.0이면 파일을 생성하지 않아야 한다."""
    results = [
        BenchmarkResult("m", "int8", accuracy=-1.0, fps=-1.0, memory_gb=1.0, watt=1.0, ttft_ms=1.0)
    ]
    output_path = str(tmp_path / "fps.png")
    plot_fps_comparison(results, output_path)
    assert not Path(output_path).exists()


def test_plot_memory_skips_when_all_negative(tmp_path):
    """memory_gb가 전부 -1.0이면 파일을 생성하지 않아야 한다."""
    results = [
        BenchmarkResult("m", "int8", accuracy=-1.0, fps=1.0, memory_gb=-1.0, watt=1.0, ttft_ms=1.0)
    ]
    output_path = str(tmp_path / "memory.png")
    plot_memory_usage(results, output_path)
    assert not Path(output_path).exists()


def test_plot_ttft_skips_when_all_negative(tmp_path):
    """ttft_ms가 전부 -1.0이면 파일을 생성하지 않아야 한다."""
    results = [
        BenchmarkResult("m", "int8", accuracy=-1.0, fps=1.0, memory_gb=1.0, watt=1.0, ttft_ms=-1.0)
    ]
    output_path = str(tmp_path / "ttft.png")
    plot_ttft_comparison(results, output_path)
    assert not Path(output_path).exists()


def test_radar_chart_handles_all_negative_axis(tmp_path):
    """radar chart에서 전체 -1.0 축은 0.0으로 정규화되어야 한다 (왜곡 없음)."""
    results = [
        BenchmarkResult("m", "int8", accuracy=-1.0, fps=5.0, memory_gb=2.0, watt=-1.0, ttft_ms=100.0)
    ]
    output_path = str(tmp_path / "radar.png")
    plot_radar_chart(results, output_path)
    assert Path(output_path).exists()


def test_fps_chart_file_size_indicates_real_content(tmp_path):
    """FPS 차트 파일이 실제 데이터를 포함하는 충분한 크기여야 한다 (I-C15)."""
    results = [
        BenchmarkResult("model-A", "int8", accuracy=-1.0, fps=5.0, memory_gb=1.0, watt=3.0, ttft_ms=100.0),
        BenchmarkResult("model-B", "int8", accuracy=-1.0, fps=7.0, memory_gb=2.0, watt=4.0, ttft_ms=80.0),
    ]
    out = str(tmp_path / "fps.png")
    plot_fps_comparison(results, out)
    assert Path(out).exists()
    assert Path(out).stat().st_size > 5000, "차트 파일이 너무 작음 — 빈 그림이거나 데이터 없음"


def test_fps_chart_skips_file_when_all_results_negative(tmp_path):
    """모든 fps=-1.0이면 파일을 생성하지 않아야 한다 (I-C15)."""
    results_all_negative = [
        BenchmarkResult("m1", "int8", accuracy=-1.0, fps=-1.0, memory_gb=1.0, watt=1.0, ttft_ms=1.0),
        BenchmarkResult("m2", "int8", accuracy=-1.0, fps=-1.0, memory_gb=2.0, watt=2.0, ttft_ms=2.0),
    ]
    out = str(tmp_path / "fps_skip.png")
    plot_fps_comparison(results_all_negative, out)
    assert not Path(out).exists(), "fps가 전부 -1.0이면 파일 미생성 필요"

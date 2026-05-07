"""tests/test_compare.py — 플랫폼 비교 차트 TDD (Red 단계)"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from benchmark.compare import (
    PlatformResult,
    plot_tps_comparison,
    plot_power_efficiency,
    plot_price_performance,
    generate_comparison_charts,
)


def _sample_results() -> list[PlatformResult]:
    return [
        PlatformResult("Hailo-10H", "Qwen2.5-VL-3B", tps=7.04, watt=2.5, price_usd=70.0),
        PlatformResult("Jetson Orin Nano", "Qwen2.5-VL-3B", tps=12.3, watt=10.0, price_usd=249.0),
        PlatformResult("RPi5 CPU", "Qwen2.5-VL-3B", tps=0.8, watt=5.0, price_usd=80.0),
    ]


class TestPlatformResult:
    def test_fields_accessible(self):
        r = PlatformResult("Hailo-10H", "Qwen2.5-VL-3B", tps=7.04, watt=2.5, price_usd=70.0)
        assert r.platform == "Hailo-10H"
        assert r.model_name == "Qwen2.5-VL-3B"
        assert r.tps == 7.04
        assert r.watt == 2.5
        assert r.price_usd == 70.0

    def test_efficiency_property(self):
        r = PlatformResult("Hailo-10H", "Qwen2.5-VL-3B", tps=7.04, watt=2.5, price_usd=70.0)
        assert abs(r.tps_per_watt - 7.04 / 2.5) < 1e-6

    def test_price_performance_property(self):
        r = PlatformResult("Hailo-10H", "Qwen2.5-VL-3B", tps=7.04, watt=2.5, price_usd=70.0)
        assert abs(r.tps_per_dollar - 7.04 / 70.0) < 1e-6


class TestPlotTpsComparison:
    def test_creates_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tps.png")
            plot_tps_comparison(_sample_results(), path)
            assert Path(path).exists()

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            plot_tps_comparison([], "/tmp/irrelevant.png")


class TestPlotPowerEfficiency:
    def test_creates_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "efficiency.png")
            plot_power_efficiency(_sample_results(), path)
            assert Path(path).exists()

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            plot_power_efficiency([], "/tmp/irrelevant.png")


class TestPlotPricePerformance:
    def test_creates_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "price_perf.png")
            plot_price_performance(_sample_results(), path)
            assert Path(path).exists()

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            plot_price_performance([], "/tmp/irrelevant.png")


class TestGenerateComparisonCharts:
    def test_returns_three_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = generate_comparison_charts(_sample_results(), output_dir=tmp)
            assert len(paths) == 3
            for p in paths:
                assert Path(p).exists()

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            generate_comparison_charts([], output_dir="/tmp")


# ------------------------------------------------------------------
# Task 13: BenchmarkResult → PlatformResult 어댑터
# ------------------------------------------------------------------
def test_benchmark_results_to_platform_adapter():
    """BenchmarkResult 리스트를 PlatformResult로 변환할 수 있어야 한다."""
    from benchmark.compare import benchmark_results_to_platform
    from benchmark.metrics import BenchmarkResult

    results = [
        BenchmarkResult("qwen2.5-vl-3b", "int8", -1.0, 15.3, 1.2, 4.5, 230.0),
        BenchmarkResult("llama-3.2-3b", "int8", -1.0, 18.1, 0.9, 4.1, 195.0),
    ]
    platform = benchmark_results_to_platform(results, platform_name="Hailo-10H RPi5")
    assert platform.name == "Hailo-10H RPi5"
    assert len(platform.results) == 2


def test_benchmark_results_to_platform_returns_platform_result_list():
    """반환 결과가 generate_comparison_charts()에 직접 전달 가능해야 한다."""
    from benchmark.compare import benchmark_results_to_platform, generate_comparison_charts
    from benchmark.metrics import BenchmarkResult
    br = BenchmarkResult("qwen2.5-vl-3b", "int8", accuracy=-1.0, fps=7.04, memory_gb=2.5, watt=2.5, ttft_ms=142.0)
    platform_results = benchmark_results_to_platform([br], "Hailo-10H", price_usd=70.0)
    assert isinstance(platform_results, list)
    assert all(hasattr(r, "tps") for r in platform_results)

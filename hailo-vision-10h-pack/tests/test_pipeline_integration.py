"""tests/test_pipeline_integration.py — 벤치마크 전체 파이프라인 통합 테스트."""
from __future__ import annotations

import csv
import tempfile
from pathlib import Path

import pytest

from benchmark.metrics import BenchmarkResult
from benchmark.reporter import generate_report
from benchmark.charts import generate_all_charts
from benchmark.compare import PlatformResult, generate_comparison_charts


# BenchmarkResult(model_name, quantization, accuracy, fps, memory_gb, watt, ttft_ms)
FIVE_MODELS = [
    BenchmarkResult("qwen2.5-vl-3b", "a8w4",  0.72, 7.04, 3.2,  2.1,  930.0),
    BenchmarkResult("llama-3.2-3b",  "w4a16", 0.68, 3.2,  1.6, -1.0,  380.0),
    BenchmarkResult("moondream-3",   "int8",  0.61, 12.5, 0.9,  1.8,  210.0),
    BenchmarkResult("kanana-2b",     "int8",  0.55, 4.1,  1.5,  1.9,  450.0),
    BenchmarkResult("exaone-2b",     "w4a16", 0.63, 5.8,  2.0,  2.0,  520.0),
]

THREE_PLATFORMS = [
    PlatformResult("Hailo-10H",        "Qwen2.5-VL-3B", tps=7.04,  watt=2.5,  price_usd=70.0),
    PlatformResult("Jetson Orin Nano", "Qwen2.5-VL-3B", tps=12.3,  watt=10.0, price_usd=249.0),
    PlatformResult("RPi5 CPU",         "Qwen2.5-VL-3B", tps=0.8,   watt=5.0,  price_usd=80.0),
]


class TestCSVRoundtrip:
    """BenchmarkResult → CSV → 파싱 → 원본 데이터 일치 검증."""

    def test_all_models_saved_to_csv(self, tmp_path):
        """5개 모델이 모두 CSV에 저장되어야 한다."""
        report_dir = str(tmp_path / "reports")
        generate_report(FIVE_MODELS, output_dir=report_dir)
        csv_path = tmp_path / "reports" / "benchmark_results.csv"
        assert csv_path.exists(), "benchmark_results.csv 파일이 생성되지 않음"
        with open(csv_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 5, f"5개 행 기대, 실제: {len(rows)}"

    def test_csv_model_names_preserved(self, tmp_path):
        """CSV에 모든 모델명이 보존되어야 한다."""
        report_dir = str(tmp_path / "reports")
        generate_report(FIVE_MODELS, output_dir=report_dir)
        csv_path = tmp_path / "reports" / "benchmark_results.csv"
        with open(csv_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        model_names = {r["model_name"] for r in rows}
        assert "qwen2.5-vl-3b" in model_names, "qwen2.5-vl-3b가 CSV에 없음"
        assert "exaone-2b" in model_names, "exaone-2b가 CSV에 없음"

    def test_negative_watt_preserved_in_csv(self, tmp_path):
        """watt=-1.0이 CSV에 -1.0으로 저장되어야 한다."""
        report_dir = str(tmp_path / "reports")
        generate_report(FIVE_MODELS, output_dir=report_dir)
        csv_path = tmp_path / "reports" / "benchmark_results.csv"
        with open(csv_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        llama_row = next(
            (r for r in rows if r["model_name"] == "llama-3.2-3b"), None
        )
        assert llama_row is not None, "llama-3.2-3b 행이 CSV에 없음"
        assert float(llama_row["watt"]) == pytest.approx(-1.0), (
            f"watt=-1.0 기대, 실제: {llama_row['watt']}"
        )

    def test_csv_all_fields_present(self, tmp_path):
        """CSV 헤더에 BenchmarkResult의 모든 필드가 포함되어야 한다."""
        report_dir = str(tmp_path / "reports")
        generate_report(FIVE_MODELS, output_dir=report_dir)
        csv_path = tmp_path / "reports" / "benchmark_results.csv"
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []
        expected_fields = {"model_name", "quantization", "accuracy", "fps", "memory_gb", "watt", "ttft_ms"}
        assert expected_fields.issubset(set(fieldnames)), (
            f"누락된 필드: {expected_fields - set(fieldnames)}"
        )


class TestBenchmarkToCharts:
    """BenchmarkResult → generate_all_charts → PNG 파일 생성 검증."""

    def test_charts_created_for_five_models(self, tmp_path):
        """5개 모델로 5개 이상의 차트가 생성되어야 한다."""
        paths = generate_all_charts(FIVE_MODELS, output_dir=str(tmp_path))
        assert len(paths) >= 5, f"5개 이상 차트 기대, 실제: {len(paths)}"
        for p in paths:
            assert Path(p).exists(), f"차트 파일 없음: {p}"
            assert Path(p).stat().st_size > 0, f"빈 차트 파일: {p}"

    def test_chart_files_are_png(self, tmp_path):
        """생성된 모든 차트 파일은 .png 확장자여야 한다."""
        paths = generate_all_charts(FIVE_MODELS, output_dir=str(tmp_path))
        for p in paths:
            assert p.endswith(".png"), f"PNG가 아닌 차트 파일: {p}"

    def test_expected_chart_filenames_created(self, tmp_path):
        """accuracy, fps, memory, ttft, radar 차트 파일이 반드시 생성되어야 한다."""
        paths = generate_all_charts(FIVE_MODELS, output_dir=str(tmp_path))
        names = {Path(p).name for p in paths}
        required = {"accuracy.png", "fps.png", "memory.png", "ttft.png", "radar.png"}
        missing = required - names
        assert not missing, f"누락된 차트 파일: {missing}"

    def test_power_chart_created_when_valid_watt_exists(self, tmp_path):
        """watt>=0인 모델이 존재하면 power.png 차트가 생성되어야 한다."""
        # FIVE_MODELS에는 watt>=0인 모델이 4개 있으므로 power.png 생성됨
        paths = generate_all_charts(FIVE_MODELS, output_dir=str(tmp_path))
        names = {Path(p).name for p in paths}
        assert "power.png" in names, "유효한 watt 데이터가 있어도 power.png가 생성되지 않음"


class TestComparisonCharts:
    """PlatformResult → generate_comparison_charts → 3개 PNG 검증."""

    def test_three_comparison_charts_created(self, tmp_path):
        """3개 비교 차트가 생성되어야 한다."""
        paths = generate_comparison_charts(THREE_PLATFORMS, output_dir=str(tmp_path))
        assert len(paths) == 3, f"3개 비교 차트 기대, 실제: {len(paths)}"
        for p in paths:
            assert Path(p).exists(), f"비교 차트 파일 없음: {p}"

    def test_comparison_chart_filenames(self, tmp_path):
        """비교 차트 파일명이 정확히 일치해야 한다."""
        paths = generate_comparison_charts(THREE_PLATFORMS, output_dir=str(tmp_path))
        names = {Path(p).name for p in paths}
        assert "compare_tps.png" in names, "compare_tps.png 없음"
        assert "compare_efficiency.png" in names, "compare_efficiency.png 없음"
        assert "compare_price_perf.png" in names, "compare_price_perf.png 없음"

    def test_comparison_charts_are_nonempty_files(self, tmp_path):
        """비교 차트 파일은 빈 파일이 아니어야 한다."""
        paths = generate_comparison_charts(THREE_PLATFORMS, output_dir=str(tmp_path))
        for p in paths:
            assert Path(p).stat().st_size > 0, f"빈 차트 파일: {p}"


class TestFullPipeline:
    """generate_report (CSV + print) + generate_all_charts 연동 검증."""

    def test_report_and_charts_in_same_run(self, tmp_path):
        """리포트(CSV)와 차트를 동일 실행에서 동시에 생성할 수 있어야 한다."""
        report_dir = str(tmp_path / "benchmark_output")
        charts_dir = str(tmp_path / "benchmark_output" / "charts")
        # 리포트 생성 (CSV)
        generate_report(FIVE_MODELS, output_dir=report_dir)
        # 차트 생성
        chart_paths = generate_all_charts(FIVE_MODELS, output_dir=charts_dir)
        # CSV 존재 확인
        csv_path = tmp_path / "benchmark_output" / "benchmark_results.csv"
        assert csv_path.exists(), "리포트 CSV 없음"
        # 차트 5개 이상 존재 확인
        assert len(chart_paths) >= 5, f"차트 파일 부족: {len(chart_paths)}개"

    def test_pipeline_output_isolation_between_runs(self, tmp_path):
        """서로 다른 output_dir로 실행해도 파일이 분리되어야 한다."""
        dir_a = str(tmp_path / "run_a")
        dir_b = str(tmp_path / "run_b")
        generate_report(FIVE_MODELS[:2], output_dir=dir_a)
        generate_report(FIVE_MODELS[2:], output_dir=dir_b)
        # 각 디렉토리에 별도 CSV 생성
        assert (tmp_path / "run_a" / "benchmark_results.csv").exists()
        assert (tmp_path / "run_b" / "benchmark_results.csv").exists()

    def test_generate_report_prints_summary(self, tmp_path, capsys):
        """generate_report는 표준 출력에 요약 테이블을 출력해야 한다."""
        generate_report(FIVE_MODELS, output_dir=str(tmp_path / "reports"))
        captured = capsys.readouterr()
        # print_summary의 헤더 텍스트 확인
        assert "모델" in captured.out, "표준 출력에 모델 헤더가 없음"
        # 결과 저장 메시지 확인
        assert "결과 저장" in captured.out, "결과 저장 메시지가 없음"

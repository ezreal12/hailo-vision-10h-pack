import csv
import json
import tempfile
from pathlib import Path
import pytest
from benchmark.metrics import BenchmarkResult
from benchmark.reporter import generate_report, print_summary, results_to_csv


def make_results():
    return [
        BenchmarkResult("qwen2.5-vl-3b", "int8", 0.72, 7.04, 2.1, 2.5, 930.0),
        BenchmarkResult("llama-3.2-3b", "int8", 0.68, 3.2, 1.6, 2.3, 380.0),
        BenchmarkResult("moondream-3", "int8", 0.61, 12.5, 0.9, 1.8, 210.0),
    ]


def test_results_to_csv_creates_file():
    results = make_results()
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = Path(tmpdir) / "results.csv"
        results_to_csv(results, str(csv_path))
        assert csv_path.exists()
        content = csv_path.read_text()
        assert "model_name" in content
        assert "qwen2.5-vl-3b" in content


def test_results_to_csv_has_correct_columns():
    results = make_results()
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = Path(tmpdir) / "results.csv"
        results_to_csv(results, str(csv_path))
        header = csv_path.read_text().split("\n")[0]
        for col in ["model_name", "quantization", "accuracy", "fps", "memory_gb", "watt", "ttft_ms"]:
            assert col in header


# ── E2E tests for print_summary() ──────────────────────────────────────────


def make_e2e_results():
    """E2E 테스트용 fixture 데이터 (Task 2 사양과 동일)."""
    return [
        BenchmarkResult("qwen2.5-vl-3b", "a8w4",  0.72, 7.04, 3.2,  2.1,  930.0),
        BenchmarkResult("llama-3.2-3b",  "w4a16", 0.68, 3.2,  1.6, -1.0,  380.0),
    ]


def test_print_summary_watt_negative_shows_na(capsys):
    """watt=-1.0 인 결과는 전력 컬럼에 'N/A' 가 출력돼야 한다."""
    results = make_e2e_results()
    print_summary(results)
    captured = capsys.readouterr()
    assert "N/A" in captured.out


def test_print_summary_empty_shows_no_result(capsys):
    """빈 results 를 전달하면 '결과 없음' 메시지가 출력돼야 한다."""
    print_summary([])
    captured = capsys.readouterr()
    assert "결과 없음" in captured.out


def test_print_summary_shows_all_models(capsys):
    """모든 모델명이 stdout 에 포함돼야 한다."""
    results = make_e2e_results()
    print_summary(results)
    captured = capsys.readouterr()
    for r in results:
        assert r.model_name in captured.out


# ── E2E tests for generate_report() ────────────────────────────────────────


def test_generate_report_creates_csv_and_prints(capsys, tmp_path):
    """generate_report() 는 CSV 파일을 생성하고 stdout 에 경로를 출력해야 한다."""
    results = make_e2e_results()
    output_dir = str(tmp_path / "results")
    generate_report(results, output_dir)

    # CSV 파일이 생성됐는지 확인
    csv_path = tmp_path / "results" / "benchmark_results.csv"
    assert csv_path.exists(), "benchmark_results.csv 파일이 생성되지 않았습니다"

    # stdout 에 파일 경로가 출력됐는지 확인
    captured = capsys.readouterr()
    assert str(csv_path) in captured.out


def test_generate_report_csv_roundtrip(tmp_path):
    """CSV 저장 후 파싱하면 원본 데이터와 일치해야 한다."""
    results = make_e2e_results()
    output_dir = str(tmp_path / "results")
    generate_report(results, output_dir)

    csv_path = tmp_path / "results" / "benchmark_results.csv"
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == len(results), "CSV 행 수가 원본 결과 수와 다릅니다"
    for row, original in zip(rows, results):
        assert row["model_name"] == original.model_name
        assert row["quantization"] == original.quantization
        assert float(row["accuracy"]) == pytest.approx(original.accuracy)
        assert float(row["fps"]) == pytest.approx(original.fps)
        assert float(row["memory_gb"]) == pytest.approx(original.memory_gb)
        assert float(row["watt"]) == pytest.approx(original.watt)
        assert float(row["ttft_ms"]) == pytest.approx(original.ttft_ms)


def test_print_summary_shows_na_for_unmeasured_accuracy(capsys):
    """accuracy=-1.0이면 'N/A'로 표시해야 한다."""
    from benchmark.metrics import BenchmarkResult
    from benchmark.reporter import print_summary
    results = [BenchmarkResult("model", "int8", accuracy=-1.0, fps=5.0, memory_gb=1.0, watt=-1.0, ttft_ms=-1.0)]
    print_summary(results)
    captured = capsys.readouterr()
    assert captured.out.count("N/A") == 3  # accuracy, watt, ttft all -1.0
    assert "-1.000" not in captured.out
    assert "-1.0" not in captured.out

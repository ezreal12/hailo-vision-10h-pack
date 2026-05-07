import csv
from pathlib import Path
from typing import List
from .metrics import BenchmarkResult


def results_to_csv(results: List[BenchmarkResult], output_path: str) -> None:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    if not results:
        return
    fieldnames = list(results[0].to_dict().keys())
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            writer.writerow(result.to_dict())


def print_summary(results: List[BenchmarkResult]) -> None:
    if not results:
        print("결과 없음")
        return
    print(f"\n{'모델':<25} {'양자화':<8} {'정확도':>8} {'FPS':>8} {'메모리(GB)':>10} {'전력(W)':>8} {'TTFT(ms)':>10}")
    print("-" * 85)
    for r in results:
        acc_str  = f"{r.accuracy:.3f}"   if r.accuracy  >= 0 else "N/A"
        fps_str  = f"{r.fps:.2f}"        if r.fps       >= 0 else "N/A"
        mem_str  = f"{r.memory_gb:.2f}"  if r.memory_gb >= 0 else "N/A"
        watt_str = f"{r.watt:.1f}"       if r.watt      >= 0 else "N/A"
        ttft_str = f"{r.ttft_ms:.1f}"    if r.ttft_ms   >= 0 else "N/A"
        print(f"{r.model_name:<25} {r.quantization:<8} {acc_str:>8} {fps_str:>8} {mem_str:>10} {watt_str:>8} {ttft_str:>10}")


def generate_report(results: List[BenchmarkResult], output_dir: str = "benchmark/results") -> None:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    csv_path = str(Path(output_dir) / "benchmark_results.csv")
    results_to_csv(results, csv_path)
    print_summary(results)
    print(f"\n결과 저장: {csv_path}")

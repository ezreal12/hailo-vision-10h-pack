"""
benchmark/compare.py — 플랫폼 간 성능 비교 차트

Hailo-10H vs Jetson Orin Nano vs RPi5 CPU 3가지 기준 비교:
  1. TPS (tokens/s) 처리 속도
  2. 전력 효율 (TPS/W)
  3. 가격 대비 성능 (TPS/$)

사용법:
  from benchmark.compare import PlatformResult, generate_comparison_charts
  results = [
      PlatformResult("Hailo-10H", "Qwen2.5-VL-3B", tps=7.04, watt=2.5, price_usd=70.0),
      ...
  ]
  paths = generate_comparison_charts(results, output_dir="benchmark/charts")
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns
except ImportError as e:
    raise ImportError(
        "차트 생성에 필요한 패키지가 없습니다.\n"
        "설치: pip install matplotlib seaborn\n"
        f"원인: {e}"
    ) from e

from .charts import _setup_korean_font
_setup_korean_font()

_DPI = 150
_FIGSIZE = (9, 5)

_PLATFORM_COLORS = {
    "Hailo-10H": "#2196F3",
    "Jetson Orin Nano": "#4CAF50",
    "RPi5 CPU": "#FF9800",
}
_DEFAULT_COLOR = "#9E9E9E"


@dataclass
class PlatformResult:
    """단일 플랫폼 + 모델 조합 벤치마크 결과."""

    platform: str       # "Hailo-10H" | "Jetson Orin Nano" | "RPi5 CPU"
    model_name: str     # "Qwen2.5-VL-3B" 등
    tps: float          # tokens per second
    watt: float         # 평균 전력 소비 (W)
    price_usd: float    # 하드웨어 구매가 (USD)

    @property
    def tps_per_watt(self) -> float:
        """전력 효율: TPS/W (높을수록 좋음)."""
        return self.tps / self.watt if self.watt > 0 else 0.0

    @property
    def tps_per_dollar(self) -> float:
        """가격 대비 성능: TPS/$ (높을수록 좋음)."""
        return self.tps / self.price_usd if self.price_usd > 0 else 0.0


def _validate(results: List[PlatformResult]) -> None:
    if not results:
        raise ValueError("results가 비어있습니다")


def _bar_color(platform: str) -> str:
    return _PLATFORM_COLORS.get(platform, _DEFAULT_COLOR)


def plot_tps_comparison(results: List[PlatformResult], output_path: str) -> None:
    """플랫폼별 TPS(처리 속도) 가로 막대 그래프."""
    _validate(results)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    labels = [f"{r.platform}\n({r.model_name})" for r in results]
    values = [r.tps for r in results]
    colors = [_bar_color(r.platform) for r in results]

    fig, ax = plt.subplots(figsize=_FIGSIZE)
    bars = ax.barh(labels, values, color=colors, edgecolor="white", height=0.55)
    ax.set_title("플랫폼별 처리 속도 비교 (TPS)", fontsize=14)
    ax.set_xlabel("TPS (tokens/s)")
    ax.invert_yaxis()
    for bar, val in zip(bars, values):
        ax.text(
            bar.get_width() + max(values) * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.2f} tok/s",
            va="center",
            fontsize=9,
        )
    fig.tight_layout()
    fig.savefig(output_path, dpi=_DPI)
    plt.close(fig)


def plot_power_efficiency(results: List[PlatformResult], output_path: str) -> None:
    """플랫폼별 전력 효율 (TPS/W) 가로 막대 그래프."""
    _validate(results)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    labels = [f"{r.platform}\n({r.model_name})" for r in results]
    values = [r.tps_per_watt for r in results]
    colors = [_bar_color(r.platform) for r in results]

    fig, ax = plt.subplots(figsize=_FIGSIZE)
    bars = ax.barh(labels, values, color=colors, edgecolor="white", height=0.55)
    ax.set_title("플랫폼별 전력 효율 비교 (TPS/W)", fontsize=14)
    ax.set_xlabel("TPS per Watt (높을수록 효율적)")
    ax.invert_yaxis()
    max_val = max(values) if values else 1
    for bar, val in zip(bars, values):
        ax.text(
            bar.get_width() + max_val * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.3f}",
            va="center",
            fontsize=9,
        )
    fig.tight_layout()
    fig.savefig(output_path, dpi=_DPI)
    plt.close(fig)


def plot_price_performance(results: List[PlatformResult], output_path: str) -> None:
    """플랫폼별 가격 대비 성능 (TPS/$) 가로 막대 그래프."""
    _validate(results)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    labels = [f"{r.platform}\n({r.model_name})" for r in results]
    values = [r.tps_per_dollar for r in results]
    colors = [_bar_color(r.platform) for r in results]

    fig, ax = plt.subplots(figsize=_FIGSIZE)
    bars = ax.barh(labels, values, color=colors, edgecolor="white", height=0.55)
    ax.set_title("플랫폼별 가격 대비 성능 (TPS/$)", fontsize=14)
    ax.set_xlabel("TPS per Dollar (높을수록 가성비 좋음)")
    ax.invert_yaxis()
    max_val = max(values) if values else 1
    for bar, val in zip(bars, values):
        ax.text(
            bar.get_width() + max_val * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.4f}",
            va="center",
            fontsize=9,
        )
    fig.tight_layout()
    fig.savefig(output_path, dpi=_DPI)
    plt.close(fig)


def generate_comparison_charts(
    results: List[PlatformResult], output_dir: str = "benchmark/charts"
) -> List[str]:
    """3개 비교 차트 일괄 생성. 생성된 파일 경로 목록 반환."""
    _validate(results)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    generated: List[str] = []

    def _run(fn, filename: str) -> None:
        path = str(out / filename)
        fn(results, path)
        if Path(path).exists():
            generated.append(path)

    _run(plot_tps_comparison, "compare_tps.png")
    _run(plot_power_efficiency, "compare_efficiency.png")
    _run(plot_price_performance, "compare_price_perf.png")

    return generated


# ---------------------------------------------------------------------------
# BenchmarkResult → PlatformBenchmark 어댑터 (Task 13)
# ---------------------------------------------------------------------------

try:
    from .metrics import BenchmarkResult as _BenchmarkResult
except ImportError:
    _BenchmarkResult = None  # type: ignore[assignment,misc]


@dataclass
class PlatformBenchmark:
    """플랫폼 이름 + BenchmarkResult 묶음. benchmark_results_to_platform() 반환 타입."""

    name: str
    results: List["_BenchmarkResult"]  # type: ignore[type-arg]


def benchmark_results_to_platform(
    results: "List[_BenchmarkResult]",
    platform_name: str,
    price_usd: float = -1.0,
) -> "PlatformBenchmark | List[PlatformResult]":
    """BenchmarkResult 리스트를 변환하는 어댑터.

    - ``price_usd`` 를 명시하면 ``generate_comparison_charts()`` 에 바로
      전달할 수 있는 ``List[PlatformResult]`` 를 반환합니다.
    - ``price_usd`` 를 생략하면 기존 동작인 ``PlatformBenchmark`` 를 반환합니다
      (하위 호환 유지).

    사용 예::

        # 기존 방식 (PlatformBenchmark 반환)
        pb = benchmark_results_to_platform(br_list, platform_name="Hailo-10H RPi5")
        # pb.name == "Hailo-10H RPi5"
        # pb.results == br_list

        # 새 방식 (List[PlatformResult] 반환, 차트 함수에 바로 사용 가능)
        pr_list = benchmark_results_to_platform(br_list, "Hailo-10H", price_usd=70.0)
        generate_comparison_charts(pr_list)
    """
    if price_usd >= 0.0:
        return [
            PlatformResult(
                platform=platform_name,
                model_name=r.model_name,
                tps=r.fps if r.fps >= 0 else 0.0,
                watt=r.watt if r.watt >= 0 else 0.0,
                price_usd=price_usd,
            )
            for r in results
        ]
    return PlatformBenchmark(name=platform_name, results=list(results))

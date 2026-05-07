"""
HailoVision-10H Pack 벤치마크 차트 생성 모듈

사용법:
  from benchmark.charts import generate_all_charts
  paths = generate_all_charts(results, output_dir="benchmark/charts")

요구 사항: matplotlib, seaborn (pip install matplotlib seaborn)
"""
from __future__ import annotations

from pathlib import Path
from typing import List

try:
    import matplotlib
    matplotlib.use("Agg")  # 헤드리스 환경 대응 (디스플레이 없음)
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    import numpy as np
    import seaborn as sns
except ImportError as e:
    raise ImportError(
        "차트 생성에 필요한 패키지가 없습니다.\n"
        "설치: pip install matplotlib seaborn\n"
        f"원인: {e}"
    ) from e


def _setup_korean_font() -> None:
    """한글 폰트 자동 설정. 설치된 폰트 없으면 유니코드 마이너스 부호만 비활성화.

    우선순위: Nanum* > Noto*CJK* > Un* > gothic 포함 폰트.
    CJK 지원 없는 Noto 변종(Bengali, Tamil 등)은 제외한다.
    """
    import matplotlib.font_manager as fm
    all_names = [f.name for f in fm.fontManager.ttflist]

    # 1순위: Nanum 계열 (한국어 특화)
    for name in all_names:
        if "nanum" in name.lower():
            plt.rcParams["font.family"] = name
            plt.rcParams["axes.unicode_minus"] = False
            return

    # 2순위: Noto CJK 계열 (CJK 명시)
    for name in all_names:
        if "noto" in name.lower() and "cjk" in name.lower():
            plt.rcParams["font.family"] = name
            plt.rcParams["axes.unicode_minus"] = False
            return

    # 3순위: Un* 계열 (UnDotum, UnBatang 등 한글 오픈폰트)
    for name in all_names:
        if name.lower().startswith("un") and len(name) > 2:
            plt.rcParams["font.family"] = name
            plt.rcParams["axes.unicode_minus"] = False
            return

    # 폴백: 한글 폰트 없음 → 마이너스 부호 처리만 적용
    plt.rcParams["axes.unicode_minus"] = False


_setup_korean_font()

from .metrics import BenchmarkResult

_DPI = 150
_FIGSIZE = (8, 5)


def _validate_results(results: List[BenchmarkResult]) -> None:
    """빈 results 가드."""
    if not results:
        raise ValueError("results가 비어있습니다")


def _model_labels(results: List[BenchmarkResult]) -> List[str]:
    """모델명 + 양자화 라벨 생성."""
    return [f"{r.model_name}\n({r.quantization})" for r in results]


def plot_accuracy_comparison(results: List[BenchmarkResult], output_path: str) -> None:
    """5종 모델별 accuracy 막대 그래프 (seaborn barplot). accuracy=-1.0 항목은 제외."""
    _validate_results(results)

    valid = [r for r in results if r.accuracy >= 0]
    if not valid:
        return

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    labels = _model_labels(valid)
    values = [r.accuracy for r in valid]

    fig, ax = plt.subplots(figsize=_FIGSIZE)
    sns.barplot(x=labels, y=values, ax=ax, palette="Blues_d")
    ax.set_title("모델별 Accuracy 비교", fontsize=14)
    ax.set_xlabel("모델 (양자화)")
    ax.set_ylabel("Accuracy")
    ax.set_ylim(0, 1.0)
    for bar, val in zip(ax.patches, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.01,
            f"{val:.3f}",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    fig.tight_layout()
    fig.savefig(output_path, dpi=_DPI)
    plt.close(fig)


def plot_fps_comparison(results: List[BenchmarkResult], output_path: str) -> None:
    """모델별 FPS 막대 그래프. fps=-1.0 항목은 제외."""
    _validate_results(results)

    valid = [r for r in results if r.fps >= 0]
    if not valid:
        return

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    labels = _model_labels(valid)
    values = [r.fps for r in valid]

    fig, ax = plt.subplots(figsize=_FIGSIZE)
    sns.barplot(x=labels, y=values, ax=ax, palette="Greens_d")
    ax.set_title("모델별 FPS 비교", fontsize=14)
    ax.set_xlabel("모델 (양자화)")
    ax.set_ylabel("FPS (tokens/s)")
    for bar, val in zip(ax.patches, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.1,
            f"{val:.2f}",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    fig.tight_layout()
    fig.savefig(output_path, dpi=_DPI)
    plt.close(fig)


def plot_memory_usage(results: List[BenchmarkResult], output_path: str) -> None:
    """모델별 메모리 사용량 막대 그래프. memory_gb=-1.0 항목은 제외."""
    _validate_results(results)

    valid = [r for r in results if r.memory_gb >= 0]
    if not valid:
        return

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    labels = _model_labels(valid)
    values = [r.memory_gb for r in valid]

    fig, ax = plt.subplots(figsize=_FIGSIZE)
    sns.barplot(x=labels, y=values, ax=ax, palette="Oranges_d")
    ax.set_title("모델별 메모리 사용량 비교", fontsize=14)
    ax.set_xlabel("모델 (양자화)")
    ax.set_ylabel("메모리 (GB)")
    for bar, val in zip(ax.patches, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.02,
            f"{val:.2f} GB",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    fig.tight_layout()
    fig.savefig(output_path, dpi=_DPI)
    plt.close(fig)


def plot_power_consumption(results: List[BenchmarkResult], output_path: str) -> None:
    """모델별 전력 소비 막대 그래프. watt=-1.0 항목은 건너뜀."""
    _validate_results(results)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    valid = [r for r in results if r.watt >= 0]
    if not valid:
        # 유효한 전력 데이터 없으면 파일 미생성 (건너뜀)
        return

    labels = _model_labels(valid)
    values = [r.watt for r in valid]

    fig, ax = plt.subplots(figsize=_FIGSIZE)
    sns.barplot(x=labels, y=values, ax=ax, palette="Reds_d")
    ax.set_title("모델별 전력 소비 비교", fontsize=14)
    ax.set_xlabel("모델 (양자화)")
    ax.set_ylabel("전력 (W)")
    for bar, val in zip(ax.patches, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.02,
            f"{val:.1f} W",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    fig.tight_layout()
    fig.savefig(output_path, dpi=_DPI)
    plt.close(fig)


def plot_ttft_comparison(results: List[BenchmarkResult], output_path: str) -> None:
    """TTFT(ms) 막대 그래프. ttft_ms=-1.0 항목은 제외."""
    _validate_results(results)

    valid = [r for r in results if r.ttft_ms >= 0]
    if not valid:
        return

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    labels = _model_labels(valid)
    values = [r.ttft_ms for r in valid]

    fig, ax = plt.subplots(figsize=_FIGSIZE)
    sns.barplot(x=labels, y=values, ax=ax, palette="Purples_d")
    ax.set_title("모델별 TTFT 비교 (첫 토큰 지연)", fontsize=14)
    ax.set_xlabel("모델 (양자화)")
    ax.set_ylabel("TTFT (ms)")
    for bar, val in zip(ax.patches, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 5,
            f"{val:.0f} ms",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    fig.tight_layout()
    fig.savefig(output_path, dpi=_DPI)
    plt.close(fig)


def plot_radar_chart(results: List[BenchmarkResult], output_path: str) -> None:
    """레이더 차트 (정규화 후 다중 모델 오버레이).

    측정 가능한 축만 포함:
      - accuracy, watt: -1.0이면 미측정 → 모든 결과가 -1.0이면 해당 축 제외
      - fps, memory_gb, ttft_ms: 항상 측정됨 (필수 축)
    memory_gb, watt, ttft_ms는 낮을수록 좋으므로 역방향 정규화.
    """
    _validate_results(results)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # 측정 여부 확인: 모든 결과가 -1.0이면 해당 축 제외
    has_accuracy = any(r.accuracy >= 0 for r in results)
    has_watt = any(r.watt >= 0 for r in results)

    # 항상 포함되는 필수 축
    axes_config: list[tuple[str, list[float], bool]] = [
        ("FPS", [r.fps for r in results], False),
        ("Memory\n(low=good)", [r.memory_gb for r in results], True),
        ("TTFT\n(low=good)", [r.ttft_ms for r in results], True),
    ]
    # 측정된 경우에만 추가 (첫 번째 위치에 삽입하여 의미 있는 순서 유지)
    if has_accuracy:
        axes_config.insert(0, ("Accuracy", [r.accuracy for r in results], False))
    if has_watt:
        axes_config.append(("Watt\n(low=good)", [r.watt for r in results], True))

    axes_labels = [cfg[0] for cfg in axes_config]
    num_axes = len(axes_labels)

    def _minmax_safe(values: list[float], invert: bool = False) -> list[float]:
        """유효값(-1.0 제외) 기준 min-max. -1.0(미측정)은 0.0으로 정규화."""
        valid = [v for v in values if v >= 0]
        if not valid:
            return [0.0] * len(values)
        mn, mx = min(valid), max(valid)
        if mx == mn:
            return [0.5 if v >= 0 else 0.0 for v in values]
        result = []
        for v in values:
            if v < 0:
                result.append(0.0)
            else:
                normalized = (v - mn) / (mx - mn)
                result.append(1.0 - normalized if invert else normalized)
        return result

    # 각 축 정규화
    norm_per_axis = [_minmax_safe(cfg[1], invert=cfg[2]) for cfg in axes_config]

    # 각도 계산
    angles = np.linspace(0, 2 * np.pi, num_axes, endpoint=False).tolist()
    angles += angles[:1]  # 닫힌 다각형

    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={"polar": True})
    colors = sns.color_palette("tab10", len(results))
    legend_handles = []

    for idx, result in enumerate(results):
        values_norm = [norm_per_axis[axis_idx][idx] for axis_idx in range(num_axes)]
        values_norm += values_norm[:1]  # 닫힌 다각형
        ax.plot(angles, values_norm, color=colors[idx], linewidth=2, linestyle="solid")
        ax.fill(angles, values_norm, color=colors[idx], alpha=0.15)
        label = f"{result.model_name} ({result.quantization})"
        legend_handles.append(mpatches.Patch(color=colors[idx], label=label))

    ax.set_thetagrids(np.degrees(angles[:-1]), axes_labels, fontsize=10)
    ax.set_ylim(0, 1)
    ax.set_title("모델 종합 성능 레이더 차트", fontsize=14, pad=20)
    ax.legend(handles=legend_handles, loc="upper right", bbox_to_anchor=(1.3, 1.1), fontsize=9)

    fig.tight_layout()
    fig.savefig(output_path, dpi=_DPI, bbox_inches="tight")
    plt.close(fig)


def generate_all_charts(
    results: List[BenchmarkResult], output_dir: str = "benchmark/charts"
) -> List[str]:
    """6개 차트 함수 일괄 실행. 생성된 파일 경로 목록 반환."""
    _validate_results(results)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    generated: List[str] = []

    def _run(fn, filename: str) -> None:
        path = str(out / filename)
        fn(results, path)
        if Path(path).exists():
            generated.append(path)

    _run(plot_accuracy_comparison, "accuracy.png")
    _run(plot_fps_comparison, "fps.png")
    _run(plot_memory_usage, "memory.png")
    _run(plot_power_consumption, "power.png")
    _run(plot_ttft_comparison, "ttft.png")
    _run(plot_radar_chart, "radar.png")

    return generated

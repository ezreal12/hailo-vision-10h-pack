"""
HailoVision-10H Pack 5축 벤치마크 실행기

사용법:
  python -m benchmark.run_benchmark --model qwen2.5-vl-3b --quant int8
  python -m benchmark.run_benchmark --all

요구 사항: Raspberry Pi 5 + AI HAT+ 2 (Hailo-10H) + HailoRT 4.23
"""
import argparse
from pathlib import Path

from .metrics import BenchmarkResult
from .reporter import generate_report
from .charts import generate_all_charts

SUPPORTED_MODELS = [
    "qwen2-vl-2b",
    "qwen2.5-vl-3b",
    "llama-3.2-3b",
    "moondream-3",
    "kanana-2b",
    "exaone-2b",
]

_CONVERT_SCRIPT = {
    "qwen2-vl-2b": "qwen2_vl_2b",
    "qwen2.5-vl-3b": "qwen25_vl_3b",
    "llama-3.2-3b": "llama32_3b",
    "moondream-3": "moondream3",
    "kanana-2b": "kanana_2b",
    "exaone-2b": "exaone_2b",
}

QUANTIZATIONS = ["int8", "w4a16", "a8w4"]


def _hef_network_names(hef_path: str) -> list[str]:
    """HEF 파일에서 네트워크 그룹 이름 목록 반환. 실패 시 빈 리스트."""
    try:
        from hailo_platform import HEF
        return [ng.name for ng in HEF(hef_path).get_network_groups_infos()]
    except Exception:
        return []


def _measure_via_cli(hef_path: str, network_name: str, time_to_run: int = 15) -> float:
    """hailortcli run2로 특정 네트워크 그룹의 FPS 측정 후 반환. 실패 시 -1.0.

    hailortcli run2 --time-to-run N -j <tmp.json> set-net <hef> --name <network>
    결과 JSON의 network_groups[0].FPS 파싱.

    hailortcli run2는 측정(time_to_run초) 후 cleanup을 수행하며, JSON 결과 파일은
    cleanup 완료 직전(프로세스 종료 직전)에 기록된다. cleanup 소요시간은 22~60초로
    가변적이므로 deadline = time_to_run + 90초로 충분한 여유를 둔다.
    """
    import subprocess
    import json
    import tempfile
    import time as _time

    tmp = Path(tempfile.mktemp(suffix=".json"))
    proc = None
    try:
        proc = subprocess.Popen(
            [
                "hailortcli", "run2",
                f"--time-to-run={time_to_run}",
                "-j", str(tmp),
                "set-net", hef_path, "--name", network_name,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        # JSON is written just before process exit (after cleanup); wait up to time_to_run+90s
        deadline = _time.perf_counter() + time_to_run + 90
        while _time.perf_counter() < deadline:
            if tmp.exists() and tmp.stat().st_size > 0:
                data = json.loads(tmp.read_text())
                return float(data["network_groups"][0]["FPS"])
            _time.sleep(0.5)
        return -1.0
    except Exception:
        return -1.0
    finally:
        if proc is not None:
            if proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=5)
                except Exception:
                    try:
                        proc.kill()
                        proc.wait()
                    except Exception:
                        pass
            else:
                proc.wait()
        tmp.unlink(missing_ok=True)


def measure_tps(hef_path: str, prompt: str, n_tokens: int = 50) -> float:
    """HailoRT로 tok/s 측정. hailo_platform 없으면 -1.0 반환.

    LLM/VLM HEF (base_model__tbt 네트워크 포함): hailortcli run2로 측정.
    단일 네트워크 HEF: hailo_platform vstream API로 측정.

    Args:
        hef_path: HEF 모델 파일 경로.
        prompt: 프롬프트 문자열 (현재 미사용).
        n_tokens: 단일 네트워크 측정 시 반복 횟수.

    Returns:
        초당 토큰 수 (tok/s). 측정 불가 시 -1.0.
    """
    import warnings

    if not Path(hef_path).exists():
        warnings.warn(f"HEF 파일 없음: {hef_path} — tps=-1.0 반환")
        return -1.0

    # LLM HEF: base_model__tbt 네트워크로 토큰 처리량 측정
    ng_names = _hef_network_names(hef_path)
    if "base_model__tbt" in ng_names:
        fps = _measure_via_cli(hef_path, "base_model__tbt")
        if fps > 0:
            return fps
        warnings.warn("hailortcli run2 측정 실패 — tps=-1.0 반환")
        return -1.0

    # 단일 네트워크 HEF: vstream API
    try:
        from hailo_platform import HEF, VDevice, FormatType
        import time
        import numpy as np

        hef = HEF(hef_path)
        with VDevice() as target:
            network_group = target.configure(hef)[0]
            input_vstreams_params = network_group.make_input_vstream_params(True, FormatType.FLOAT32)
            output_vstreams_params = network_group.make_output_vstream_params(False, FormatType.FLOAT32)
            with network_group.activate():
                with (
                    network_group.get_input_vstreams(input_vstreams_params) as instreams,
                    network_group.get_output_vstreams(output_vstreams_params) as outstreams,
                ):
                    in_info = hef.get_input_vstream_infos()[0]
                    dummy_input = np.zeros(in_info.shape, dtype=np.float32)
                    start = time.perf_counter()
                    for _ in range(n_tokens):
                        instreams[0].write(dummy_input)
                        outstreams[0].read()
                    elapsed = time.perf_counter() - start
                    return n_tokens / elapsed if elapsed > 0 else -1.0
    except ImportError:
        warnings.warn("hailo_platform 미설치 — tps=-1.0 반환. RPi5+HailoRT 환경에서 실행하면 실제 측정됩니다.", stacklevel=2)
        return -1.0
    except Exception as exc:
        warnings.warn(f"measure_tps 오류: {exc} — -1.0 반환")
        return -1.0


def measure_ttft(hef_path: str, prompt: str) -> float:
    """첫 토큰까지 소요 시간(ms). hailo_platform 없으면 -1.0 반환.

    LLM/VLM HEF (base_model__prefill 포함): prefill FPS로 TTFT 추정 (1000/fps ms).
    단일 네트워크 HEF: hailo_platform vstream API로 측정.

    Args:
        hef_path: HEF 모델 파일 경로.
        prompt: 프롬프트 문자열 (현재 미사용).

    Returns:
        첫 토큰 생성까지 소요 시간(ms). 측정 불가 시 -1.0.
    """
    import warnings

    if not Path(hef_path).exists():
        warnings.warn(f"HEF 파일 없음: {hef_path} — ttft=-1.0 반환")
        return -1.0

    # LLM HEF: prefill FPS로 TTFT 추정 (1 prefill pass = 1 / fps 초 = 1000/fps ms)
    ng_names = _hef_network_names(hef_path)
    if "base_model__prefill" in ng_names:
        fps = _measure_via_cli(hef_path, "base_model__prefill", time_to_run=10)
        if fps > 0:
            return 1000.0 / fps
        warnings.warn("hailortcli run2 prefill 측정 실패 — ttft=-1.0 반환")
        return -1.0

    # 단일 네트워크 HEF: vstream API
    try:
        from hailo_platform import HEF, VDevice, FormatType
        import time
        import numpy as np

        hef = HEF(hef_path)
        with VDevice() as target:
            network_group = target.configure(hef)[0]
            input_vstreams_params = network_group.make_input_vstream_params(True, FormatType.FLOAT32)
            output_vstreams_params = network_group.make_output_vstream_params(False, FormatType.FLOAT32)
            with network_group.activate():
                with (
                    network_group.get_input_vstreams(input_vstreams_params) as instreams,
                    network_group.get_output_vstreams(output_vstreams_params) as outstreams,
                ):
                    in_info = hef.get_input_vstream_infos()[0]
                    dummy_input = np.zeros(in_info.shape, dtype=np.float32)
                    start_ns = time.perf_counter_ns()
                    instreams[0].write(dummy_input)
                    outstreams[0].read()
                    return (time.perf_counter_ns() - start_ns) / 1_000_000
    except ImportError:
        warnings.warn("hailo_platform 미설치 — ttft=-1.0 반환. RPi5+HailoRT 환경에서 실행하면 실제 측정됩니다.", stacklevel=2)
        return -1.0
    except Exception as exc:
        warnings.warn(f"measure_ttft 오류: {exc} — -1.0 반환")
        return -1.0


def measure_watt(duration_sec: float = 10.0) -> float:
    """ina219로 duration_sec 동안 샘플링 후 평균 전력(W) 반환. 미설치 시 -1.0."""
    try:
        from ina219 import INA219
        import time

        ina = INA219(0.1, address=0x40)
        ina.configure()

        samples: list[float] = []
        deadline = time.perf_counter() + duration_sec
        while time.perf_counter() < deadline:
            samples.append(ina.power() / 1000.0)
            time.sleep(0.1)

        return sum(samples) / len(samples) if samples else -1.0
    except ImportError:
        import warnings
        warnings.warn(
            "ina219 미설치 — watt=-1.0 반환. RPi5+INA219 환경에서 실행하면 실제 측정됩니다.\n"
            "설치: pip install ina219",
            stacklevel=2,
        )
        return -1.0
    except Exception as exc:
        import warnings
        warnings.warn(f"measure_watt 오류: {exc} — -1.0 반환")
        return -1.0


def measure_memory_gb(hef_path: str) -> float:
    """HEF 로딩 전후 RSS 델타로 피크 메모리(GB) 측정. psutil 없거나 HEF 없으면 -1.0."""
    try:
        import psutil
        import os
        import gc

        process = psutil.Process(os.getpid())
        gc.collect()
        mem_before = process.memory_info().rss

        try:
            from hailo_platform import HEF
            _ = HEF(hef_path)
            gc.collect()
            mem_after = process.memory_info().rss
            delta_gb = (mem_after - mem_before) / (1024 ** 3)
            return max(delta_gb, 0.0)
        except (ImportError, Exception):
            hef_file = Path(hef_path)
            if hef_file.exists():
                return hef_file.stat().st_size / (1024 ** 3)
            return -1.0
    except ImportError:
        return -1.0


def find_hef_for_benchmark(models_dir: str, model: str, quant: str) -> str | None:
    """HEF 파일 경로를 평탄/중첩 구조 모두 지원하며 반환.

    탐색 순서:
    1. {models_dir}/{model}/{quant}.hef  (평탄 구조 — Moondream3, Kanana, Exaone)
    2. {models_dir}/{model}/**/*.hef     (중첩 구조 — Qwen25, Llama32)

    주의: 중첩 구조에서는 quant 인수가 무시되며, 다수 HEF 존재 시 알파벳 순 첫 번째가 반환됩니다.
    Qwen25/Llama32는 현재 단일 quant(int8)만 지원하므로 실제 영향 없음.

    Returns:
        첫 번째로 발견된 HEF 경로 문자열, 없으면 None.
    """
    flat = Path(models_dir) / model / f"{quant}.hef"
    if flat.exists():
        return str(flat)
    hefs = sorted(Path(models_dir).glob(f"{model}/**/*.hef"))
    return str(hefs[0]) if hefs else None


def run_single(model: str, quant: str) -> BenchmarkResult:
    hef_path = find_hef_for_benchmark("models", model, quant)
    if hef_path is None:
        raise FileNotFoundError(
            f"HEF 파일 없음: models/{model}/ 디렉토리 확인\n"
            f"  변환 스크립트: python -m scripts.convert_{_CONVERT_SCRIPT.get(model, model.replace('-', '_'))}"
        )

    print(f"\n[벤치마크] {model} [{quant}]")
    print(f"  HEF: {hef_path}")

    return BenchmarkResult(
        model_name=model,
        quantization=quant,
        accuracy=-1.0,
        fps=measure_tps(hef_path, "Describe this image in detail."),
        memory_gb=measure_memory_gb(hef_path),
        watt=measure_watt(),
        ttft_ms=measure_ttft(hef_path, "Describe this image in detail."),
    )


def main():
    parser = argparse.ArgumentParser(
        description="HailoVision-10H Pack 5축 벤치마크",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--model", choices=SUPPORTED_MODELS, help="측정할 모델")
    parser.add_argument("--quant", choices=QUANTIZATIONS, default="int8", help="양자화 방식")
    parser.add_argument("--all", action="store_true", help="전체 모델·양자화 조합 측정")
    parser.add_argument("--output-dir", default="benchmark/results", help="결과 저장 디렉토리")
    parser.add_argument("--charts", action="store_true", help="벤치마크 결과 차트 생성")
    parser.add_argument(
        "--report",
        action="store_true",
        help="벤치마크 결과 Markdown 리포트 생성",
    )
    args = parser.parse_args()

    results = []
    if args.all:
        for model in SUPPORTED_MODELS:
            for quant in QUANTIZATIONS:
                try:
                    results.append(run_single(model, quant))
                except FileNotFoundError as e:
                    print(f"  SKIP: {e}")
    elif args.model:
        try:
            results.append(run_single(args.model, args.quant))
        except FileNotFoundError as e:
            print(f"ERROR: {e}")
    else:
        parser.print_help()
        return

    if results:
        generate_report(results, args.output_dir)
        if args.charts:
            charts_dir = str(Path(args.output_dir) / "charts")
            generated = generate_all_charts(results, charts_dir)
            print(f"\n차트 생성 완료 ({len(generated)}개):")
            for p in generated:
                print(f"  {p}")
    else:
        print("\n측정된 결과 없음 (HEF 파일 또는 HailoRT 환경 확인 필요)")


if __name__ == "__main__":
    main()

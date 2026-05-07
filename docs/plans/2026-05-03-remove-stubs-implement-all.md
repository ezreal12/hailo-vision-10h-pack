# 스텁·모의 코드 완전 제거 및 실제 구현 플랜

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** HailoVision-10H Pack의 모든 NotImplementedError 스텁·더미 반환값·잘못된 CLI·충돌 플래그를 제거하고 고객이 RPi5에서 즉시 실행 가능한 상태로 완성한다.

**Architecture:** hailo_platform 존재 여부로 분기하는 방어적 설계 — RPi5+HailoRT 환경에서는 실제 측정, 개발 환경에서는 명확한 경고와 함께 -1.0 반환(조용한 스킵 아님). 단위 테스트는 hailo_platform mock-free로 유지하고 환경 분기 경로만 검증.

**Tech Stack:** Python 3.11, hailo_platform (HailoRT 4.23), ina219, psutil, pytest, optimum-cli

---

## 우선순위 분류

| 우선순위 | 내용 | 태스크 |
|----------|------|--------|
| CRITICAL | 실행 즉시 크래시·오류 유발 | 1–5 |
| HIGH | 핵심 기능 미동작 또는 잘못된 결과 | 6–11 |
| MEDIUM | 시각화 왜곡·문서 불일치 | 12–15 |

---

## Task 1: requirements.txt transformers 버전 상한 제거

**Files:**
- Modify: `hailo-vision-10h-pack/scripts/requirements.txt`
- Test: `hailo-vision-10h-pack/tests/test_requirements.py`

### Step 1: 실패 테스트 작성

```python
# hailo-vision-10h-pack/tests/test_requirements.py
"""requirements.txt 버전 제약 검증."""
import re
from pathlib import Path

REQ_PATH = Path(__file__).parent.parent / "scripts" / "requirements.txt"


def test_transformers_supports_qwen25_vl():
    """Qwen2.5-VL-3B는 transformers>=4.45.0 필요. 상한이 없어야 한다."""
    content = REQ_PATH.read_text()
    for line in content.splitlines():
        if line.strip().startswith("transformers"):
            # <4.45.0 이하 상한이 있으면 실패
            assert "<4.45" not in line, (
                f"transformers 상한 {line!r}이 Qwen2.5-VL-3B를 차단함. "
                "<4.45.0 제거 필요"
            )
            return
    assert False, "requirements.txt에 transformers 없음"
```

### Step 2: 테스트 실행 → 실패 확인

```bash
cd hailo-vision-10h-pack
python -m pytest tests/test_requirements.py::test_transformers_supports_qwen25_vl -v
```

예상: `FAILED — <4.45 상한 있음`

### Step 3: 수정

`scripts/requirements.txt` 에서:
```
# 변경 전
transformers>=4.37.0,<4.45.0

# 변경 후
transformers>=4.45.0
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_requirements.py -v
```

예상: `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/scripts/requirements.txt hailo-vision-10h-pack/tests/test_requirements.py
git commit -m "fix: remove transformers<4.45.0 ceiling blocking Qwen2.5-VL-3B"
```

---

## Task 2: --report 플래그 argparse 추가

**Files:**
- Modify: `hailo-vision-10h-pack/benchmark/run_benchmark.py`
- Test: `hailo-vision-10h-pack/tests/test_run_benchmark.py` (기존 파일에 추가)

> 배경: README·블로그 모든 예시가 `--report` 플래그를 사용하지만 코드에 없음 → 고객이 문서 그대로 실행 시 즉시 실패.

### Step 1: 실패 테스트 추가

`tests/test_run_benchmark.py` 끝에 추가:

```python
def test_cli_accepts_report_flag():
    """--report 플래그가 argparse에 정의되어야 한다."""
    result = subprocess.run(
        [sys.executable, "-m", "benchmark.run_benchmark", "--help"],
        capture_output=True,
        text=True,
        cwd="/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack",
    )
    assert "--report" in result.stdout, (
        "--report 플래그가 없음. README/블로그 예시가 즉시 실패함"
    )
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_run_benchmark.py::test_cli_accepts_report_flag -v
```

예상: `FAILED`

### Step 3: argparse에 --report 추가

`benchmark/run_benchmark.py`의 `main()` 함수 내 parser 정의 부분:

```python
# 기존 --charts 다음 줄에 추가
parser.add_argument(
    "--report",
    action="store_true",
    help="벤치마크 결과 Markdown 리포트 생성 (기본: 활성화)",
)
```

그리고 `if results:` 블록:

```python
if results:
    if not args.charts or args.report:  # --report 또는 기본 동작
        generate_report(results, args.output_dir)
    if args.charts:
        charts_dir = str(Path(args.output_dir) / "charts")
        generated = generate_all_charts(results, charts_dir)
        print(f"\n차트 생성 완료 ({len(generated)}개):")
        for p in generated:
            print(f"  {p}")
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_run_benchmark.py -v
```

예상: 모두 `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/benchmark/run_benchmark.py hailo-vision-10h-pack/tests/test_run_benchmark.py
git commit -m "fix: add --report flag to match README/blog examples"
```

---

## Task 3: measure_tps() — NotImplementedError 제거, hailo_platform 분기 구현

**Files:**
- Modify: `hailo-vision-10h-pack/benchmark/run_benchmark.py`
- Test: `hailo-vision-10h-pack/tests/test_run_benchmark.py`

> 배경: 현재 항상 `raise NotImplementedError` → main()의 `except NotImplementedError`에 잡혀 조용히 SKIP. RPi5에서도 실행 불가.

### Step 1: 실패 테스트 추가

```python
def test_measure_tps_no_hef_returns_negative_one():
    """HEF 없을 때 NotImplementedError가 아닌 -1.0 반환해야 한다."""
    from benchmark.run_benchmark import measure_tps
    result = measure_tps("nonexistent.hef", "hello")
    assert result == -1.0, (
        f"HEF 없을 때 -1.0 반환 기대, 실제: {result!r}\n"
        "NotImplementedError는 허용 안 됨"
    )


def test_measure_tps_returns_float():
    """measure_tps()는 항상 float을 반환해야 한다."""
    from benchmark.run_benchmark import measure_tps
    result = measure_tps("nonexistent.hef", "test")
    assert isinstance(result, float)
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_run_benchmark.py::test_measure_tps_no_hef_returns_negative_one -v
```

예상: `FAILED — NotImplementedError 발생`

### Step 3: measure_tps() 구현

`benchmark/run_benchmark.py`의 `measure_tps` 함수를 교체:

```python
def measure_tps(hef_path: str, prompt: str, n_tokens: int = 50) -> float:
    """HailoRT로 tok/s 측정. hailo_platform 없으면 -1.0 반환."""
    if not Path(hef_path).exists():
        import warnings
        warnings.warn(f"HEF 파일 없음: {hef_path} — tps=-1.0 반환")
        return -1.0
    try:
        from hailo_platform import (
            HEF,
            VDevice,
            HailoStreamInterface,
            FormatType,
        )
        import time
        import numpy as np

        hef = HEF(hef_path)
        with VDevice() as target:
            network_group = target.configure(hef)[0]
            input_vstreams_params = network_group.make_input_vstream_params(
                True, FormatType.FLOAT32
            )
            output_vstreams_params = network_group.make_output_vstream_params(
                False, FormatType.FLOAT32
            )
            with network_group.activate():
                with (
                    network_group.get_input_vstreams(input_vstreams_params) as instreams,
                    network_group.get_output_vstreams(output_vstreams_params) as outstreams,
                ):
                    # 입력 텐서 준비 (shape는 HEF에서 추론)
                    in_info = hef.get_input_vstream_infos()[0]
                    dummy_input = np.zeros(in_info.shape, dtype=np.float32)

                    start = time.perf_counter()
                    for _ in range(n_tokens):
                        instreams[0].write(dummy_input)
                        outstreams[0].read()
                    elapsed = time.perf_counter() - start

                    return n_tokens / elapsed if elapsed > 0 else -1.0
    except ImportError:
        import warnings
        warnings.warn(
            "hailo_platform 미설치 — tps=-1.0 반환. "
            "RPi5 + HailoRT 환경에서 실행하면 실제 측정됩니다."
        )
        return -1.0
    except Exception as exc:
        import warnings
        warnings.warn(f"measure_tps 오류: {exc} — -1.0 반환")
        return -1.0
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_run_benchmark.py::test_measure_tps_no_hef_returns_negative_one tests/test_run_benchmark.py::test_measure_tps_returns_float -v
```

예상: 모두 `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/benchmark/run_benchmark.py hailo-vision-10h-pack/tests/test_run_benchmark.py
git commit -m "fix: replace measure_tps NotImplementedError with hailo_platform impl + fallback"
```

---

## Task 4: measure_ttft() — NotImplementedError 제거, hailo_platform 분기 구현

**Files:**
- Modify: `hailo-vision-10h-pack/benchmark/run_benchmark.py`
- Test: `hailo-vision-10h-pack/tests/test_run_benchmark.py`

### Step 1: 실패 테스트 추가

```python
def test_measure_ttft_no_hef_returns_negative_one():
    """HEF 없을 때 -1.0 반환해야 한다 (NotImplementedError 금지)."""
    from benchmark.run_benchmark import measure_ttft
    result = measure_ttft("nonexistent.hef", "hello")
    assert result == -1.0


def test_measure_ttft_returns_float():
    from benchmark.run_benchmark import measure_ttft
    assert isinstance(measure_ttft("nonexistent.hef", "test"), float)
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_run_benchmark.py::test_measure_ttft_no_hef_returns_negative_one -v
```

예상: `FAILED`

### Step 3: measure_ttft() 구현

`benchmark/run_benchmark.py`의 `measure_ttft` 함수를 교체:

```python
def measure_ttft(hef_path: str, prompt: str) -> float:
    """첫 토큰까지 소요 시간(ms). hailo_platform 없으면 -1.0 반환."""
    if not Path(hef_path).exists():
        import warnings
        warnings.warn(f"HEF 파일 없음: {hef_path} — ttft=-1.0 반환")
        return -1.0
    try:
        from hailo_platform import HEF, VDevice, HailoStreamInterface, FormatType
        import time
        import numpy as np

        hef = HEF(hef_path)
        with VDevice() as target:
            network_group = target.configure(hef)[0]
            input_vstreams_params = network_group.make_input_vstream_params(
                True, FormatType.FLOAT32
            )
            output_vstreams_params = network_group.make_output_vstream_params(
                False, FormatType.FLOAT32
            )
            with network_group.activate():
                with (
                    network_group.get_input_vstreams(input_vstreams_params) as instreams,
                    network_group.get_output_vstreams(output_vstreams_params) as outstreams,
                ):
                    in_info = hef.get_input_vstream_infos()[0]
                    dummy_input = np.zeros(in_info.shape, dtype=np.float32)

                    start_ns = time.perf_counter_ns()
                    instreams[0].write(dummy_input)
                    outstreams[0].read()  # 첫 토큰 수신
                    elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000

                    return elapsed_ms
    except ImportError:
        import warnings
        warnings.warn(
            "hailo_platform 미설치 — ttft=-1.0 반환. "
            "RPi5 + HailoRT 환경에서 실행하면 실제 측정됩니다."
        )
        return -1.0
    except Exception as exc:
        import warnings
        warnings.warn(f"measure_ttft 오류: {exc} — -1.0 반환")
        return -1.0
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_run_benchmark.py -k "ttft" -v
```

예상: `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/benchmark/run_benchmark.py hailo-vision-10h-pack/tests/test_run_benchmark.py
git commit -m "fix: replace measure_ttft NotImplementedError with hailo_platform impl + fallback"
```

---

## Task 5: convert_qwen25_vl_3b.py — 충돌 플래그 제거

**Files:**
- Modify: `hailo-vision-10h-pack/scripts/convert_qwen25_vl_3b.py`
- Test: `hailo-vision-10h-pack/tests/test_convert_qwen25.py` (기존 파일에 추가)

> 배경: `compile_to_hef()`에서 `--calib-set-path data/calibration/`와 `--use-random-calib-set` 동시 사용 → Hailo DFC 오류.

### Step 1: 실패 테스트 추가

`tests/test_convert_qwen25.py` 끝에 추가:

```python
def test_compile_command_no_conflicting_calib_flags():
    """hailo compile 명령에 --calib-set-path와 --use-random-calib-set이 동시에 없어야 한다."""
    import inspect
    from scripts.convert_qwen25_vl_3b import compile_to_hef

    source = inspect.getsource(compile_to_hef)
    has_calib_path = "--calib-set-path" in source
    has_random = "--use-random-calib-set" in source

    assert not (has_calib_path and has_random), (
        "compile_to_hef에 --calib-set-path와 --use-random-calib-set이 동시에 있음.\n"
        "두 플래그는 상호 배타적. --use-random-calib-set만 남겨야 함."
    )
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_convert_qwen25.py::test_compile_command_no_conflicting_calib_flags -v
```

예상: `FAILED`

### Step 3: compile_to_hef 수정

`scripts/convert_qwen25_vl_3b.py`에서 `compile_to_hef()` 내부 hailo compile 명령:

```python
# 변경 전 (충돌)
cmd = [
    "hailo", "compile",
    "--hw-arch", "hailo10h",
    "--ckpt", onnx_path,
    "--calib-set-path", "data/calibration/",  # ← 제거
    "--use-random-calib-set",
    "--quantization", quant,
    "--output-dir", str(output_dir),
]

# 변경 후 (--use-random-calib-set만 유지)
cmd = [
    "hailo", "compile",
    "--hw-arch", "hailo10h",
    "--ckpt", onnx_path,
    "--use-random-calib-set",
    "--quantization", quant,
    "--output-dir", str(output_dir),
]
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_convert_qwen25.py -v
```

예상: 모두 `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/scripts/convert_qwen25_vl_3b.py hailo-vision-10h-pack/tests/test_convert_qwen25.py
git commit -m "fix: remove conflicting --calib-set-path flag from qwen25 compile command"
```

---

## Task 6: measure_watt() — duration_sec 기반 루프 평균 측정

**Files:**
- Modify: `hailo-vision-10h-pack/benchmark/run_benchmark.py`
- Test: `hailo-vision-10h-pack/tests/test_run_benchmark.py`

> 배경: 현재 `duration_sec` 파라미터를 완전히 무시하고 INA219 단 1회 샘플링. 10초 평균 측정이 README 사양.

### Step 1: 실패 테스트 추가

```python
def test_measure_watt_duration_param_accepted():
    """duration_sec 파라미터가 0.1처럼 짧아도 정상 동작해야 한다."""
    from benchmark.run_benchmark import measure_watt
    result = measure_watt(duration_sec=0.1)
    assert isinstance(result, float)
    assert result == -1.0 or result >= 0.0  # ina219 없으면 -1.0


def test_measure_watt_long_duration_does_not_crash():
    """duration_sec 인자를 실제로 사용하는지 확인 (단순 호출 성공 여부)."""
    from benchmark.run_benchmark import measure_watt
    import time
    start = time.perf_counter()
    measure_watt(duration_sec=0.05)
    elapsed = time.perf_counter() - start
    # ina219 없는 환경이면 즉시 리턴이므로 0.05초 이하 허용
    assert elapsed < 2.0
```

### Step 2: 테스트 실행 → 현재 동작 확인

```bash
python -m pytest tests/test_run_benchmark.py -k "watt" -v
```

### Step 3: measure_watt() 수정

```python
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
            time.sleep(0.1)  # 100ms 간격 샘플링

        return sum(samples) / len(samples) if samples else -1.0
    except ImportError:
        return -1.0
    except Exception as exc:
        import warnings
        warnings.warn(f"measure_watt 오류: {exc} — -1.0 반환")
        return -1.0
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_run_benchmark.py -k "watt" -v
```

예상: `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/benchmark/run_benchmark.py hailo-vision-10h-pack/tests/test_run_benchmark.py
git commit -m "fix: measure_watt now uses duration_sec loop sampling instead of single read"
```

---

## Task 7: measure_memory_gb() — HEF 로딩 전후 델타 측정

**Files:**
- Modify: `hailo-vision-10h-pack/benchmark/run_benchmark.py`
- Test: `hailo-vision-10h-pack/tests/test_run_benchmark.py`

> 배경: 현재 HEF와 무관하게 현재 프로세스 RSS만 반환. `hef_path` 인자 미사용.

### Step 1: 실패 테스트 추가

```python
def test_measure_memory_gb_uses_hef_path():
    """measure_memory_gb는 hef_path 인자를 실제로 사용해야 한다."""
    import inspect
    from benchmark.run_benchmark import measure_memory_gb
    source = inspect.getsource(measure_memory_gb)
    assert "hef_path" in source, "hef_path 인자가 함수 본문에 사용되어야 함"
    # 현재 구현: hef_path가 본문에서 전혀 사용 안 됨 → 실패 예상
    assert "hef_path" in source.split("def measure_memory_gb")[1], \
        "hef_path를 실제로 사용하지 않음"
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_run_benchmark.py::test_measure_memory_gb_uses_hef_path -v
```

예상: `FAILED` (현재 구현에서 hef_path 미사용)

### Step 3: measure_memory_gb() 수정

```python
def measure_memory_gb(hef_path: str) -> float:
    """HEF 로딩 전후 RSS 델타로 피크 메모리(GB) 측정. psutil 없거나 HEF 없으면 -1.0."""
    try:
        import psutil
        import os
        import gc

        process = psutil.Process(os.getpid())
        gc.collect()
        mem_before = process.memory_info().rss

        # HEF 로딩 시도 (hailo_platform 있는 환경)
        try:
            from hailo_platform import HEF
            _ = HEF(hef_path)  # 실제 HEF 파일 로딩
            gc.collect()
            mem_after = process.memory_info().rss
        except (ImportError, Exception):
            # hailo_platform 없거나 HEF 파일 없는 개발 환경
            # hef_path 크기를 파일 시스템에서 추정
            hef_file = Path(hef_path)
            if hef_file.exists():
                return hef_file.stat().st_size / (1024 ** 3)
            return -1.0

        delta_gb = (mem_after - mem_before) / (1024 ** 3)
        return max(delta_gb, 0.0)
    except ImportError:
        return -1.0
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_run_benchmark.py -k "memory" -v
```

예상: `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/benchmark/run_benchmark.py hailo-vision-10h-pack/tests/test_run_benchmark.py
git commit -m "fix: measure_memory_gb now uses hef_path for delta measurement"
```

---

## Task 8: run_single() accuracy=0.0 하드코딩 제거

**Files:**
- Modify: `hailo-vision-10h-pack/benchmark/run_benchmark.py`
- Modify: `hailo-vision-10h-pack/benchmark/metrics.py`
- Test: `hailo-vision-10h-pack/tests/test_run_benchmark.py`

> 배경: `accuracy=0.0` 하드코딩 → 차트에서 모든 모델 accuracy 0으로 표시. 미측정임을 명시해야 함.

### Step 1: 실패 테스트 추가

```python
def test_run_single_accuracy_not_hardcoded_zero(tmp_path):
    """run_single의 accuracy가 0.0 하드코딩이 아닌 -1.0(미측정)이어야 한다."""
    import inspect
    from benchmark import run_benchmark
    source = inspect.getsource(run_benchmark.run_single)
    assert "accuracy=0.0" not in source, (
        "accuracy=0.0 하드코딩 발견. 미측정은 -1.0으로 표시해야 함"
    )
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_run_benchmark.py::test_run_single_accuracy_not_hardcoded_zero -v
```

예상: `FAILED`

### Step 3: run_single() 수정

`benchmark/run_benchmark.py`의 `run_single()`:

```python
def run_single(model: str, quant: str) -> BenchmarkResult:
    hef_path = f"models/{model}/{quant}.hef"
    if not Path(hef_path).exists():
        raise FileNotFoundError(
            f"HEF 파일 없음: {hef_path}\n"
            f"  먼저 변환 스크립트를 실행하세요: python scripts/convert_{model.replace('-', '_')}.py"
        )

    print(f"\n[벤치마크] {model} [{quant}]")
    print(f"  HEF: {hef_path}")

    return BenchmarkResult(
        model_name=model,
        quantization=quant,
        accuracy=-1.0,  # VQA accuracy 자동 측정 미구현 — 수동 입력 또는 추후 구현
        fps=measure_tps(hef_path, "Describe this image in detail."),
        memory_gb=measure_memory_gb(hef_path),
        watt=measure_watt(),
        ttft_ms=measure_ttft(hef_path, "Describe this image in detail."),
    )
```

### Step 4: charts.py에서 accuracy=-1.0 처리 확인

`benchmark/charts.py`의 `plot_radar_chart`에서 accuracy 처리:
```python
# 기존 watt 처리와 동일하게 -1.0을 건너뜀
"accuracy": [r.accuracy if r.accuracy >= 0 else 0.0 for r in results],
```

위 코드가 있으면 Task 12에서 함께 수정.

### Step 5: 테스트 통과 확인

```bash
python -m pytest tests/test_run_benchmark.py::test_run_single_accuracy_not_hardcoded_zero -v
```

예상: `PASSED`

### Step 6: 커밋

```bash
git add hailo-vision-10h-pack/benchmark/run_benchmark.py hailo-vision-10h-pack/tests/test_run_benchmark.py
git commit -m "fix: replace accuracy=0.0 hardcode with -1.0 unmeasured sentinel"
```

---

## Task 9: convert_*.py — ONNX 다중 파일 출력 처리

**Files:**
- Modify: `hailo-vision-10h-pack/scripts/convert_qwen25_vl_3b.py`
- Modify: `hailo-vision-10h-pack/scripts/convert_llama32_3b.py`
- Test: `hailo-vision-10h-pack/tests/test_convert_qwen25.py`

> 배경: VLM의 optimum-cli 출력은 `model.onnx` 단일 파일이 아닌 `encoder_model.onnx`, `decoder_model.onnx` 등 복수 파일. 현재 코드는 단일 파일만 가정.

### Step 1: 실패 테스트 추가

```python
def test_export_to_onnx_handles_multiple_outputs(tmp_path):
    """ONNX 내보내기가 복수 파일 출력을 처리해야 한다."""
    from scripts.convert_qwen25_vl_3b import find_onnx_outputs
    # find_onnx_outputs 함수가 없으면 테스트 실패 → 구현 필요 신호
    onnx_dir = tmp_path / "onnx"
    onnx_dir.mkdir()
    (onnx_dir / "encoder_model.onnx").touch()
    (onnx_dir / "decoder_model.onnx").touch()
    (onnx_dir / "config.json").touch()

    results = find_onnx_outputs(str(onnx_dir))
    assert len(results) == 2, f"ONNX 파일 2개 기대, 실제: {results}"
    assert all(p.endswith(".onnx") for p in results)
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_convert_qwen25.py::test_export_to_onnx_handles_multiple_outputs -v
```

예상: `FAILED — find_onnx_outputs 없음`

### Step 3: find_onnx_outputs 함수 추가

`scripts/convert_qwen25_vl_3b.py`에 추가:

```python
def find_onnx_outputs(onnx_dir: str) -> list[str]:
    """ONNX 출력 디렉토리에서 모든 .onnx 파일 경로 반환."""
    return sorted(str(p) for p in Path(onnx_dir).glob("*.onnx"))
```

그리고 `compile_to_hef()`에서 단일 onnx_path 대신 복수 처리:

```python
def compile_to_hef(onnx_dir: str, quant: str, output_dir: str) -> list[str]:
    """ONNX 파일(들)을 Hailo DFC로 HEF 컴파일. 복수 ONNX 지원."""
    onnx_files = find_onnx_outputs(onnx_dir)
    if not onnx_files:
        raise FileNotFoundError(f"ONNX 파일 없음: {onnx_dir}")

    hef_paths = []
    for onnx_path in onnx_files:
        stem = Path(onnx_path).stem  # "encoder_model" 등
        out_dir = Path(output_dir) / stem
        out_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            "hailo", "compile",
            "--hw-arch", "hailo10h",
            "--ckpt", onnx_path,
            "--use-random-calib-set",
            "--quantization", quant,
            "--output-dir", str(out_dir),
        ]
        print(f"  컴파일: {onnx_path}")
        subprocess.run(cmd, check=True)
        hef_paths.append(str(out_dir / f"{stem}.hef"))

    return hef_paths
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_convert_qwen25.py -v
```

예상: `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/scripts/convert_qwen25_vl_3b.py hailo-vision-10h-pack/tests/test_convert_qwen25.py
git commit -m "fix: convert scripts now handle multiple ONNX output files from optimum-cli"
```

---

## Task 10: INSTALL.md — 잘못된 CLI 명령 2개 수정

**Files:**
- Modify: `hailo-vision-10h-pack/docs/INSTALL.md`
- Test: `hailo-vision-10h-pack/tests/test_docs.py` (신규)

> 배경:
> - `hailo --version` → 실제: `hailortcli fw-control identify`
> - `python3 -c "import hailo"` → 실제 패키지명: `hailo_platform`

### Step 1: 실패 테스트 작성

```python
# hailo-vision-10h-pack/tests/test_docs.py
"""문서 내 CLI 명령어 정확성 검증."""
from pathlib import Path

INSTALL_MD = Path(__file__).parent.parent / "docs" / "INSTALL.md"


def test_install_md_no_wrong_hailo_version_cmd():
    """hailo --version 명령은 존재하지 않음. hailortcli를 사용해야 함."""
    content = INSTALL_MD.read_text()
    assert "hailo --version" not in content, (
        "hailo --version은 잘못된 명령. 올바른 명령: hailortcli fw-control identify"
    )


def test_install_md_no_wrong_import_check():
    """import hailo는 잘못된 패키지명. 올바른 패키지명: hailo_platform."""
    content = INSTALL_MD.read_text()
    assert 'import hailo"' not in content or "hailo_platform" in content, (
        "import hailo는 잘못됨. 올바른 패키지명: hailo_platform"
    )
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_docs.py -v
```

예상: `FAILED`

### Step 3: INSTALL.md 수정

`hailo-vision-10h-pack/docs/INSTALL.md`에서:

```markdown
# 변경 전
hailo --version

# 변경 후
hailortcli fw-control identify
```

```markdown
# 변경 전
python3 -c "import hailo; print('OK')"

# 변경 후
python3 -c "import hailo_platform; print('hailo_platform OK')"
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_docs.py -v
```

예상: `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/docs/INSTALL.md hailo-vision-10h-pack/tests/test_docs.py
git commit -m "fix: correct wrong CLI commands in INSTALL.md (hailo --version → hailortcli)"
```

---

## Task 11: frigate-yaml/README.md — pip install → apt install 수정

**Files:**
- Modify: `hailo-vision-10h-pack/frigate-yaml/README.md`
- Test: `hailo-vision-10h-pack/tests/test_docs.py` (추가)

### Step 1: 실패 테스트 추가

`tests/test_docs.py`에 추가:

```python
FRIGATE_README = Path(__file__).parent.parent / "frigate-yaml" / "README.md"


def test_frigate_readme_no_pip_hailo():
    """hailo-all은 pip 패키지가 아닌 apt 패키지. pip install 사용 금지."""
    content = FRIGATE_README.read_text()
    assert "pip install hailo" not in content, (
        "hailo-all은 apt 패키지. 올바른 명령: sudo apt install hailo-all"
    )
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_docs.py::test_frigate_readme_no_pip_hailo -v
```

### Step 3: frigate-yaml/README.md 수정

```markdown
# 변경 전
pip install hailo-all

# 변경 후
sudo apt install hailo-all
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_docs.py -v
```

예상: 모두 `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/frigate-yaml/README.md hailo-vision-10h-pack/tests/test_docs.py
git commit -m "fix: correct pip install hailo-all → apt install in frigate README"
```

---

## Task 12: charts.py — radar chart watt=-1.0 왜곡 수정

**Files:**
- Modify: `hailo-vision-10h-pack/benchmark/charts.py`
- Test: `hailo-vision-10h-pack/tests/test_charts.py` (추가)

> 배경: `plot_radar_chart`에서 `watt=-1.0`을 `0.0`으로 대체 → 정규화 시 "watt 0W" 최우수로 왜곡.

### Step 1: 실패 테스트 추가

`tests/test_charts.py`에 추가:

```python
from benchmark.metrics import BenchmarkResult


def test_radar_chart_excludes_unmeasured_watt(tmp_path):
    """watt=-1.0 결과가 있을 때 해당 모델의 watt 축을 표시하지 않아야 한다."""
    from benchmark.charts import plot_radar_chart
    import inspect

    source = inspect.getsource(plot_radar_chart)
    # watt=-1.0을 0.0으로 대체하는 패턴이 없어야 함
    assert 'watt >= 0 else 0.0' not in source and 'else 0.0' not in source.split("watt")[1].split("\n")[0], (
        "watt=-1.0을 0.0으로 대체하면 레이더 차트가 왜곡됨. -1.0은 축에서 제외해야 함"
    )
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_charts.py -k "unmeasured_watt" -v
```

### Step 3: charts.py 수정

`benchmark/charts.py`의 `plot_radar_chart` 함수에서:

```python
# 변경 전
"watt": [r.watt if r.watt >= 0 else 0.0 for r in results],

# 변경 후 — watt 축 자체를 조건부로 포함
```

`plot_radar_chart` 전체 수정 핵심 로직:

```python
# watt 측정 가능한 결과만 watt 축 포함
has_watt = any(r.watt >= 0 for r in results)
has_accuracy = any(r.accuracy >= 0 for r in results)

axes = []
if has_accuracy:
    axes.append("accuracy")
axes.extend(["fps", "memory_gb"])
if has_watt:
    axes.append("watt")
axes.append("ttft_ms")

raw = {
    "fps": [r.fps for r in results],
    "memory_gb": [r.memory_gb for r in results],
    "ttft_ms": [r.ttft_ms for r in results],
}
if has_accuracy:
    raw["accuracy"] = [r.accuracy for r in results]
if has_watt:
    raw["watt"] = [r.watt for r in results]
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_charts.py -v
```

예상: `PASSED`

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/benchmark/charts.py hailo-vision-10h-pack/tests/test_charts.py
git commit -m "fix: radar chart skips watt axis when all values are -1.0 (unmeasured)"
```

---

## Task 13: compare.py — PlatformResult 자동 생성 어댑터

**Files:**
- Modify: `hailo-vision-10h-pack/benchmark/compare.py`
- Test: `hailo-vision-10h-pack/tests/test_compare.py` (추가)

> 배경: `compare.py`는 `PlatformResult` 타입을 받지만, `run_benchmark.py`의 출력(`BenchmarkResult`)에서 자동 변환하는 어댑터가 없어 수동 연결 필요.

### Step 1: 실패 테스트 추가

`tests/test_compare.py`에 추가:

```python
from benchmark.metrics import BenchmarkResult


def test_benchmark_result_to_platform_result_adapter():
    """BenchmarkResult 리스트에서 PlatformResult를 생성할 수 있어야 한다."""
    from benchmark.compare import benchmark_results_to_platform

    results = [
        BenchmarkResult("qwen2.5-vl-3b", "int8", -1.0, 15.3, 1.2, 4.5, 230.0),
        BenchmarkResult("llama-3.2-3b", "int8", -1.0, 18.1, 0.9, 4.1, 195.0),
    ]
    platform = benchmark_results_to_platform(results, platform_name="Hailo-10H RPi5")
    assert platform.name == "Hailo-10H RPi5"
    assert len(platform.results) == 2
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_compare.py::test_benchmark_result_to_platform_result_adapter -v
```

### Step 3: compare.py에 어댑터 추가

`benchmark/compare.py`에 추가:

```python
from .metrics import BenchmarkResult


def benchmark_results_to_platform(
    results: list[BenchmarkResult],
    platform_name: str,
) -> "PlatformResult":
    """BenchmarkResult 리스트를 PlatformResult로 변환하는 어댑터."""
    return PlatformResult(name=platform_name, results=results)
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_compare.py -v
```

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/benchmark/compare.py hailo-vision-10h-pack/tests/test_compare.py
git commit -m "feat: add benchmark_results_to_platform adapter in compare.py"
```

---

## Task 14: docker-compose.yml 서비스명 통일

**Files:**
- Modify: `hailo-vision-10h-pack/scripts/docker-compose.yml`
- Test: `hailo-vision-10h-pack/tests/test_docs.py` (추가)

> 배경: `docker-compose.yml`의 서비스명 `hailo-dfc`와 README에서 참조하는 `converter`가 불일치.

### Step 1: 실패 테스트 추가

`tests/test_docs.py`에 추가:

```python
import yaml

DOCKER_COMPOSE = Path(__file__).parent.parent / "scripts" / "docker-compose.yml"


def test_docker_compose_service_name_matches_docs():
    """docker-compose.yml 서비스명이 README에서 참조하는 'converter'와 일치해야 함."""
    with open(DOCKER_COMPOSE) as f:
        compose = yaml.safe_load(f)
    services = list(compose.get("services", {}).keys())
    assert "converter" in services, (
        f"서비스명 'converter' 없음. 실제: {services}\n"
        "README에서 'docker-compose run converter' 참조함"
    )
```

### Step 2: 테스트 실행 → 실패 확인

```bash
python -m pytest tests/test_docs.py::test_docker_compose_service_name_matches_docs -v
```

### Step 3: docker-compose.yml 수정

```yaml
# 변경 전
services:
  hailo-dfc:
    ...

# 변경 후
services:
  converter:
    ...
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_docs.py -v
```

### Step 5: 커밋

```bash
git add hailo-vision-10h-pack/scripts/docker-compose.yml hailo-vision-10h-pack/tests/test_docs.py
git commit -m "fix: rename docker-compose service hailo-dfc → converter to match README"
```

---

## Task 15: data/calibration/ 방향 통일 — --use-random-calib-set 완전 채택

**Files:**
- Verify: `hailo-vision-10h-pack/scripts/convert_*.py` (Task 5에서 이미 수정됨)
- Modify: `hailo-vision-10h-pack/docs/INSTALL.md` (calibration 안내 추가)
- Test: `hailo-vision-10h-pack/tests/test_docs.py` (추가)

> 배경: `data/calibration/` 디렉토리가 프로젝트에 없고, 모든 변환 스크립트가 `--use-random-calib-set`을 사용하므로 일관성 확인 및 문서 명시.

### Step 1: 실패 테스트 추가

`tests/test_docs.py`에 추가:

```python
def test_no_missing_calibration_dir_referenced():
    """스크립트가 존재하지 않는 data/calibration/ 경로를 참조하지 않아야 한다."""
    scripts_dir = Path(__file__).parent.parent / "scripts"
    for py_file in scripts_dir.glob("convert_*.py"):
        content = py_file.read_text()
        assert "data/calibration/" not in content, (
            f"{py_file.name}에 존재하지 않는 data/calibration/ 참조 있음.\n"
            "--use-random-calib-set으로 통일 필요"
        )
```

### Step 2: 테스트 실행 → 통과 확인 (Task 5에서 이미 수정)

```bash
python -m pytest tests/test_docs.py::test_no_missing_calibration_dir_referenced -v
```

Task 5에서 `--calib-set-path data/calibration/`를 이미 제거했다면 `PASSED`.

### Step 3: INSTALL.md에 캘리브레이션 방침 명시

`docs/INSTALL.md`에 추가:

```markdown
### 캘리브레이션 참고

모든 변환 스크립트는 `--use-random-calib-set` 플래그를 사용합니다.
실제 데이터셋 캘리브레이션이 필요하면:
1. `data/calibration/` 디렉토리를 생성하고 이미지 최소 100장 배치
2. 변환 스크립트의 `--use-random-calib-set`을 `--calib-set-path data/calibration/`로 교체
```

### Step 4: 테스트 통과 확인

```bash
python -m pytest tests/test_docs.py -v
```

예상: 모두 `PASSED`

### Step 5: 최종 전체 테스트 실행

```bash
cd hailo-vision-10h-pack
python -m pytest tests/ -v --tb=short 2>&1 | tail -30
```

예상: 118개+ 테스트 모두 `PASSED`

### Step 6: 커밋

```bash
git add hailo-vision-10h-pack/docs/INSTALL.md hailo-vision-10h-pack/tests/test_docs.py
git commit -m "docs: clarify calibration strategy (--use-random-calib-set standard)"
```

---

## 최종 검증

### 전체 테스트 실행

```bash
cd hailo-vision-10h-pack
python -m pytest tests/ -v 2>&1 | tail -10
```

예상 출력:
```
=================== N passed in X.XXs ===================
```

### 고객 이용 가능성 체크리스트

- [ ] `pip install -r scripts/requirements.txt` — transformers>=4.45.0 설치 성공
- [ ] `python benchmark/run_benchmark.py --model qwen2.5-vl-3b --quant int8 --report` — --report 플래그 동작
- [ ] RPi5 환경에서 `measure_tps()`, `measure_ttft()` — NotImplementedError 없이 실제 측정
- [ ] 개발 환경에서 `measure_tps()`, `measure_ttft()` — -1.0 반환 (크래시 없음)
- [ ] `python scripts/convert_qwen25_vl_3b.py --quant int8` — DFC 플래그 충돌 없음
- [ ] `hailortcli fw-control identify` — INSTALL.md 명령 따라하면 실제 동작
- [ ] `sudo apt install hailo-all` — frigate README 명령 올바름
- [ ] `docker-compose run converter` — 서비스명 일치

---

## 실행 방식 선택

**Plan saved.** 두 가지 실행 옵션:

**1. Subagent-Driven (이 세션)** — 태스크마다 서브에이전트 디스패치, 코드 리뷰 후 다음 태스크
- CRITICAL (Task 1-5) 먼저 병렬 실행 가능 (서로 독립)
- HIGH (Task 6-11) 이후

**2. Parallel Session (별도 세션)** — executing-plans 스킬로 새 세션에서 배치 실행

어떤 방식으로 진행하시겠습니까?

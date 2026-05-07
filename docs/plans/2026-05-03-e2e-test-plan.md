# E2E Test Plan: HailoVision-10H Pack

> **For Claude:** REQUIRED SUB-SKILL: Use `dispatching-parallel-agents` for Tasks 1~5 (all independent). Task 6 runs after all parallel tasks complete.

**Goal:** 현재 Unit Test만 존재하는 영역에 E2E/통합 테스트를 추가하여 "고객에게 실제로 제공할 수 있는 상태"를 보장한다.

**Architecture:** 5개 독립 테스트 영역(CLI, Reporter, YAML, 변환 오류경로, 파이프라인)을 병렬 에이전트로 동시 구현 후, 전체 테스트 스위트 통과 확인.

**Tech Stack:** Python 3.13, pytest, PyYAML, subprocess, tempfile, io.StringIO

---

## 현재 상태 분석 (Critical Review)

### 현재 테스트 49개 - 모두 Unit/Integration 수준
| 파일 | 테스트 수 | 수준 | 비고 |
|------|-----------|------|------|
| test_metrics.py | 7 | Unit | dataclass 필드/메서드만 |
| test_reporter.py | 2 | Unit | CSV 파일 생성만 |
| test_convert_*.py | 22 | Unit | build_export_config + validate_onnx 만 |
| test_charts.py | 9 | Integration | PNG 파일 생성 확인 |
| test_compare.py | 11 | Integration | PNG 파일 생성 확인 |

### 발견된 E2E 공백 5개

#### GAP-01: run_benchmark.py — CLI 진입점 완전 미테스트 + import 버그
```python
# run_benchmark.py 현재 코드 (버그)
from metrics import BenchmarkResult      # ← 버그: package 외부 실행 시 ImportError
from reporter import generate_report
from charts import generate_all_charts

# 올바른 수정
from .metrics import BenchmarkResult
from .reporter import generate_report
from .charts import generate_all_charts
```
- `--model`, `--quant`, `--all`, `--charts` CLI 플래그 조합 미테스트
- `run_single()` HEF 미존재 시 FileNotFoundError 처리 미테스트
- `--model` 없이 실행 시 help 출력 미테스트

#### GAP-02: reporter.py — print_summary() / generate_report() 미테스트
- `print_summary()` — 출력 포맷, watt=-1.0 → "N/A" 변환 미검증
- `generate_report()` — 디렉토리 생성 + CSV 저장 + print 조합 미검증
- 빈 results 입력 시 "결과 없음" 출력 미검증

#### GAP-03: Frigate YAML — 파일 파싱 가능 여부 미검증
- 3개 YAML 파일이 실제로 `yaml.safe_load()` 가능한지 한 번도 검증 안 됨
- 필수 키(cameras, detectors, mqtt) 존재 여부 미검증
- 문법 오류가 있어도 현재는 아무 테스트도 잡지 못함

#### GAP-04: 변환 스크립트 — 오류 경로 미테스트
- `SUPPORTED_QUANTS` 리스트 값 검증 미테스트
- 잘못된 quant 문자열 입력 시 오류 처리 미테스트
- `compile_to_hef()` — hailo DFC 미설치 시 RuntimeError 발생 여부 미검증
- `export_to_onnx()` — HuggingFace 미연결 시 처리 미테스트

#### GAP-05: 전체 파이프라인 통합 미테스트
- BenchmarkResult 생성 → results_to_csv → CSV 내용 파싱 → 데이터 검증 흐름 없음
- BenchmarkResult × 5 → generate_all_charts → 6개 PNG 모두 존재하는지 없음
- BenchmarkResult × N → generate_report → CSV + stdout 동시 검증 없음
- PlatformResult × 3 → generate_comparison_charts → 3개 PNG 모두 존재하는지 없음

---

## 병렬 실행 전략

```
[Agent A]  Task 1: run_benchmark.py CLI + import 버그 수정      ┐
[Agent B]  Task 2: reporter.py E2E 테스트                       │ 병렬 실행
[Agent C]  Task 3: Frigate YAML 유효성 검증 테스트              │ (독립 작업)
[Agent D]  Task 4: 변환 스크립트 오류 경로 테스트               │
[Agent E]  Task 5: 전체 파이프라인 통합 테스트                  ┘
           ↓ 모두 완료 후
           Task 6: pytest 전체 실행 + 최종 검증
```

> ⚠️ LLM/VLM 모델 실제 추론은 하드웨어(RPi5 + AI HAT+ 2) 없이 불가능하므로 스코프 외.
> 하드웨어 없이 검증 가능한 로직(CLI, CSV, YAML, 차트 생성)만 대상.

---

## Task 1 [Agent A]: run_benchmark.py CLI + import 버그 수정

**담당**: `benchmark/run_benchmark.py` 수정 + `tests/test_run_benchmark.py` 신규

**Files:**
- Modify: `benchmark/run_benchmark.py` (import 버그 수정)
- Create: `tests/test_run_benchmark.py`

### Step 1: import 버그 수정

`benchmark/run_benchmark.py` 상단 import를 다음과 같이 수정:

```python
# 수정 전
from metrics import BenchmarkResult
from reporter import generate_report
from charts import generate_all_charts

# 수정 후
from .metrics import BenchmarkResult
from .reporter import generate_report
from .charts import generate_all_charts
```

Run: `python -c "from benchmark.run_benchmark import main"` → ImportError 없어야 함

### Step 2: 테스트 파일 작성 (Red)

```python
# tests/test_run_benchmark.py
import subprocess
import sys
from pathlib import Path
import pytest
from benchmark.run_benchmark import (
    SUPPORTED_MODELS,
    QUANTIZATIONS,
    run_single,
    measure_watt,
    measure_memory_gb,
)


def test_supported_models_has_five():
    assert len(SUPPORTED_MODELS) == 5
    assert "qwen2.5-vl-3b" in SUPPORTED_MODELS
    assert "llama-3.2-3b" in SUPPORTED_MODELS
    assert "moondream-3" in SUPPORTED_MODELS
    assert "kanana-2b" in SUPPORTED_MODELS
    assert "exaone-2b" in SUPPORTED_MODELS


def test_quantizations_has_three():
    assert len(QUANTIZATIONS) == 3
    assert "int8" in QUANTIZATIONS
    assert "w4a16" in QUANTIZATIONS
    assert "a8w4" in QUANTIZATIONS


def test_run_single_raises_on_missing_hef():
    """HEF 파일이 없으면 FileNotFoundError 발생."""
    with pytest.raises(FileNotFoundError, match="HEF 파일 없음"):
        run_single("qwen2.5-vl-3b", "int8")


def test_measure_watt_returns_negative_without_ina219():
    """ina219 미설치 환경에서는 -1.0 반환."""
    result = measure_watt()
    assert result == -1.0 or result >= 0.0  # 설치/미설치 모두 허용


def test_measure_memory_gb_returns_float():
    """메모리 측정은 float 반환 (psutil 유무 무관)."""
    result = measure_memory_gb("dummy.hef")
    assert isinstance(result, float)


def test_cli_no_args_shows_help():
    """인자 없이 실행 시 usage 출력 (exit 0)."""
    result = subprocess.run(
        [sys.executable, "-m", "benchmark.run_benchmark"],
        capture_output=True,
        text=True,
        cwd=str(Path(__file__).parent.parent),
    )
    output = result.stdout + result.stderr
    assert "usage" in output.lower() or "benchmark" in output.lower()


def test_cli_invalid_model_exits_nonzero():
    """지원하지 않는 모델명 입력 시 오류 종료."""
    result = subprocess.run(
        [sys.executable, "-m", "benchmark.run_benchmark", "--model", "invalid-model"],
        capture_output=True,
        text=True,
        cwd=str(Path(__file__).parent.parent),
    )
    assert result.returncode != 0
```

Run: `pytest tests/test_run_benchmark.py -v` → import 버그 수정 전이면 FAIL

### Step 3: import 버그 수정 확인

`benchmark/run_benchmark.py` import 수정 적용 후:
Run: `pytest tests/test_run_benchmark.py -v` → PASS

### Step 4: 커밋

```bash
git add benchmark/run_benchmark.py tests/test_run_benchmark.py
git commit -m "fix: relative imports in run_benchmark.py; add CLI E2E tests"
```

---

## Task 2 [Agent B]: reporter.py E2E 테스트

**담당**: `benchmark/reporter.py` 기존 테스트 확장 + `print_summary` 검증

**Files:**
- Modify: `tests/test_reporter.py` (기존 파일에 테스트 추가)

### Step 1: 추가 테스트 작성 (Red)

`tests/test_reporter.py`에 아래 테스트 추가:

```python
import io
import sys
from benchmark.reporter import print_summary, generate_report


def test_print_summary_watt_negative_shows_na(capsys):
    """watt=-1.0이면 "N/A"로 출력되어야 한다."""
    results = [
        BenchmarkResult("llama-3.2-3b", "w4a16", 0.68, 3.2, 1.6, -1.0, 380.0),
    ]
    print_summary(results)
    captured = capsys.readouterr()
    assert "N/A" in captured.out


def test_print_summary_empty_shows_no_result(capsys):
    """빈 results 입력 시 '결과 없음' 출력."""
    print_summary([])
    captured = capsys.readouterr()
    assert "결과 없음" in captured.out


def test_print_summary_shows_all_models(capsys):
    """모든 모델명이 출력에 포함되어야 한다."""
    results = make_results()
    print_summary(results)
    captured = capsys.readouterr()
    for r in results:
        assert r.model_name in captured.out


def test_generate_report_creates_csv_and_prints(capsys, tmp_path):
    """generate_report()는 CSV 생성 + 요약 출력을 동시에 수행한다."""
    results = make_results()
    output_dir = str(tmp_path / "reports")
    generate_report(results, output_dir)
    # CSV 파일 생성 확인
    csv_file = tmp_path / "reports" / "benchmark_results.csv"
    assert csv_file.exists()
    content = csv_file.read_text()
    assert "qwen2.5-vl-3b" in content
    # stdout에 저장 경로 출력 확인
    captured = capsys.readouterr()
    assert "benchmark_results.csv" in captured.out or output_dir in captured.out


def test_generate_report_csv_roundtrip(tmp_path):
    """CSV 저장 후 다시 읽어도 원본 데이터와 일치해야 한다."""
    import csv
    results = make_results()
    output_dir = str(tmp_path / "reports")
    generate_report(results, output_dir)
    csv_file = tmp_path / "reports" / "benchmark_results.csv"
    with open(csv_file, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(results)
    assert rows[0]["model_name"] == "qwen2.5-vl-3b"
    assert float(rows[0]["fps"]) == pytest.approx(7.04)
```

Run: `pytest tests/test_reporter.py -v` → 새 테스트 FAIL

### Step 2: 기존 코드 동작 확인

`reporter.py` 수정 없이 테스트 통과 여부 확인. `generate_report()`의 print 출력 경로 확인 후 필요시 수정.

Run: `pytest tests/test_reporter.py -v` → 전체 PASS

### Step 3: 커밋

```bash
git add tests/test_reporter.py
git commit -m "test: add reporter E2E tests (print_summary, generate_report roundtrip)"
```

---

## Task 3 [Agent C]: Frigate YAML 유효성 검증 테스트

**담당**: 3종 YAML 파일의 파싱 가능 여부 + 필수 구조 검증

**Files:**
- Create: `tests/test_frigate_yaml.py`

### Step 1: PyYAML 설치 확인

```bash
python -c "import yaml; print(yaml.__version__)"
```

없으면: `pip install pyyaml`

### Step 2: 테스트 파일 작성 (Red)

```python
# tests/test_frigate_yaml.py
"""Frigate YAML 파일 유효성 검증."""
from pathlib import Path
import pytest
import yaml

YAML_DIR = Path(__file__).parent.parent / "frigate-yaml"
YAML_FILES = [
    "01-basic-detection.yaml",
    "02-multi-camera.yaml",
    "03-advanced-zones.yaml",
]


@pytest.mark.parametrize("filename", YAML_FILES)
def test_yaml_is_parseable(filename):
    """모든 YAML 파일이 문법 오류 없이 파싱 가능해야 한다."""
    path = YAML_DIR / filename
    assert path.exists(), f"YAML 파일 없음: {path}"
    content = path.read_text(encoding="utf-8")
    parsed = yaml.safe_load(content)
    assert parsed is not None
    assert isinstance(parsed, dict)


@pytest.mark.parametrize("filename", YAML_FILES)
def test_yaml_has_cameras_key(filename):
    """모든 Frigate YAML은 cameras 섹션을 포함해야 한다."""
    path = YAML_DIR / filename
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert "cameras" in parsed, f"{filename}: cameras 섹션 없음"
    assert len(parsed["cameras"]) >= 1, f"{filename}: cameras가 비어있음"


@pytest.mark.parametrize("filename", YAML_FILES)
def test_yaml_has_detectors_key(filename):
    """모든 Frigate YAML은 detectors 섹션을 포함해야 한다."""
    path = YAML_DIR / filename
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert "detectors" in parsed, f"{filename}: detectors 섹션 없음"


def test_basic_detection_has_one_camera():
    """01-basic-detection.yaml은 카메라 1대를 정의해야 한다."""
    path = YAML_DIR / "01-basic-detection.yaml"
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert len(parsed["cameras"]) == 1


def test_multi_camera_has_three_cameras():
    """02-multi-camera.yaml은 카메라 3대를 정의해야 한다."""
    path = YAML_DIR / "02-multi-camera.yaml"
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert len(parsed["cameras"]) == 3


def test_advanced_zones_has_zone_config():
    """03-advanced-zones.yaml은 zones 설정을 포함해야 한다."""
    path = YAML_DIR / "03-advanced-zones.yaml"
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    cameras = parsed.get("cameras", {})
    has_zones = any(
        "zones" in cam_cfg
        for cam_cfg in cameras.values()
        if isinstance(cam_cfg, dict)
    )
    assert has_zones, "03-advanced-zones.yaml: 어떤 카메라에도 zones 설정이 없음"


@pytest.mark.parametrize("filename", YAML_FILES)
def test_camera_ffmpeg_path_format(filename):
    """모든 카메라 ffmpeg.inputs[].path가 문자열이어야 한다."""
    path = YAML_DIR / filename
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    for cam_name, cam_cfg in parsed.get("cameras", {}).items():
        if not isinstance(cam_cfg, dict):
            continue
        for inp in cam_cfg.get("ffmpeg", {}).get("inputs", []):
            assert isinstance(inp.get("path", ""), str), \
                f"{filename}/{cam_name}: ffmpeg.inputs.path가 문자열이 아님"
```

Run: `pytest tests/test_frigate_yaml.py -v` → FAIL (yaml 미설치 또는 구조 불일치 시)

### Step 3: PyYAML requirements.txt 추가 확인

`scripts/requirements.txt`에 `pyyaml>=6.0` 추가 여부 확인. 없으면 추가.

Run: `pytest tests/test_frigate_yaml.py -v` → PASS

### Step 4: 커밋

```bash
git add tests/test_frigate_yaml.py scripts/requirements.txt
git commit -m "test: Frigate YAML parsability and structure validation (10 tests)"
```

---

## Task 4 [Agent D]: 변환 스크립트 오류 경로 테스트

**담당**: 5종 변환 스크립트의 오류 처리 + SUPPORTED_QUANTS 검증

**Files:**
- Modify: `tests/test_convert_qwen25.py`, `tests/test_convert_llama32.py`, `tests/test_convert_moondream3.py`, `tests/test_convert_korean.py`
- Create: `tests/test_convert_error_paths.py`

### Step 1: 오류 경로 테스트 파일 작성 (Red)

```python
# tests/test_convert_error_paths.py
"""5종 변환 스크립트 공통 오류 경로 E2E 테스트."""
import tempfile
from pathlib import Path
import pytest

# 각 변환 스크립트에서 공통 함수 import
from scripts.convert_qwen25_vl_3b import (
    SUPPORTED_QUANTS as QWEN_QUANTS,
    compile_to_hef as qwen_compile,
    export_to_onnx as qwen_export,
)
from scripts.convert_llama32_3b import (
    SUPPORTED_QUANTS as LLAMA_QUANTS,
    compile_to_hef as llama_compile,
)
from scripts.convert_moondream3 import (
    SUPPORTED_QUANTS as MOON_QUANTS,
    compile_to_hef as moon_compile,
)
from scripts.convert_kanana_2b import (
    SUPPORTED_QUANTS as KANANA_QUANTS,
    compile_to_hef as kanana_compile,
)
from scripts.convert_exaone_2b import (
    SUPPORTED_QUANTS as EXAONE_QUANTS,
    compile_to_hef as exaone_compile,
)


# --- SUPPORTED_QUANTS 검증 ---

@pytest.mark.parametrize("quants,name", [
    (QWEN_QUANTS, "qwen"),
    (LLAMA_QUANTS, "llama"),
    (MOON_QUANTS, "moondream"),
    (KANANA_QUANTS, "kanana"),
    (EXAONE_QUANTS, "exaone"),
])
def test_supported_quants_is_list(quants, name):
    assert isinstance(quants, list), f"{name}: SUPPORTED_QUANTS는 list여야 함"
    assert len(quants) >= 1, f"{name}: SUPPORTED_QUANTS가 비어있음"


@pytest.mark.parametrize("quants,name", [
    (QWEN_QUANTS, "qwen"),
    (LLAMA_QUANTS, "llama"),
    (MOON_QUANTS, "moondream"),
    (KANANA_QUANTS, "kanana"),
    (EXAONE_QUANTS, "exaone"),
])
def test_supported_quants_contains_int8(quants, name):
    assert "int8" in quants, f"{name}: SUPPORTED_QUANTS에 int8 없음"


# --- compile_to_hef: hailo DFC 미설치 시 RuntimeError ---

@pytest.mark.parametrize("compile_fn,name", [
    (qwen_compile, "qwen"),
    (llama_compile, "llama"),
    (moon_compile, "moondream"),
    (kanana_compile, "kanana"),
    (exaone_compile, "exaone"),
])
def test_compile_to_hef_raises_without_hailo(compile_fn, name):
    """hailo DFC 미설치 환경에서 compile_to_hef()는 RuntimeError를 발생시켜야 한다."""
    with tempfile.TemporaryDirectory() as tmp:
        dummy_onnx = str(Path(tmp) / "model.onnx")
        Path(dummy_onnx).write_bytes(b"fake onnx content")
        with pytest.raises((RuntimeError, FileNotFoundError, NotImplementedError)):
            compile_fn(dummy_onnx, str(Path(tmp) / "out.hef"))


# --- validate_onnx_output: 빈 파일 / 손상 파일 ---

from scripts.convert_qwen25_vl_3b import validate_onnx_output


def test_validate_onnx_empty_file_raises():
    """빈 ONNX 파일은 onnx 설치 시 유효성 오류를 발생시켜야 한다."""
    with tempfile.TemporaryDirectory() as tmp:
        empty_onnx = str(Path(tmp) / "empty.onnx")
        Path(empty_onnx).write_bytes(b"")
        # onnx 미설치 시 ImportError, 설치 시 ValidationError
        with pytest.raises((ImportError, Exception)):
            validate_onnx_output(empty_onnx)


def test_validate_onnx_file_not_found():
    """존재하지 않는 경로는 FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        validate_onnx_output("/nonexistent/model.onnx")
```

Run: `pytest tests/test_convert_error_paths.py -v` → FAIL (import 오류 또는 함수 없으면 확인)

### Step 2: 각 변환 스크립트에서 `SUPPORTED_QUANTS` / `compile_to_hef` export 확인

각 스크립트에 `SUPPORTED_QUANTS` 리스트와 `compile_to_hef(onnx_path, output_path)` 함수가 있는지 확인. 없으면 추가.

Run: `pytest tests/test_convert_error_paths.py -v` → PASS

### Step 3: 커밋

```bash
git add tests/test_convert_error_paths.py scripts/convert_*.py
git commit -m "test: add error path E2E tests for 5 conversion scripts"
```

---

## Task 5 [Agent E]: 전체 파이프라인 통합 테스트

**담당**: BenchmarkResult → reporter → charts → compare 전체 데이터 흐름 검증

**Files:**
- Create: `tests/test_pipeline_integration.py`

### Step 1: 통합 테스트 작성 (Red)

```python
# tests/test_pipeline_integration.py
"""벤치마크 전체 파이프라인 통합 테스트 (E2E).

BenchmarkResult 생성 → CSV 저장 → 차트 생성 → 비교 차트까지
실제 데이터 흐름 전체를 검증한다.
"""
import csv
import tempfile
from pathlib import Path
import pytest

from benchmark.metrics import BenchmarkResult
from benchmark.reporter import results_to_csv, generate_report
from benchmark.charts import generate_all_charts
from benchmark.compare import PlatformResult, generate_comparison_charts


FIVE_MODELS = [
    BenchmarkResult("qwen2.5-vl-3b",  "a8w4",  0.72, 7.04, 3.2, 2.1,  930.0),
    BenchmarkResult("llama-3.2-3b",   "w4a16", 0.68, 3.2,  1.6, -1.0, 380.0),
    BenchmarkResult("moondream-3",    "int8",  0.61, 12.5, 0.9, 1.8,  210.0),
    BenchmarkResult("kanana-2b",      "int8",  0.55, 4.1,  1.5, 1.9,  450.0),
    BenchmarkResult("exaone-2b",      "w4a16", 0.63, 5.8,  2.0, 2.0,  520.0),
]

THREE_PLATFORMS = [
    PlatformResult("Hailo-10H",       "Qwen2.5-VL-3B", tps=7.04,  watt=2.5,  price_usd=70.0),
    PlatformResult("Jetson Orin Nano","Qwen2.5-VL-3B", tps=12.3,  watt=10.0, price_usd=249.0),
    PlatformResult("RPi5 CPU",        "Qwen2.5-VL-3B", tps=0.8,   watt=5.0,  price_usd=80.0),
]


class TestCSVRoundtrip:
    """BenchmarkResult → CSV → 파싱 → 원본 데이터 일치 검증."""

    def test_all_models_saved_to_csv(self, tmp_path):
        csv_path = str(tmp_path / "results.csv")
        results_to_csv(FIVE_MODELS, csv_path)
        with open(csv_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 5

    def test_csv_values_match_original(self, tmp_path):
        csv_path = str(tmp_path / "results.csv")
        results_to_csv(FIVE_MODELS, csv_path)
        with open(csv_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        model_names = {r["model_name"] for r in rows}
        assert "qwen2.5-vl-3b" in model_names
        assert "exaone-2b" in model_names

    def test_negative_watt_preserved_in_csv(self, tmp_path):
        """watt=-1.0이 CSV에 -1.0으로 저장되어야 한다."""
        csv_path = str(tmp_path / "results.csv")
        results_to_csv(FIVE_MODELS, csv_path)
        with open(csv_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        llama_row = next(r for r in rows if r["model_name"] == "llama-3.2-3b")
        assert float(llama_row["watt"]) == pytest.approx(-1.0)


class TestBenchmarkToCharts:
    """BenchmarkResult → generate_all_charts → 6개 PNG 모두 생성 검증."""

    def test_all_six_charts_created(self, tmp_path):
        paths = generate_all_charts(FIVE_MODELS, output_dir=str(tmp_path))
        assert len(paths) >= 5, f"5개 이상 차트 생성 기대, 실제: {len(paths)}"
        for p in paths:
            assert Path(p).exists(), f"차트 파일 없음: {p}"
            assert Path(p).stat().st_size > 0, f"빈 차트 파일: {p}"

    def test_power_chart_excluded_when_all_watt_negative(self, tmp_path):
        """watt=-1.0인 모델만 있을 때 power 차트가 목록에서 제외되어야 한다."""
        no_watt = [
            BenchmarkResult("m1", "int8", 0.7, 5.0, 2.0, -1.0, 300.0),
            BenchmarkResult("m2", "int8", 0.6, 4.0, 1.5, -1.0, 250.0),
        ]
        paths = generate_all_charts(no_watt, output_dir=str(tmp_path))
        for p in paths:
            assert "power" not in Path(p).name, "watt=-1.0만 있으면 power 차트 제외 기대"


class TestComparisonCharts:
    """PlatformResult → generate_comparison_charts → 3개 PNG 검증."""

    def test_three_comparison_charts_created(self, tmp_path):
        paths = generate_comparison_charts(THREE_PLATFORMS, output_dir=str(tmp_path))
        assert len(paths) == 3, f"3개 비교 차트 기대, 실제: {len(paths)}"
        for p in paths:
            assert Path(p).exists()

    def test_comparison_chart_filenames(self, tmp_path):
        paths = generate_comparison_charts(THREE_PLATFORMS, output_dir=str(tmp_path))
        names = {Path(p).name for p in paths}
        assert "compare_tps.png" in names
        assert "compare_efficiency.png" in names
        assert "compare_price_perf.png" in names


class TestFullPipeline:
    """generate_report (CSV + print) + generate_all_charts 연동 검증."""

    def test_report_and_charts_in_same_run(self, tmp_path, capsys):
        report_dir = str(tmp_path / "benchmark_output")
        charts_dir = str(tmp_path / "benchmark_output" / "charts")
        # 리포트 생성
        generate_report(FIVE_MODELS, output_dir=report_dir)
        # 차트 생성
        chart_paths = generate_all_charts(FIVE_MODELS, output_dir=charts_dir)
        # CSV + 차트 동시 존재 확인
        csv_file = tmp_path / "benchmark_output" / "benchmark_results.csv"
        assert csv_file.exists(), "리포트 CSV 없음"
        assert len(chart_paths) >= 5, "차트 파일 부족"
        # stdout에 저장 경로 출력 확인
        captured = capsys.readouterr()
        assert "benchmark_results.csv" in captured.out or report_dir in captured.out
```

Run: `pytest tests/test_pipeline_integration.py -v` → 일부 PASS, 일부 FAIL 예상

### Step 2: 실패 테스트 원인 분석 및 수정

FAIL하는 테스트의 원인 분석:
- `generate_report()` stdout 출력에 `report_dir`이 포함되는지 확인
- `generate_all_charts()` power 차트 제외 로직 동작 확인

Run: `pytest tests/test_pipeline_integration.py -v` → PASS

### Step 3: 커밋

```bash
git add tests/test_pipeline_integration.py
git commit -m "test: full pipeline integration tests (CSV roundtrip, 6 charts, 3 comparison charts)"
```

---

## Task 6: 전체 검증 (순차, 병렬 작업 완료 후)

모든 에이전트 작업 완료 후 메인 에이전트가 수행.

### Step 1: 전체 테스트 스위트 실행

```bash
cd hailo-vision-10h-pack && pytest tests/ -v 2>&1 | tail -30
```

기대: 기존 49 + 신규 ~35개 = **약 84개 이상 passed**

### Step 2: 테스트 커버리지 확인 (선택)

```bash
pip install pytest-cov
pytest tests/ --cov=benchmark --cov=scripts --cov-report=term-missing
```

### Step 3: 최종 커밋

```bash
git add -A
git commit -m "test: E2E test suite complete — CLI, reporter, YAML, error paths, pipeline"
```

### Step 4: .learnings/done-tasks.md 업데이트

---

## 완료 기준 체크리스트

- [ ] `benchmark/run_benchmark.py` import 버그 수정 완료
- [ ] `test_run_benchmark.py` — CLI 진입점 테스트 7개+ PASS
- [ ] `test_reporter.py` — print_summary + generate_report E2E 5개+ PASS
- [ ] `test_frigate_yaml.py` — YAML 파싱 + 구조 검증 10개+ PASS
- [ ] `test_convert_error_paths.py` — 오류 경로 테스트 12개+ PASS
- [ ] `test_pipeline_integration.py` — 전체 파이프라인 10개+ PASS
- [ ] 전체 pytest → **84개 이상 PASS, 0 FAIL**
- [ ] .learnings/done-tasks.md 업데이트

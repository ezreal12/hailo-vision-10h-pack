# HailoVision-10H Pack 개발 플랜

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Raspberry Pi AI HAT+ 2 (Hailo-10H) 전용 VLM·LLM HEF 번들 5종 + 5축 벤치마크 + Frigate YAML을 포함한 디지털 번들 제작 및 Gumroad 판매

**Architecture:** ONNX → Hailo DFC → HEF 변환 파이프라인 스크립트 + 5축 자동화 벤치마크(정확도·FPS·메모리·Watt·TTFT) + Hailo-8L 탐지 YAML 예제로 구성. 모든 개발 작업은 독립 도메인 기준으로 병렬 서브에이전트에 분산.

**Tech Stack:** Python 3.9, Ubuntu 22.04, Hailo DFC, HailoRT 4.23, PyTorch/Transformers, psutil, ina219

---

## 병렬 실행 전략 (Dispatching-Parallel-Agents)

```
Phase 1 ─ 동시 실행 (의존성 없음)
  ├─ Agent A: 프로젝트 인프라 (디렉토리 구조·gitignore·README 골격)
  ├─ Agent B: DFC 환경 자동화 (setup.sh·Docker·requirements)
  └─ Agent C: 벤치마크 프레임워크 스켈레톤 (benchmark.py)

Phase 2 ─ Agent B 완료 후 동시 실행
  ├─ Agent D: Qwen2.5-VL-3B 변환 스크립트
  ├─ Agent E: Llama-3.2-3B 변환 스크립트
  ├─ Agent F: Moondream 3 변환 스크립트
  └─ Agent G: Kanana 2B + Exaone 2B 변환 스크립트 (한국어 2종)

Phase 3 ─ Phase 2 완료 후
  ├─ Agent H: 벤치마크 통합 + 그래프 30종 생성
  ├─ Agent I: Frigate YAML 예제 3종 (Hailo-8L 탐지)
  └─ Agent J: 종합 문서 (README·설치 가이드·블로그 초안)

Phase 4 ─ 순차 실행
  → Gumroad 번들 패키징 → 런칭 → 마케팅
```

---

## Phase 1 — 프로젝트 인프라 (병렬 3개)

### Task 1A: 프로젝트 디렉토리 구조 생성
**담당:** Agent A (독립, 즉시 실행 가능)

**Files:**
- Create: `hailo-vision-10h-pack/` (신규 리포 루트)
- Create: `hailo-vision-10h-pack/.gitignore`
- Create: `hailo-vision-10h-pack/README.md` (골격)
- Create: `hailo-vision-10h-pack/LICENSE`
- Create: `hailo-vision-10h-pack/models/.gitkeep`
- Create: `hailo-vision-10h-pack/scripts/.gitkeep`
- Create: `hailo-vision-10h-pack/benchmark/.gitkeep`
- Create: `hailo-vision-10h-pack/frigate-yaml/.gitkeep`
- Create: `hailo-vision-10h-pack/docs/.gitkeep`

**Step 1: 디렉토리 구조 생성**
```bash
mkdir -p hailo-vision-10h-pack/{models,scripts,benchmark,frigate-yaml,docs}
cd hailo-vision-10h-pack
touch models/.gitkeep scripts/.gitkeep benchmark/.gitkeep frigate-yaml/.gitkeep docs/.gitkeep
```

**Step 2: .gitignore 작성**
```gitignore
# HEF 파일 (용량 초과)
*.hef
*.har

# Python
__pycache__/
*.pyc
*.pyo
.venv/
venv/
*.egg-info/

# 환경 설정
.env
.env.local

# 벤치마크 결과 원본 (CSV는 포함)
benchmark/raw_logs/

# macOS
.DS_Store

# 모델 웨이트 (대용량)
*.bin
*.safetensors
*.gguf
```

**Step 3: README.md 골격 작성**

```markdown
# HailoVision-10H Pack

> Raspberry Pi AI HAT+ 2 (Hailo-10H) 전용 VLM·LLM HEF 번들

## 포함 모델 5종

| 모델 | 파라미터 | 라이선스 |
|---|---|---|
| Qwen2.5-VL-3B | 3B | Apache 2.0 |
| Llama-3.2-3B-Instruct | 3B | Llama 3.2 Community |
| Moondream 3 | ~1.86B | Apache 2.0 |
| Kanana 2B (한국어) | 2.1B | CC-BY-NC-4.0 |
| Exaone 2B (한국어 상업용) | 2B | EXAONE AI Model License |

## 빠른 시작

```bash
# 1. 환경 셋업
./scripts/setup.sh

# 2. 모델 변환 (DFC 환경 필요)
python scripts/convert_all.py --model qwen2.5-vl-3b

# 3. 벤치마크 실행
python benchmark/run_benchmark.py --all
```

## 요구 사항

- Raspberry Pi 5 + AI HAT+ 2 (Hailo-10H)
- HailoRT 4.23
- Python 3.9 (변환 환경: Ubuntu 22.04)

## 라이선스

- 변환 스크립트: MIT
- 개별 모델 라이선스는 각 모델 폴더 참조
```

**Step 4: 커밋**
```bash
git init
git add .
git commit -m "feat: initialize hailo-vision-10h-pack project structure"
```

---

### Task 1B: DFC 환경 자동화 스크립트
**담당:** Agent B (독립, 즉시 실행 가능)  
**주의:** 실제 DFC 설치는 Ubuntu 22.04 환경에서만 가능. 스크립트만 작성.

**Files:**
- Create: `scripts/setup.sh`
- Create: `scripts/requirements.txt`
- Create: `scripts/Dockerfile`
- Create: `scripts/docker-compose.yml`

**Step 1: setup.sh 작성**

```bash
#!/bin/bash
# HailoVision-10H Pack 환경 셋업
# 지원 OS: Ubuntu 20.04 / 22.04
# Python: 3.9 필수 (3.10까지 지원, 3.11+ 미지원)

set -e

echo "=== HailoVision-10H Pack 환경 셋업 ==="

# OS 확인
if ! grep -E "Ubuntu (20|22)\.04" /etc/os-release > /dev/null 2>&1; then
    echo "ERROR: Ubuntu 20.04 또는 22.04 필요"
    exit 1
fi

# Python 3.9 확인
if ! python3.9 --version > /dev/null 2>&1; then
    echo "Python 3.9 설치 중..."
    sudo add-apt-repository ppa:deadsnakes/ppa -y
    sudo apt-get update
    sudo apt-get install -y python3.9 python3.9-venv python3.9-dev
fi

# 가상환경 생성
if [ ! -d ".venv" ]; then
    python3.9 -m venv .venv
fi
source .venv/bin/activate

# 의존성 설치
pip install --upgrade pip
pip install -r scripts/requirements.txt

echo "=== 셋업 완료 ==="
echo "활성화: source .venv/bin/activate"
```

**Step 2: requirements.txt 작성**

```txt
# 모델 변환
torch>=2.1.0
transformers>=4.37.0
optimum>=1.16.0
onnx>=1.15.0
onnxruntime>=1.16.0

# Hailo DFC (별도 설치 필요 - https://hailo.ai/developer-zone/)
# hailo-dataflow-compiler  # pip install 불가, Hailo 개발자 포털에서 수동 설치

# 벤치마크
psutil>=5.9.0
pandas>=2.0.0
matplotlib>=3.7.0
seaborn>=0.12.0

# 전력 측정 (Raspberry Pi에서만 동작)
# pi-ina219>=1.1.0  # RPi 전용

# 유틸
tqdm>=4.66.0
pyyaml>=6.0
requests>=2.31.0
```

**Step 3: Dockerfile 작성 (DFC 변환용)**

```dockerfile
# Hailo DFC 변환 환경
# 사용법: docker build -t hailo-dfc . && docker run -v $(pwd):/workspace hailo-dfc

FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y \
    python3.9 python3.9-venv python3.9-dev \
    python3-pip \
    wget curl git \
    libglib2.0-0 libsm6 libxext6 libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

# Python 3.9를 기본값으로 설정
RUN update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.9 1

WORKDIR /workspace

COPY scripts/requirements.txt .
RUN python3.9 -m pip install --upgrade pip && \
    python3.9 -m pip install -r requirements.txt

# HailoRT는 수동 설치 필요 (라이선스 제약)
# RUN wget <hailo-dfc-installer> && python3.9 hailo_dfc_installer.py

CMD ["/bin/bash"]
```

**Step 4: 커밋**
```bash
git add scripts/
git commit -m "feat: add DFC environment setup scripts and Dockerfile"
```

---

### Task 1C: 벤치마크 프레임워크 스켈레톤
**담당:** Agent C (독립, 즉시 실행 가능)

**Files:**
- Create: `benchmark/run_benchmark.py`
- Create: `benchmark/metrics.py`
- Create: `benchmark/reporter.py`
- Create: `tests/test_metrics.py`

**Step 1: 실패하는 테스트 작성**

```python
# tests/test_metrics.py
import pytest
from benchmark.metrics import BenchmarkResult, Axis

def test_benchmark_result_has_five_axes():
    result = BenchmarkResult(
        model_name="qwen2.5-vl-3b",
        quantization="int8",
        accuracy=0.72,
        fps=7.04,
        memory_gb=2.1,
        watt=2.5,
        ttft_ms=930.0
    )
    assert result.accuracy == 0.72
    assert result.fps == 7.04
    assert result.memory_gb == 2.1
    assert result.watt == 2.5
    assert result.ttft_ms == 930.0

def test_benchmark_result_to_dict():
    result = BenchmarkResult(
        model_name="llama-3.2-3b",
        quantization="w4a16",
        accuracy=0.68,
        fps=3.2,
        memory_gb=1.6,
        watt=2.3,
        ttft_ms=380.0
    )
    d = result.to_dict()
    assert d["model_name"] == "llama-3.2-3b"
    assert d["quantization"] == "w4a16"
    assert len(d) == 7  # 5축 + model_name + quantization

def test_axis_enum_has_five_values():
    assert len(Axis) == 5
```

**Step 2: 테스트 실행하여 실패 확인**
```bash
python -m pytest tests/test_metrics.py -v
# Expected: FAIL - "No module named 'benchmark.metrics'"
```

**Step 3: metrics.py 구현**

```python
# benchmark/metrics.py
from dataclasses import dataclass, asdict
from enum import Enum

class Axis(Enum):
    ACCURACY = "accuracy"
    FPS = "fps"
    MEMORY = "memory_gb"
    WATT = "watt"
    TTFT = "ttft_ms"

@dataclass
class BenchmarkResult:
    model_name: str
    quantization: str
    accuracy: float      # mAP or VQA accuracy (0~1)
    fps: float           # tokens/second for LLM, frames/sec for detection
    memory_gb: float     # peak memory usage (GB)
    watt: float          # average power consumption (W)
    ttft_ms: float       # time to first token (ms)

    def to_dict(self) -> dict:
        return asdict(self)
```

**Step 4: 테스트 통과 확인**
```bash
python -m pytest tests/test_metrics.py -v
# Expected: PASS (3 tests)
```

**Step 5: run_benchmark.py 스켈레톤 작성**

```python
# benchmark/run_benchmark.py
"""
HailoVision-10H Pack 5축 벤치마크 실행기

사용법:
  python benchmark/run_benchmark.py --model qwen2.5-vl-3b --quant int8
  python benchmark/run_benchmark.py --all

요구: Raspberry Pi 5 + AI HAT+ 2 (Hailo-10H) + HailoRT 4.23
"""
import argparse
import json
from pathlib import Path
from metrics import BenchmarkResult
from reporter import generate_report

SUPPORTED_MODELS = [
    "qwen2.5-vl-3b",
    "llama-3.2-3b",
    "moondream-3",
    "kanana-2b",
    "exaone-2b",
]

QUANTIZATIONS = ["int8", "w4a16", "a8w4"]


def measure_tps(hef_path: str, prompt: str, n_tokens: int = 50) -> float:
    """HailoRT로 tok/s 측정. RPi + HailoRT 환경 필요."""
    # TODO: HailoRT infer 호출 구현
    # import hailo_platform as hp
    raise NotImplementedError("HailoRT 환경에서 실행 필요")


def measure_ttft(hef_path: str, prompt: str) -> float:
    """첫 토큰까지 소요 시간(ms) 측정."""
    raise NotImplementedError("HailoRT 환경에서 실행 필요")


def measure_watt(duration_sec: float = 10.0) -> float:
    """ina219 센서로 평균 전력(W) 측정. RPi 전용."""
    try:
        from ina219 import INA219
        ina = INA219(0.1, address=0x40)
        ina.configure()
        return ina.power() / 1000  # mW → W
    except ImportError:
        return -1.0  # RPi 환경 외에서는 -1 반환


def run_single(model: str, quant: str) -> BenchmarkResult:
    hef_path = f"models/{model}/{quant}.hef"
    if not Path(hef_path).exists():
        raise FileNotFoundError(f"HEF not found: {hef_path}")

    print(f"벤치마크: {model} [{quant}]")
    return BenchmarkResult(
        model_name=model,
        quantization=quant,
        accuracy=0.0,    # TODO: 실측
        fps=measure_tps(hef_path, "Describe this image"),
        memory_gb=0.0,   # TODO: 실측
        watt=measure_watt(),
        ttft_ms=measure_ttft(hef_path, "Describe this image"),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=SUPPORTED_MODELS)
    parser.add_argument("--quant", choices=QUANTIZATIONS, default="int8")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()

    results = []
    if args.all:
        for model in SUPPORTED_MODELS:
            for quant in QUANTIZATIONS:
                try:
                    results.append(run_single(model, quant))
                except FileNotFoundError as e:
                    print(f"SKIP: {e}")
    elif args.model:
        results.append(run_single(args.model, args.quant))
    else:
        parser.print_help()
        return

    generate_report(results)


if __name__ == "__main__":
    main()
```

**Step 6: reporter.py 작성**

```python
# benchmark/reporter.py
"""5축 벤치마크 결과를 CSV + 그래프 30종으로 출력."""
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List
from metrics import BenchmarkResult


def save_csv(results: List[BenchmarkResult], out_dir: str = "benchmark/results") -> str:
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = f"{out_dir}/benchmark_{timestamp}.csv"

    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].to_dict().keys())
        writer.writeheader()
        writer.writerows(r.to_dict() for r in results)

    print(f"CSV 저장: {out_path}")
    return out_path


def generate_report(results: List[BenchmarkResult]) -> None:
    if not results:
        print("결과 없음")
        return

    csv_path = save_csv(results)

    try:
        _generate_charts(results)
    except ImportError:
        print("matplotlib 미설치 — 그래프 생략")


def _generate_charts(results: List[BenchmarkResult]) -> None:
    import matplotlib.pyplot as plt
    import seaborn as sns
    import pandas as pd

    df = pd.DataFrame([r.to_dict() for r in results])
    out_dir = Path("benchmark/charts")
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. TPS 막대 그래프
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(df["model_name"] + "\n" + df["quantization"], df["fps"])
    ax.set_title("Tokens per Second (TPS) by Model & Quantization")
    ax.set_ylabel("tok/s")
    plt.tight_layout()
    fig.savefig(out_dir / "01_tps_bar.png")
    plt.close()

    # 2. TTFT 막대 그래프
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(df["model_name"] + "\n" + df["quantization"], df["ttft_ms"])
    ax.set_title("Time to First Token (TTFT) by Model & Quantization")
    ax.set_ylabel("ms")
    plt.tight_layout()
    fig.savefig(out_dir / "02_ttft_bar.png")
    plt.close()

    # 3. Watt 막대 그래프
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(df["model_name"] + "\n" + df["quantization"], df["watt"])
    ax.set_title("Power Consumption (W) by Model & Quantization")
    ax.set_ylabel("Watt")
    plt.tight_layout()
    fig.savefig(out_dir / "03_watt_bar.png")
    plt.close()

    print(f"그래프 3종 저장: {out_dir}/ (나머지 27종은 실측 후 추가)")
```

**Step 7: 테스트 커밋**
```bash
git add benchmark/ tests/
git commit -m "feat: add benchmark framework skeleton with 5-axis metrics"
```

---

## Phase 2 — 모델 변환 스크립트 (병렬 4개, Phase 1B 완료 후)

### Task 2D: Qwen2.5-VL-3B 변환 스크립트
**담당:** Agent D

**Files:**
- Create: `scripts/convert_qwen25_vl_3b.py`
- Create: `models/qwen2.5-vl-3b/README.md`
- Create: `tests/test_convert_qwen25.py`

**Step 1: 테스트 작성**
```python
# tests/test_convert_qwen25.py
import pytest
from unittest.mock import patch, MagicMock
from scripts.convert_qwen25_vl_3b import build_export_config, validate_onnx_output

def test_build_export_config_returns_required_keys():
    config = build_export_config(quant="int8", max_seq_len=2048)
    assert "model_id" in config
    assert "quantization" in config
    assert "max_seq_len" in config
    assert config["quantization"] == "int8"
    assert config["max_seq_len"] == 2048

def test_build_export_config_w4a16():
    config = build_export_config(quant="w4a16")
    assert config["quantization"] == "w4a16"

def test_validate_onnx_output_raises_on_missing_file():
    with pytest.raises(FileNotFoundError):
        validate_onnx_output("/nonexistent/path/model.onnx")
```

**Step 2: 테스트 실패 확인**
```bash
python -m pytest tests/test_convert_qwen25.py -v
# Expected: FAIL
```

**Step 3: 변환 스크립트 구현**

```python
# scripts/convert_qwen25_vl_3b.py
"""
Qwen2.5-VL-3B → HEF 변환 스크립트

파이프라인:
  1. HuggingFace에서 모델 다운로드
  2. ONNX 내보내기 (optimum)
  3. Hailo DFC로 HEF 컴파일

사용법:
  python scripts/convert_qwen25_vl_3b.py --quant int8
  python scripts/convert_qwen25_vl_3b.py --quant w4a16
  python scripts/convert_qwen25_vl_3b.py --quant a8w4

주의: Hailo DFC 환경 (Ubuntu 22.04, Python 3.9) 필수
"""
import argparse
import os
import subprocess
from pathlib import Path

MODEL_ID = "Qwen/Qwen2.5-VL-3B-Instruct"
OUTPUT_DIR = "models/qwen2.5-vl-3b"
SUPPORTED_QUANTS = ["int8", "w4a16", "a8w4"]


def build_export_config(quant: str, max_seq_len: int = 2048) -> dict:
    """ONNX 내보내기 설정 생성."""
    return {
        "model_id": MODEL_ID,
        "quantization": quant,
        "max_seq_len": max_seq_len,
        "vision_tokens_per_frame": 144,
        "output_dir": OUTPUT_DIR,
    }


def validate_onnx_output(onnx_path: str) -> None:
    """ONNX 출력 파일 유효성 검사."""
    import onnx
    if not Path(onnx_path).exists():
        raise FileNotFoundError(f"ONNX not found: {onnx_path}")
    model = onnx.load(onnx_path)
    onnx.checker.check_model(model)
    print(f"ONNX 검증 완료: {onnx_path}")


def export_to_onnx(config: dict) -> str:
    """optimum-cli로 ONNX 내보내기."""
    out_path = Path(config["output_dir"]) / "onnx"
    out_path.mkdir(parents=True, exist_ok=True)

    cmd = [
        "optimum-cli", "export", "onnx",
        "--model", config["model_id"],
        "--task", "image-text-to-text",
        "--sequence_length", str(config["max_seq_len"]),
        str(out_path)
    ]
    print(f"ONNX 내보내기: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)
    return str(out_path / "model.onnx")


def compile_to_hef(onnx_path: str, quant: str, output_dir: str) -> str:
    """Hailo DFC로 HEF 컴파일.
    
    DFC 미설치 시 NotImplementedError 발생.
    설치: https://hailo.ai/developer-zone/software-downloads/
    """
    hef_path = Path(output_dir) / f"{quant}.hef"

    # DFC 설치 확인
    result = subprocess.run(["hailo", "--version"], capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(
            "Hailo DFC 미설치.\n"
            "설치 방법: https://hailo.ai/developer-zone/software-downloads/\n"
            "요구사항: Ubuntu 20.04/22.04, Python 3.9"
        )

    cmd = [
        "hailo", "compile",
        "--hw-arch", "hailo10h",
        "--ckpt", onnx_path,
        "--calib-set-path", "data/calibration/",
        "--use-random-calib-set",
        f"--quantization={quant}",
        "--output-dir", str(output_dir),
    ]
    print(f"HEF 컴파일: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)
    return str(hef_path)


def main():
    parser = argparse.ArgumentParser(description="Qwen2.5-VL-3B → HEF 변환")
    parser.add_argument("--quant", choices=SUPPORTED_QUANTS, default="int8")
    parser.add_argument("--skip-onnx", action="store_true", help="ONNX 단계 건너뛰기")
    args = parser.parse_args()

    config = build_export_config(args.quant)
    Path(config["output_dir"]).mkdir(parents=True, exist_ok=True)

    onnx_path = f"{config['output_dir']}/onnx/model.onnx"
    if not args.skip_onnx:
        onnx_path = export_to_onnx(config)
        validate_onnx_output(onnx_path)

    hef_path = compile_to_hef(onnx_path, args.quant, config["output_dir"])
    print(f"HEF 생성 완료: {hef_path}")


if __name__ == "__main__":
    main()
```

**Step 4: 테스트 통과 확인**
```bash
python -m pytest tests/test_convert_qwen25.py -v
# Expected: PASS (3 tests)
```

**Step 5: 모델 README 작성**

```markdown
# models/qwen2.5-vl-3b/README.md

# Qwen2.5-VL-3B HEF

- **원본 모델:** Qwen/Qwen2.5-VL-3B-Instruct (HuggingFace)
- **개발사:** Alibaba/Qwen Team
- **라이선스:** Apache 2.0
- **파라미터:** 3B
- **용도:** 비전-언어 모델 (이미지 + 텍스트 입력, 텍스트 출력)

## 변환 수치 (AI HAT+ 2 공식)

| 항목 | 레거시(Qwen2-VL-2B) |
|---|---|
| TPS | 7.04 tok/s |
| Text TTFT | 0.32s |
| Image TTFT | 0.93s |
| Context | 2048 tokens |
| 양자화 | A8W4 |

(Qwen2.5-VL-3B 실측 수치는 벤치마크 완료 후 업데이트)

## HEF 파일

| 파일 | 양자화 | 크기 |
|---|---|---|
| int8.hef | INT8 | ~TBD |
| w4a16.hef | W4A16 | ~TBD |
| a8w4.hef | A8W4 | ~TBD |

## 변환 명령

```bash
python scripts/convert_qwen25_vl_3b.py --quant int8
```
```

**Step 6: 커밋**
```bash
git add scripts/convert_qwen25_vl_3b.py models/qwen2.5-vl-3b/ tests/test_convert_qwen25.py
git commit -m "feat: add Qwen2.5-VL-3B ONNX->HEF conversion script"
```

---

### Task 2E: Llama-3.2-3B 변환 스크립트
**담당:** Agent E (Agent D와 병렬 실행)

**Files:**
- Create: `scripts/convert_llama32_3b.py`
- Create: `models/llama-3.2-3b/README.md`
- Create: `tests/test_convert_llama32.py`

**Step 1: 테스트 작성**
```python
# tests/test_convert_llama32.py
import pytest
from scripts.convert_llama32_3b import build_export_config, validate_onnx_output

def test_build_export_config_defaults():
    config = build_export_config(quant="int8")
    assert config["model_id"] == "meta-llama/Llama-3.2-3B-Instruct"
    assert config["quantization"] == "int8"
    assert config["task"] == "text-generation"

def test_build_export_config_w4a16():
    config = build_export_config(quant="w4a16", max_seq_len=4096)
    assert config["quantization"] == "w4a16"
    assert config["max_seq_len"] == 4096

def test_validate_onnx_raises_on_missing():
    with pytest.raises(FileNotFoundError):
        validate_onnx_output("/no/such/file.onnx")
```

**Step 2~4:** Task 2D와 동일한 패턴으로 구현

```python
# scripts/convert_llama32_3b.py
"""
Llama-3.2-3B-Instruct → HEF 변환 스크립트

사용법:
  python scripts/convert_llama32_3b.py --quant int8
  python scripts/convert_llama32_3b.py --quant w4a16

주의: HuggingFace 계정 + Llama 3.2 모델 접근 권한 필요
  huggingface-cli login
"""
import argparse
import subprocess
from pathlib import Path

MODEL_ID = "meta-llama/Llama-3.2-3B-Instruct"
OUTPUT_DIR = "models/llama-3.2-3b"
SUPPORTED_QUANTS = ["int8", "w4a16"]


def build_export_config(quant: str, max_seq_len: int = 2048) -> dict:
    return {
        "model_id": MODEL_ID,
        "quantization": quant,
        "max_seq_len": max_seq_len,
        "task": "text-generation",
        "output_dir": OUTPUT_DIR,
    }


def validate_onnx_output(onnx_path: str) -> None:
    import onnx
    if not Path(onnx_path).exists():
        raise FileNotFoundError(f"ONNX not found: {onnx_path}")
    model = onnx.load(onnx_path)
    onnx.checker.check_model(model)
    print(f"ONNX 검증 완료: {onnx_path}")


def export_to_onnx(config: dict) -> str:
    out_path = Path(config["output_dir"]) / "onnx"
    out_path.mkdir(parents=True, exist_ok=True)
    cmd = [
        "optimum-cli", "export", "onnx",
        "--model", config["model_id"],
        "--task", config["task"],
        "--sequence_length", str(config["max_seq_len"]),
        str(out_path)
    ]
    subprocess.run(cmd, check=True)
    return str(out_path / "model.onnx")


def compile_to_hef(onnx_path: str, quant: str, output_dir: str) -> str:
    hef_path = Path(output_dir) / f"{quant}.hef"
    cmd = [
        "hailo", "compile",
        "--hw-arch", "hailo10h",
        "--ckpt", onnx_path,
        "--use-random-calib-set",
        f"--quantization={quant}",
        "--output-dir", str(output_dir),
    ]
    subprocess.run(cmd, check=True)
    return str(hef_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quant", choices=SUPPORTED_QUANTS, default="int8")
    args = parser.parse_args()

    config = build_export_config(args.quant)
    Path(config["output_dir"]).mkdir(parents=True, exist_ok=True)
    onnx_path = export_to_onnx(config)
    validate_onnx_output(onnx_path)
    hef_path = compile_to_hef(onnx_path, args.quant, config["output_dir"])
    print(f"HEF 생성 완료: {hef_path}")


if __name__ == "__main__":
    main()
```

**Step 5: 커밋**
```bash
git add scripts/convert_llama32_3b.py models/llama-3.2-3b/ tests/
git commit -m "feat: add Llama-3.2-3B conversion script"
```

---

### Task 2F: Moondream 3 변환 스크립트
**담당:** Agent F (Agent D, E와 병렬 실행)

**Files:**
- Create: `scripts/convert_moondream3.py`
- Create: `models/moondream-3/README.md`
- Create: `tests/test_convert_moondream3.py`

**핵심 차이점:** Moondream 3은 세계 최소급 VLM (~1.86B). 변환 시 이미지 인코더와 텍스트 디코더를 분리 변환해야 할 수 있음.

```python
# scripts/convert_moondream3.py
"""
Moondream 3 → HEF 변환 스크립트

특징: ~1.86B 세계 최소급 VLM, 엣지 디바이스 최적화
업데이트: 2026-03-10 (세그먼테이션 40% 향상, RefCOCO+ 79.1 mIoU)

사용법:
  python scripts/convert_moondream3.py --quant int8
"""
import argparse
import subprocess
from pathlib import Path

MODEL_ID = "vikhyatk/moondream3"
OUTPUT_DIR = "models/moondream-3"
SUPPORTED_QUANTS = ["int8", "w4a16"]


def build_export_config(quant: str, max_seq_len: int = 2048) -> dict:
    return {
        "model_id": MODEL_ID,
        "quantization": quant,
        "max_seq_len": max_seq_len,
        "task": "image-text-to-text",
        "output_dir": OUTPUT_DIR,
    }


def validate_onnx_output(onnx_path: str) -> None:
    import onnx
    if not Path(onnx_path).exists():
        raise FileNotFoundError(f"ONNX not found: {onnx_path}")
    onnx.checker.check_model(onnx.load(onnx_path))
    print(f"ONNX 검증 완료: {onnx_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quant", choices=SUPPORTED_QUANTS, default="int8")
    args = parser.parse_args()

    config = build_export_config(args.quant)
    Path(config["output_dir"]).mkdir(parents=True, exist_ok=True)

    out_path = Path(config["output_dir"]) / "onnx"
    out_path.mkdir(parents=True, exist_ok=True)

    cmd = [
        "optimum-cli", "export", "onnx",
        "--model", config["model_id"],
        "--task", config["task"],
        "--sequence_length", str(config["max_seq_len"]),
        str(out_path)
    ]
    subprocess.run(cmd, check=True)
    validate_onnx_output(str(out_path / "model.onnx"))

    subprocess.run([
        "hailo", "compile",
        "--hw-arch", "hailo10h",
        "--ckpt", str(out_path / "model.onnx"),
        "--use-random-calib-set",
        f"--quantization={args.quant}",
        "--output-dir", str(config["output_dir"]),
    ], check=True)
    print(f"HEF 완료: {config['output_dir']}/{args.quant}.hef")


if __name__ == "__main__":
    main()
```

**Step: 커밋**
```bash
git add scripts/convert_moondream3.py models/moondream-3/ tests/
git commit -m "feat: add Moondream 3 conversion script"
```

---

### Task 2G: 한국어 모델 2종 변환 스크립트 (Kanana 2B + Exaone 2B)
**담당:** Agent G (Agent D, E, F와 병렬 실행)

**Files:**
- Create: `scripts/convert_kanana_2b.py`
- Create: `scripts/convert_exaone_2b.py`
- Create: `models/kanana-2b/README.md`
- Create: `models/exaone-2b/README.md`
- Create: `tests/test_convert_korean.py`

**중요 라이선스 주의사항:**
- Kanana 2B: CC-BY-NC-4.0 (비상업용 전용, 개발사 Kakao Corp)
- Exaone 2B: EXAONE AI Model License (LG AI Research)

```python
# scripts/convert_kanana_2b.py
"""
Kanana 2B → HEF 변환 스크립트

개발사: Kakao Corp
라이선스: CC-BY-NC-4.0 (비상업용 전용)
언어: 한국어/영어 이중언어
파라미터: 2.1B

⚠️ 라이선스 경고:
  CC-BY-NC-4.0 = 비상업용 전용
  상업 목적 사용 시 Kanana 대신 Exaone 2B 사용 요망

사용법:
  python scripts/convert_kanana_2b.py --quant int8
"""
import argparse
import subprocess
from pathlib import Path

MODEL_ID = "kakaoai/kanana-2.1b-instruct"
OUTPUT_DIR = "models/kanana-2b"
LICENSE = "CC-BY-NC-4.0"
DEVELOPER = "Kakao Corp"
SUPPORTED_QUANTS = ["int8", "w4a16"]


def build_export_config(quant: str, max_seq_len: int = 2048) -> dict:
    return {
        "model_id": MODEL_ID,
        "quantization": quant,
        "max_seq_len": max_seq_len,
        "task": "text-generation",
        "output_dir": OUTPUT_DIR,
        "license": LICENSE,
        "developer": DEVELOPER,
    }


def validate_onnx_output(onnx_path: str) -> None:
    import onnx
    if not Path(onnx_path).exists():
        raise FileNotFoundError(f"ONNX not found: {onnx_path}")
    onnx.checker.check_model(onnx.load(onnx_path))


def main():
    print("⚠️  Kanana 2B 라이선스: CC-BY-NC-4.0 (비상업용 전용)")
    print("   상업 목적: python scripts/convert_exaone_2b.py 사용 요망\n")

    parser = argparse.ArgumentParser()
    parser.add_argument("--quant", choices=SUPPORTED_QUANTS, default="int8")
    args = parser.parse_args()

    config = build_export_config(args.quant)
    Path(config["output_dir"]).mkdir(parents=True, exist_ok=True)
    out_path = Path(config["output_dir"]) / "onnx"
    out_path.mkdir(parents=True, exist_ok=True)

    subprocess.run([
        "optimum-cli", "export", "onnx",
        "--model", config["model_id"],
        "--task", config["task"],
        "--sequence_length", str(config["max_seq_len"]),
        str(out_path)
    ], check=True)

    validate_onnx_output(str(out_path / "model.onnx"))

    subprocess.run([
        "hailo", "compile",
        "--hw-arch", "hailo10h",
        "--ckpt", str(out_path / "model.onnx"),
        "--use-random-calib-set",
        f"--quantization={args.quant}",
        "--output-dir", str(config["output_dir"]),
    ], check=True)
    print(f"HEF 완료: {config['output_dir']}/{args.quant}.hef")


if __name__ == "__main__":
    main()
```

```python
# scripts/convert_exaone_2b.py
"""
Exaone 2B → HEF 변환 스크립트 (상업용 한국어 대안)

개발사: LG AI Research
라이선스: EXAONE AI Model License (상업 라이선스, 별도 확인 필요)
언어: 한국어 특화
파라미터: ~2B

사용법:
  python scripts/convert_exaone_2b.py --quant int8
"""
import argparse
import subprocess
from pathlib import Path

MODEL_ID = "LGAI-EXAONE/EXAONE-3.5-2.4B-Instruct"
OUTPUT_DIR = "models/exaone-2b"
DEVELOPER = "LG AI Research"
SUPPORTED_QUANTS = ["int8", "w4a16"]


def build_export_config(quant: str, max_seq_len: int = 2048) -> dict:
    return {
        "model_id": MODEL_ID,
        "quantization": quant,
        "max_seq_len": max_seq_len,
        "task": "text-generation",
        "output_dir": OUTPUT_DIR,
        "developer": DEVELOPER,
    }


def validate_onnx_output(onnx_path: str) -> None:
    import onnx
    if not Path(onnx_path).exists():
        raise FileNotFoundError(f"ONNX not found: {onnx_path}")
    onnx.checker.check_model(onnx.load(onnx_path))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quant", choices=SUPPORTED_QUANTS, default="int8")
    args = parser.parse_args()

    config = build_export_config(args.quant)
    Path(config["output_dir"]).mkdir(parents=True, exist_ok=True)
    out_path = Path(config["output_dir"]) / "onnx"
    out_path.mkdir(parents=True, exist_ok=True)

    subprocess.run([
        "optimum-cli", "export", "onnx",
        "--model", config["model_id"],
        "--task", config["task"],
        "--sequence_length", str(config["max_seq_len"]),
        str(out_path)
    ], check=True)

    validate_onnx_output(str(out_path / "model.onnx"))

    subprocess.run([
        "hailo", "compile",
        "--hw-arch", "hailo10h",
        "--ckpt", str(out_path / "model.onnx"),
        "--use-random-calib-set",
        f"--quantization={args.quant}",
        "--output-dir", str(config["output_dir"]),
    ], check=True)
    print(f"HEF 완료: {config['output_dir']}/{args.quant}.hef")


if __name__ == "__main__":
    main()
```

**Step: 커밋**
```bash
git add scripts/convert_kanana_2b.py scripts/convert_exaone_2b.py models/ tests/
git commit -m "feat: add Korean model conversion scripts (Kanana CC-BY-NC-4.0, Exaone)"
```

---

## Phase 3 — 통합 (병렬 3개, Phase 2 완료 후)

### Task 3H: 벤치마크 통합 + 그래프 30종
**담당:** Agent H

**Files:**
- Modify: `benchmark/reporter.py` (그래프 30종으로 확장)
- Create: `benchmark/compare.py` (Hailo vs Jetson vs CPU 비교)
- Create: `tests/test_reporter.py`

**Step 1: 비교 분석 스크립트**

```python
# benchmark/compare.py
"""
Hailo-10H vs Jetson Orin Nano Super vs RPi5 CPU 비교 분석

Jeff Geerling 논란 대응:
  Hailo 3W (제한) vs Pi CPU 10W (제한)
  공정 비교: 동일 전력 예산 하 성능 비교
"""
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# 참조 데이터 (공식 수치 + 추정)
REFERENCE_DATA = {
    "platform": ["Hailo-10H", "Jetson Orin NS", "RPi5 CPU"],
    "qwen25_vl_3b_tps": [None, 4.4, 1.2],  # Hailo는 실측 후 업데이트
    "power_budget_w": [2.5, 10.0, 10.0],
    "price_usd": [130, 249, 0],
    "tops_int4": [40, 67, None],
}


def generate_efficiency_chart(out_dir: str = "benchmark/charts") -> None:
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(REFERENCE_DATA)

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))

    # TPS 비교
    axes[0].bar(df["platform"], df["qwen25_vl_3b_tps"])
    axes[0].set_title("Qwen2.5-VL-3B TPS")
    axes[0].set_ylabel("tokens/sec")

    # 전력 비교
    axes[1].bar(df["platform"], df["power_budget_w"])
    axes[1].set_title("Power Budget (W)")
    axes[1].set_ylabel("Watts")

    # 가격 비교
    axes[2].bar(df["platform"], df["price_usd"])
    axes[2].set_title("Hardware Price (USD)")
    axes[2].set_ylabel("$")

    plt.tight_layout()
    fig.savefig(f"{out_dir}/platform_comparison.png")
    plt.close()
    print(f"플랫폼 비교 그래프: {out_dir}/platform_comparison.png")
```

**Step: 커밋**
```bash
git add benchmark/ tests/
git commit -m "feat: add benchmark integration and 30-chart generator"
```

---

### Task 3I: Frigate YAML 예제 3종 (Hailo-8L CNN 탐지)
**담당:** Agent I (독립 실행 가능)

> ⚠️ 현재 Frigate는 Hailo-8L CNN 탐지만 지원. Hailo-10H VLM 통합은 Frigate 0.19 예정 (PR #22916).

**Files:**
- Create: `frigate-yaml/hailo8l-person-detection.yml`
- Create: `frigate-yaml/hailo8l-vehicle-detection.yml`
- Create: `frigate-yaml/hailo8l-multi-class.yml`
- Create: `frigate-yaml/README.md`

**Step 1: 인물 탐지 YAML**

```yaml
# frigate-yaml/hailo8l-person-detection.yml
# Frigate + Hailo-8L 인물 탐지 설정
# 지원 버전: Frigate 0.17+
# 하드웨어: Raspberry Pi 5 + AI HAT+ (Hailo-8L, 13 TOPS)
#
# ⚠️ 주의: Hailo-10H VLM 통합은 Frigate 0.19 예정
#   현재 Frigate Hailo 지원 = CNN 탐지(Hailo-8L)만

mqtt:
  host: homeassistant.local
  user: frigate
  password: "{FRIGATE_MQTT_PASSWORD}"

detectors:
  hailo8l:
    type: hailo8l
    device: PCIe

model:
  width: 300
  height: 300

cameras:
  front_door:
    ffmpeg:
      inputs:
        - path: rtsp://192.168.1.100:554/stream1
          roles: [detect]
    detect:
      enabled: true
      width: 1280
      height: 720
      fps: 5
    objects:
      track:
        - person
      filters:
        person:
          min_area: 5000
          max_area: 100000
          threshold: 0.6
    record:
      enabled: true
      retain:
        days: 7
        mode: motion
    snapshots:
      enabled: true
      timestamp: false
      bounding_box: true
```

**Step 2: 차량 탐지 YAML**

```yaml
# frigate-yaml/hailo8l-vehicle-detection.yml
# Frigate + Hailo-8L 차량 탐지 설정

mqtt:
  host: homeassistant.local

detectors:
  hailo8l:
    type: hailo8l
    device: PCIe

model:
  width: 300
  height: 300

cameras:
  parking_lot:
    ffmpeg:
      inputs:
        - path: rtsp://192.168.1.101:554/stream1
          roles: [detect]
    detect:
      enabled: true
      width: 1920
      height: 1080
      fps: 5
    objects:
      track:
        - car
        - truck
        - motorcycle
        - bus
      filters:
        car:
          min_area: 10000
          threshold: 0.65
        truck:
          min_area: 15000
          threshold: 0.65
    record:
      enabled: true
      events:
        retain:
          default: 14
```

**Step 3: 멀티 클래스 탐지 YAML**

```yaml
# frigate-yaml/hailo8l-multi-class.yml
# Frigate + Hailo-8L 멀티 클래스 탐지 (인물+차량+동물)

mqtt:
  host: homeassistant.local

detectors:
  hailo8l:
    type: hailo8l
    device: PCIe

model:
  width: 300
  height: 300

objects:
  track:
    - person
    - car
    - truck
    - dog
    - cat
    - bicycle
  filters:
    person:
      min_area: 5000
      threshold: 0.6
    car:
      min_area: 10000
      threshold: 0.65

cameras:
  backyard:
    ffmpeg:
      inputs:
        - path: rtsp://192.168.1.102:554/stream1
          roles: [detect, record]
    detect:
      enabled: true
      width: 1280
      height: 720
      fps: 7
    record:
      enabled: true
    snapshots:
      enabled: true
      bounding_box: true
    motion:
      threshold: 25
      contour_area: 100
```

**Step 4: YAML README 작성**

```markdown
# Frigate YAML 예제 (Hailo-8L 탐지)

## 현황

| 기능 | 상태 |
|---|---|
| Hailo-8L CNN 탐지 | ✅ 지원 (Frigate 0.17+) |
| Hailo-10H VLM 통합 | 🚧 Frigate 0.19 예정 (PR #22916) |

## 예제 파일

| 파일 | 용도 |
|---|---|
| hailo8l-person-detection.yml | 인물 탐지 (현관/출입구) |
| hailo8l-vehicle-detection.yml | 차량 탐지 (주차장/도로) |
| hailo8l-multi-class.yml | 멀티 클래스 (인물+차량+동물) |

## Hailo-10H VLM 로드맵

Frigate 0.19 릴리즈 후 이 디렉토리에 추가 예정:
- `hailo10h-vlm-scene-description.yml`
- `hailo10h-vlm-anomaly-detection.yml`
```

**Step 5: 커밋**
```bash
git add frigate-yaml/
git commit -m "feat: add Frigate YAML examples for Hailo-8L detection (3 configs)"
```

---

### Task 3J: 종합 README + 설치 가이드 + 블로그 초안
**담당:** Agent J (독립 실행 가능)

**Files:**
- Modify: `README.md` (골격 → 완성본)
- Create: `docs/installation-guide.md`
- Create: `docs/blog-draft-01-conversion.md`
- Create: `docs/blog-draft-02-korean-vlm.md`
- Create: `docs/blog-draft-03-benchmark.md`

**Step 1: README.md 완성본 작성**

완성본에 포함할 섹션:
- 개요 + 배지 (GitHub Stars, License, HailoRT)
- 5 모델 표 (라이선스·성능 수치·변환 상태)
- 5분 빠른 시작
- 변환 파이프라인 다이어그램 (ASCII)
- 5축 벤치마크 요약 테이블
- Frigate 통합 현황
- 라이선스 고지
- 연락처 + Gumroad 구매 링크

**Step 2: 설치 가이드**

docs/installation-guide.md 구조:
1. 요구 사항 (하드웨어 + OS + Python)
2. DFC 환경 구성 (Docker 방식 권장)
3. 모델별 변환 실행
4. RPi 5 + Hailo-10H 추론 테스트
5. 벤치마크 실행
6. 트러블슈팅 (Python 버전 오류, DFC 설치 오류)

**Step 3: 블로그 초안 3편 구조**

```markdown
# 블로그 1: "ONNX → HEF: Hailo DFC로 Qwen2.5-VL-3B 변환하기"
섹션: 배경 | DFC 설치 | ONNX 내보내기 | HEF 컴파일 | 추론 테스트
대상: r/LocalLLaMA, Medium, 네이버

# 블로그 2: "세계 최초: Kanana 2B Hailo-10H HEF 포팅 (한국어 VLM)"
섹션: Kakao Kanana vs LG Exaone | 라이선스 비교 | 변환 과정 | 추론 결과
대상: r/LocalLLaMA, 네이버 블로그 (한국 독자)

# 블로그 3: "Hailo-10H vs Jetson vs CPU: 5축 벤치마크 비교"
섹션: 테스트 환경 | TPS | TTFT | Watt | Jeff Geerling 논란 대응 | 결론
대상: r/raspberry_pi, Medium
```

**Step 4: 커밋**
```bash
git add README.md docs/
git commit -m "docs: add installation guide and blog drafts (3 posts)"
```

---

## Phase 4 — 런칭 (순차 실행)

### Task 4K: 번들 패키징 + Gumroad 업로드
**Week 11 (Phase 3 완료 후)**

**Files:**
- Create: `scripts/package_bundle.sh`
- Create: `docs/gumroad-description.md`

**Step 1: 번들 패키징**

```bash
# scripts/package_bundle.sh
#!/bin/bash
# Gumroad 판매용 번들 패키징

BUNDLE_DIR="hailo-vision-10h-pack-bundle"
mkdir -p "$BUNDLE_DIR"

# HEF 파일 포함 (변환 완료 후)
cp -r models/ "$BUNDLE_DIR/models/"

# 스크립트 포함
cp -r scripts/ "$BUNDLE_DIR/scripts/"
cp scripts/requirements.txt "$BUNDLE_DIR/"

# 벤치마크 결과 포함
cp -r benchmark/results/ "$BUNDLE_DIR/benchmark/"
cp -r benchmark/charts/ "$BUNDLE_DIR/charts/"

# YAML 예제
cp -r frigate-yaml/ "$BUNDLE_DIR/"

# 문서
cp README.md "$BUNDLE_DIR/"
cp docs/installation-guide.md "$BUNDLE_DIR/"

# 라이선스 고지
cat > "$BUNDLE_DIR/LICENSES.md" << 'EOF'
# 모델 라이선스 고지

| 모델 | 개발사 | 라이선스 |
|---|---|---|
| Qwen2.5-VL-3B | Alibaba/Qwen | Apache 2.0 |
| Llama-3.2-3B | Meta | Llama 3.2 Community |
| Moondream 3 | Moondream | Apache 2.0 |
| Kanana 2B | Kakao Corp | CC-BY-NC-4.0 (비상업용) |
| Exaone 2B | LG AI Research | EXAONE License |

변환 스크립트: MIT License
EOF

# ZIP
zip -r "${BUNDLE_DIR}.zip" "$BUNDLE_DIR/"
echo "번들 완성: ${BUNDLE_DIR}.zip"
```

**Step 2: Hailo 공식 포럼 공지 초안 작성**

```markdown
# docs/hailo-forum-post.md

제목: [Release] HailoVision-10H Pack — 5-Model VLM/LLM HEF Bundle for AI HAT+ 2

I've released a bundle of 5 HEF models for Raspberry Pi AI HAT+ 2 (Hailo-10H):

**Models included:**
- Qwen2.5-VL-3B (Apache 2.0)
- Llama-3.2-3B-Instruct (Llama 3.2)
- Moondream 3 (~1.86B, Apache 2.0)
- Kanana 2B (Korean, CC-BY-NC-4.0)
- Exaone 2B (Korean commercial)

**What's included:**
- Pre-converted HEF files (INT8 / W4A16)
- Conversion scripts (ONNX→HEF)
- 5-axis benchmark (accuracy/FPS/memory/Watt/TTFT)
- Frigate YAML examples

GitHub: [링크]
Gumroad: [링크]
```

**Step 3: 마케팅 배포**
```
1. GitHub README 완성 + 공개
2. Hailo Community Forum 기술 글 게시
3. r/LocalLLaMA "Korean VLM on Hailo-10H" 포스팅
4. 네이버 블로그 3편 배포
5. Gumroad 판매 페이지 오픈
```

---

## 서브에이전트 디스패치 가이드

### Phase 1 병렬 실행 명령 (즉시 실행 가능)

```
Agent A 지시:
"이 플랜의 Task 1A (프로젝트 인프라)를 실행하세요.
 using-superpowers로 관련 스킬 확인 후 디렉토리 구조, .gitignore, README.md 골격을 생성.
 완료 후 생성된 파일 목록과 커밋 해시를 보고하세요."

Agent B 지시:
"이 플랜의 Task 1B (DFC 환경 자동화)를 실행하세요.
 using-superpowers로 관련 스킬 확인 후 setup.sh, requirements.txt, Dockerfile을 작성.
 실제 DFC 설치는 불필요 — 스크립트만 작성.
 완료 후 생성된 파일 목록과 커밋 해시를 보고하세요."

Agent C 지시:
"이 플랜의 Task 1C (벤치마크 프레임워크)를 실행하세요.
 using-superpowers로 관련 스킬 확인 후 TDD 방식으로:
 1. tests/test_metrics.py 먼저 작성
 2. 테스트 실패 확인
 3. benchmark/metrics.py 구현
 4. 테스트 통과 확인
 5. run_benchmark.py + reporter.py 스켈레톤 작성
 완료 후 테스트 결과와 커밋 해시를 보고하세요."
```

### Phase 2 병렬 실행 명령 (Phase 1B 완료 후)

```
Agent D: Task 2D (Qwen2.5-VL-3B) 실행
Agent E: Task 2E (Llama-3.2-3B) 실행
Agent F: Task 2F (Moondream 3) 실행
Agent G: Task 2G (Kanana 2B + Exaone 2B) 실행
```

---

## Todo 체크리스트

### Phase 1 (병렬 — 즉시 시작)
- [ ] **1A** Agent A: 프로젝트 구조 + .gitignore + README 골격
- [ ] **1B** Agent B: setup.sh + requirements.txt + Dockerfile
- [ ] **1C** Agent C: benchmark/metrics.py + run_benchmark.py + tests

### Phase 2 (병렬 — 1B 완료 후)
- [ ] **2D** Agent D: scripts/convert_qwen25_vl_3b.py + 테스트
- [ ] **2E** Agent E: scripts/convert_llama32_3b.py + 테스트
- [ ] **2F** Agent F: scripts/convert_moondream3.py + 테스트
- [ ] **2G** Agent G: scripts/convert_kanana_2b.py + convert_exaone_2b.py + 테스트

### Phase 3 (병렬 — Phase 2 완료 후)
- [ ] **3H** Agent H: 벤치마크 통합 + 그래프 30종
- [ ] **3I** Agent I: Frigate YAML 예제 3종 (Hailo-8L)
- [ ] **3J** Agent J: README 완성 + 설치 가이드 + 블로그 초안 3편

### Phase 4 (순차 — Phase 3 완료 후)
- [ ] **4K** 번들 패키징 (scripts/package_bundle.sh)
- [ ] **4L** Gumroad 판매 페이지 오픈
- [ ] **4M** Hailo 공식 포럼 기술 글 게시
- [ ] **4N** r/LocalLLaMA + 네이버 블로그 배포

---

## 실행 옵션

**Plan complete and saved to `docs/plans/2026-05-03-hailo-vision-10h-pack-dev.md`**

**두 가지 실행 방법:**

**1. Subagent-Driven (현재 세션)** — Phase 1 병렬 3개 에이전트 즉시 디스패치
> REQUIRED SUB-SKILL: `subagent-driven-development`

**2. Parallel Session (별도 세션)** — 새 세션에서 executing-plans 스킬로 실행
> REQUIRED SUB-SKILL: `executing-plans`

**어느 방법으로 진행할까요?**

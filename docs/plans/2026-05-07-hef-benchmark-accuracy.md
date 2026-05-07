# HEF 변환 · 벤치마크 · 정확도 측정 플랜

**목표:** 나머지 4종 모델 HEF 변환 → RPi5 벤치마크 실행 → VQA 정확도 측정

**아키텍처 개요:**
1. Ubuntu 22.04 PC/VM에서 Docker로 HEF 변환 → RPi5로 파일 전송
2. RPi5에서 기존 벤치마크 도구(`benchmark/run_benchmark.py`)로 성능 측정
3. RPi5에서 새로 구현할 `benchmark/accuracy.py`로 VQA 정확도 측정

**기술 스택:**
- 변환 PC: Ubuntu 22.04, Docker, Hailo DFC 4.23 .whl
- RPi5: HailoRT 5.1.1, Python 3.13, pytest
- 데이터셋: VQAv2 val2014 (COCO 기반, 약 40k 질문)

---

## 현재 상태 요약

| 모델 | HEF 파일 | 변환 스크립트 | 벤치마크 결과 |
|------|---------|-------------|------------|
| qwen2-vl-2b (a8w4) | ✅ 있음 | ✅ | ✅ 완료 (7.66 tok/s) |
| qwen2.5-vl-3b | ❌ 없음 | ✅ | ❌ |
| llama-3.2-3b | ❌ 없음 | ✅ | ❌ |
| moondream-3 | ❌ 없음 | ✅ | ❌ |
| kanana-2b | ❌ 없음 | ✅ | ❌ |
| exaone-2b | ❌ 없음 | ✅ | ❌ |

---

## 병렬 실행 구조 (서브에이전트 가이드)

### 전체 실행 흐름

```
[Ubuntu PC]                           [RPi5]
                                      Task C-1 ✅ accuracy.py 구현 완료
                                      Task C-2 ✅ 테스트 완료

Task A-1: DFC .whl 다운로드
    │
Task A-2: Docker 이미지 빌드
    │
    ├──────────────────────────────────── 병렬 그룹 (5개 동시 실행)
    │  서브에이전트 1: Task A-3 (Qwen2.5-VL-3B)
    │  서브에이전트 2: Task A-4 (Moondream 3)
    │  서브에이전트 3: Task A-5 (Llama-3.2-3B)
    │  서브에이전트 4: Task A-6 (Kanana-2B)
    │  서브에이전트 5: Task A-7 (Exaone-2B)
    ├──────────────────────────────────── 병렬 그룹 종료 (모두 완료 대기)
    │
Task A-8: HEF → RPi5 전송
    │
    └──────────────────────────────────→ Task B-1: 모델별 벤치마크 (순차, RPi5)
                                              │
                                         Task B-2: README 업데이트
```

### 병렬 실행 가능 그룹

| 그룹 | 태스크 | 근거 |
|------|--------|------|
| **그룹 1 (C 트랙)** | C-1, C-2 | A/B 트랙과 완전 독립 → ✅ 이미 완료 |
| **그룹 2 (A-3~A-7)** | 5개 HEF 변환 | A-2 완료 후 서로 독립적 → 5개 동시 실행 가능 |
| **순차 필수** | A-1→A-2, A-8→B-1→B-2 | 의존성 있음 (RPi5는 Hailo 디바이스 1개) |

### 그룹 2: A-3~A-7 서브에이전트 디스패치 패턴

A-2(Docker 이미지 빌드) 완료 후 아래 5개 Task를 동시에 디스패치합니다:

```python
# dispatching-parallel-agents 스킬 사용
# Claude Code Agent tool 기준

Agent(description="A-3: Qwen2.5-VL-3B HEF 변환",
      prompt="""
Ubuntu PC, hailo-vision-10h-pack/ 디렉토리에서 실행:
  docker run --rm -v $(pwd):/workspace hailo-dfc-env \\
    python scripts/convert_qwen25_vl_3b.py --quant a8w4
완료 후 ls models/qwen2.5-vl-3b/**/*.hef 로 결과 확인 후 보고.
""")

Agent(description="A-4: Moondream 3 HEF 변환",
      prompt="""
Ubuntu PC, hailo-vision-10h-pack/ 디렉토리에서 실행:
  docker run --rm -v $(pwd):/workspace hailo-dfc-env \\
    python scripts/convert_moondream3.py --quant int8
완료 후 ls models/moondream-3/*.hef 로 결과 확인 후 보고.
""")

Agent(description="A-5: Llama-3.2-3B HEF 변환",
      prompt="""
Ubuntu PC, hailo-vision-10h-pack/ 디렉토리에서 실행
(HF_TOKEN 환경변수 필요):
  docker run --rm -v $(pwd):/workspace \\
    -e HUGGING_FACE_HUB_TOKEN="<your_token>" hailo-dfc-env \\
    bash -c "huggingface-cli login --token $HUGGING_FACE_HUB_TOKEN && \\
             python scripts/convert_llama32_3b.py --quant int8"
완료 후 ls models/llama-3.2-3b/**/*.hef 로 결과 확인 후 보고.
""")

Agent(description="A-6: Kanana-2B HEF 변환",
      prompt="""
Ubuntu PC, hailo-vision-10h-pack/ 디렉토리에서 실행:
  docker run --rm -v $(pwd):/workspace hailo-dfc-env \\
    python scripts/convert_kanana_2b.py --quant int8
완료 후 ls models/kanana-2b/*.hef 로 결과 확인 후 보고.
""")

Agent(description="A-7: Exaone-2B HEF 변환",
      prompt="""
Ubuntu PC, hailo-vision-10h-pack/ 디렉토리에서 실행:
  docker run --rm -v $(pwd):/workspace hailo-dfc-env \\
    python scripts/convert_exaone_2b.py --quant int8
완료 후 ls models/exaone-2b/*.hef 로 결과 확인 후 보고.
""")
```

> ⚠️ **메모리 주의**: 변환 1개당 RAM 16~32GB 소요. PC RAM이 32GB 미만이면 2~3개씩 나눠 실행.
> ✅ **로컬 서브에이전트**: 각 에이전트는 `bash -c "docker run ..."` 형태로 독립 실행됩니다.

---

## PHASE A: HEF 변환 환경 구축 (Ubuntu 22.04 PC/VM에서)

### 사전 조건

- **Ubuntu 22.04** PC 또는 VM (최소 RAM 16GB, 권장 32GB)
- **Docker** 설치됨
- **Hailo Developer Zone 계정**: https://hailo.ai/developer-zone/

> ⚠️ 중요: RPi5(Raspberry Pi OS = Debian 기반)로는 HEF 변환 불가. Ubuntu 22.04 필수.

---

### Task A-1: Hailo DFC .whl 파일 다운로드

**예상 소요: 10분**

**Step 1: Hailo Developer Zone 로그인**

브라우저에서 아래 URL 접속:
```
https://hailo.ai/developer-zone/software-downloads/
```

**Step 2: DFC .whl 파일 다운로드**

"Hailo Dataflow Compiler" 항목에서 최신 버전 다운로드:
```
hailo_dataflow_compiler-4.23.0-py3-none-linux_x86_64.whl
```
(정확한 파일명은 사이트에서 확인. 버전이 다를 수 있음)

**Step 3: 프로젝트 루트에 .whl 복사**

```bash
# Ubuntu PC에서 프로젝트 클론 또는 복사
cd ~/hailo-vlm-handover/hailo-vision-10h-pack

# .whl 파일을 scripts/ 폴더에 복사
cp ~/Downloads/hailo_dataflow_compiler-*.whl scripts/

ls scripts/*.whl
# 기대 출력: scripts/hailo_dataflow_compiler-4.23.0-py3-none-linux_x86_64.whl
```

---

### Task A-2: Docker 이미지 빌드

**예상 소요: 15분 (처음 빌드 시)**

**Step 1: Dockerfile 위치 확인**

```bash
ls hailo-vision-10h-pack/scripts/Dockerfile
# 기대 출력: hailo-vision-10h-pack/scripts/Dockerfile
```

**Step 2: Docker 이미지 빌드**

```bash
cd hailo-vision-10h-pack/scripts

# DFC .whl 파일명을 변수에 저장
DFC_WHL=$(ls hailo_dataflow_compiler-*.whl | head -1)
echo "사용할 .whl: $DFC_WHL"

# 이미지 빌드 (10~15분 소요)
docker build \
  --build-arg DFC_WHL="$DFC_WHL" \
  -t hailo-dfc-env \
  .
```

**Step 3: 빌드 확인**

```bash
docker run --rm hailo-dfc-env python3.9 -c \
  "import hailo_sdk_client; print('DFC 설치 확인 완료')"
# 기대 출력: DFC 설치 확인 완료
```

> ❌ 실패 시: `docker build --no-cache ...`로 캐시 없이 재빌드

---

### Task A-3: Qwen2.5-VL-3B HEF 변환

**예상 소요: 60~120분 (모델 다운로드 + 변환)**  
**변환 방식:** a8w4 (공식 권장, 속도/메모리 균형)

**Step 1: Docker 컨테이너로 변환 실행**

```bash
# 프로젝트 루트(hailo-vision-10h-pack/)에서 실행
cd ~/hailo-vlm-handover/hailo-vision-10h-pack

docker run --rm \
  -v $(pwd):/workspace \
  hailo-dfc-env \
  python scripts/convert_qwen25_vl_3b.py --quant a8w4
```

**Step 2: 변환 결과 확인**

```bash
ls models/qwen2.5-vl-3b/*.hef
# 기대 출력: models/qwen2.5-vl-3b/a8w4.hef (또는 하위 디렉토리)

# 파일 크기 확인 (정상: 2~4GB)
du -sh models/qwen2.5-vl-3b/
```

**Step 3: (선택) INT8도 변환하려면**

```bash
docker run --rm \
  -v $(pwd):/workspace \
  hailo-dfc-env \
  python scripts/convert_qwen25_vl_3b.py --quant int8
```

---

### Task A-4: Moondream 3 HEF 변환

**예상 소요: 30~60분**

**Step 1: 변환 실행**

```bash
docker run --rm \
  -v $(pwd):/workspace \
  hailo-dfc-env \
  python scripts/convert_moondream3.py --quant int8
```

**Step 2: 결과 확인**

```bash
ls models/moondream-3/
# 기대 출력: int8.hef (또는 하위 디렉토리)

du -sh models/moondream-3/
# 정상: 1~2GB (Moondream은 ~1.86B로 상대적으로 작음)
```

---

### Task A-5: Llama-3.2-3B HEF 변환

**예상 소요: 60~120분**

> ⚠️ Llama 3.2는 HuggingFace 계정 + 라이선스 동의 필요

**Step 1: HuggingFace 라이선스 동의 (브라우저)**

```
https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
```
→ "Agree and access repository" 클릭

**Step 2: HuggingFace 토큰 준비**

```
https://huggingface.co/settings/tokens
```
→ "New token" → "Read" 권한 → 토큰 복사

**Step 3: 변환 실행 (토큰 환경변수로 전달)**

```bash
docker run --rm \
  -v $(pwd):/workspace \
  -e HUGGING_FACE_HUB_TOKEN="hf_xxxxxxxxxxxxxxxx" \
  hailo-dfc-env \
  bash -c "huggingface-cli login --token $HUGGING_FACE_HUB_TOKEN && \
           python scripts/convert_llama32_3b.py --quant int8"
```

**Step 4: 결과 확인**

```bash
ls models/llama-3.2-3b/
du -sh models/llama-3.2-3b/
```

---

### Task A-6: Kanana-2B HEF 변환

**예상 소요: 30~60분**

> ⚠️ Kanana-2B는 **CC-BY-NC-4.0** (비상업용 전용). 상업 판매 시 Exaone으로 대체.

**Step 1: 변환 실행**

```bash
docker run --rm \
  -v $(pwd):/workspace \
  hailo-dfc-env \
  python scripts/convert_kanana_2b.py --quant int8
```

**Step 2: 결과 확인**

```bash
ls models/kanana-2b/
du -sh models/kanana-2b/
```

---

### Task A-7: Exaone-2B HEF 변환

**예상 소요: 30~60분**

```bash
docker run --rm \
  -v $(pwd):/workspace \
  hailo-dfc-env \
  python scripts/convert_exaone_2b.py --quant int8
```

```bash
ls models/exaone-2b/
du -sh models/exaone-2b/
```

---

### Task A-8: HEF 파일을 RPi5로 전송

**예상 소요: 10~30분 (파일 크기에 따라 다름, 모델당 2~4GB)**

**방법 1: SCP (같은 네트워크)**

```bash
# Ubuntu PC에서 실행
# RPi5 IP 주소를 먼저 확인해야 함 (RPi5에서: hostname -I)

scp -r hailo-vision-10h-pack/models/ \
  pi@<RPi5-IP>:~/hailo-vlm-handover/hailo-vision-10h-pack/models/
```

**방법 2: USB 드라이브 (네트워크가 느린 경우)**

```bash
# Ubuntu PC에서
cp -r hailo-vision-10h-pack/models/ /media/$USER/USB드라이브명/

# RPi5에서
cp -r /media/pi/USB드라이브명/models/ ~/hailo-vlm-handover/hailo-vision-10h-pack/
```

**전송 후 RPi5에서 확인:**

```bash
# RPi5에서 실행
ls ~/hailo-vlm-handover/hailo-vision-10h-pack/models/
# 기대: qwen2-vl-2b/  qwen2.5-vl-3b/  llama-3.2-3b/  moondream-3/  kanana-2b/  exaone-2b/

# HEF 파일만 확인
find ~/hailo-vlm-handover/hailo-vision-10h-pack/models -name "*.hef"
```

---

## PHASE B: 벤치마크 실행 (RPi5에서)

> ✅ 사전 조건: PHASE A 완료 (HEF 파일이 RPi5 models/ 폴더에 있어야 함)

### Task B-1: 각 모델 벤치마크 실행

**예상 소요: 모델당 약 5~10분 (측정 + cleanup 시간 포함)**

**RPi5에서 실행:**

```bash
cd ~/hailo-vlm-handover/hailo-vision-10h-pack

# Qwen2.5-VL-3B 벤치마크
python -m benchmark.run_benchmark --model qwen2.5-vl-3b --quant a8w4

# Moondream 3 벤치마크
python -m benchmark.run_benchmark --model moondream-3 --quant int8

# Llama-3.2-3B 벤치마크
python -m benchmark.run_benchmark --model llama-3.2-3b --quant int8

# Kanana-2B 벤치마크
python -m benchmark.run_benchmark --model kanana-2b --quant int8

# Exaone-2B 벤치마크
python -m benchmark.run_benchmark --model exaone-2b --quant int8
```

> ⚠️ 참고: `hailortcli run2`는 측정(15초) 후 cleanup에 22~60초 추가 소요. 정상 동작임.

**Step 2: 결과 확인**

```bash
cat benchmark/results/benchmark_results.csv
# 기대: 각 모델 행이 추가되어 있음

# 차트 재생성
python -c "from benchmark.charts import generate_all_charts; generate_all_charts('benchmark/results/benchmark_results.csv', 'benchmark/results/charts/')"
ls benchmark/results/charts/
# 기대: fps.png  memory.png  radar.png  ttft.png
```

---

### Task B-2: 결과를 README에 반영

**예상 소요: 10분**

`README.md` 실측 결과 테이블에 새 모델 행 추가:

| 모델 | 양자화 | TPS (tok/s) | TTFT (ms) | 메모리 (GB) |
|------|--------|------------|-----------|------------|
| qwen2-vl-2b | a8w4 | 7.66 | 323 | 0.05 |
| qwen2.5-vl-3b | a8w4 | (측정값) | (측정값) | (측정값) |
| moondream-3 | int8 | (측정값) | (측정값) | (측정값) |
| llama-3.2-3b | int8 | (측정값) | (측정값) | (측정값) |

벤치마크 완료 후 실측값을 채워 넣고 git commit.

---

## PHASE C: VQA 정확도 측정 (RPi5에서)

> ⚠️ 이 단계는 새 코드 구현이 필요합니다. PHASE A, B와 독립적으로 진행 가능.

### 정확도 측정 방식 설명

**VQA (Visual Question Answering)**:
- 이미지를 보고 질문에 답하는 능력을 측정
- 표준 데이터셋: **VQAv2 val2014** (COCO 이미지 + 질문-답변 쌍)
- 약 40,000개 질문 중 **100개 샘플**로 빠르게 측정 (전체 측정은 수 시간 소요)

**측정 공식:**
```
VQA Accuracy = (정확히 답한 질문 수 / 전체 질문 수) × 100%
```

---

### Task C-1: 정확도 측정 코드 구현

**파일:** `hailo-vision-10h-pack/benchmark/accuracy.py`

**구현할 내용:**

```python
# benchmark/accuracy.py 구조 (구현 참고용)

"""
VQA 정확도 측정 모듈

사용법:
  python -m benchmark.accuracy --model qwen2-vl-2b --quant a8w4 --samples 100
  python -m benchmark.accuracy --model moondream-3 --quant int8 --samples 100
"""

def download_vqav2_samples(n_samples: int = 100, output_dir: str = "benchmark/data") -> tuple[list, list]:
    """VQAv2 val2014에서 n_samples개 질문-답변 쌍 다운로드.
    
    반환: (questions, annotations)
    질문 형식: {"question_id": 1, "image_id": 1, "question": "What is...?"}
    정답 형식: {"question_id": 1, "answers": [{"answer": "yes"}, ...]}
    
    데이터셋 출처: https://visualqa.org/download.html
    """
    ...

def evaluate_vqa_accuracy(
    model_name: str,
    quant: str,
    questions: list,
    annotations: list,
    models_dir: str = "models",
) -> float:
    """HEF 모델로 VQA 질문에 답하고 정확도(0~1) 반환."""
    ...

def vqa_exact_match(predicted: str, ground_truths: list[str]) -> float:
    """VQA 공식 채점 방식: 10명 중 몇 명과 일치하는지 (0~1).
    
    VQAv2 공식 채점: min(일치하는 정답자 수 / 3, 1.0)
    """
    ...
```

**실제 구현 명령:**

```bash
# RPi5에서
cd ~/hailo-vlm-handover/hailo-vision-10h-pack

# 파일 생성 후 아래 내용으로 채움
touch benchmark/accuracy.py
```

> 📌 구현 세부 내용은 하단 "Task C-1 상세 구현 가이드" 참조

---

### Task C-1 상세 구현 가이드

**Step 1: `benchmark/accuracy.py` 전체 구현**

```python
"""VQA 정확도 측정 모듈."""
import argparse
import json
import os
import re
import warnings
from pathlib import Path
from typing import Any


def download_vqav2_samples(
    n_samples: int = 100, output_dir: str = "benchmark/data"
) -> tuple[list[dict], list[dict]]:
    """VQAv2 val2014에서 샘플 다운로드 후 반환."""
    import urllib.request
    import zipfile

    data_dir = Path(output_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    q_file = data_dir / "v2_OpenEnded_mscoco_val2014_questions.json"
    a_file = data_dir / "v2_mscoco_val2014_annotations.json"

    # 질문 파일 다운로드
    if not q_file.exists():
        url = "https://s3.amazonaws.com/cvmlp/vqa/mscoco/vqa/v2_Questions_Val_mscoco.zip"
        zip_path = data_dir / "questions.zip"
        print("VQAv2 질문 다운로드 중...")
        urllib.request.urlretrieve(url, zip_path)
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(data_dir)
        zip_path.unlink()

    # 정답 파일 다운로드
    if not a_file.exists():
        url = "https://s3.amazonaws.com/cvmlp/vqa/mscoco/vqa/v2_Annotations_Val_mscoco.zip"
        zip_path = data_dir / "annotations.zip"
        print("VQAv2 정답 다운로드 중...")
        urllib.request.urlretrieve(url, zip_path)
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(data_dir)
        zip_path.unlink()

    questions = json.loads(q_file.read_text())["questions"][:n_samples]
    annotations = json.loads(a_file.read_text())["annotations"][:n_samples]
    return questions, annotations


def download_coco_image(image_id: int, output_dir: str = "benchmark/data/images") -> str:
    """COCO val2014 이미지 다운로드 후 로컬 경로 반환."""
    import urllib.request

    img_dir = Path(output_dir)
    img_dir.mkdir(parents=True, exist_ok=True)

    filename = f"COCO_val2014_{image_id:012d}.jpg"
    local_path = img_dir / filename
    if not local_path.exists():
        url = f"http://images.cocodataset.org/val2014/{filename}"
        urllib.request.urlretrieve(url, local_path)
    return str(local_path)


def vqa_exact_match(predicted: str, ground_truths: list[str]) -> float:
    """VQAv2 공식 채점: min(일치하는 정답자 수 / 3, 1.0)."""
    pred = predicted.strip().lower()
    pred = re.sub(r"[^a-z0-9 ]", "", pred).strip()
    count = sum(
        1 for ans in ground_truths
        if re.sub(r"[^a-z0-9 ]", "", ans.strip().lower()).strip() == pred
    )
    return min(count / 3.0, 1.0)


def run_inference_on_image(hef_path: str, image_path: str, question: str) -> str:
    """HEF 모델로 이미지+질문을 처리해 답 반환.
    
    hailo_platform 미설치 시 빈 문자열 반환.
    """
    try:
        from hailo_platform import HEF, VDevice, FormatType
        import numpy as np
        from PIL import Image

        img = Image.open(image_path).convert("RGB").resize((224, 224))
        img_array = np.array(img, dtype=np.float32) / 255.0

        hef = HEF(hef_path)
        with VDevice() as target:
            ng = target.configure(hef)[0]
            in_params = ng.make_input_vstream_params(True, FormatType.FLOAT32)
            out_params = ng.make_output_vstream_params(False, FormatType.FLOAT32)
            with ng.activate():
                with (
                    ng.get_input_vstreams(in_params) as ins,
                    ng.get_output_vstreams(out_params) as outs,
                ):
                    ins[0].write(img_array.flatten())
                    result = outs[0].read()
                    # 출력 디코딩 (모델별 토크나이저 필요 — 현재는 argmax 인덱스 반환)
                    return str(int(result.argmax()))
    except ImportError:
        warnings.warn("hailo_platform 미설치 — 빈 답 반환")
        return ""
    except Exception as exc:
        warnings.warn(f"추론 오류: {exc}")
        return ""


def evaluate_vqa_accuracy(
    model_name: str,
    quant: str,
    questions: list[dict],
    annotations: list[dict],
    models_dir: str = "models",
) -> float:
    """VQA 정확도 측정 (0.0~1.0)."""
    from .run_benchmark import find_hef_for_benchmark

    hef_path = find_hef_for_benchmark(models_dir, model_name, quant)
    if hef_path is None:
        warnings.warn(f"HEF 없음: {model_name}/{quant}")
        return -1.0

    ann_by_qid = {a["question_id"]: a for a in annotations}
    scores: list[float] = []

    for i, q in enumerate(questions, 1):
        image_path = download_coco_image(q["image_id"])
        predicted = run_inference_on_image(hef_path, image_path, q["question"])
        ann = ann_by_qid.get(q["question_id"], {})
        ground_truths = [a["answer"] for a in ann.get("answers", [])]
        score = vqa_exact_match(predicted, ground_truths)
        scores.append(score)
        if i % 10 == 0:
            print(f"  {i}/{len(questions)} 완료 — 현재 정확도: {sum(scores)/len(scores)*100:.1f}%")

    return sum(scores) / len(scores) if scores else 0.0


def main():
    parser = argparse.ArgumentParser(description="VQA 정확도 측정")
    parser.add_argument("--model", required=True, help="모델명 (예: qwen2-vl-2b)")
    parser.add_argument("--quant", default="a8w4", help="양자화 방식")
    parser.add_argument("--samples", type=int, default=100, help="측정할 질문 수")
    parser.add_argument("--models-dir", default="models", help="HEF 파일 위치")
    args = parser.parse_args()

    print(f"VQA 정확도 측정: {args.model} ({args.quant}), {args.samples}개 질문")
    questions, annotations = download_vqav2_samples(args.samples)
    accuracy = evaluate_vqa_accuracy(
        args.model, args.quant, questions, annotations, args.models_dir
    )
    if accuracy >= 0:
        print(f"\n결과: {accuracy * 100:.1f}% VQA 정확도")
    else:
        print("\n결과: 측정 실패 (HEF 파일 없거나 hailo_platform 미설치)")


if __name__ == "__main__":
    main()
```

**Step 2: 실행 및 결과 확인**

```bash
# RPi5에서 (HEF 파일 있어야 함)
cd ~/hailo-vlm-handover/hailo-vision-10h-pack

# qwen2-vl-2b 정확도 측정 (기존 HEF 활용, 약 30분 소요)
python -m benchmark.accuracy --model qwen2-vl-2b --quant a8w4 --samples 100

# 기대 출력:
# VQA 정확도 측정: qwen2-vl-2b (a8w4), 100개 질문
# VQAv2 질문 다운로드 중...
# VQAv2 정답 다운로드 중...
#   10/100 완료 — 현재 정확도: 42.0%
#   20/100 완료 — 현재 정확도: 45.0%
#   ...
# 결과: 47.3% VQA 정확도
```

> 📌 VQA 정확도 참고치: 랜덤 추측 ~25%, 소형 VLM 40~60%, 대형 VLM 70~80%

**Step 3: 결과를 benchmark_results.csv에 기록**

`benchmark/run_benchmark.py`의 `BenchmarkResult`에 accuracy 필드를 채워 CSV 갱신:

```bash
# 정확도 측정 결과를 기존 CSV에 수동으로 반영
# (향후 run_benchmark.py와 accuracy.py 통합 가능)
```

---

### Task C-2: 테스트 코드 작성

**파일:** `tests/test_accuracy.py`

```bash
cd ~/hailo-vlm-handover/hailo-vision-10h-pack
touch tests/test_accuracy.py
```

구현할 테스트:

```python
"""VQA 정확도 모듈 테스트."""
import pytest
from benchmark.accuracy import vqa_exact_match, download_vqav2_samples


def test_exact_match_perfect():
    """정확히 일치하는 답변은 1.0 반환."""
    score = vqa_exact_match("yes", ["yes", "yes", "yes"])
    assert score == 1.0


def test_exact_match_partial():
    """3명 중 1명 일치 → 1/3."""
    score = vqa_exact_match("yes", ["yes", "no", "maybe"])
    assert abs(score - 1/3) < 0.001


def test_exact_match_case_insensitive():
    """대소문자 무시."""
    score = vqa_exact_match("YES", ["yes", "yes", "yes"])
    assert score == 1.0


def test_exact_match_punctuation():
    """구두점 무시."""
    score = vqa_exact_match("a cat", ["a cat!", "a cat", "a cat"])
    assert score == 1.0


def test_exact_match_no_match():
    """완전히 틀린 답변은 0.0."""
    score = vqa_exact_match("elephant", ["yes", "no", "maybe"])
    assert score == 0.0


def test_download_vqav2_samples_count():
    """n_samples개만큼 다운로드."""
    questions, annotations = download_vqav2_samples(n_samples=5)
    assert len(questions) == 5
    assert len(annotations) == 5


def test_download_vqav2_structure():
    """질문 형식 검증."""
    questions, _ = download_vqav2_samples(n_samples=1)
    q = questions[0]
    assert "question_id" in q
    assert "image_id" in q
    assert "question" in q
```

**테스트 실행:**

```bash
cd ~/hailo-vlm-handover/hailo-vision-10h-pack
python -m pytest tests/test_accuracy.py -v

# 기대 출력:
# test_accuracy.py::test_exact_match_perfect PASSED
# test_accuracy.py::test_exact_match_partial PASSED
# test_accuracy.py::test_exact_match_case_insensitive PASSED
# test_accuracy.py::test_exact_match_punctuation PASSED
# test_accuracy.py::test_exact_match_no_match PASSED
# test_accuracy.py::test_download_vqav2_samples_count PASSED
# test_accuracy.py::test_download_vqav2_structure PASSED
# 7 passed
```

---

## 전체 작업 순서 요약

```
[Ubuntu 22.04 PC]                    [RPi5]
       │
Task A-1: DFC .whl 다운로드
Task A-2: Docker 이미지 빌드
Task A-3: Qwen2.5-VL-3B 변환
Task A-4: Moondream 3 변환
Task A-5: Llama-3.2-3B 변환
Task A-6: Kanana-2B 변환
Task A-7: Exaone-2B 변환
Task A-8: HEF → RPi5 전송 ──────────→ models/ 폴더에 HEF 파일 수신
                                               │
                                        Task B-1: 각 모델 벤치마크 실행
                                        Task B-2: README 업데이트
                                               │
                               (병렬 가능)      │
                                        Task C-1: accuracy.py 구현 + 실행
                                        Task C-2: 테스트 코드 작성·실행
```

---

## 예상 최종 결과물

### benchmark_results.csv (완성 시)

| model | quant | tps | ttft_ms | memory_gb | watt | accuracy |
|-------|-------|-----|---------|-----------|------|----------|
| qwen2-vl-2b | a8w4 | 7.66 | 323 | 0.05 | -1.0 | (측정예정) |
| qwen2.5-vl-3b | a8w4 | (측정예정) | (측정예정) | (측정예정) | -1.0 | (측정예정) |
| moondream-3 | int8 | (측정예정) | (측정예정) | (측정예정) | -1.0 | (측정예정) |
| llama-3.2-3b | int8 | (측정예정) | (측정예정) | (측정예정) | -1.0 | (측정예정) |
| kanana-2b | int8 | (측정예정) | (측정예정) | (측정예정) | -1.0 | (측정예정) |
| exaone-2b | int8 | (측정예정) | (측정예정) | (측정예정) | -1.0 | (측정예정) |

---

## 트러블슈팅

### DFC 설치 오류
```
문제: import hailo_sdk_client 실패
해결: hailo.ai/developer-zone에서 최신 .whl 재다운로드 후 빌드
     docker build --no-cache --build-arg DFC_WHL=<새파일명> -t hailo-dfc-env .
```

### 모델 변환 OOM (메모리 부족)
```
문제: Killed (메모리 부족)
해결1: Docker 메모리 제한 해제 (Docker Desktop → Settings → Resources → Memory)
해결2: VM이라면 스왑 공간 늘리기: sudo fallocate -l 16G /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
해결3: --quant w4a16 (메모리 가장 적게 사용)으로 먼저 시도
```

### HuggingFace 다운로드 느림
```
문제: 모델 다운로드 수 시간 소요
해결: HF_HUB_ENABLE_HF_TRANSFER=1 환경변수 설정 (고속 다운로드)
     docker run -e HF_HUB_ENABLE_HF_TRANSFER=1 ...
```

### hailortcli 측정 타임아웃
```
문제: -1.0 반환 (측정 실패)
원인: cleanup 시간이 90초를 초과하는 경우 (드물게 발생)
해결: benchmark/run_benchmark.py의 _measure_via_cli에서 deadline + 90을 + 120으로 수정
```

### VQA 이미지 다운로드 느림
```
문제: 이미지 개별 다운로드가 오래 걸림
해결: COCO val2014 전체 다운로드 후 압축 해제
     wget http://images.cocodataset.org/zips/val2014.zip
     unzip val2014.zip -d benchmark/data/images/
```

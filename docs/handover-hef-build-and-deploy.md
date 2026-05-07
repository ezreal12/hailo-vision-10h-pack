# HEF 빌드 & RPi5 배포 인수인계 가이드

> 이 문서는 Ubuntu PC(x86_64)에서 Docker로 HEF를 빌드하고,  
> Raspberry Pi 5(HailoRT 5.2.0)에 배포하는 전체 절차를 담고 있습니다.  
> 명령어를 순서대로 실행하면 바로 재현 가능합니다.

---

## 목차

1. [전제 조건](#1-전제-조건)
2. [디렉토리 구조](#2-디렉토리-구조)
3. [Step 1: Docker 이미지 빌드](#3-step-1-docker-이미지-빌드)
4. [Step 2: HEF 변환 (모델별)](#4-step-2-hef-변환-모델별)
5. [Step 3: HEF → RPi5 배포 (SCP)](#5-step-3-hef--rpi5-배포-scp)
6. [Step 4: RPi5에서 벤치마크 실행](#6-step-4-rpi5에서-벤치마크-실행)
7. [트러블슈팅](#7-트러블슈팅)

---

## 1. 전제 조건

### Ubuntu PC (빌드 머신)

| 항목 | 요구 사항 |
|------|-----------|
| OS | Ubuntu 22.04 LTS x86_64 (필수 — DFC는 x86_64 전용) |
| Docker | 24.x 이상 |
| 여유 디스크 | 최소 30 GB (모델 캐시 + ONNX + Docker 레이어) |
| 네트워크 | HuggingFace 접근 가능 (국내 → 프록시 불필요) |
| DFC .whl | `hailo-vision-10h-pack/scripts/hailo_dataflow_compiler-5.2.0-py3-none-linux_x86_64.whl` |

> **⚠ .whl 파일 없는 경우**: [Hailo 개발자 포털](https://hailo.ai/developer-zone/) 로그인 후  
> `hailo_dataflow_compiler-5.2.0-py3-none-linux_x86_64.whl` 다운로드 →  
> `hailo-vision-10h-pack/scripts/` 폴더에 위치

### Raspberry Pi 5 (배포 대상)

| 항목 | 값 |
|------|-----|
| 호스트명 | `raspberrypi` |
| 로컬 IP | `192.168.0.92` |
| 사용자 | `siusiu` |
| HailoRT | `5.2.0` (설치 완료) |
| 배포 경로 | `/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack/models/<모델명>/` |

> **SSH 접속 확인**: `ssh siusiu@192.168.0.92`

### Llama-3.2-3B 전용: HuggingFace 토큰

Llama-3.2 모델은 **Meta Gated Model**입니다. 변환 전 HF 토큰이 필요합니다.

```bash
# HuggingFace 로그인 (컨테이너 진입 후 또는 환경변수로 전달)
export HF_TOKEN="hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxx"
```

---

## 2. 디렉토리 구조

```
hailo-vision-10h-pack/
├── scripts/
│   ├── Dockerfile                          # DFC 빌드 환경
│   ├── docker-compose.yml
│   ├── requirements.txt
│   ├── hailo_dataflow_compiler-5.2.0-py3-none-linux_x86_64.whl  # ← gitignore됨
│   ├── convert_qwen25_vl_3b.py             # Qwen2.5-VL-3B 변환
│   ├── convert_llama32_3b.py              # Llama-3.2-3B 변환
│   ├── convert_moondream3.py              # Moondream 3 변환
│   ├── convert_kanana_2b.py               # Kanana-2B 변환
│   ├── convert_exaone_2b.py               # Exaone-2B 변환
│   └── verify_hef.py                      # HEF 검증 도구
└── models/
    ├── qwen2-vl-2b/      a8w4.hef          # ✅ 변환 완료
    ├── qwen2.5-vl-3b/    (비어 있음)
    ├── llama-3.2-3b/     (비어 있음)
    ├── moondream-3/      (비어 있음)
    ├── kanana-2b/        (비어 있음)
    └── exaone-2b/        (비어 있음)
```

---

## 3. Step 1: Docker 이미지 빌드

> Ubuntu PC에서 실행합니다. 최초 1회만 빌드하면 됩니다.

```bash
# 1. 프로젝트 루트로 이동
cd ~/hailo-vlm-handover/hailo-vision-10h-pack

# 2. Docker 이미지 빌드 (DFC .whl 포함)
docker build \
  --build-arg DFC_WHL=hailo_dataflow_compiler-5.2.0-py3-none-linux_x86_64.whl \
  -t hailo-dfc-env:latest \
  -f scripts/Dockerfile \
  .
```

빌드 완료 확인:

```bash
docker images | grep hailo-dfc-env
# hailo-dfc-env   latest   xxxxxxxxxxxx   ...   약 3.5 GB
```

---

## 4. Step 2: HEF 변환 (모델별)

> 모든 변환 명령은 `hailo-vision-10h-pack/` 디렉토리에서 실행합니다.  
> 변환 시간: 모델당 **60~120분** 소요 (ONNX 내보내기 + DFC 컴파일).

```bash
cd ~/hailo-vlm-handover/hailo-vision-10h-pack
```

### 4-1. Qwen2-VL-2B (이미 완료 — 참고용)

```bash
# ✅ models/qwen2-vl-2b/a8w4.hef 존재 — 재변환 불필요
```

### 4-2. Qwen2.5-VL-3B

```bash
docker run --rm \
  -v "$(pwd)":/workspace \
  -v "$HOME/.cache/huggingface":/root/.cache/huggingface \
  -e HF_HOME=/root/.cache/huggingface \
  -e PYTHONPATH=/workspace \
  -w /workspace \
  hailo-dfc-env:latest \
  python scripts/convert_qwen25_vl_3b.py --quant a8w4

# 출력 HEF: models/qwen2.5-vl-3b/a8w4.hef
```

### 4-3. Llama-3.2-3B (HF 토큰 필수)

```bash
docker run --rm \
  -v "$(pwd)":/workspace \
  -v "$HOME/.cache/huggingface":/root/.cache/huggingface \
  -e HF_HOME=/root/.cache/huggingface \
  -e HF_TOKEN="${HF_TOKEN}" \
  -e PYTHONPATH=/workspace \
  -w /workspace \
  hailo-dfc-env:latest \
  python scripts/convert_llama32_3b.py --quant a8w4

# 출력 HEF: models/llama-3.2-3b/a8w4.hef
```

> **HF_TOKEN 미설정 시**: `huggingface_hub.errors.GatedRepoError` 발생  
> Meta Llama 모델 접근 권한 신청: https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct

### 4-4. Moondream 3

```bash
docker run --rm \
  -v "$(pwd)":/workspace \
  -v "$HOME/.cache/huggingface":/root/.cache/huggingface \
  -e HF_HOME=/root/.cache/huggingface \
  -e PYTHONPATH=/workspace \
  -w /workspace \
  hailo-dfc-env:latest \
  python scripts/convert_moondream3.py --quant a8w4

# 출력 HEF: models/moondream-3/a8w4.hef
```

### 4-5. Kanana-2B (카카오 모델)

```bash
docker run --rm \
  -v "$(pwd)":/workspace \
  -v "$HOME/.cache/huggingface":/root/.cache/huggingface \
  -e HF_HOME=/root/.cache/huggingface \
  -e PYTHONPATH=/workspace \
  -w /workspace \
  hailo-dfc-env:latest \
  python scripts/convert_kanana_2b.py --quant a8w4

# 출력 HEF: models/kanana-2b/a8w4.hef
```

### 4-6. Exaone-2B (LG AI 모델)

```bash
docker run --rm \
  -v "$(pwd)":/workspace \
  -v "$HOME/.cache/huggingface":/root/.cache/huggingface \
  -e HF_HOME=/root/.cache/huggingface \
  -e PYTHONPATH=/workspace \
  -w /workspace \
  hailo-dfc-env:latest \
  python scripts/convert_exaone_2b.py --quant a8w4

# 출력 HEF: models/exaone-2b/a8w4.hef
```

### 4-7. 병렬 변환 (tmux 멀티 세션 권장)

여러 모델을 동시에 변환하려면 tmux를 사용합니다:

```bash
# tmux 세션 시작
tmux new-session -d -s convert

# 창 분할 후 각각 실행
tmux new-window -t convert -n qwen25  # 4-2 명령 실행
tmux new-window -t convert -n llama   # 4-3 명령 실행 (HF_TOKEN 필요)
tmux new-window -t convert -n moon    # 4-4 명령 실행
tmux new-window -t convert -n kanana  # 4-5 명령 실행
tmux new-window -t convert -n exaone  # 4-6 명령 실행

# 전환: Ctrl+B, 숫자키
```

### 4-8. 변환 결과 확인

```bash
# 변환된 HEF 목록 확인
find models/ -name "*.hef" -ls

# 기대 출력:
# models/qwen2-vl-2b/a8w4.hef    (기존)
# models/qwen2.5-vl-3b/a8w4.hef
# models/llama-3.2-3b/a8w4.hef
# models/moondream-3/a8w4.hef
# models/kanana-2b/a8w4.hef
# models/exaone-2b/a8w4.hef
```

---

## 5. Step 3: HEF → RPi5 배포 (SCP)

> Ubuntu PC에서 실행합니다.  
> RPi5 IP: `192.168.0.92`, 사용자: `siusiu`

### 5-1. 개별 모델 전송

```bash
cd ~/hailo-vlm-handover/hailo-vision-10h-pack

# Qwen2.5-VL-3B
scp models/qwen2.5-vl-3b/a8w4.hef \
  siusiu@192.168.0.92:/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack/models/qwen2.5-vl-3b/

# Llama-3.2-3B
scp models/llama-3.2-3b/a8w4.hef \
  siusiu@192.168.0.92:/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack/models/llama-3.2-3b/

# Moondream 3
scp models/moondream-3/a8w4.hef \
  siusiu@192.168.0.92:/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack/models/moondream-3/

# Kanana-2B
scp models/kanana-2b/a8w4.hef \
  siusiu@192.168.0.92:/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack/models/kanana-2b/

# Exaone-2B
scp models/exaone-2b/a8w4.hef \
  siusiu@192.168.0.92:/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack/models/exaone-2b/
```

### 5-2. 전체 일괄 전송 (스크립트)

```bash
cd ~/hailo-vlm-handover/hailo-vision-10h-pack

RPI5="siusiu@192.168.0.92"
REMOTE_BASE="/home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack/models"

for model in qwen2.5-vl-3b llama-3.2-3b moondream-3 kanana-2b exaone-2b; do
  HEF="models/${model}/a8w4.hef"
  if [ -f "$HEF" ]; then
    echo "전송 중: ${model} ..."
    scp "$HEF" "${RPI5}:${REMOTE_BASE}/${model}/"
    echo "완료: ${model}"
  else
    echo "스킵 (HEF 없음): ${model}"
  fi
done
```

### 5-3. 전송 확인 (RPi5에서)

```bash
ssh siusiu@192.168.0.92
find /home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack/models/ -name "*.hef" -ls
```

---

## 6. Step 4: RPi5에서 벤치마크 실행

> RPi5에 SSH로 접속한 후 실행합니다.

```bash
ssh siusiu@192.168.0.92
cd /home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack
```

### 6-1. 전체 모델 벤치마크

```bash
python -m benchmark.run_benchmark --all
```

### 6-2. 개별 모델 벤치마크

```bash
# Qwen2-VL-2B (기존 완료 모델)
python -m benchmark.run_benchmark --model qwen2-vl-2b --quant a8w4

# Qwen2.5-VL-3B
python -m benchmark.run_benchmark --model qwen2.5-vl-3b --quant a8w4

# Llama-3.2-3B
python -m benchmark.run_benchmark --model llama-3.2-3b --quant a8w4

# Moondream 3
python -m benchmark.run_benchmark --model moondream-3 --quant a8w4

# Kanana-2B
python -m benchmark.run_benchmark --model kanana-2b --quant a8w4

# Exaone-2B
python -m benchmark.run_benchmark --model exaone-2b --quant a8w4
```

### 6-3. 벤치마크 결과 확인

```bash
# 결과 CSV 조회
ls benchmark/results/

# 요약 출력
cat benchmark/results/summary.csv
```

---

## 7. 트러블슈팅

### Q. Docker 빌드 시 "DFC_WHL 미지정 또는 파일 없음" 경고

```
원인: --build-arg DFC_WHL 미전달 또는 .whl 파일이 scripts/ 폴더에 없음
해결:
  1. ls hailo-vision-10h-pack/scripts/*.whl 확인
  2. 없으면 Hailo 개발자 포털에서 hailo_dataflow_compiler-5.2.0-py3-none-linux_x86_64.whl 다운로드
  3. hailo-vision-10h-pack/scripts/ 폴더에 복사 후 재빌드
```

### Q. HEF 변환 중 "ImportError: hailo_sdk_client not found"

```
원인: Docker 이미지가 DFC 없이 빌드됨
해결: docker build --build-arg DFC_WHL=<파일명> -t hailo-dfc-env . 로 재빌드
```

### Q. Llama-3.2 변환 시 "GatedRepoError"

```
원인: HuggingFace Llama 접근 권한 없음 또는 HF_TOKEN 미설정
해결:
  1. https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct 에서 접근 승인 신청
  2. export HF_TOKEN="hf_..." 후 재실행
```

### Q. SCP 전송 시 "Permission denied" 또는 "No such file or directory"

```
원인: RPi5 원격 디렉토리 미존재
해결:
  ssh siusiu@192.168.0.92 \
    "mkdir -p /home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack/models/{qwen2.5-vl-3b,llama-3.2-3b,moondream-3,kanana-2b,exaone-2b}"
```

### Q. RPi5에서 "hailort: version mismatch"

```
원인: HEF가 DFC 5.2.0으로 변환되었으나 HailoRT 버전 불일치
현재 RPi5: HailoRT 5.2.0 (정상)
확인 방법: hailortcli fw-control identify | grep "Firmware version"
HailoRT 재설치: https://hailo.ai/developer-zone/ → HailoRT 5.2.0 다운로드
```

### Q. DFC 변환 중 OOM (Out of Memory)

```
원인: 3B 모델 변환 시 RAM 16 GB 이상 필요
해결:
  docker run ... --memory="14g" --memory-swap="20g" ...
  또는 --quant int8 (메모리 더 적게 사용)
```

---

## 부록: 버전 매트릭스

| 컴포넌트 | 버전 |
|----------|------|
| Hailo DFC | 5.2.0 |
| HailoRT (RPi5) | 5.2.0 |
| Python (빌드 컨테이너) | 3.9 |
| Ubuntu (빌드 컨테이너) | 22.04 |
| PyTorch | >=2.1.0, <2.3.0 |
| Transformers | >=4.45.0 |

> DFC 버전과 HailoRT 버전은 **반드시 일치**해야 합니다. 불일치 시 HEF 로드 실패.

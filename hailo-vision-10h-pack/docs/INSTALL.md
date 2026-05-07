# HailoVision-10H Pack 설치 가이드

> Raspberry Pi 5 + Hailo AI HAT+ 2 환경에서 VLM을 실행하기 위한 단계별 설치 안내

---

## 목차

1. [하드웨어 요구사항](#1-하드웨어-요구사항)
2. [OS 설정](#2-os-설정)
3. [Hailo 드라이버 설치](#3-hailo-드라이버-설치)
4. [변환 환경 설정](#4-변환-환경-설정-ubuntu-2204)
5. [모델 변환 단계별 안내](#5-모델-변환-단계별-안내)
6. [벤치마크 실행](#6-벤치마크-실행)
7. [문제 해결](#7-문제-해결)

---

## 1. 하드웨어 요구사항

### 필수 구성

| 항목 | 최소 사양 | 권장 사양 |
|------|---------|---------|
| Raspberry Pi | Pi 5 (4GB RAM) | Pi 5 (8GB RAM) |
| AI 가속기 | Hailo AI HAT+ 2 | Hailo AI HAT+ 2 |
| 저장 장치 | microSD 32GB | microSD 64GB 이상 (Class 10 또는 A2) |
| 전원 | 5V/3A | **5V/5A 권장** (AI HAT+ 2 구동 시 전력 부족 주의) |
| 냉각 | 기본 방열판 | 액티브 쿨러 (Active Cooler) 권장 |

> ⚠️ **전원 주의**: AI HAT+ 2 장착 시 충분한 전원이 필요합니다. 5V/5A 이상의 USB-C PD 어댑터를 사용하세요. 전력 부족 시 모델 추론 중 리셋이 발생할 수 있습니다.

### 선택 구성

- **NVME SSD**: 빠른 모델 로딩 및 대용량 모델 저장을 위해 권장 (Pi 5 M.2 HAT+ 사용)
- **이더넷 케이블**: 모델 다운로드 안정성을 위해 Wi-Fi보다 유선 권장

---

## 2. OS 설정

### 2.1 Raspberry Pi OS 설치

Raspberry Pi Imager를 사용하여 최신 Raspberry Pi OS Bookworm (64-bit)을 설치합니다.

```bash
# Raspberry Pi Imager 다운로드
# https://www.raspberrypi.com/software/

# 설치 옵션:
# - OS: Raspberry Pi OS (64-bit) — Bookworm 기반
# - 고급 설정: SSH 활성화, Wi-Fi 설정, 사용자명/비밀번호 설정
```

### 2.2 시스템 업데이트

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git curl wget build-essential python3-pip python3-venv
```

### 2.3 시스템 확인

```bash
# OS 버전 확인
uname -a
# 예상 출력: Linux raspberrypi 6.6.x-rpi-v8+ #... aarch64 GNU/Linux

# Python 버전 확인
python3 --version
# 예상 출력: Python 3.11.x (Bookworm 기본)

# RAM 확인
free -h
# 8GB 모델 권장
```

---

## 3. Hailo 드라이버 설치

### 3.1 Hailo 소프트웨어 스위트 설치 (권장 방법)

Raspberry Pi OS에서는 `hailo-all` 패키지로 한 번에 설치할 수 있습니다.

```bash
# hailo-all 패키지 설치 (HailoRT + PCIe 드라이버 포함)
sudo apt install -y hailo-all

# 설치 완료 후 재부팅
sudo reboot
```

### 3.2 수동 설치 (Hailo Developer Zone)

특정 버전이 필요하거나 `hailo-all` 설치가 안 될 경우 수동 설치합니다.

```bash
# 1. Hailo Developer Zone에서 .deb 패키지 다운로드
# URL: https://developer.hailo.ai/
# 필요 파일: hailort_4.23.x_arm64.deb

# 2. 패키지 설치
sudo dpkg -i hailort_4.23.0_arm64.deb
sudo apt-get install -f  # 의존성 해결

# 3. hailo 그룹에 현재 사용자 추가
sudo usermod -aG hailo $USER

# 4. 재부팅
sudo reboot
```

### 3.3 설치 확인

```bash
# HailoRT 버전 확인
hailortcli fw-control identify

# 예상 출력:
# Identifying board
# Control Protocol Version: 2
# Firmware Version: 4.23.0 (release,app,extended context switch buffer)
# Board Name: Hailo-10H
# Device Architecture: HAILO10H
# ...

# Python 바인딩 확인
python3 -c "import hailo_platform; print('hailo_platform OK')"
```

---

## 4. 변환 환경 설정 (Ubuntu 22.04)

> **중요**: Hailo DFC(Dataflow Compiler)는 **Ubuntu 20.04/22.04 x86_64 환경**에서만 동작합니다. Raspberry Pi(ARM)에서는 변환이 불가능합니다. 별도의 Ubuntu PC 또는 Docker 환경이 필요합니다.

### 4.1 Docker 방식 (권장)

Docker를 사용하면 호스트 환경에 관계없이 변환 환경을 구성할 수 있습니다.

```bash
# Docker 설치 (Ubuntu)
sudo apt install -y docker.io docker-compose
sudo usermod -aG docker $USER
newgrp docker

# 저장소 클론 또는 압축 파일 압축 해제 후 디렉토리 이동
# 이 저장소를 클론하거나 압축 파일을 풀어서 사용하세요
cd hailo-vision-10h-pack

# Docker 이미지 빌드
docker-compose -f scripts/docker-compose.yml build

# 컨테이너 내에서 변환 실행
docker-compose -f scripts/docker-compose.yml run --rm converter \
  python scripts/convert_qwen25_vl_3b.py --quant a8w4
```

### 4.2 로컬 venv 방식 (Ubuntu 22.04 직접 설치)

> **참고: Python 버전에 대하여**  
> Hailo DFC는 **Python 3.9–3.10만 지원**합니다.  
> 이 Python 3.9 요구사항은 **변환 환경(Ubuntu 22.04 PC) 전용**이며,  
> **실행 환경(Raspberry Pi)**은 Python 3.11(Bookworm 기본값)을 그대로 사용합니다.

```bash
# 시스템 의존성 설치
sudo apt install -y python3.9 python3.9-venv python3.9-dev

# 가상 환경 생성 (반드시 Python 3.9 사용 — DFC 요구사항)
python3.9 -m venv venv
source venv/bin/activate

# 기본 의존성 설치
pip install --upgrade pip
pip install -r scripts/requirements.txt

# Hailo DFC 설치
# Hailo Developer Zone에서 hailo_dataflow_compiler-*.whl 다운로드
# URL: https://developer.hailo.ai/
pip install hailo_dataflow_compiler-4.23.0-py3-none-linux_x86_64.whl
```

### 4.3 환경 검증

```bash
# Hailo DFC 설치 확인 (변환 환경에서는 Python 임포트로 확인 — 칩 없는 PC에서 hailortcli 실행 불가)
python -c "import hailo_sdk_client; print('Hailo DFC 설치 확인')"

# 주요 패키지 확인
python -c "import torch; print('PyTorch:', torch.__version__)"
python -c "import onnx; print('ONNX:', onnx.__version__)"
python -c "import optimum; print('Optimum:', optimum.__version__)"
```

---

## 5. 모델 변환 단계별 안내

### 5.1 전체 파이프라인 개요

```
HuggingFace 모델
      ↓
  ONNX 내보내기 (optimum-cli)
      ↓
  ONNX 검증 (onnx.checker)
      ↓
  Hailo DFC 컴파일
      ↓
  HEF 파일 생성
      ↓
  Raspberry Pi에서 실행
```

### 5.2 Qwen2.5-VL-3B 변환 (주력 VLM)

```bash
# A8W4 양자화 (권장 — 속도/정확도 균형)
python scripts/convert_qwen25_vl_3b.py --quant a8w4

# INT8 양자화 (정확도 우선)
python scripts/convert_qwen25_vl_3b.py --quant int8

# W4A16 양자화 (메모리 절약)
python scripts/convert_qwen25_vl_3b.py --quant w4a16

# 최대 시퀀스 길이 늘리기 (기본 2048)
python scripts/convert_qwen25_vl_3b.py --quant a8w4 --max-seq-len 4096

# ONNX 변환 건너뛰기 (이미 변환된 경우)
python scripts/convert_qwen25_vl_3b.py --quant a8w4 --skip-onnx
```

### 5.3 기타 모델 변환

```bash
# Moondream 3 (경량 VLM)
python scripts/convert_moondream3.py --quant int8

# Llama-3.2-3B (텍스트 생성)
python scripts/convert_llama32_3b.py --quant w4a16

# Kanana 2.1B (한국어, 비상업용)
python scripts/convert_kanana_2b.py --quant int8

# Exaone 3.5 2.4B (한국어, 상업용)
python scripts/convert_exaone_2b.py --quant w4a16
```

### 5.4 변환 결과 확인

변환 성공 시 `models/<model-name>/` 디렉토리에 HEF 파일이 생성됩니다.

```bash
ls -lh models/qwen2.5-vl-3b/
# 예상 출력:
# -rw-r--r-- 1 user user  2.1G a8w4.hef
# -rw-r--r-- 1 user user  3.4G int8.hef
# -rw-r--r-- 1 user user  1.8G w4a16.hef
```

### 5.5 HEF 파일을 Raspberry Pi로 복사

```bash
# scp로 복사
scp models/qwen2.5-vl-3b/a8w4.hef pi@<raspberry-pi-ip>:~/models/

# rsync로 복사 (재개 가능)
rsync -avz --progress models/ pi@<raspberry-pi-ip>:~/hailo-models/
```

---

## 6. 벤치마크 실행

Raspberry Pi 5 + AI HAT+ 2 환경에서 실행합니다.

```bash
# 단일 모델 벤치마크
python -m benchmark.run_benchmark --model qwen2.5-vl-3b --quant a8w4

# 전체 5종 모델 벤치마크 (시간 소요: ~30분)
python -m benchmark.run_benchmark --all

# 벤치마크 결과 리포트 생성
python -m benchmark.run_benchmark --model qwen2.5-vl-3b --quant a8w4 --report
```

벤치마크 측정 항목:
- **정확도**: 미구현 (현재 -1.0으로 표시됨 — 향후 VQA 평가 추가 예정)
- **TPS**: 초당 토큰 생성 수 (tok/s)
- **메모리**: RAM 최대 사용량 (GB)
- **전력**: 추론 중 소비 전력 (W)
- **TTFT**: 첫 토큰 생성까지의 시간 (s)

---

## 7. 문제 해결

### 7.1 Hailo DFC 설치 오류

**증상**: `ModuleNotFoundError: No module named 'hailo_sdk_client'`

```bash
# Python 버전 확인 (반드시 3.9 사용)
python --version  # 3.9.x 이어야 함

# 가상 환경 재생성
deactivate
rm -rf venv
python3.9 -m venv venv
source venv/bin/activate
pip install hailo_dataflow_compiler-*.whl
```

### 7.2 ONNX 변환 실패

**증상**: `optimum-cli export onnx` 실패

```bash
# Optimum 버전 확인 및 재설치
pip install --upgrade optimum[exporters]
pip install --upgrade transformers

# 메모리 부족 시 배치 크기 줄이기
python scripts/convert_qwen25_vl_3b.py --quant int8 --max-seq-len 1024
```

### 7.3 메모리 부족 오류

**증상**: `RuntimeError: CUDA out of memory` 또는 `Killed` (OOM)

```bash
# 스왑 메모리 늘리기 (Ubuntu 변환 환경)
sudo fallocate -l 16G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile

# 더 가벼운 양자화 방식 사용
python scripts/convert_qwen25_vl_3b.py --quant w4a16  # 메모리 절약
```

### 7.4 Hailo-10H 인식 안 됨 (Raspberry Pi)

**증상**: `hailortcli fw-control identify` 실패

```bash
# PCIe 연결 확인
lspci | grep Hailo
# 예상 출력: xx:xx.x Co-processor: Hailo Technologies Ltd. Hailo-10H AI Processor

# hailo 그룹 확인
groups $USER  # hailo 포함 여부 확인

# 드라이버 재로드
sudo modprobe hailo_pci
sudo systemctl restart hailort
```

### 7.5 변환된 HEF 파일이 실행 안 됨

**증상**: `ValueError: HEF architecture mismatch`

```bash
# HEF 타겟 아키텍처 확인
hailortcli parse-hef models/qwen2.5-vl-3b/a8w4.hef | grep "Device Architecture"
# hailo10h 이어야 함

# 컴파일 시 --hw-arch hailo10h 옵션이 사용되었는지 확인
# convert_*.py 스크립트 내 compile_to_hef() 함수에서 확인
```

---

## 캘리브레이션 데이터 안내

모든 변환 스크립트는 기본적으로 `--use-random-calib-set`을 사용합니다.

실제 데이터셋으로 캘리브레이션 정확도를 높이려면:
1. `data/calibration/` 디렉토리 생성
2. 대표 이미지 최소 100장 배치
3. 변환 스크립트의 `--use-random-calib-set`을 `--calib-set-path data/calibration/`로 교체

---

## 참고 링크

- [Hailo Developer Zone](https://developer.hailo.ai/) — DFC 다운로드, 문서
- [Raspberry Pi AI HAT+ 2 공식 가이드](https://www.raspberrypi.com/documentation/accessories/ai-hat-plus.html)
- [HailoRT Python API 문서](https://hailo.ai/developer-zone/documentation/)
- [Frigate NVR 공식 문서](https://docs.frigate.video)
- [Qwen2.5-VL HuggingFace](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct)

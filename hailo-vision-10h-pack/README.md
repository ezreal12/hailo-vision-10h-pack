# HailoVision-10H Pack

> Raspberry Pi 5 + Hailo AI HAT+ 2 (40 TOPS)에서 경량 VLM을 실행하는 완전한 개발 번들

클라우드 없이, 프라이버시 걱정 없이. $70짜리 AI 가속기로 Vision Language Model을 엣지에서 실행하세요.

## 포함 내용

- **5종 모델 변환 스크립트** (ONNX → Hailo DFC → HEF)
- **5축 벤치마크 프레임워크** (TPS/FPS/메모리/전력/TTFT 자동 측정; 정확도 평가 별도)
- **Frigate NVR YAML 예제 3종** (단일 카메라 / 다중 카메라 / Zone 기반 고급 탐지)
- **설치 가이드** (`docs/INSTALL.md`)
- **블로그 초안 3편** (`docs/blog/`)

## 하드웨어

| 구성 요소 | 사양 | 가격 (참고) |
|---------|------|---------|
| Raspberry Pi 5 | 8GB RAM 권장 | ~$80 |
| Hailo AI HAT+ 2 | Hailo-10H, 40 TOPS, 2.5W | ~$70 |
| **합계** | | **~$150** |

> Hailo AI HAT+ 2 단품 기준 $70. Raspberry Pi 5 별도 구매.

## 포함 모델 5종

| 모델 | 파라미터 | 라이선스 | 개발사 | 특징 |
|------|---------|---------|-------|------|
| Qwen2.5-VL-3B-Instruct | 3B | Apache 2.0 | Alibaba | 주력 VLM, AI HAT+ 2 공식 지원 |
| Llama-3.2-3B-Instruct | 3B | Llama 3.2 Community | Meta | 텍스트 생성 특화 |
| Moondream 3 | ~1.86B | Apache 2.0 | Vikhyat Koppu | 경량 VLM + 세그멘테이션 |
| Kanana 2.1B | 2.1B | CC-BY-NC-4.0 | Kakao Corp | 한국어 특화 ⚠️ 비상업용 |
| Exaone 3.5 2.4B | 2.4B | Exaone | LG AI Research | 한국어 상업용 |

## 벤치마크 결과

### 공식 레퍼런스 (Hailo / Raspberry Pi 공식 발표)

| 모델 | 양자화 | TPS | TTFT (이미지) | TTFT (텍스트) | 메모리 | 라이선스 |
|------|-------|-----|-------------|-------------|--------|---------|
| Qwen2.5-VL-3B | A8W4 | **7.04 tok/s** | **0.93s** | 0.32s | ~3.2GB | Apache 2.0 |
| Moondream 3 | INT8 | -¹ | -¹ | -¹ | ~1.8GB | Apache 2.0 |
| Llama-3.2-3B | W4A16 | -¹ | -¹ | -¹ | ~2.5GB | Llama 3.2 |
| Kanana 2.1B | INT8 | -¹ | -¹ | -¹ | ~2.0GB | CC-BY-NC-4.0 ⚠️ |
| Exaone 3.5 2.4B | W4A16 | -¹ | -¹ | -¹ | ~2.2GB | Exaone |

¹ RPi5 + Hailo AI HAT+ 2 실행 환경에서 측정 예정. 변환 스크립트 구현 완료 — `python -m benchmark.run_benchmark --model <model> --quant <quant>` 실행 시 자동 측정됩니다.

> Qwen2.5-VL-3B A8W4 수치는 Raspberry Pi 공식 발표 기준 (Qwen2-VL-2B 기반, 3B 실측과 차이 있을 수 있음).

### 실측 결과 (RPi5 + AI HAT+ 2, HailoRT 5.1.1)

| 모델 | 양자화 | TPS | TTFT (ms) | 호스트 메모리²  | 전력 (W) | 측정일 |
|------|-------|-----|----------|------------|---------|--------|
| Qwen2-VL-2B | A8W4 | **7.66 tok/s** | **323 ms** | 0.05 GB | N/A³ | 2026-05-06 |

² 호스트 RSS 델타 (HEF 파싱 시 증가분). 모델 가중치는 NPU 내장 메모리에 적재되어 호스트 RSS에 반영되지 않음. HEF 파일 크기: 3.1 GB.
³ INA219 전력 센서 미연결. 연결 후 `pip install ina219` 설치 시 자동 측정됩니다.

## 빠른 시작

```bash
# 1. 저장소 클론 또는 압축 파일 압축 해제
# 이 저장소를 클론하거나 압축 파일을 풀어서 사용하세요
cd hailo-vision-10h-pack

# 2. 환경 셋업 (Ubuntu 22.04 + Python 3.9 필요)
./scripts/setup.sh

# 3. 모델 변환 (Hailo DFC 환경 필요)
python scripts/convert_qwen25_vl_3b.py --quant a8w4

# 4. 벤치마크 실행 (Raspberry Pi 5 + AI HAT+ 2 필요)
python -m benchmark.run_benchmark --model qwen2.5-vl-3b --quant a8w4
```

자세한 설치 방법은 [`docs/INSTALL.md`](docs/INSTALL.md)를 참조하세요.

## 디렉토리 구조

```
hailo-vision-10h-pack/
├── models/                      # 변환된 HEF 파일 저장 위치 (git 제외)
│   ├── qwen2.5-vl-3b/          # 각 모델별 README 및 HEF
│   ├── moondream-3/
│   ├── llama-3.2-3b/
│   ├── kanana-2b/
│   └── exaone-2b/
├── scripts/                     # 변환 스크립트 + 환경 셋업
│   ├── convert_qwen25_vl_3b.py
│   ├── convert_moondream3.py
│   ├── convert_llama32_3b.py
│   ├── convert_kanana_2b.py
│   ├── convert_exaone_2b.py
│   ├── setup.sh
│   ├── Dockerfile
│   └── docker-compose.yml
├── benchmark/                   # 5축 벤치마크 프레임워크
│   ├── run_benchmark.py
│   ├── metrics.py
│   ├── reporter.py
│   ├── charts.py
│   └── compare.py
├── frigate-yaml/                # Hailo-8L 탐지 Frigate YAML 예제
│   ├── 01-basic-detection.yaml
│   ├── 02-multi-camera.yaml
│   └── 03-advanced-zones.yaml
├── docs/                        # 상세 문서
│   ├── INSTALL.md              # 설치 가이드
│   └── blog/                   # 블로그 초안
│       ├── 01-hailo-vlm-intro.md
│       ├── 02-benchmark-analysis.md
│       └── 03-frigate-integration.md
└── tests/                       # 단위 테스트
```

## 라이선스 주의사항

### 변환 스크립트 및 벤치마크 코드
MIT License — 상업적 사용 가능

### 개별 모델 라이선스

| 모델 | 라이선스 | 상업 사용 | 주의사항 |
|------|---------|---------|---------|
| Qwen2.5-VL-3B | Apache 2.0 | 가능 | - |
| Moondream 3 | Apache 2.0 | 가능 | - |
| Llama-3.2-3B | Llama 3.2 Community | 조건부 가능 | MAU 7억 초과 시 별도 라이선스 |
| Kanana 2.1B | CC-BY-NC-4.0 | **불가** | 비상업용 전용 |
| Exaone 3.5 2.4B | Exaone License | 가능 | 조건 확인 필요 |

> ⚠️ **Kanana 2.1B**는 CC-BY-NC-4.0 라이선스로 **상업적 사용이 금지**됩니다.  
> 상업용 프로젝트에는 Qwen2.5-VL-3B, Moondream 3, 또는 Exaone 3.5 2.4B를 사용하세요.

## 요구 사항

### 변환 환경 (모델 → HEF 컴파일)
- Ubuntu 20.04 또는 22.04
- Python 3.9 (3.10까지 지원, 3.11+ 미지원)
- Hailo DFC — [Hailo Developer Zone](https://hailo.ai/developer-zone/)에서 설치
- HailoRT 4.23+
- RAM 16GB 이상 권장

### 실행 환경 (Raspberry Pi)
- Raspberry Pi 5
- Raspberry Pi AI HAT+ 2 (Hailo-10H, 40 TOPS)
- Raspberry Pi OS Bookworm (64-bit)
- HailoRT 4.23+
- Python 3.9+

## Frigate NVR 연동 현황

| 기능 | 현재 상태 | 비고 |
|------|---------|------|
| Hailo-8L CNN 물체 탐지 | 지원 | Frigate 0.14+ |
| Hailo-10H VLM 추론 | 미지원 | Frigate 0.19 예정 |
| Hailo-10H CNN 탐지 | 미지원 | Community PR #22916 진행 중 |

> 현재 포함된 Frigate YAML 예제는 Hailo-8L CNN 탐지 기준으로 작성되었습니다.  
> Hailo-10H VLM 지원은 Frigate 0.19 이후 예정.

## 관련 링크

- [Hailo Developer Zone](https://hailo.ai/developer-zone/)
- [Hailo AI HAT+ 2 공식 페이지](https://www.raspberrypi.com/products/ai-hat/)
- [Frigate NVR 공식 문서](https://docs.frigate.video)
- [Frigate Hailo-10H Community PR #22916](https://github.com/blakeblackshear/frigate/pull/22916)
- [Qwen2.5-VL HuggingFace](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct)

## 기여 가이드

1. 이슈 등록 또는 Discussion에서 논의
2. Fork → Feature branch 생성
3. 코드 변경 + 테스트 추가 (`pytest tests/`)
4. Pull Request 제출

### 테스트 실행

```bash
# 전체 테스트
pytest tests/ -v

# 특정 모델 테스트
pytest tests/test_convert_qwen25.py -v
```

---

*Made with Edge AI — No Cloud, No Privacy Concerns.*

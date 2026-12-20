# hailo-vision-10h-pack

Last updated: 2026-12-20

Raspberry Pi 5 + Hailo AI HAT+ 2(Hailo-10H)에서 경량 VLM·LLM을 변환·실행·측정하기 위한 프로젝트 작업 공간입니다. 실제 코드와 설치 가이드는 `hailo-vision-10h-pack/` 디렉터리에 있으며, 루트에는 기획·기술 조사·인수인계 문서가 함께 정리되어 있습니다.

## 주요 기능 및 용도

- **모델 변환 스크립트 6종** (`hailo-vision-10h-pack/scripts/`): ONNX → Hailo DFC → HEF 파이프라인. 대상 모델은 Qwen2-VL-2B, Qwen2.5-VL-3B, Llama-3.2-3B, Moondream 3, Kanana 2B, Exaone 2B입니다.
- **벤치마크 프레임워크** (`hailo-vision-10h-pack/benchmark/`): TPS/FPS, TTFT, 메모리, 전력 측정과 CSV·Markdown 리포트·차트 생성을 지원합니다. VQA 정확도 측정 모듈(`benchmark/accuracy.py`)과 결과 비교(`benchmark/compare.py`)도 포함됩니다.
- **HEF 검증 및 추론 예제** (`scripts/verify_hef.py`, `inference/`): HEF 파일 검증, 이미지 설명(`01-image-description.py`), 실시간 카메라 스트림(`02-realtime-camera.py`) 예제.
- **Frigate NVR YAML 예제 3종** (`hailo-vision-10h-pack/frigate-yaml/`): 단일 카메라, 다중 카메라, Zone 기반 탐지 설정. Hailo-8L CNN 탐지 기준입니다.
- **문서**: 설치 가이드(`hailo-vision-10h-pack/docs/INSTALL.md`), 블로그 초안(`hailo-vision-10h-pack/docs/blog/`), 프로젝트 스펙(`01-project-spec/`), 기술 참고 자료(`02-technical-reference/`), 개발·벤치마크 플랜(`docs/plans/`). 상세 내용은 `hailo-vision-10h-pack/README.md`를 참고하세요.

## 사용법

아래 명령은 모두 `hailo-vision-10h-pack/` 디렉터리에서 실행합니다.

```bash
cd hailo-vision-10h-pack

# 1) 변환 환경 준비 (Ubuntu 20.04/22.04, Python 3.9)
./scripts/setup.sh
# Hailo DFC .whl은 Hailo Developer Zone에서 받아 수동 설치:
# pip install hailo_dataflow_compiler-*.whl

# 2) 모델 변환 (Hailo DFC 환경)
python scripts/convert_qwen25_vl_3b.py --quant a8w4

# 3) 벤치마크 (Raspberry Pi 5 + AI HAT+ 2)
python -m benchmark.run_benchmark --model qwen2.5-vl-3b --quant a8w4

# 4) HEF 검증
python scripts/verify_hef.py models/qwen2.5-vl-3b/a8w4.hef

# 5) 독립 추론 예제
python inference/01-image-description.py --hef models/qwen2.5-vl-3b/a8w4.hef --image photo.jpg
python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/a8w4.hef --camera 0 --interval 30
```

Docker로 변환 환경을 구성할 때는 Hailo DFC `.whl`을 `scripts/`에 둔 뒤 다음과 같이 빌드합니다.

```bash
docker build \
  --build-arg DFC_WHL=hailo_dataflow_compiler-5.2.0-py3-none-linux_x86_64.whl \
  -t hailo-dfc-env:latest \
  -f scripts/Dockerfile .
```

테스트는 `pytest tests/ -v`로 실행합니다.

## 저장소 구조

```
.
├── 01-project-spec/              # 제품 스펙, MVP 기획 문서
├── 02-technical-reference/       # Hailo·LLM 하드웨어/양자화 기술 조사 문서
├── docs/
│   ├── handover-hef-build-and-deploy.md
│   ├── project-comparison-hailo-vlm-vs-frigatemind.md
│   └── plans/                    # 개발·벤치마크 플랜
├── hailo-vision-10h-pack/        # 구현 번들
│   ├── README.md                 # 상세 프로젝트 README
│   ├── scripts/                  # convert_*.py, setup.sh, Dockerfile, docker-compose.yml, verify_hef.py
│   ├── benchmark/                # run_benchmark.py, accuracy.py, charts.py, compare.py, metrics.py, reporter.py, results/
│   ├── inference/                # 이미지 설명, 실시간 카메라 추론 예제
│   ├── frigate-yaml/             # Frigate NVR YAML 예제 3종
│   ├── docs/                     # INSTALL.md, blog/, plans/
│   ├── tests/                    # 단위 테스트
│   └── LICENSE                   # MIT
├── CLAUDE.md
├── init.sh
└── .mcp.json
```

## 요구사항 및 주의사항

- **변환 환경**: Ubuntu 20.04/22.04 (x86_64), Python 3.9 (Hailo DFC는 Python 3.8~3.10 지원, 3.11+ 미지원), Hailo DFC `.whl`은 Hailo Developer Zone에서 수동 설치, RAM 16GB 이상 권장. Hailo DFC는 Raspberry Pi(ARM)에서 실행할 수 없습니다.
- **실행 환경**: Raspberry Pi 5, Raspberry Pi AI HAT+ 2 (Hailo-10H, 40 TOPS), Raspberry Pi OS Bookworm (64-bit), HailoRT, Python 3.9+.
- **HEF/모델 파일**: `.hef`, `.whl` 등 대용량 바이너리는 `.gitignore`로 제외되어 저장소에 포함되지 않습니다. 변환 결과는 `models/<model-name>/`에 생성됩니다.
- **캘리브레이션**: 변환 스크립트는 기본적으로 `--use-random-calib-set`을 사용합니다. 실제 데이터셋 캘리브레이션 절차는 `docs/INSTALL.md`를 참고하세요.
- **Llama-3.2-3B**: gated model이므로 Hugging Face 토큰(`HF_TOKEN`)이 필요합니다.
- **실측 결과**: `benchmark/results/benchmark_results.csv`에 Qwen2-VL-2B A8W4 측정값(TPS 7.66 tok/s, TTFT 323 ms, 2026-05-06)이 기록되어 있습니다. 전력과 정확도는 미측정으로 `-1.0`입니다.
- **Frigate 연동**: 포함된 YAML 예제는 Hailo-8L CNN 탐지 기준입니다. Hailo-10H VLM은 Frigate에서 아직 지원되지 않습니다.
- **라이선스**: 번들 코드는 MIT License(`hailo-vision-10h-pack/LICENSE`)입니다. 모델별 라이선스가 다르며 Kanana 2B는 CC-BY-NC-4.0(비상업용)이므로 사용 전 각 모델 라이선스를 확인하세요.

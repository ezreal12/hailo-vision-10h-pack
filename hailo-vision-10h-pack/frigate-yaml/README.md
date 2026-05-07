# Frigate NVR + Hailo 설정 예제

## 현재 지원 현황 (중요)

| 기능 | 현재 상태 | 비고 |
|------|-----------|------|
| Hailo-8L CNN 물체 탐지 | **지원** | Frigate 0.14+ |
| Hailo-10H VLM (Vision Language Model) | **미지원** | Frigate 0.19 예정 |
| Hailo-10H CNN 물체 탐지 | **미지원** | Community PR #22916 진행 중 |

> **주의**: Hailo-10H (AI HAT+ 2, 40 TOPS)의 VLM 기능은 현재 Frigate에서 지원되지 않습니다.
> Hailo-10H VLM 지원은 Frigate 0.19 버전 이후에 예정되어 있습니다.
> 이 예제 파일들은 **Hailo-8L을 사용하는 CNN 기반 객체 탐지** 기준으로 작성되었습니다.

---

## 예제 파일 목록

### 01-basic-detection.yaml
**단일 카메라 기본 설정**
- Hailo-8L CNN 탐지 기본 구성
- MQTT 브로커 연동
- 현관문 단일 카메라 예시
- 기본 객체 추적 (person, car, cat, dog)

### 02-multi-camera.yaml
**다중 카메라 설정 (3개 카메라)**
- 현관(front_door), 뒷마당(back_yard), 차고(garage) 3채널
- 카메라별 목적에 따른 추적 객체 차별화
- 이벤트 기반 녹화 설정
- 스냅샷 자동 저장

### 03-advanced-zones.yaml
**Zone 기반 고급 탐지 + 알림**
- 진입 존 / 금지 구역 존 정의
- Zone 조건부 MQTT 알림
- 전체 카메라 오버뷰(Birdseye) 설정
- 7일 보존 녹화 정책
- Home Assistant 연동 예시

---

## 사전 준비사항

### 1. Hailo DFC (Dataflow Compiler) 설치
```bash
# Hailo 공식 소프트웨어 스위트 설치 (Raspberry Pi OS)
sudo apt install hailo-all

# 또는 Hailo Developer Zone에서 HailoRT 다운로드
# https://hailo.ai/developer-zone/
```

### 2. HEF 파일 준비

이 예제에서 사용하는 HEF 파일 경로: `/hailo-models/`

```bash
# 권장 디렉토리 생성
sudo mkdir -p /hailo-models

# Hailo Model Zoo에서 YOLOv8 HEF 다운로드
# https://github.com/hailo-ai/hailo_model_zoo
# hailo8l 전용 HEF 파일 사용 (hailo8 HEF와 호환되지 않음)
```

권장 모델 파일:
| 파일명 | 크기 | 용도 |
|--------|------|------|
| `yolov8s_hailo8l.hef` | ~17MB | 일반 용도 (균형) |
| `yolov8m_hailo8l.hef` | ~35MB | 높은 정확도 |
| `yolov8n_hailo8l.hef` | ~8MB | 저지연 실시간 |

> HEF 파일명은 실제 다운로드한 파일명과 일치해야 합니다.
> Hailo-8L 전용 HEF는 반드시 `hailo8l` 타입으로 컴파일된 파일을 사용하세요.

### 3. Frigate 설치 (Docker 권장)

```bash
# docker-compose.yml 예시
# Raspberry Pi 5 + Hailo-8L 환경
version: "3.9"
services:
  frigate:
    container_name: frigate
    privileged: true
    restart: unless-stopped
    image: ghcr.io/blakeblackshear/frigate:0.14.1
    devices:
      - /dev/hailo0:/dev/hailo0  # Hailo PCIe 장치
    volumes:
      - /etc/localtime:/etc/localtime:ro
      - ./config.yaml:/config/config.yml
      - /hailo-models:/hailo-models:ro
      - /mnt/frigate:/media/frigate
    ports:
      - "5000:5000"   # Web UI
      - "8554:8554"   # RTSP
      - "8555:8555/tcp"
      - "8555:8555/udp"
```

---

## Frigate 0.19 이후 (Hailo-10H VLM 지원 예정)

Frigate 0.19 버전에서 Hailo-10H VLM이 지원되면 다음과 같은 기능이 추가될 예정입니다:

- 자연어 기반 객체 설명 (예: "빨간 옷을 입은 사람")
- 장면 전체 의미 이해
- LLM 연동 이벤트 설명

Community PR: https://github.com/blakeblackshear/frigate/pull/22916

---

## 참고 링크

- [Frigate 공식 문서](https://docs.frigate.video)
- [Hailo Developer Zone](https://hailo.ai/developer-zone/)
- [Hailo Model Zoo (GitHub)](https://github.com/hailo-ai/hailo_model_zoo)
- [Frigate Hailo 설정 가이드](https://docs.frigate.video/configuration/detectors#hailo)

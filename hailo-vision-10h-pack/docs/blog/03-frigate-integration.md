# Frigate NVR + Hailo로 스마트 홈 보안 카메라 구축하기

> Frigate NVR과 Hailo-8L을 연동해 실시간 AI 객체 탐지를 구현하고, Hailo-10H VLM 지원을 기다리며 준비하는 방법

---

## Frigate NVR이란?

Frigate는 오픈소스 NVR(Network Video Recorder)입니다. 일반 CCTV 녹화 소프트웨어와 달리 AI 객체 탐지를 내장하고 있으며, Home Assistant와의 연동을 통해 스마트 홈의 핵심 보안 허브로 활용됩니다.

### 주요 특징

- **실시간 AI 탐지**: YOLO 기반 CNN 모델로 사람, 차, 동물 등을 실시간 감지
- **이벤트 기반 녹화**: 탐지 이벤트가 발생할 때만 녹화해 저장 공간 절약
- **Home Assistant 연동**: MQTT 프로토콜로 알림 자동 발송
- **웹 UI**: 실시간 스트리밍과 이벤트 리뷰 지원
- **Docker 기반**: 설치와 업데이트가 간편

GitHub: https://github.com/blakeblackshear/frigate  
공식 문서: https://docs.frigate.video

---

## Hailo + Frigate 현재 지원 현황

HailoVision-10H Pack을 활용하기 전에 현재 지원 상태를 정확히 파악해야 합니다.

| 기능 | 현재 상태 | Frigate 버전 | 비고 |
|------|---------|------------|------|
| Hailo-8L CNN 객체 탐지 | **지원** | 0.14+ | YOLOv8 HEF 사용 |
| Hailo-10H CNN 객체 탐지 | **미지원** | - | Community PR #22916 진행 중 |
| Hailo-10H VLM 추론 | **미지원** | 0.19 예정 | 자연어 장면 이해 |

> **요약**: 현재 Frigate에서 Hailo-10H(AI HAT+ 2)를 사용할 수 없습니다. Hailo-8L(구형 AI HAT)만 지원됩니다. Hailo-10H 지원은 커뮤니티 PR과 Frigate 0.19 개발 일정에 달려 있습니다.

이 가이드는 **Hailo-8L 기반 CNN 탐지**를 중심으로 설명합니다. Hailo-10H VLM 지원이 추가되면 이 섹션을 업데이트할 예정입니다.

---

## 사전 준비

### 하드웨어

- Raspberry Pi 5 (4GB 이상, 8GB 권장)
- Hailo-8L (AI HAT, 구형) — 현재 Frigate 공식 지원 모델
- 또는 Hailo-10H (AI HAT+ 2) — CNN 탐지 PR 완료 후 사용 가능
- IP 카메라 (RTSP 스트림 지원)
- microSD 64GB 이상 또는 외부 저장 장치

### 소프트웨어

```bash
# Raspberry Pi에서 사전 설치
sudo apt update
sudo apt install -y docker.io docker-compose mosquitto mosquitto-clients

# MQTT 브로커 활성화 (Home Assistant 연동용)
sudo systemctl enable mosquitto
sudo systemctl start mosquitto

# hailo 그룹 확인
groups $USER  # hailo 포함 여부 확인
sudo usermod -aG hailo $USER
```

---

## Hailo-8L 탐지 YAML 설정 방법

### HEF 파일 준비

Frigate는 Hailo Model Zoo의 HEF 파일을 사용합니다. Hailo-8L 전용으로 컴파일된 파일을 사용해야 합니다.

```bash
# 모델 파일 저장 디렉토리 생성
sudo mkdir -p /hailo-models

# Hailo Model Zoo에서 YOLOv8 HEF 다운로드
# URL: https://github.com/hailo-ai/hailo_model_zoo
# hailo8l 전용 파일 선택

# 권장 파일
# yolov8s_hailo8l.hef  (~17MB) - 균형
# yolov8m_hailo8l.hef  (~35MB) - 높은 정확도
# yolov8n_hailo8l.hef  (~8MB)  - 저지연
```

> **주의**: `hailo8l` 전용 HEF 파일을 사용하세요. `hailo8` 또는 `hailo10h` HEF와 호환되지 않습니다.

### 기본 단일 카메라 설정

이 저장소의 `frigate-yaml/01-basic-detection.yaml`을 기반으로 합니다.

```yaml
# /home/pi/frigate/config.yaml

mqtt:
  enabled: true
  host: localhost
  port: 1883

detectors:
  hailo8l:
    type: hailo8l
    device: PCIe

model:
  path: /hailo-models/yolov8s_hailo8l.hef
  width: 640
  height: 640
  input_tensor: nhwc
  input_pixel_format: rgb

objects:
  track:
    - person
    - car
    - cat
    - dog
  filters:
    person:
      min_score: 0.5
      threshold: 0.7

cameras:
  front_door:
    ffmpeg:
      inputs:
        - path: rtsp://USER:PASS@192.168.1.100:554/stream1
          roles:
            - record
        - path: rtsp://USER:PASS@192.168.1.100:554/stream2
          roles:
            - detect
      hwaccel_args: preset-rpi-64-h264
    detect:
      enabled: true
      width: 1280
      height: 720
      fps: 5
    record:
      enabled: true
      retain:
        days: 3
        mode: motion
```

### Docker Compose로 Frigate 실행

```yaml
# /home/pi/frigate/docker-compose.yml
version: "3.9"
services:
  frigate:
    container_name: frigate
    privileged: true
    restart: unless-stopped
    image: ghcr.io/blakeblackshear/frigate:0.14.1
    devices:
      - /dev/hailo0:/dev/hailo0
    volumes:
      - /etc/localtime:/etc/localtime:ro
      - ./config.yaml:/config/config.yml
      - /hailo-models:/hailo-models:ro
      - /mnt/frigate:/media/frigate
    ports:
      - "5000:5000"
      - "8554:8554"
      - "8555:8555/tcp"
      - "8555:8555/udp"
    environment:
      FRIGATE_RTSP_PASSWORD: "your_rtsp_password"
```

```bash
# Frigate 시작
cd /home/pi/frigate
docker-compose up -d

# 로그 확인
docker-compose logs -f frigate

# 웹 UI 접속
# http://raspberrypi.local:5000
```

---

## Home Assistant 연동

Frigate는 MQTT를 통해 탐지 이벤트를 Home Assistant로 전송합니다.

### 1. MQTT 연동 설정

```yaml
# Home Assistant configuration.yaml
mqtt:
  broker: 192.168.1.x  # Raspberry Pi IP
  port: 1883
```

### 2. Frigate 통합 설치

Home Assistant의 HACS(Home Assistant Community Store)에서 Frigate 통합을 설치합니다:

1. HACS → 통합 → `Frigate` 검색 및 설치
2. 설정 → 통합 → Frigate 추가
3. Frigate URL 입력: `http://192.168.1.x:5000`

### 3. 자동화 예시

```yaml
# automations.yaml
automation:
  - alias: "현관 사람 감지 알림"
    trigger:
      platform: mqtt
      topic: frigate/front_door/person
      payload: "1"
    action:
      service: notify.mobile_app_your_phone
      data:
        message: "현관에 사람이 감지되었습니다"
        data:
          image: "http://192.168.1.x:5000/api/events/latest/front_door/person/snapshot.jpg"
```

---

## Hailo-10H VLM 지원 예상 로드맵

현재 Hailo-10H VLM 지원은 두 가지 경로로 진행되고 있습니다.

### 경로 1: Community PR #22916

커뮤니티 기여자가 Hailo-10H CNN 탐지 지원을 추가하는 PR입니다.

- PR URL: https://github.com/blakeblackshear/frigate/pull/22916
- 상태: 진행 중 (2025년 5월 기준)
- 범위: CNN 기반 객체 탐지 (VLM 미포함)

### 경로 2: Frigate 0.19 공식 지원

Frigate 공식 개발팀이 0.19 버전에서 Hailo-10H VLM 지원을 예정하고 있습니다.

- 예상 기능:
  - 자연어 기반 장면 설명 생성
  - LLM 연동 이벤트 설명 ("빨간 옷을 입은 사람이 현관에서 30초간 서 있었습니다")
  - 커스텀 프롬프트 설정 지원

### VLM 지원 후 예상 설정

Frigate 0.19 이후 예상 설정 형태:

```yaml
# 미래 예상 설정 (현재 미지원)
semantic_search:
  enabled: true
  model:
    path: /hailo-models/qwen2.5-vl-3b-a8w4.hef
    type: hailo10h-vlm

cameras:
  front_door:
    # ... 기존 설정 ...
    description:
      enabled: true
      prompt: "이미지에서 보이는 것을 한 문장으로 설명하세요."
      language: ko
```

이 설정이 실제로 지원되는 시점에 이 가이드를 업데이트하겠습니다.

---

## 현재 권장 전략

Hailo-10H VLM이 Frigate에서 공식 지원될 때까지의 중간 전략입니다.

### 1단계: Hailo-8L CNN 탐지 구축 (현재 가능)

이 가이드의 YAML 예제로 Hailo-8L 기반 탐지 시스템을 구축합니다.

### 2단계: HailoVision-10H Pack으로 VLM 준비

VLM은 Frigate와 별도로, 커스텀 Python 스크립트로 활용합니다:

```python
# frigate MQTT 이벤트 → Hailo-10H VLM → 설명 생성 → Home Assistant 알림
import paho.mqtt.client as mqtt
from hailo_platform import HEF, VDevice, InferVStreams

def on_frigate_event(client, userdata, msg):
    # Frigate 이벤트에서 스냅샷 URL 추출
    snapshot_url = extract_snapshot_url(msg.payload)
    image = download_image(snapshot_url)
    
    # Hailo-10H VLM 추론
    description = run_vlm_inference(image, model="qwen2.5-vl-3b")
    
    # Home Assistant로 설명 전송
    client.publish("homeassistant/sensor/camera_description/state", description)
```

### 3단계: Frigate 0.19 출시 시 마이그레이션

Frigate 0.19에서 VLM이 공식 지원되면, 커스텀 스크립트를 Frigate 네이티브 설정으로 교체합니다.

---

## 참고 링크

- [Frigate 공식 문서](https://docs.frigate.video)
- [Frigate Hailo 탐지기 설정 가이드](https://docs.frigate.video/configuration/detectors#hailo)
- [Hailo Developer Zone](https://hailo.ai/developer-zone/)
- [Hailo Model Zoo (GitHub)](https://github.com/hailo-ai/hailo_model_zoo)
- [Frigate Hailo-10H Community PR #22916](https://github.com/blakeblackshear/frigate/pull/22916)
- [Home Assistant Frigate 통합](https://github.com/blakeblackshear/frigate-hass-integration)

---

*이전 글: [Hailo-10H에서 VLM 5종 비교 벤치마크](02-benchmark-analysis.md)*

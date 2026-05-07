# 두 프로젝트 심층 비교: hailo-vlm-handover vs frigate-nvr-handoff

> 작성일: 2026-05-04  
> 분석 대상: `/home/siusiu/hailo-vlm-handover` (HailoVision-10H Pack)  
> 비교 대상: `/home/siusiu/frigate-nvr-handoff` (FrigateMind)

---

## 한 줄 요약부터 시작하기

두 프로젝트의 관계를 가장 쉽게 설명하면 다음과 같습니다:

```
hailo-vlm-handover  →  "Hailo-10H에서 AI 모델을 어떻게 실행하는가"를 연구·구현한 기술 번들
frigate-nvr-handoff →  그 기술을 카메라 보안 시스템에 붙여서 완제품으로 파는 상업 프로젝트
```

자동차 산업으로 비유하면:
- `hailo-vlm-handover` = **엔진 개발팀** (핵심 기술을 만들고 성능을 측정한다)
- `frigate-nvr-handoff` = **완성차 개발팀** (그 엔진을 차 안에 탑재해 소비자에게 판다)

---

## 1. 프로젝트 정체성

### hailo-vlm-handover: HailoVision-10H Pack

```
목표:
  Raspberry Pi 5 + Hailo-10H에서 VLM/LLM을 실행하기 위한
  모델 변환 스크립트 + 벤치마크 도구 + 통합 예시를 오픈소스로 공개

대상 사용자:
  - 엣지 AI 개발자
  - Hailo NPU에 모델을 포팅하고 싶은 연구자
  - 경쟁사(옵트에이아이, 모빌린트, DEEPX) 채용 담당자 (포트폴리오)

성격: 기술 자산 (오픈소스 공개)
라이선스: MIT
```

### frigate-nvr-handoff: FrigateMind

```
목표:
  "학습 없이 한국어로 보안 카메라를 설명하는 AI 관제 박스"를
  SD 카드 이미지 + 하드웨어 완제품으로 판매

대상 사용자:
  - 프라이버시 중시하는 홈랩 사용자 (클라우드 없이 완전 로컬)
  - 소규모 소매점·사무실 보안 담당자
  - Home Assistant / Frigate NVR 커뮤니티 (400만+ 사용자)

성격: 상업 제품 (폐쇄 소스, EULA)
라이선스: Proprietary
```

---

## 2. 두 프로젝트의 관계 (의존성 다이어그램)

```
┌─────────────────────────────────────────────────────────────────┐
│                    frigate-nvr-handoff                          │
│                                                                 │
│  카메라 → Frigate NVR → 검출 → VLM 설명 → 이상탐지 → 알림     │
│               ↓                   ↓                            │
│         [D-FINE-S HEF]    [hailo-vlm-proxy]                   │
│                               ↓                                │
│                        [Hailo GenAI Server]                    │
│                               ↓                                │
│                        [Qwen2-VL 2B HEF]  ← 이 HEF 파일을     │
└───────────────────────────────────────────────────────────────┘
                                                    │ 만드는 방법을
                                                    ↓ 연구한 곳
┌─────────────────────────────────────────────────────────────────┐
│                    hailo-vlm-handover                           │
│                                                                 │
│  PyTorch → ONNX → HEF 변환 파이프라인                          │
│  5축 벤치마크 (속도/메모리/전력/정확도/지연)                    │
│  Frigate YAML 예시                                              │
└─────────────────────────────────────────────────────────────────┘
```

**핵심 포인트**: `hailo-vlm-handover`에서 연구한 HEF 변환 기술·Frigate 통합 방법이  
`frigate-nvr-handoff`의 `06-handoff-research/` 기술 R&D 문서에 직접 녹아 있습니다.

---

## 3. 완성도 비교 (현재 상태)

이것이 두 프로젝트의 가장 큰 차이점입니다.

### hailo-vlm-handover: 코드가 완성됨

```
현재 상태: ✅ 배포 준비 완료

테스트: 170개 pytest 전부 통과 (0 실패)
구현된 기능:
  ✅ 모델 변환 스크립트 5종 (Qwen2.5-VL-3B, Llama-3.2, Moondream3, Kanana 2B, Exaone 2.4B)
  ✅ 5축 벤치마크 프레임워크 (처리량/메모리/전력/정확도/첫토큰지연)
  ✅ 7종 차트 생성 (matplotlib, 한글 자동 지원)
  ✅ 플랫폼 비교 (Hailo-10H vs Jetson vs RPi5 CPU)
  ✅ Frigate YAML 예시 3종
  ✅ 설치 가이드 396줄 (7섹션 + 문제해결)
  ✅ 블로그 초안 3편 (665줄)

지금 당장 GitHub에 올리고 Gumroad에서 $24.99에 팔 수 있는 상태
```

### frigate-nvr-handoff: 설계도가 완성됨

```
현재 상태: 🟡 명세 확정, 코드 구현 시작 직전

테스트: tests/ 디렉토리가 비어있음 (pytest 마커만 정의됨)
완성된 것:
  ✅ 제품 명세서 (BOM, Tier 가격, 3개월 로드맵, 리스크 5건)
  ✅ 시장 조사 (18건 1차 출처 데이터, 블루오션 점수 4.2/10)
  ✅ 기술 R&D (15건 상세 연구 문서)
  ✅ 아키텍처 설계 (4개 독립 패키지 정의)
  ✅ Docker 통합 환경 (frigate-h10 Dockerfile + docker-compose)

아직 없는 것:
  ❌ setup-wizard 코드 (Flask 앱)
  ❌ hailo-vlm-proxy 코드 (FastAPI 앱)
  ❌ anyanomaly-engine 코드 (MQTT 리스너)
  ❌ keep-warm-worker 코드 (systemd timer)
  ❌ SD 카드 이미지 빌드 스크립트
  ❌ 테스트

외주 개발자에게 줄 수 있는 수준의 상세 기획서는 있지만,
실제 파이썬 코드는 아직 거의 없음
```

---

## 4. 기술 스택 상세 비교

### 4-1. 하드웨어 (동일)

두 프로젝트 모두 동일한 하드웨어를 사용합니다:

| 부품 | 사양 | 가격 |
|------|------|------|
| CPU | Raspberry Pi 5 8GB | $80 |
| AI 가속기 | Hailo-10H AI HAT+ 2 (40 TOPS INT4) | $70~$130 |
| 저장소 | NVMe SSD 256GB | $30~$64 |

### 4-2. AI 모델 (차이 있음)

| | hailo-vlm-handover | frigate-nvr-handoff |
|--|---------------------|----------------------|
| **VLM 모델** | 5종 (다양) | Qwen2-VL 2B 단일 (Hailo 공식) |
| **검출 모델** | 없음 (VLM만) | D-FINE-S HEF (Apache 2.0) |
| **한국어** | Kanana 2B, Exaone 2.4B HEF 포팅 | 한국어 프롬프트 자동 주입 |
| **양자화** | int8 / w4a16 / a8w4 3종 선택 | Hailo 공식 Qwen2-VL 2B 그대로 사용 |

### 4-3. 소프트웨어 아키텍처 (완전히 다름)

```
hailo-vlm-handover 아키텍처 (저수준):
─────────────────────────────────────
  PyTorch/HuggingFace 모델
       ↓ optimum-cli (ONNX 변환)
  ONNX 파일 (복수 지원)
       ↓ Hailo DFC (hailo_platform SDK)
  HEF 파일 (Hailo 전용 바이너리)
       ↓ benchmark/run_benchmark.py (CLI)
  5축 성능 데이터 → CSV / 차트 / 텍스트 리포트

특징:
  - Hailo DFC API를 직접 호출 (저수준 제어)
  - 라이브러리 최소화 (선택적 임포트)
  - 하드웨어 없어도 동작 (ImportError 폴백)


frigate-nvr-handoff 아키텍처 (고수준):
───────────────────────────────────────
  IP 카메라 (RTSP, ONVIF)
       ↓
  ┌──────────────────────────────────┐
  │ Docker Compose 통합 환경         │
  │  ├─ Frigate 0.17.0             │   ← 영상 수신 + 객체 검출
  │  │   (Hailo-10H monkey-patch)  │
  │  ├─ Home Assistant             │   ← 자동화 + 웹UI + 알림
  │  ├─ Mosquitto MQTT             │   ← 이벤트 버스
  │  └─ mediamtx                   │   ← RTSP 재스트리밍
  └──────────────────────────────────┘
       ↓ (별도 Python 서비스)
  hailo-vlm-proxy (FastAPI)          ← OpenAI 호환 API
       ↓
  Hailo GenAI Server                 ← Qwen2-VL 2B 추론
       ↑
  anyanomaly-engine (MQTT 리스너)    ← 이상행동 탐지 10종
  keep-warm-worker (systemd)         ← 콜드스타트 방지

특징:
  - Docker + systemd로 서비스 격리
  - MQTT 이벤트 버스로 느슨한 결합
  - OpenAI 호환 API로 외부 앱 연동 가능
```

---

## 5. 개발 방식 비교

### hailo-vlm-handover: TDD로 완성된 코드베이스

```python
# 실제 구현 패턴 예시
def measure_tps(hef_path: str, prompt: str = "") -> float:
    """HEF 모델의 토큰/초 처리량을 측정한다."""
    try:
        from hailo_platform import HEF, VDevice
        # 실제 Hailo 추론 코드
        ...
        return tokens_per_second
    except ImportError:
        warnings.warn("hailo_platform 미설치 — 실제 측정 불가")
        return -1.0  # 센티넬 값: "미측정"을 명확히 표시
```

특징:
- **테스트 먼저 작성** (TDD) → 170개 테스트로 검증
- **ImportError 폴백**: 하드웨어 없는 개발 환경에서도 전체 파이프라인 실행 가능
- **센티넬 값 패턴**: -1.0이 차트에서 자동으로 필터됨 ("N/A" 표시)
- **600줄 제한**: 파일이 길어지면 분리

### frigate-nvr-handoff: 상세 명세 기반 개발 예정

```
패키지 구조 (uv 모노레포):
packages/
  ├── setup-wizard/          ← WiFi + 카메라 + MQTT 자동 설정 (Flask)
  ├── hailo-vlm-proxy/       ← OpenAI 호환 API → Hailo GenAI 프록시 (FastAPI)
  ├── anyanomaly-engine/     ← 이상행동 탐지 MQTT 리스너
  └── keep-warm-worker/      ← Hailo-10H 콜드스타트 회피 (30초 더미 추론)
```

특징:
- **4개 독립 패키지** 각자 책임 분리 (Single Responsibility)
- **uv 모노레포**: 하나의 저장소에서 4개 패키지를 함께 관리
- **리스크 관리**: 5건 명시 (Frigate community fork 의존, HailoRT 라이선스 등)
- **현재는 명세와 Docker 설정만 존재** — 코드는 Month 1 W1부터 시작

---

## 6. 문서화 수준 비교

### hailo-vlm-handover: 기술 문서 중심

| 문서 | 내용 | 분량 |
|------|------|------|
| README.md | 설치법 + 빠른 시작 | 177줄 |
| docs/INSTALL.md | 7섹션 설치 가이드 + 문제해결 | 396줄 |
| docs/blog/01-*.md | Hailo VLM 에지 실행 개론 | 141줄 |
| docs/blog/02-*.md | 5축 벤치마크 분석 + Jetson 비교 | 202줄 |
| docs/blog/03-*.md | Frigate NVR + Hailo 통합 | 322줄 |
| models/*/README.md | 5종 모델 메타정보 | 5파일 |

**특징**: 개발자가 직접 사용하는 실용 문서

### frigate-nvr-handoff: 사업 기획서 수준

| 문서 | 내용 | 분량 |
|------|------|------|
| 01-spec/*.md | 제품 명세 (BOM, Tier, 로드맵, 리스크) | ~150p 분량 |
| 02-market-research/*.md | 시장 조사 + 수익 전략 | 20p |
| 04-context/*.md | 시장 분석 + 방법론 | 10p |
| 05-memories/*.md | 18건 1차 출처 리서치 메모리 | 18파일 |
| 06-handoff-research/*.md | 기술 R&D (Frigate, Hailo, 카메라) | 15건 |
| legal/*.md | HailoRT 재배포 라이선스 검토 | 1파일 |

**특징**: 외주 개발자 또는 투자자에게 줄 수 있는 전자책 수준의 기획서

---

## 7. 비즈니스 전략 비교

### 경쟁 환경

```
hailo-vlm-handover:
  - Hailo Model Zoo: VLM 1종(Qwen2.5-VL-3B)만 공식 제공
  - 서드파티 HEF 번들: 전 세계 0건 (Gumroad/Etsy/Tindie 검색)
  - 차별점: 한국어 모델(Kanana, Exaone) Hailo HEF 포팅 → 세계 최초

frigate-nvr-handoff:
  - 경쟁 완제품: 0건 (Seeed R2130은 VLM 미탑재)
  - 블루오션 점수: 4.2/10 (수요 84점, 공급 20점)
  - 차별점: "학습 없이 한국어로 설명하는 로컬 AI 보안 카메라"
```

### 수익 모델

```
hailo-vlm-handover (소규모, 포트폴리오 부산물):
  판매: Gumroad $24.99~$39.99
  예상: 소량 판매 (메인 목표는 이직 포트폴리오)

frigate-nvr-handoff (본격 수익 창출):
  Phase 1 (Month 1~2): SD 카드 이미지
    - Lite: $29.99 (기본 기능)
    - Pro: $49.99 (AnyAnomaly + keep-warm)

  Phase 2 (Month 3~6): 하드웨어 완제품
    - Lite 세트: $329 (RPi5 + Hailo-10H + SD + 방열판)
    - Pro Beta: $399 (+ NVMe SSD)

  예상 수익 (35% 실현율 기준):
    - Month 3: $540/월
    - Month 12: $2,010/월
```

### 이직 포트폴리오 타겟

```
hailo-vlm-handover (NPU 포팅 기술 증명):
  🥇 옵트에이아이 — Hailo DFC + GPTQ/AWQ 비교 → LG Exaone 포팅 로드맵
  🥇 모빌린트    — Hailo DFC 커널 최적화 → MLIR/LLVM 확장
  🥈 DEEPX       — C++ HailoRT wrapper + 오픈소스 기여
  🥈 한화비전    — Hailo-10H 한국어 VLM 실측

frigate-nvr-handoff (VLM 관제 시스템 증명):
  🥇 한화비전    — VLM 기반 AI 관제 (+20~30% 프리미엄)
  🥇 이노뎁      — VURIX Edge Device SDK Hailo 포팅
  🥇 인텔리빅스  — Zero-shot 이상행동 탐지 (AnyAnomaly)
  🥈 라온피플    — Frigate + Hailo 통합 사례
  🥈 아이디스    — 엣지 AI 보안 카메라 플랫폼
```

---

## 8. 리스크 비교

### hailo-vlm-handover의 리스크

| 리스크 | 내용 | 대응 |
|--------|------|------|
| Hailo DFC 라이선스 | 상업 배포 라이선스 미확인 | HEF 파일 자체(MIT 모델) 배포 |
| 정확도 미구현 | measure_accuracy()가 -1.0 반환 | README에 "measurement-pending" 명시 |
| Frigate Hailo-10H 미지원 | Hailo-8L CNN만 지원 (0.19 예정) | frigate-yaml/ README에 상태 명시 |

### frigate-nvr-handoff의 리스크

| 리스크 | 내용 | 대응 전략 |
|--------|------|---------|
| Community fork 의존 | Frigate 0.18 Hailo-10H 미공식 지원 | mikehailodev/frigate-hass-addons-h10 monkey-patch |
| HailoRT 재배포 | Proprietary EULA, 재배포 제한 | 법무 검토 완료 (01-spec에 포함) |
| Frigate 0.19 정식 지원 | 공식 지원 도래 시 차별점 희석 | Phase 2 HW 완제품으로 이동 |
| 콜드스타트 25~40초 | VLM 첫 추론 대기시간 | keep-warm-worker (+5W 전력 감수) |
| Qwen2-VL 7 tok/s | 응답 생성 느림 (한국어 100자 = ~14초) | 비동기 알림으로 UX 보정 |

---

## 9. 핵심 차이점 3가지 (요약)

### ① 코드 완성도

```
hailo-vlm-handover:  ████████████████████ 100% 완성 (170 tests passing)
frigate-nvr-handoff: ████░░░░░░░░░░░░░░░░  20% 완성 (명세+Docker만)
```

`hailo-vlm-handover`는 지금 당장 배포 가능합니다.  
`frigate-nvr-handoff`는 설계도는 완벽하지만 집 짓기는 아직 시작 전입니다.

### ② 기술 깊이 vs 제품 너비

```
hailo-vlm-handover:
  하나의 기술에 깊이
  └── 모델 변환 파이프라인
        ├── 양자화 3종 (int8, w4a16, a8w4)
        ├── 다중 ONNX 파일 처리
        ├── 5축 벤치마크
        └── 한국어 모델 세계 최초 HEF 포팅

frigate-nvr-handoff:
  넓은 스택을 한 번에
  ├── 카메라 통합 (ONVIF, RTSP)
  ├── 객체 검출 (D-FINE-S HEF)
  ├── VLM 설명 (Qwen2-VL 2B)
  ├── 이상행동 탐지 (AnyAnomaly 10종)
  ├── 자동화 (Home Assistant)
  └── 알림 (MQTT → HA → 모바일)
```

### ③ 개발자용 vs 최종 사용자용

```
hailo-vlm-handover 사용 시나리오:
  1. 터미널을 연다
  2. python scripts/convert_qwen25_vl_3b.py --quant int8 를 실행한다
  3. python -m benchmark.run_benchmark --model qwen25_vl_3b --all 을 실행한다
  4. CSV 리포트와 차트를 확인한다

frigate-nvr-handoff 사용 시나리오:
  1. SD 카드를 RPi5에 꽂는다
  2. 전원을 연결한다
  3. 브라우저에서 http://frigatemind.local 에 접속한다
  4. setup-wizard가 안내하는 대로 WiFi → 카메라 → 완료 버튼을 누른다
  5. 5분 뒤 "현관에 택배 기사가 도착했습니다" 알림을 받는다
```

---

## 10. 전체 비교표

| 항목 | hailo-vlm-handover | frigate-nvr-handoff |
|------|:-------------------:|:--------------------:|
| **별명** | HailoVision-10H Pack | FrigateMind |
| **성격** | 기술 번들 (오픈소스) | 상업 제품 (폐쇄 소스) |
| **완성도** | ✅ 배포 준비 완료 | 🟡 명세 완성, 코드 시작 전 |
| **테스트** | 170개 (0 실패) | 0개 (디렉토리만 있음) |
| **라이선스** | MIT | Proprietary EULA |
| **하드웨어** | RPi5 + Hailo-10H | RPi5 8GB + Hailo-10H (동일) |
| **AI 모델** | 5종 VLM/LLM | Qwen2-VL 2B + D-FINE-S |
| **이상탐지** | ❌ 없음 | ✅ AnyAnomaly (연세대, 10종) |
| **UX** | CLI (터미널) | 웹 GUI (브라우저 setup-wizard) |
| **문서화** | 기술 문서 (개발자용) | 사업 기획서 (전자책 수준) |
| **판매 채널** | Gumroad (번들) | Gumroad → Tindie (하드웨어) |
| **가격** | $24.99~$39.99 | $29~$49 (SD) / $329~$399 (HW) |
| **경쟁 제품** | 서드파티 0건 | 완제품 0건 (블루오션 4.2/10) |
| **세계 최초** | 한국어 모델 HEF 포팅 | Frigate + Hailo-10H VLM 완제품 |
| **이직 타겟** | 옵트AI, 모빌린트, DEEPX | 한화비전, 이노뎁, 인텔리빅스 |

---

## 결론

### 두 프로젝트가 함께 만드는 포트폴리오

```
┌─────────────────────────────────────────────────────────────────┐
│                    이직 포트폴리오 전략                          │
│                                                                 │
│  "NPU 모델 포팅 기술"        "AI 관제 완제품 개발"             │
│         ↑                             ↑                        │
│  hailo-vlm-handover     frigate-nvr-handoff                    │
│  (이미 완성)                  (개발 예정)                       │
│                                                                 │
│  타겟: 엣지 AI 스타트업         타겟: 보안/영상 기업            │
│  (옵트AI, 모빌린트, DEEPX)      (한화비전, 이노뎁, 인텔리빅스)  │
└─────────────────────────────────────────────────────────────────┘
```

두 프로젝트는 **서로 다른 이직 타겟**을 커버하면서 **기술 스택 공유** (RPi5, Hailo-10H, HEF, Qwen2-VL)를 통해 시너지를 냅니다.

- `hailo-vlm-handover` 완성 → **NPU 포팅 기술 증명** (즉시 공개 가능)
- `frigate-nvr-handoff` 완성 → **엔드투엔드 AI 시스템 개발 역량 증명** (3개월 후)

두 프로젝트를 함께 제시하면 "Hailo NPU를 저수준부터 완제품까지 전부 다룰 수 있는 엔지니어"라는 포지셔닝이 가능합니다.

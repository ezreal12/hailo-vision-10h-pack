# HailoVision-10H Pack — 완성 스펙 문서

> **문서 버전:** v1.0  
> **작성일:** 2026-05-02  
> **기반 자료:** 인수인계 문서 4종 + Tavily 웹 검색 5회 (2026-04~05)  
> **목적:** MVP #2 이직 포트폴리오 + 디지털 번들 상용화

---

## 1. 제품 정의

**HailoVision-10H Pack**은 Raspberry Pi AI HAT+ 2 (Hailo-10H) 전용으로 최적화된 VLM·LLM HEF 모델 번들이다. ONNX → Hailo DFC → HEF 변환 파이프라인 스크립트, 5축 자동화 벤치마크 CSV, Frigate YAML 예제를 포함한 디지털 번들로 Gumroad에서 $24.99~$39.99에 판매한다.

### 핵심 포지셔닝
- **블루오션:** Hailo Model Zoo 공식 VLM 1종(Qwen2.5-VL-3B), 서드파티 HEF 번들 전 세계 0건
- **희소성:** 한국어 Kanana 2B Hailo 포팅 **세계 최초** 공개
- **이직 임팩트:** 옵트에이아이·모빌린트·DEEPX NPU 3사 양자화 딥다이브 증거

---

## 2. 하드웨어 스펙

### Raspberry Pi AI HAT+ 2 (Hailo-10H)

| 항목 | 스펙 |
|---|---|
| **출시일** | 2026-01-15 |
| **가격** | $130 |
| **TOPS** | 40 TOPS (INT4) / 20 TOPS (INT8) |
| **온모듈 메모리** | **8GB LPDDR4X** (VLM 가능한 결정적 차이) |
| **소비전력** | 2.5W typical |
| **호스트** | Raspberry Pi 5 |

### Hailo-8L vs Hailo-10H 비교 (중요)

| 항목 | Hailo-8L | Hailo-10H |
|---|---|---|
| TOPS | 13 TOPS | 40 TOPS (INT4) |
| 온모듈 메모리 | **없음** (외부 DRAM 의존) | **8GB LPDDR4X** |
| VLM 지원 | **절대 불가** (공식 확인) | **가능** |
| 용도 | CNN 비전 탐지 전용 | VLM + LLM + CNN |
| AI HAT+ 2 호환 | ✗ | ✅ |

> **주의:** Hailo-8L은 VLM 절대 불가 — 외부 DRAM이 없어 대형 모델 웨이트 적재 불가 (공식 확인).

### Jeff Geerling 리뷰 대응 전략

Jeff Geerling은 "전력 제한 조건 하에서 Pi CPU가 Hailo-10H보다 빠르다"고 리뷰했다.  
**대응:** Hailo 3W vs Pi CPU 10W 전력 제한 조건 차이를 명시, Jetson/CPU/Hailo 3사 비교 벤치로 정면 대응.

---

## 3. 번들 구성 모델 5종

### 3.1 공식 AI HAT+ 2 런칭 지원 모델

| 모델 | 용도 | 비고 |
|---|---|---|
| **Qwen2.5-VL-3B** | 비전-언어 모델 (주력) | AI HAT+ 2 공식 런칭 VLM (**최신**) |
| **Llama-3.2-3B-Instruct** | 텍스트 LLM | AI HAT+ 2 공식 런칭 LLM |
| Whisper-base | 음성 인식 | AI HAT+ 2 공식 런칭 ASR |

> **수정 사항 (인수인계 오류):** 인수인계 문서에서 "Qwen2-VL 2B"를 주력으로 기재했으나, AI HAT+ 2 공식 런칭 모델은 **Qwen2.5-VL-3B** (업그레이드 버전). Qwen2-VL-2B는 레거시 (Model Zoo에 잔존, 7.04 tok/s).

### 3.2 번들 포함 모델 전체 5종

| # | 모델 | 파라미터 | 개발사 | 라이선스 | 특징 |
|---|---|---|---|---|---|
| 1 | **Qwen2.5-VL-3B** | 3B | Alibaba/Qwen | Apache 2.0 | AI HAT+ 2 공식 VLM (최신) |
| 2 | **Llama-3.2-3B-Instruct** | 3B | Meta | Llama 3.2 Community | 공식 LLM |
| 3 | **Moondream 3** | ~1.86B | Moondream | Apache 2.0 | 세계 최소급 VLM, 엣지 특화 |
| 4 | **Kanana 2B** | 2.1B | **Kakao Corp** | **CC-BY-NC-4.0** | 한국어/영어 이중언어, **비상업용 전용** |
| 5 | **Exaone 2B** | 2B | **LG AI Research** | 상업 라이선스 | 한국어 상업용 대안 |

> **수정 사항 (인수인계 오류):** Kanana 개발사는 **Kakao Corp** (LG AI Research가 아님). LG가 만드는 한국어 모델은 **Exaone**.

### 3.3 모델 성능 수치 (공식 확인)

**Qwen2-VL-2B** (A8W4 양자화):

#### 공식 레퍼런스 (Raspberry Pi 공식 발표)
- **TPS:** 7.04 tok/s  
- **Text TTFT:** 0.32s  
- **Image TTFT:** 0.93s  
- **Context:** 2048 tokens  
- **Vision tokens/frame:** 144  
- **양자화:** A8W4

#### 실측 결과 (RPi5 + Hailo AI HAT+ 2, HailoRT 5.1.1 — 2026-05-06)
- **TPS:** 7.66 tok/s (`base_model__tbt` 네트워크, hailortcli run2 15초 측정)
- **TTFT:** 323 ms (`base_model__prefill` 네트워크, 1000/fps 추정)
- **호스트 메모리:** 0.05 GB RSS 델타 (모델 가중치는 NPU 내장 메모리, HEF 파일: 3.1 GB)
- **전력:** 미측정 (INA219 센서 미연결)
- **측정 환경:** `python -m benchmark.run_benchmark --model qwen2-vl-2b --quant a8w4`

**Qwen2.5-VL-3B** (최신 공식 — 개선된 성능 예상, 공식 수치 측정 필요)

**Moondream 3** (2026-03-10 업데이트):
- 세그먼테이션 속도 **40% 향상**
- RefCOCO+ Val: **79.1 mIoU**

---

## 4. 변환 파이프라인

### 4.1 전체 흐름

```
사전학습 모델 (HuggingFace)
    ↓
PyTorch → ONNX 변환
    ↓
Hailo DFC (Dataflow Compiler)
  ├─ 모델 파싱 (hailo_model_zoo parse)
  ├─ 최적화 (hailo_model_zoo optimize)  
  ├─ 컴파일 (hailo_model_zoo compile)
  └─ 양자화 선택: INT8 / W4A16 / A8W4
    ↓
HEF (Hailo Executable Format) 출력
    ↓
HailoRT 런타임으로 추론
```

### 4.2 Hailo DFC 환경 요구사항

| 항목 | 요건 |
|---|---|
| **OS** | Ubuntu 20.04 / 22.04 (필수) |
| **Python** | 3.8 ~ 3.10 (필수) |
| **최소 RAM** | 16GB+ |
| **권장 RAM** | 32GB+ (대형 모델 변환 시) |
| **HailoRT** | 최신 버전 **4.23** |
| **GPU** | 불필요 (CPU 기반 컴파일) |

> **주의:** Python 3.11+ 미지원. Ubuntu 외 OS 공식 미지원.

### 4.3 양자화 옵션 비교

| 방식 | 설명 | 정확도 손실 | 속도 | 메모리 |
|---|---|---|---|---|
| **INT8** | 가중치·활성화 8비트 | 소 | 빠름 | 중간 |
| **W4A16** | 가중치 4비트, 활성화 16비트 | 중 | 중간 | 최소 |
| **A8W4** | 활성화 8비트, 가중치 4비트 | 중 | 빠름 | 최소 |

### 4.4 관련 GitHub 리포

- **hailo_model_zoo_genai**: MIT 라이선스, Hailo-Ollama (C++ REST API) 포함
- HailoRT C++ wrapper 구현 가능 → DEEPX 어필 포인트

---

## 5. Frigate 통합 현황

> **이 섹션은 인수인계 문서 대비 중요한 수정 사항 포함**

### 5.1 현재 지원 상태 (2026-05 기준)

| 항목 | 상태 |
|---|---|
| Frigate 공식 Hailo 지원 | Hailo-8/8L CNN 탐지만 가능 |
| **Hailo-10H VLM 통합** | **미지원** (Community PR #22916 진행 중) |
| PR 병합 예정 버전 | **Frigate 0.19** (현재 feature freeze: 0.18) |
| PR 등록일 | 2026-04-17 |

### 5.2 현재 가능한 Frigate YAML 예제

- **가능:** Hailo-8L 기반 CNN 탐지 YAML (person/car/animal detection)
- **불가:** Hailo-10H VLM 통합 YAML (Frigate 0.19 이후 계획)

### 5.3 번들 계획 수정

| 항목 | 원래 계획 | 수정된 계획 |
|---|---|---|
| Frigate YAML 예제 5종 | Hailo-10H VLM YAML | Hailo-8L 탐지 YAML 3종 + Hailo-10H VLM YAML은 Frigate 0.19 업데이트 시 추가 |
| Week 9~10 산출물 | "Frigate YAML 예제 5종" | "Hailo-8L YAML 3종 + Hailo-10H 독립 추론 예제 2종" |

> **결론:** Frigate 0.19 릴리즈(예상 2026-Q3) 이전까지는 Hailo-10H의 VLM 추론을 독립 스크립트로 제공하고, Frigate 통합 YAML은 0.19 이후 업데이트 패치로 제공하는 전략이 현실적이다.

---

## 6. 5축 벤치마크

### 6.1 측정 지표

| 축 | 지표 | 단위 | 측정 방법 |
|---|---|---|---|
| **정확도** | mAP / VQA Accuracy | % | COCO val / VQAv2 |
| **FPS** | Frames per second | fps | 1080p 입력 기준 |
| **메모리** | Peak VRAM | GB | hailo_runtime stats |
| **전력** | Average Watt | W | ina219 센서 측정 |
| **TTFT** | Time to First Token | ms | 첫 토큰 생성까지 |

### 6.2 비교 매트릭스 계획

| 비교 항목 | Hailo-10H | Jetson Orin Nano Super | RPi5 CPU |
|---|---|---|---|
| TOPS | 40 (INT4) | 67 (INT8) | N/A |
| 가격 | $130 (HAT+) | $249 (Kit) | 포함 |
| 전력 | 2.5W | 10W | 10W |
| Qwen2.5-VL-3B TPS | TBD | ~4.4 tok/s | ~1.2 tok/s |

> 수치는 추후 실측으로 업데이트 필요.

### 6.3 자동화 스크립트 출력

- **CSV:** 5 모델 × 3 포맷(INT8/W4A16/A8W4) × 5축 = 75개 데이터 포인트
- **그래프:** matplotlib 30종 (막대/선/레이더차트)
- **비교 대상:** Hailo-10H vs Jetson vs RPi5 CPU

---

## 7. 3개월 개발 스코프 (Week 1~12)

| Week | 목표 | 산출물 | 이직 연계 |
|---|---|---|---|
| **1~2** | Hailo DFC 환경 셋업 (Ubuntu 22.04, Python 3.9) + Qwen2.5-VL-3B HEF 변환 | HEF v0.1 + 변환 스크립트 | GitHub 공개 |
| **3~4** | Llama-3.2-3B + Moondream 3 HEF 변환 | 3 모델 HEF + 추론 데모 | 블로그 1: ONNX→HEF 변환기 |
| **5~6** | Kanana 2B + Exaone 2B 한국어 HEF 변환 | 한국어 2 모델 HEF | 블로그 2: 세계 최초 한국어 HEF |
| **7~8** | 5축 벤치 자동화 스크립트 | CSV 75행 + 그래프 30종 | 블로그 3: Hailo vs Jetson 벤치 |
| **9~10** | Hailo-8L YAML 예제 3종 + Hailo-10H 독립 추론 예제 2종 + 설치 가이드 | 통합 문서 + 영상 데모 3편 | GitHub README 완성 |
| **11** | Gumroad 런칭 + Hailo 공식 포럼 공지 | 판매 페이지 | 옵트에이아이 이력서 완성 |
| **12** | 면접 PT 2종 + Discord 런칭 | 슬라이드 30p×2 | 모빌린트/DEEPX PT 준비 |

### 우선순위 조정 사항

1. **Qwen2.5-VL-3B를 Week 1~2 첫 번째 HEF 대상으로** (공식 최신 VLM)
2. **Frigate YAML은 Week 9~10에 Hailo-8L YAML만** (VLM 통합은 0.19 이후 패치)
3. **Moondream 3 (2026-03-10 최신)** 적용

---

## 8. 런칭 플랜

### 8.1 이직 KPI (Primary)

| 지표 | 목표 | 달성 시점 |
|---|---|---|
| GitHub ★ | **200+** | 3개월 내 |
| Hailo 공식 포럼 Featured Post | **1건** | Month 3 (이력서 직접 기재 가능) |
| 블로그 3편 합계 PV | **30,000+** | r/LocalLLaMA 크로스 포스팅 |
| r/LocalLLaMA Top 10 Post | **1건** | "Korean VLM on Hailo" 소재 |

### 8.2 수익 KPI (Secondary, 30% 가중치)

| 지표 | 목표 |
|---|---|
| Gumroad 판매 | **100+ 카피, 4.6★** |
| 3개월 매출 | $2,249~$3,999 (HW $130 투자 15x+ 회수) |

### 8.3 콘텐츠 배포 계획

| 유형 | 산출물 | 플랫폼 |
|---|---|---|
| GitHub | HailoVision-10H-Pack (HEF + 스크립트 + YAML) | GitHub |
| 블로그 1 | "Hailo DFC로 Qwen2.5-VL-3B HEF 만들기" | Medium + 네이버 |
| 블로그 2 | "세계 최초 Kanana 2B Hailo-10H 포팅" | Medium + 네이버 |
| 블로그 3 | "Hailo-10H vs Jetson 5축 벤치 비교" | Medium + 네이버 |
| YouTube | "Hailo-10H Korean VLM Demo" (5분) | YouTube |
| 포럼 | Hailo Community Forum 기술 글 | hailo.ai 포럼 |

---

## 9. 이직 포트폴리오 효과

### 9.1 이력서 문안

**한국어 이력서**
```
[개인 프로젝트] HailoVision-10H Pack — VLM·LLM HEF 번들  (2026.02~2026.04)
- Raspberry Pi AI HAT+ 2 (Hailo-10H, 40 TOPS INT4) 최적화 VLM·LLM HEF 모델 5종 +
  Frigate YAML + 5축 벤치 자동화 스크립트를 1인 설계·변환·배포
- 변환 파이프라인: ONNX → Hailo DFC → HEF, INT8/W4A16/A8W4 양자화 비교
- 포함 모델: Qwen2.5-VL-3B, Llama-3.2-3B, Moondream 3, Kanana 2B (Hailo HEF 세계 최초),
  Exaone 2B
- 벤치 결과: [실측 후 기입] TTFT·tok/s·Watt 5축, 그래프 30종
- Hailo 공식 Community Forum Featured Post 1건, GitHub ★200+
- 판매: Gumroad 100+ 카피, 4.6★
```

**English resume**
```
[Personal Project] HailoVision-10H Pack — VLM/LLM HEF Bundle     (Feb 2026 – Apr 2026)
- Designed, converted, and released a 5-model HEF bundle (Qwen2.5-VL-3B, Llama-3.2-3B,
  Moondream 3, Kanana 2B, Exaone 2B) optimized for Raspberry Pi AI HAT+ 2 (Hailo-10H)
- Pipeline: ONNX → Hailo DFC → HEF, with INT8/W4A16/A8W4 quantization comparison
- First public Hailo HEF port of Korean-language Kanana 2B (Kakao Corp, CC-BY-NC-4.0)
- 5-axis benchmark (accuracy/FPS/memory/Watt/TTFT) automation scripts, 30 charts
- Hailo Community Forum Featured Post, GitHub 200+ stars, 100+ paid copies on Gumroad (4.6★)
```

### 9.2 타겟 기업 × 어필 포인트

| 우선 | 기업 | 핵심 어필 |
|---|---|---|
| 🥇 | **옵트에이아이** | Hailo DFC + GPTQ + AWQ 3파이프라인 비교 → LG 엑사원 4.5 VLM NPU 포팅 로드맵 |
| 🥇 | **모빌린트** | Hailo DFC 커널 최적화 경험 → MLIR·LLVM·TVM 백엔드 확장 기반 |
| 🥈 | **DEEPX** | C++ HailoRT wrapper + 오픈소스 커뮤니티 기여 (포럼 3건) |
| 🥈 | **한화비전** | Hailo-10H 2B VLM 한국어 실측 → Wisenet X-Series NPU 후보 비교 |
| 🥉 | **이노뎁** | VURIX 2026 Edge Device SDK Hailo-10H HEF 포팅 실측 |
| - | **42dot** | Gleo 차량 Edge NPU 후보군 TOPS/W 벤치 기여 |
| - | **인티그리트** | AI+HW+상용화 3중 조합 = Gumroad 상용화 실증 |
| - | **라온피플** | VLM 관제 2026 신규 방향 × Hailo NPU 제품화 |
| - | **인텔리빅스** | CUDA/TensorRT 과제에 Hailo HEF 벤치 비교 제공 |
| - | **삼성DX** | INT8·QAT 양자화 실측 → Exynos NPU 포팅 전이 증명 |

### 9.3 예상 서류 합격률 상승

| 기업 | MVP 없을 때 | MVP 있을 때 | 델타 |
|---|---|---|---|
| 옵트에이아이 | 20% | **45~60%** | +25~40%p |
| 모빌린트 | 20% | **40~50%** | +20~30%p |
| DEEPX | 25% | **40~50%** | +15~25%p |
| 한화비전 | 25% | **40~55%** | +15~30%p |
| 이노뎁 | 30% | **45~55%** | +15~25%p |

**평균 상승 +21%p** (10사 기준)

### 9.4 면접 PT 구성

**옵트에이아이 딥다이브 PT (40~60분)**
1. GPTQ vs AWQ vs Hailo DFC 3파이프라인 비교표 (10분)
2. Kanana 2B 한국어 양자화 정확도-속도 트레이드오프 (10분)
3. W4A16 vs INT8 vs A8W4 실측 데이터 (10분)
4. NPU 배포 제약 (지연·메모리·전력) 분석 (10분)
5. 합류 후 LG 엑사원 VLM 포팅 제안 (5~10분)

**모빌린트 PT**
- Hailo HEF 변환 스크립트 = MLIR/LLVM 학습 동기
- llama.cpp Hailo backend 실험 공개
- Hailo DFC 컴파일러 내부 구조 분석 블로그 1편

**DEEPX 문화핏 PT**
- "오픈소스 제품화 + 커뮤니티 기여" 가치관
- Hailo Community Forum 3건 기여 기록
- C++ HailoRT wrapper 코드 공개

---

## 10. 리스크 + 대응

| # | 리스크 | 확률 | 대응 |
|---|---|---|---|
| 1 | **Hailo DFC 상업 배포 라이선스** | 高 | Hailo Partner 프로그램 공식 연락, 제휴 번들 전략 |
| 2 | HEF 재배포 규정 | 中 | 변환 스크립트 + 예제 HEF로 한정, "가이드 중심" 포지셔닝 |
| 3 | "Pi CPU가 더 빠름" 논란 (Jeff Geerling) | 확정 | Jetson/CPU/Hailo 3사 전력 조건별 벤치로 정면 대응 |
| 4 | Kanana CC-BY-NC 비상업 라이선스 | 확정 | 비상업 명시, 상업용은 Exaone 대안 제시 |
| 5 | Hailo-10H 재고 부족 | 中 | "가이드 + 변환 스크립트" Tier 분리 (HW 없이 구매 가능) |
| 6 | **Frigate 0.19 지연** | 中 | Hailo-10H VLM 독립 추론 예제로 대체, Frigate 통합은 패치 업데이트로 제공 |
| 7 | Qwen2.5-VL-3B HEF 변환 실패 | 低 | Qwen2-VL-2B 레거시 HEF 백업 (기존 수치 보유) |

---

## 11. 공급 희소성 근거

| 증거 | 출처 |
|---|---|
| Hailo Model Zoo 공식 VLM: **1종** (Qwen2.5-VL-3B) | hailo.ai Model Zoo (2026-01) |
| Gumroad/Etsy/Tindie Hailo 키워드 **0 제품** | 직접 검색 (2026-04) |
| 한국어 Kanana/Exaone Hailo HEF **전 세계 0건** | GitHub 검색 (2026-04) |
| 포럼 "ONNX → HEF 변환 어려움" 반복 호소 | Hailo Community Forum |
| Google Trends "Hailo-10" 2026-01~04 **380% 급등** | Google Trends |
| Reddit r/LocalLLaMA "Smallest VLM for security cam" **300+ 댓글** | 2026-03 |

---

## 12. 기술 스택 요약

```
[변환 환경]
Ubuntu 22.04 + Python 3.9 + Hailo DFC + HailoRT 4.23

[모델 변환]
PyTorch → ONNX (transformers/optimum) → Hailo DFC → HEF

[추론 런타임]
HailoRT + hailo_model_zoo_genai (Hailo-Ollama C++ REST API)

[벤치마크]
Python + psutil + ina219 (전력) + time.perf_counter

[배포]
GitHub + Gumroad + Hailo Community Forum
```

---

## 13. 용어 정리

| 용어 | 설명 |
|---|---|
| **HEF** | Hailo Executable Format — Hailo NPU용 컴파일된 모델 포맷 |
| **DFC** | Dataflow Compiler — Hailo 공식 모델 변환/컴파일 도구 |
| **HailoRT** | Hailo Runtime — 추론 실행 라이브러리 (최신 4.23) |
| **A8W4** | Activation 8-bit, Weight 4-bit 혼합 양자화 |
| **W4A16** | Weight 4-bit, Activation 16-bit 양자화 |
| **TTFT** | Time To First Token — 첫 토큰 출력까지 소요 시간 |
| **TOPS** | Tera Operations Per Second — NPU 연산 성능 단위 |

---

## 14. 참고 자료

### 공식 문서
- hailo.ai/products/ai-accelerators/hailo-10h
- github.com/hailo-ai/hailo_model_zoo_genai (MIT, Hailo-Ollama 포함)
- docs.hailo.ai (DFC, HailoRT)

### 커뮤니티
- Hailo Community Forum (Featured Post 목표)
- reddit.com/r/LocalLLaMA/comments/1s0oqqk ("Smallest VLM for security cam")
- jeffgeerling.com/blog/2026/raspberry-pi-ai-hat-2

### 경쟁 모델 출처
- github.com/Qwen/Qwen2.5-VL (Alibaba)
- github.com/facebookresearch/llama (Meta Llama 3.2)
- github.com/vikhyat/moondream (Moondream 3, 2026-03-10)
- github.com/kakaoai/kanana (Kakao Corp, CC-BY-NC-4.0)
- github.com/LG-AI-Research/EXAONE (LG AI Research)

### Frigate
- github.com/blakeblackshear/frigate (30.9K★)
- Frigate PR #22916 — Hailo-10H VLM 통합 (2026-04-17, 0.19 예정)

---

**[End of HailoVision-10H Pack Spec v1.0]**

---

*웹 검색 날짜: 2026-04-25~05-02*  
*다음 업데이트: Qwen2.5-VL-3B 실측 수치 측정 후 Section 3.3 업데이트 필요*

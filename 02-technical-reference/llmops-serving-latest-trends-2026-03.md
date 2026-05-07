# LLMOps 서빙 최신 트렌드 조사 결과 (2026-03-04)

## 검색 조건
- Tavily MCP, start_date: 2025-06-01, 총 7회 검색
- 저장 파일: topics/llm-optimization/research/04-llmops-serving-latest.md

## 핵심 요약

### 서빙 프레임워크 생태계 통합
- **SGLang**: 400,000+ GPU, xAI/NVIDIA/AMD/Intel/LinkedIn/Cursor 채택, 2025.12 HuggingFace TGI 대체 권고
- **vLLM**: 2025년 초 V1 아키텍처 리팩터링으로 재가속
- **HuggingFace TGI**: 2025.12 공식 유지보수 모드 전환
- **TensorRT-LLM**: 285 RPS, 65ms 레이턴시 (NVIDIA 전용)

### Speculative Decoding
- **EAGLE-3 (arXiv:2503.01840, 2025.03)**: 3.0-6.5x 속도향상, 수용 토큰 길이 4.05-7.5
- EAGLE ~80% 수용률 (state-of-the-art)
- vLLM + Llama 3.1-70B + 1B 드래프트: 2.31x, TensorRT-LLM H200 FP8: 3.6x

### KV Cache / Prefix Caching
- Beyond Prefix Caching: 컨텐츠 기반 청크 캐싱으로 히트율 ~60% → ~90%
- KVFlow (NeurIPS 2025): 에이전틱 워크플로우 전용 KV Cache 관리, 2.19x 향상
- llm-d: 분산 Prefix Cache 스케줄링, TTFT 57x 단축, 처리량 2x 향상
- Cache-aware Prefill-Decode 분리 (CPD, Together AI 2026.02): 40% 처리량 향상

### 비용 트렌드
- GPT-4 수준 비용: $20/백만 토큰(2022) → $0.40/백만 토큰(2025), 50배 하락
- FP8 양자화: 비용 60-70% 절감
- 스팟 인스턴스: 60-80% 절감
- 이종 GPU 서빙: 41% 처리량 향상 + 54% 레이턴시 감소

### 모니터링 도구
- Langfuse: 가장 많이 사용되는 오픈소스, Core $29/월, Pro $199/월
- Helicone: 원라인 셋업, API 비용 20-30% 절감
- LangWatch: 완전 오픈소스, OpenTelemetry 네이티브, 에이전트 8x 빠른 출시
- Opik: 타 오픈소스 대비 7-14x 성능, Pro $39/월

### 2025 LLM 시장 (Menlo VC)
- 66% 빌더: 기존 프로바이더 내 최신 모델로 업그레이드
- 2025 = "에이전트의 해"
- OpenTelemetry 기반 트레이싱 표준화 진행 중

# 가정용 GPU LLM 양자화 최신 트렌드 (2025.06 이후)

## 조사 일시
2026-03-04

## 저장 파일
`/home/heesu/docs_project/topics/llm-consumer-gpu/research/01-consumer-gpu-quantization-latest.md`

## GPU 등급별 실행 가능 모델 요약

### 8GB VRAM (RTX 4060/3060 8GB)
- 7B~9B 모델 Q4_K_M 실행 가능
- Qwen3 8B: 41.64 tok/s (RTX 4060 실측)
- Llama 3.1 8B Q4_K_M: ~6.9 GB VRAM
- DeepSeek R1 8B Q4_K_M: ~6.9 GB VRAM

### 12GB VRAM (RTX 3060 12GB / RTX 4070)
- 12B~14B 모델 Q4_K_M 실행 가능
- RTX 4070: 58.2 tok/s (Mistral 7B 기준)
- Intel Arc B580: 62 tok/s (가성비 최고)
- Qwen3 14B, Gemma 3 12B, Phi-4 14B 실행 가능

### 16GB VRAM (RTX 4080 16GB)
- 22B~30B 모델 Q4_K_M 실행 가능
- RTX 4080: 78.1 tok/s (Mistral 7B 실측)
- Qwen3 14B Q5, Mistral Small 24B Q4 실행 가능

### 24GB VRAM (RTX 3090/4090)
- 40B 모델 Q4_K_M 단일 GPU 실행 가능
- RTX 4090: 128 tok/s (8B Q4_K_M 기준)
- Qwen3 32B, Gemma 3 27B 실행 가능

## 양자화 방식별 특성 요약

| 방식 | 최적 하드웨어 | 특징 |
|------|------------|------|
| GGUF Q4_K_M | 모든 가정용 GPU | 범용 표준, CPU+GPU 혼합 지원 |
| GPTQ | RTX 3060~4090 GPU 전용 | ExLlamaV2 백엔드로 속도 개선 |
| AWQ | RTX 4070~4090 | 정확도 최고, instruction-following 강점 |
| EXL2 (ExLlamaV2) | RTX 3090/4090 | 단일 스트림 최고 속도 |

## 주요 도구 현황
- llama.cpp: 거의 매일 업데이트, 빌드 번호 방식 릴리즈
- Ollama: v0.6.5 기준, Open-WebUI와 조합 대표적
- LM Studio: v0.4+, GUI 최고 편의성, MLX 지원

## MoE CPU+GPU 혼합 추론 (2025 신기법)
- DeepSeek V3 671B: attention → GPU, expert FFN → CPU
- 128GB+ RAM 필요하지만 초대형 모델도 가정용 PC에서 실행 가능

## 참고 출처
- localllm.in 가이드 시리즈 (2025~2026)
- Reddit r/LocalLLaMA June 2025 하드웨어 현황
- Puget Systems GPU 벤치마크
- ExLlamaV2 GitHub 공식 문서
- Tavily MCP 검색 6회 (start_date: 2025-06-01)

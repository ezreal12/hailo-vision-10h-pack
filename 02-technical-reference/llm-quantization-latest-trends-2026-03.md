# LLM 양자화 최신 트렌드 메모리 백업 (2026-03-04)

## 검색 쿼리
1. "LLM quantization 2025 latest techniques GPTQ AWQ GGUF new methods"
2. "LLM FP8 INT4 quantization framework 2025 new developments vLLM TensorRT"
3. "LLM quantization accuracy preservation techniques 2025 SmoothQuant QuIP AWQ latest"
4. "large language model 70B quantization 2025 deployment techniques mixtral llama"
5. "LLM quantization new papers 2025 GGUF ExLlamaV2 HQQ bitsandbytes update"
6. "llm quantization automation tools 2025 llmcompressor AutoQuantize neural compressor"
7. "2025 new LLM quantization research 2-bit ultra-low bit quantization breakthrough"
8. "KV cache quantization 2025 attention quantization LLM inference optimization"
9. "NVFP4 FP4 quantization Blackwell GPU 2025 LLM inference performance"

## 검색 날짜
2026-03-04

## 핵심 요약

### 2025년 하반기 주요 트렌드
1. **NVFP4**: NVIDIA Blackwell 전용 4비트 부동소수점 포맷. A100 대비 2배 추론 효율, 1% 미만 정확도 손실
2. **초저비트 양자화 실용화**: LittleBit(NeurIPS 2025) 0.1 BPW로 Llama2-13B → 0.9GB, ButterflyQuant 2비트 PPL 15.4
3. **자동화 도구 성숙**: AutoRound x LLM Compressor 통합(2025.12), Intel Neural Compressor v3.7(2025.12)
4. **KV 캐시 양자화**: NVFP4 KV(FP8 대비 50% 추가 절감), XQuant, AnTKV

### 기법별 최신 정보

#### GPTQ 파생 기법
- GPTAQ (2025): 입력 오류 고려
- BOA (2025): Hessian 추정 개선
- QEP (2025): 입력 오류 보정

#### 새 기법 (2025 하반기)
- **ButterflyQuant** (2025.09): 직교 나비 변환, LLaMA-2-7B 2비트 PPL 15.4
- **TACQ** (2025.04): 태스크 인식 양자화, 2비트에서 GSM8k +16%, MMLU +14.1%
- **LittleBit** (NeurIPS 2025): 0.1 BPW, 31배 메모리 감소
- **AnTKV** (2025): KV 캐시 서브비트 벡터 양자화, 디코딩 3.5배 향상
- **XQuant** (2025.08): KV+가중치 통합 압축

#### 도구 업데이트
- AutoRound: 2025.03 INT2-DeepSeek-R1 97.9% 정확도, 2025.07 GGUF 지원, 2025.12 LLM Compressor 통합
- Intel Neural Compressor v3.7: NVFP4(2025.12), MXFP8/4(2025.10) 실험적 지원
- vLLM: 전체 배포 20%+ 양자화 사용, 2025년 양자화가 기본 기능화 예정

#### 70B+ 모델 실용 배포
- Llama 3.3 70B: NVFP4(nvidia/Llama-3.3-70B-Instruct-FP4) GSM8k 0.9272
- DeepSeek-R1 671B: AutoRound INT2-mixed 97.9% 정확도
- 소비자 GPU: RTX 5070 Ti 2x → Gemma3-27B W4A16 58 TPS

#### 보안 이슈
- ICML 2025 "Mind the Gap": GGUF 양자화 악용 공격 가능성 최초 실증

## 저장 위치
상세 리서치 파일: /home/heesu/docs_project/topics/llm-optimization/research/01-quantization-latest-trends.md

## 참고 URL (주요)
- https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/
- https://developers.redhat.com/articles/2025/12/09/advancing-low-bit-quantization-llms-autoround-x-llm-compressor
- https://research.samsung.com/blog/LittleBit-Ultra-Low-Bit-Quantization-via-Latent-Factorization
- https://arxiv.org/html/2509.09679v1 (ButterflyQuant)
- https://arxiv.org/html/2508.10395v1 (XQuant)
- https://github.com/pprp/Awesome-LLM-Quantization
- https://blog.vllm.ai/2025/01/10/vllm-2024-wrapped-2025-vision.html
- https://openreview.net/forum?id=TV17MLZGuA (GGUF 보안 취약점, ICML 2025)

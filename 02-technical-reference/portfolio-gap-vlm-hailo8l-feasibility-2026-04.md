# VLM on Hailo-8L 기술 피저빌리티 리서치 (2026-04-18)

## 핵심 결론 (TL;DR)
- **Hailo-8L (13 TOPS) VLM 실행은 공식적으로 불가능**. Hailo 공식 입장: 8/8L은 CNN 비전용, LLM/VLM 미지원.
- VLM을 원하면 → **Hailo-10H** (40 TOPS INT4, 8GB LPDDR4X 온보드, $130 AI HAT+2). 또는 **Jetson Orin Nano Super** ($249, 67 TOPS, LLM/VLM 정식 지원).
- Hailo-10H Qwen2-VL 2B 공식 수치: TPS 7.04, 이미지 TTFT 0.93s.
- Jetson Orin Nano Super Qwen2-VL 2B: 4.4 tok/s, Orin NX 16GB: 4.8 tok/s.
- Jeff Geerling 독립 테스트: "Pi 5 CPU가 Hailo 10H를 대부분 LLM에서 앞선다" (Hailo 3W vs Pi CPU 10W 전력 상한).

## 검색 쿼리 (tavily 10+회)
1. Hailo-8L LLaVA VLM Vision Language Model support benchmark
2. community.hailo.ai LLaVA VLM LLM inference transformer decoder
3. Hailo Model Zoo Qwen2-VL Florence-2 MiniCPM-V Moondream support
4. Hailo-8 Raspberry Pi VLM feasibility Qwen LLaVA Moondream
5. Hailo-10H Qwen2-VL tokens per second benchmark price availability 2026
6. Jetson Orin Nano 8GB VLM benchmark LLaVA Qwen2-VL Moondream
7. Jetson Orin NX Nano LLaVA-Phi-3 MiniCPM benchmark
8. Hailo-8 transformer ViT vision transformer support dataflow compiler
9. "Jetson Orin Nano Super" price $249 67 TOPS VLM benchmark
10. Frigate VLM LLaVA integration GitHub discussion anomaly detection
11. "zero-shot" anomaly VLM surveillance 2025 2026
12. Rockchip RK3588 LLaVA VLM benchmark NPU RKNN
13. "Jeff Geerling" Hailo 10H LLM Raspberry Pi AI HAT+ 2
14. "Hailo-8L" LLM VLM not supported unsupported limitations
15. Moondream 2 benchmark Raspberry Pi 5 Jetson Orin Nano

## Hailo 공식 입장 (커뮤니티 공식 답변)

### community.hailo.ai/t/convert-a-language-model-from-onnx-to-hef/8495
> "Currently, the Hailo-8 doesn't support LLMs directly. The Hailo-8 is specifically designed for edge AI applications, with its primary strength being computer vision tasks like object detection, image classification, and segmentation."

### community.hailo.ai/t/running-local-llm-using-hailo-8l/1093
> "LLMs have many more parameters than conventional CNNs. The Hailo Dataflow Compiler can convert models that are larger than would fit into a single device. However for an LLM that would require 100+ context switches. This would require lot of work and RAM from the host. We therefore have designed a new product called the Hailo-10H."

### community.hailo.ai/t/translating-llm-llama-3-8b-fails/1754
> "At the moment LLMs are not supported by Hailo-8 product line."
> 기술 이유: CNN은 compute/weight 비율이 높지만 LLM은 weight bandwidth가 bottleneck. Hailo-8은 외부 DRAM 없음(=모델 weight를 host RAM→PCIe→NPU로 계속 context switch해야 함).

### hailo.ai/blog/bringing-generative-ai-to-the-edge-llm-on-hailo-10h
Hailo 공식 블로그 (2025-07-29): "Hailo-10H is highly capable of running many more models beyond the scope of this paper such as **VLMs (Vision Language Models)**, image generation, classical vision models and many more."
→ VLM 언급은 **Hailo-10H에 한함**. Hailo-8/8L은 해당 없음.

## Hailo 공식 GenAI 모델 지원 목록 (Model Explorer GenAI)
전부 **Hailo-10H 전용**:
- LLM: Qwen2-1.5B, Qwen2.5-1.5B, Qwen2.5-Coder-1.5B, Llama3.2-1B, DeepSeek-R1-Distill-Qwen-1.5B, Qwen2-1.5B-Function-Calling
- VLM: **Qwen2-VL-2B-Instruct** (유일한 VLM)
  - Image input: 336×336×3
  - A8W4 symmetric channel-wise 양자화
  - 144 vision tokens/frame
  - Context length: 2048
  - **TPS: 7.04**
  - Text TTFT: 0.32s
  - **Image TTFT: 0.93s**
  - Time to first token: 1.02s
  - First load time: 7.21s
- Audio: Whisper-Tiny/Base/Small
- Image gen: Stable Diffusion 1.5

Hailo-8L GenAI 지원 모델 수: **0개**.

## Hailo-10H 상세 (Hailo-8L 대체 후보)
### 공식 사양 (hailo.ai/products/ai-accelerators/hailo-10h)
- 40 TOPS (INT4) / 20 TOPS (INT8, CNN/vision)
- 2.5W typical
- AEC-Q100 Grade 2, 2026 SOP (자동차)
- PCIe + 전용 DDR 메모리 (Hailo-8/8L과 결정적 차이)
- 8GB LPDDR4X on-module (Raspberry Pi AI HAT+ 2에서 검증)

### Raspberry Pi AI HAT+ 2 (2026-01-15 출시)
- **$130** (기존 AI HAT+ 13TOPS = $70, 26TOPS = $110)
- 8GB LPDDR4X 온보드
- 최대 ~1.5B~6B 파라미터 LLM/VLM 지원
- 출시 시 공식 지원 모델: **Llama-3.2-3B-Instruct, Qwen2.5-VL-3B, Whisper-base**

### Jeff Geerling 독립 리뷰 (2026-01-15, jeffgeerling.com)
> "The Pi's built-in CPU trounces the Hailo 10H." (소형 LLM 기준 Pi5 8GB CPU가 더 빠름)
> "The Hailo is only close, really, on Qwen2.5 Coder 1.5B"
> "Pi's CPU is allowed to max out it's power limits (10W on the SoC), which are a lot higher than the Hailo's (3W)"
- 동시 실행 시도(mixed mode): segmentation fault, "device not ready" 에러
- "hardware-first, software comes later" 비판
- VLM을 굳이 AI HAT+2로 돌릴 이유 약함 → 오히려 $70 AI Camera + Pi CPU 조합 권장

### Hackster.io 리뷰 (2025)
- 실측 전력: 시스템 전체 idle 3.4W → LLM 응답 중 5.2W (2.5W NPU + idle)
- 초기 프롬프트 지연: 25~40초 (가속기 언로드 후 재로드)
- Int4 양자화로 인한 정확도 저하 존재
- Tom's Hardware: "모델 결과가 부정확, 레이맨에게는 valid 코드로 보이지만 완전히 틀림"

## Jetson Orin Nano Super (VLM 실행 표준 비교 대상)
### 공식 수치 (NVIDIA JetPack 6.2 Super Mode, 2024-12-17 출시)
- **$249** (이전 $499에서 50% 인하)
- 67 TOPS (INT8 Sparse), 33 TOPS Dense, 17 FP16 TFLOPs
- 1024 CUDA + 32 Tensor cores, 1020 MHz
- Cortex-A78AE 6코어 1.7 GHz
- 8GB LPDDR5 128-bit, 102 GB/s
- 모듈 파워: 7W/15W/25W (3 프로파일)

### Jetson AI Lab VLM 벤치마크 (토큰/초)
| Model | Orin Nano 8GB Super | Orin NX 16GB Super | Orin Nano 8GB (원본) | Orin NX 16GB (원본) |
|---|---|---|---|---|
| VILA 1.5 3B | 1.1 | 1.3 | 0.7 | 1 |
| VILA 1.5 8B | 0.8 | 1 | 0.6 | 0.8 |
| LLaVA 1.6 7B | 0.6 | 0.7 | 0.4 | 0.6 |
| **Qwen2 VL 2B** | **4.4** | **4.8** | 2.8 | 4 |
| InternVL2.5 4B | 5.1 | 4.4 | 2.5 | 2.8 |
| PaliGemma2 3B | 21.6 | 23.8 | 13.7 | 20 |
| SmolVLM 2B | 12.9 | 14.3 | 8.1 | 11.7 |
(INT4 MLC for VILA/LLAVA; FP4 HF transformers for rest)

### LearnOpenCV 커뮤니티 실측 (Ollama 4-bit)
- Qwen2.5VL 3B pothole counting:
  - Jetson Orin Nano 8GB: **~4초** (VQA), 21.27초 (OCR)
  - RTX 3060 12GB: 9.4초 (참고용)
  - Raspberry Pi 5 8GB: ~2분 (VQA), 145.43초 (OCR)
  - Raspberry Pi 4B 8GB: ~5분 (VQA), 302.41초 (OCR)
  - 4GB RAM 보드: OOM 실행 불가
- Moondream2 (1.8B) OCR: 전체 보드에서 작동 (Orin Nano 빠름, Pi5/4B 완료 가능)
- Orin Nano는 captioning 작업까지 성공, Pi는 90°C 스로틀링

### VILA 공식 리포 (NVlabs)
- NVILA-3B-TinyChat on Orin: **45 tokens/s**, TTFT 0.14s
- NVILA-8B-TinyChat on Orin: 28-33 tok/s, TTFT 0.21s
- NVILA-Video-8B-TinyChat on Orin: 32 tok/s, TTFT 5.8s (비디오 프리필 부담)

## 대안 HW 비교표 (VLM 실행 관점)

| HW | 가격 | TOPS | VLM 지원 | Qwen2-VL 2B tok/s | 전력 | 비고 |
|---|---|---|---|---|---|---|
| **Hailo-8L M.2** | $70 | 13 INT8 | ❌ 불가 | 0 (실행 불가) | 2.5W | CNN 비전 전용 |
| Hailo-8 M.2 | $80-100 | 26 INT8 | ❌ 불가 | 0 | 2.5W | CNN only |
| **Hailo-10H (AI HAT+2)** | $130 | 40 INT4 | ✅ 공식 | **7.04** | 2.5W | 8GB LPDDR4X, 2026.01 출시 |
| **Jetson Orin Nano Super 8GB** | $249 | 67 INT8 | ✅ 공식 | **4.4** | 7-25W | VILA, LLaVA, Qwen2-VL 전부 지원 |
| Jetson Orin NX 8GB | ~$399 | 117 | ✅ | ~6-7 [추정] | 15-25W | |
| Jetson Orin NX 16GB | ~$499 | 157 | ✅ | **4.8** | 15-25W | 7B LLM 가능 |
| Jetson AGX Orin 64GB | ~$1,999 | 275 | ✅ | 등급 외 | 15-60W | 70B까지 |
| Rockchip RK3588 (Orange Pi 5 Plus) | $100-180 | 6 | △ 제한적 | 7~11 (InternVL3.5-2B w8a8) | 5-15W | ViT는 SHARD 해킹 필요, $180 공식 |
| **Apple Mac Mini M4 (기본)** | $599 | 38 (NPU, Apple Neural Engine) | ✅ MLX-VLM | ~30-50 tok/s (소형 VLM) | 25W | 16GB 통합 메모리 |
| Apple Mac Mini M4 Pro 64GB | $1,999 | - | ✅ | Qwen2.5-72B 4bit: 5.5 tok/s | 45W | 멀티유저 가능 |
| Intel Core Ultra 7 (NPU) | $500-700 AI PC | 40-48 | ✅ OpenVINO | [추정] ~5-10 | 28W SoC | Windows 전용 |

## 경량 VLM 모델 대안 (2B 이하 중심)

### Moondream 2 (1.86B) - 세계 최소 VLM
- SigLIP + Phi-1.5 기반
- 0.5B 버전도 있음 (download 375MiB 4-bit, 메모리 816MiB)
- Jetson Orin Nano: VQA 1~3초, OCR 5초급 (4-bit)
- Raspberry Pi 5 (CPU): VQA 완료 가능, captioning은 스로틀링
- Hackaday/Core Electronics 실측: 0.5B 모델 **8-10초**, 2B 모델 **22-90초** on Pi 5
- 신규: Photon kernel (2026-03) → H100에서 60 inf/s

### Qwen2-VL 2B / Qwen2.5-VL 3B
- Hailo-10H A8W4 144 vision tokens
- Orin Nano Super: 4.4 tok/s (2B) / ~2.78초 reasoning VQA (3B)
- Hugging Face 공식 / vLLM 지원

### Florence-2 (Microsoft, Base 230M / Large 770M)
- 순수 트랜스포머 seq2seq, 다양한 CV task
- 엣지 벤치 데이터 부족. YOLO 대비 1/10 속도, Orin Nano서 ~15 FPS 추정 [추정]
- ONNX 내보내기 가능, RKNN/TensorRT 미공식

### LLaVA-Phi-3 Mini (3.8B)
- Phi-3 Mini + CLIP 기반
- Hiwonder: Orin Nano/NX/Pi 5 전부 지원 (Ollama)
- 실측 속도 미공개, Orin Nano에서 5-10 tok/s 추정 [추정]
- Mobile용 PhiVA: Galaxy 24 Ultra서 6초/이미지, 18 tok/s (LLaVA 7B → Phi-3 교체 후 37초→6초)

### MiniCPM-V 2.6 (8B)
- MMBench 73.5점 (GPT-4V 수준)
- Orin Nano 8GB 메모리 부족. AGX Orin 이상 필요
- NVIDIA 공식 포럼: AGX Orin에서 "bitsandbytes 느림, MLC q4f16_ft로 가속" 권장

### InternVL3.5-1B/2B/4B (Rockchip 벤치)
- Qengineering RK3588 벤치:
  - InternVL3.5-1B: 24 tok/s (1.9GB RAM)
  - InternVL3.5-2B: 11.2 tok/s (3.0GB)
  - InternVL3.5-4B: 5 tok/s (5.4GB)
  - InternVL3.5-8B: 3.5 tok/s (8.8GB)
- Qwen2.5-3B on RK3588: 7 tok/s (4.8GB)

### SmolVLM 2B
- Orin Nano Super: 12.9 tok/s (최고속 중)
- HF Transformers FP4

### VILA 1.5 3B/8B
- Orin Nano Super: 3B = 1.1 tok/s, 8B = 0.8 tok/s
- 저속이지만 비디오/다중 이미지 지원 탁월

## Zero-shot 이상행동 탐지 VLM (cluster 4 §11.1 Stage 4 연계)

### 2026 Top 논문
- **AnyAnomaly (WACV 2026)**: Zero-Shot Customizable Video Anomaly Detection with LVLM
  - "context-aware visual question answering without fine-tuning the large vision language model"
  - UBnormal SOTA 달성
  - 사용자가 텍스트로 "이상" 정의 가능 (C-VAD 패러다임)
  - arXiv 2503.04504, Ahn et al.
- **VisualAD (CVPR 2026)**: 순수 비전 ZSAD, CLIP text 브랜치 제거 (alternative)
- **Holmes-VAD**: Video-LLaVA 기반 설명 가능 이상 탐지 (2024)

### 실제 구현 가능 모델 (엣지 배포)
- **Qwen2.5-VL 3B + AnyAnomaly 프롬프트**: Orin Nano Super 4.4 tok/s + VQA 2~5초로 real-time 가능
- **Moondream 2B**: 사용자 정의 프롬프트 + VQA, Orin Nano 1~3초
- **VLM-CLIP 하이브리드** (CLIP + 텍스트 유사도): CPU에서도 가능, 가장 빠름

### 한국 산업 적용 사례 (2026 공개)
- **한국남동발전**: 공공기관 최초 VLM 기반 AI CCTV (2026.04.06)
  - 탐지정확도 90%+
  - 2026.09까지 CCTV 3,195대 AI 탑재
- **이노뎁 VURIX 2026**: Tiered AI (압축영상 1차 + 딥러닝 2차) + Smart AI Monitoring
- **라온피플**: VLM 기반 영상관제 웨비나 (2026.03.13)
- **슈퍼브에이아이**: 학습없이 VLM 이벤트 탐지
- **LG AI연구원 엑사원 4.5 VLM** (2026 상반기)
- **인텔리빅스 GenAMS** (CES 2026 혁신상)

## Hailo-8 트랜스포머 지원 (뉘앙스)
community.hailo.ai/t/support-for-vision-transformers/14715:
> "Hailo-8 does support transformer based networks. It has a very flexible architecture that allows us to add new layer support via our Hailo Dataflow Compiler."
- **단**: ViT 같은 비전 트랜스포머 지원은 있지만, autoregressive decoder가 문제.
- Hailo Model Zoo: clip_resnet_50 등 트랜스포머 포함 모델 존재.
- 그러나 decoder-only generative (LLM/VLM language part)는 Hailo-8 불가.

## 한국 현장 이슈 (cluster 4 §11.1 Stage 4 맥락)

- 사용자 Phase A 제품: "Hailo-8L 기반 LLaVA/Qwen2-VL VLM 관제"
- **현실**: Hailo-8L로 VLM 실행 **불가**. 제품 스펙 재설계 필요.
- **권고안**:
  1. **HW 업그레이드**: Hailo-10H (AI HAT+2, $130) 또는 Jetson Orin Nano Super ($249)
  2. **아키텍처 분리**: Hailo-8L = 1차 객체검출 (YOLO), 외부 CPU/Jetson/Cloud = VLM 해설
  3. **경량 VLM 선정**: Moondream 2B / Qwen2-VL 2B (Hailo-10H 호환)

## 기술 피저빌리티 판정
- ❌ **Hailo-8L 단독 VLM 실행: 불가능** (공식 미지원 + 구조적 불가)
- ⚠️ **Hailo-8L + Pi CPU 하이브리드: 조건부 가능** (Moondream 0.5B CPU서 8~10초, Qwen2-VL 2B CPU서 수분)
- ✅ **Hailo-10H ($130) AI HAT+2: 가능** (Qwen2-VL 2B 공식, 7 tok/s)
- ✅ **Jetson Orin Nano Super ($249): 최적** (폭넓은 VLM 지원, 커뮤니티 풍부)
- ✅ **Mac Mini M4 ($599): 홈/SOHO용 최강** (통합 메모리로 7B+ VLM)

## Phase A 제품 HW 구성 권고
- **최소 스펙**: Pi 5 8GB + Hailo-10H AI HAT+2 ($130+$80 Pi = ~$210)
  - 단점: Qwen2-VL 2B만 공식, 초기 지연 25~40초
- **권장 스펙**: Jetson Orin Nano Super 8GB Dev Kit ($249)
  - 장점: VILA/LLaVA/Qwen2-VL/Moondream/Florence 전부 지원, CUDA 생태계, 커뮤니티 풍부
  - 단점: 전력 25W, 발열 관리 필요
- **프리미엄 스펙**: Mac Mini M4 (16GB $599 / 32GB $999)
  - 장점: 통합 메모리로 MiniCPM-V 8B/Qwen2-VL 7B 원활, MLX 최적화
  - 단점: 데스크탑 폼팩터

## 출처 URL (15+)

### Hailo 공식
- hailo.ai/products/hailo-software/model-explorer/generative-ai/qwen2-vl-2b/
- hailo.ai/products/hailo-software/model-explorer/generative-ai/type/vlm/
- hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/
- hailo.ai/blog/bringing-generative-ai-to-the-edge-llm-on-hailo-10h/
- hailo.ai/products/ai-accelerators/hailo-8l-ai-accelerator-for-ai-light-applications/
- hailo.ai/resources/industries/personal-compute/vlm-demo-with-hailo-10h-ai-accelerator/
- github.com/hailo-ai/hailo_model_zoo

### Hailo 커뮤니티 포럼 (공식 답변 스레드)
- community.hailo.ai/t/convert-a-language-model-from-onnx-to-hef/8495
- community.hailo.ai/t/running-local-llm-using-hailo-8l/1093
- community.hailo.ai/t/translating-llm-llama-3-8b-fails/1754
- community.hailo.ai/t/hailo-8-for-attention-based-object-detection-models/16105
- community.hailo.ai/t/support-for-vision-transformers/14715
- community.hailo.ai/t/raspberry-pi-5-with-hailo-8l-benchmark/746
- community.hailo.ai/t/add-also-unsupported-models-to-hailo-model-zoo-genai-for-hailo-ollama/18614

### 독립 리뷰
- jeffgeerling.com/blog/2026/raspberry-pi-ai-hat-2/
- hackster.io/news/gen-ai-on-your-raspberry-pi-a-hands-on-review-of-the-raspberry-pi-ai-hat-2-3c829a8894dd
- tomshardware.com/raspberry-pi/raspberry-pi-ai-hat-plus-2-review
- core-electronics.com.au/guides/raspberry-pi-ai-hat-1-vs-ai-hat-2-which-should-you-buy
- cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review
- deepsense.ai/blog/we-put-embodied-ai-on-a-100g-device (Hailo-8L LLM 불가 확정)

### Jetson 벤치마크
- developer.nvidia.com/embedded/jetson-benchmarks
- jetson-ai-lab.com/tutorials/genai-benchmarking/
- edge-ai-vision.com/2025/05/deploying-an-efficient-vision-language-model-on-mobile-devices/
- edge-ai-vision.com/2026/01/getting-started-with-edge-ai-on-nvidia-jetson-llms-vlms
- forums.developer.nvidia.com/t/jetson-nano-8g-run-vlm-benchmark/325702
- learnopencv.com/vlm-on-jetson-nano/
- learnopencv.com/vlm-on-edge-devices/
- thinkrobotics.com/blogs/product-reviews-buying-guides/nvidia-jetson-orin-nano-super-developer-kit-review
- github.com/NVlabs/VILA
- sparkfun.com/nvidia-jetson-orin-nano-developer-kit.html
- blogs.nvidia.com/blog/jetson-generative-ai-supercomputer/

### RK3588 / 대안
- huggingface.co/Qengineering/InternVL3.5-8B-rk3588
- tinycomputers.io/posts/rockchip-rk3588-npu-benchmarks.html
- amohan.dev/blog/2025/shard-optimizing-vision-transformers-edge-npu/
- cnx-software.com/2024/02/27/testing-ai-and-llm-on-rockchip-rk3588-using-mixtile-blade-3-sbc

### Zero-shot Anomaly Detection VLM
- openaccess.thecvf.com/content/WACV2026/html/Ahn_AnyAnomaly (C-VAD / AnyAnomaly WACV 2026)
- arxiv.org/abs/2503.04504 (AnyAnomaly)
- arxiv.org/abs/2603.07952 (VisualAD CVPR 2026)
- github.com/rux001/Awesome-LLM-Anomaly-OOD-Detection
- github.com/mala-lab/Awesome-Anomaly-Detection-Foundation-Models

### Moondream
- moondream.ai/blog/introducing-moondream-0-5b
- moondream.ai/blog/moondream-2025-04-14-release
- moondream.ai/blog/photon-real-time-vision-ai-is-finally-here
- hackaday.com/2025/09/23/using-moondream-ai-to-make-your-pi-see-like-a-human/

### Mac Mini M4
- like2byte.com/mac-mini-m4-deepseek-r1-ai-benchmarks/
- linkedin.com/posts/andrej-baranovskij (Qwen2.5 72B 4bit on M4 Pro 64GB: 5.5 tok/s)
- singhajit.com/llm-inference-speed-comparison/

### Frigate
- github.com/blakeblackshear/frigate/discussions/13817 (arcyleung, YOLO+LLaVA narration)
- news.ycombinator.com/item?id=41772551 (psychip YOLO+llava)

### 한국 VLM 영상관제 (참고 - cluster 4 연계)
- mk.co.kr/news/business/12006043 (남동발전 VLM)
- hellot.net/news/article.html?no=111255 (라온피플)
- boannews.com/html/detail.html?idx=142720 (VURIX 2026)

## 자료 충분성 평가
- ✅ Hailo 공식 입장 (VLM 미지원) — 3개 공식 답변 스레드 확보
- ✅ 대안 HW 가격 + 실측 FPS/tok/s (Jetson 6개, Hailo-10H 1개, RK3588 1개, M4 1개)
- ✅ 경량 VLM 5종 이상 (Moondream, Qwen2-VL, Florence-2, LLaVA-Phi-3, MiniCPM-V, SmolVLM, VILA, InternVL)
- ✅ Zero-shot 이상행동 탐지 VLM 3종 이상 (AnyAnomaly, VisualAD, Holmes-VAD)
- ✅ 한국 산업 VLM 사례 5+개 (남동발전, 이노뎁, 라온피플, 슈퍼브에이아이, LG, 인텔리빅스)
- ⚠️ Florence-2 엣지 벤치는 데이터 부족 (추정 수치)
- ⚠️ Intel Core Ultra AI PC NPU VLM 구체 수치 부재 (OpenVINO 일반론만)

검색일: 2026-04-18

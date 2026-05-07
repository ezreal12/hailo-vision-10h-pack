# 프로덕션 LLMOps 서빙 하드웨어 사양 조사 (2026-03-04)

## 조사 출처
Tavily MCP 웹 조사 (2026.03.04), 대상 기간: 2025.06 이후

## SGLang 공식 최소 요구사항
- GPU: NVIDIA SM75+ (T4, RTX 20xx, A10, A100, L4, L40S, H100, Blackwell)
- CUDA: 12.2+ (12 또는 13 권장)
- NVIDIA Driver: 535+
- RAM: 32GB minimum
- 디스크: 50GB minimum
- Python: 3.10+

## vLLM 최소 요구사항
- GPU: NVIDIA Compute capability 7.0+ (V100, T4, A100, L4, H100, Blackwell)
- AMD: MI200s, MI300, MI350, Radeon RX 7900/9000
- Intel: CPUs, Gaudi accelerators, GPUs
- AWS: Trainium, Inferentia

## 모델 크기별 VRAM 요구사항 (FP16 기준)
- 7B 모델: 14GB VRAM + 활성화 오버헤드 ~2GB = 약 16GB
- 13B 모델: 26GB VRAM + 오버헤드 = 약 32GB  
- 70B 모델: 148GB VRAM + 20% 오버헤드 + KV Cache = 총 200GB+
  - 실용적: 2× H100 80GB 또는 4× A100 40GB
  - Q4 양자화 시: 단일 A6000 48GB 또는 RTX 5090 32GB+로 가능 (약 40GB)

## 프로덕션 서빙 현실적 최소 사양 (8B-14B 모델 기준)
- GPU: NVIDIA A10G 24GB (단일 GPU, Q4 양자화) 또는 L4 24GB
- 더 나은 선택: A100 40GB (FP16 서빙 가능)
- RAM: 32GB 이상 권장
- CPU: 8코어 이상 (Kubernetes 매니페스트 기준 8 vCPU request, 12 limit)
- 디스크: SSD 기반 200GB+
- 네트워크: 10Gbps (멀티 노드 텐서 병렬화 시 InfiniBand 권장)

## VRAM 계산 공식 (운영 기준)
- FP16: 파라미터(B) × 2GB
- INT8: 파라미터(B) × 1GB
- INT4/Q4: 파라미터(B) × 0.5GB
- KV Cache 추가: 컨텍스트 128K 시 70B 모델 기준 39GB 추가 필요

## 실용적 권장 (Kubernetes 배포 기준)
- CPU: 8 vCPU request / 12 vCPU limit
- 메모리: 10GB request / 20GB limit (호스트 RAM)
- GPU: 1× A100 40GB 이상 (7B-13B 모델 FP16 서빙 최소)

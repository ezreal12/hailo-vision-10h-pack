# 소형 LLM 파인튜닝 전문화 최신 트렌드 (2025.06 이후)

## 검색 일시
2026-03-04

## 검색 쿼리
1. "small LLM fine-tuning domain specialization frontier performance 2025"
2. "LoRA QLoRA DoRA latest techniques fine-tuning specialized models 2025"
3. "small LLM beats GPT-4 domain specific medical legal coding 2025"
4. "LLM alignment DPO GRPO ORPO fine-tuning 2025 latest techniques"
5. "fine-tuning data efficiency synthetic data curation LLM 2025"
6. "Unsloth axolotl LLaMA-Factory fine-tuning framework 2025 comparison"
7. "continual learning catastrophic forgetting prevention LLM fine-tuning 2025"
8. "small model 7B 14B outperforms GPT-4 Claude benchmark domain specific 2025"

## 핵심 요약

### 파인튜닝 기법 (LoRA 계열)
- **LoRA**: 산업 표준, Alpha:Rank 4:1이 최적. 1% 미만 파라미터 학습, 추론 레이턴시 없음
- **QLoRA**: 7B 파인튜닝을 $50K → $1.5K로 절감. 4비트 양자화 + LoRA 조합
- **DoRA**: 가중치 분해로 동적 가지치기, 제한 파라미터 예산 최대 활용
- **rsLoRA**: 랭크 안정화 스케일링으로 학습 안정성 개선
- **AWQ**: 핵심 가중치 보존으로 4비트 양자화 시 성능 손실 최소화

### 도메인 특화 사례
- **의료**: John Snow Labs 8B 모델이 GPT-4o/4.5 대비 임상 관련성 2.5배 선호도
- **의료 코딩**: 파인튜닝 후 ICD 정확도 0.01% → 98.83% (Llama 모델)
- **헬스케어 QA**: Alan Turing Institute 3B 모델 = 랩탑 실행 가능 + 실제 건강 쿼리 처리

### 정렬 기법
- **DPO**: 보상 모델 없이 선호도 학습, 오프라인 방식
- **GRPO (DeepSeek)**: 그룹 기반 이점 추정, critic 없이 PPO 단순화, DeepSeek R1의 핵심
- **ORPO**: SFT + 선호도 정렬을 단일 손실함수로 통합
- **GPO**: 사고 체인 핵심 단계 식별 및 재샘플링 (NeurIPS 2025)
- **Hölder-DPO**: 노이즈 데이터 강건 정렬 (NeurIPS 2025)
- **발견**: RL 기반 학습이 SFT보다 catastrophic forgetting을 자연스럽게 완화

### 데이터 효율화
- 고품질 1,000개 > 저품질 10,000개
- 30B + 탁월한 도메인 데이터 > 500B 범용 모델 (해당 도메인에서)
- 큐레이션된 데이터셋: 토크나이제이션 70% 절감, 에너지 80% 절감
- 합성 데이터가 지식 구성(knowledge composition) 능력 교육에 효과적

### 프레임워크 비교
| | Unsloth | LLaMA-Factory | Axolotl |
|--|---------|---------------|---------|
| 강점 | 속도(2-5배), 메모리(80% 절감) | 범용성, 웹 UI, 100+ 모델 | 재현성, 연구 제어 |
| 추천 | Colab/단일 GPU | 비전문가 팀 | 연구자 |

### Catastrophic Forgetting 방지
- SVD 기반 분해: 고랭크(이전 지식) 보존, 저랭크에서만 학습
- 저복잡도 토큰 학습: 고복잡도 토큰 마스킹으로 도메인 외 성능 보존 (NeurIPS 2025)
- RL 훈련이 SFT보다 자연적으로 forgetting 완화
- PEFT(LoRA)가 전체 파인튜닝보다 기반 지식 보존 우수

## 저장된 연구 파일
경로: `/home/heesu/docs_project/topics/llm-optimization/research/02-finetuning-specialization-latest.md`

## 주요 출처 URL
- John Snow Labs 의료 LLM: https://www.johnsnowlabs.com/gpt-4-5-versus-john-snow-labs-medical-llm-which-one-is-better-for-healthcare-applications/
- Frontiers 파인튜닝 전략: https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2026.1665992/full
- DPO 정렬 가이드: https://www.philschmid.de/rl-with-llms-in-2025-dpo
- 프레임워크 비교: https://blog.spheron.network/comparing-llm-fine-tuning-frameworks-axolotl-unsloth-and-torchtune-in-2025
- NeurIPS 2025 CF 완화: https://neurips.cc/virtual/2025/poster/120200
- RL Continual Learning: https://cameronrwolfe.substack.com/p/rl-continual-learning

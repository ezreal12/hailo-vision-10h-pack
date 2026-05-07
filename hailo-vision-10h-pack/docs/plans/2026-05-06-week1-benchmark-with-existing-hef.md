# Qwen2-VL-2B 실제 벤치마크 실행 + README 업데이트 플랜

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 이미 확보된 `qwen2-vl-2b-instruct.hef`를 사용해 실제 하드웨어(RPi5 + Hailo-10H) 벤치마크를 실행하고, 결과로 README와 프로젝트 스펙을 업데이트한다.

**Architecture:** HEF 파일이 `models/qwen2-vl-2b/a8w4.hef`에 이미 존재. `benchmark.run_benchmark` CLI로 5축(TPS/TTFT/메모리/전력/정확도) 측정 → JSON/Markdown 리포트 → README/spec 업데이트.

**Tech Stack:** Python 3.13, hailo_platform 5.1.1, HailoRT 5.1.1, pytest

---

### Task 1: HEF 경로 최종 확인 + 벤치마크 사전 점검

**Files:**
- Read: `models/qwen2-vl-2b/a8w4.hef`
- Read: `benchmark/run_benchmark.py`

**Step 1: HEF 파일 존재 및 크기 확인**

```bash
ls -lh models/qwen2-vl-2b/a8w4.hef
```

Expected: 파일 존재, 수백 MB 크기

**Step 2: hailo_platform 임포트 확인**

```bash
python -c "from hailo_platform import HEF, VDevice; print('OK')"
```

Expected: `OK`

**Step 3: 드라이버 상태 확인**

```bash
hailortcli fw-control identify
```

Expected: Hailo-10H, 5.1.x 펌웨어 정보 출력

**Step 4: 테스트 전체 통과 확인**

```bash
python -m pytest --tb=no -q
```

Expected: `188 passed`

---

### Task 2: 첫 실제 벤치마크 실행 (qwen2-vl-2b a8w4)

**Files:**
- Execute: `benchmark/run_benchmark.py`
- Output: `benchmark_results/` (자동 생성)

**Step 1: 벤치마크 실행 (리포트 + 차트 포함)**

```bash
python -m benchmark.run_benchmark --model qwen2-vl-2b --quant a8w4 --report --charts
```

Expected: 5축 측정값 출력 (TPS, TTFT, 메모리, 전력 — 실측 혹은 -1.0)

**Step 2: 결과 파일 확인**

```bash
ls -lh benchmark_results/
cat benchmark_results/*.md 2>/dev/null || cat benchmark_results/*.json 2>/dev/null
```

Expected: 결과 파일 존재

**Step 3: 측정값 기록**

아래 표를 채운다:
| 지표 | 측정값 |
|------|--------|
| TPS (tok/s) | ? |
| TTFT (ms) | ? |
| 메모리 (GB) | ? |
| 전력 (W) | ? |

---

### Task 3: hailo-gen-ai-model-zoo deb 내용 확인

**Files:**
- Read: `/home/siusiu/hailo-vlm-handover/hailo-gen-ai-model-zoo_5.2.0_arm64.deb`

**Step 1: deb 패키지 목록 확인 (압축 해제 없이)**

```bash
dpkg-deb --contents /home/siusiu/hailo-vlm-handover/hailo-gen-ai-model-zoo_5.2.0_arm64.deb | grep -i "\.hef\|vlm\|qwen\|llama\|moondream" | head -30
```

Expected: HEF 파일 목록 (있다면)

**Step 2: 전체 파일 목록 확인**

```bash
dpkg-deb --contents /home/siusiu/hailo-vlm-handover/hailo-gen-ai-model-zoo_5.2.0_arm64.deb | wc -l
dpkg-deb --contents /home/siusiu/hailo-vlm-handover/hailo-gen-ai-model-zoo_5.2.0_arm64.deb | grep "\.hef" | head -20
```

Expected: HEF 파일 개수와 경로

**Step 3: 추가 HEF 발견 시 복사**

```bash
# 발견된 HEF를 models/<model>/<quant>.hef 형식으로 복사
# 예: dpkg-deb --fsys-tarfile ... | tar -xf - --strip-components=N -C models/
```

---

### Task 4: README.md 벤치마크 테이블 업데이트

**Files:**
- Modify: `README.md`

**Step 1: 현재 README 벤치마크 섹션 확인**

현재 README에는 `-¹` 플레이스홀더가 있음. Task 2 실측값으로 교체.

**Step 2: 벤치마크 테이블 업데이트**

`## 벤치마크 결과` 섹션에 `### 실측 결과 (RPi5 + AI HAT+ 2)` 테이블 추가:

```markdown
### 실측 결과 (RPi5 + AI HAT+ 2, HailoRT 5.1.1)

| 모델 | 양자화 | TPS | TTFT (ms) | 메모리 (GB) | 전력 (W) | 측정일 |
|------|-------|-----|----------|------------|---------|--------|
| Qwen2-VL-2B | A8W4 | X.XX | XXX | X.X | X.X | 2026-05-06 |
```

**Step 3: 각주 업데이트**

`-1.0` 또는 미측정 값에 대한 안내 문구 추가.

**Step 4: 변경사항 커밋**

```bash
git add README.md
git commit -m "docs(readme): add real benchmark results for qwen2-vl-2b a8w4"
```

Expected: 커밋 성공

---

### Task 5: 프로젝트 스펙 §3.3 업데이트

**Files:**
- Modify: `../01-project-spec/` (경로 확인 후)

**Step 1: 스펙 파일 위치 확인**

```bash
ls ../01-project-spec/
grep -r "3.3\|benchmark\|TPS\|TTFT" ../01-project-spec/ | head -20
```

**Step 2: §3.3 실측 데이터 추가**

벤치마크 결과를 스펙 §3.3에 반영.

**Step 3: 커밋**

```bash
git add ../01-project-spec/
git commit -m "docs(spec): update §3.3 with real RPi5 benchmark results"
```

---

### Task 6: .learnings/ 기록

**Files:**
- Modify: `.learnings/done-tasks.md`
- Modify: `.learnings/LEARNINGS.md` (새로운 학습이 있을 경우)

**Step 1: done-tasks.md에 작업 이력 추가**

```markdown
### 2026-05-06: Qwen2-VL-2B 실제 벤치마크 실행 + README/spec 업데이트
- **작업 내용**: HEF 파일 확보 → 5축 벤치마크 실행 → 실측값으로 README/spec 업데이트
- **사용 스킬**: writing-plans, subagent-driven-development, verification-before-completion
- **결과**: 성공
- **소요 시간**: ~1시간
- **비고**: qwen2-vl-2b-instruct.hef 이미 프로젝트 루트에 존재 — Ubuntu DFC 없이 바로 실행 가능
```

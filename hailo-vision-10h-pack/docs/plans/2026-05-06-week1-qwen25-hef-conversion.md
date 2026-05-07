# Week 1: Qwen2.5-VL-3B HEF 변환 및 첫 실측 벤치마크

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Hailo DFC 환경으로 Qwen2.5-VL-3B HEF를 변환하고, RPi5에서 첫 실측 벤치마크를 실행한 뒤 README와 스펙 수치를 실제 데이터로 업데이트한다.

**Architecture:** 두 가지 실행 컨텍스트로 나뉜다. (A) RPi5에서 코드 작성·커밋, (B) Ubuntu 22.04 x86_64(Docker 포함)에서 실제 변환. 변환 결과 HEF는 scp로 RPi5에 복사 후 벤치마크 실행.

**Tech Stack:** Python 3.9, Hailo DFC 4.23, Docker (Ubuntu 22.04), HailoRT 4.23, pytest, hailo_platform

---

## 전제 조건 체크리스트

실행 전 아래 항목을 순서대로 확인한다.

```bash
# 1. HailoRT 드라이버 확인 (재부팅 후)
hailortcli fw-control identify
# 예상: Device Architecture: HAILO10H, Firmware Version: 5.1.1

# 2. Python 버전 확인
python3 --version
# 예상: Python 3.11.x (RPi OS Bookworm 기본)

# 3. 기존 테스트 전체 통과 확인
cd /home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack
python -m pytest tests/ -q
# 예상: 170 passed
```

---

## Task 1: (수동) 재부팅 + HailoRT 드라이버 확인

**컨텍스트:** RPi5 (사용자 직접 수행)

**배경:** 이전 세션에서 HailoRT 드라이버 소스(`hailo_ioctl_common.h`)의 버전 상수를 5.1.1로 패치하고 DKMS 재빌드했다. 재부팅 전까지 새 모듈이 로드되지 않는다.

**Step 1: 재부팅**
```bash
sudo reboot
```

**Step 2: 재부팅 후 드라이버 확인**
```bash
hailortcli fw-control identify
```
예상 출력:
```
Identifying board
Control Protocol Version: 2
Firmware Version: 5.1.1 (release,app,extended context switch buffer)
Board Name: Hailo-10H
Device Architecture: HAILO10H
```

**Step 3: hailo_platform Python 바인딩 확인**
```bash
python3 -c "import hailo_platform; print('hailo_platform OK:', hailo_platform.__version__)"
```
예상: `hailo_platform OK: 5.1.1`

> ⚠️ 드라이버 버전이 여전히 5.2.0으로 보이면 → DKMS 재설치 필요:
> ```bash
> sudo dkms install --force hailo1x_pci/5.1.1
> sudo modprobe -r hailo_pci && sudo modprobe hailo_pci
> ```

---

## Task 2: Dockerfile — DFC .whl 빌드 ARG 지원 추가

**컨텍스트:** RPi5 (코드 작업)

**Files:**
- Modify: `scripts/Dockerfile`
- Test: (Docker 빌드 시 수동 확인 — 유닛 테스트 없음)

**배경:** 현재 Dockerfile의 DFC 설치 부분이 주석처리되어 있어 Docker 이미지 빌드 후 DFC를 직접 설치해야 한다. `--build-arg` 로 .whl 경로를 전달하면 이미지 빌드 시 자동 설치된다.

**Step 1: Dockerfile 수정**

`scripts/Dockerfile` 의 주석 처리된 DFC 설치 블록을 ARG 기반으로 교체:

현재 (36~42번째 줄):
```dockerfile
# Hailo DFC 설치 안내
# hailo_dataflow_compiler*.whl 파일을 /workspace에 복사 후:
# RUN python3.9 -m pip install /workspace/hailo_dataflow_compiler*.whl
```

교체 내용 (COPY + ARG 방식):
```dockerfile
# Hailo DFC 설치 (선택적 — .whl 파일이 있을 때만 설치)
# 빌드: docker build --build-arg DFC_WHL=hailo_dataflow_compiler-4.23.0-py3-none-linux_x86_64.whl -t hailo-dfc-env .
ARG DFC_WHL=""
COPY scripts/requirements.txt /tmp/requirements.txt
RUN if [ -n "$DFC_WHL" ] && [ -f "/workspace/$DFC_WHL" ]; then \
        python3.9 -m pip install "/workspace/$DFC_WHL"; \
        echo "Hailo DFC 설치 완료: $DFC_WHL"; \
    else \
        echo "WARNING: DFC_WHL 미지정 또는 파일 없음 — DFC 없이 빌드"; \
    fi
```

**Step 2: docker-compose.yml에 build args 추가**

`scripts/docker-compose.yml` 의 converter 서비스에 args 추가:
```yaml
services:
  converter:
    build:
      context: ..
      dockerfile: scripts/Dockerfile
      args:
        - DFC_WHL=${DFC_WHL:-}
```

**Step 3: 빌드 테스트 (DFC 없이)**
```bash
cd /home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack
docker build -f scripts/Dockerfile -t hailo-dfc-env:test .
```
예상: `WARNING: DFC_WHL 미지정 또는 파일 없음 — DFC 없이 빌드` 출력 후 빌드 성공

**Step 4: 커밋**
```bash
git add scripts/Dockerfile scripts/docker-compose.yml
git commit -m "feat: Dockerfile에 DFC .whl ARG 빌드 지원 추가"
```

---

## Task 3: HEF 검증 스크립트 신규 생성

**컨텍스트:** RPi5 (코드 작업)

**Files:**
- Create: `scripts/verify_hef.py`
- Create: `tests/test_verify_hef.py`

**목적:** HEF 변환 완료 후 RPi5에서 파일이 정상인지 빠르게 확인하는 CLI 스크립트. hailo_platform 있으면 실제 로드, 없으면 파일 크기·존재만 확인.

**Step 1: 실패하는 테스트 작성**

파일: `tests/test_verify_hef.py`
```python
"""tests/test_verify_hef.py — HEF 검증 스크립트 단위 테스트."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from scripts.verify_hef import HefInfo, verify_hef_file, format_size


def test_verify_hef_file_not_found():
    """존재하지 않는 파일이면 FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        verify_hef_file("/nonexistent/model.hef")


def test_verify_hef_file_returns_hef_info(tmp_path):
    """HEF 파일이 존재하면 HefInfo 반환."""
    hef = tmp_path / "model.hef"
    hef.write_bytes(b"FAKE" * 1000)  # 4KB 더미

    info = verify_hef_file(str(hef))
    assert isinstance(info, HefInfo)
    assert info.path == str(hef)
    assert info.size_bytes == 4000
    assert info.exists is True


def test_verify_hef_info_has_hailo_platform_flag(tmp_path):
    """HefInfo에는 hailo_platform 사용 가능 여부가 있어야 한다."""
    hef = tmp_path / "model.hef"
    hef.write_bytes(b"FAKE")
    info = verify_hef_file(str(hef))
    assert hasattr(info, "hailo_loaded")
    assert isinstance(info.hailo_loaded, bool)


def test_format_size_bytes():
    assert format_size(512) == "512 B"


def test_format_size_kilobytes():
    assert format_size(2048) == "2.0 KB"


def test_format_size_megabytes():
    assert format_size(1024 * 1024 * 3) == "3.0 MB"


def test_format_size_gigabytes():
    assert format_size(1024 ** 3 * 3) == "3.0 GB"
```

**Step 2: 실패 확인**
```bash
python -m pytest tests/test_verify_hef.py -v
```
예상: `ModuleNotFoundError: No module named 'scripts.verify_hef'`

**Step 3: 구현 작성**

파일: `scripts/verify_hef.py`
```python
"""
HEF 파일 검증 스크립트

사용법:
  python scripts/verify_hef.py models/qwen2.5-vl-3b/int8.hef
  python scripts/verify_hef.py models/qwen2.5-vl-3b/a8w4.hef --verbose

hailo_platform 설치 시 실제 HEF 로드, 미설치 시 파일 크기/존재만 확인.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class HefInfo:
    path: str
    size_bytes: int
    exists: bool
    hailo_loaded: bool = False
    network_names: list[str] = field(default_factory=list)
    input_shapes: list[tuple] = field(default_factory=list)
    error: str = ""


def format_size(size_bytes: int) -> str:
    """바이트를 사람이 읽기 쉬운 단위로 변환."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / 1024 ** 2:.1f} MB"
    else:
        return f"{size_bytes / 1024 ** 3:.1f} GB"


def verify_hef_file(hef_path: str) -> HefInfo:
    """HEF 파일 검증. hailo_platform 있으면 실제 로드, 없으면 파일 정보만 반환.

    Args:
        hef_path: HEF 파일 경로

    Returns:
        HefInfo 객체

    Raises:
        FileNotFoundError: 파일이 존재하지 않을 때
    """
    p = Path(hef_path)
    if not p.exists():
        raise FileNotFoundError(f"HEF 파일 없음: {hef_path}")

    info = HefInfo(
        path=str(p.resolve()),
        size_bytes=p.stat().st_size,
        exists=True,
    )

    try:
        from hailo_platform import HEF
        hef = HEF(hef_path)
        info.hailo_loaded = True
        info.network_names = hef.get_network_group_names()
        for ng_name in info.network_names[:1]:  # 첫 번째 네트워크만
            try:
                infos = hef.get_input_vstream_infos(ng_name)
                info.input_shapes = [tuple(i.shape) for i in infos]
            except Exception:
                pass
    except ImportError:
        info.hailo_loaded = False
        info.error = "hailo_platform 미설치 — 파일 정보만 확인"
    except Exception as exc:
        info.hailo_loaded = False
        info.error = f"HEF 로드 오류: {exc}"

    return info


def main():
    parser = argparse.ArgumentParser(description="HEF 파일 검증")
    parser.add_argument("hef_path", help="검증할 HEF 파일 경로")
    parser.add_argument("--verbose", "-v", action="store_true", help="상세 출력")
    args = parser.parse_args()

    try:
        info = verify_hef_file(args.hef_path)
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        raise SystemExit(1)

    print(f"HEF 파일: {info.path}")
    print(f"  크기: {format_size(info.size_bytes)}")
    print(f"  존재: {'✅' if info.exists else '❌'}")
    print(f"  Hailo 로드: {'✅' if info.hailo_loaded else f'⚠️  {info.error}'}")

    if info.hailo_loaded and args.verbose:
        print(f"  네트워크: {info.network_names}")
        print(f"  입력 shape: {info.input_shapes}")

    if info.hailo_loaded:
        print("\n✅ HEF 검증 성공 — 배치 가능")
    elif info.exists:
        print(f"\n⚠️  파일 존재하나 Hailo 로드 불가 ({info.error})")
    else:
        print("\n❌ HEF 파일 없음")


if __name__ == "__main__":
    main()
```

**Step 4: 테스트 통과 확인**
```bash
python -m pytest tests/test_verify_hef.py -v
```
예상: `7 passed`

**Step 5: 전체 테스트 회귀 확인**
```bash
python -m pytest tests/ -q
```
예상: `177 passed` (170 + 7)

**Step 6: 커밋**
```bash
git add scripts/verify_hef.py tests/test_verify_hef.py
git commit -m "feat: HEF 검증 스크립트 추가 (verify_hef.py)"
```

---

## Task 4: (Ubuntu x86_64) DFC .whl 다운로드 + Docker 이미지 빌드

**컨텍스트:** Ubuntu 22.04 PC 또는 Docker 지원 x86_64 머신

> ⚠️ 이 Task는 사용자가 Ubuntu x86_64 환경에서 직접 수행한다. Raspberry Pi(ARM)에서는 불가.

**Step 1: DFC .whl 다운로드**

Hailo Developer Zone에 로그인 후 다운로드:
- URL: https://hailo.ai/developer-zone/software-downloads/
- 파일명: `hailo_dataflow_compiler-4.23.0-py3-none-linux_x86_64.whl` (또는 최신 버전)
- 저장 위치: 프로젝트 루트 (`.gitignore`에 포함됨)

```bash
# 다운로드 후 위치 확인
ls -lh hailo_dataflow_compiler-*.whl
```

**Step 2: Docker 이미지 빌드 (DFC 포함)**
```bash
cd /path/to/hailo-vision-10h-pack

# DFC .whl을 ARG로 전달하여 빌드
docker build \
  --build-arg DFC_WHL=hailo_dataflow_compiler-4.23.0-py3-none-linux_x86_64.whl \
  -f scripts/Dockerfile \
  -t hailo-dfc-env:dfc \
  .
```
예상: `Hailo DFC 설치 완료: hailo_dataflow_compiler-4.23.0-py3-none-linux_x86_64.whl`

**Step 3: DFC 설치 확인**
```bash
docker run --rm hailo-dfc-env:dfc python3.9 -c "import hailo_sdk_client; print('DFC OK')"
```
예상: `DFC OK`

---

## Task 5: (Ubuntu x86_64) Qwen2.5-VL-3B HEF 변환 실행

**컨텍스트:** Ubuntu x86_64 (Docker)

**Step 1: INT8 양자화 변환 (정확도 우선)**
```bash
# HuggingFace 캐시 마운트로 재다운로드 방지
docker run --rm \
  -v $(pwd):/workspace \
  -v ~/.cache/huggingface:/root/.cache/huggingface \
  -e PYTHONPATH=/workspace \
  hailo-dfc-env:dfc \
  python3.9 scripts/convert_qwen25_vl_3b.py --quant int8

# 완료 후 파일 확인
ls -lh models/qwen2.5-vl-3b/
```
예상 소요 시간: 30~90분 (RAM 32GB 권장)

**Step 2: A8W4 양자화 변환 (속도 우선, 공식 양자화)**
```bash
docker run --rm \
  -v $(pwd):/workspace \
  -v ~/.cache/huggingface:/root/.cache/huggingface \
  -e PYTHONPATH=/workspace \
  hailo-dfc-env:dfc \
  python3.9 scripts/convert_qwen25_vl_3b.py --quant a8w4
```

**Step 3: 생성된 HEF 크기 확인**
```bash
find models/qwen2.5-vl-3b -name "*.hef" -exec ls -lh {} \;
```
예상:
```
-rw-r--r-- 1 user user 3.4G models/qwen2.5-vl-3b/int8.hef
-rw-r--r-- 1 user user 2.1G models/qwen2.5-vl-3b/a8w4.hef
```
(또는 decoder_model.hef, encoder_model.hef 등 다중 파일)

---

## Task 6: (RPi5) HEF 복사 + 첫 실측 벤치마크

**컨텍스트:** RPi5

**Step 1: Ubuntu → RPi5로 HEF 파일 복사**
```bash
# Ubuntu 머신에서 실행
scp models/qwen2.5-vl-3b/*.hef pi@<RPI_IP>:~/hailo-vlm-handover/hailo-vision-10h-pack/models/qwen2.5-vl-3b/

# 또는 rsync (대용량 권장)
rsync -avz --progress models/qwen2.5-vl-3b/ pi@<RPI_IP>:~/hailo-vlm-handover/hailo-vision-10h-pack/models/qwen2.5-vl-3b/
```

**Step 2: HEF 검증 (RPi5에서)**
```bash
cd /home/siusiu/hailo-vlm-handover/hailo-vision-10h-pack

# 검증 스크립트 실행 (Task 3에서 생성)
python scripts/verify_hef.py models/qwen2.5-vl-3b/int8.hef --verbose
```
예상:
```
HEF 파일: /home/siusiu/.../models/qwen2.5-vl-3b/int8.hef
  크기: 3.4 GB
  존재: ✅
  Hailo 로드: ✅
  네트워크: ['qwen2.5_vl_3b']
  입력 shape: [(1, 224, 224, 3)]

✅ HEF 검증 성공 — 배치 가능
```

**Step 3: 벤치마크 실행**
```bash
# INT8 벤치마크 (5축 실측)
python -m benchmark.run_benchmark \
  --model qwen2.5-vl-3b \
  --quant int8 \
  --report

# A8W4 벤치마크
python -m benchmark.run_benchmark \
  --model qwen2.5-vl-3b \
  --quant a8w4 \
  --report
```

**Step 4: 결과 확인**
```bash
ls benchmark/results/
# qwen2.5-vl-3b_int8_*.csv
# qwen2.5-vl-3b_a8w4_*.csv
# report_*.md
```

**Step 5: 수치 기록** — 아래 형식으로 실측값 메모

| 항목 | INT8 | A8W4 |
|------|------|------|
| TPS (tok/s) | ___ | ___ |
| TTFT-텍스트 (ms) | ___ | ___ |
| TTFT-이미지 (ms) | ___ | ___ |
| 메모리 (GB) | ___ | ___ |
| 전력 (W) | ___ | ___ |

---

## Task 7: README.md + 스펙 §3.3 실측 수치 업데이트

**컨텍스트:** RPi5 (실측 완료 후)

**Files:**
- Modify: `README.md` (벤치마크 결과 표)
- Modify: `01-project-spec/hailo-vision-10h-pack-spec.md` (§3.3)

**Step 1: README.md 벤치마크 표 업데이트**

`README.md` 의 "벤치마크 결과" 섹션에서 아래 행을 실측값으로 교체:
```markdown
| Qwen2.5-VL-3B | A8W4 | **[실측 TPS] tok/s** | **[실측 이미지 TTFT]** | [실측 텍스트 TTFT] | ~[실측 GB]GB | Apache 2.0 |
```

각주도 업데이트:
```markdown
¹ 측정 예정
→ (실측 완료 후 삭제 또는 "실측값" 표기로 변경)
```

**Step 2: 스펙 §3.3 업데이트**

`01-project-spec/hailo-vision-10h-pack-spec.md` §3.3:
```markdown
**Qwen2.5-VL-3B** (최신 공식 — 실측):
- **TPS:** [실측] tok/s  
- **Text TTFT:** [실측]s  
- **Image TTFT:** [실측]s  
- **양자화:** INT8 / A8W4
```

**Step 3: 변경사항 커밋**
```bash
git add README.md
git add 01-project-spec/hailo-vision-10h-pack-spec.md
git commit -m "docs: Qwen2.5-VL-3B 실측 벤치마크 수치 업데이트"
```

---

## 전체 실행 순서 요약

```
[오늘 — RPi5에서]
  Task 1: sudo reboot → hailortcli 확인
  Task 2: Dockerfile DFC ARG 추가 (코드 작업)
  Task 3: verify_hef.py 작성 + 테스트 (코드 작업)

[Ubuntu x86_64 환경 준비 후]
  Task 4: DFC .whl 다운로드 + Docker 빌드
  Task 5: Qwen2.5-VL-3B HEF 변환 (30~90분)

[HEF 파일 복사 후 — RPi5에서]
  Task 6: HEF 검증 + 첫 실측 벤치마크
  Task 7: README + 스펙 수치 업데이트
```

---

## 실패 대응 (Fallback)

| 상황 | 대응 |
|------|------|
| Hailo Model Zoo에 Qwen2.5-VL-3B HEF가 공식 제공되는 경우 | 직접 변환 불필요 — 다운로드 후 Task 6으로 바로 이동 |
| DFC 변환 중 OOM (메모리 부족) | `--max-seq-len 1024` 로 줄여서 재시도 |
| DFC 변환 실패 (Python/OS 미지원) | 공식 Hailo Model Zoo HEF 사용 (Qwen2-VL-2B A8W4는 이미 배치됨) |
| HEF 변환 결과 다중 파일 (encoder/decoder) | `find_hef_for_benchmark()` 중첩 구조 자동 탐색 지원 — 이미 구현됨 |
| hailo_platform import 오류 (드라이버 버전) | Task 1의 DKMS 재설치 절차 반복 |

---

*Plan saved: 2026-05-06*  
*Week 1~2 목표: Qwen2.5-VL-3B HEF 변환 + 첫 실측 수치 확보*

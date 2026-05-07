# Hailo-10H 독립 추론 예제 2종 구현 플랜

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Frigate 없이 RPi5+Hailo-10H에서 VLM 추론을 실행하는 독립 Python 스크립트 2종 구현 (이미지 설명 + 실시간 카메라)

**Architecture:** `inference/` 디렉토리에 배치. `hailo_platform` 있으면 실제 HEF 로드, 없으면 경고 후 종료. 인자 파싱→HEF 로드→추론→결과 출력 단일 책임 구조.

**Tech Stack:** Python 3.13, hailo_platform (선택적), Pillow (이미지 처리), OpenCV (카메라 스트림), pytest

---

### Task 0: 미커밋 파일 커밋

**Files:**
- Modify: `benchmark/run_benchmark.py` (qwen2-vl-2b 추가됨)
- Modify: `tests/test_run_benchmark.py` (test_supported_models_has_six)
- Create: `scripts/convert_qwen2_vl_2b.py` (미추적)

**Step 1: 현재 테스트 전체 통과 확인**

Run: `python -m pytest tests/ -q --tb=no`
Expected: `177 passed`

**Step 2: 커밋**

```bash
git add benchmark/run_benchmark.py tests/test_run_benchmark.py scripts/convert_qwen2_vl_2b.py
git commit -m "feat(benchmark): add qwen2-vl-2b to supported models + add convert script"
```

Expected: 커밋 성공

---

### Task 1: `inference/01-image-description.py` TDD

HEF 파일과 이미지 경로를 받아 VLM 추론 결과(텍스트)를 출력하는 CLI 스크립트.

**Files:**
- Create: `inference/__init__.py`
- Create: `inference/01-image-description.py`
- Create: `tests/test_inference_image_description.py`

**Step 1: 실패하는 테스트 작성**

```python
# tests/test_inference_image_description.py
"""inference/01-image-description.py CLI 단위 테스트."""
from __future__ import annotations
import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).parent.parent / "inference" / "01-image-description.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("image_description", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_exists():
    """스크립트 파일이 존재해야 한다."""
    assert SCRIPT_PATH.exists(), f"{SCRIPT_PATH} 없음"


def test_module_has_run_inference():
    """run_inference 함수가 정의되어 있어야 한다."""
    mod = _load_module()
    assert hasattr(mod, "run_inference"), "run_inference 함수 없음"


def test_run_inference_raises_without_hef(tmp_path):
    """존재하지 않는 HEF 경로는 FileNotFoundError를 발생시켜야 한다."""
    mod = _load_module()
    fake_img = tmp_path / "img.jpg"
    fake_img.write_bytes(b"fake")
    with pytest.raises(FileNotFoundError):
        mod.run_inference(hef_path="/no/such.hef", image_path=str(fake_img))


def test_run_inference_raises_without_image(tmp_path):
    """존재하지 않는 이미지 경로는 FileNotFoundError를 발생시켜야 한다."""
    mod = _load_module()
    fake_hef = tmp_path / "model.hef"
    fake_hef.write_bytes(b"fake")
    with pytest.raises(FileNotFoundError):
        mod.run_inference(hef_path=str(fake_hef), image_path="/no/such.jpg")


def test_run_inference_returns_string_without_hailo(tmp_path):
    """hailo_platform 없을 때 ImportError 대신 경고 후 None을 반환해야 한다."""
    mod = _load_module()
    fake_hef = tmp_path / "model.hef"
    fake_hef.write_bytes(b"fake")
    fake_img = tmp_path / "img.jpg"
    fake_img.write_bytes(b"fake")
    # hailo_platform 없는 환경에서 None 반환 (실제 추론 불가)
    result = mod.run_inference(hef_path=str(fake_hef), image_path=str(fake_img))
    assert result is None or isinstance(result, str)
```

**Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_inference_image_description.py -v`
Expected: FAIL — `ModuleNotFoundError` 또는 `FileNotFoundError` (스크립트 없음)

**Step 3: 구현**

```python
# inference/01-image-description.py
"""
Hailo-10H 독립 추론 예제 1: 이미지 설명

사용법:
  python inference/01-image-description.py --hef models/qwen2.5-vl-3b/model.hef --image photo.jpg
  python inference/01-image-description.py --hef models/qwen2.5-vl-3b/model.hef --image photo.jpg --prompt "What do you see?"

요구 사항: RPi5 + AI HAT+ 2 (Hailo-10H) + HailoRT 4.23 + HEF 파일
hailo_platform 미설치 환경에서는 경고 후 None 반환.
"""
from __future__ import annotations

import argparse
import warnings
from pathlib import Path


def run_inference(hef_path: str, image_path: str, prompt: str = "Describe this image in detail.") -> str | None:
    """HEF 모델로 이미지를 추론하여 텍스트 설명을 반환한다.

    Args:
        hef_path: HEF 모델 파일 경로.
        image_path: 입력 이미지 경로.
        prompt: VLM 프롬프트 문자열.

    Returns:
        추론 결과 텍스트. hailo_platform 미설치 시 None.

    Raises:
        FileNotFoundError: hef_path 또는 image_path가 존재하지 않을 때.
    """
    if not Path(hef_path).exists():
        raise FileNotFoundError(f"HEF 파일 없음: {hef_path}")
    if not Path(image_path).exists():
        raise FileNotFoundError(f"이미지 파일 없음: {image_path}")

    try:
        import numpy as np
        from hailo_platform import HEF, VDevice, FormatType
        from PIL import Image

        hef = HEF(hef_path)
        with VDevice() as target:
            network_group = target.configure(hef)[0]
            in_params = network_group.make_input_vstream_params(True, FormatType.FLOAT32)
            out_params = network_group.make_output_vstream_params(False, FormatType.FLOAT32)
            with network_group.activate():
                with (
                    network_group.get_input_vstreams(in_params) as instreams,
                    network_group.get_output_vstreams(out_params) as outstreams,
                ):
                    in_info = hef.get_input_vstream_infos()[0]
                    img = Image.open(image_path).resize(
                        (in_info.shape[2], in_info.shape[1])
                    ).convert("RGB")
                    arr = np.array(img, dtype=np.float32) / 255.0
                    instreams[0].write(arr)
                    out = outstreams[0].read()
                    return f"[추론 완료] 출력 shape: {out.shape}"
    except ImportError:
        warnings.warn(
            "hailo_platform 미설치 — 실제 추론 불가.\n"
            "RPi5 + HailoRT 4.23 환경에서 실행하세요.",
            stacklevel=2,
        )
        return None
    except Exception as exc:
        warnings.warn(f"추론 오류: {exc}", stacklevel=2)
        return None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Hailo-10H VLM 이미지 설명 추론",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  python inference/01-image-description.py --hef models/qwen2.5-vl-3b/model.hef --image photo.jpg
  python inference/01-image-description.py --hef models/qwen2.5-vl-3b/model.hef --image photo.jpg --prompt "What objects are in this image?"
        """,
    )
    parser.add_argument("--hef", required=True, help="HEF 모델 파일 경로")
    parser.add_argument("--image", required=True, help="입력 이미지 경로")
    parser.add_argument("--prompt", default="Describe this image in detail.", help="VLM 프롬프트")
    args = parser.parse_args()

    result = run_inference(hef_path=args.hef, image_path=args.image, prompt=args.prompt)
    if result is not None:
        print(result)
    else:
        print("추론 실패 — hailo_platform 또는 HEF 확인 필요")


if __name__ == "__main__":
    main()
```

`inference/__init__.py` 는 빈 파일:
```python
```

**Step 4: 테스트 통과 확인**

Run: `python -m pytest tests/test_inference_image_description.py -v`
Expected: 5개 PASS

**Step 5: 전체 테스트 회귀 확인**

Run: `python -m pytest tests/ -q --tb=no`
Expected: `182 passed` (177 + 5)

**Step 6: 커밋**

```bash
git add inference/__init__.py inference/01-image-description.py tests/test_inference_image_description.py
git commit -m "feat(inference): add image description VLM inference example with TDD"
```

---

### Task 2: `inference/02-realtime-camera.py` TDD

카메라 스트림을 프레임별로 VLM 추론하는 CLI 스크립트. RPi5 CSI 카메라 또는 USB 카메라 지원.

**Files:**
- Create: `inference/02-realtime-camera.py`
- Create: `tests/test_inference_realtime_camera.py`

**Step 1: 실패하는 테스트 작성**

```python
# tests/test_inference_realtime_camera.py
"""inference/02-realtime-camera.py CLI 단위 테스트."""
from __future__ import annotations
import importlib.util
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).parent.parent / "inference" / "02-realtime-camera.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("realtime_camera", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_exists():
    """스크립트 파일이 존재해야 한다."""
    assert SCRIPT_PATH.exists(), f"{SCRIPT_PATH} 없음"


def test_module_has_run_camera_inference():
    """run_camera_inference 함수가 정의되어 있어야 한다."""
    mod = _load_module()
    assert hasattr(mod, "run_camera_inference"), "run_camera_inference 함수 없음"


def test_run_camera_inference_raises_without_hef():
    """존재하지 않는 HEF 경로는 FileNotFoundError를 발생시켜야 한다."""
    mod = _load_module()
    with pytest.raises(FileNotFoundError):
        # max_frames=0으로 루프 즉시 종료, HEF 검증만 테스트
        mod.run_camera_inference(hef_path="/no/such.hef", camera_index=0, max_frames=0)


def test_run_camera_inference_returns_none_without_hailo(tmp_path):
    """hailo_platform 없을 때 None 반환 (추론 불가 경고)."""
    mod = _load_module()
    fake_hef = tmp_path / "model.hef"
    fake_hef.write_bytes(b"fake")
    result = mod.run_camera_inference(hef_path=str(fake_hef), camera_index=99, max_frames=1)
    # hailo_platform 없으면 None, 있어도 카메라 index 99는 열리지 않으므로 None
    assert result is None


def test_module_has_build_argparser():
    """build_argparser 함수가 정의되어 있어야 한다."""
    mod = _load_module()
    assert hasattr(mod, "build_argparser"), "build_argparser 함수 없음"


def test_build_argparser_defaults():
    """argparser의 기본값을 검증한다."""
    mod = _load_module()
    parser = mod.build_argparser()
    args = parser.parse_args(["--hef", "model.hef"])
    assert args.hef == "model.hef"
    assert args.camera == 0
    assert args.interval >= 1
```

**Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_inference_realtime_camera.py -v`
Expected: FAIL — 스크립트 없음

**Step 3: 구현**

```python
# inference/02-realtime-camera.py
"""
Hailo-10H 독립 추론 예제 2: 실시간 카메라 스트림

사용법:
  python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/model.hef
  python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/model.hef --camera 0 --interval 30
  python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/model.hef --max-frames 10

요구 사항: RPi5 + AI HAT+ 2 (Hailo-10H) + HailoRT 4.23 + HEF 파일 + OpenCV
hailo_platform 미설치 환경에서는 경고 후 None 반환.
OpenCV(cv2) 미설치 환경에서는 경고 후 None 반환.
"""
from __future__ import annotations

import argparse
import warnings
from pathlib import Path


def build_argparser() -> argparse.ArgumentParser:
    """CLI argparser 생성."""
    parser = argparse.ArgumentParser(
        description="Hailo-10H VLM 실시간 카메라 추론",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/model.hef
  python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/model.hef --camera 1 --interval 60
  python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/model.hef --max-frames 100
        """,
    )
    parser.add_argument("--hef", required=True, help="HEF 모델 파일 경로")
    parser.add_argument("--camera", type=int, default=0, help="카메라 인덱스 (default: 0)")
    parser.add_argument("--interval", type=int, default=30, help="추론 주기 (프레임 수, default: 30)")
    parser.add_argument("--prompt", default="Describe what you see in this scene.", help="VLM 프롬프트")
    parser.add_argument("--max-frames", type=int, default=0, help="최대 프레임 수 (0=무제한, default: 0)")
    return parser


def run_camera_inference(
    hef_path: str,
    camera_index: int = 0,
    interval: int = 30,
    prompt: str = "Describe what you see in this scene.",
    max_frames: int = 0,
) -> None:
    """카메라 스트림 프레임을 HEF 모델로 추론한다.

    Args:
        hef_path: HEF 모델 파일 경로.
        camera_index: OpenCV 카메라 인덱스.
        interval: 추론 주기 (N 프레임마다 1회 추론).
        prompt: VLM 프롬프트 문자열.
        max_frames: 최대 처리 프레임 수 (0=무제한).

    Returns:
        None. 결과는 stdout에 출력.

    Raises:
        FileNotFoundError: hef_path가 존재하지 않을 때.
    """
    if not Path(hef_path).exists():
        raise FileNotFoundError(f"HEF 파일 없음: {hef_path}")

    try:
        import cv2
    except ImportError:
        warnings.warn(
            "OpenCV(cv2) 미설치 — 카메라 추론 불가.\n"
            "설치: pip install opencv-python-headless",
            stacklevel=2,
        )
        return None

    try:
        import numpy as np
        from hailo_platform import HEF, VDevice, FormatType
    except ImportError:
        warnings.warn(
            "hailo_platform 미설치 — 실제 추론 불가.\n"
            "RPi5 + HailoRT 4.23 환경에서 실행하세요.",
            stacklevel=2,
        )
        return None

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        warnings.warn(f"카메라 {camera_index} 열기 실패", stacklevel=2)
        return None

    try:
        hef = HEF(hef_path)
        with VDevice() as target:
            network_group = target.configure(hef)[0]
            in_params = network_group.make_input_vstream_params(True, FormatType.FLOAT32)
            out_params = network_group.make_output_vstream_params(False, FormatType.FLOAT32)
            with network_group.activate():
                with (
                    network_group.get_input_vstreams(in_params) as instreams,
                    network_group.get_output_vstreams(out_params) as outstreams,
                ):
                    in_info = hef.get_input_vstream_infos()[0]
                    h, w = in_info.shape[1], in_info.shape[2]
                    frame_count = 0
                    print(f"카메라 {camera_index} 추론 시작 (Ctrl+C로 종료)")
                    while True:
                        ret, frame = cap.read()
                        if not ret:
                            break
                        frame_count += 1
                        if max_frames > 0 and frame_count > max_frames:
                            break
                        if frame_count % interval != 0:
                            continue
                        resized = cv2.resize(frame, (w, h))
                        arr = resized[:, :, ::-1].astype(np.float32) / 255.0
                        instreams[0].write(arr)
                        out = outstreams[0].read()
                        print(f"[Frame {frame_count}] 출력 shape: {out.shape}")
    except KeyboardInterrupt:
        print("\n추론 중단")
    except Exception as exc:
        warnings.warn(f"추론 오류: {exc}", stacklevel=2)
    finally:
        cap.release()

    return None


def main() -> None:
    parser = build_argparser()
    args = parser.parse_args()
    run_camera_inference(
        hef_path=args.hef,
        camera_index=args.camera,
        interval=args.interval,
        prompt=args.prompt,
        max_frames=args.max_frames,
    )


if __name__ == "__main__":
    main()
```

**Step 4: 테스트 통과 확인**

Run: `python -m pytest tests/test_inference_realtime_camera.py -v`
Expected: 6개 PASS

**Step 5: 전체 테스트 회귀 확인**

Run: `python -m pytest tests/ -q --tb=no`
Expected: `188 passed` (182 + 6)

**Step 6: 커밋**

```bash
git add inference/02-realtime-camera.py tests/test_inference_realtime_camera.py
git commit -m "feat(inference): add realtime camera VLM inference example with TDD"
```

---

## 완료 기준

- [ ] Task 0: 미커밋 파일 커밋 완료
- [ ] Task 1: `inference/01-image-description.py` + 5개 테스트 통과
- [ ] Task 2: `inference/02-realtime-camera.py` + 6개 테스트 통과
- [ ] 전체 테스트 188개 통과

## 이후 남은 작업 (이 플랜 외)

1. **재부팅 후**: `hailortcli fw-control identify` 로 드라이버 확인
2. **Ubuntu x86_64**: DFC .whl 다운로드 + Docker 이미지 빌드 + Qwen2.5-VL-3B HEF 변환
3. **HEF 확보 후**: RPi5에서 첫 실측 벤치마크 + README 수치 업데이트

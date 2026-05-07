"""
Hailo-10H 독립 추론 예제 2: 실시간 카메라 스트림

사용법:
  python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/model.hef
  python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/model.hef --camera 0 --interval 30
  python inference/02-realtime-camera.py --hef models/qwen2.5-vl-3b/model.hef --max-frames 100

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
    parser.add_argument(
        "--interval", type=int, default=30, help="추론 주기 (프레임 수, default: 30)"
    )
    parser.add_argument(
        "--prompt",
        default="Describe what you see in this scene.",
        help="VLM 프롬프트",
    )
    parser.add_argument(
        "--max-frames", type=int, default=0, help="최대 프레임 수 (0=무제한, default: 0)"
    )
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

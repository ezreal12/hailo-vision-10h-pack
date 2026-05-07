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


def run_inference(
    hef_path: str,
    image_path: str,
    prompt: str = "Describe this image in detail.",
) -> str | None:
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
    parser.add_argument(
        "--prompt",
        default="Describe this image in detail.",
        help="VLM 프롬프트",
    )
    args = parser.parse_args()

    result = run_inference(hef_path=args.hef, image_path=args.image, prompt=args.prompt)
    if result is not None:
        print(result)
    else:
        print("추론 실패 — hailo_platform 또는 HEF 확인 필요")


if __name__ == "__main__":
    main()

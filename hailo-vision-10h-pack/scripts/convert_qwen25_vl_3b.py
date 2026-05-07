"""
Qwen2.5-VL-3B → HEF 변환 스크립트

파이프라인:
  1. HuggingFace에서 모델 다운로드
  2. ONNX 내보내기 (optimum-cli) — 다중 파일 출력 지원
  3. Hailo DFC로 HEF 컴파일 (각 ONNX 파일 개별 컴파일)

사용법:
  python scripts/convert_qwen25_vl_3b.py --quant int8
  python scripts/convert_qwen25_vl_3b.py --quant w4a16
  python scripts/convert_qwen25_vl_3b.py --quant a8w4

주의: Hailo DFC 환경 (Ubuntu 22.04, Python 3.9) 필수
  설치: https://hailo.ai/developer-zone/software-downloads/

참고: optimum-cli는 VLM 모델에서 여러 ONNX 파일을 생성합니다:
  - encoder_model.onnx
  - decoder_model.onnx
  - decoder_model_merged.onnx 등
  이 스크립트는 이 모든 파일을 개별적으로 HEF 컴파일합니다.
"""
import argparse
import subprocess
from pathlib import Path

MODEL_ID = "Qwen/Qwen2.5-VL-3B-Instruct"
OUTPUT_DIR = "models/qwen2.5-vl-3b"
SUPPORTED_QUANTS = ["int8", "w4a16", "a8w4"]


def build_export_config(quant: str, max_seq_len: int = 2048) -> dict:
    """ONNX 내보내기 설정 생성."""
    return {
        "model_id": MODEL_ID,
        "quantization": quant,
        "max_seq_len": max_seq_len,
        "vision_tokens_per_frame": 144,
        "task": "image-text-to-text",
        "output_dir": OUTPUT_DIR,
    }


def find_onnx_outputs(onnx_dir: str) -> list[str]:
    """ONNX 출력 디렉토리에서 모든 .onnx 파일 경로 반환.

    optimum-cli는 VLM 모델에서 단일 model.onnx 대신 여러 ONNX 파일을 생성할 수 있음.
    이 함수는 해당 디렉토리의 모든 .onnx 파일을 정렬된 순서로 반환.

    Args:
        onnx_dir: ONNX 파일들이 있는 디렉토리 경로

    Returns:
        .onnx 파일 절대 경로 목록 (정렬됨)

    Raises:
        FileNotFoundError: 디렉토리에 .onnx 파일이 없을 때
    """
    paths = sorted(str(p) for p in Path(onnx_dir).glob("*.onnx"))
    if not paths:
        raise FileNotFoundError(f"ONNX 파일 없음: {onnx_dir}")
    return paths


def validate_onnx_output(onnx_path: str) -> None:
    """ONNX 출력 파일 유효성 검사."""
    if not Path(onnx_path).exists():
        raise FileNotFoundError(f"ONNX 파일 없음: {onnx_path}")
    import onnx
    model = onnx.load(onnx_path)
    onnx.checker.check_model(model)
    print(f"ONNX 검증 완료: {onnx_path}")


def export_to_onnx(config: dict) -> list[str]:
    """optimum-cli로 ONNX 내보내기. 생성된 .onnx 파일 경로 목록 반환.

    VLM 모델은 여러 ONNX 파일을 생성할 수 있습니다 (encoder, decoder 등).
    이 함수는 생성된 모든 .onnx 파일 경로를 반환합니다.

    Args:
        config: build_export_config()로 생성된 설정 딕셔너리

    Returns:
        생성된 .onnx 파일 경로 목록
    """
    out_path = Path(config["output_dir"]) / "onnx"
    out_path.mkdir(parents=True, exist_ok=True)

    cmd = [
        "optimum-cli", "export", "onnx",
        "--model", config["model_id"],
        "--task", config["task"],
        "--sequence_length", str(config["max_seq_len"]),
        str(out_path),
    ]
    print(f"ONNX 내보내기 중...\n  {' '.join(cmd)}")
    subprocess.run(cmd, check=True)

    return find_onnx_outputs(str(out_path))


def compile_to_hef(onnx_files: "list[str] | str", quant: str, output_dir: str) -> list[str]:
    """Hailo DFC로 HEF 컴파일. 복수 ONNX 파일 지원.

    각 ONNX 파일을 개별 서브디렉토리에 컴파일합니다.
    하위 호환성을 위해 단일 경로 문자열도 허용합니다.

    DFC 미설치 시 RuntimeError 발생.
    설치: https://hailo.ai/developer-zone/software-downloads/
    요구사항: Ubuntu 20.04/22.04, Python 3.9

    Args:
        onnx_files: ONNX 파일 경로 목록 또는 단일 경로 문자열
        quant: 양자화 방식 (int8, w4a16, a8w4)
        output_dir: HEF 출력 최상위 디렉토리

    Returns:
        생성된 .hef 파일 경로 목록
    """
    if isinstance(onnx_files, str):
        onnx_files = [onnx_files]  # 하위 호환성

    result = subprocess.run(["hailo", "--version"], capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(
            "Hailo DFC 미설치.\n"
            "설치: https://hailo.ai/developer-zone/software-downloads/\n"
            "요구사항: Ubuntu 20.04/22.04, Python 3.9"
        )

    hef_paths = []
    for onnx_path in onnx_files:
        stem = Path(onnx_path).stem
        out_dir = Path(output_dir) / stem
        out_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            "hailo", "compile",
            "--hw-arch", "hailo10h",
            "--ckpt", onnx_path,
            "--use-random-calib-set",
            f"--quantization={quant}",
            "--output-dir", str(out_dir),
        ]
        print(f"HEF 컴파일 중 ({stem})...\n  {' '.join(cmd)}")
        subprocess.run(cmd, check=True)
        hef_paths.append(str(out_dir / f"{stem}.hef"))

    return hef_paths


def main():
    parser = argparse.ArgumentParser(
        description="Qwen2.5-VL-3B → HEF 변환",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  python scripts/convert_qwen25_vl_3b.py --quant int8
  python scripts/convert_qwen25_vl_3b.py --quant w4a16 --max-seq-len 4096
  python scripts/convert_qwen25_vl_3b.py --quant a8w4 --skip-onnx
        """,
    )
    parser.add_argument("--quant", choices=SUPPORTED_QUANTS, default="int8",
                        help="양자화 방식 (default: int8)")
    parser.add_argument("--max-seq-len", type=int, default=2048,
                        help="최대 시퀀스 길이 (default: 2048)")
    parser.add_argument("--skip-onnx", action="store_true",
                        help="ONNX 변환 건너뛰기 (이미 변환된 경우)")
    args = parser.parse_args()

    config = build_export_config(args.quant, args.max_seq_len)
    Path(config["output_dir"]).mkdir(parents=True, exist_ok=True)

    onnx_dir = Path(config["output_dir"]) / "onnx"
    if not args.skip_onnx:
        onnx_files = export_to_onnx(config)
        for f in onnx_files:
            validate_onnx_output(f)
    else:
        onnx_files = find_onnx_outputs(str(onnx_dir))

    hef_paths = compile_to_hef(onnx_files, args.quant, config["output_dir"])
    print(f"\nHEF 생성 완료 ({len(hef_paths)}개):")
    for p in hef_paths:
        print(f"  {p}")
    print(f"실행: python -m benchmark.run_benchmark --model qwen2.5-vl-3b --quant {args.quant}")


if __name__ == "__main__":
    main()

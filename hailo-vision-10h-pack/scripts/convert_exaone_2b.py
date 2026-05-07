"""
Exaone 2B -> HEF 변환 스크립트 (상업용 한국어 대안)

개발사: LG AI Research
라이선스: EXAONE AI Model License (상업 라이선스, 별도 확인 필요)
언어: 한국어 특화
파라미터: ~2.4B (EXAONE-3.5-2.4B)

비교:
  Kanana 2B (CC-BY-NC-4.0) -> 비상업용
  Exaone 2B (EXAONE License) -> 상업용 가능 (라이선스 조건 확인)

사용법:
  python scripts/convert_exaone_2b.py --quant int8
"""
import argparse
import subprocess
from pathlib import Path

MODEL_ID = "LGAI-EXAONE/EXAONE-3.5-2.4B-Instruct"
OUTPUT_DIR = "models/exaone-2b"
DEVELOPER = "LG AI Research"
SUPPORTED_QUANTS = ["int8", "w4a16"]


def build_export_config(quant: str, max_seq_len: int = 2048) -> dict:
    """ONNX 내보내기 설정 생성."""
    return {
        "model_id": MODEL_ID,
        "quantization": quant,
        "max_seq_len": max_seq_len,
        "task": "text-generation",
        "output_dir": OUTPUT_DIR,
        "developer": DEVELOPER,
    }


def find_onnx_outputs(onnx_dir: str) -> list[str]:
    """ONNX 출력 디렉토리에서 모든 .onnx 파일 경로 반환.

    optimum-cli는 단일 model.onnx 대신 여러 ONNX 파일을 생성할 수 있음.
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
    onnx.checker.check_model(onnx.load(onnx_path))
    print(f"ONNX 검증 완료: {onnx_path}")


def export_to_onnx(config: dict) -> list[str]:
    """optimum-cli로 ONNX 내보내기. 생성된 .onnx 파일 경로 목록 반환.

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
        quant: 양자화 방식 (int8, w4a16)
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
        description="Exaone 2B (LG AI Research) -> HEF 변환",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  python scripts/convert_exaone_2b.py --quant int8
  python scripts/convert_exaone_2b.py --quant w4a16

라이선스 정보:
  EXAONE AI Model License -- 상업 사용 시 LG AI Research 라이선스 조건 확인 필요
  https://huggingface.co/LGAI-EXAONE/EXAONE-3.5-2.4B-Instruct
        """,
    )
    parser.add_argument("--quant", choices=SUPPORTED_QUANTS, default="int8",
                        help="양자화 방식 (default: int8)")
    parser.add_argument("--max-seq-len", type=int, default=2048,
                        help="최대 시퀀스 길이 (default: 2048)")
    parser.add_argument("--skip-onnx", action="store_true",
                        help="ONNX 변환 건너뛰기")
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
    print(f"실행: python -m benchmark.run_benchmark --model exaone-2b --quant {args.quant}")


if __name__ == "__main__":
    main()

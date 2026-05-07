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
        for ng_name in info.network_names[:1]:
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


if __name__ == "__main__":
    main()

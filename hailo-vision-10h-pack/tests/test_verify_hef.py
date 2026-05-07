"""tests/test_verify_hef.py — HEF 검증 스크립트 단위 테스트."""
from __future__ import annotations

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
    assert info.path == str(hef.resolve())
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

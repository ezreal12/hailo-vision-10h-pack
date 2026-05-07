import pytest
from scripts.convert_qwen25_vl_3b import build_export_config, validate_onnx_output


def test_build_export_config_returns_required_keys():
    config = build_export_config(quant="int8", max_seq_len=2048)
    assert "model_id" in config
    assert "quantization" in config
    assert "max_seq_len" in config
    assert config["quantization"] == "int8"
    assert config["max_seq_len"] == 2048


def test_build_export_config_w4a16():
    config = build_export_config(quant="w4a16")
    assert config["quantization"] == "w4a16"


def test_build_export_config_model_id():
    config = build_export_config(quant="int8")
    assert config["model_id"] == "Qwen/Qwen2.5-VL-3B-Instruct"


def test_validate_onnx_output_raises_on_missing_file():
    with pytest.raises(FileNotFoundError):
        validate_onnx_output("/nonexistent/path/model.onnx")


def test_compile_command_no_conflicting_calib_flags():
    """hailo compile 명령에 --calib-set-path와 --use-random-calib-set이 동시에 없어야 한다."""
    import inspect
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from scripts.convert_qwen25_vl_3b import compile_to_hef

    source = inspect.getsource(compile_to_hef)
    has_calib_path = "--calib-set-path" in source
    has_random = "--use-random-calib-set" in source

    assert not (has_calib_path and has_random), (
        "compile_to_hef에 --calib-set-path와 --use-random-calib-set이 동시에 있음.\n"
        "두 플래그는 상호 배타적. --use-random-calib-set만 남겨야 함."
    )


def test_find_onnx_outputs_returns_all_onnx_files(tmp_path):
    """find_onnx_outputs는 디렉토리 내 모든 .onnx 파일 경로를 반환해야 한다."""
    from scripts.convert_qwen25_vl_3b import find_onnx_outputs

    onnx_dir = tmp_path / "onnx"
    onnx_dir.mkdir()
    (onnx_dir / "encoder_model.onnx").touch()
    (onnx_dir / "decoder_model.onnx").touch()
    (onnx_dir / "config.json").touch()  # .onnx 아닌 파일은 제외

    results = find_onnx_outputs(str(onnx_dir))
    assert len(results) == 2, f"ONNX 파일 2개 기대, 실제: {results}"
    assert all(p.endswith(".onnx") for p in results)


def test_find_onnx_outputs_empty_dir_raises(tmp_path):
    """ONNX 파일이 없으면 FileNotFoundError 발생해야 한다."""
    from scripts.convert_qwen25_vl_3b import find_onnx_outputs

    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    with pytest.raises(FileNotFoundError):
        find_onnx_outputs(str(empty_dir))

import pytest
from scripts.convert_llama32_3b import build_export_config, validate_onnx_output


def test_build_export_config_defaults():
    config = build_export_config(quant="int8")
    assert config["model_id"] == "meta-llama/Llama-3.2-3B-Instruct"
    assert config["quantization"] == "int8"
    assert config["task"] == "text-generation"


def test_build_export_config_w4a16():
    config = build_export_config(quant="w4a16", max_seq_len=4096)
    assert config["quantization"] == "w4a16"
    assert config["max_seq_len"] == 4096


def test_build_export_config_output_dir():
    config = build_export_config(quant="int8")
    assert "llama" in config["output_dir"].lower()


def test_validate_onnx_raises_on_missing():
    with pytest.raises(FileNotFoundError):
        validate_onnx_output("/no/such/file.onnx")


def test_find_onnx_outputs_returns_all_onnx_files(tmp_path):
    """find_onnx_outputs는 디렉토리 내 모든 .onnx 파일 경로를 반환해야 한다."""
    from scripts.convert_llama32_3b import find_onnx_outputs

    onnx_dir = tmp_path / "onnx"
    onnx_dir.mkdir()
    (onnx_dir / "decoder_model.onnx").touch()
    (onnx_dir / "decoder_model_merged.onnx").touch()
    (onnx_dir / "decoder_model_with_past.onnx").touch()
    (onnx_dir / "config.json").touch()  # .onnx 아닌 파일은 제외

    results = find_onnx_outputs(str(onnx_dir))
    assert len(results) == 3, f"ONNX 파일 3개 기대, 실제: {results}"
    assert all(p.endswith(".onnx") for p in results)


def test_find_onnx_outputs_empty_dir_raises(tmp_path):
    """ONNX 파일이 없으면 FileNotFoundError 발생해야 한다."""
    from scripts.convert_llama32_3b import find_onnx_outputs

    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    with pytest.raises(FileNotFoundError):
        find_onnx_outputs(str(empty_dir))

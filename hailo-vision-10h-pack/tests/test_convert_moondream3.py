import pytest
from scripts.convert_moondream3 import build_export_config, validate_onnx_output


def test_build_export_config_model_id():
    config = build_export_config(quant="int8")
    assert config["model_id"] == "vikhyatk/moondream3"


def test_build_export_config_task():
    config = build_export_config(quant="int8")
    assert config["task"] == "image-text-to-text"


def test_build_export_config_quant():
    config = build_export_config(quant="w4a16")
    assert config["quantization"] == "w4a16"


def test_build_export_config_output_dir():
    config = build_export_config(quant="int8")
    assert "moondream" in config["output_dir"].lower()


def test_validate_onnx_raises_on_missing():
    with pytest.raises(FileNotFoundError):
        validate_onnx_output("/no/such/file.onnx")

import pytest
from scripts.convert_kanana_2b import build_export_config as kanana_config
from scripts.convert_exaone_2b import build_export_config as exaone_config


def test_kanana_model_id():
    config = kanana_config(quant="int8")
    assert "kakaoai" in config["model_id"].lower() or "kanana" in config["model_id"].lower()


def test_kanana_license_is_noncommercial():
    config = kanana_config(quant="int8")
    assert config["license"] == "CC-BY-NC-4.0"


def test_kanana_developer_is_kakao():
    config = kanana_config(quant="int8")
    assert "kakao" in config["developer"].lower()


def test_kanana_task_is_text_generation():
    config = kanana_config(quant="int8")
    assert config["task"] == "text-generation"


def test_exaone_model_id():
    config = exaone_config(quant="int8")
    assert "exaone" in config["model_id"].lower() or "LGAI" in config["model_id"]


def test_exaone_developer_is_lg():
    config = exaone_config(quant="int8")
    assert "lg" in config["developer"].lower()


def test_exaone_task_is_text_generation():
    config = exaone_config(quant="int8")
    assert config["task"] == "text-generation"


def test_kanana_validate_onnx_raises_on_missing():
    from scripts.convert_kanana_2b import validate_onnx_output
    with pytest.raises(FileNotFoundError):
        validate_onnx_output("/no/such/model.onnx")


def test_exaone_validate_onnx_raises_on_missing():
    from scripts.convert_exaone_2b import validate_onnx_output
    with pytest.raises(FileNotFoundError):
        validate_onnx_output("/no/such/model.onnx")

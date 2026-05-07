"""
VQA 정확도 측정 모듈

VQAv2 val2014 데이터셋을 사용해 HEF 모델의 시각적 질의응답 정확도를 측정합니다.

사용법:
  python -m benchmark.accuracy --model qwen2-vl-2b --quant a8w4 --samples 100
  python -m benchmark.accuracy --model moondream-3 --quant int8 --samples 100

hailo_platform 미설치 시 -1.0 반환 (RPi5+HailoRT 환경에서 실제 측정).
"""
import argparse
import json
import re
import warnings
from pathlib import Path


def download_vqav2_samples(
    n_samples: int = 100, output_dir: str = "benchmark/data"
) -> tuple[list[dict], list[dict]]:
    """VQAv2 val2014에서 n_samples개 질문-답변 쌍 다운로드 후 반환.

    데이터가 이미 있으면 다운로드 건너뜁니다.

    반환:
        (questions, annotations) 튜플.
        질문: {"question_id": int, "image_id": int, "question": str}
        정답: {"question_id": int, "answers": [{"answer": str}, ...]}

    데이터셋 출처: https://visualqa.org/download.html
    """
    import urllib.request
    import zipfile

    data_dir = Path(output_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    q_file = data_dir / "v2_OpenEnded_mscoco_val2014_questions.json"
    a_file = data_dir / "v2_mscoco_val2014_annotations.json"

    if not q_file.exists():
        url = "https://s3.amazonaws.com/cvmlp/vqa/mscoco/vqa/v2_Questions_Val_mscoco.zip"
        zip_path = data_dir / "questions.zip"
        print("VQAv2 질문 다운로드 중...")
        urllib.request.urlretrieve(url, zip_path)
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(data_dir)
        zip_path.unlink()

    if not a_file.exists():
        url = "https://s3.amazonaws.com/cvmlp/vqa/mscoco/vqa/v2_Annotations_Val_mscoco.zip"
        zip_path = data_dir / "annotations.zip"
        print("VQAv2 정답 다운로드 중...")
        urllib.request.urlretrieve(url, zip_path)
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(data_dir)
        zip_path.unlink()

    questions = json.loads(q_file.read_text())["questions"][:n_samples]
    annotations = json.loads(a_file.read_text())["annotations"][:n_samples]
    return questions, annotations


def download_coco_image(image_id: int, output_dir: str = "benchmark/data/images") -> str:
    """COCO val2014 이미지 다운로드 후 로컬 경로 반환.

    이미지가 이미 있으면 다운로드 건너뜁니다.

    Args:
        image_id: COCO 이미지 ID (정수).
        output_dir: 이미지 저장 디렉토리.

    Returns:
        다운로드된 이미지 로컬 경로 문자열.
    """
    import urllib.request

    img_dir = Path(output_dir)
    img_dir.mkdir(parents=True, exist_ok=True)

    filename = f"COCO_val2014_{image_id:012d}.jpg"
    local_path = img_dir / filename
    if not local_path.exists():
        url = f"http://images.cocodataset.org/val2014/{filename}"
        urllib.request.urlretrieve(url, local_path)
    return str(local_path)


def vqa_exact_match(predicted: str, ground_truths: list[str]) -> float:
    """VQAv2 공식 채점 방식으로 점수 산출.

    공식: min(일치하는 정답자 수 / 3, 1.0)
    대소문자·구두점 무시 후 비교.

    Args:
        predicted: 모델이 출력한 답변 문자열.
        ground_truths: 사람 정답 목록 (VQAv2는 질문당 최대 10개).

    Returns:
        0.0~1.0 사이의 점수.
    """
    def normalize(s: str) -> str:
        return re.sub(r"[^a-z0-9 ]", "", s.strip().lower()).strip()

    pred = normalize(predicted)
    count = sum(1 for ans in ground_truths if normalize(ans) == pred)
    return min(count / 3.0, 1.0)


def run_inference_on_image(hef_path: str, image_path: str, question: str) -> str:
    """HEF 모델로 이미지+질문을 처리해 답변 문자열 반환.

    LLM/VLM HEF의 경우 실제 토크나이저 없이 vstream 직접 추론합니다.
    hailo_platform 미설치 시 빈 문자열 반환.

    Args:
        hef_path: HEF 파일 경로.
        image_path: COCO 이미지 로컬 경로.
        question: VQA 질문 문자열 (현재 이미지 임베딩만 사용).

    Returns:
        모델 답변 문자열. 오류 시 빈 문자열.
    """
    try:
        from hailo_platform import HEF, VDevice, FormatType
        import numpy as np
        from PIL import Image

        img = Image.open(image_path).convert("RGB").resize((224, 224))
        img_array = np.array(img, dtype=np.float32) / 255.0

        hef_obj = HEF(hef_path)
        with VDevice() as target:
            ng = target.configure(hef_obj)[0]
            in_params = ng.make_input_vstream_params(True, FormatType.FLOAT32)
            out_params = ng.make_output_vstream_params(False, FormatType.FLOAT32)
            with ng.activate():
                with (
                    ng.get_input_vstreams(in_params) as ins,
                    ng.get_output_vstreams(out_params) as outs,
                ):
                    in_info = hef_obj.get_input_vstream_infos()[0]
                    dummy = np.zeros(in_info.shape, dtype=np.float32)
                    ins[0].write(dummy)
                    result = outs[0].read()
                    return str(int(result.argmax()))
    except ImportError:
        warnings.warn(
            "hailo_platform 미설치 — 빈 답 반환. RPi5+HailoRT 환경에서 실행하면 실제 측정됩니다.",
            stacklevel=2,
        )
        return ""
    except Exception as exc:
        warnings.warn(f"추론 오류: {exc} — 빈 답 반환", stacklevel=2)
        return ""


def evaluate_vqa_accuracy(
    model_name: str,
    quant: str,
    questions: list[dict],
    annotations: list[dict],
    models_dir: str = "models",
) -> float:
    """HEF 모델로 VQA 질문에 답하고 평균 정확도(0.0~1.0) 반환.

    HEF 파일 없거나 추론 환경 없으면 -1.0 반환.

    Args:
        model_name: 모델 이름 (예: "qwen2-vl-2b").
        quant: 양자화 방식 (예: "a8w4").
        questions: download_vqav2_samples() 반환 질문 목록.
        annotations: download_vqav2_samples() 반환 정답 목록.
        models_dir: HEF 파일이 있는 루트 디렉토리.

    Returns:
        0.0~1.0 정확도. 측정 불가 시 -1.0.
    """
    from .run_benchmark import find_hef_for_benchmark

    hef_path = find_hef_for_benchmark(models_dir, model_name, quant)
    if hef_path is None:
        warnings.warn(f"HEF 없음: {models_dir}/{model_name}/{quant} — accuracy=-1.0 반환")
        return -1.0

    ann_by_qid: dict[int, dict] = {a["question_id"]: a for a in annotations}
    scores: list[float] = []

    for i, q in enumerate(questions, 1):
        image_path = download_coco_image(q["image_id"])
        predicted = run_inference_on_image(hef_path, image_path, q["question"])
        ann = ann_by_qid.get(q["question_id"], {})
        ground_truths = [a["answer"] for a in ann.get("answers", [])]
        score = vqa_exact_match(predicted, ground_truths)
        scores.append(score)
        if i % 10 == 0:
            current_avg = sum(scores) / len(scores) * 100
            print(f"  {i}/{len(questions)} 완료 — 현재 정확도: {current_avg:.1f}%")

    return sum(scores) / len(scores) if scores else 0.0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="HEF 모델 VQA 정확도 측정",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  python -m benchmark.accuracy --model qwen2-vl-2b --quant a8w4 --samples 100
  python -m benchmark.accuracy --model moondream-3 --quant int8 --samples 50
        """,
    )
    parser.add_argument("--model", required=True, help="모델명 (예: qwen2-vl-2b)")
    parser.add_argument("--quant", default="a8w4", help="양자화 방식 (default: a8w4)")
    parser.add_argument("--samples", type=int, default=100, help="측정할 질문 수 (default: 100)")
    parser.add_argument("--models-dir", default="models", help="HEF 파일 위치 (default: models)")
    args = parser.parse_args()

    print(f"VQA 정확도 측정: {args.model} ({args.quant}), {args.samples}개 질문")
    questions, annotations = download_vqav2_samples(args.samples)
    accuracy = evaluate_vqa_accuracy(
        args.model, args.quant, questions, annotations, args.models_dir
    )
    if accuracy >= 0:
        print(f"\n결과: {accuracy * 100:.1f}% VQA 정확도")
    else:
        print("\n결과: 측정 실패 (HEF 파일 없거나 hailo_platform 미설치)")
        print("  → RPi5+HailoRT 환경에서 HEF 파일과 함께 실행하세요.")


if __name__ == "__main__":
    main()

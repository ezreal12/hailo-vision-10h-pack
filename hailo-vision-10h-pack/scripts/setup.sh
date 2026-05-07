#!/bin/bash
# HailoVision-10H Pack 환경 셋업
# 지원 OS: Ubuntu 20.04 / 22.04
# Python: 3.9 필수 (3.10까지 지원, 3.11+ 미지원)
# Hailo DFC: https://hailo.ai/developer-zone/ 에서 수동 설치 필요

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "=== HailoVision-10H Pack 환경 셋업 ==="
echo "프로젝트 루트: $PROJECT_ROOT"

# OS 확인
if ! grep -qE "Ubuntu (20|22)\.04" /etc/os-release 2>/dev/null; then
    echo "WARNING: Ubuntu 20.04 또는 22.04 권장 (현재 환경에서는 계속 진행)"
fi

# Python 3.9 확인
if ! python3.9 --version > /dev/null 2>&1; then
    echo "Python 3.9 설치 중..."
    sudo add-apt-repository ppa:deadsnakes/ppa -y
    sudo apt-get update -q
    sudo apt-get install -y python3.9 python3.9-venv python3.9-dev
fi

PYTHON_VERSION=$(python3.9 --version 2>&1)
echo "Python: $PYTHON_VERSION"

# 가상환경 생성
VENV_DIR="$PROJECT_ROOT/.venv"
if [ ! -d "$VENV_DIR" ]; then
    echo "가상환경 생성 중..."
    python3.9 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"
echo "가상환경 활성화: $VENV_DIR"

# 의존성 설치
pip install --upgrade pip -q
pip install -r "$SCRIPT_DIR/requirements.txt"

echo ""
echo "=== 셋업 완료 ==="
echo ""
echo "다음 단계:"
echo "  1. 가상환경 활성화: source .venv/bin/activate"
echo "  2. Hailo DFC 설치: https://hailo.ai/developer-zone/ 에서 수동 설치"
echo "  3. 모델 변환: python scripts/convert_qwen25_vl_3b.py --quant int8"
echo ""
echo "Hailo DFC 설치 확인:"
python3.9 -c "import hailo_sdk_client; print('Hailo DFC 설치됨')" 2>/dev/null || echo "  WARNING: Hailo DFC 미설치 (모델 변환 불가)"

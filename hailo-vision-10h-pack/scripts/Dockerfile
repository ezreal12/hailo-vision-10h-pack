# Hailo DFC 변환 환경 컨테이너
# 빌드: docker build -t hailo-dfc-env .
# 실행: docker run --rm -v $(pwd):/workspace hailo-dfc-env python scripts/convert_qwen25_vl_3b.py

FROM ubuntu:22.04

LABEL maintainer="HailoVision-10H Pack"
LABEL description="Hailo DFC 모델 변환 환경 (Python 3.9, Ubuntu 22.04)"

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV LANG=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.9 \
    python3.9-venv \
    python3.9-dev \
    python3-pip \
    wget \
    curl \
    git \
    ca-certificates \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Python 3.9를 기본값으로 설정
RUN update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.9 1 && \
    update-alternatives --install /usr/bin/python python python3.9 1

WORKDIR /workspace

# 의존성 먼저 설치 (캐시 활용)
# scripts/ 전체를 복사해 requirements.txt와 .whl 파일 모두 빌드 컨텍스트에서 접근 가능하게 함
COPY scripts/ /tmp/scripts/
RUN python3.9 -m pip install --upgrade pip && \
    python3.9 -m pip install -r /tmp/scripts/requirements.txt

# Hailo DFC 설치 (.whl 파일을 scripts/ 폴더에 복사 후 빌드)
# 빌드: docker build --build-arg DFC_WHL=hailo_dataflow_compiler-5.2.0-py3-none-linux_x86_64.whl -t hailo-dfc-env .
ARG DFC_WHL=""
RUN if [ -n "$DFC_WHL" ] && [ -f "/tmp/scripts/$DFC_WHL" ]; then \
        python3.9 -m pip install "/tmp/scripts/$DFC_WHL"; \
        echo "Hailo DFC 설치 완료: $DFC_WHL"; \
    else \
        echo "WARNING: DFC_WHL 미지정 또는 파일 없음 — DFC 없이 빌드"; \
    fi

VOLUME ["/workspace"]

CMD ["/bin/bash"]

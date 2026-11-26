FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app/CHARTA

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ git curl libglib2.0-0 libgl1 libsm6 libxext6 libxrender1 \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/CHARTA/requirements.txt
RUN python -m pip install --upgrade pip && \
    pip install -r requirements.txt && \
    pip install --no-deps scispacy==0.5.5 && \
    pip install --no-deps \
      "https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_ner_bc5cdr_md-0.5.4.tar.gz"

COPY src /app/CHARTA/src
COPY api /app/CHARTA/api
COPY run_pipeline.py run_layer1.py run_layer2.py run_layer3.py run_layer4.py run_layer5.py /app/CHARTA/
COPY deploy_entrypoint.sh /app/CHARTA/deploy_entrypoint.sh
RUN chmod +x /app/CHARTA/deploy_entrypoint.sh

RUN mkdir -p data/raw/txt data/processed data/extracted data/graphs data/predictions data/explanations models

VOLUME ["/app/CHARTA/data", "/app/CHARTA/models"]

ENTRYPOINT ["/app/CHARTA/deploy_entrypoint.sh"]

# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt ./
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# Cache only the pinned INT8 model and tokenizer. Runtime must work offline.
COPY services/e5_model.py services/e5_model.py
RUN HF_HUB_DISABLE_XET=1 python services/e5_model.py
ENV HF_HUB_OFFLINE=1

# Keep the vectors outside /app because Docker Compose mounts the source there.
ENV EMBEDDINGS_FILE=/opt/portfolio-embeddings.json
COPY config/ config/
COPY services/ services/
COPY data/ data/
COPY ingest.py .
RUN --network=none python ingest.py --precompute

COPY . .

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]

# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt ./
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install -r requirements.txt

RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-m3')"

# Keep the vectors outside /app because Docker Compose mounts the source there.
ENV EMBEDDINGS_FILE=/opt/portfolio-embeddings.json
COPY config/ config/
COPY services/ services/
COPY data/ data/
COPY ingest.py .
RUN HF_HUB_OFFLINE=1 python ingest.py --precompute

COPY . .

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

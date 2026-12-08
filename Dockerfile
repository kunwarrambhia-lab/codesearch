FROM python:3.11-slim

# git is only needed while building, to fetch the project that gets indexed
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# Hugging Face Spaces runs containers as user 1000, so use that user everywhere
RUN useradd -m -u 1000 user && mkdir -p /home/user/app && chown user:user /home/user/app
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/home/user/hf_cache
WORKDIR /home/user/app

# CPU-only PyTorch first: it is far smaller than the default (GPU) build
RUN pip install --no-cache-dir --user torch --index-url https://download.pytorch.org/whl/cpu
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Which project the demo searches. Override with: docker build --build-arg DEMO_REPO=...
ARG DEMO_NAME=Flask
ARG DEMO_REPO=https://github.com/pallets/flask
ARG DEMO_REF=
ARG DEMO_SUBDIR=src/flask
ARG DEMO_LICENSE=BSD-3-Clause

# Index the project and pre-compute its embeddings at build time, so the container starts fast.
# (This layer is cached: editing web/ or eval/ later does not repeat the slow part.)
COPY --chown=user codesearch ./codesearch
COPY --chown=user scripts ./scripts
RUN set -e; \
    if [ -n "$DEMO_REF" ]; then git clone --depth 1 --branch "$DEMO_REF" "$DEMO_REPO" /tmp/demo; \
    else git clone --depth 1 "$DEMO_REPO" /tmp/demo; fi; \
    test -d "/tmp/demo/$DEMO_SUBDIR" || { echo "Folder '$DEMO_SUBDIR' not found in $DEMO_REPO"; exit 1; }; \
    python scripts/prepare_index.py "/tmp/demo/$DEMO_SUBDIR" --db data/codesearch.db; \
    cp /tmp/demo/LICENSE* data/ 2>/dev/null || true; \
    rm -rf /tmp/demo

COPY --chown=user web ./web
COPY --chown=user eval ./eval

ENV CODESEARCH_DB=/home/user/app/data/codesearch.db \
    CODESEARCH_REPO_NAME=$DEMO_NAME \
    CODESEARCH_REPO_URL=$DEMO_REPO \
    CODESEARCH_REPO_LICENSE=$DEMO_LICENSE \
    CODESEARCH_EXAMPLES=eval/flask_queries.json \
    CODESEARCH_MODE=vector

EXPOSE 7860
# Hugging Face expects port 7860; other hosts set PORT
CMD ["sh", "-c", "uvicorn codesearch.api:app --host 0.0.0.0 --port ${PORT:-7860}"]
# AI Interview Monitor - Docker Deployment
# Works with: HuggingFace Spaces (port 7860), Railway, Render, Fly.io

FROM python:3.10-slim

WORKDIR /app

# System dependencies for building Python packages
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# ─── Install CPU-only PyTorch first (saves ~1.8GB vs CUDA version) ───────────
RUN pip install --no-cache-dir \
    torch==2.1.0+cpu \
    --index-url https://download.pytorch.org/whl/cpu

# ─── Install remaining dependencies ──────────────────────────────────────────
COPY requirements-cloud.txt .
RUN pip install --no-cache-dir -r requirements-cloud.txt

# ─── Copy application code ────────────────────────────────────────────────────
COPY . .

# ─── HuggingFace model cache inside app folder (persists in image) ───────────
ENV TRANSFORMERS_CACHE=/app/.cache/huggingface
ENV HF_HOME=/app/.cache/huggingface

# ─── Pre-download AI models at build time for instant startup ────────────────
# This bakes the models into the Docker image (~1.3 GB added to image).
# Comment out these lines to skip pre-downloading (app will download at first run instead).
RUN python -c "\
    from transformers import pipeline, AutoModelForCausalLM, AutoTokenizer; \
    print('==> Downloading RoBERTa AI classifier...'); \
    pipeline('text-classification', model='Hello-SimpleAI/chatgpt-detector-roberta', framework='pt', device=-1); \
    print('==> Downloading GPT-2 (observer)...'); \
    AutoModelForCausalLM.from_pretrained('gpt2'); AutoTokenizer.from_pretrained('gpt2'); \
    print('==> Downloading DistilGPT-2 (performer)...'); \
    AutoModelForCausalLM.from_pretrained('distilgpt2'); AutoTokenizer.from_pretrained('distilgpt2'); \
    print('==> All models cached successfully!')"

# ─── Default port (HuggingFace Spaces requires 7860) ─────────────────────────
# Railway / Render override this automatically via their PORT env variable
ENV PORT=7860

EXPOSE 7860

CMD ["python", "app.py"]

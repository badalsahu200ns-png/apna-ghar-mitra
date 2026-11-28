FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

ARG INSTALL_TTS=false

COPY requirements.txt requirements-tts.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    if [ "$INSTALL_TTS" = "true" ]; then \
      apt-get update && apt-get install -y --no-install-recommends espeak-ng libsndfile1 && \
      rm -rf /var/lib/apt/lists/* && \
      pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch && \
      pip install --no-cache-dir -r requirements-tts.txt; \
    fi

COPY . .

RUN mkdir -p /app/data

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

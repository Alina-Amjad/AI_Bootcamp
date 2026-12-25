# Small image, non-root user. Build: docker build -t observable-ai-service .
# Run:   docker run -p 8000:8000 -e SERVICE_MODEL_VERSION=mock-2025-01 observable-ai-service
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir fastapi uvicorn pydantic
COPY aisvc ./aisvc
COPY data/docs ./data/docs
RUN useradd --create-home appuser
USER appuser
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "aisvc.main:app", "--host", "0.0.0.0", "--port", "8000"]

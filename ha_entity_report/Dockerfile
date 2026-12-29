FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends fonts-liberation && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir aiohttp==3.14.5 XlsxWriter==3.3.5 reportlab==5.1.3 tzdata==2026.6 rapidocr==3.10.1 onnxruntime==1.32.0 pypdfium2==5.16.1
WORKDIR /app
COPY app/ /app/
COPY config.yaml /app/config.yaml
ENV PYTHONUNBUFFERED=1 DATA_DIR=/data
CMD ["python3", "server.py"]

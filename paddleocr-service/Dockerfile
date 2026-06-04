FROM python:3.10-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 curl && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    paddlepaddle \
    paddleocr \
    fastapi \
    uvicorn \
    python-multipart

COPY . .

EXPOSE 8866

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8866"]

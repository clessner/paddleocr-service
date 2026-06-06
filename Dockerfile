FROM python:3.11-slim-bookworm

# System dependencies: fonts for OCR text layer, image libs
RUN apt-get update && apt-get install -y --no-install-recommends \
    fonts-dejavu-core \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies (ONNX Runtime instead of PaddlePaddle — no AVX required)
RUN pip install --no-cache-dir \
    rapidocr-onnxruntime \
    fastapi \
    "uvicorn[standard]" \
    python-multipart \
    fpdf2 \
    Pillow

WORKDIR /app
COPY app.py .

# Download OCR models on build (avoids slow first request)
RUN python -c "from rapidocr_onnxruntime import RapidOCR; RapidOCR()"

EXPOSE 8080

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]

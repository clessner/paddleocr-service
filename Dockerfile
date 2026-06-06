FROM python:3.11-slim-bookworm

# System dependencies: build tools, fonts, image libs
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    fonts-dejavu-core \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
RUN pip install --no-cache-dir \
    paddlepaddle==3.0.0 \
    paddleocr==2.10.0 \
    fastapi==0.115.* \
    "uvicorn[standard]==0.34.*" \
    python-multipart \
    fpdf2==2.8.* \
    Pillow

# Remove only build tools (keep shared libs intact)
RUN apt-get update && apt-get purge -y build-essential \
    && apt-get autoremove -y --purge \
       -o APT::AutoRemove::RecommendsImportant=false \
       -o APT::AutoRemove::SuggestsImportant=false \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY app.py .

# Download OCR models on build (avoids slow first request)
RUN python -c "from paddleocr import PaddleOCR; PaddleOCR(use_angle_cls=True, lang='de', show_log=False)"

EXPOSE 8080

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]

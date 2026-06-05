"""
PaddleOCR PDF Service
Converts images (JPEG/PNG) to searchable PDFs with invisible OCR text layer.
"""
import io
import os
import tempfile

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import Response
from paddleocr import PaddleOCR
from PIL import Image
from fpdf import FPDF

app = FastAPI(title="PaddleOCR PDF Service")

LANG = os.environ.get("OCR_LANG", "de")
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

ocr = PaddleOCR(use_angle_cls=True, lang=LANG, show_log=False)


@app.get("/health")
def health():
    return {"status": "ok", "lang": LANG}


@app.post("/ocr/text")
async def extract_text(file: UploadFile = File(...)):
    """Extract text from an image and return as JSON."""
    contents = await file.read()
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        result = ocr.ocr(tmp_path, cls=True)
        lines = []
        if result and result[0]:
            for line in result[0]:
                lines.append({"text": line[1][0], "confidence": round(line[1][1], 4)})
        full_text = "\n".join(l["text"] for l in lines)
        return {"lines": lines, "full_text": full_text}
    finally:
        os.unlink(tmp_path)


@app.post("/ocr/pdf")
async def create_pdf(file: UploadFile = File(...)):
    """Convert an image to a searchable PDF with invisible OCR text layer."""
    contents = await file.read()
    img = Image.open(io.BytesIO(contents))
    if img.mode == "RGBA":
        img = img.convert("RGB")

    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        img.save(tmp, format="JPEG", quality=95)
        tmp_path = tmp.name

    try:
        result = ocr.ocr(tmp_path, cls=True)

        # Image dimensions in pixels
        px_w, px_h = img.size
        # PDF page size at 150 DPI (good balance between size and quality)
        dpi = 150
        pt_w = px_w * 72.0 / dpi
        pt_h = px_h * 72.0 / dpi

        pdf = FPDF(unit="pt", format=(pt_w, pt_h))
        pdf.set_auto_page_break(auto=False)
        pdf.add_page()

        # Draw the image as full-page background
        pdf.image(tmp_path, x=0, y=0, w=pt_w, h=pt_h)

        # Add Unicode font for German text (umlauts etc.)
        pdf.add_font("DejaVu", "", FONT_PATH, uni=True)

        # Scale factors: pixel coords -> PDF points
        sx = pt_w / px_w
        sy = pt_h / px_h

        # Add invisible OCR text layer
        if result and result[0]:
            for line in result[0]:
                bbox = line[0]  # [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
                text = line[1][0]

                x = bbox[0][0] * sx
                y = bbox[0][1] * sy
                box_h = (bbox[3][1] - bbox[0][1]) * sy
                font_size = max(box_h * 0.85, 4)

                pdf.set_font("DejaVu", size=font_size)
                pdf.set_text_color(0, 0, 0)
                with pdf.local_context():
                    pdf.set_text_rendering_mode("INVISIBLE")
                    pdf.set_xy(x, y)
                    pdf.cell(text=text)

        pdf_bytes = bytes(pdf.output())

        filename = file.filename or "output"
        if filename.rsplit(".", 1)[0]:
            filename = filename.rsplit(".", 1)[0]

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'},
        )
    finally:
        os.unlink(tmp_path)

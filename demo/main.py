import io
import os
import secrets
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from pypdf import PdfReader, PdfWriter
from starlette.concurrency import run_in_threadpool

MAX_BYTES = 1024 * 1024
MAX_PAGES = 12
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/healthz")
def health():
    return {"ok": True}


@app.get("/sample.pdf")
def sample_pdf():
    return Response(
        Path(__file__).with_name("sample.pdf").read_bytes(),
        media_type="application/pdf",
    )


def reverse_pdf(raw: bytes) -> bytes:
    try:
        reader = PdfReader(io.BytesIO(raw), strict=True)
        if reader.is_encrypted:
            raise HTTPException(422, "Password-protected PDFs are not supported.")
        count = len(reader.pages)
        if not 1 <= count <= MAX_PAGES:
            raise HTTPException(422, f"Expected 1 to {MAX_PAGES} pages.")
        writer = PdfWriter()
        for number in range(count - 1, -1, -1):
            writer.add_page(reader.pages[number])
        with io.BytesIO() as output:
            writer.write(output)
            result = output.getvalue()
        if len(result) > MAX_BYTES:
            raise HTTPException(422, "The transformed PDF exceeds 1 MiB.")
        return result
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Unable to parse or rewrite this PDF.") from None


@app.post("/pdf/reverse")
async def reverse_pages(request: Request):
    expected = os.environ.get("PDF_API_KEY", "")
    if not expected:
        raise HTTPException(503, "PDF_API_KEY is not configured.")
    supplied = request.headers.get("x-api-key", "")
    if not secrets.compare_digest(supplied.encode(), expected.encode()):
        raise HTTPException(401, "Invalid API key.")
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/pdf":
        raise HTTPException(415, "Send the PDF bytes with Content-Type: application/pdf.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "The input PDF exceeds 1 MiB.")
        body.extend(chunk)
    if not body.startswith(b"%PDF-"):
        raise HTTPException(422, "The request is not a PDF.")
    result = await run_in_threadpool(reverse_pdf, bytes(body))
    return Response(
        result,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="reversed.pdf"',
            "Cache-Control": "no-store",
        },
    )

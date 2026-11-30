"""Smoke-test the actual HTTP server, locally or against a disposable deploy."""
import io
import os
import sys
import urllib.error
import urllib.request
from pypdf import PdfReader

base = sys.argv[1].rstrip("/")
key = os.environ["PDF_API_KEY"]

def request(path, body=None, token=None, mime="application/pdf"):
    headers = {} if body is None else {"Content-Type": mime}
    if token:
        headers["X-API-Key"] = token
    req = urllib.request.Request(base + path, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            return response.status, response.headers.get_content_type(), response.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers.get_content_type(), err.read()

def page_labels(body):
    return [p.extract_text().strip() for p in PdfReader(io.BytesIO(body)).pages]

status, mime, sample = request("/sample.pdf")
assert (status, mime) == (200, "application/pdf")
assert page_labels(sample) == ["FIRST PAGE", "SECOND PAGE"]

status, mime, result = request("/pdf/reverse", sample, key)
assert (status, mime) == (200, "application/pdf"), (status, mime)
assert page_labels(result) == ["SECOND PAGE", "FIRST PAGE"]

for status, fixture, token, mime in (
    (401, sample, None, "application/pdf"),
    (401, sample, key + "wrong", "application/pdf"),
    (413, b"%PDF-" + b"x" * 1024**2, key, "application/pdf"),
    (415, sample, key, "application/json"),
    (422, b"This is not a PDF.", key, "application/pdf"),
):
    actual = request("/pdf/reverse", fixture, token, mime)[0]
    assert actual == status, (status, actual)
print("PASS: exact page order, PDF media type, auth, byte cap, media validation")

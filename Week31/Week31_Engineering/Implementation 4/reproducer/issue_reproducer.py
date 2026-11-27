"""Lifecycle-only reproduction inspired by FastAPI issue #10857."""
from tempfile import SpooledTemporaryFile

from fastapi import Depends, FastAPI, UploadFile
from fastapi.responses import StreamingResponse

app = FastAPI(title="Issue 10857 lifecycle reproducer")

async def synthetic_upload():
    stream = SpooledTemporaryFile(max_size=1024, mode="w+b")
    stream.write(b"synthetic upload for lifecycle test")
    stream.seek(0)
    upload = UploadFile(filename="sample.txt", file=stream)
    try:
        yield upload
    finally:
        await upload.close()

@app.get("/stream")
async def stream_upload(upload: UploadFile = Depends(synthetic_upload)):
    async def response_body():
        while True:
            chunk = await upload.read(8)
            if not chunk:
                break
            yield chunk
    return StreamingResponse(response_body(), media_type="text/plain")

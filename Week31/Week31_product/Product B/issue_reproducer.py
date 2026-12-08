"""Minimal reproduction of FastAPI issue #10857's upload lifecycle behavior."""

from tempfile import SpooledTemporaryFile
from typing import BinaryIO, cast

from fastapi import Depends, FastAPI, File, UploadFile
from fastapi.responses import StreamingResponse


app = FastAPI(title="Issue 10857 lifecycle reproducer")


async def synthetic_upload():
    """Provide an in-memory upload and close it when the dependency finishes."""
    file_stream = SpooledTemporaryFile(max_size=1024, mode="w+b")
    file_stream.write(b"synthetic upload for lifecycle test")
    file_stream.seek(0)
    upload = UploadFile(filename="sample.txt", file=cast(BinaryIO, file_stream))

    try:
        yield upload
    finally:
        await upload.close()


@app.get("/stream")
async def stream_upload(upload: UploadFile = Depends(synthetic_upload)):
    """Stream the upload in small chunks so dependency timing is observable."""

    async def response_body():
        while chunk := await upload.read(8):
            yield chunk

    return StreamingResponse(response_body(), media_type="text/plain")


@app.post('/multipart')
async def stream_real_multipart(upload: UploadFile = File(...)):
    async def response_body():
        while chunk := await upload.read(8):
            yield chunk
    return StreamingResponse(response_body(), media_type='application/octet-stream')


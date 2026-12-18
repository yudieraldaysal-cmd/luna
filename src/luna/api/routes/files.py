"""Attached text documents routes."""

import asyncio

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from luna.service import LunaService

router = APIRouter(prefix="/api", tags=["files"])

MAX_BYTES = 512 * 1024
TEXT_SUFFIXES = (".txt", ".md", ".markdown", ".json", ".csv", ".log", ".py", ".toml", ".yaml", ".yml")


def get_service() -> LunaService:
    from fastapi import Request
    raise NotImplementedError


class FileInfo(BaseModel):
    id: str
    name: str
    chars: int


class FileUploadResponse(BaseModel):
    id: str
    name: str
    chars: int
    preview: str


@router.post("/files", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    service: LunaService = Depends(get_service),
) -> FileUploadResponse:
    """Attach a text document to the current conversation context."""
    name = file.filename or "documento.txt"
    if not name.lower().endswith(TEXT_SUFFIXES):
        raise HTTPException(
            status_code=415,
            detail=f"tipo no soportado; acepta {', '.join(TEXT_SUFFIXES)}",
        )
    payload = await file.read()
    if not payload:
        raise HTTPException(status_code=400, detail="archivo vacío")
    if len(payload) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="archivo demasiado grande (máx. 512 KB)")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = payload.decode("latin-1")
        except Exception:
            raise HTTPException(status_code=400, detail="no pude decodificar el archivo")

    document_id = service.add_document(name, text)
    return FileUploadResponse(
        id=document_id,
        name=name,
        chars=len(text),
        preview=text[:280],
    )


@router.get("/files", response_model=list[FileInfo])
async def list_files(service: LunaService = Depends(get_service)) -> list[FileInfo]:
    return [FileInfo(**item) for item in service.list_documents()]


@router.delete("/files/{document_id}")
async def delete_file(document_id: str, service: LunaService = Depends(get_service)) -> dict:
    if not service.remove_document(document_id):
        raise HTTPException(status_code=404, detail="documento no encontrado")
    return {"removed": True, "id": document_id}

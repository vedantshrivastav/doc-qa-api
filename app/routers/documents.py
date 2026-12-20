from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, defer

from app.auth import get_current_user
from app.database import get_db
from app.models import Document, User
from app.schemas import DocumentList, DocumentOut
from app.services.pdf_service import PDFError, PDFService

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB in bytes

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    pdf_service: PDFService = Depends(PDFService),
):
    # Read one byte more than allowed: if we get it, the file is too large.
    file_bytes = file.file.read(MAX_FILE_SIZE + 1)
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File is larger than 10 MB")

    try:
        text = pdf_service.extract_text(file_bytes)
    except PDFError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error))

    document = Document(user_id=user.id, filename=file.filename[:255], text=text)
    db.add(document)
    db.commit()
    return document


@router.get("", response_model=DocumentList)
def list_documents(
    page: int = Query(1, ge=1, le=100_000),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    total = db.scalar(
        select(func.count()).select_from(Document).where(Document.user_id == user.id)
    )
    documents = db.scalars(
        select(Document)
        .where(Document.user_id == user.id)
        .options(defer(Document.text))  # the list does not need the long text
        .order_by(Document.id.desc())  # newest first
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {"items": documents, "total": total, "page": page, "page_size": page_size}

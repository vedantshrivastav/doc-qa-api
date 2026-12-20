from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, defer

from app.auth import get_current_user
from app.database import get_db
from app.models import Document, Question, Summary, User
from app.schemas import AskRequest, DocumentList, DocumentOut, QuestionOut, SummaryOut
from app.services.chunk_service import ChunkService
from app.services.llm_service import (
    NOT_FOUND_ANSWER,
    LLMError,
    LLMService,
    MissingAPIKeyError,
)
from app.services.pdf_service import PDFError, PDFService

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB in bytes

router = APIRouter(prefix="/documents", tags=["documents"])


def get_own_document(
    document_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Document:
    """Load a document only if it belongs to the logged-in user."""
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.user_id == user.id)
    )
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    return document


def llm_http_error(error: LLMError) -> HTTPException:
    """Choose the HTTP status for a problem with the LLM."""
    if isinstance(error, MissingAPIKeyError):
        return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error))
    return HTTPException(status.HTTP_502_BAD_GATEWAY, str(error))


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


@router.post(
    "/{document_id}/summarize",
    response_model=SummaryOut,
    status_code=status.HTTP_201_CREATED,
)
def summarize_document(
    document: Document = Depends(get_own_document),
    db: Session = Depends(get_db),
    llm_service: LLMService = Depends(LLMService),
):
    try:
        content = llm_service.summarize(document.text)
    except LLMError as error:
        raise llm_http_error(error)

    summary = Summary(document_id=document.id, content=content)
    db.add(summary)
    db.commit()
    return summary


@router.post(
    "/{document_id}/ask",
    response_model=QuestionOut,
    status_code=status.HTTP_201_CREATED,
)
def ask_document(
    data: AskRequest,
    document: Document = Depends(get_own_document),
    db: Session = Depends(get_db),
    chunk_service: ChunkService = Depends(ChunkService),
    llm_service: LLMService = Depends(LLMService),
):
    chunks = chunk_service.find_relevant_chunks(document.text, data.question)
    if chunks:
        try:
            answer = llm_service.answer(data.question, chunks)
        except LLMError as error:
            raise llm_http_error(error)
    else:
        answer = NOT_FOUND_ANSWER  # nothing matched, so there is nothing to send

    question = Question(document_id=document.id, question=data.question, answer=answer)
    db.add(question)
    db.commit()
    return question

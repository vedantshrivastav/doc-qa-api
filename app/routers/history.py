from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Document, Question, Summary, User
from app.schemas import HistoryOut

router = APIRouter(tags=["history"])


@router.get("/history", response_model=HistoryOut)
def get_history(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Summaries and questions have no user_id, so we join their document
    # to find out who owns them.
    summaries = db.scalars(
        select(Summary)
        .join(Summary.document)
        .where(Document.user_id == user.id)
        .order_by(Summary.id.desc())
    ).all()
    questions = db.scalars(
        select(Question)
        .join(Question.document)
        .where(Document.user_id == user.id)
        .order_by(Question.id.desc())
    ).all()
    return {"summaries": summaries, "questions": questions}
